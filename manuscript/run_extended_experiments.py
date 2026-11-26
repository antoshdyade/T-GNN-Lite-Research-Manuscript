import os
import sys
import time
import json
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from sklearn.metrics import (
    roc_curve,
    precision_recall_curve,
    auc,
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
)
from sklearn.inspection import permutation_importance
from sklearn.ensemble import (
    RandomForestClassifier,
    IsolationForest,
    HistGradientBoostingClassifier,
)
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, "/app/applet/manuscript")
from t_gnn_lite_benchmark import (
    generate_blockchain_graph,
    TGNNLite,
    calibrate_threshold,
    compute_metrics,
)

OUT_DIR = "/app/applet/public"
os.makedirs(OUT_DIR, exist_ok=True)


def draw_architecture_diagram():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "figure.dpi": 300,
        "savefig.dpi": 300,
    })
    fig, ax = plt.subplots(figsize=(12.8, 6.0))
    ax.set_xlim(0, 12.8)
    ax.set_ylim(0, 6.0)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#FFFFFF", ec="#1E3A8A", title_bg="#1E3A8A", title_fg="#FFFFFF", lw=1.4):
        outer = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.04,rounding_size=0.10",
            facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2
        )
        ax.add_patch(outer)
        hdr_h = 0.44
        hdr = FancyBboxPatch(
            (x, y + h - hdr_h), w, hdr_h,
            boxstyle="round,pad=0.04,rounding_size=0.08",
            facecolor=title_bg, edgecolor=ec, linewidth=lw, zorder=3
        )
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - hdr_h / 2, title, ha="center", va="center",
                fontsize=8.6, fontweight="bold", color=title_fg, zorder=4)
        ax.text(x + w / 2, y + (h - hdr_h) / 2, body, ha="center", va="center",
                fontsize=7.7, color="#1E293B", linespacing=1.38, zorder=4)

    def arrow(x1, y1, x2, y2, label="", rad=0.0, lx=0.0, ly=0.18):
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_length=5.8,head_width=3.4",
            color="#334155", linewidth=1.35, zorder=5
        )
        ax.add_patch(arr)
        if label:
            mx, my = (x1 + x2) / 2 + lx, (y1 + y2) / 2 + ly
            ax.text(mx, my, label, ha="center", va="center", fontsize=7.5,
                    color="#0F172A", fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.18", fc="#FFFFFF", ec="#CBD5E1", lw=0.6, alpha=0.95), zorder=6)

    # Title Banner
    ax.text(6.4, 5.70, "T-GNN-Lite: Decoupled Causal Temporal-Decay Graph Diffusion & Hybrid Scoring Architecture",
            ha="center", va="center", fontsize=11.5, fontweight="bold", color="#0F172A")

    # Stage 0: Input Graph
    box(0.20, 1.50, 2.15, 3.15,
        "Input Causal Graph G_≤t",
        "Nodes V_t: Transactional &\nCentrality Features X\n(N × d, d = 24)\n\nDirected Edges E_≤t:\nStrict Causality (t_u ≤ t_v)\nLag Δt = t_v − t_u\n\nExtreme Imbalance: 4.04%",
        fc="#F8FAFC", ec="#475569", title_bg="#334155")

    # Stage 1: Temporal Decay & Normalization
    box(2.75, 1.50, 2.25, 3.15,
        "1. Temporal-Decay Operator",
        "Exponential Lag Decay:\nW_vu = exp(−λ · Δt)\n(Suppresses aged UTXOs)\n\nRow-Normalized Operator:\nP̂ = D⁻¹ W  (λ = 0.90)\n\nComplexity: O(|E|)\nZero Backpropagation",
        fc="#EFF6FF", ec="#1D4ED8", title_bg="#1E3A8A")

    # Stage 2: 2-Hop Sparse Diffusion & Heterophily
    box(5.55, 1.50, 2.45, 3.15,
        "2. 2-Hop Sparse Diffusion",
        "1-Hop: H⁽¹⁾ = P̂ · X\n2-Hop: H⁽²⁾ = P̂ · H⁽¹⁾\nHeterophily: ΔH⁽¹⁾ = X − H⁽¹⁾\n\nCausal Invariants g_topo:\n[log d^(λ), 2-hop reach,\n‖ΔH‖₂, ‖H¹−H²‖₂, ‖H¹‖₂, ‖H²‖₂]\n\nZ_v ∈ ℝ^(4d+6)  |  Z_iso ∈ ℝ⁸",
        fc="#F0FDFA", ec="#0F766E", title_bg="#0F766E")

    # Stage 3A: Supervised Cost-Sensitive HistGBDT
    box(8.65, 3.15, 2.25, 1.90,
        "3a. Cost-Sensitive HistGBDT",
        "Tempered Positive Weight:\nγ = (N_neg / N_pos)^ρ  (ρ = 0.30)\nMinimizes L_CS on Z̃_v\n→ p_GBDT(v) ∈ [0, 1]",
        fc="#FEF2F2", ec="#B91C1C", title_bg="#991B1B")

    # Stage 3B: Unsupervised Subspace Isolation
    box(8.65, 0.90, 2.25, 1.85,
        "3b. Subspace Isolation Forest",
        "T_iso = 40 trees on Z̃_iso\n(8-D Structural Invariants)\nZero-Day Drift Guard\n→ s_iso(v) ∈ [0, 1]",
        fc="#FFFBEB", ec="#D97706", title_bg="#B45309")

    # Stage 4: Hybrid Fusion & Calibration
    box(11.40, 1.60, 1.25, 2.95,
        "4. Fusion",
        "S_hybrid =\n(1−α)·p_GBDT\n+ α·s_iso\n(α = 0.12)\n\nThreshold θ*\n(max F₁.₂₅\non t = 12..14)\n\nAlert ŷ_v ∈ {0,1}",
        fc="#F8FAFC", ec="#0F172A", title_bg="#0F172A")

    # Arrows
    arrow(2.39, 3.08, 2.71, 3.08)
    arrow(5.04, 3.08, 5.51, 3.08, "CSR SpMM", ly=0.22)
    arrow(8.04, 3.55, 8.61, 4.05, "Z_v", ly=0.20)
    arrow(8.04, 2.55, 8.61, 1.85, "Z_iso", ly=-0.22)
    arrow(10.94, 4.05, 11.36, 3.45, "1−α", ly=0.22)
    arrow(10.94, 1.85, 11.36, 2.55, "α", ly=-0.22)

    # Latency footer note inside diagram
    ax.text(6.4, 0.30,
            "End-to-End CPU Inference Latency: 26.79 ms / 1,000 tx (Full Hybrid)  |  11.99 ms / 1,000 tx (α = 0 Supervised Mode)  |  O(K|E|d) Graph Diffusion",
            ha="center", va="center", fontsize=8.1, fontweight="bold", color="#334155",
            bbox=dict(boxstyle="round,pad=0.35", fc="#F1F5F9", ec="#CBD5E1", lw=0.9))

    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig1_architecture.png")
    plt.savefig(out_path, bbox_inches="tight")
    plt.close()
    return out_path


def run_multiseed_and_sensitivity():
    seeds = [42, 101, 202, 303, 404]
    model_names = [
        "Random Forest (RF)",
        "Isolation Forest (Unsup.)",
        "Neural MLP (AE-Bottleneck)",
        "HistGradientBoosting (Std)",
        "T-GNN-Lite (alpha=0)",
        "T-GNN-Lite (Full)",
    ]
    records = {m: {"Precision": [], "Recall": [], "F1": [], "ROC-AUC": [], "PR-AUC": [], "Latency": []} for m in model_names}

    for sd in seeds:
        _, X, y, timesteps, rows, cols, dts = generate_blockchain_graph(
            n_tx=10000, n_timesteps=20, illicit_ratio=0.04, n_features=24, seed=sd
        )
        train_mask = timesteps <= 14
        test_mask = timesteps >= 15
        val_slice_mask = timesteps[train_mask] >= 12
        X_train, y_train = X[train_mask], y[train_mask]
        X_test, y_test = X[test_mask], y[test_mask]
        n_test = len(y_test)

        sc_tab = StandardScaler()
        X_train_sc = sc_tab.fit_transform(X_train)
        X_test_sc = sc_tab.transform(X_test)

        # 1. RF
        rf = RandomForestClassifier(n_estimators=200, max_depth=16, class_weight="balanced_subsample", random_state=sd, n_jobs=1).fit(X_train, y_train)
        th_rf = calibrate_threshold(y_train[val_slice_mask], rf.predict_proba(X_train[val_slice_mask])[:, 1])
        t0 = time.perf_counter()
        rf_sc = rf.predict_proba(X_test)[:, 1]
        lat_rf = (time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0)
        m = compute_metrics(y_test, rf_sc, th_rf)
        for k in ["Precision", "Recall", "F1", "ROC-AUC", "PR-AUC"]: records["Random Forest (RF)"][k].append(m[k])
        records["Random Forest (RF)"]["Latency"].append(lat_rf)

        # 2. ISO
        iso = IsolationForest(n_estimators=150, contamination=0.04, max_samples=512, random_state=sd, n_jobs=1).fit(X_train_sc)
        v_iso = 1.0 / (1.0 + np.exp(5.0 * iso.decision_function(X_train_sc[val_slice_mask])))
        th_iso = calibrate_threshold(y_train[val_slice_mask], v_iso)
        t0 = time.perf_counter()
        iso_sc = 1.0 / (1.0 + np.exp(5.0 * iso.decision_function(X_test_sc)))
        lat_iso = (time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0)
        m = compute_metrics(y_test, iso_sc, th_iso)
        for k in ["Precision", "Recall", "F1", "ROC-AUC", "PR-AUC"]: records["Isolation Forest (Unsup.)"][k].append(m[k])
        records["Isolation Forest (Unsup.)"]["Latency"].append(lat_iso)

        # 3. MLP
        mlp = MLPClassifier(hidden_layer_sizes=(64, 32, 64), alpha=1e-3, max_iter=150, early_stopping=True, random_state=sd).fit(X_train_sc, y_train)
        th_mlp = calibrate_threshold(y_train[val_slice_mask], mlp.predict_proba(X_train_sc[val_slice_mask])[:, 1])
        t0 = time.perf_counter()
        mlp_sc = mlp.predict_proba(X_test_sc)[:, 1]
        lat_mlp = (time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0)
        m = compute_metrics(y_test, mlp_sc, th_mlp)
        for k in ["Precision", "Recall", "F1", "ROC-AUC", "PR-AUC"]: records["Neural MLP (AE-Bottleneck)"][k].append(m[k])
        records["Neural MLP (AE-Bottleneck)"]["Latency"].append(lat_mlp)

        # 4. HGB
        hgb = HistGradientBoostingClassifier(max_iter=180, learning_rate=0.05, max_leaf_nodes=23, random_state=sd).fit(X_train, y_train)
        th_hgb = calibrate_threshold(y_train[val_slice_mask], hgb.predict_proba(X_train[val_slice_mask])[:, 1])
        t0 = time.perf_counter()
        hgb_sc = hgb.predict_proba(X_test)[:, 1]
        lat_hgb = (time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0)
        m = compute_metrics(y_test, hgb_sc, th_hgb)
        for k in ["Precision", "Recall", "F1", "ROC-AUC", "PR-AUC"]: records["HistGradientBoosting (Std)"][k].append(m[k])
        records["HistGradientBoosting (Std)"]["Latency"].append(lat_hgb)

        # 5. T-GNN-Lite (alpha=0)
        tr_edges = (timesteps[rows] <= 14) & (timesteps[cols] <= 14)
        tgnn0 = TGNNLite(decay_lambda=0.90, use_isolation=False, iso_alpha=0.0, random_state=sd)
        Z_tr0, Z_itr0 = tgnn0.extract_graph_features(X, rows[tr_edges], cols[tr_edges], dts[tr_edges])
        tgnn0.fit(Z_tr0[train_mask], Z_itr0[train_mask], y_train, timesteps[train_mask])
        t0 = time.perf_counter()
        Z_all0, Z_iall0 = tgnn0.extract_graph_features(X, rows, cols, dts)
        sc0 = tgnn0.predict_proba_from_features(Z_all0[test_mask], Z_iall0[test_mask])
        lat0 = (time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0)
        m = compute_metrics(y_test, sc0, tgnn0.threshold_)
        for k in ["Precision", "Recall", "F1", "ROC-AUC", "PR-AUC"]: records["T-GNN-Lite (alpha=0)"][k].append(m[k])
        records["T-GNN-Lite (alpha=0)"]["Latency"].append(lat0)

        # 6. T-GNN-Lite (Full)
        tgnn = TGNNLite(decay_lambda=0.90, use_isolation=True, iso_alpha=0.12, random_state=sd)
        Z_tr, Z_itr = tgnn.extract_graph_features(X, rows[tr_edges], cols[tr_edges], dts[tr_edges])
        tgnn.fit(Z_tr[train_mask], Z_itr[train_mask], y_train, timesteps[train_mask])
        t0 = time.perf_counter()
        Z_all, Z_iall = tgnn.extract_graph_features(X, rows, cols, dts)
        sc = tgnn.predict_proba_from_features(Z_all[test_mask], Z_iall[test_mask])
        lat = (time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0)
        m = compute_metrics(y_test, sc, tgnn.threshold_)
        for k in ["Precision", "Recall", "F1", "ROC-AUC", "PR-AUC"]: records["T-GNN-Lite (Full)"][k].append(m[k])
        records["T-GNN-Lite (Full)"]["Latency"].append(lat)

    print("=== 5-SEED STATISTICAL BENCHMARK (Mean +/- SD) ===")
    summary_stats = {}
    for m in model_names:
        summary_stats[m] = {
            k: (float(np.mean(v)), float(np.std(v, ddof=1)))
            for k, v in records[m].items()
        }
        pr_m, pr_s = summary_stats[m]["PR-AUC"]
        roc_m, roc_s = summary_stats[m]["ROC-AUC"]
        f1_m, f1_s = summary_stats[m]["F1"]
        lat_m, lat_s = summary_stats[m]["Latency"]
        print(f"{m:28s} | F1={f1_m:.4f}+/-{f1_s:.4f} | ROC={roc_m:.4f}+/-{roc_s:.4f} | PR={pr_m:.4f}+/-{pr_s:.4f} | Lat={lat_m:.2f}+/-{lat_s:.2f}")

    # Paired t-tests (T-GNN-Lite Full vs HistGradientBoosting & RF on PR-AUC & F1)
    t_pr_hgb, p_pr_hgb = stats.ttest_rel(records["T-GNN-Lite (Full)"]["PR-AUC"], records["HistGradientBoosting (Std)"]["PR-AUC"])
    t_f1_hgb, p_f1_hgb = stats.ttest_rel(records["T-GNN-Lite (Full)"]["F1"], records["HistGradientBoosting (Std)"]["F1"])
    t_pr_rf, p_pr_rf = stats.ttest_rel(records["T-GNN-Lite (Full)"]["PR-AUC"], records["Random Forest (RF)"]["PR-AUC"])
    print(f"Paired t-test vs HistGBDT: PR-AUC t={t_pr_hgb:.3f}, p={p_pr_hgb:.6f} | F1 t={t_f1_hgb:.3f}, p={p_f1_hgb:.6f}")
    print(f"Paired t-test vs RF      : PR-AUC t={t_pr_rf:.3f}, p={p_pr_rf:.6f}")

    # --------------------------------------------------------------------------
    # Sensitivity Sweep (seed=42) & Per-Epoch Drift + Confusion Matrix
    # --------------------------------------------------------------------------
    _, X, y, timesteps, rows, cols, dts = generate_blockchain_graph(
        n_tx=10000, n_timesteps=20, illicit_ratio=0.04, n_features=24, seed=42
    )
    train_mask = timesteps <= 14
    test_mask = timesteps >= 15
    tr_edges = (timesteps[rows] <= 14) & (timesteps[cols] <= 14)
    X_train, y_train = X[train_mask], y[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    lambdas = [0.0, 0.25, 0.50, 0.75, 0.90, 1.20, 1.50]
    lam_pr, lam_f1 = [], []
    for lam in lambdas:
        mdl = TGNNLite(decay_lambda=lam, use_decay=(lam > 0), iso_alpha=0.12, random_state=42)
        Z_tr, Z_itr = mdl.extract_graph_features(X, rows[tr_edges], cols[tr_edges], dts[tr_edges])
        mdl.fit(Z_tr[train_mask], Z_itr[train_mask], y_train, timesteps[train_mask])
        Z_all, Z_iall = mdl.extract_graph_features(X, rows, cols, dts)
        sc = mdl.predict_proba_from_features(Z_all[test_mask], Z_iall[test_mask])
        met = compute_metrics(y_test, sc, mdl.threshold_)
        lam_pr.append(met["PR-AUC"])
        lam_f1.append(met["F1"])

    alphas = [0.0, 0.06, 0.12, 0.20, 0.30]
    alp_pr, alp_f1 = [], []
    for alp in alphas:
        mdl = TGNNLite(decay_lambda=0.90, use_isolation=(alp > 0), iso_alpha=alp, random_state=42)
        Z_tr, Z_itr = mdl.extract_graph_features(X, rows[tr_edges], cols[tr_edges], dts[tr_edges])
        mdl.fit(Z_tr[train_mask], Z_itr[train_mask], y_train, timesteps[train_mask])
        Z_all, Z_iall = mdl.extract_graph_features(X, rows, cols, dts)
        sc = mdl.predict_proba_from_features(Z_all[test_mask], Z_iall[test_mask])
        met = compute_metrics(y_test, sc, mdl.threshold_)
        alp_pr.append(met["PR-AUC"])
        alp_f1.append(met["F1"])

    # Per-epoch PR-AUC for t = 15..20 (T-GNN-Lite vs HistGBDT vs RF)
    hgb = HistGradientBoostingClassifier(max_iter=180, learning_rate=0.05, max_leaf_nodes=23, random_state=42).fit(X_train, y_train)
    rf = RandomForestClassifier(n_estimators=200, max_depth=16, class_weight="balanced_subsample", random_state=42, n_jobs=1).fit(X_train, y_train)
    tgnn = TGNNLite(decay_lambda=0.90, iso_alpha=0.12, random_state=42)
    Z_tr, Z_itr = tgnn.extract_graph_features(X, rows[tr_edges], cols[tr_edges], dts[tr_edges])
    tgnn.fit(Z_tr[train_mask], Z_itr[train_mask], y_train, timesteps[train_mask])
    Z_all, Z_iall = tgnn.extract_graph_features(X, rows, cols, dts)

    sc_tgnn_all = tgnn.predict_proba_from_features(Z_all[test_mask], Z_iall[test_mask])
    sc_hgb_all = hgb.predict_proba(X_test)[:, 1]
    sc_rf_all = rf.predict_proba(X_test)[:, 1]

    cm = confusion_matrix(y_test, (sc_tgnn_all >= tgnn.threshold_).astype(int))
    tn, fp, fn, tp = cm.ravel()
    print(f"Confusion Matrix (t=15..20, N=3000, threshold={tgnn.threshold_:.3f}): TP={tp}, FP={fp}, FN={fn}, TN={tn}, FPR={fp/(fp+tn)*100:.2f}%")

    test_steps = [15, 16, 17, 18, 19, 20]
    ep_tgnn, ep_hgb, ep_rf = [], [], []
    for ts in test_steps:
        m_ts = timesteps[test_mask] == ts
        ep_tgnn.append(average_precision_score(y_test[m_ts], sc_tgnn_all[m_ts]))
        ep_hgb.append(average_precision_score(y_test[m_ts], sc_hgb_all[m_ts]))
        ep_rf.append(average_precision_score(y_test[m_ts], sc_rf_all[m_ts]))

    fig5_path = plot_fig5_sensitivity_drift(lambdas, lam_pr, lam_f1, test_steps, ep_tgnn, ep_hgb, ep_rf)

    results_payload = {
        "summary_stats": summary_stats,
        "ttest": {
            "t_pr_hgb": float(t_pr_hgb), "p_pr_hgb": float(p_pr_hgb),
            "t_f1_hgb": float(t_f1_hgb), "p_f1_hgb": float(p_f1_hgb),
            "t_pr_rf": float(t_pr_rf), "p_pr_rf": float(p_pr_rf),
        },
        "lambda_sweep": {"lambdas": lambdas, "pr_auc": [float(x) for x in lam_pr], "f1": [float(x) for x in lam_f1]},
        "alpha_sweep": {"alphas": alphas, "pr_auc": [float(x) for x in alp_pr], "f1": [float(x) for x in alp_f1]},
        "confusion_matrix": {"tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn), "threshold": float(tgnn.threshold_)},
        "epoch_pr_auc": {"steps": test_steps, "tgnn": [float(x) for x in ep_tgnn], "hgb": [float(x) for x in ep_hgb], "rf": [float(x) for x in ep_rf]},
    }
    with open("/tmp/scie_extended_results.json", "w") as f:
        json.dump(results_payload, f, indent=2)
    print("Saved /tmp/scie_extended_results.json and", fig5_path)


def plot_fig5_sensitivity_drift(lambdas, lam_pr, lam_f1, test_steps, ep_tgnn, ep_hgb, ep_rf):
    plt.rcParams.update({
        "font.family": "DejaVu Serif",
        "font.size": 10,
        "axes.labelsize": 10.5,
        "axes.titlesize": 10.5,
        "legend.fontsize": 8.5,
        "figure.dpi": 300,
        "savefig.dpi": 300,
    })
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.3))

    ax1.plot(lambdas, lam_pr, marker="o", color="#b91c1c", lw=2.0, label="PR-AUC vs. Decay Rate λ")
    ax1.plot(lambdas, lam_f1, marker="s", linestyle="--", color="#0284c7", lw=1.8, label="Illicit F1 vs. Decay Rate λ")
    ax1.axvline(0.90, color="#334155", linestyle=":", lw=1.1, label="Default λ = 0.90")
    ax1.set_title("(a) Sensitivity to Temporal Decay Rate (λ)")
    ax1.set_xlabel("Exponential Decay Constant (λ)")
    ax1.set_ylabel("Out-of-Time Score (t = 15..20)")
    ax1.set_ylim(0.32, 0.79)
    ax1.grid(alpha=0.25)
    ax1.legend(loc="lower right", frameon=True)

    ax2.plot(test_steps, ep_tgnn, marker="o", color="#b91c1c", lw=2.2, label="T-GNN-Lite (Proposed)")
    ax2.plot(test_steps, ep_hgb, marker="D", linestyle="--", color="#0284c7", lw=1.7, label="HistGradientBoosting (Std)")
    ax2.plot(test_steps, ep_rf, marker="^", linestyle=":", color="#64748b", lw=1.7, label="Random Forest (RF)")
    ax2.axvline(16, color="#d97706", linestyle="--", lw=1.0, alpha=0.85, label="Zero-Day Onset (t = 16)")
    ax2.set_title("(b) Per-Epoch Drift Resilience (t = 15..20)")
    ax2.set_xlabel("Evaluation Time Step (Epoch t)")
    ax2.set_ylabel("Per-Epoch PR-AUC")
    ax2.set_xticks(test_steps)
    ax2.set_ylim(0.05, 1.02)
    ax2.grid(alpha=0.25)
    ax2.legend(loc="upper right", frameon=True)

    plt.tight_layout()
    fig5_path = os.path.join(OUT_DIR, "fig5_sensitivity_drift.png")
    plt.savefig(fig5_path, bbox_inches="tight")
    plt.close()
    return fig5_path


if __name__ == "__main__":
    arch_path = draw_architecture_diagram()
    print("Saved architecture diagram:", arch_path)
    if "--plots-only" in sys.argv and os.path.exists("/tmp/scie_extended_results.json"):
        with open("/tmp/scie_extended_results.json") as f:
            data = json.load(f)
        p5 = plot_fig5_sensitivity_drift(
            data["lambda_sweep"]["lambdas"],
            data["lambda_sweep"]["pr_auc"],
            data["lambda_sweep"]["f1"],
            data["epoch_pr_auc"]["steps"],
            data["epoch_pr_auc"]["tgnn"],
            data["epoch_pr_auc"]["hgb"],
            data["epoch_pr_auc"]["rf"],
        )
        print("Re-rendered:", p5)
    else:
        run_multiseed_and_sensitivity()
