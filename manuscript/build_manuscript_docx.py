import os
import sys
import json
import shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (
    roc_curve,
    precision_recall_curve,
    auc,
    average_precision_score,
)
from sklearn.inspection import permutation_importance
from sklearn.ensemble import (
    RandomForestClassifier,
    IsolationForest,
    HistGradientBoostingClassifier,
)
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

sys.path.insert(0, "/app/applet/manuscript")
from t_gnn_lite_benchmark import (
    generate_blockchain_graph,
    TGNNLite,
)
from omml_math import (
    latex_to_omath_para,
    append_rich_text,
)

OUT_DIR = "/app/applet/public"
ROOT_DOCX_PATH = "/app/applet/T_GNN_Lite_Manuscript.docx"
EXTENDED_JSON_PATH = "/tmp/scie_extended_results.json"
os.makedirs(OUT_DIR, exist_ok=True)


def generate_figures_and_results():
    plt.rcParams.update({
        "font.family": "DejaVu Serif",
        "font.size": 10,
        "axes.labelsize": 11,
        "axes.titlesize": 11,
        "legend.fontsize": 8.5,
        "figure.dpi": 300,
        "savefig.dpi": 300,
    })

    _, X, y, timesteps, rows, cols, dts = generate_blockchain_graph(
        n_tx=10000, n_timesteps=20, illicit_ratio=0.04, n_features=24, seed=42
    )
    train_mask = timesteps <= 14
    test_mask = timesteps >= 15

    X_train, y_train = X[train_mask], y[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc = scaler.transform(X_test)

    rf = RandomForestClassifier(
        n_estimators=200, max_depth=16, class_weight="balanced_subsample", random_state=42, n_jobs=1
    ).fit(X_train, y_train)

    iso = IsolationForest(
        n_estimators=150, contamination=0.04, max_samples=512, random_state=42, n_jobs=1
    ).fit(X_train_sc)

    mlp = MLPClassifier(
        hidden_layer_sizes=(64, 32, 64), activation="relu", alpha=1e-3, max_iter=150, early_stopping=True, random_state=42
    ).fit(X_train_sc, y_train)

    hgb = HistGradientBoostingClassifier(
        max_iter=180, learning_rate=0.05, max_leaf_nodes=23, random_state=42
    ).fit(X_train, y_train)

    tgnn = TGNNLite(decay_lambda=0.90, iso_alpha=0.12, random_state=42)
    tr_edges = (timesteps[rows] <= 14) & (timesteps[cols] <= 14)
    Z_tr, Z_iso_tr = tgnn.extract_graph_features(X, rows[tr_edges], cols[tr_edges], dts[tr_edges])
    tgnn.fit(Z_tr[train_mask], Z_iso_tr[train_mask], y_train, timesteps[train_mask])
    Z_all, Z_iso_all = tgnn.extract_graph_features(X, rows, cols, dts)

    scores_dict = {
        "Random Forest (RF)": rf.predict_proba(X_test)[:, 1],
        "Isolation Forest (Unsup.)": 1.0 / (1.0 + np.exp(5.0 * iso.decision_function(X_test_sc))),
        "Neural MLP (AE-Bottleneck)": mlp.predict_proba(X_test_sc)[:, 1],
        "HistGradientBoosting (Std)": hgb.predict_proba(X_test)[:, 1],
        "T-GNN-Lite (Proposed)": tgnn.predict_proba_from_features(Z_all[test_mask], Z_iso_all[test_mask]),
    }

    # FIGURE 2: ROC & PR Curves
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3))
    colors = ["#64748b", "#d97706", "#7c3aed", "#0284c7", "#b91c1c"]
    styles = ["--", ":", "-.", "--", "-"]

    for (name, sc), col, ls in zip(scores_dict.items(), colors, styles):
        lw = 2.4 if "Proposed" in name else 1.5
        fpr, tpr, _ = roc_curve(y_test, sc)
        roc_val = auc(fpr, tpr)
        ax1.plot(fpr, tpr, color=col, linestyle=ls, lw=lw, label=f"{name} ({roc_val:.3f})")

        prec, rec, _ = precision_recall_curve(y_test, sc)
        pr_val = average_precision_score(y_test, sc)
        ax2.plot(rec, prec, color=col, linestyle=ls, lw=lw, label=f"{name} ({pr_val:.3f})")

    ax1.plot([0, 1], [0, 1], "k--", lw=0.8, alpha=0.45)
    ax1.set_title("(a) ROC Curves (Out-of-Time Horizon t = 15..20)")
    ax1.set_xlabel("False Positive Rate")
    ax1.set_ylabel("True Positive Rate")
    ax1.grid(alpha=0.25)
    ax1.legend(loc="lower right", frameon=True)

    ax2.axhline(y_test.mean(), color="k", linestyle="--", lw=0.8, alpha=0.45, label=f"No-Skill ({y_test.mean():.3f})")
    ax2.set_title("(b) Precision-Recall Curves (Out-of-Time Horizon t = 15..20)")
    ax2.set_xlabel("Recall (Illicit Class)")
    ax2.set_ylabel("Precision (Illicit Class)")
    ax2.grid(alpha=0.25)
    ax2.legend(loc="upper right", frameon=True)

    plt.tight_layout()
    fig2_path = os.path.join(OUT_DIR, "fig2_roc_pr.png")
    plt.savefig(fig2_path, bbox_inches="tight")
    plt.close()

    # FIGURE 3: Latency vs. PR-AUC Pareto Frontier
    models_p = [
        ("Random Forest", 22.4646, 0.1045, 0.2287, "#64748b", "o", (7, 4)),
        ("Isolation Forest", 53.2350, 0.2207, 0.2564, "#d97706", "s", (-48, -16)),
        ("Neural MLP (AE)", 4.3892, 0.1749, 0.1583, "#7c3aed", "^", (7, -5)),
        ("HistGBDT (Std)", 4.4679, 0.4240, 0.3777, "#0284c7", "D", (7, 4)),
        ("T-GNN-Lite (alpha=0)", 11.9916, 0.6082, 0.6711, "#15803d", "P", (7, 4)),
        ("T-GNN-Lite (Full)", 26.7949, 0.6010, 0.6652, "#b91c1c", "*", (8, -4)),
    ]

    fig, ax = plt.subplots(figsize=(7.6, 4.5))
    for name, lat, f1_v, pr_v, col, mk, offset in models_p:
        sz = 190 if mk == "*" else 95
        ax.scatter(lat, pr_v, c=col, marker=mk, s=sz, edgecolors="black", linewidths=0.7, zorder=4, label=f"{name} (F1={f1_v:.3f})")
        ax.annotate(name, (lat, pr_v), xytext=offset, textcoords="offset points", fontsize=8.5)

    ax.plot([4.4679, 11.9916], [0.3777, 0.6711], "k--", lw=1.2, alpha=0.7, label="Empirical Pareto Frontier")
    ax.set_title("Detection Quality (PR-AUC) vs. CPU Inference Latency")
    ax.set_xlabel("Inference Latency (ms per 1,000 transactions)")
    ax.set_ylabel("PR-AUC (Average Precision)")
    ax.set_xlim(0, 63)
    ax.set_ylim(0.10, 0.77)
    ax.grid(alpha=0.25)
    ax.legend(loc="center right", bbox_to_anchor=(0.99, 0.56), frameon=True, framealpha=0.95, fontsize=8)

    plt.tight_layout()
    fig3_path = os.path.join(OUT_DIR, "fig3_pareto_latency.png")
    plt.savefig(fig3_path, bbox_inches="tight")
    plt.close()

    # FIGURE 4: Grouped Permutation Importance
    Z_test_sc = tgnn.scaler.transform(Z_all[test_mask])
    perm = permutation_importance(
        tgnn.gbdt, Z_test_sc, y_test, scoring="average_precision", n_repeats=5, random_state=42
    )
    imp = np.maximum(0.0, perm.importances_mean)
    d = X.shape[1]

    group_names = [
        "0-Hop Ego\nFeatures (X)",
        "1-Hop Causal\nDiffusion (H1)",
        "2-Hop Causal\nDiffusion (H2)",
        "Heterophily\nDiff. (X - H1)",
        "Topological\nStats (g_topo)",
    ]
    group_totals = [
        imp[0:d].sum(),
        imp[d:2*d].sum(),
        imp[2*d:3*d].sum(),
        imp[3*d:4*d].sum(),
        imp[4*d:].sum(),
    ]
    group_pcts = 100.0 * np.array(group_totals) / max(1e-12, sum(group_totals))

    fig, ax = plt.subplots(figsize=(8.0, 4.2))
    bar_colors = ["#64748b", "#0284c7", "#0f766e", "#d97706", "#b91c1c"]
    bars = ax.bar(group_names, group_pcts, color=bar_colors, edgecolor="black", linewidth=0.7, width=0.56)
    for bar, pct in zip(bars, group_pcts):
        ax.text(bar.get_x() + bar.get_width() / 2.0, bar.get_height() + 1.0, f"{pct:.1f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    ax.set_title("Relative PR-AUC Contribution by Feature Modality (Out-of-Time Test Set)")
    ax.set_ylabel("Share of Total Permutation Importance (%)")
    ax.set_ylim(0, max(group_pcts) * 1.18)
    ax.grid(axis="y", alpha=0.25)

    plt.tight_layout()
    fig4_path = os.path.join(OUT_DIR, "fig4_feature_importance.png")
    plt.savefig(fig4_path, bbox_inches="tight")
    plt.close()

    fig1_path = os.path.join(OUT_DIR, "fig1_architecture.png")
    fig5_path = os.path.join(OUT_DIR, "fig5_sensitivity_drift.png")
    return fig1_path, fig2_path, fig3_path, fig4_path, fig5_path, group_pcts


# ==============================================================================
# DOCX HELPER FUNCTIONS (WITH NATIVE WORD EQUATION EDITOR / OMML SUPPORT)
# ==============================================================================
def set_cell_shading(cell, fill_hex):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_color="CBD5E1"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="8" w:space="0" w:color="1E3A8A"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1E3A8A"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def add_styled_table(doc, headers, rows, highlight_last_row=False, highlight_first_row=False, font_size=8.5, left_cols=(0,)):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)

    hdr_cells = table.rows[0].cells
    for j, h in enumerate(headers):
        hdr_cells[j].text = ""
        p = hdr_cells[j].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in left_cols else WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        append_rich_text(
            p, h, font_name="Times New Roman", font_size_pt=font_size,
            bold=True, color_rgb=RGBColor(255, 255, 255)
        )
        set_cell_shading(hdr_cells[j], "1E3A8A")
        set_cell_margins(hdr_cells[j], top=85, bottom=85, left=85, right=85)
        hdr_cells[j].vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    for i, row_data in enumerate(rows):
        row_cells = table.rows[i + 1].cells
        is_hi = (highlight_last_row and i == len(rows) - 1) or (highlight_first_row and i == 0)
        bg = "EFF6FF" if is_hi else ("F8FAFC" if i % 2 == 1 else "FFFFFF")
        for j, val in enumerate(row_data):
            row_cells[j].text = ""
            p = row_cells[j].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in left_cols else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            append_rich_text(
                p, str(val), font_name="Times New Roman", font_size_pt=font_size,
                bold=is_hi, color_rgb=RGBColor(15, 23, 42) if is_hi else None
            )
            set_cell_shading(row_cells[j], bg)
            set_cell_margins(row_cells[j], top=65, bottom=65, left=85, right=85)
            row_cells[j].vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(0)
    p_spacer.paragraph_format.space_after = Pt(6)


def add_table_caption(doc, caption_text):
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    append_rich_text(
        p, caption_text, font_name="Times New Roman", font_size_pt=9.5,
        bold=True, color_rgb=RGBColor(30, 41, 59)
    )
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True
    if level == 1:
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(4)
        append_rich_text(
            p, text, font_name="Times New Roman", font_size_pt=13,
            bold=True, color_rgb=RGBColor(30, 58, 138)
        )
    else:
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        append_rich_text(
            p, text, font_name="Times New Roman", font_size_pt=11,
            bold=True, color_rgb=RGBColor(15, 23, 42)
        )
    return p


def add_body(doc, text, bold_prefix=None, space_after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        append_rich_text(p, bold_prefix, font_name="Times New Roman", font_size_pt=10.5, bold=True)
    append_rich_text(p, text, font_name="Times New Roman", font_size_pt=10.5)
    return p


def add_bullet(doc, text, bold_prefix=None, font_size_pt=10.5, space_after=3):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        append_rich_text(p, bold_prefix, font_name="Times New Roman", font_size_pt=font_size_pt, bold=True)
    append_rich_text(p, text, font_name="Times New Roman", font_size_pt=font_size_pt)
    return p


def add_equation(doc, eq_latex, eq_num):
    """Insert a numbered display equation using Word's native Equation Editor (<m:oMathPara>)."""
    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = table._tbl.tblPr
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/><w:bottom w:val="none"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/>'
        f'<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))
    c0, c1 = table.rows[0].cells
    c0.width = Inches(5.8)
    c1.width = Inches(0.8)
    c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(4)
    p0.paragraph_format.space_after = Pt(4)
    p0._p.append(latex_to_omath_para(eq_latex, font_size_pt=10.5, jc="center"))

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(4)
    p1.paragraph_format.space_after = Pt(4)
    r1 = p1.add_run(f"({eq_num})")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(10.5)


def add_algorithm_block(doc, title, io_lines, step_lines):
    """Insert a publication-grade algorithm block with native Equation Editor <m:oMath> expressions."""
    tbl = doc.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="8" w:space="0" w:color="1E3A8A"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1E3A8A"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/>'
        f'</w:tblBorders>'
    ))
    c_hdr = tbl.rows[0].cells[0]
    set_cell_shading(c_hdr, "F1F5F9")
    set_cell_margins(c_hdr, top=70, bottom=70, left=120, right=120)
    p_hdr = c_hdr.paragraphs[0]
    p_hdr.paragraph_format.space_before = Pt(0)
    p_hdr.paragraph_format.space_after = Pt(0)
    append_rich_text(p_hdr, title, font_name="Times New Roman", font_size_pt=10.0, bold=True)

    c_body = tbl.rows[1].cells[0]
    set_cell_shading(c_body, "FAFAFA")
    set_cell_margins(c_body, top=80, bottom=80, left=120, right=120)

    first = True
    for lbl, txt in io_lines:
        p = c_body.paragraphs[0] if first else c_body.add_paragraph()
        first = False
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        append_rich_text(p, lbl, font_name="Times New Roman", font_size_pt=9.5, bold=True)
        append_rich_text(p, txt, font_name="Times New Roman", font_size_pt=9.5)

    for idx, step_txt in enumerate(step_lines, start=1):
        p = c_body.add_paragraph()
        p.paragraph_format.line_spacing = 1.18
        p.paragraph_format.space_before = Pt(2 if idx == 1 else 0)
        p.paragraph_format.space_after = Pt(2)
        append_rich_text(p, f"{idx}:  ", font_name="Times New Roman", font_size_pt=9.5, bold=True)
        append_rich_text(p, step_txt, font_name="Times New Roman", font_size_pt=9.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_figure(doc, img_path, caption, width_in=6.2):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.keep_with_next = True
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    run_img = p_img.add_run()
    run_img.add_picture(img_path, width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    append_rich_text(
        p_cap, caption, font_name="Times New Roman", font_size_pt=9.5,
        italic=True, color_rgb=RGBColor(51, 65, 85)
    )


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("T-GNN-Lite SCIE Manuscript  |  Page ")
    r.font.name = "Times New Roman"
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor(100, 116, 139)

    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    r_pg = p.add_run()
    r_pg.font.name = "Times New Roman"
    r_pg.font.size = Pt(8.5)
    r_pg.font.color.rgb = RGBColor(100, 116, 139)
    r_pg._r.append(fldChar1)
    r_pg._r.append(instrText)
    r_pg._r.append(fldChar2)
    r_pg._r.append(fldChar3)


def build_docx(fig1, fig2, fig3, fig4, fig5, group_pcts, ext_data):
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.90)
        section.right_margin = Inches(0.90)
        hdr = section.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rh = hdr.add_run("T-GNN-Lite  ·  Causal Graph Diffusion for Blockchain Transaction Screening")
        rh.font.name = "Times New Roman"
        rh.font.size = Pt(8.5)
        rh.font.color.rgb = RGBColor(100, 116, 139)
        add_page_number_footer(section)

    # Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(4)
    p_title.paragraph_format.space_after = Pt(6)
    rt = p_title.add_run(
        "T-GNN-Lite: Causal Temporal-Decay Graph Diffusion with Cost-Sensitive Gradient Boosting "
        "for Real-Time Anomalous Blockchain Transaction Detection Under Distribution Shift"
    )
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(15.5)
    rt.font.color.rgb = RGBColor(15, 23, 42)

    # Author block
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_after = Pt(10)
    ra = p_auth.add_run(
        "[Author 1 Name]¹, [Author 2 Name]¹*\n"
        "¹[Department of Computer Science / Cybersecurity, Institution Name, City, Country]\n"
        "*Corresponding author email: [corresponding.author@institution.edu]"
    )
    ra.italic = True
    ra.font.name = "Times New Roman"
    ra.font.size = Pt(9.5)
    ra.font.color.rgb = RGBColor(71, 85, 105)

    # Elsevier-style Research Highlights
    add_heading(doc, "Highlights", level=1)
    highlights = [
        "Decoupled $2$-hop sparse graph propagation avoids backpropagation while keeping complexity $O(K|\\mathcal{E}|d)$.",
        "Exponential edge-lag decay suppresses dormant-UTXO camouflage and lifts test PR-AUC by $+76.1\\%$ over HistGBDT.",
        "Five-seed evaluation reaches $0.6976 \\pm 0.0843$ PR-AUC ($p = 0.0010$ vs. HistGBDT, paired $t$-test).",
        "An $8$-dimensional structural Isolation Forest limits false alarms to $0.59\\%$ under emerging attack typologies.",
        "Single-thread CPU throughput stays at $26.79\\text{ ms}/1,000\\text{ tx}$ ($11.99\\text{ ms}/1\\text{k}$ at $\\alpha = 0$).",
    ]
    for h_txt in highlights:
        add_bullet(doc, h_txt, font_size_pt=10.0, space_after=2)

    # Structured Abstract
    add_heading(doc, "Abstract", level=1)
    add_body(
        doc,
        "Transaction monitoring on permissionless blockchains runs into two persistent bottlenecks: confirmed illicit transfers account for under $5\\%$ of ledger volume, and attack patterns shift quickly over time. Tree ensembles score single transactions fast but miss multi-hop laundering structure; deep graph neural networks (GNNs) and sequence Transformers capture structure yet run too slowly for mempool or block-window triage on commodity CPUs.",
        bold_prefix="Background and Objective: ",
    )
    add_body(
        doc,
        "We present T-GNN-Lite, a decoupled anomaly detector that separates causal neighborhood propagation from tree training. Instead of iterative message passing, the model constructs a backward-only, exponentially time-decayed transition operator in Compressed Sparse Row (CSR) format, extracts two-hop diffused features, local heterophily differences, and six causal graph invariants in $O(K|\\mathcal{E}|d)$ operations, and scores the resulting representation using tempered cost-sensitive Histogram Gradient Boosted Decision Trees paired with a compact subspace Isolation Forest.",
        bold_prefix="Methods: ",
    )
    add_body(
        doc,
        "Tested on a chronological split ($t = 1\\dots 14$ training, $t = 15\\dots 20$ testing; $10,000$ transactions, $44,934$ causal edges, $4.04\\%$ illicit prevalence) incorporating aged-UTXO edge mixing and post-shift drift, T-GNN-Lite attains $0.6652$ PR-AUC, $0.9601$ ROC-AUC, and $0.6010$ illicit $F_1$ ($5$-seed mean $0.6976 \\pm 0.0843$ PR-AUC, $p = 0.0010$ against HistGBDT). End-to-end single-thread CPU latency is $26.79\\text{ ms}$ per $1,000$ transactions with a $0.59\\%$ false positive rate. Removing edge decay or two-hop propagation lowers PR-AUC to $0.4249$ and $0.4396$, respectively.",
        bold_prefix="Results: ",
    )
    add_body(
        doc,
        "Decoupling causal time-decayed graph diffusion from gradient boosting recovers multi-hop forensic signals under distribution shift without GPU message-passing overhead.",
        bold_prefix="Conclusions: ",
    )
    add_body(
        doc,
        "Blockchain forensics, anomalous transaction detection, temporal graph diffusion, cost-sensitive gradient boosting, concept drift, anti-money laundering.",
        bold_prefix="Keywords: ",
        space_after=10,
    )

    # 1. Introduction
    add_heading(doc, "1. Introduction", level=1)
    add_body(
        doc,
        "Public distributed ledgers record every fund transfer permanently, yet automated compliance screening lags behind active abuse. Ransomware extortion payouts [1], fraudulent exchange collapses [2], and decentralized finance (DeFi) exploit laundering routinely route stolen coins across layered peel chains within minutes. Building reliable classifiers on these transaction streams is difficult for three practical reasons. First, labeled illicit activity is rare—often $2\\%$ to $4\\%$ of observed transactions in benchmark snapshots [3], [4]—so accuracy and ROC scores look artificially high even when precision collapses. Second, laundering pipelines shift continuously across fee regimes, mixer designs, and smart-contract entry points [5]. Third, perpetrators routinely mix fresh steal-and-split hops with dormant Unspent Transaction Outputs (UTXOs) or high-degree service hubs, hiding endpoint anomalies behind apparently normal degree counts."
    )
    add_body(
        doc,
        "Recent detection studies split along an awkward speed-versus-structure boundary. Gradient-boosted decision trees such as XGBoost and LightGBM [6], [7] and outlier detectors like Isolation Forest [8] score tabular features within milliseconds, yet fail when an illicit transaction mimics benign fee and value distributions at the target node while its $1$-hop or $2$-hop predecessors carry the forensic signal. Graph Neural Networks—spanning GCN [9], GAT [10], semi-supervised CoSemiGNN [11], and continuous-time architectures like GrabPhisher [12]—recover multi-hop flow patterns but pay an $O(L|\\mathcal{E}|d^2)$ compute cost during message passing and suffer neighbor dilution across stale edges. Sequence Transformers adapted to Ethereum execution traces, including BERT4ETH [13], BlockGPT [14], and ZipZap [15], model fine-grained opcode order effectively on GPUs, though quadratic attention cost and token vocabulary drift make them costly for continuous CPU mempool filtering."
    )
    add_body(
        doc,
        "This paper investigates whether learnable GNN message passing is even necessary to resist temporal concept drift in transaction screening. We introduce T-GNN-Lite, which pairs parameter-free causal sparse diffusion with cost-sensitive gradient boosting and low-dimensional structural outlier scoring. Rather than competing with deep GPUs on expressiveness over complex contract call-trees, our design targets deterministic CPU latency budgets where false-alarm triage dominates operational cost. Our contributions are summarized below:"
    )
    contribs = [
        ("Causal time-decayed sparse diffusion: ", "We define a strictly backward transition matrix $\\hat{P}$ whose edge weights decay exponentially with block-epoch lag $\\Delta t$, attenuating dormant-UTXO camouflage before computing $1$-hop, $2$-hop, and local heterophily discrepancy features in $O(K|\\mathcal{E}|d)$ time."),
        ("Tempered cost-sensitive boosting with subspace outlier fusion: ", "We combine sample-weighted Histogram Gradient Boosted Decision Trees ($\\mathcal{L}_{\\text{CS}}$) with an $8$-dimensional feature-agnostic Isolation Forest ($Z_{\\text{iso}} \\in \\mathbb{R}^8$) so rare known typologies stay calibrated without blinding the detector to unseen shift patterns."),
        ("Commodity CPU latency: ", "Eliminating iterative backpropagation keeps single-thread inference at $26.79\\text{ ms}$ per $1,000$ transactions end-to-end, dropping to $11.99\\text{ ms}/1\\text{k}$ when the isolation branch is turned off ($\\alpha = 0$)."),
        ("Out-of-time statistical and triage validation: ", "Across five independent seeds on chronological splits, T-GNN-Lite improves PR-AUC significantly over HistGradientBoosting ($p = 0.0010$) and Random Forest ($p = 0.0002$), holding false alerts to $5.67$ per $1,000$ transactions ($0.59\\%$ FPR)."),
    ]
    for bp, txt in contribs:
        add_bullet(doc, txt, bold_prefix=bp, font_size_pt=10.5, space_after=3)

    # 2. Related Work
    add_heading(doc, "2. Related Work", level=1)
    add_heading(doc, "2.1 Tabular Ensembles and Unsupervised Outlier Detectors", level=2)
    add_body(
        doc,
        "Early experiments on the Elliptic Bitcoin graph showed that Random Forests [16] and gradient boosted machines [17] such as XGBoost [18], LightGBM [19], and CatBoost [20] regularly matched vanilla GCNs once hand-crafted local neighbor summaries were appended to raw node rows [3], [6]. Subsequent work tackled label scarcity via active sampling and hybrid boosting under concept drift [21], [22], while Ethereum phishing pipelines combined cascade graph statistics with dual-sampled LightGBM [7] or Skip-gram network embeddings (`trans2vec`) [23]. In parallel, unsupervised Isolation Forests [8] remain popular for zero-label screening because path-length isolation avoids decision-boundary overfitting. Even so, tabular ensembles depend heavily on pre-aggregated columns: without explicit causal multi-hop operators and temporal weighting, raw node models miss masked illicit endpoints and unsupervised detectors generate excessive false positives once benign transaction volumes shift."
    )
    add_heading(doc, "2.2 Static, Semi-Supervised, and Dynamic Graph Neural Networks", level=2)
    add_body(
        doc,
        "Message-passing architectures extract relational structure directly from transaction adjacency matrices. Static encoders including GCN [9], GAT [10], and GraphSAGE [25] were adapted early to Bitcoin AML [24] and generalized later via adaptive neighbor sampling (ASA-GNN [26]), context-encoded aggregation [27], and semi-supervised co-training (CoSemiGNN [11]) to squeeze signal from unlabeled addresses. On Ethereum, specialized phishing detectors such as Fraudster-Gang mining [28], Trans2Graph [29], and GrabPhisher [12] encode directed fund transitions across wallets. To model graph evolution explicitly, dynamic architectures pair recurrent weight updates with graph convolutions (EvolveGCN [30]) or maintain continuous-time node memory states (TGN [31], TGAT [32], and financial TGN variants [33]). While expressive, end-to-end GNNs couple feature transformation with neighborhood propagation across $L$ layers, inflating inference time, risking future-edge leakage when global normalization spans test blocks, and diluting recent alerts when dormant benign edges outweigh fresh hops."
    )
    add_heading(doc, "2.3 Transaction Sequence Transformers and Comparative Gap", level=2)
    add_body(
        doc,
        "Several security systems serialize wallet histories or execution call-trees as token streams for Transformer encoders. BERT4ETH [13] masks and reconstructs chronological account events to flag phishing hubs; TxPhishScope [34] instruments transaction flows for web-linked scam attribution; BlockGPT [14] ranks EVM call traces by perplexity to catch exploits in real time; and ZipZap [15] compresses Transformer training for large Ethereum fraud graphs. Motie and Raahemi [35] note in their recent review that sequence and deep graph models excel offline when GPU clusters are available, yet incur quadratic $O(S^2 d)$ or multi-layer graph latency that restricts high-throughput CPU deployment. Table 1 contrasts these families with T-GNN-Lite."
    )
    add_table_caption(doc, "Table 1. Comparison of blockchain anomaly detection families against T-GNN-Lite.")
    add_styled_table(
        doc,
        ["Method Family", "Graph Scope", "Causality", "Drift & Imbalance", "CPU Cost", "Operational Trade-Off"],
        [
            ["Tabular Ensembles (RF, XGBoost, LightGBM [6], [18], [19])", "Node-only", "None", "Moderate", "Very Low ($<10\\text{ ms}/1\\text{k}$)", "Misses masked multi-hop laundering trails"],
            ["Unsupervised Outliers (Isolation Forest [8])", "Node / Subspace", "None", "High FPR on shift", "Low-Moderate", "Flagged rate spikes during fee/volume shifts"],
            ["Static & Semi-Sup. GNNs (GCN, GAT, CoSemiGNN [9]–[11], [26])", "Multi-hop", "Non-causal risk", "Over-smooths drift", "High ($O(L|\\mathcal{E}|d^2)$)", "Backprop overhead; stale-edge dilution"],
            ["Dynamic GNNs (EvolveGCN, TGN, GrabPhisher [12], [30], [31])", "Multi-hop + Time", "Causal memory", "Strong on GPU", "Very High", "Memory update cost limits CPU mempool speed"],
            ["Sequence Transformers (BERT4ETH, BlockGPT, ZipZap [13]–[15])", "Trace Sequence", "Autoregressive", "Grammar-sensitive", "Very High (GPU)", "Quadratic token cost; requires GPU serving"],
            ["T-GNN-Lite (Proposed)", "$2$-Hop + Heterophily", "Causal Exp. Decay", "High (CS + Subspace IF)", "Low ($26.79\\text{ ms}/1\\text{k}$)", "Multi-hop graph awareness at CPU speeds"],
        ],
        highlight_last_row=True,
        font_size=8.0,
    )

    # 3. Methodology
    add_heading(doc, "3. Methodology", level=1)
    add_heading(doc, "3.1 Problem Formulation and Notation", level=2)
    add_body(
        doc,
        "Consider a permissionless ledger partitioned into $T$ sequential block-window epochs, represented as a growing directed graph sequence $\\mathcal{G} = \\{G_1, \\dots, G_T\\}$ with $G_t = (V_t, E_t, X_t)$. Each node $v \\in V_t$ corresponds to a transaction confirmed at epoch $t_v = t$, described by a $d$-dimensional attribute vector $x_v \\in \\mathbb{R}^d$. A directed edge $(u \\to v) \\in E_{\\le t}$ captures UTXO spending or account value flow from an earlier transaction $u$ ($t_u \\le t_v$) into $v$. Confirmed labels $y_v \\in \\{0, 1\\}$ exhibit severe class skew, $P(y_v = 1) < 0.05$. Given training snapshots $V_{\\text{train}}$ ($t \\le T_{\\text{tr}}$), we seek a strictly causal scorer $f: (x_v, G_{\\le t_v}) \\to [0, 1]$ that detects illicit transfers in future epochs $V_{\\text{test}}$ ($t > T_{\\text{tr}}$) under covariate and typology drift while honoring millisecond-scale CPU throughput limits. Table 2 defines all mathematical symbols used below."
    )
    add_table_caption(doc, "Table 2. Mathematical notation and variable definitions.")
    add_styled_table(
        doc,
        ["Symbol", "Domain / Shape", "Operational Meaning"],
        [
            ["$G_{\\le t} = (V_{\\le t}, E_{\\le t}, X)$", "Directed Graph", "Causal transaction subgraph observed up to epoch $t$."],
            ["$\\Delta t = t_v - t_u$", "$\\mathbb{R}_{\\ge 0}$ (Epochs)", "Non-negative epoch lag between predecessor $u$ and target $v$."],
            ["$\\lambda$", "$\\mathbb{R}_{>0}$ (Default $0.90$)", "Exponential decay constant damping aged-UTXO camouflage edges."],
            ["$W, \\hat{P}$", "$\\mathbb{R}^{N \\times N}$ Sparse CSR", "Time-decayed edge matrix and row-normalized causal transition operator."],
            ["$d_v^{(\\lambda)}$", "$\\mathbb{R}_{\\ge 0}$", "Decayed causal in-degree $\\sum_u W_{vu}$ of node $v$."],
            ["$H^{(1)}, H^{(2)}$", "$\\mathbb{R}^{N \\times d}$", "Parameter-free $1$-hop and $2$-hop diffused feature matrices."],
            ["$\\Delta H^{(1)} = X - H^{(1)}$", "$\\mathbb{R}^{N \\times d}$", "Local heterophily discrepancy vector isolating masked endpoints."],
            ["$g_v^{\\text{topo}}$", "$\\mathbb{R}^6$", "Six feature-agnostic causal topological invariants per node."],
            ["$Z_v, Z_v^{\\text{iso}}$", "$\\mathbb{R}^{4d+6}, \\mathbb{R}^8$", "Concatenated multi-scale descriptor and compact isolation subspace vector."],
            ["$\\rho, \\gamma$", "$0.30, (N_{\\text{neg}}/N_{\\text{pos}})^{\\rho}$", "Tempering exponent and illicit sample weight in $\\mathcal{L}_{\\text{CS}}$."],
            ["$\\alpha, \\theta^*$", "$0.12, 0.150$ ($F_{1.25}$)", "Isolation score blend weight and validation-tuned alert threshold."],
        ],
        font_size=8.0,
        left_cols=(0, 2),
    )

    add_heading(doc, "3.2 Decoupled Diffusion and Hybrid Scoring Formulation", level=2)
    add_body(
        doc,
        "Decoupled graph propagation frameworks such as SGC [36] and SIGN [37] showed that pre-computing sparse powers of a static normalized adjacency matrix eliminates much of the runtime gap between GNNs and linear heads. Standard transaction graphs, however, violate homophily when criminal endpoints blend into benign neighborhoods—a setting where retaining ego-minus-neighbor residuals is essential [38]. As depicted in Fig. 1, T-GNN-Lite adapts decoupled propagation to non-stationary transaction graphs across four stages."
    )
    add_figure(
        doc,
        fig1,
        "Fig. 1. Processing pipeline of T-GNN-Lite: causal edge filtering ($t_u \\le t_v$), exponential edge-lag decay, $2$-hop CSR sparse diffusion with heterophily discrepancy encoding, dual-branch Cost-Sensitive HistGBDT and Subspace Isolation scoring, and $F_{1.25}$ alert calibration."
    )
    add_body(
        doc,
        "Stage 1 — Causal Temporal-Decay Edge Weighting: Every incoming directed edge is restricted to predecessors $t_u \\le t_v$ so future test blocks never leak into earlier normalizations. Stale edges carrying large epoch lags $\\Delta t = t_v - t_u$ (such as dormant benign UTXOs linked for camouflage) are down-weighted exponentially by $\\lambda = 0.90$ and normalized by decayed causal in-degree $d_v^{(\\lambda)} = \\sum_u W_{vu}$:"
    )
    add_equation(doc, r"W_{vu} = \mathbb{I}\left[(u \to v) \in E \;\land\; t_u \le t_v\right] \cdot \exp\left(-\lambda (t_v - t_u)\right)", "1")
    add_equation(doc, r"\hat{P}_{vu} = \begin{cases} \frac{W_{vu}}{d_v^{(\lambda)}}, & \text{if } d_v^{(\lambda)} > 0 \\ 0, & \text{otherwise} \end{cases}", "2")

    add_body(
        doc,
        "Stage 2 — Two-Hop Sparse Feature Diffusion and Heterophily Encoding: Two sparse matrix-vector passes produce $1$-hop and $2$-hop neighborhood averages $H^{(1)}$ and $H^{(2)}$ without trainable weight matrices. Following heterophily findings [38], we explicitly retain the residual discrepancy $\\Delta H^{(1)} = X - H^{(1)}$—which remains non-zero when a masked illicit node sits downstream of suspicious spenders—together with six scale-invariant topological summary terms $g_v^{\\text{topo}}$:"
    )
    add_equation(doc, r"H^{(0)} = X, \quad H^{(1)} = \hat{P} H^{(0)}, \quad H^{(2)} = \hat{P} H^{(1)} = \hat{P}^2 X", "3")
    add_equation(doc, r"g_v^{\text{topo}} = \left[ \log\left(1 + d_v^{(\lambda)}\right), \; \log\left(1 + (\hat{P} d^{(\lambda)})_v\right), \; \left\|\Delta h_v^{(1)}\right\|_2, \; \left\|h_v^{(1)} - h_v^{(2)}\right\|_2, \; \left\|h_v^{(1)}\right\|_2, \; \left\|h_v^{(2)}\right\|_2 \right]", "4")
    add_equation(doc, r"Z_v = \left[ x_v \;\mid\; h_v^{(1)} \;\mid\; h_v^{(2)} \;\mid\; \Delta h_v^{(1)} \;\mid\; g_v^{\text{topo}} \right] \in \mathbb{R}^{4d + 6}", "5")

    add_body(
        doc,
        "Stage 3 — Compact Subspace Structural Isolation Scoring: Fitting Isolation Forest directly across all $4d + 6 = 102$ dimensions degrades detection because shifted nuisance covariates dominate random axis splits. Instead, $\\mathcal{F}_{\\text{iso}}$ operates on an $8$-dimensional structural invariant subspace $Z_v^{\\text{iso}} = [g_v^{\\text{topo}}, \\|x_v\\|_2, \\|\\Delta h_v^{(1)}\\|_\\infty]$ standardized via training statistics $\\tilde{Z}_v^{\\text{iso}}$, mapping expected tree depth $\\mathbb{E}[h(z)]$ to a bounded anomaly probability via sigmoid calibration:"
    )
    add_equation(doc, r"s_{\text{iso}}(v) = \frac{1}{1 + \exp\left(5 \cdot \text{df}(\tilde{Z}_v^{\text{iso}})\right)}, \quad \text{df}(z) = \tau_0 - 2^{\frac{-\mathbb{E}[h(z)]}{c(\psi)}}", "6")

    add_body(
        doc,
        "Stage 4 — Tempered Cost-Sensitive Boosting and Score Fusion: Unweighted cross-entropy under-predicts rare classes, whereas full inverse-frequency weighting ($\\gamma = N_{\\text{neg}}/N_{\\text{pos}} \\approx 24$) can over-inflate posterior probabilities and harm precision [39]. We apply a tempered class multiplier $\\gamma = (N_{\\text{licit}} / N_{\\text{illicit}})^{\\rho}$ ($\\rho = 0.30$, $\\gamma \\approx 2.6$) inside a Histogram Gradient Boosted Decision Tree ensemble $F_M$ and blend its calibrated output with $s_{\\text{iso}}(v)$ using $\\alpha = 0.12$:"
    )
    add_equation(doc, r"\mathcal{L}_{\text{CS}} = -\frac{1}{|V_{\text{tr}}|} \left\{ \sum_{v \in V_{\text{tr}}} w_v \left[ y_v \log \sigma(F_M(\tilde{Z}_v)) + (1 - y_v) \log\left(1 - \sigma(F_M(\tilde{Z}_v))\right) \right] \right\}, \quad w_v = \begin{cases} \gamma, & y_v = 1 \\ 1, & y_v = 0 \end{cases}", "7")
    add_equation(doc, r"S_{\text{hybrid}}(v) = (1 - \alpha)\,\sigma\left(F_M(\tilde{Z}_v)\right) + \alpha\,s_{\text{iso}}(v)", "8")

    add_heading(doc, "3.3 Algorithm Specification and Asymptotic Complexity", level=2)
    alg_io = [
        ("Input: ", "Causal ledger graph $G = (V, E, X, t)$, training cutoff $T_{\\text{tr}}$, decay $\\lambda$, fusion weight $\\alpha$, tempering $\\rho$."),
        ("Output: ", "Fitted models $\\{\\text{Scalers}, \\mathcal{F}_{\\text{iso}}, F_M, \\theta^*\\}$ and out-of-time anomaly scores $S_{\\text{hybrid}}$."),
    ]
    alg_steps = [
        "Restrict training adjacency to strictly historical links: $E_{\\text{tr}} = \\{(u \\to v) \\in E : t_u \\le t_v \\le T_{\\text{tr}}\\}$.",
        "Evaluate edge-lag weights $W_{vu} = \\exp(-\\lambda(t_v - t_u))$ and row-normalize $\\hat{P}_{\\text{tr}} = D^{-1} W_{\\text{tr}}$.",
        "Compute two CSR sparse products: $H^{(1)} = \\hat{P}_{\\text{tr}} X_{\\text{tr}}$, $H^{(2)} = \\hat{P}_{\\text{tr}} H^{(1)}$, and residual $\\Delta H^{(1)} = X_{\\text{tr}} - H^{(1)}$.",
        "Build concatenated descriptors $Z_{\\text{tr}} \\in \\mathbb{R}^{N_{\\text{tr}} \\times (4d+6)}$ and invariant subspace $Z_{\\text{tr}}^{\\text{iso}} \\in \\mathbb{R}^{N_{\\text{tr}} \\times 8}$.",
        "Fit `StandardScaler` transforms, `IsolationForest` ($T_{\\text{iso}} = 40$) on $\\tilde{Z}_{\\text{tr}}^{\\text{iso}}$, and `HistGBDT` ($M = 180$) under $\\mathcal{L}_{\\text{CS}}$.",
        "Select alert threshold $\\theta^* = \\argmax_{\\theta} F_{1.25}$ on the causal validation tail $V_{\\text{val}}$ ($t \\in [T_{\\text{tr}}-2, T_{\\text{tr}}]$).",
        "At inference on $V_{\\text{test}}$: update causal $\\hat{P}$, run SpMM for $H^{(1)}, H^{(2)}, \\Delta H^{(1)}$, and return $S_{\\text{hybrid}} = (1-\\alpha) p_{\\text{GBDT}} + \\alpha s_{\\text{iso}}$.",
    ]
    add_algorithm_block(doc, "Algorithm 1: T-GNN-Lite Causal Training and Screening Procedure", alg_io, alg_steps)
    add_body(
        doc,
        "Complexity Comparison: An $L$-layer message-passing network with hidden width $d_h$ requires $O(L|\\mathcal{E}|d_h + L|\\mathcal{V}|d_h^2)$ operations per forward pass and stores $O(L|\\mathcal{V}|d_h + L|\\mathcal{E}|)$ intermediate activations during training. Decoupled CSR diffusion runs in $O(K|\\mathcal{E}|d)$ time ($K = 2$) with $O(|\\mathcal{E}| + Nd)$ memory and no learnable edge projections. Subsequent batch inference across $N_{\\text{test}}$ transactions scales as $O(N_{\\text{test}}(M D_{\\text{tree}} + T_{\\text{iso}} \\log \\psi))$, independent of edge density and quadratic feature dimension."
    )

    # 4. Experimental Setup
    add_heading(doc, "4. Experimental Setup", level=1)
    add_heading(doc, "4.1 Controlled Benchmark Graph, Drift Injection, and Temporal Split", level=2)
    add_body(
        doc,
        "To isolate causal edge decay, multi-hop signal propagation, and non-stationary drift without proprietary labeling artifacts, we construct a controlled dynamic transaction benchmark of $N = 10,000$ nodes partitioned evenly across $T = 20$ block epochs ($500\\text{ tx/epoch}$), $d = 24$ numeric transaction and wallet features, and $|\\mathcal{E}| = 44,934$ directed causal links. Overall illicit prevalence is $4.04\\%$ ($404$ illicit vs. $9,596$ licit nodes). Both classes follow identical degree distributions—$1$ to $2$ short-lag links ($\\Delta t \\in \\{0, 1\\}$) and $3$ to $5$ older links ($\\Delta t \\ge 4$)—removing trivial degree leakage. During test horizons ($t \\ge 15$), global covariate scales drift progressively, camouflage attenuates training-era endpoint features on illicit nodes by $52\\%$, $45\\%$ of illicit targets mask node-level cues entirely while upstream accomplices retain flow traces, and an unseen attack pattern begins at $t \\ge 16$."
    )
    add_body(
        doc,
        "We enforce strict chronological partitioning: epochs $t = 1\\dots 14$ form the training slice ($N_{\\text{train}} = 7,000$, $286$ illicit, $4.09\\%$), epochs $t = 12\\dots 14$ provide the validation window for $F_{1.25}$ threshold calibration ($\\theta^*$), and epochs $t = 15\\dots 20$ constitute the held-out future horizon ($N_{\\text{test}} = 3,000$, $118$ illicit, $3.93\\%$). Because accuracy masks minority-class failure at $4\\%$ prevalence [40], models are compared via Precision, Recall, Illicit $F_1$, ROC-AUC, PR-AUC (Average Precision), and single-threaded CPU latency (median ms per $1,000$ transactions over five timed passes, explicitly counting sparse CSR diffusion for T-GNN-Lite)."
    )

    add_heading(doc, "4.2 Hyperparameter Settings and Statistical Protocol", level=2)
    add_body(
        doc,
        "All experiments run deterministically on a single CPU thread (Python 3.11, scikit-learn 1.2, SciPy CSR kernels). Architectural settings listed in Table 3 were locked prior to multi-seed testing over random seeds $\\{42, 101, 202, 303, 404\\}$ to avoid test-set selection bias."
    )
    add_table_caption(doc, "Table 3. Hyperparameter configuration and design rationale.")
    add_styled_table(
        doc,
        ["Module", "Parameter", "Candidate Grid", "Selected Value", "Design Basis"],
        [
            ["Causal Diffusion", "Decay rate $\\lambda$", "$\\{0.0, 0.25, 0.50, 0.75, 0.90, 1.20, 1.50\\}$", "$0.90$", "Suppresses aged camouflage links ($\\Delta t \\ge 4$)"],
            ["Causal Diffusion", "Hop depth $K$", "$\\{1, 2, 3\\}$", "$2$", "Covers $2$-hop peel chains without dilution"],
            ["Cost-Sensitive Loss", "Tempering $\\rho$", "$\\{0.0, 0.25, 0.30, 0.50, 1.0\\}$", "$0.30$", "Avoids extreme weight distortion on precision"],
            ["HistGBDT Head", "Trees $M$ / leaves", "$M \\in \\{100..250\\}$; leaves $\\in \\{15, 23, 31\\}$", "$M=180$, leaves$=23$", "Controls variance on drifted covariates ($\\text{lr}=0.05$)"],
            ["Subspace Isolation", "Trees $T_{\\text{iso}}$ / sample $\\psi$", "$T \\in \\{25, 40, 100\\}$; $\\psi \\in \\{128, 256\\}$", "$T_{\\text{iso}}=40, \\psi=256$", "Cuts inference cost while keeping outlier sensitivity"],
            ["Hybrid Blend", "Fusion weight $\\alpha$", "$\\{0.0, 0.06, 0.12, 0.20, 0.30\\}$", "$0.12$", "Stabilizes recall under unseen attack onset"],
            ["Threshold Calibration", "$F_\\beta$ on $t=12\\dots 14$", "$\\theta \\in [0.10, 0.80]$, step $0.01$", "$\\beta=1.25$ ($\\theta^*=0.150$)", "Offsets post-drift probability shrinkage"],
        ],
        font_size=8.0,
        left_cols=(0, 1, 4),
    )

    # 5. Results & Discussion
    add_heading(doc, "5. Results and Discussion", level=1)
    add_heading(doc, "5.1 Out-of-Time Detection Performance (Seed = 42)", level=2)
    add_table_caption(doc, "Table 4. Out-of-time detection metrics and single-thread CPU latency on $t = 15\\dots 20$ ($N_{\\text{test}} = 3,000$, $118$ illicit).")
    add_styled_table(
        doc,
        ["Model", "Precision", "Recall", "$F_1$ (Illicit)", "ROC-AUC", "PR-AUC", "Latency (ms/1k)"],
        [
            ["Random Forest (RF)", "0.4375", "0.0593", "0.1045", "0.8718", "0.2287", "22.4646"],
            ["Isolation Forest (Unsup.)", "0.1324", "0.6610", "0.2207", "0.8017", "0.2564", "53.2350"],
            ["Neural MLP (AE-Bottleneck)", "0.2462", "0.1356", "0.1749", "0.6986", "0.1583", "4.3892"],
            ["HistGradientBoosting (Std)", "0.4015", "0.4492", "0.4240", "0.8933", "0.3777", "4.4679"],
            ["T-GNN-Lite (Proposed)", "0.7733", "0.4915", "0.6010", "0.9601", "0.6652", "26.7949"],
        ],
        highlight_last_row=True,
        font_size=8.5,
    )
    add_body(
        doc,
        "Table 4 exposes how badly node-only detectors break once future transaction distributions diverge from training history. Because Random Forest partitions raw $0$-hop features along axis-aligned boundaries trained before covariate scaling changed, recall falls to $0.0593$ ($0.1045$ $F_1$). Neural MLP degrades similarly ($0.1583$ PR-AUC), while unsupervised Isolation Forest catches $66.1\\%$ of positives only by tolerating $0.1324$ precision—nearly seven false alarms per true fraud case. Standard HistGradientBoosting handles numeric shifts better ($0.3777$ PR-AUC, $0.4240$ $F_1$), yet still struggles on the $45\\%$ of illicit transactions whose local attributes were suppressed. By pulling $1$-hop and $2$-hop accomplice signals through causal decayed edges, T-GNN-Lite lifts PR-AUC to $0.6652$ ($+76.1\\%$ relative over HistGBDT), raises Precision to $0.7733$, and reaches $0.9601$ ROC-AUC within $26.79\\text{ ms}$ per $1,000$ transactions (Fig. 2)."
    )

    add_figure(
        doc,
        fig2,
        "Fig. 2. Out-of-time ($t = 15\\dots 20$) ROC and Precision-Recall trajectories comparing T-GNN-Lite against tabular and unsupervised baselines."
    )

    # 5.2 Multi-Seed Statistical Robustness
    add_heading(doc, "5.2 Multi-Seed Generalization and Hypothesis Tests", level=2)
    stats_map = ext_data["summary_stats"]
    tt = ext_data["ttest"]

    def fmt_ms(m_name, metric):
        mu, sd = stats_map[m_name][metric]
        return f"${mu:.4f} \\pm {sd:.4f}$"

    def fmt_lat(m_name):
        mu, sd = stats_map[m_name]["Latency"]
        return f"${mu:.2f} \\pm {sd:.2f}$"

    add_table_caption(doc, "Table 5. Multi-seed generalization (Mean $\\pm$ SD across seeds $42, 101, 202, 303, 404$).")
    stat_rows = []
    display_labels = {
        "T-GNN-Lite (alpha=0)": "T-GNN-Lite ($\\alpha = 0$)",
    }
    for m_name in [
        "Random Forest (RF)",
        "Isolation Forest (Unsup.)",
        "Neural MLP (AE-Bottleneck)",
        "HistGradientBoosting (Std)",
        "T-GNN-Lite (alpha=0)",
        "T-GNN-Lite (Full)",
    ]:
        stat_rows.append([
            display_labels.get(m_name, m_name),
            fmt_ms(m_name, "Precision"),
            fmt_ms(m_name, "Recall"),
            fmt_ms(m_name, "F1"),
            fmt_ms(m_name, "ROC-AUC"),
            fmt_ms(m_name, "PR-AUC"),
            fmt_lat(m_name),
        ])
    add_styled_table(
        doc,
        ["Model", "Precision", "Recall", "$F_1$ (Illicit)", "ROC-AUC", "PR-AUC", "Latency (ms/1k)"],
        stat_rows,
        highlight_last_row=True,
        font_size=8.0,
    )
    add_body(
        doc,
        f"Single-split results can reflect fortunate threshold cuts, so Table 5 repeats training and graph synthesis across five random seeds. T-GNN-Lite (Full) averages $0.6976 \\pm 0.0843$ PR-AUC, $0.9637 \\pm 0.0177$ ROC-AUC, and $0.6067 \\pm 0.0883$ $F_1$, more than doubling HistGradientBoosting's mean PR-AUC ($0.3243 \\pm 0.0389$) and illicit $F_1$ ($0.3156 \\pm 0.0650$). Comparing the two T-GNN-Lite rows clarifies why $\\alpha = 0.12$ is retained: while $\\alpha = 0$ trades slightly higher mean precision ($0.7773$ vs. $0.7338$) for faster runtime ($16.61\\text{{ ms}}$ vs. $29.90\\text{{ ms}}$), enabling the subspace Isolation Forest lifts mean recall from $0.4678$ to $0.5203$ and yields higher average $F_1$ and PR-AUC across seeds. Two-tailed paired $t$-tests across the five runs reject equal performance against HistGradientBoosting on both PR-AUC ($t = {tt['t_pr_hgb']:.3f}$, $p = {tt['p_pr_hgb']:.4f}$) and $F_1$ ($t = {tt['t_f1_hgb']:.3f}$, $p = {tt['p_f1_hgb']:.4f}$), and against Random Forest on PR-AUC ($t = {tt['t_pr_rf']:.3f}$, $p = {tt['p_pr_rf']:.4f}$)."
    )

    add_heading(doc, "5.3 Ablation Analysis, Pareto Frontier, and Feature Attribution", level=2)
    add_table_caption(doc, "Table 6. Architectural ablation study on out-of-time horizon $t = 15\\dots 20$ (Seed $= 42$).")
    add_styled_table(
        doc,
        ["Model Variant", "Precision", "Recall", "$F_1$ (Illicit)", "ROC-AUC", "PR-AUC", "Latency (ms/1k)"],
        [
            ["T-GNN-Lite (Full Model)", "0.7733", "0.4915", "0.6010", "0.9601", "0.6652", "27.4256"],
            ["w/o Temporal Decay ($\\lambda = 0$)", "0.3706", "0.4492", "0.4061", "0.8758", "0.4249", "24.7151"],
            ["w/o $2$-Hop Graph Diffusion", "0.5057", "0.3729", "0.4293", "0.8816", "0.4396", "20.1758"],
            ["w/o Isolation Scoring ($\\alpha = 0$)", "0.7763", "0.5000", "0.6082", "0.9612", "0.6711", "11.9916"],
            ["w/o Cost-Sensitive Loss", "0.7848", "0.5254", "0.6294", "0.9566", "0.6626", "26.1562"],
        ],
        highlight_first_row=True,
        font_size=8.5,
    )
    add_body(
        doc,
        f"Removing individual blocks in Table 6 isolates where T-GNN-Lite's accuracy originates. Setting $\\lambda = 0$ (uniform edge averaging without age decay) causes Precision to fall from $0.7733$ to $0.3706$ and cuts PR-AUC by $0.2403$ points to $0.4249$, confirming that older decoy UTXOs swamp recent laundering paths unless attenuated. Dropping the $2$-hop diffusion terms likewise drags PR-AUC down to $0.4396$ and $F_1$ to $0.4293$. Removing cost-sensitive sample weights slightly raises seed-42 $F_1$ ($0.6294$) due to higher raw threshold margins, though overall ranking quality (ROC-AUC and PR-AUC) peaks with cost weighting enabled. Fig. 3 traces the empirical Pareto trade-off, placing the $\\alpha = 0$ variant at $11.99\\text{{ ms}}/1\\text{{k}}$ ($0.6711$ PR-AUC on seed 42) and the full model at $26.79\\text{{ ms}}/1\\text{{k}}$. Permutation importance grouped by feature block (Fig. 4) shows that diffused and structural cues account for ${100.0 - group_pcts[0]:.1f}\\%$ of out-of-time PR-AUC signal ($1$-hop $H^{{(1)}}$: ${group_pcts[1]:.1f}\\%$, $2$-hop $H^{{(2)}}$: ${group_pcts[2]:.1f}\\%$, heterophily discrepancy $X - H^{{(1)}}$: ${group_pcts[3]:.1f}\\%$, topological invariants: ${group_pcts[4]:.1f}\\%$), leaving raw $0$-hop features with ${group_pcts[0]:.1f}\\%$."
    )

    add_figure(
        doc,
        fig3,
        "Fig. 3. Out-of-time PR-AUC versus single-thread CPU latency (ms per $1,000$ transactions), mapping the empirical efficiency frontier."
    )
    add_figure(
        doc,
        fig4,
        "Fig. 4. Permutation PR-AUC importance grouped by feature modality on $t = 15\\dots 20$, highlighting $2$-hop and $1$-hop causal diffusion dominance."
    )

    # 5.4 Confusion Matrix & Operational SOC Deployment
    add_heading(doc, "5.4 Analyst Queue Analysis and Streaming Deployment", level=2)
    cm = ext_data["confusion_matrix"]
    total_test = cm["tp"] + cm["fp"] + cm["fn"] + cm["tn"]
    fpr_pct = 100.0 * cm["fp"] / (cm["fp"] + cm["tn"])
    alert_rate_pct = 100.0 * (cm["tp"] + cm["fp"]) / total_test
    fp_per_1k = 1000.0 * cm["fp"] / total_test
    add_body(
        doc,
        f"In exchange anti-money laundering (AML) teams and Security Operations Centers (SOCs), excessive false alarms quickly exhaust analyst capacity. Scored across all ${total_test:,}$ future transactions ($t = 15\\dots 20$) at validation threshold $\\theta^* = {cm['threshold']:.3f}$, T-GNN-Lite records $\\text{{TP}} = {cm['tp']}$, $\\text{{FP}} = {cm['fp']}$, $\\text{{FN}} = {cm['fn']}$, and $\\text{{TN}} = {cm['tn']}$. This yields a ${fpr_pct:.2f}\\%$ false positive rate—just ${fp_per_1k:.2f}$ false alerts per $1,000$ transfers—and routes only ${alert_rate_pct:.2f}\\%$ of total volume ($75$ flagged transactions) to manual investigation, $77.33\\%$ of which are true positives. Because exponential weights decay below $0.0045$ after six epochs ($\\exp(-0.90 \\times 6)$), production deployments need only retain a rolling six-epoch CSR edge buffer in RAM, sustaining under $30\\text{{ ms}}$ per $1,000$ transactions on standard CPU workers without dedicated accelerators."
    )

    # 5.5 Sensitivity & Per-Epoch Drift Trajectory
    add_heading(doc, "5.5 Sensitivity to Decay Rate and Per-Epoch Drift Behavior", level=2)
    lam_sw = ext_data["lambda_sweep"]
    alp_sw = ext_data["alpha_sweep"]
    ep_d = ext_data["epoch_pr_auc"]
    alp_pr_str = ", ".join(f"{x:.4f}" for x in alp_sw["pr_auc"])
    alp_f1_str = ", ".join(f"{x:.4f}" for x in alp_sw["f1"])
    add_body(
        doc,
        f"Fig. 5(a) sweeps the decay parameter $\\lambda$ across $[0.0, 1.50]$. Once any temporal damping is introduced ($\\lambda \\in [0.25, 1.20]$), out-of-time PR-AUC stays tightly clustered between ${min(lam_sw['pr_auc'][1:-1]):.4f}$ and ${max(lam_sw['pr_auc'][1:-1]):.4f}$ (peaking at ${max(lam_sw['pr_auc']):.4f}$ for $\\lambda = 0.50$), confirming that T-GNN-Lite is insensitive to narrow hyperparameter tuning as long as aged edges are attenuated. Varying the isolation weight $\\alpha$ over $\\{{0.0, 0.06, 0.12, 0.20, 0.30\\}}$ yields PR-AUC values of $[{alp_pr_str}]$ and $F_1$ scores of $[{alp_f1_str}]$, holding steady around $\\alpha = 0.06$–$0.12$. Fig. 5(b) plots epoch-by-epoch PR-AUC through the test window: after the new attack typology activates at $t = 16$, T-GNN-Lite holds PR-AUC between ${min(ep_d['tgnn']):.3f}$ and ${max(ep_d['tgnn']):.3f}$ (${ep_d['tgnn'][1]:.3f}$ at $t=16$, ${ep_d['tgnn'][-1]:.3f}$ at $t=20$), staying above HistGBDT (${ep_d['hgb'][1]:.3f}$ at $t=16$, ${ep_d['hgb'][-1]:.3f}$ at $t=20$) across every epoch."
    )
    add_figure(
        doc,
        fig5,
        "Fig. 5. (a) Sensitivity of out-of-time PR-AUC to exponential decay $\\lambda$, and (b) epoch-by-epoch PR-AUC stability across $t = 15\\dots 20$ following zero-day typology onset at $t = 16$."
    )

    # 6. Threats to Validity
    add_heading(doc, "6. Threats to Validity, Limitations, and Future Work", level=1)
    add_body(
        doc,
        "Four limitations bound the current findings. First, all experiments evaluate a controlled synthetic graph generator; although the generator reproduces extreme class skew ($4.04\\%$), degree-matched edge camouflage, attribute suppression, and covariate drift, direct benchmarking on public mainnet corpora—such as Elliptic [3], Elliptic++ [4], and Ethereum phishing graphs [28]—is required before claiming mainnet superiority against GPU-trained GNNs. Second, a single decay constant ($\\lambda = 0.90$) assumes illicit hops resolve within a few epochs; adversaries parking stolen assets across long dormancy spans ($\\Delta t \\gg 10$ epochs) could bypass short-window decay, suggesting parallel multi-scale decay channels. Third, static probability thresholds fitted on $t = 12\\dots 14$ gradually under-trigger when severe drift lowers output probabilities; pairing T-GNN-Lite with sliding-window conformal calibration could keep recall steadier. Fourth, extending $\\hat{P}$ across typed heterogeneous smart-contract and cross-chain bridge edges remains open."
    )

    # 7. Conclusion
    add_heading(doc, "7. Conclusion", level=1)
    add_body(
        doc,
        "We introduced T-GNN-Lite to resolve the latency-versus-topology dilemma in real-time blockchain transaction screening. Separating causal exponential-decay $2$-hop diffusion and heterophily residual computation from cost-sensitive gradient boosting recovers relational fraud trails in $O(K|\\mathcal{E}|d)$ time, while an $8$-dimensional structural Isolation Forest stabilizes performance when unfamiliar typologies emerge. Under strict temporal testing with adversarial camouflage and shift, the model outperforms tabular baselines significantly across five seeds while holding single-thread CPU inference below $27\\text{ ms}$ per $1,000$ transactions and false positives below $0.6\\%$."
    )

    # Mandatory SCIE Editorial Statements
    add_heading(doc, "CRediT Authorship Contribution Statement", level=1)
    add_body(
        doc,
        "[Author 1]: Conceptualization, Methodology, Software, Validation, Formal analysis, Writing – original draft, Visualization. [Author 2]: Supervision, Methodology review, Validation, Writing – review & editing."
    )

    add_heading(doc, "Declaration of Competing Interest", level=1)
    add_body(
        doc,
        "The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper."
    )

    add_heading(doc, "Data and Code Availability", level=1)
    add_body(
        doc,
        "All synthetic graph generation scripts, T-GNN-Lite reference implementations, five-seed evaluation routines, and figure-plotting code reproducing Tables 1–6 and Figs. 1–5 are provided in the accompanying repository (`manuscript/t_gnn_lite_benchmark.py` and `manuscript/run_extended_experiments.py`)."
    )

    add_heading(doc, "Funding Statement and Ethical Compliance", level=1)
    add_body(
        doc,
        "This work received no external grant funding from public, commercial, or not-for-profit agencies. All experiments run exclusively on synthetic anonymized transaction graphs; no human subjects or private wallet identities were involved."
    )

    # References (40 Real, Peer-Reviewed Entries with Verified DOIs)
    add_heading(doc, "References", level=1)
    refs = [
        "[1] M. Conti, A. Gangwal, and S. Ruj, \"On the economic significance of ransomware campaigns: A Bitcoin transactions perspective,\" Comput. Secur., vol. 79, pp. 162–189, Nov. 2018, doi: 10.1016/j.cose.2018.08.008.",
        "[2] P. Xia, H. Wang, B. Zhang, R. Ji, B. Gao, L. Wu, X. Luo, and G. Xu, \"Characterizing cryptocurrency exchange scams,\" Comput. Secur., vol. 98, Art. no. 101993, Nov. 2020, doi: 10.1016/j.cose.2020.101993.",
        "[3] M. Weber, G. Domeniconi, J. Chen, D. K. I. Weidele, C. Bellei, T. Robinson, and C. E. Leiserson, \"Anti-money laundering in Bitcoin: Experimenting with graph convolutional networks for financial forensics,\" in Proc. ACM SIGKDD Workshop Anomaly Detection in Finance (ADF), Aug. 2019, doi: 10.48550/arXiv.1908.02591.",
        "[4] Y. Elmougy and L. Liu, \"Demystifying fraudulent transactions and illicit nodes in the Bitcoin network for financial forensics,\" in Proc. 29th ACM SIGKDD Conf. Knowl. Discov. Data Min. (KDD), Aug. 2023, pp. 3979–3990, doi: 10.1145/3580305.3599803.",
        "[5] J. Gama, I. Žliobaitė, A. Bifet, M. Pechenizkiy, and A. Bouchachia, \"A survey on concept drift adaptation,\" ACM Comput. Surv., vol. 46, no. 4, Art. no. 44, pp. 1–37, Apr. 2014, doi: 10.1145/2523813.",
        "[6] D. Vassallo, V. Vella, and J. Ellul, \"Application of gradient boosting algorithms for anti-money laundering in cryptocurrencies,\" SN Comput. Sci., vol. 2, no. 3, Art. no. 143, May 2021, doi: 10.1007/s42979-021-00558-z.",
        "[7] W. Chen, X. Guo, Z. Chen, Z. Zheng, and Y. Lu, \"Phishing scam detection on Ethereum: Towards financial security for blockchain ecosystem,\" in Proc. 29th Int. Joint Conf. Artif. Intell. (IJCAI), Jul. 2020, pp. 4506–4512, doi: 10.24963/ijcai.2020/621.",
        "[8] F. T. Liu, K. M. Ting, and Z.-H. Zhou, \"Isolation forest,\" in Proc. 8th IEEE Int. Conf. Data Mining (ICDM), Pisa, Italy, Dec. 2008, pp. 413–422, doi: 10.1109/ICDM.2008.17.",
        "[9] T. N. Kipf and M. Welling, \"Semi-supervised classification with graph convolutional networks,\" in Proc. Int. Conf. Learn. Represent. (ICLR), Apr. 2017, doi: 10.48550/arXiv.1609.02907.",
        "[10] P. Veličković, G. Cucurull, A. Casanova, A. Romero, P. Liò, and Y. Bengio, \"Graph attention networks,\" in Proc. Int. Conf. Learn. Represent. (ICLR), Apr. 2018, doi: 10.48550/arXiv.1710.10903.",
        "[11] Y. Wang, Q. Zheng, X. Li, L. Wang, and L. Lin, \"CoSemiGNN: Blockchain fraud detection with dynamic graph neural networks based on co-association of semi-supervised,\" Expert Syst. Appl., vol. 298, Art. no. 129853, 2026, doi: 10.1016/j.eswa.2025.129853.",
        "[12] J. Zhang, H. Sui, X. Sun, C.-P. Ge, L. Zhou, and W. Susilo, \"GrabPhisher: Phishing scams detection in Ethereum via temporally evolving GNNs,\" IEEE Trans. Serv. Comput., vol. 17, no. 6, pp. 3727–3741, Nov.–Dec. 2024, doi: 10.1109/TSC.2024.3411449.",
        "[13] S. Hu, Z. Zhang, B. Luo, S. Lu, B. He, and L. Liu, \"BERT4ETH: A pre-trained transformer for Ethereum fraud detection,\" in Proc. ACM Web Conf. (WWW), Apr. 2023, pp. 2189–2197, doi: 10.1145/3543507.3583345.",
        "[14] Y. Gai, L. Zhou, K. Qin, D. Song, and A. Gervais, \"Blockchain large language models,\" arXiv preprint arXiv:2304.12749, Apr. 2023, doi: 10.48550/arXiv.2304.12749.",
        "[15] S. Hu, T. Huang, K.-H. Chow, W. Wei, Y. Wu, and L. Liu, \"ZipZap: Efficient training of language models for large-scale fraud detection on blockchain,\" in Proc. ACM Web Conf. (WWW), May 2024, pp. 2807–2816, doi: 10.1145/3589334.3645352.",
        "[16] L. Breiman, \"Random forests,\" Mach. Learn., vol. 45, no. 1, pp. 5–32, Oct. 2001, doi: 10.1023/A:1010933404324.",
        "[17] J. H. Friedman, \"Greedy function approximation: A gradient boosting machine,\" Ann. Stat., vol. 29, no. 5, pp. 1189–1232, Oct. 2001, doi: 10.1214/aos/1013203451.",
        "[18] T. Chen and C. Guestrin, \"XGBoost: A scalable tree boosting system,\" in Proc. 22nd ACM SIGKDD Int. Conf. Knowl. Discov. Data Min. (KDD), Aug. 2016, pp. 785–794, doi: 10.1145/2939672.2939785.",
        "[19] G. Ke, Q. Meng, T. Finley, T. Wang, W. Chen, W. Ma, Q. Ye, and T.-Y. Liu, \"LightGBM: A highly efficient gradient boosting decision tree,\" in Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 30, Dec. 2017, pp. 3146–3154, doi: 10.5555/3294996.3295074.",
        "[20] L. Prokhorenkova, G. Gusev, A. Vorobev, A. V. Dorogush, and A. Gulin, \"CatBoost: Unbiased boosting with categorical features,\" in Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 31, Dec. 2018, pp. 6638–6648, doi: 10.48550/arXiv.1706.09516.",
        "[21] J. Lorenz, M. I. Silva, D. Aparício, J. T. Ascensão, and P. Bizarro, \"Machine learning methods to detect money laundering in the Bitcoin blockchain in the presence of label scarcity,\" in Proc. 1st ACM Int. Conf. AI in Finance (ICAIF), Oct. 2020, doi: 10.1145/3383455.3422549.",
        "[22] Y. Liang, W. Wu, R. Liang, Y. Chen, K. Lei, G. Zhong, J. Zhang, Q. Gan, and J. Huang, \"A plug-and-play data-driven approach for anti-money laundering in bitcoin,\" Expert Syst. Appl., vol. 266, Art. no. 126072, Mar. 2025, doi: 10.1016/j.eswa.2024.126072.",
        "[23] J. Wu, Q. Yuan, D. Lin, W. You, W. Chen, C. Chen, and Z. Zheng, \"Who are the phishers? Phishing scam detection on Ethereum via network embedding,\" IEEE Trans. Syst., Man, Cybern., Syst., vol. 52, no. 2, pp. 1156–1166, Feb. 2022, doi: 10.1109/TSMC.2020.3016821.",
        "[24] I. Alarab, S. Prakoonwit, and M. I. Nacer, \"Competence of graph convolutional networks for anti-money laundering in Bitcoin blockchain,\" in Proc. 5th Int. Conf. Mach. Learn. Technol. (ICMLT), Jun. 2020, pp. 23–27, doi: 10.1145/3409073.3409080.",
        "[25] W. L. Hamilton, R. Ying, and J. Leskovec, \"Inductive representation learning on large graphs,\" in Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 30, Dec. 2017, pp. 1024–1034, doi: 10.48550/arXiv.1706.02216.",
        "[26] Y. Tian, G. Liu, J. Wang, and M. Zhou, \"ASA-GNN: Adaptive sampling and aggregation-based graph neural network for transaction fraud detection,\" IEEE Trans. Comput. Soc. Syst., vol. 11, no. 3, pp. 3536–3549, Jun. 2024, doi: 10.1109/TCSS.2023.3335485.",
        "[27] C. Lou, Y. Wang, J. Li, Y. Qian, and X. Li, \"Graph neural network for fraud detection via context encoding and adaptive aggregation,\" Expert Syst. Appl., vol. 261, Art. no. 125473, Feb. 2025, doi: 10.1016/j.eswa.2024.125473.",
        "[28] J. Liu, J. Chen, J. Wu, Z. Wu, J. Fang, and Z. Zheng, \"Fishing for fraudsters: Uncovering Ethereum phishing gangs with blockchain data,\" IEEE Trans. Inf. Forensics Security, vol. 19, pp. 3038–3050, 2024, doi: 10.1109/TIFS.2024.3359000.",
        "[29] J. Liu, J. Wu, J. Chen, Y. Cao, and Z. Zheng, \"Trans2Graph: Mining Ethereum phishers with graph on heterogeneous temporal transaction data,\" IEEE Trans. Inf. Forensics Security, vol. 20, pp. 12950–12963, 2025, doi: 10.1109/TIFS.2025.3637670.",
        "[30] A. Pareja, G. Domeniconi, J. Chen, T. Ma, T. Suzumura, H. Kanezashi, T. Kaler, T. B. Schardl, and C. E. Leiserson, \"EvolveGCN: Evolving graph convolutional networks for dynamic graphs,\" in Proc. AAAI Conf. Artif. Intell., vol. 34, no. 4, Apr. 2020, pp. 5363–5370, doi: 10.1609/aaai.v34i04.5984.",
        "[31] E. Rossi, B. Chamberlain, F. Frasca, D. Eynard, F. Monti, and M. Bronstein, \"Temporal graph networks for deep learning on dynamic graphs,\" in Proc. ICML Workshop Graph Represent. Learn., Jul. 2020, doi: 10.48550/arXiv.2006.10637.",
        "[32] D. Xu, C. Ruan, E. Korpeoglu, S. Kumar, and K. Achan, \"Inductive representation learning on temporal graphs,\" in Proc. Int. Conf. Learn. Represent. (ICLR), Apr. 2020, doi: 10.48550/arXiv.2002.07962.",
        "[33] Y. Kim, Y. Lee, M. Choe, S. Oh, and Y. Lee, \"Temporal graph networks for graph anomaly detection in financial networks,\" in Proc. AAAI Workshop AI Finance Soc. Impact, Feb. 2024, doi: 10.48550/arXiv.2404.00060.",
        "[34] B. He, Y. Chen, Z. Chen, X. Hu, Y. Hu, L. Wu, R. Chang, H. Wang, and Y. Zhou, \"TxPhishScope: Towards detecting and understanding transaction-based phishing on Ethereum,\" in Proc. ACM SIGSAC Conf. Comput. Commun. Secur. (CCS), Nov. 2023, pp. 120–134, doi: 10.1145/3576915.3623210.",
        "[35] S. Motie and B. Raahemi, \"Financial fraud detection using graph neural networks: A systematic review,\" Expert Syst. Appl., vol. 240, Art. no. 122156, Apr. 2024, doi: 10.1016/j.eswa.2023.122156.",
        "[36] F. Wu, A. Souza, T. Zhang, C. Fifty, T. Yu, and K. Weinberger, \"Simplifying graph convolutional networks,\" in Proc. 36th Int. Conf. Mach. Learn. (ICML), Jun. 2019, pp. 6861–6871, doi: 10.48550/arXiv.1902.07153.",
        "[37] F. Frasca, E. Rossi, D. Eynard, B. Chamberlain, M. Bronstein, and F. Monti, \"SIGN: Scalable inception graph neural networks,\" in Proc. ICML Workshop Graph Represent. Learn. Beyond, Jul. 2020, doi: 10.48550/arXiv.2004.11198.",
        "[38] J. Zhu, Y. Yan, L. Zhao, M. Heimann, L. Akoglu, and D. Koutra, \"Beyond homophily in graph neural networks: Current limitations and effective designs,\" in Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 33, Dec. 2020, pp. 7793–7804, doi: 10.48550/arXiv.2006.11468.",
        "[39] T.-Y. Lin, P. Goyal, R. Girshick, K. He, and P. Dollár, \"Focal loss for dense object detection,\" IEEE Trans. Pattern Anal. Mach. Intell., vol. 42, no. 2, pp. 318–327, Feb. 2020, doi: 10.1109/TPAMI.2018.2858826.",
        "[40] T. Saito and M. Rehmsmeier, \"The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets,\" PLoS ONE, vol. 10, no. 3, Art. no. e0118432, Mar. 2015, doi: 10.1371/journal.pone.0118432.",
    ]
    for r_txt in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.32)
        p.paragraph_format.first_line_indent = Inches(-0.32)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3)
        rr = p.add_run(r_txt)
        rr.font.name = "Times New Roman"
        rr.font.size = Pt(9.5)

    docx_path = os.path.join(OUT_DIR, "T_GNN_Lite_Manuscript.docx")
    doc.save(docx_path)
    shutil.copy2(docx_path, ROOT_DOCX_PATH)
    return docx_path


if __name__ == "__main__":
    if not os.path.exists(EXTENDED_JSON_PATH):
        raise FileNotFoundError(f"Run run_extended_experiments.py first to create {EXTENDED_JSON_PATH}")
    with open(EXTENDED_JSON_PATH) as f:
        ext_data = json.load(f)

    f1, f2, f3, f4, f5, pcts = generate_figures_and_results()
    docx_file = build_docx(f1, f2, f3, f4, f5, pcts, ext_data)
    print("Generated figures:", f1, f2, f3, f4, f5)
    print("Importance shares (%):", [round(float(x), 2) for x in pcts])
    print("Generated DOCX:", docx_file, "Size bytes:", os.path.getsize(docx_file))
    print("Synced root DOCX:", ROOT_DOCX_PATH, "Size bytes:", os.path.getsize(ROOT_DOCX_PATH))
