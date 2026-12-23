"""Markdown -> DOCX helpers for the game-theory final report (python-docx)."""
import os, re
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

CN_BODY = "宋体"
CN_HEAD = "黑体"
EN_FONT = "Times New Roman"


def set_run_font(run, cn=CN_BODY, en=EN_FONT, size=None, bold=None, color=None):
    run.font.name = en
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def style_fonts(style, cn=CN_BODY, en=EN_FONT, size=None, bold=None, color=None):
    style.font.name = en
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = RGBColor(*color)


REPL = [
    ("\\cmin", "c_{\\min}"), ("\\cmax", "c_{\\max}"),
    ("\\big(", "("), ("\\big)", ")"), ("\\Big(", "("), ("\\Big)", ")"),
    ("\\mathbf 1", "1"), ("\\mathbf{1}", "1"), ("\\mathbf c^*", "c^*"),
    ("\\tfrac", "\\frac"), ("\\left", ""), ("\\right", ""),
    ("\\,", " "), ("\\;", " "), ("\\quad", " "), ("\\qquad", "  "),
]

SYM = [
    ("\\alpha", "α"), ("\\beta", "β"), ("\\gamma", "γ"), ("\\Gamma", "Γ"),
    ("\\delta", "δ"), ("\\epsilon", "ε"), ("\\kappa", "κ"), ("\\lambda", "λ"),
    ("\\mu", "μ"), ("\\rho", "ρ"), ("\\tau", "τ"), ("\\theta", "θ"),
    ("\\ell", "ℓ"), ("\\mathcal E", "E"), ("\\mathcal{E}", "E"),
    ("\\partial", "∂"), ("\\dagger", "†"), ("\\approx", "≈"), ("\\le", "≤"),
    ("\\ge", "≥"), ("\\in", "∈"), ("\\to", "→"), ("\\leftrightarrow", "↔"),
    ("\\times", "×"), ("\\cdot", "·"), ("\\cdots", "…"), ("\\dots", "…"),
    ("\\sum", "Σ"), ("\\max", "max"), ("\\min", "min"), ("\\log", "log"),
    ("\\bar L", "L̄"), ("\\bar{L}", "L̄"), ("\\hat P", "P̂"), ("\\hat{P}", "P̂"),
    ("\\mathrm", ""), ("\\text", ""),
]


def _read_group(s, pos):
    n = len(s)
    while pos < n and s[pos] == " ":
        pos += 1
    if pos >= n:
        return "", pos
    if s[pos] != "{":
        return s[pos], pos + 1
    depth = 0
    start = pos + 1
    while pos < n:
        if s[pos] == "{":
            depth += 1
        elif s[pos] == "}":
            depth -= 1
            if depth == 0:
                return s[start:pos], pos + 1
        pos += 1
    return s[start:], n


def _convert_fracs(s):
    out = []
    i = 0
    while True:
        j1 = s.find("\\frac", i)
        j2 = s.find("\\tfrac", i)
        cand = [j for j in (j1, j2) if j >= 0]
        if not cand:
            out.append(s[i:])
            break
        j = min(cand)
        cmd = "\\tfrac" if j == j2 and j2 != j1 else "\\frac"
        out.append(s[i:j])
        pos = j + len(cmd)
        num, pos = _read_group(s, pos)
        den, pos = _read_group(s, pos)
        num = latex_to_text(num)
        den = latex_to_text(den)
        simple = r"^[\w.'^]+$"
        if re.match(simple, num) and re.match(simple, den):
            out.append(num + "/" + den)
        else:
            out.append("(" + num + ")/(" + den + ")")
        i = pos
    return "".join(out)


def latex_to_text(s):
    """Best-effort conversion of inline LaTeX to readable Unicode text."""
    s = s.strip().replace("$$", "").replace("$", "")
    for a, b in REPL:
        s = s.replace(a, b)
    s = s.replace("\\{", "\x01").replace("\\}", "\x02")
    s = _convert_fracs(s)
    for a, b in SYM:
        s = s.replace(a, b)
    s = re.sub(r"_\{([^{}]*)\}", r"_\1", s)
    s = re.sub(r"\^\{([^{}]*)\}", r"^\1", s)
    s = s.replace("\\ ", " ")
    s = re.sub(r"\\([A-Za-z]+)", r"\1", s)
    s = s.replace("{", "").replace("}", "")
    s = s.replace("\x01", "{").replace("\x02", "}")
    s = s.replace("^†", "†").replace("^*", "*").replace("^2", "²")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def add_runs_with_inline(p, text, size=12, cn=CN_BODY, en=EN_FONT, color=None, base_bold=False):
    """Render **bold** (which may contain inline $math$) and inline math."""
    for chunk in re.split(r"(\*\*.+?\*\*)", text):
        if not chunk:
            continue
        bold = base_bold
        if chunk.startswith("**") and chunk.endswith("**") and len(chunk) > 4:
            chunk = chunk[2:-2]
            bold = True
        for part in re.split(r"(\$[^$]+\$)", chunk):
            if not part:
                continue
            if part.startswith("$") and part.endswith("$") and len(part) > 1:
                part = latex_to_text(part)
            part = part.replace("`", "")
            if not part:
                continue
            r = p.add_run(part)
            set_run_font(r, cn=cn, en=en, size=size, bold=bold, color=color)


def add_page_field(paragraph):
    run = paragraph.add_run()
    fldChar1 = OxmlElement("w:fldChar"); fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText"); instrText.set(qn("xml:space"), "preserve"); instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar"); fldChar2.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1); run._r.append(instrText); run._r.append(fldChar2)
    set_run_font(run, size=9, color=(0x60, 0x60, 0x60))


def shade_cell(cell, hexcolor="EDF2F7"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def add_table(doc, rows, total_width_cm=None, weights=None):
    ncols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    if total_width_cm and ncols > 1:
        if not weights:
            weights = []
            for j in range(ncols):
                longest = max(len(r[j]) if j < len(r) else 0 for r in rows)
                weights.append(max(10, min(longest, 46)))
        tot = float(sum(weights))
        table.autofit = False
        tblPr = table._tbl.tblPr
        layout = OxmlElement("w:tblLayout"); layout.set(qn("w:type"), "fixed")
        tblPr.append(layout)
        for j in range(ncols):
            w = Cm(total_width_cm * weights[j] / tot)
            table.columns[j].width = w
            for row in table.rows:
                row.cells[j].width = w
    # repeat header row on page breaks and keep rows from splitting
    trPr = table.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    for row in table.rows:
        rpr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); rpr.append(cs)
    for i, row in enumerate(rows):
        for j in range(ncols):
            text = row[j] if j < len(row) else ""
            cell = table.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (i == 0 or len(text) < 22) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            add_runs_with_inline(p, text, size=9.5, base_bold=(i == 0))
            if i == 0:
                shade_cell(cell)
    # spacing after table
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_caption(doc, text, size=9.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run(text)
    set_run_font(r, size=size, color=(0x44, 0x44, 0x44))
