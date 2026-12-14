"""生成《树枝工坊 BranchCraft 使用说明书》Word 文档。"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = Path(__file__).resolve().parents[1]
S = BASE / "artifacts" / "simulation" / "shots"
T = BASE / "artifacts" / "timeline-demo" / "shots"
H = BASE / "artifacts" / "thesis" / "shots"
M = BASE / "artifacts" / "manual" / "shots"

OUT = BASE / "docs" / "树枝工坊使用说明书.docx"

BODY_FONT = "宋体"
HEAD_FONT = "微软雅黑"
MONO_FONT = "Consolas"

ACCENT = RGBColor(0x5B, 0x4B, 0xD6)
MUTED = RGBColor(0x66, 0x6E, 0x85)


# ---------------------------------------------------------------- 基础工具
def set_run_font(run, name: str, size: float | None = None, bold: bool | None = None,
                 color: RGBColor | None = None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def setup_page(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.4)


def setup_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.paragraph_format.line_spacing = 1.45
    normal.paragraph_format.space_after = Pt(6)

    specs = {
        "Heading 1": (18, True, ACCENT, 18, 10),
        "Heading 2": (14, True, RGBColor(0x22, 0x26, 0x33), 14, 6),
        "Heading 3": (12, True, RGBColor(0x44, 0x48, 0x55), 10, 4),
        "Title": (32, True, ACCENT, 0, 0),
    }
    for name, (size, bold, color, before, after) in specs.items():
        st = doc.styles[name]
        st.font.name = HEAD_FONT
        st.font.size = Pt(size)
        st.font.bold = bold
        st.font.color.rgb = color
        st.element.rPr.rFonts.set(qn("w:eastAsia"), HEAD_FONT)
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True


def shade_paragraph(p, fill: str) -> None:
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def shade_cell(cell, fill: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def add_field(paragraph, instr: str, placeholder: str = ""):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    text = OxmlElement("w:instrText")
    text.set(qn("xml:space"), "preserve")
    text.text = instr
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(text)
    run._r.append(sep)
    run._r.append(t)
    run._r.append(end)


def add_page_number_footer(section, label: str) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(label + "    第 ")
    set_run_font(run, BODY_FONT, 9, color=MUTED)
    add_field(p, " PAGE ")
    run2 = p.add_run(" 页")
    set_run_font(run2, BODY_FONT, 9, color=MUTED)


def add_header(section, text: str) -> None:
    header = section.header
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(text)
    set_run_font(run, HEAD_FONT, 9, color=MUTED)


def h1(doc, text: str):
    return doc.add_heading(text, level=1)


def h2(doc, text: str):
    return doc.add_heading(text, level=2)


def h3(doc, text: str):
    return doc.add_heading(text, level=3)


def para(doc, text: str, bold: bool = False, indent: bool = True, size: float = 10.5):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Pt(21)
    run = p.add_run(text)
    set_run_font(run, BODY_FONT, size, bold=bold)
    return p


def bullet(doc, text: str, level: int = 0):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(0.75 + 0.6 * level)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(text)
    set_run_font(run, BODY_FONT, 10.5)
    return p


def step(doc, index: int, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_after = Pt(4)
    num = p.add_run(f"步骤 {index}  ")
    set_run_font(num, HEAD_FONT, 10, bold=True, color=ACCENT)
    run = p.add_run(text)
    set_run_font(run, BODY_FONT, 10.5)
    return p


def note(doc, text: str, kind: str = "提示"):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    shade_paragraph(p, "F3F1FF" if kind == "提示" else "FFF6E8")
    tag = p.add_run(f"【{kind}】")
    set_run_font(tag, HEAD_FONT, 9.5, bold=True, color=ACCENT)
    run = p.add_run(text)
    set_run_font(run, BODY_FONT, 9.5)
    return p


def code(doc, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    shade_paragraph(p, "F5F6F8")
    run = p.add_run(text)
    run.font.name = MONO_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), MONO_FONT)
    run.font.size = Pt(9)
    return p


def figure(doc, path: Path, caption: str, width: float = 15.2):
    if not path.exists():
        p = doc.add_paragraph()
        run = p.add_run(f"（缺少截图：{path.name}）")
        set_run_font(run, BODY_FONT, 9, color=MUTED)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(12)
    run = cap.add_run(caption)
    set_run_font(run, HEAD_FONT, 9, color=MUTED)


def table(doc, headers: list[str], rows: list[list[str]], widths: list[float] | None = None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, name in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        run = p.add_run(name)
        set_run_font(run, HEAD_FONT, 9.5, bold=True)
        shade_cell(hdr[i], "EDEBFB")
    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            run = p.add_run(str(value))
            set_run_font(run, BODY_FONT, 9.5)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
