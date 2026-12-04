"""把论文 Markdown 初稿转换为 Word（.docx）。

用法：<bundled python> scripts/md_to_docx.py
说明：
- 标题按 # 层级映射到 Word 标题样式（# → 标题、## → 标题 1 ……）；
- 表格转 Word 表格（Table Grid）；列表转项目符号/编号；
- ```mermaid 代码块转成「插图占位」并在文末附录 C 保留源码，便于后续渲染替换；
- 正文宋体小四、1.5 倍行距、首行缩进；页脚加页码。
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "基于LangChain的乐学萌宠小程序设计与实现.md"
# 说明：当前环境的 shell 进程对 docs/ 目录没有写权限（Agent 文件工具可以写），
# 因此 Word 输出放在工作区根目录，交付时再手动移动到 docs/ 或论文提交目录。
OUT = ROOT / "论文初稿-乐学萌宠.docx"

INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")
TABLE_SEP = re.compile(r"^\|[\s:\-|]+\|$")


def set_style_font(style, latin: str, eastasia: str, size: float | None = None, bold=None):
    style.font.name = latin
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi"):
        rfonts.set(qn(attr), latin)
    rfonts.set(qn("w:eastAsia"), eastasia)
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold


def add_inline(paragraph, text: str) -> None:
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2].replace("`", ""))
            run.bold = True
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.font.size = Pt(9)
            run.font.name = "Consolas"
            run._element.get_or_add_rPr()
            rfonts = run._element.rPr.find(qn("w:rFonts"))
            if rfonts is None:
                rfonts = OxmlElement("w:rFonts")
                run._element.rPr.append(rfonts)
            rfonts.set(qn("w:eastAsia"), "宋体")
        else:
            paragraph.add_run(part.replace("\\|", "|"))


def _mark_table_rows(table) -> None:
    """表头跨页重复 + 单行不被拆到两页，避免论文表格读起来断裂。"""
    for index, row in enumerate(table.rows):
        tr_pr = row._tr.get_or_add_trPr()
        if index == 0:
            header = OxmlElement("w:tblHeader")
            header.set(qn("w:val"), "true")
            tr_pr.append(header)
        cant_split = OxmlElement("w:cantSplit")
        cant_split.set(qn("w:val"), "true")
        tr_pr.append(cant_split)


def _apply_column_widths(table, header: list[str], rows: list[list[str]]) -> None:
    """按内容长度分配列宽，避免长英文键名/中文长句被挤成竖排。"""
    weights: list[int] = []
    for index in range(len(header)):
        texts = [header[index]] + [row[index] for row in rows if index < len(row)]
        longest = max((len(text) for text in texts), default=4)
        weights.append(min(max(longest, 4), 40))
    total = sum(weights) or 1
    usable_cm = 15.0  # A4 宽 21cm - 左右页边距 3cm*2
    table.autofit = False
    for index, weight in enumerate(weights):
        width = Cm(max(1.8, usable_cm * weight / total))
        table.columns[index].width = width
        for cell in table.columns[index].cells:
            cell.width = width


def add_page_number(section) -> None:
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(end)


_CN_DIGITS = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def _chapter_number(text: str) -> int | None:
    match = re.match(r"^第([一二三四五六七八九十]+)章", text)
    if not match:
        return None
    raw = match.group(1)
    if raw == "十":
        return 10
    if "十" in raw:
        tens, _, ones = raw.partition("十")
        return (_CN_DIGITS.get(tens, 1) if tens else 1) * 10 + (_CN_DIGITS.get(ones, 0) if ones else 0)
    return _CN_DIGITS.get(raw)


def _east_asia(run, name: str = "宋体") -> None:
    rpr = run._r.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:eastAsia"), name)


def build_document(lines: list[str]) -> tuple[Document, list[tuple[str, list[str]]]]:
    doc = Document()
    section = doc.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21.0)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(3.0)
    add_page_number(section)

    set_style_font(doc.styles["Normal"], "Times New Roman", "宋体", 12)
    normal = doc.styles["Normal"].paragraph_format
    normal.line_spacing = 1.5
    normal.space_after = Pt(0)
    for level, size in ((0, 22), (1, 16), (2, 14), (3, 12), (4, 12)):
        name = "Title" if level == 0 else f"Heading {level}"
        try:
            style = doc.styles[name]
            set_style_font(style, "Times New Roman", "黑体", size, bold=True)
            # 论文正文标题用黑色，避免 Word 默认的蓝色主题色
            style.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
        except KeyError:
            continue

    mermaid_blocks: list[tuple[str, list[str]]] = []
    title_seen = False
    chapter = 1
    table_seq: dict[int, int] = {}
    figure_seq: dict[int, int] = {}
    last_heading = ""
    i = 0
    total = len(lines)
    while i < total:
        raw = lines[i]
        line = raw.rstrip("\n")
        stripped = line.strip()

        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            block: list[str] = []
            i += 1
            while i < total and not lines[i].strip().startswith("```"):
                block.append(lines[i].rstrip("\n"))
                i += 1
            i += 1
            if lang == "mermaid":
                figure_seq[chapter] = figure_seq.get(chapter, 0) + 1
                label = f"图 {chapter}-{figure_seq[chapter]}"
                mermaid_blocks.append((label, block))
                placeholder = doc.add_paragraph()
                placeholder.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = placeholder.add_run(f"{label}（插图占位：mermaid 源码见附录 C，渲染后替换）")
                run.italic = True
                run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
                _east_asia(run)
                continue
            for code_line in block or [""]:
                paragraph = doc.add_paragraph(style="No Spacing")
                run = paragraph.add_run(code_line)
                run.font.name = "Consolas"
                run.font.size = Pt(9)
            continue

        if stripped.startswith("|") and i + 1 < total and TABLE_SEP.match(lines[i + 1].strip()):
            header = [cell.strip() for cell in stripped.strip("|").split("|")]
            rows: list[list[str]] = []
            i += 2
            while i < total and lines[i].strip().startswith("|"):
                rows.append([cell.strip() for cell in lines[i].strip().strip("|").split("|")])
                i += 1
            table_seq[chapter] = table_seq.get(chapter, 0) + 1
            caption = doc.add_paragraph()
            caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
            caption.paragraph_format.space_before = Pt(6)
            caption.paragraph_format.space_after = Pt(3)
            cap_text = f"表 {chapter}-{table_seq[chapter]}"
            if last_heading:
                cap_text += f" {last_heading}"
            cap_run = caption.add_run(cap_text)
            cap_run.bold = True
            cap_run.font.size = Pt(10.5)
            _east_asia(cap_run, "黑体")

            table = doc.add_table(rows=1, cols=len(header))
            table.style = "Table Grid"
            table.autofit = True
            for col, text in enumerate(header):
                cell = table.rows[0].cells[col]
                cell.text = ""
                add_inline(cell.paragraphs[0], text)
                for run in cell.paragraphs[0].runs:
                    run.bold = True
                    run.font.size = Pt(10)
            for row in rows:
                cells = table.add_row().cells
                for col, text in enumerate(row[: len(header)]):
                    cells[col].text = ""
                    add_inline(cells[col].paragraphs[0], text)
                    for run in cells[col].paragraphs[0].runs:
                        run.font.size = Pt(10)
            _mark_table_rows(table)
            _apply_column_widths(table, header, rows)
            doc.add_paragraph()
            continue

        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            text = stripped[level:].strip()
            number = _chapter_number(text)
            if number is not None:
                chapter = number
            if level >= 3 and number is None:
                last_heading = re.sub(r"^\d+(?:\.\d+)*[.、]?\s*", "", text)
            if not title_seen and level == 1:
                doc.add_heading(text, level=0)
                title_seen = True
            else:
                doc.add_heading(text, level=min(level - 1, 4))
            i += 1
            continue

        if stripped.startswith(">"):
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.left_indent = Cm(0.74)
            add_inline(paragraph, stripped.lstrip("> ").strip())
            for run in paragraph.runs:
                run.italic = True
                run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
            i += 1
            continue

        if re.match(r"^\s*[-*]\s+", line):
            text = re.sub(r"^\s*[-*]\s+", "", line)
            paragraph = doc.add_paragraph(style="List Bullet")
            add_inline(paragraph, text)
            i += 1
            continue

        if re.match(r"^\s*\d+[.、]\s+", line):
            text = re.sub(r"^\s*\d+[.、]\s+", "", line)
            paragraph = doc.add_paragraph(style="List Number")
            add_inline(paragraph, text)
            i += 1
            continue

        if not stripped:
            i += 1
            continue

        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Pt(24)
        add_inline(paragraph, stripped)
        i += 1

    if mermaid_blocks:
        doc.add_page_break()
        doc.add_heading("附录 C 图形源码（mermaid，供渲染后替换正文占位）", level=1)
        for caption, block in mermaid_blocks:
            doc.add_paragraph(f"{caption}：")
            for code_line in block:
                paragraph = doc.add_paragraph(style="No Spacing")
                run = paragraph.add_run(code_line)
                run.font.name = "Consolas"
                run.font.size = Pt(8)
    return doc, mermaid_blocks


def main() -> None:
    lines = SRC.read_text(encoding="utf-8").splitlines()
    doc, mermaid_blocks = build_document(lines)
    doc.save(OUT)

    # 复核：段落/表格计数与中文字数
    check = Document(OUT)
    chinese = 0
    for paragraph in check.paragraphs:
        chinese += len(re.findall(r"[\u4e00-\u9fff]", paragraph.text))
    for table in check.tables:
        for row in table.rows:
            for cell in row.cells:
                chinese += len(re.findall(r"[\u4e00-\u9fff]", cell.text))
    print(f"output = {OUT}")
    print(f"paragraphs = {len(check.paragraphs)}, tables = {len(check.tables)}")
    print(f"chinese_chars = {chinese}, mermaid_placeholders = {len(mermaid_blocks)}")


if __name__ == "__main__":
    main()