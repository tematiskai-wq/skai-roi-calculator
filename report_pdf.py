"""Generate a printable copy of the calculator's current results."""

from functools import lru_cache
from io import BytesIO
from math import isfinite
from pathlib import Path
from threading import Lock
from xml.sax.saxutils import escape

from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from svglib.svglib import svg2rlg


FONT_NAME = "SKAI Report"
ASSETS = Path(__file__).with_name("assets")
FONT_FILE = ASSETS / "DejaVuSans-report.ttf"
PDF_LOCK = Lock()

INK = colors.HexColor("#101828")
MUTED = colors.HexColor("#50667F")
BLUE = colors.HexColor("#166EFF")
PANEL = colors.HexColor("#F1F5F9")
ACCENT = colors.HexColor("#E6F1FF")
RULE = colors.HexColor("#DAE6F7")
GREEN = colors.HexColor("#126B40")
RED = colors.HexColor("#A52C3D")
GREEN_FILL = colors.HexColor("#D5EFDF")
RED_FILL = colors.HexColor("#F9DAE0")
YELLOW = colors.HexColor("#A47300")


def report_number(value):
    return "0" if abs(value) < .5 else f"{value:,.0f}".replace(",", " ")


def paragraph(text, *, size=9, color=INK, align=0, after=0, heading=False):
    style = ParagraphStyle(
        "SKAI", fontName=FONT_NAME, fontSize=size, leading=size * 1.43,
        textColor=color, alignment=align, spaceAfter=after, keepWithNext=heading,
    )
    return Paragraph(escape(str(text)), style)


def heading(text):
    return paragraph(text, size=15, color=BLUE, after=9, heading=True)


class EffectBar(Flowable):
    def __init__(self, value, scale):
        super().__init__()
        self.value = value
        self.scale = scale
        color = RED if value < 0 else GREEN if value > 0 else INK
        self.label = paragraph(report_number(value), size=8, color=color, align=TA_RIGHT)

    def wrap(self, available_width, available_height):
        self.width, self.height = self.label.wrap(available_width, available_height)
        return self.width, self.height

    def draw(self):
        zero = self.width / 2
        if self.value and self.scale:
            length = abs(self.value) / self.scale * zero
            start = zero - length if self.value < 0 else zero
            self.canv.setFillColor(RED_FILL if self.value < 0 else GREEN_FILL)
            self.canv.rect(start, 0, length, self.height, stroke=0, fill=1)
        self.canv.setStrokeColor(RULE)
        self.canv.setLineWidth(0.5)
        self.canv.line(zero, 0, zero, self.height)
        self.label.drawOn(self.canv, 0, 0)


def report_table(headers, rows, width, fractions, *, number_columns=(), effect_column=None, compact=False):
    content = [[
        paragraph(value, size=8, color=MUTED, align=TA_RIGHT if column in number_columns else 0)
        for column, value in enumerate(headers)
    ]]
    scale = max((abs(row[effect_column]) for row in rows), default=0) if effect_column is not None else 0
    for row in rows:
        cells = []
        for column, value in enumerate(row):
            if column == effect_column:
                cells.append(EffectBar(value, scale))
            else:
                cells.append(paragraph(value, size=8, align=TA_RIGHT if column in number_columns else 0))
        content.append(cells)
    table = LongTable(content, colWidths=[width * fraction for fraction in fractions], repeatRows=1, hAlign="LEFT")
    pad = 2.5 if effect_column is not None else 3 if compact else 6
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
        (left + index * (right - left) / max(span, 1), bottom + (value - lower) * (top - bottom) / (upper - lower))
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
        drawing.add(String(points[index][0], 14, str(monthly[index][0]), fontName=FONT_NAME, fontSize=8, fillColor=MUTED, textAnchor="middle"))
    drawing.add(String(right, 1, "Месяц", fontName=FONT_NAME, fontSize=8, fillColor=MUTED, textAnchor="end"))
    if span:
        drawing.add(PolyLine([coordinate for point in points for coordinate in point], strokeColor=BLUE, strokeWidth=2))
    else:
        drawing.add(Circle(*points[0], 3, fillColor=BLUE, strokeColor=BLUE))
    return drawing


@lru_cache(maxsize=1)
def report_logo():
    return svg2rlg(str(ASSETS / "skai-logo.svg"))


def on_page(canvas, document):
    canvas.saveState()
    page_width, page_height = document.pagesize
    logo = report_logo()
    scale = 23 / logo.height
    canvas.saveState()
    canvas.translate(document.leftMargin + 6, page_height - 45)
    canvas.scale(scale, scale)
    renderPDF.draw(logo, canvas, 0, 0)
    canvas.restoreState()
    canvas.setFillColor(MUTED)
    canvas.setFont(FONT_NAME, 8)
    canvas.setStrokeColor(RULE)
    canvas.line(document.leftMargin + 6, 42, page_width - document.rightMargin - 6, 42)
    canvas.drawString(document.leftMargin + 6, 28, "Прогноз по параметрам сценария")
    canvas.drawRightString(page_width - document.rightMargin - 6, 28, str(document.page))
    canvas.restoreState()


def register_font():
    if FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(FONT_NAME, str(FONT_FILE)))


def build_quick_pdf(case, cases, currency, breakdown, share, threshold, damage_basis, check):
    """Single-page handout for the current risk and fleet assumptions."""
    with PDF_LOCK:
        register_font()
        return render_quick_pdf(case, cases, currency, breakdown, share, threshold, damage_basis, check)


def render_quick_pdf(case, cases, currency, breakdown, share, threshold, damage_basis, check):
    stream = BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=A4, leftMargin=32, rightMargin=32, topMargin=60, bottomMargin=50,
                            title="SKAI — Экспресс-диагностика", author="SKAI")
    width = doc.width - 12
    rate = cases[1][1]
    effect = case.net(rate)
    payback = case.payback(rate)
    def amount(n):
        return f"{report_number(n)} {currency}"

    decision = ("Уточните стоимость решения." if not case.cost else
                "Даже полное устранение доступного ущерба не покроет затраты за этот период." if case.threshold > 1 else
                f"В базовом сценарии затраты не покрываются за {case.months} мес. Проверьте состав группы." if effect < 0 else
                "В базовом сценарии затраты покрываются. Проверьте достижимость порога на пилоте.")
    story = [
        paragraph("Окупится ли видеоаналитика?", size=22, after=6),
        paragraph(f"Экспресс-диагностика · {case.vehicles} ТС · Данные о ДТП за 12 месяцев · "
                  f"Чистый эффект за {case.months} мес.", color=MUTED, after=10),
        paragraph(damage_basis, color=MUTED, size=8, after=6),
        paragraph(f"{breakdown} "
                  f"Доля ущерба по вине водителей — {share}%. База для снижения — {amount(case.annual_exposure)} в год.",
                  size=10, after=9),
        heading(f"Порог окупаемости — {threshold}"),
        paragraph(f"Нужно экономить {amount(case.annual_target)} в год. Это затраты за весь период, приведённые к одному году. "
                  "Порог равен отношению цели к годовым потерям по вине водителей.", after=12),
        summary_cards([
            ("База за год", amount(case.annual_exposure), INK),
            ("Экономия за период", amount(case.annual_exposure * rate * case.months / 12), INK),
            ("Всего затрат", amount(case.cost), INK),
            ("Базовое снижение", f"{rate:.0%}", BLUE),
            ("Чистый эффект", amount(effect), RED if effect < 0 else GREEN),
            ("Окупаемость", f"{payback:.1f} мес.".replace(".", ",", 1) if isfinite(payback) else "Не окупается", INK),
        ], width),
        Spacer(1, 16),
        heading(f"Чистый эффект за {case.months} мес."),
        report_table(["Сценарий", "Снижение", f"Эффект, {currency}"],
                     [(label, f"{r:.0%}", case.net(r)) for label, r in cases], width,
                     [0.35, 0.18, 0.47], number_columns=(1, 2), effect_column=2),
        Spacer(1, 14),
        paragraph(decision, size=10, after=5),
        paragraph(check, size=10, after=10),
        heading("Что проверить на аудите"),
        paragraph("Сверьте причины ДТП, страховые выплаты, пробег по группам, смету монтажа и абонплату. "
                  "Для пилота подберите ТС с сопоставимыми маршрутами, выделите контрольную группу. "
                  "Сравните ущерб на 1 млн км до и после подключения в обеих группах.", after=12),
        paragraph("Сценарные допущения. Уточните пробег и стоимость простоя. Риск тяжёлых ДТП учитывайте только "
                  "в части сверх уже учтённого ущерба. Другие модули и скидки на страхование исключены.", color=MUTED),
    ]
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return stream.getvalue()


def build_report_pdf(report):
    """Render a snapshot of the results without changing the model or session state."""
    # ReportLab's embedded font registry is shared by PDF downloads.
    with PDF_LOCK:
        register_font()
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
        paragraph(report["portfolio"], size=10, after=10),
        summary_cards([
            (label, value, GREEN if sign == "gain" else RED if sign == "loss" else YELLOW if sign == "risk" else INK)
            for label, value, sign in report["summary"]
        ], width),
        Spacer(1, 12),
        paragraph(report["takeaways"][0], size=10, after=12),
        paragraph(report["threshold"], size=13, color=BLUE, after=7),
    ]
    if report["direct_cases"]:
        story.append(report_table(
            ["Сценарий видео", "Снижение", f"Чистый эффект видео, {currency}"],
            report["direct_cases"], width, [0.35, 0.18, 0.47], number_columns=(1, 2), effect_column=2,
        ))
    story.extend([
        Spacer(1, 6),
        paragraph(report["scope"], size=8, color=MUTED, after=12),
        heading("Решение и следующий шаг"),
        *[paragraph(line, after=4) for line in report["recommendations"][:3]],
        paragraph(" ".join(report["checks"][:2]), color=RED, after=8),
        heading("План пилота"),
        *[paragraph(line, after=4) for line in report["pilot_plan"][:2]],
        paragraph("Сравните с контролем до и после внедрения. Согласуйте пробег и критерии на аудите. "
                  "Детальная программа и ограничения приведены далее.", size=8, color=MUTED),
        PageBreak(),
        heading("Экономика проекта"),
        *[paragraph(line, after=7) for line in report["takeaways"]],
        Spacer(1, 9),
        heading("Накопленный эффект проекта"),
        payoff_chart(monthly, currency, width),
        Spacer(1, 6),
        paragraph("Горизонтальная линия отмечает нулевой эффект. Полный помесячный расчёт приведён в конце отчёта.", size=8, color=MUTED),
        Spacer(1, 18),
        heading("Парк и исходные данные"),
        paragraph(f'Суммарный пробег парка — {report_number(report["mileage"])} км в год.', color=MUTED, after=7),
        report_table(
            ["Категория ТС", "ТС", "Пробег ТС, км/год", "Расход, л/100 км", "ДТП/год", f"Ущерб за ДТП, {currency}"],
            report["fleet"], width, [0.34, 0.07, 0.16, 0.14, 0.10, 0.19], number_columns=(1, 2, 3, 4, 5),
        ),
        Spacer(1, 17),
        heading("Варианты оснащения видеоаналитикой"),
        paragraph(f"Суммы в {currency}. Учитываются выбранные статьи потерь и затраты на видео. Для поэтапного варианта расходы и экономия начинаются с подключения каждой группы.", color=MUTED, after=6),
        report_table(["Вариант", "Охват, ТС", "Все затраты", "Чистый эффект"], report["rollout"], width,
                     [0.34, 0.22, 0.22, 0.22], number_columns=(1, 2, 3)),
        PageBreak(),
    ])
    if report["modules"]:
        story.extend([
            heading("Затраты по модулям и проекту"),
            report_table(
                ["Модуль", "Охват, ТС", f"Затраты за {report['horizon']} мес., {currency}"],
                report["modules"], width, [0.5, 0.17, 0.33], number_columns=(1, 2),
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
    story.extend([
        PageBreak(),
        heading("Программа пилота"),
        *[paragraph(line, after=6) for line in report["pilot_plan"]],
        Spacer(1, 8),
        heading("Качество исходных данных"),
        paragraph(". ".join(report["sources"]) + ".", color=MUTED, after=6),
        *[paragraph(line, after=4) for line in report["checks"]],
        Spacer(1, 8),
    ])
    if report["pilot_rows"] or report["pilot_alerts"] or report["pilot_changes"]:
        story.append(heading("Результаты пилота"))
        if report["pilot_rows"]:
            story.append(report_table(
                ["На 1 млн км", "С видеоаналитикой", "Контрольная группа", "Разница"],
                report["pilot_rows"], width, [0.33, 0.24, 0.24, 0.19], number_columns=(1, 2, 3),
            ))
            story.append(Spacer(1, 6))
        story.extend(paragraph(line, after=5) for line in report["pilot_changes"])
        if report["pilot_alerts"]:
            story.append(paragraph(report["pilot_alerts"], after=7))
        story.extend([paragraph("Данные пилота приведены отдельно от финансового прогноза.", size=8, color=MUTED), Spacer(1, 14)])
    story.extend([
        PageBreak(),
        heading("Как рассчитаны показатели"),
        *[paragraph(line, after=8) for line in report["assumptions"]],
        paragraph(
            "Расчёт использует данные сценария и принятые допущения. Подтвердите частоту ДТП, затраты и условия страхования "
            "своими данными. Фактический результат зависит от охвата внедрения и условий эксплуатации.",
            size=8, color=MUTED, after=10,
        ),
        PageBreak(),
        heading("Затраты и эффект по месяцам"),
        paragraph(
            "Суммы нарастающим итогом. Красное — убыток, зелёное — прибыль. Центр шкалы — ноль.",
            color=MUTED, after=8,
        ),
        report_table(
            ["Месяц", f"Эффект, {currency}", f"Затраты, {currency}", f"Экономия, {currency}"],
            [(month, effect, report_number(cost), report_number(saving)) for month, cost, saving, effect in monthly],
            width, [0.13, 0.29, 0.29, 0.29], number_columns=(0, 1, 2, 3), effect_column=1, compact=True,
        ),
    ])
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return stream.getvalue()
