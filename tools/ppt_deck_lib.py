# -*- coding: utf-8 -*-
"""Small design helpers for the final defense deck (python-pptx)."""
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

NAVY = RGBColor(0x14, 0x27, 0x46)
BLUE = RGBColor(0x2E, 0x5C, 0x8A)
TEAL = RGBColor(0x2A, 0x9D, 0x8F)
ORANGE = RGBColor(0xE7, 0x6F, 0x51)
DARK = RGBColor(0x1F, 0x29, 0x37)
GRAY = RGBColor(0x60, 0x6B, 0x7A)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)
LIGHT2 = RGBColor(0xE8, 0xEE, 0xF5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Microsoft YaHei"


def set_run(run, size=18, color=DARK, bold=False, font=FONT):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_rich_runs(paragraph, text, size=18, color=DARK, bold=False):
    """Very small **bold** markup parser."""
    for i, chunk in enumerate(text.split("**")):
        if not chunk:
            continue
        r = paragraph.add_run()
        r.text = chunk
        set_run(r, size=size, color=color, bold=(bold or i % 2 == 1))


def add_textbox(slide, x, y, w, h, text, size=18, color=DARK, bold=False,
                align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.15,
                font=FONT, margins=(0.02, 0.02, 0.02, 0.02)):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(margins[0]); tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2]); tf.margin_bottom = Inches(margins[3])
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(0)
        add_rich_runs(p, line, size=size, color=color, bold=bold)
    return box


def add_bullets(slide, x, y, w, h, items, size=17, color=DARK, bullet="●",
                bullet_color=ORANGE, space_after=10, line_spacing=1.15,
                bullet_size=9):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        r = p.add_run(); r.text = bullet + "  "
        set_run(r, size=bullet_size, color=bullet_color, bold=True)
        add_rich_runs(p, item, size=size, color=color)
    return box


def add_card(slide, x, y, w, h, fill=LIGHT, line=None, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius:
        try:
            shp.adjustments[0] = 0.06
        except Exception:
            pass
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(1)
    shp.shadow.inherit = False
    return shp


def add_header(slide, title, kicker, page, total=13):
    # left accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.14), Inches(7.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = ORANGE; bar.line.fill.background()
    add_textbox(slide, 0.55, 0.30, 9.0, 0.32, kicker, size=10.5,
                color=ORANGE, bold=True)
    add_textbox(slide, 0.55, 0.62, 12.1, 0.72, title, size=27, color=NAVY, bold=True)
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.58), Inches(1.38),
                                Inches(1.1), Inches(0.045))
    ln.fill.solid(); ln.fill.fore_color.rgb = ORANGE; ln.line.fill.background()
    add_textbox(slide, 0.55, 7.12, 8.0, 0.24,
                "同济大学《博弈论及应用》期末报告｜序贯公共品博弈与多 LLM 协作",
                size=8.5, color=GRAY)
    add_textbox(slide, 12.15, 7.10, 0.7, 0.26, f"{page:02d}", size=10,
                color=GRAY, align=PP_ALIGN.RIGHT)


def add_picture_fit(slide, path, x, y, w, h, caption=None, cap_color=GRAY):
    iw, ih = Image.open(path).size
    ar = iw / ih
    if w / h > ar:
        ph = h; pw = h * ar
    else:
        pw = w; ph = w / ar
    px = x + (w - pw) / 2
    py = y + (h - ph) / 2
    slide.shapes.add_picture(path, Inches(px), Inches(py), Inches(pw), Inches(ph))
    if caption:
        add_textbox(slide, x, y + h + 0.04, w, 0.26, caption, size=9.5,
                    color=cap_color, align=PP_ALIGN.CENTER)
    return pw, ph


def add_table(slide, data, x, y, w, h, col_widths=None, font_size=11.5,
              header_size=11.5, first_col_bold=True, row_height=None,
              align_center=True):
    rows, cols = len(data), len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    if col_widths:
        total = sum(col_widths)
        for j, cw in enumerate(col_widths):
            table.columns[j].width = Emu(int(Inches(w) * cw / total))
    for i in range(rows):
        if row_height:
            table.rows[i].height = Inches(row_height if i else row_height)
        for j in range(cols):
            cell = table.cell(i, j)
            cell.margin_left = Inches(0.06); cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.025); cell.margin_bottom = Inches(0.025)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            if i == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = LIGHT if i % 2 == 0 else WHITE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if (align_center or j > 0) else PP_ALIGN.LEFT
            p.space_after = Pt(0)
            txt = str(data[i][j])
            r = p.add_run(); r.text = txt
            set_run(r, size=header_size if i == 0 else font_size,
                    color=WHITE if i == 0 else DARK,
                    bold=(i == 0 or (first_col_bold and j == 0)))
    return table


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text
