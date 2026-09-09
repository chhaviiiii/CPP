#!/usr/bin/env python3
"""Render the consolidated CourseInsights PIA Markdown to DOCX and PDF."""

from __future__ import annotations

import html
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    CondPageBreak,
    HRFlowable,
    KeepTogether,
    LongTable,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "CourseInsights_PIA_Responses_2026-09-09.md"
DOCX_OUTPUT = ROOT / "CourseInsights_PIA_Responses_2026-09-09.docx"
PDF_OUTPUT = ROOT / "CourseInsights_PIA_Responses_2026-09-09.pdf"

NAVY = "002145"
BLUE = "0055B7"
LIGHT_BLUE = "E8F1FA"
LIGHT_GREY = "F2F4F7"
MID_GREY = "667085"


def parse_blocks(text: str) -> list[tuple]:
    """Parse the small Markdown subset used by the PIA source."""
    lines = text.splitlines()
    blocks: list[tuple] = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            code: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i].rstrip())
                i += 1
            i += 1
            blocks.append(("code", "\n".join(code)))
            continue
        if stripped == "---":
            blocks.append(("rule",))
            i += 1
            continue
        heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading:
            blocks.append(("heading", len(heading.group(1)), heading.group(2)))
            i += 1
            continue
        if stripped.startswith("|"):
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [cell.strip() for cell in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows))
            continue
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                items.append(re.sub(r"^[-*]\s+", "", lines[i].strip()))
                i += 1
            blocks.append(("list", "bullet", items))
            continue
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            blocks.append(("list", "number", items))
            continue
        if stripped.startswith(">"):
            quote: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            blocks.append(("quote", " ".join(quote)))
            continue

        paragraph = [stripped]
        i += 1
        while i < len(lines):
            next_line = lines[i].strip()
            if (
                not next_line
                or next_line == "---"
                or next_line.startswith("#")
                or next_line.startswith("```")
                or next_line.startswith("|")
                or next_line.startswith(">")
                or re.match(r"^[-*]\s+", next_line)
                or re.match(r"^\d+\.\s+", next_line)
            ):
                break
            paragraph.append(next_line)
            i += 1
        blocks.append(("paragraph", " ".join(paragraph)))
    return blocks


def plain_markdown(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    text = text.replace("**", "").replace("`", "")
    return text


def add_docx_inline(paragraph, text: str) -> None:
    """Add simple bold/code/link Markdown to a Word paragraph."""
    pattern = re.compile(r"(\*\*.+?\*\*|`.+?`|\[[^\]]+\]\([^)]+\))")
    pos = 0
    for match in pattern.finditer(text):
        if match.start() > pos:
            paragraph.add_run(text[pos : match.start()])
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            run.bold = True
        elif token.startswith("`"):
            run = paragraph.add_run(token[1:-1])
            run.font.name = "Menlo"
            run.font.size = Pt(8.5)
        else:
            link = re.match(r"\[([^\]]+)\]\(([^)]+)\)", token)
            paragraph.add_run(f"{link.group(1)} ({link.group(2)})")
        pos = match.end()
    if pos < len(text):
        paragraph.add_run(text[pos:])


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=100, bottom=80, end=100) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("CourseInsights PIA  •  ")
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor.from_string(MID_GREY)
    field_begin = OxmlElement("w:fldChar")
    field_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    field_end = OxmlElement("w:fldChar")
    field_end.set(qn("w:fldCharType"), "end")
    run._r.append(field_begin)
    run._r.append(instr)
    run._r.append(field_end)


def build_docx(blocks: list[tuple]) -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.72)
    section.right_margin = Inches(0.72)
    section.header_distance = Inches(0.25)
    section.footer_distance = Inches(0.3)

    normal = doc.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(9.5)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.05

    for level in range(1, 5):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Aptos Display"
        style.font.color.rgb = RGBColor.from_string(NAVY if level <= 2 else BLUE)
        style.font.bold = True
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(12 if level <= 2 else 8)
        style.paragraph_format.space_after = Pt(4)
    doc.styles["Heading 1"].font.size = Pt(22)
    doc.styles["Heading 2"].font.size = Pt(15)
    doc.styles["Heading 3"].font.size = Pt(12)

    quote_style = doc.styles.add_style("PIA Quote", WD_STYLE_TYPE.PARAGRAPH)
    quote_style.base_style = doc.styles["Normal"]
    quote_style.font.italic = True
    quote_style.font.color.rgb = RGBColor.from_string(NAVY)
    quote_style.paragraph_format.left_indent = Inches(0.3)
    quote_style.paragraph_format.right_indent = Inches(0.2)
    quote_style.paragraph_format.space_before = Pt(4)
    quote_style.paragraph_format.space_after = Pt(7)

    header = section.header.paragraphs[0]
    header.text = "COURSEINSIGHTS  |  PRIVACY & SECURITY ASSESSMENT"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header.runs[0].font.size = Pt(7.5)
    header.runs[0].font.bold = True
    header.runs[0].font.color.rgb = RGBColor.from_string(BLUE)
    add_page_number(section.footer.paragraphs[0])

    first_title = True
    for block in blocks:
        kind = block[0]
        if kind == "heading":
            _, level, text = block
            if level == 1 and not first_title:
                doc.add_page_break()
            paragraph = doc.add_heading(plain_markdown(text), level=min(level, 4))
            if first_title:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                first_title = False
        elif kind == "paragraph":
            paragraph = doc.add_paragraph()
            add_docx_inline(paragraph, block[1])
        elif kind == "quote":
            paragraph = doc.add_paragraph(style="PIA Quote")
            add_docx_inline(paragraph, block[1])
        elif kind == "list":
            _, list_type, items = block
            style = "List Bullet" if list_type == "bullet" else "List Number"
            for item in items:
                paragraph = doc.add_paragraph(style=style)
                add_docx_inline(paragraph, item)
        elif kind == "code":
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.left_indent = Inches(0.2)
            paragraph.paragraph_format.space_before = Pt(4)
            paragraph.paragraph_format.space_after = Pt(7)
            run = paragraph.add_run(block[1])
            run.font.name = "Menlo"
            run.font.size = Pt(7.5)
            shade = OxmlElement("w:shd")
            shade.set(qn("w:fill"), LIGHT_GREY)
            paragraph._p.get_or_add_pPr().append(shade)
        elif kind == "rule":
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(2)
            p_pr = paragraph._p.get_or_add_pPr()
            p_bdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:color"), "B8C7D9")
            p_bdr.append(bottom)
            p_pr.append(p_bdr)
        elif kind == "table":
            rows = block[1]
            if not rows:
                continue
            width = max(len(row) for row in rows)
            table = doc.add_table(rows=len(rows), cols=width)
            table.style = "Table Grid"
            table.autofit = True
            for row_index, source_row in enumerate(rows):
                for col_index in range(width):
                    cell = table.cell(row_index, col_index)
                    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    set_cell_margins(cell)
                    text = source_row[col_index] if col_index < len(source_row) else ""
                    paragraph = cell.paragraphs[0]
                    add_docx_inline(paragraph, text)
                    for run in paragraph.runs:
                        run.font.size = Pt(8)
                    if row_index == 0:
                        shade_cell(cell, NAVY)
                        for run in paragraph.runs:
                            run.font.color.rgb = RGBColor(255, 255, 255)
                            run.font.bold = True
                    elif row_index % 2 == 0:
                        shade_cell(cell, LIGHT_BLUE)
            doc.add_paragraph().paragraph_format.space_after = Pt(1)

    doc.core_properties.title = "CourseInsights Privacy and Security Assessment Responses"
    doc.core_properties.subject = "Fly.io Toronto deployment and UBC PIA close-out"
    doc.core_properties.author = "CourseInsights / UBC Continuing and Professional Programs"
    doc.save(DOCX_OUTPUT)


def pdf_inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r"<font name='Courier'>\1</font>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<link href='\2' color='#0055B7'>\1</link>", text)
    return text


def build_pdf(blocks: list[tuple]) -> None:
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "PIABody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.6,
        leading=11,
        textColor=colors.HexColor("#202A35"),
        spaceAfter=5,
        allowWidows=0,
        allowOrphans=0,
    )
    headings = {
        1: ParagraphStyle(
            "H1",
            parent=body,
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=23,
            textColor=colors.HexColor(f"#{NAVY}"),
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        2: ParagraphStyle(
            "H2",
            parent=body,
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=17,
            textColor=colors.HexColor(f"#{NAVY}"),
            spaceBefore=10,
            spaceAfter=6,
            keepWithNext=True,
        ),
        3: ParagraphStyle(
            "H3",
            parent=body,
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=13,
            textColor=colors.HexColor(f"#{BLUE}"),
            spaceBefore=8,
            spaceAfter=4,
            keepWithNext=True,
        ),
        4: ParagraphStyle(
            "H4",
            parent=body,
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=12,
            textColor=colors.HexColor(f"#{BLUE}"),
            spaceBefore=6,
            spaceAfter=3,
            keepWithNext=True,
        ),
    }
    bullet = ParagraphStyle(
        "Bullet",
        parent=body,
        leftIndent=14,
        firstLineIndent=-7,
        bulletIndent=7,
        spaceAfter=2,
    )
    quote = ParagraphStyle(
        "Quote",
        parent=body,
        leftIndent=18,
        rightIndent=12,
        fontName="Helvetica-Oblique",
        textColor=colors.HexColor(f"#{NAVY}"),
        borderColor=colors.HexColor(f"#{BLUE}"),
        borderWidth=1,
        borderPadding=6,
        spaceBefore=4,
        spaceAfter=7,
    )
    code_style = ParagraphStyle(
        "Code",
        parent=body,
        fontName="Courier",
        fontSize=7,
        leading=8.5,
        leftIndent=8,
        rightIndent=8,
        backColor=colors.HexColor(f"#{LIGHT_GREY}"),
        borderPadding=6,
        spaceBefore=4,
        spaceAfter=7,
    )
    table_header = ParagraphStyle(
        "TableHeader",
        parent=body,
        fontName="Helvetica-Bold",
        fontSize=7.2,
        leading=8.6,
        textColor=colors.white,
        alignment=TA_LEFT,
    )
    table_body = ParagraphStyle(
        "TableBody",
        parent=body,
        fontSize=7.1,
        leading=8.5,
        spaceAfter=0,
    )

    def page_decor(canvas, document):
        canvas.saveState()
        canvas.setFillColor(colors.white)
        canvas.rect(0, 0, letter[0], letter[1], fill=1, stroke=0)
        canvas.setStrokeColor(colors.HexColor("#B8C7D9"))
        canvas.setLineWidth(0.5)
        canvas.line(document.leftMargin, 0.55 * inch, letter[0] - document.rightMargin, 0.55 * inch)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.setFillColor(colors.HexColor(f"#{BLUE}"))
        canvas.drawString(document.leftMargin, letter[1] - 0.38 * inch, "COURSEINSIGHTS  |  PRIVACY & SECURITY ASSESSMENT")
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor(f"#{MID_GREY}"))
        canvas.drawCentredString(letter[0] / 2, 0.34 * inch, f"CourseInsights PIA  •  {document.page}")
        canvas.restoreState()

    document = SimpleDocTemplate(
        str(PDF_OUTPUT),
        pagesize=letter,
        rightMargin=0.58 * inch,
        leftMargin=0.58 * inch,
        topMargin=0.62 * inch,
        bottomMargin=0.68 * inch,
        title="CourseInsights Privacy and Security Assessment Responses",
        author="CourseInsights / UBC Continuing and Professional Programs",
    )
    usable_width = letter[0] - document.leftMargin - document.rightMargin
    story = []
    seen_h1 = False
    for block in blocks:
        kind = block[0]
        if kind == "heading":
            _, level, text = block
            if level == 1 and seen_h1:
                if text == "Executive summary":
                    story.append(PageBreak())
                else:
                    story.append(CondPageBreak(2.2 * inch))
            seen_h1 = True
            story.append(Paragraph(pdf_inline(text), headings[min(level, 4)]))
        elif kind == "paragraph":
            story.append(Paragraph(pdf_inline(block[1]), body))
        elif kind == "quote":
            story.append(Paragraph(pdf_inline(block[1]), quote))
        elif kind == "list":
            _, list_type, items = block
            for index, item in enumerate(items, 1):
                marker = "•" if list_type == "bullet" else f"{index}."
                story.append(Paragraph(pdf_inline(item), bullet, bulletText=marker))
        elif kind == "code":
            story.append(Preformatted(block[1], code_style, maxLineLength=100))
        elif kind == "rule":
            story.append(Spacer(1, 3))
            story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#B8C7D9")))
            story.append(Spacer(1, 3))
        elif kind == "table":
            rows = block[1]
            if not rows:
                continue
            columns = max(len(row) for row in rows)
            if columns == 2:
                col_widths = [usable_width * 0.31, usable_width * 0.69]
            elif columns == 3:
                col_widths = [usable_width * 0.25, usable_width * 0.46, usable_width * 0.29]
            else:
                col_widths = [usable_width / columns] * columns
            rendered = []
            for row_index, row in enumerate(rows):
                style = table_header if row_index == 0 else table_body
                rendered.append(
                    [
                        Paragraph(pdf_inline(row[col] if col < len(row) else ""), style)
                        for col in range(columns)
                    ]
                )
            table_class = Table if len(rendered) <= 8 else LongTable
            table = table_class(rendered, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
            commands = [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{NAVY}")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#AEBBC8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
            for row_index in range(1, len(rendered)):
                if row_index % 2 == 0:
                    commands.append(
                        ("BACKGROUND", (0, row_index), (-1, row_index), colors.HexColor(f"#{LIGHT_BLUE}"))
                    )
            table.setStyle(TableStyle(commands))
            table_group = [table, Spacer(1, 6)]
            if len(rendered) <= 8:
                story.append(KeepTogether(table_group))
            else:
                story.extend(table_group)

    document.build(story, onFirstPage=page_decor, onLaterPages=page_decor)


def main() -> None:
    blocks = parse_blocks(SOURCE.read_text(encoding="utf-8"))
    build_docx(blocks)
    build_pdf(blocks)
    print(DOCX_OUTPUT)
    print(PDF_OUTPUT)


if __name__ == "__main__":
    main()
