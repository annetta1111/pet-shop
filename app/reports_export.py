"""Экспорт отчётов в XLSX и PDF."""
from __future__ import annotations

import os
from datetime import datetime


def export_xlsx(path: str, title: str, subtitle: str, headers: list[str],
                rows: list[list], totals: list[tuple[str, str]]) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Отчёт"

    border = Border(
        left=Side(style="thin", color="D0D0D0"),
        right=Side(style="thin", color="D0D0D0"),
        top=Side(style="thin", color="D0D0D0"),
        bottom=Side(style="thin", color="D0D0D0"),
    )

    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title_cell = sheet.cell(row=1, column=1, value=title)
    title_cell.font = Font(bold=True, size=15)
    title_cell.alignment = Alignment(horizontal="left", vertical="center")

    sheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    subtitle_cell = sheet.cell(row=2, column=1, value=subtitle)
    subtitle_cell.font = Font(size=11, color="6B6B6B")

    header_row = 4
    for column, header in enumerate(headers, start=1):
        cell = sheet.cell(row=header_row, column=column, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="F2F2F2")
        cell.border = border
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row_index, row in enumerate(rows, start=header_row + 1):
        for column, value in enumerate(row, start=1):
            cell = sheet.cell(row=row_index, column=column, value=value)
            cell.border = border
            cell.alignment = Alignment(vertical="center")

    totals_row = header_row + len(rows) + 2
    for index, (label, value) in enumerate(totals):
        label_cell = sheet.cell(row=totals_row + index, column=1, value=label)
        label_cell.font = Font(bold=True)
        value_cell = sheet.cell(row=totals_row + index, column=2, value=value)
        value_cell.font = Font(bold=True)

    widths = [28, 16, 16, 18, 18, 18]
    for index in range(1, len(headers) + 1):
        width = widths[index - 1] if index - 1 < len(widths) else 18
        sheet.column_dimensions[get_column_letter(index)].width = width

    sheet.freeze_panes = f"A{header_row + 1}"
    workbook.save(path)


def _register_font() -> tuple[str, str]:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    regular = r"C:\Windows\Fonts\arial.ttf"
    bold = r"C:\Windows\Fonts\arialbd.ttf"
    if os.path.exists(regular) and os.path.exists(bold):
        try:
            pdfmetrics.registerFont(TTFont("ArialCyr", regular))
            pdfmetrics.registerFont(TTFont("ArialCyr-Bold", bold))
            return "ArialCyr", "ArialCyr-Bold"
        except Exception:
            pass
    return "Helvetica", "Helvetica-Bold"


def export_pdf(path: str, title: str, subtitle: str, headers: list[str],
               rows: list[list], totals: list[tuple[str, str]]) -> None:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    font, font_bold = _register_font()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Title"], fontName=font_bold, fontSize=16, spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle", parent=styles["Normal"], fontName=font, fontSize=10,
        textColor=colors.HexColor("#6B6B6B"), spaceAfter=12,
    )
    cell_style = ParagraphStyle(
        "Cell", parent=styles["Normal"], fontName=font, fontSize=9, leading=11
    )
    head_style = ParagraphStyle(
        "Head", parent=styles["Normal"], fontName=font_bold, fontSize=9, leading=11
    )

    document = SimpleDocTemplate(
        path, pagesize=landscape(A4),
        leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
        title=title,
    )

    story = [Paragraph(title, title_style), Paragraph(subtitle, subtitle_style)]
    table_data = [[Paragraph(str(header), head_style) for header in headers]]
    for row in rows:
        table_data.append([Paragraph(str(value), cell_style) for value in row])

    table = Table(table_data, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2F2F2")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D0D0D0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 10 * mm))

    totals_style = ParagraphStyle(
        "Total", parent=styles["Normal"], fontName=font_bold, fontSize=10, leading=16
    )
    for label, value in totals:
        story.append(Paragraph(f"{label}: {value}", totals_style))

    story.append(Spacer(1, 6 * mm))
    stamp = datetime.now().strftime("%d.%m.%Y %H:%M")
    story.append(Paragraph(f"Сформировано: {stamp}", subtitle_style))

    document.build(story)
