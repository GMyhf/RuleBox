"""把 docs/REPORT.md 生成课程提交用的 Word 文档。

用法：
    python tools/build_report.py
输出：
    docs/REPORT.docx
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Cm

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "docs" / "REPORT.md"
OUTPUT = ROOT / "docs" / "REPORT.docx"
BODY_FONT = "Microsoft YaHei"
CODE_FONT = "Consolas"
DARK = RGBColor(0x22, 0x2A, 0x36)
ACCENT = RGBColor(0x1F, 0x4E, 0x79)
MUTED = RGBColor(0x59, 0x63, 0x70)


def _set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def _set_paragraph_shading(paragraph, fill: str) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    p_pr.append(shd)


def _set_cell_margins(cell, top=60, bottom=60, left=90, right=90) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for name, value in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{name}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    tc_pr.append(mar)


def _add_page_number(paragraph) -> None:
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr)
    run._r.append(fld_char2)
    run.font.name = BODY_FONT
    run.font.size = Pt(9)
    run.font.color.rgb = MUTED


def _setup_styles(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = DARK
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.paragraph_format.line_spacing = 1.35
    normal.paragraph_format.space_after = Pt(5)

    for name, size, color, before, after in (
        ("Heading 1", 20, ACCENT, 10, 8),
        ("Heading 2", 15, ACCENT, 14, 5),
        ("Heading 3", 12, ACCENT, 10, 3),
    ):
        style = styles[name]
        style.font.name = BODY_FONT
        style.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)


def _inline(paragraph, text: str) -> None:
    """处理 **粗体** 和 `代码`，其余按普通文本写入。"""
    token = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")
    for piece in token.split(text):
        if not piece:
            continue
        if piece.startswith("**") and piece.endswith("**"):
            run = paragraph.add_run(piece[2:-2])
            run.bold = True
        elif piece.startswith("`") and piece.endswith("`"):
            run = paragraph.add_run(piece[1:-1])
            run.font.name = CODE_FONT
            run.element.rPr.rFonts.set(qn("w:eastAsia"), CODE_FONT)
            run.font.size = Pt(9)
        else:
            paragraph.add_run(piece)


def _add_image(doc: Document, alt: str, src: str) -> None:
    path = (REPORT.parent / src).resolve()
    if not path.exists():
        p = doc.add_paragraph()
        _inline(p, f"[缺图：{src}]")
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    run.add_picture(str(path), width=Inches(5.9))
    caption = doc.add_paragraph()
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_after = Pt(6)
    cr = caption.add_run(alt)
    cr.italic = True
    cr.font.size = Pt(8.5)
    cr.font.color.rgb = MUTED


def _add_code(doc: Document, lines: list[str]) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.35)
    p.paragraph_format.right_indent = Cm(0.35)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.08
    _set_paragraph_shading(p, "F2F4F7")
    for index, line in enumerate(lines):
        run = p.add_run(line)
        run.font.name = CODE_FONT
        run.element.rPr.rFonts.set(qn("w:eastAsia"), CODE_FONT)
        run.font.size = Pt(8.6)
        if index < len(lines) - 1:
            run.add_break()


def _add_table(doc: Document, rows: list[list[str]]) -> None:
    if not rows:
        return
    columns = max(len(row) for row in rows)
    table = doc.add_table(rows=len(rows), cols=columns)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for r, row in enumerate(rows):
        # 避免表格行被拆到两页
        tr_pr = table.rows[r]._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)
        for c in range(columns):
            cell = table.cell(r, c)
            cell.text = ""
            _set_cell_margins(cell)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            text = row[c] if c < len(row) else ""
            _inline(p, text)
            for run in p.runs:
                run.font.size = Pt(9)
            if r == 0:
                _set_cell_shading(cell, "DCE6F1")
                for run in p.runs:
                    run.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def _add_cover(doc: Document) -> None:
    for _ in range(3):
        doc.add_paragraph()
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("RuleBox")
    run.font.name = "Arial"
    run.font.size = Pt(42)
    run.bold = True
    run.font.color.rgb = ACCENT
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run("规则盒子")
    run.font.name = BODY_FONT
    run.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    run.font.size = Pt(24)
    run.font.color.rgb = MUTED
    doc.add_paragraph()

    line = doc.add_paragraph()
    line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = line.add_run("计算概论 B · 课程大作业")
    run.font.name = BODY_FONT
    run.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    run.font.size = Pt(15)
    run.font.color.rgb = DARK
    doc.add_paragraph()
    doc.add_paragraph()

    info = [
        ("姓名", "杨文铠"),
        ("院系", "工学院"),
        ("学号", "2600011137"),
        ("项目", "RuleBox（规则盒子）"),
        ("仓库", "https://github.com/Ultra-Y/RuleBox"),
        ("版本", "v1.0.0-final"),
        ("日期", "2026-12-02"),
    ]
    for label, value in info:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(4)
        lr = p.add_run(f"{label}：")
        lr.bold = True
        lr.font.name = BODY_FONT
        lr.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
        lr.font.size = Pt(11)
        vr = p.add_run(value)
        vr.font.name = BODY_FONT
        vr.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
        vr.font.size = Pt(11)
    doc.add_page_break()


def build() -> None:
    text = REPORT.read_text(encoding="utf-8")
    lines = text.splitlines()
    doc = Document()
    _setup_styles(doc)
    section = doc.sections[0]
    section.top_margin = Cm(2.1)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.3)
    section.right_margin = Cm(2.3)
    _add_cover(doc)

    # 页脚页码
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_page_number(footer)

    in_code = False
    code_lines: list[str] = []
    table_lines: list[str] = []
    skip_title = True
    front_matter = True

    def flush_table() -> None:
        nonlocal table_lines
        if not table_lines:
            return
        rows: list[list[str]] = []
        for raw in table_lines:
            cells = [cell.strip() for cell in raw.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells):
                continue
            rows.append(cells)
        _add_table(doc, rows)
        table_lines = []

    for index, raw in enumerate(lines):
        line = raw.rstrip()
        if in_code:
            if line.strip().startswith("```"):
                _add_code(doc, code_lines)
                code_lines = []
                in_code = False
            else:
                code_lines.append(line)
            continue
        if line.strip().startswith("```"):
            flush_table()
            in_code = True
            continue
        if line.strip().startswith("|"):
            table_lines.append(line)
            continue
        flush_table()

        if not line.strip():
            continue
        if line.strip() == "---":
            continue
        if line.startswith("# "):
            if skip_title:
                skip_title = False
                continue
            doc.add_heading(line[2:].strip(), level=1)
            continue
        if line.startswith("## "):
            if front_matter:
                front_matter = False
            heading = line[3:].strip()
            if heading.startswith(("4.", "9.")):
                doc.add_page_break()
            doc.add_heading(heading, level=2)
            continue
        if line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
            continue
        if line.startswith(">"):
            if front_matter:
                continue
            quote = line.lstrip("> ").strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.45)
            p.paragraph_format.space_after = Pt(2)
            _inline(p, quote)
            for run in p.runs:
                run.font.color.rgb = MUTED
            continue
        image = re.fullmatch(r"!\[(.+?)\]\((.+?)\)", line.strip())
        if image:
            _add_image(doc, image.group(1), image.group(2))
            continue
        if re.match(r"^\s*-\s+", line):
            indent = len(line) - len(line.lstrip())
            style = "List Bullet 2" if indent >= 2 else "List Bullet"
            p = doc.add_paragraph(style=style)
            p.paragraph_format.space_after = Pt(3)
            _inline(p, re.sub(r"^\s*-\s+", "", line))
            continue
        numbered = re.match(r"^\s*(\d+)\.\s+(.*)$", line)
        if numbered:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.7)
            p.paragraph_format.first_line_indent = Cm(-0.35)
            p.paragraph_format.space_after = Pt(3)
            _inline(p, f"{numbered.group(1)}. {numbered.group(2)}")
            continue
        p = doc.add_paragraph()
        _inline(p, line.strip())

    if in_code:
        _add_code(doc, code_lines)
    flush_table()

    # 页脚字段在保存后由 Word/LibreOffice 更新；这里不强制。
    doc.save(OUTPUT)
    print(f"WROTE {OUTPUT} ({OUTPUT.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
