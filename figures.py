"""Compact, Russian-language breakdowns for the sales calculator."""

from html import escape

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
        ("Ущерб по группам" if custom else "Прямой ущерб", money(modeled * exchange, unit)),
    )
    note = ("Число ТС в группе умножаем на частоту и делим на 100. Дробное число ДТП — среднее за год."
            if actual is None else "Указанное число ДТП распределяем между группами с учётом их размера и частоты из примера.")
    if custom:
        note += " Для расчёта используем вашу сумму на ТС. Группы показаны для сравнения."
    return (
        '<div class="skai-estimate"><div class="skai-estimate-title">ДТП на 100 ТС в год</div>'
        '<div class="skai-estimate-info">Значения для примера. Нажмите на группу, чтобы увидеть расчёт.</div>'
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


def headline(container, case, cases, currency, *, breakdown, scoring=False, attributed=False):
    if not case.vehicles:
        container.info("Для оценки видеоаналитики выберите группы в разделе «Модули».")
        return
    if not case.cost:
        explanation = "Указаны нулевые затраты. Проверьте стоимость оборудования и подписки."
    elif not case.annual_exposure:
        explanation = "Нет доступных потерь. Экономия от предотвращения ДТП не покроет затраты."
    elif case.threshold > 1:
        explanation = "Даже полное устранение этих потерь не покроет затраты за выбранный срок."
    elif case.threshold > cases[1][1]:
        explanation = f"При снижении потерь на {cases[1][1]:.0%} затраты не окупятся за {case.months} мес. Нужен более высокий результат."
    else:
        explanation = f"Такое снижение потерь по вине водителей покроет затраты за {case.months} мес."
    color = "#ffd369" if case.threshold > cases[1][1] else "#76ffbc"
    scope = " после скоринга" if scoring else ""
    container.markdown(
        f'<div class="skai-hero"><div>Порог окупаемости<b style="color:{color}">{pct(case.threshold)}</b></div>'
        f'<div>{explanation}<small>Цель — {fmt(case.annual_target)} {currency} в год</small></div></div>',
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
