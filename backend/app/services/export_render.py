import csv
import io
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, TableStyle
from reportlab.platypus import Table as PdfTable

PDF_MAX_ROWS = 1000
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


@dataclass(frozen=True)
class ReportTable:
    name: str  # used in the CSV file name
    title: str
    headers: list[str]
    rows: list[list[str]]


def safe_text(value: str | None) -> str:
    """Stop spreadsheet apps from running text such as '=HYPERLINK(...)' as a formula."""
    text = value or ""
    return "'" + text if text.startswith(_FORMULA_PREFIXES) else text


def money(value: Decimal) -> str:
    return f"{value:.2f}"


def day(value: datetime | None) -> str:
    return value.date().isoformat() if value else ""


def to_csv(table: ReportTable) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(table.headers)
    writer.writerows(table.rows)
    return buffer.getvalue().encode("utf-8-sig")  # BOM so Excel reads UTF-8 correctly


def to_pdf(title: str, subtitle: str, summary: list[str], tables: list[ReportTable]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=title,
    )
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=styles["BodyText"], fontSize=7.5, leading=9)
    head = ParagraphStyle("head", parent=cell, fontName="Helvetica-Bold")

    story: list[object] = [
        Paragraph(escape(title), styles["Title"]),
        Paragraph(escape(subtitle), styles["Normal"]),
        Spacer(1, 6),
    ]
    story += [Paragraph(escape(line), styles["Normal"]) for line in summary]

    for table in tables:
        story += [Spacer(1, 12), Paragraph(escape(table.title), styles["Heading2"])]
        if not table.rows:
            story.append(Paragraph("No rows.", styles["Normal"]))
            continue
        shown = table.rows[:PDF_MAX_ROWS]
        data = [[Paragraph(escape(h), head) for h in table.headers]]
        data += [[Paragraph(escape(c), cell) for c in row] for row in shown]
        pdf_table = PdfTable(data, repeatRows=1)
        pdf_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDF2EC")),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C5D3C7")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(pdf_table)
        if len(table.rows) > PDF_MAX_ROWS:
            story.append(
                Paragraph(
                    f"Showing the first {PDF_MAX_ROWS} of {len(table.rows)} rows. "
                    "The CSV has every row.",
                    styles["Italic"],
                )
            )
    doc.build(story)
    return buffer.getvalue()
