"""Compact, Russian-language breakdowns for the sales calculator."""

from html import escape
from math import isfinite

from dashboard import fmt, pct, signed
from economics import PRESETS, expected_accidents


def number(value, places=2):
    """Keep thousands together and suppress trailing fractional zeroes."""
    result = f"{value:,.{places}f}"
    if places:
        result = result.rstrip("0").rstrip(".")
    return result.replace(",", " ").replace(".", ",")


def money(value, unit):
    return f"{number(value, 0)} {unit}"


def ratio(value):
    return "<0,01" if 0 < value < .005 else number(value)


def figures(*rows):
    return '<dl class="skai-figures">' + "".join(
        f'<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>' for label, value in rows
    ) + "</dl>"


def group_details(mix, expected, actual, modeled, exchange, unit, *, custom):
    """Show the rate assumptions separately from the fleet's stated count."""
    incidents = expected if actual is None else actual
    count = sum(mix.values())
    cards = []
    for key, qty in mix.items():
        if not qty:
            continue
        group = PRESETS[key]
        events = expected_accidents(group, qty) * (incidents / expected if expected else 0)
        cost = group["accident_cost"] * exchange
        details = figures(
            ("Пробег на ТС в год", f'{number(group["mileage"])} км'),
            ("Ущерб за одно ДТП", money(cost, unit)),
            ("ДТП за год", number(events, 3)),
            ("Ущерб за год", money(events * cost, unit)),
        )
        cards.append(
            '<details class="skai-group"><summary>'
            f'<span>{escape(group["title"])}<small>{number(qty)} ТС</small></span>'
            f'<strong>{number(group["per100"])}</strong></summary>{details}</details>'
        )
    totals = figures(
        ("Ожидается за год" if actual is None else "Указано за год", f"{number(incidents, 3)} ДТП"),
        ("ДТП на 100 ТС", ratio(incidents * 100 / count)),
        ("В среднем за ДТП", money(modeled * exchange / incidents, unit) if incidents else "—"),
        ("Ущерб по группам" if custom else "Прямой ущерб", money(modeled * exchange, unit)),
    )
    note = ("Число ТС в группе умножаем на частоту и делим на 100. Дробное число ДТП — среднее за год."
            if actual is None else "Указанное число ДТП распределяем между группами с учётом их размера и частоты из примера.")
    if incidents:
        note += " Средний ущерб за ДТП равен сумме прямого ущерба по группам, делённой на число ДТП."
    if custom:
        note += " Для расчёта используем вашу сумму на ТС. Группы показаны для сравнения."
    return (
        '<div class="skai-estimate"><div class="skai-estimate-title">ДТП на 100 ТС в год</div>'
        '<div class="skai-estimate-info">Частота и ущерб после страховых выплат приведены для примера. Нажмите на группу, чтобы увидеть расчёт.</div>'
        + "".join(cards) + totals +
        f'<div class="skai-estimate-info">{note}</div></div>'
    )


def grouped_input_style(values):
    """Group only committed numbers at rest. Keep the native spinbutton for editing."""
    rules = []
    for raw in sorted(set(values)):
        if number(float(raw)) == raw:
            continue
        # Match the exact numeric value so a pending edit never shows an old amount.
        selector = ('.st-key-skai-card-quick [data-testid="stNumberInputContainer"]'
                    f':has(> input[value="{raw}"]:not(:focus))')
        rules.append(
            f'{selector} {{position:relative}}'
            f'{selector} > input {{color:transparent}}'
            f'{selector}::before {{content:"{number(float(raw))}" / "";'
            'position:absolute;left:12px;right:4.6rem;top:50%;transform:translateY(-50%);'
            'font-size:1.16rem;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'
            'pointer-events:none;z-index:1}'
        )
    return '<style>@supports (content:"0" / ""){' + "".join(rules) + '}</style>'


def comparison(case, rate):
    """Compare the unrounded scenario with the reduction needed for the chosen horizon."""
    if not case.cost:
        return "Проверьте затраты на внедрение."
    if not case.annual_exposure:
        return "Нет потерь, за счёт которых можно покрыть затраты."
    if case.threshold > 1:
        return "Даже снижение на 100% не покроет затраты за этот срок."
    gap = (rate - case.threshold) * 100
    if abs(gap) < 1e-9:
        return "В этом сценарии экономия равна затратам."
    if abs(gap) < .05:
        return "До порога не хватает менее 0,1 п. п." if gap < 0 else "Снижение чуть выше порога."
    delta = number(abs(gap), 1)
    return f"До порога не хватает {delta} п. п." if gap < 0 else f"Снижение выше порога на {delta} п. п."


def headline(container, case, cases, currency, *, breakdown, scoring=False, attributed=False):
    if not case.vehicles:
        container.info("Для оценки видеоаналитики выберите группы в разделе «Модули».")
        return
    base = cases[1][1]
    months = case.payback(base)
    term = f"{months:.1f} мес.".replace(".", ",", 1) if isfinite(months) else "Не окупается"
    if not case.cost:
        term = "Нет затрат"
    elif 0 < months < .05:
        term = "<0,1 мес."
    status = "met" if case.cost and case.net(base) >= -1e-7 else "short"
    compact = " compact" if len(term) > 10 else ""
    scope = " после скоринга" if scoring else ""
    container.markdown(
        f'<div class="skai-hero" aria-live="polite"><div>Срок окупаемости'
        f'<b class="skai-term {status}{compact}">{escape(term)}</b>'
        f'<small>При снижении потерь на {base:.0%}</small></div>'
        f'<div><div class="skai-threshold">Порог за {case.months}&nbsp;мес. —&nbsp;{escape(pct(case.threshold))}</div>'
        f'<div class="skai-comparison">{comparison(case, base)}</div>'
        f'<small>Цель — {fmt(case.annual_target)} {currency} в год</small></div></div>',
        unsafe_allow_html=True,
    )
    left, right = container.columns([1.25, 1])
    effects = [case.net(rate) for _, rate in cases]
    scale = max(map(abs, effects)) or 1
    rows = ""
    for (name, rate), value in zip(cases, effects):
        side = "right" if value < 0 else "left"
        status = "loss" if value < 0 else "gain" if value > 0 else ""
        rows += (
            f'<div class="skai-bar-row" title="{escape(name)}"><span>{rate:.0%}</span>'
            f'<div class="skai-axis"><i style="{side}:50%;width:{abs(value)/scale*50:.5f}%;'
            f'background:{"#ff595b" if value < 0 else "#19d589"}"></i></div>'
            f'<strong class="skai-{status}">{signed(value)} {currency}</strong></div>'
        )
    duration = f"{case.months}&nbsp;мес."
    left.markdown(
        f'<div class="skai-box"><h4>Чистый эффект за {duration}</h4>'
        f'Если потери{scope} снизятся на…<div class="skai-bars">{rows}</div>'
        '<small>Сценарные допущения. Результат не гарантирован.</small></div>',
        unsafe_allow_html=True,
    )
    costs = figures(*[(label, money(value, currency)) for label, value in zip(
        ("Прямой ущерб", "Косвенный ущерб", "Риск тяжёлых ДТП"), breakdown
    )])
    right.markdown(
        f'<div class="skai-box"><h4>Потери по вине водителей</h4>'
        f'{case.vehicles} ТС · база{scope} за год<b>{fmt(case.annual_exposure)} {currency}</b>'
        f'Затраты на видео за {duration}<b>{fmt(case.cost)} {currency}</b>'
        f'<small><span>{"После" if attributed else "До"} учёта вины за год</span></small>{costs}</div>',
        unsafe_allow_html=True,
    )
