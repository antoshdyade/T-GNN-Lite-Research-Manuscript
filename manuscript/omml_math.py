import re
from lxml import etree

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_NS = "http://www.w3.org/XML/1998/namespace"


def _m(tag: str):
    return etree.Element(f"{{{M_NS}}}{tag}", nsmap={"m": M_NS, "w": W_NS})


def _w(tag: str):
    return etree.Element(f"{{{W_NS}}}{tag}", nsmap={"m": M_NS, "w": W_NS})


SYMBOLS = {
    "alpha": "α",
    "beta": "β",
    "gamma": "γ",
    "delta": "δ",
    "Delta": "Δ",
    "epsilon": "ε",
    "varepsilon": "ε",
    "theta": "θ",
    "lambda": "λ",
    "Lambda": "Λ",
    "mu": "μ",
    "nu": "ν",
    "pi": "π",
    "rho": "ρ",
    "sigma": "σ",
    "Sigma": "Σ",
    "tau": "τ",
    "phi": "φ",
    "psi": "ψ",
    "omega": "ω",
    "Omega": "Ω",
    "le": "≤",
    "leq": "≤",
    "ge": "≥",
    "geq": "≥",
    "neq": "≠",
    "ne": "≠",
    "approx": "≈",
    "sim": "∼",
    "in": "∈",
    "notin": "∉",
    "subset": "⊂",
    "subseteq": "⊆",
    "to": "→",
    "rightarrow": "→",
    "leftarrow": "←",
    "leftrightarrow": "↔",
    "mapsto": "↦",
    "cdot": "·",
    "times": "×",
    "pm": "±",
    "mp": "∓",
    "infty": "∞",
    "parallel": "‖",
    "Vert": "‖",
    "|": "‖",
    "mid": "|",
    "gg": "≫",
    "ll": "≪",
    "wedge": "∧",
    "land": "∧",
    "vee": "∨",
    "lor": "∨",
    "neg": "¬",
    "forall": "∀",
    "exists": "∃",
    "partial": "∂",
    "nabla": "∇",
    "ell": "ℓ",
    "dots": "…",
    "ldots": "…",
    "cdots": "⋯",
    ",": " ",
    ";": " ",
    "quad": "  ",
    "qquad": "    ",
    "{": "{",
    "}": "}",
    "%": "%",
}

UPRIGHT_FUNCS = {
    "exp", "log", "ln", "max", "min", "arg", "argmax", "argmin",
    "sin", "cos", "df", "std", "Pr", "P",
}

MATHBB = {
    "R": "ℝ",
    "N": "ℕ",
    "Z": "ℤ",
    "E": "𝔼",
    "I": "𝕀",
    "P": "ℙ",
}

MATHCAL = {
    "E": "ℰ",
    "G": "𝒢",
    "L": "ℒ",
    "O": "𝒪",
    "V": "𝒱",
    "F": "ℱ",
    "H": "ℋ",
}

DELIM_MAP = {
    "(": "(",
    ")": ")",
    "[": "[",
    "]": "]",
    "{": "{",
    "}": "}",
    "\\{": "{",
    "\\}": "}",
    "|": "|",
    "\\|": "‖",
    "\\Vert": "‖",
    ".": "",
}


def make_run(text: str, sty: str = None, font_size_pt: float = 10.5):
    """Create an OMML <m:r> element with Cambria Math font styling."""
    r = _m("r")
    if sty is not None:
        rPr = _m("rPr")
        s = _m("sty")
        s.set(f"{{{M_NS}}}val", sty)
        rPr.append(s)
        r.append(rPr)

    w_rPr = _w("rPr")
    rFonts = _w("rFonts")
    rFonts.set(f"{{{W_NS}}}ascii", "Cambria Math")
    rFonts.set(f"{{{W_NS}}}hAnsi", "Cambria Math")
    w_rPr.append(rFonts)
    if font_size_pt:
        sz_val = str(int(round(font_size_pt * 2)))
        sz = _w("sz")
        sz.set(f"{{{W_NS}}}val", sz_val)
        szCs = _w("szCs")
        szCs.set(f"{{{W_NS}}}val", sz_val)
        w_rPr.append(sz)
        w_rPr.append(szCs)
    r.append(w_rPr)

    t = _m("t")
    if text.startswith(" ") or text.endswith(" "):
        t.set(f"{{{XML_NS}}}space", "preserve")
    t.text = text
    r.append(t)
    return r


class LatexToOmmlParser:
    def __init__(self, src: str, font_size_pt: float = 10.5, display: bool = False):
        self.src = src.strip()
        self.pos = 0
        self.n = len(self.src)
        self.font_size_pt = font_size_pt
        self.display = display

    def skip_ws(self):
        while self.pos < self.n and self.src[self.pos].isspace():
            self.pos += 1

    def read_group(self) -> str:
        self.skip_ws()
        if self.pos >= self.n:
            return ""
        if self.src[self.pos] == "{":
            depth = 1
            self.pos += 1
            start = self.pos
            while self.pos < self.n and depth > 0:
                ch = self.src[self.pos]
                if ch == "\\" and self.pos + 1 < self.n:
                    self.pos += 2
                    continue
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                if depth > 0:
                    self.pos += 1
            content = self.src[start:self.pos]
            if self.pos < self.n and self.src[self.pos] == "}":
                self.pos += 1
            return content
        if self.src[self.pos] == "\\":
            return self.read_command_token()
        ch = self.src[self.pos]
        self.pos += 1
        return ch

    def read_command_token(self) -> str:
        start = self.pos
        self.pos += 1  # skip '\'
        if self.pos < self.n and not self.src[self.pos].isalpha():
            self.pos += 1
            return self.src[start:self.pos]
        while self.pos < self.n and self.src[self.pos].isalpha():
            self.pos += 1
        return self.src[start:self.pos]

    def read_delim(self) -> str:
        self.skip_ws()
        if self.pos >= self.n:
            return ""
        if self.src[self.pos] == "\\":
            tok = self.read_command_token()
            return DELIM_MAP.get(tok, tok.lstrip("\\"))
        ch = self.src[self.pos]
        self.pos += 1
        return DELIM_MAP.get(ch, ch)

    def read_until_right(self) -> tuple[str, str]:
        """Read balanced content inside \left ... \right and return (inner_src, right_delim)."""
        depth = 1
        start = self.pos
        while self.pos < self.n:
            if self.src.startswith("\\left", self.pos) and (
                self.pos + 5 == self.n or not self.src[self.pos + 5].isalpha()
            ):
                depth += 1
                self.pos += 5
                continue
            if self.src.startswith("\\right", self.pos) and (
                self.pos + 6 == self.n or not self.src[self.pos + 6].isalpha()
            ):
                depth -= 1
                if depth == 0:
                    inner = self.src[start:self.pos]
                    self.pos += 6
                    rdelim = self.read_delim()
                    return inner, rdelim
                self.pos += 6
                continue
            self.pos += 1
        return self.src[start:], ""

    def sub_parse(self, sub_src: str) -> list:
        return LatexToOmmlParser(sub_src, self.font_size_pt, self.display).parse_nodes()

    def _wrap_container(self, tag: str, nodes: list):
        el = _m(tag)
        for node in nodes:
            el.append(node)
        return el

    def parse_atom(self):
        self.skip_ws()
        if self.pos >= self.n:
            return None

        ch = self.src[self.pos]

        # Brace group
        if ch == "{":
            grp = self.read_group()
            nodes = self.sub_parse(grp)
            if len(nodes) == 1:
                return nodes[0]
            # Wrap multi-node group in an <m:e> placeholder? Caller handles list vs single
            return nodes

        # Commands
        if ch == "\\":
            cmd_tok = self.read_command_token()
            cmd = cmd_tok[1:]

            if cmd == "frac":
                num_s = self.read_group()
                den_s = self.read_group()
                f = _m("f")
                fPr = _m("fPr")
                ft = _m("type")
                ft.set(f"{{{M_NS}}}val", "bar")
                fPr.append(ft)
                f.append(fPr)
                f.append(self._wrap_container("num", self.sub_parse(num_s)))
                f.append(self._wrap_container("den", self.sub_parse(den_s)))
                return f

            if cmd in ("hat", "tilde", "bar", "vec"):
                acc_map = {"hat": "\u0302", "tilde": "\u0303", "bar": "\u0304", "vec": "\u20d7"}
                arg_s = self.read_group()
                acc = _m("acc")
                accPr = _m("accPr")
                chr_el = _m("chr")
                chr_el.set(f"{{{M_NS}}}val", acc_map[cmd])
                accPr.append(chr_el)
                acc.append(accPr)
                acc.append(self._wrap_container("e", self.sub_parse(arg_s)))
                return acc

            if cmd in ("text", "mathrm", "operatorname"):
                txt = self.read_group()
                return make_run(txt, sty="p", font_size_pt=self.font_size_pt)

            if cmd == "mathbf":
                txt = self.read_group()
                return make_run(txt, sty="b", font_size_pt=self.font_size_pt)

            if cmd == "mathbb":
                txt = self.read_group().strip()
                mapped = "".join(MATHBB.get(c, c) for c in txt)
                return make_run(mapped, sty="p", font_size_pt=self.font_size_pt)

            if cmd == "mathcal":
                txt = self.read_group().strip()
                mapped = "".join(MATHCAL.get(c, c) for c in txt)
                return make_run(mapped, sty="p", font_size_pt=self.font_size_pt)

            if cmd == "left":
                ldelim = self.read_delim()
                inner_s, rdelim = self.read_until_right()
                d = _m("d")
                dPr = _m("dPr")
                beg = _m("begChr")
                beg.set(f"{{{M_NS}}}val", ldelim)
                end = _m("endChr")
                end.set(f"{{{M_NS}}}val", rdelim)
                dPr.append(beg)
                dPr.append(end)
                d.append(dPr)
                d.append(self._wrap_container("e", self.sub_parse(inner_s)))
                return d

            if cmd == "begin":
                env = self.read_group().strip()
                end_marker = f"\\end{{{env}}}"
                idx = self.src.find(end_marker, self.pos)
                if idx == -1:
                    body = self.src[self.pos:]
                    self.pos = self.n
                else:
                    body = self.src[self.pos:idx]
                    self.pos = idx + len(end_marker)
                if env == "cases":
                    m_el = _m("m")
                    rows = [r.strip() for r in body.split("\\\\") if r.strip()]
                    max_cols = max((len(r.split("&")) for r in rows), default=1)
                    mPr = _m("mPr")
                    mcs = _m("mcs")
                    mc = _m("mc")
                    mcPr = _m("mcPr")
                    cnt = _m("count")
                    cnt.set(f"{{{M_NS}}}val", str(max_cols))
                    mcJc = _m("mcJc")
                    mcJc.set(f"{{{M_NS}}}val", "left")
                    mcPr.append(cnt)
                    mcPr.append(mcJc)
                    mc.append(mcPr)
                    mcs.append(mc)
                    mPr.append(mcs)
                    m_el.append(mPr)
                    for row in rows:
                        mr = _m("mr")
                        cols = row.split("&")
                        for col in cols:
                            mr.append(self._wrap_container("e", self.sub_parse(col.strip())))
                        m_el.append(mr)
                    return m_el
                return self.sub_parse(body)

            if cmd in ("sum", "prod"):
                nary_chr = "∑" if cmd == "sum" else "∏"
                sub_s, sup_s = "", ""
                for _ in range(2):
                    self.skip_ws()
                    if self.pos < self.n and self.src[self.pos] == "_":
                        self.pos += 1
                        sub_s = self.read_group()
                    elif self.pos < self.n and self.src[self.pos] == "^":
                        self.pos += 1
                        sup_s = self.read_group()
                # Check if followed by a bounded summand or rest of expression
                # In OMML, putting the rest of current group as <m:e> or next factor works;
                # Word renders <m:e> cleanly if it holds the rest of the term/expression.
                rest_nodes = self.parse_nodes()
                nary = _m("nary")
                naryPr = _m("naryPr")
                chr_el = _m("chr")
                chr_el.set(f"{{{M_NS}}}val", nary_chr)
                limLoc = _m("limLoc")
                limLoc.set(f"{{{M_NS}}}val", "undOvr" if self.display else "subSup")
                naryPr.append(chr_el)
                naryPr.append(limLoc)
                nary.append(naryPr)
                nary.append(self._wrap_container("sub", self.sub_parse(sub_s)) if sub_s else _m("sub"))
                nary.append(self._wrap_container("sup", self.sub_parse(sup_s)) if sup_s else _m("sup"))
                nary.append(self._wrap_container("e", rest_nodes) if rest_nodes else _m("e"))
                return nary

            if cmd in ("argmax", "argmin", "max", "min"):
                label = "arg max" if cmd == "argmax" else ("arg min" if cmd == "argmin" else cmd)
                self.skip_ws()
                if self.pos < self.n and self.src[self.pos] == "_":
                    self.pos += 1
                    sub_s = self.read_group()
                    limLow = _m("limLow")
                    limLow.append(_m("limLowPr"))
                    limLow.append(self._wrap_container("e", [make_run(label, sty="p", font_size_pt=self.font_size_pt)]))
                    limLow.append(self._wrap_container("lim", self.sub_parse(sub_s)))
                    return limLow
                return make_run(label, sty="p", font_size_pt=self.font_size_pt)

            if cmd in UPRIGHT_FUNCS:
                return make_run(cmd, sty="p", font_size_pt=self.font_size_pt)

            if cmd in SYMBOLS:
                sym = SYMBOLS[cmd]
                # Keep Greek lowercase variables italic (default) unless relation/operator
                if cmd in ("alpha", "beta", "gamma", "delta", "epsilon", "varepsilon",
                           "theta", "lambda", "mu", "nu", "pi", "rho", "sigma", "tau",
                           "phi", "psi", "omega", "ell"):
                    return make_run(sym, sty=None, font_size_pt=self.font_size_pt)
                return make_run(sym, sty="p", font_size_pt=self.font_size_pt)

            return make_run(cmd, sty="p", font_size_pt=self.font_size_pt)

        # Single characters: letters, digits, operators, punctuation
        self.pos += 1
        if ch.isalpha():
            return make_run(ch, sty=None, font_size_pt=self.font_size_pt)
        if ch == "-":
            return make_run("−", sty="p", font_size_pt=self.font_size_pt)
        return make_run(ch, sty="p", font_size_pt=self.font_size_pt)

    def parse_nodes(self) -> list:
        out = []
        while self.pos < self.n:
            # Preserve single inter-token spaces only if meaningful around relations/commas
            if self.src[self.pos].isspace():
                self.skip_ws()
                if self.pos >= self.n:
                    break
            atom = self.parse_atom()
            if atom is None:
                break

            # Attach optional _sub and ^sup in either order
            sub_s, sup_s = None, None
            for _ in range(2):
                self.skip_ws()
                if self.pos < self.n and self.src[self.pos] == "_":
                    self.pos += 1
                    sub_s = self.read_group()
                elif self.pos < self.n and self.src[self.pos] == "^":
                    self.pos += 1
                    sup_s = self.read_group()

            base_nodes = atom if isinstance(atom, list) else [atom]
            if sub_s is not None and sup_s is not None:
                el = _m("sSubSup")
                el.append(_m("sSubSupPr"))
                el.append(self._wrap_container("e", base_nodes))
                el.append(self._wrap_container("sub", self.sub_parse(sub_s)))
                el.append(self._wrap_container("sup", self.sub_parse(sup_s)))
                out.append(el)
            elif sub_s is not None:
                el = _m("sSub")
                el.append(_m("sSubPr"))
                el.append(self._wrap_container("e", base_nodes))
                el.append(self._wrap_container("sub", self.sub_parse(sub_s)))
                out.append(el)
            elif sup_s is not None:
                el = _m("sSup")
                el.append(_m("sSupPr"))
                el.append(self._wrap_container("e", base_nodes))
                el.append(self._wrap_container("sup", self.sub_parse(sup_s)))
                out.append(el)
            else:
                out.extend(base_nodes)
        return out


def latex_to_omath(latex: str, font_size_pt: float = 10.5, display: bool = False):
    """Build an <m:oMath> element from a LaTeX math expression."""
    oMath = _m("oMath")
    nodes = LatexToOmmlParser(latex, font_size_pt=font_size_pt, display=display).parse_nodes()
    for node in nodes:
        oMath.append(node)
    return oMath


def latex_to_omath_para(latex: str, font_size_pt: float = 10.5, jc: str = "center"):
    """Build a centered display-mode <m:oMathPara> containing <m:oMath>."""
    oMathPara = _m("oMathPara")
    oMathParaPr = _m("oMathParaPr")
    jc_el = _m("jc")
    jc_el.set(f"{{{M_NS}}}val", jc)
    oMathParaPr.append(jc_el)
    oMathPara.append(oMathParaPr)
    oMathPara.append(latex_to_omath(latex, font_size_pt=font_size_pt, display=True))
    return oMathPara


def append_rich_text(paragraph, text: str, font_name: str = "Times New Roman", font_size_pt: float = 10.5, bold: bool = False, italic: bool = False, color_rgb=None):
    """
    Append text to a python-docx paragraph, converting every $...$ span
    into a native Word Equation Editor <m:oMath> object.
    """
    parts = re.split(r"(\$[^$]+\$)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("$") and part.endswith("$") and len(part) >= 2:
            latex = part[1:-1]
            omath = latex_to_omath(latex, font_size_pt=font_size_pt, display=False)
            paragraph._p.append(omath)
        else:
            r = paragraph.add_run(part)
            r.font.name = font_name
            from docx.shared import Pt
            r.font.size = Pt(font_size_pt)
            if bold:
                r.bold = True
            if italic:
                r.italic = True
            if color_rgb is not None:
                r.font.color.rgb = color_rgb
