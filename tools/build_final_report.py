# -*- coding: utf-8 -*-
"""Build the final DOCX report from 09-report-draft.md."""
import os, re, sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from md_docx_lib import (CN_BODY, CN_HEAD, EN_FONT, set_run_font, style_fonts,
                         latex_to_text, add_runs_with_inline, add_page_field,
                         add_table, add_caption)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "09-report-draft.md")
OUT = os.path.join(BASE, "10-final-report.docx")
EQ_DIR = os.path.join(BASE, "figures", "eq")
os.makedirs(EQ_DIR, exist_ok=True)
plt.rcParams["mathtext.fontset"] = "stix"

NAVY = (0x1F, 0x38, 0x64)


def clean_math(tex):
    for a, b in [("\\cmin", "c_{\\min}"), ("\\cmax", "c_{\\max}"),
                 ("\\big(", "("), ("\\big)", ")"), ("\\Big(", "("), ("\\Big)", ")"),
                 ("\\mathbf 1", "\\mathbf{1}"), ("\\mathbf{1}", "1"),
                 ("\\tfrac", "\\frac"), ("\\left", ""), ("\\right", ""),
                 ("\\qquad", "\\quad\\quad"), ("\\,", "\\,"), ("\\;", "\\;")]:
        tex = tex.replace(a, b)
    return tex.strip()


def render_eq(tex, idx):
    path = os.path.join(EQ_DIR, f"eq{idx}.png")
    tex = clean_math(tex)
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, "$" + tex + "$", fontsize=17, color="black")
    fig.savefig(path, dpi=260, bbox_inches="tight", pad_inches=0.06,
                facecolor="white")
    plt.close(fig)
    return path


def cover(doc):
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("同济大学"); set_run_font(r, cn=CN_HEAD, size=30, bold=True, color=NAVY)
    p.paragraph_format.space_after = Pt(6)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("《博弈论及应用》期末研究报告"); set_run_font(r, cn=CN_HEAD, size=18, color=(0x33, 0x33, 0x33))
    p.paragraph_format.space_after = Pt(90)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("序贯公共品博弈在多 LLM 协作中的应用：\nMAC-SPGG 的审校、推理期实现与复现")
    set_run_font(r, cn=CN_HEAD, size=22, bold=True)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(100)
    fields = [("课程名称", "博弈论及应用"), ("学　　号", "＿＿＿＿＿＿＿＿＿＿"),
              ("姓　　名", "＿＿＿＿＿＿＿＿＿＿"), ("所在学院", "＿＿＿＿＿＿＿＿＿＿"),
              ("课程教师", "＿＿＿＿＿＿＿＿＿＿")]
    for k, v in fields:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(10)
        r = p.add_run(k + "："); set_run_font(r, cn=CN_BODY, size=14)
        r = p.add_run(v); set_run_font(r, cn=CN_BODY, size=14)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("2026 年 12 月"); set_run_font(r, cn=CN_BODY, size=14)


def add_header_footer(section):
    section.different_first_page_header_footer = True
    hp = section.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run("同济大学《博弈论及应用》期末研究报告")
    set_run_font(r, size=9, color=(0x70, 0x70, 0x70))
    pPr = hp._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr"); bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "4"); bottom.set(qn("w:color"), "BBBBBB")
    pBdr.append(bottom); pPr.append(pBdr)
    fp = section.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_field(fp)


def build():
    raw = open(SRC, encoding="utf-8").read().splitlines()
    content = []
    started = False
    for line in raw:
        if line.startswith("# "):
            if not started:
                started = True
                continue
        if started:
            content.append(line)

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.4)
    sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.3)
    add_header_footer(sec)

    styles = doc.styles
    style_fonts(styles["Normal"], CN_BODY, EN_FONT, 12)
    styles["Normal"].paragraph_format.line_spacing = 1.5
    for name, size, before, after in [("Heading 1", 16, 16, 10),
                                      ("Heading 2", 14, 12, 6),
                                      ("Heading 3", 12.5, 10, 4)]:
        st = styles[name]
        style_fonts(st, CN_HEAD, EN_FONT, size, bold=True, color=NAVY)
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.first_line_indent = Cm(0)

    cover(doc)

    in_abstract = False
    eq_n = 0
    fig_n = 0
    i = 0
    body_started = False
    while i < len(content):
        line = content[i]
        s = line.strip()
        if not s or s.startswith(">"):
            i += 1; continue
        if s.startswith("## "):
            title = s[3:].strip()
            p = doc.add_paragraph(style="Heading 1")
            if title == "摘要":
                in_abstract = True
                p.paragraph_format.page_break_before = True
            elif title.startswith("1."):
                if not body_started:
                    p.paragraph_format.page_break_before = True
                    body_started = True
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_runs_with_inline(p, title, size=16, cn=CN_HEAD, en=EN_FONT, color=NAVY, base_bold=True)
            i += 1; continue
        if s.startswith("### "):
            title = s[4:].strip()
            p = doc.add_paragraph(style="Heading 2")
            add_runs_with_inline(p, title, size=14, cn=CN_HEAD, en=EN_FONT, color=NAVY, base_bold=True)
            i += 1; continue
        if s == "---":
            if in_abstract:
                in_abstract = False
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(8)
                r = p.add_run("关键词："); set_run_font(r, cn=CN_HEAD, size=12, bold=True)
                r = p.add_run("序贯公共品博弈；多智能体大语言模型；机制设计；MAC-SPGG；复现研究")
                set_run_font(r, size=12)
            i += 1; continue
        # tables
        if s.startswith("|") and i + 1 < len(content) and re.match(r"^\|[\s:\-|]+\|$", content[i + 1].strip()):
            rows = []
            rows.append([c.strip() for c in s.strip("|").split("|")])
            i += 2
            while i < len(content) and content[i].strip().startswith("|"):
                rows.append([c.strip() for c in content[i].strip().strip("|").split("|")])
                i += 1
            add_table(doc, rows)
            continue
        # images
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", s)
        if m:
            alt, rel = m.group(1), m.group(2)
            path = os.path.join(BASE, rel)
            fig_n += 1
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(2)
            p.add_run().add_picture(path, width=Cm(15.8))
            add_caption(doc, f"图 {fig_n}　{alt}", size=9.5)
            i += 1; continue
        # display math
        if s.startswith("$$"):
            body = s[2:]
            if body.rstrip().endswith("$$"):
                tex = body.rstrip()[:-2]
            else:
                buf = [body]
                i += 1
                while i < len(content) and not content[i].strip().endswith("$$"):
                    buf.append(content[i]); i += 1
                if i < len(content):
                    buf.append(content[i].strip()[:-2])
                tex = " ".join(x.strip() for x in buf)
            eq_n += 1
            try:
                img = render_eq(tex, eq_n)
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(4)
                from PIL import Image as _PILImage
                _w, _h = _PILImage.open(img).size
                _asp = _w / max(_h, 1)
                _th = Cm(1.15 if eq_n == 1 else 1.45)
                _tw = _th * _asp
                _maxw = Cm(15.2)
                if _tw > _maxw:
                    _tw = _maxw
                    _th = _tw / _asp
                p.add_run().add_picture(img, width=int(_tw), height=int(_th))
            except Exception as e:
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(latex_to_text(tex)); set_run_font(r, size=11)
                print("eq fallback:", eq_n, e)
            i += 1; continue
        # lists
        is_bullet = bool(re.match(r"^[-*]\s+", s))
        is_num = bool(re.match(r"^\d+\.\s+", s))
        if is_bullet or is_num:
            text = re.sub(r"^[-*]\s+", "", s) if is_bullet else s
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(0.85); pf.first_line_indent = Cm(-0.55)
            pf.space_after = Pt(2 if in_abstract else 3)
            pf.line_spacing = 1.35 if in_abstract else 1.5
            r = p.add_run(("• " if is_bullet else "")); set_run_font(r, size=10.8 if in_abstract else 12, color=NAVY, bold=True)
            add_runs_with_inline(p, text, size=10.8 if in_abstract else 12)
            i += 1; continue
        # normal paragraph (single line in source)
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.74)
        p.paragraph_format.space_after = Pt(2 if in_abstract else 4)
        p.paragraph_format.line_spacing = 1.35 if in_abstract else 1.5
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        add_runs_with_inline(p, s, size=10.8 if in_abstract else 12)
        i += 1

    # Appendix
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.page_break_before = True
    add_runs_with_inline(p, "附录 A　可复现性材料索引", size=16, cn=CN_HEAD, color=NAVY, base_bold=True)
    p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Cm(0.74)
    add_runs_with_inline(p, "本报告全部实验数值均可由实验脚本与运行记录追溯。本文署名作者在课程项目中组织、核对并负责最终内容；研究过程使用了大模型辅助检索、代码生成与文本草拟（具体流程按课程可披露要求决定）。引用他人工作处已在正文标明。主要文件如下：", size=12)
    rows = [["类别", "路径", "说明"],
            ["文献与选题", "01-literature-survey.md / 02-topic-proposals.md", "20 篇文献概览与选题比较"],
            ["理论", "03-theorems.tex / 03-theorems.pdf", "修正版 Theorem 1、罚金冗余充分条件、P=0 局部端点阈值"],
            ["精读", "04-reading-notes.md / 06-paper-alignment.md", "原文五问与逐条对齐"],
            ["实验", "05-experiment-pilot.md / 07-gsm8k-repro.md", "pilot、GSM8K 复现与消融实验记录"],
            ["报告草稿", "09-report-draft.md", "本报告的 Markdown 源稿"],
            ["数据", "runs/*.csv / runs/paired_stats_200.txt", "全部原始输出与配对统计"],
            ["图表", "figures/fig1–fig4.png", "本报告四张图"]]
    add_table(doc, rows)
    p = doc.add_paragraph(); p.paragraph_format.first_line_indent = Cm(0.74)
    add_runs_with_inline(p, "注：报告封面的学号、姓名、学院、课程教师栏留空，请提交前按学校要求补填。", size=10.5)

    doc.save(OUT)
    # verification
    d2 = Document(OUT)
    texts = "\n".join(p.text for p in d2.paragraphs)
    raw_dollar = texts.count("$")
    print("saved", OUT, "paragraphs", len(d2.paragraphs), "tables", len(d2.tables),
          "images", len(d2.inline_shapes), "eq_rendered", eq_n, "figs", fig_n,
          "dollar_left", raw_dollar)
    bad = [p.text[:80] for p in d2.paragraphs if "\\" in p.text]
    print("backslash_paragraphs", len(bad), bad[:3])


if __name__ == "__main__":
    build()
