# -*- coding: utf-8 -*-
"""Build the plain-language project explainer DOCX from 12-project-explained-full.md."""
import os, re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from md_docx_lib import (CN_BODY, CN_HEAD, EN_FONT, set_run_font, style_fonts,
                         add_runs_with_inline, add_page_field, add_table)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "12-project-explained-full.md")
OUT = os.path.join(BASE, "12-project-explained.docx")
NAVY = (0x1F, 0x38, 0x64)


def add_footer(sec):
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("这个项目到底做了什么　·　第 "); set_run_font(r, size=9)
    add_page_field(p)
    r = p.add_run(" 页"); set_run_font(r, size=9)


def build():
    lines = open(SRC, encoding="utf-8").read().splitlines()
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.4)
    sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.3)
    add_footer(sec)

    styles = doc.styles
    style_fonts(styles["Normal"], CN_BODY, EN_FONT, 11.5)
    styles["Normal"].paragraph_format.line_spacing = 1.5
    for name, size, before, after in [("Heading 1", 16, 16, 8),
                                      ("Heading 2", 13.5, 12, 6),
                                      ("Heading 3", 12, 10, 4)]:
        st = styles[name]
        style_fonts(st, CN_HEAD, EN_FONT, size, bold=True, color=NAVY)
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.first_line_indent = Cm(0)

    i = 0
    first_h1 = True
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1; continue

        # code fence
        if s.startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i]); i += 1
            i += 1
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(0.8); pf.space_before = Pt(4); pf.space_after = Pt(6)
            pf.line_spacing = 1.15
            r = p.add_run("\n".join(buf))
            r.font.name = "Consolas"
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
            continue

        if s.startswith("# "):
            title = s[2:].strip()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(60)
            p.paragraph_format.space_after = Pt(10)
            add_runs_with_inline(p, title, size=20, cn=CN_HEAD, color=NAVY, base_bold=True)
            first_h1 = False
            i += 1; continue

        if s.startswith("## "):
            title = s[3:].strip()
            p = doc.add_paragraph(style="Heading 1")
            add_runs_with_inline(p, title, size=16, cn=CN_HEAD, color=NAVY, base_bold=True)
            i += 1; continue

        if s.startswith("### "):
            title = s[4:].strip()
            p = doc.add_paragraph(style="Heading 2")
            add_runs_with_inline(p, title, size=13.5, cn=CN_HEAD, color=NAVY, base_bold=True)
            i += 1; continue

        # blockquote
        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip()); i += 1
            text = " ".join(x for x in buf if x)
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(0.8); pf.right_indent = Cm(0.5)
            pf.space_before = Pt(6); pf.space_after = Pt(8)
            pf.line_spacing = 1.4
            add_runs_with_inline(p, text, size=11, color=(0x44, 0x44, 0x44))
            continue

        # table
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            rows = [[c.strip() for c in s.strip("|").split("|")]]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            add_table(doc, rows, total_width_cm=16.2)
            continue

        if s == "---":
            i += 1; continue

        # bullets / numbered
        is_bullet = bool(re.match(r"^[-*]\s+", s))
        is_num = bool(re.match(r"^\d+\.\s+", s))
        if is_bullet or is_num:
            text = re.sub(r"^[-*]\s+", "", s) if is_bullet else s
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(0.9); pf.first_line_indent = Cm(-0.55)
            pf.space_after = Pt(3); pf.line_spacing = 1.45
            r = p.add_run("• " if is_bullet else ""); set_run_font(r, size=11.5, color=NAVY, bold=True)
            add_runs_with_inline(p, text, size=11.5)
            i += 1; continue

        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.74)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.5
        add_runs_with_inline(p, s, size=11.5)
        i += 1

    doc.save(OUT)
    d2 = Document(OUT)
    print("saved", OUT, "paragraphs", len(d2.paragraphs), "tables", len(d2.tables))
    bad = [p.text[:60] for p in d2.paragraphs if "**" in p.text or "`" in p.text]
    print("leftover_markup", len(bad), bad[:3])


if __name__ == "__main__":
    build()
