"""Generate a printable copy of the calculator's current results."""

from io import BytesIO
from pathlib import Path
from threading import Lock
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, PolyLine, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


FONT_NAME = "SKAI Report"
FONT_FILE = Path(__file__).with_name("assets") / "DejaVuSans-report.ttf"
PDF_LOCK = Lock()

INK = colors.HexColor("#16253F")
MUTED = colors.HexColor("#4A607C")
BLUE = colors.HexColor("#155AD5")
PANEL = colors.HexColor("#F2F6FD")
ACCENT = colors.HexColor("#E4EFFF")
RULE = colors.HexColor("#DAE6F7")
GREEN = colors.HexColor("#126B40")
RED = colors.HexColor("#A52C3D")
YELLOW = colors.HexColor("#A47300")


def report_number(value):
    return f"{value:,.0f}".replace(",", " ")


def paragraph(text, *, size=9, color=INK, align=0, after=0, heading=False):
    style = ParagraphStyle(
        "SKAI", fontName=FONT_NAME, fontSize=size, leading=size * 1.43,
        textColor=color, alignment=align, spaceAfter=after, keepWithNext=heading,
    )
    return Paragraph(escape(str(text)), style)


def heading(text):
    return paragraph(text, size=15, color=BLUE, after=9, heading=True)


def report_table(headers, rows, width, fractions, *, number_columns=(), signed_column=None, compact=False):
    content = [[
        paragraph(value, size=8, color=MUTED, align=TA_RIGHT if column in number_columns else 0)
        for column, value in enumerate(headers)
    ]]
    for row in rows:
        cells = []
        for column, value in enumerate(row):
            color = INK
            if column == signed_column:
                color = RED if value < 0 else GREEN if value > 0 else INK
                value = report_number(value)
            cells.append(paragraph(value, size=8, color=color, align=TA_RIGHT if column in number_columns else 0))
        content.append(cells)
    table = LongTable(content, colWidths=[width * fraction for fraction in fractions], repeatRows=1, hAlign="LEFT")
    pad = 3 if compact else 6
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PANEL]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, RULE),
    ]))
    return table


def summary_cards(cards, width):
    tiles = [
        [paragraph(label, size=8, color=MUTED, after=4), paragraph(value, size=14, color=color)]
        for label, value, color in cards
    ]
    table = Table([tiles[:3], tiles[3:]], colWidths=[width / 3] * 3, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PANEL),
        ("INNERGRID", (0, 0), (-1, -1), 5, colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    return table


def payoff_chart(monthly, currency, width):
    drawing = Drawing(width, 174)
    values = [row[3] for row in monthly]
    lower, upper = min(0, *values), max(0, *values)
    if lower == upper:
        lower, upper = -1, 1
    left, right, bottom, top = 69, width - 18, 30, 147
    span = len(values) - 1
    points = [
        (left + index * (right - left) / span, bottom + (value - lower) * (top - bottom) / (upper - lower))
        for index, value in enumerate(values)
    ]
    zero = bottom - lower * (top - bottom) / (upper - lower)
    for value, y in ((lower, bottom), (0, zero), (upper, top)):
        if value == 0 and y != zero:
            continue
        label = f"{value / 1_000_000:.1f} млн" if abs(value) >= 1_000_000 else report_number(value)
        drawing.add(Line(left, y, right, y, strokeColor=YELLOW if value == 0 else RULE, strokeWidth=0.65))
        drawing.add(String(left - 8, y - 2, label, fontName=FONT_NAME, fontSize=8, fillColor=MUTED, textAnchor="end"))
    drawing.add(String(0, top + 16, currency, fontName=FONT_NAME, fontSize=8, fillColor=MUTED))
    for index in range(0, span + 1, max(1, span // 6)):
        drawing.add(String(points[index][0], 14, str(index), fontName=FONT_NAME, fontSize=8, fillColor=MUTED, textAnchor="middle"))
    drawing.add(String(right, 1, "Месяц", fontName=FONT_NAME, fontSize=8, fillColor=MUTED, textAnchor="end"))
    drawing.add(PolyLine([coordinate for point in points for coordinate in point], strokeColor=BLUE, strokeWidth=2))
    return drawing


def on_page(canvas, document):
    canvas.saveState()
    page_width, page_height = document.pagesize
    canvas.setFillColor(BLUE)
    canvas.roundRect(document.leftMargin + 6, page_height - 45, 54, 22, 5, stroke=0, fill=1)
    canvas.setFont(FONT_NAME, 10)
    canvas.setFillColor(colors.white)
    canvas.drawCentredString(document.leftMargin + 33, page_height - 38, "SKAI")
    canvas.setFillColor(MUTED)
    canvas.setFont(FONT_NAME, 8)
    canvas.drawRightString(page_width - document.rightMargin - 6, page_height - 38, "Калькулятор автопарка")
    canvas.setStrokeColor(RULE)
    canvas.line(document.leftMargin + 6, 42, page_width - document.rightMargin - 6, 42)
    canvas.drawString(document.leftMargin + 6, 28, "Прогноз по параметрам сценария")
    canvas.drawRightString(page_width - document.rightMargin - 6, 28, str(document.page))
    canvas.restoreState()


def build_report_pdf(report):
    """Render a snapshot of the results without changing the model or session state."""
    # ReportLab's embedded font registry is shared by PDF downloads.
    with PDF_LOCK:
        if FONT_NAME not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(FONT_NAME, str(FONT_FILE)))
        return render_report_pdf(report)


def render_report_pdf(report):
    stream = BytesIO()
    doc = SimpleDocTemplate(
        stream, pagesize=A4, leftMargin=32, rightMargin=32, topMargin=60, bottomMargin=50,
        title="SKAI — Расчёт TCO и ROI автопарка", author="SKAI",
    )
    width = doc.width - 12
    currency = report["currency"]
    monthly = report["monthly"]
    story = [
        paragraph("Расчёт TCO и ROI автопарка", size=22, after=8),
        paragraph(f'{report["mode"]} · {report["horizon"]} мес. · {report["fleet_size"]} ТС', color=MUTED, after=14),
        heading("Экономика проекта"),
        summary_cards([
            (label, value, GREEN if sign == "gain" else RED if sign == "loss" else YELLOW if sign == "risk" else INK)
            for label, value, sign in report["summary"]
        ], width),
        Spacer(1, 13),
        *[paragraph(line, after=7) for line in report["takeaways"]],
        Spacer(1, 9),
        heading("Накопленный эффект проекта"),
        payoff_chart(monthly, currency, width),
        Spacer(1, 6),
        paragraph("Горизонтальная линия отмечает нулевой эффект. Полный помесячный расчёт приведён в конце отчёта.", size=8, color=MUTED),
        PageBreak(),
        heading("Парк и исходные данные"),
        paragraph(f'Суммарный пробег парка — {report_number(report["mileage"])} км в год.', color=MUTED, after=7),
        report_table(
            ["Категория ТС", "ТС", "Пробег ТС, км/год", "Расход, л/100 км", "ДТП/год", f"Ущерб за ДТП, {currency}"],
            report["fleet"], width, [0.34, 0.07, 0.16, 0.14, 0.10, 0.19], number_columns=(1, 2, 3, 4, 5),
        ),
        Spacer(1, 17),
    ]
    if report["modules"]:
        story.extend([
            heading("Модули в расчёте проекта"),
            report_table(
                ["Модуль", "Охват, ТС", f"CAPEX, {currency}", f"OPEX, {currency}/мес."],
                report["modules"], width, [0.43, 0.15, 0.19, 0.23], number_columns=(1, 2, 3),
            ),
            Spacer(1, 17),
        ])
    story.extend([
        heading("Расходы и экономия по статьям"),
        report_table(
            ["Статья", f"До внедрения, {currency}/мес.", f"Экономия, {currency}/мес."],
            report["expenses"], width, [0.53, 0.24, 0.23], number_columns=(1, 2), compact=True,
        ),
        PageBreak(),
    ])
    if report["video_rows"]:
        story.extend([
            heading("Оценка эффекта видеоаналитики"),
            paragraph(report["video_description"], after=7),
            report_table(
                ["Сценарий", "Эффективность", f"Эффект проекта, {currency}", f"Вклад видео, {currency}", "Окупаемость"],
                report["video_rows"], width, [0.25, 0.19, 0.20, 0.18, 0.18], number_columns=(1, 2, 3, 4),
            ),
            Spacer(1, 17),
        ])
    if report["pilot_rows"] or report["pilot_alerts"]:
        story.append(heading("Результаты пилота"))
        if report["pilot_rows"]:
            story.append(report_table(
                ["На 1 млн км", "С видеоаналитикой", "Контрольная группа", "Разница"],
                report["pilot_rows"], width, [0.33, 0.24, 0.24, 0.19], number_columns=(1, 2, 3),
            ))
            story.append(Spacer(1, 6))
        if report["pilot_alerts"]:
            story.append(paragraph(report["pilot_alerts"], after=7))
        story.extend([paragraph("Данные пилота приведены отдельно от финансового прогноза.", size=8, color=MUTED), Spacer(1, 14)])
    story.extend([
        heading("Как рассчитаны показатели"),
        *[paragraph(line, after=8) for line in report["assumptions"]],
        paragraph(
            "Расчёт использует данные сценария и принятые допущения. Подтвердите частоту ДТП, затраты и условия страхования "
            "своими данными. Фактический результат зависит от охвата внедрения и условий эксплуатации.",
            size=8, color=MUTED, after=10,
        ),
        PageBreak(),
        heading("Затраты и эффект по месяцам"),
        paragraph("Суммы показаны нарастающим итогом. В нулевом месяце учтены стартовые вложения.", color=MUTED, after=8),
        report_table(
            ["Месяц", f"Затраты, {currency}", f"Экономия, {currency}", f"Эффект, {currency}"],
            [(month, report_number(cost), report_number(saving), effect) for month, cost, saving, effect in monthly],
            width, [0.13, 0.29, 0.29, 0.29], number_columns=(0, 1, 2, 3), signed_column=3, compact=True,
        ),
    ])
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return stream.getvalue()
