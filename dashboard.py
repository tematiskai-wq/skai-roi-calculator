"""Sales conversation views shared by the quick and detailed calculations."""

from html import escape
from math import isfinite

import streamlit as st

from economics import rollout


# Group names are also keys in previously saved scenarios.
COMMERCIAL_GROUP = "Легкий коммерческий транспорт / Корпоративные авто"


def group_label(name, *, short=False):
    if name == COMMERCIAL_GROUP:
        return "Лёгкий коммерческий транспорт / Корпоративные ТС"
    return name.partition(" (")[0] if short else name


def fmt(value):
    if abs(value) < .5:
        return "0"
    return f"{value:,.0f}".replace(",", " ")


def signed(value):
    if abs(value) < .5:
        return "0"
    return ("+" if value > 0 else "−" if value < 0 else "") + fmt(abs(value))


def pct(ratio):
    if not isfinite(ratio):
        return "Нет базы"
    if 0 < ratio < 0.0005:
        return "<0,1%"
    return f"{ratio:.1%}".replace(".", ",")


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
    right.markdown(
        f'<div class="skai-box"><h4>Потери по вине водителей</h4>'
        f'{case.vehicles} ТС · база{scope} за год<b>{fmt(case.annual_exposure)} {currency}</b>'
        f'Затраты на видео за {duration}<b>{fmt(case.cost)} {currency}</b>'
        f'<small><span>{"После" if attributed else "До"} учёта вины</span> · {escape(breakdown)}</small></div>',
        unsafe_allow_html=True,
    )


SOURCES = ("По умолчанию", "Факт клиента", "Оценка клиента", "Уточнить")
CHECKS = {
    "fleet": ("Парк и пробег", "Сверьте состав и выгрузку одометров по группам."),
    "damage": ("Ущерб за 12 месяцев", "Сверьте реестр ДТП и выплаты страховщиков."),
    "fault": ("Доля ущерба по вине водителей", "Проверьте причины и суммы по каждому ДТП."),
    "price": ("Оборудование и тариф", "Подтвердите стоимость монтажа, подписки и интеграции."),
    "effect": ("Снижение потерь", "Проверьте гипотезу на сопоставимых маршрутах в пилоте."),
    "costs": ("Эксплуатация и TCO", "Проверьте затраты, простои и условия страхования."),
}


def quality(container, widget):
    notes, sources = [], []
    with container.expander("Источники данных и проверка допущений"):
        st.caption("Укажите источник для каждой статьи. При смешанных данных выберите «Уточнить».")
        columns = st.columns(2)
        for i, (key, (label, advice)) in enumerate(CHECKS.items()):
            col = columns[i % 2]
            source = widget(col.selectbox, label, f"source_{key}")
            sources.append(f"{label} — {source.lower()}")
            if source != SOURCES[1]:
                col.caption(advice)
                notes.append(advice)
    container.caption(" · ".join(sources))
    return notes, sources


def priorities(container, groups, selected, reduction, currency, widget):
    name, first, km, accidents, damage = groups[0]
    horizon = first.months
    short = group_label(name, short=True)
    rows = []
    for label, case, distance, count, loss in groups:
        months = case.payback(reduction)
        rows.append({
            "Группа": group_label(label, short=True), "ТС": case.vehicles,
            "Пробег, км/год": fmt(distance), "ДТП / млн км": round(count * 1e6 / distance, 2),
            f"Ущерб / 100 км, {currency}": round(loss * 100 / distance, 2),
            f"Потенциал в год, {currency}": fmt(case.annual_exposure * reduction),
            f"Эффект на ТС, {currency}": signed(case.net(reduction) / case.vehicles),
            "Окупаемость": f"{months:.1f} мес." if isfinite(months) else "Не окупается",
        })
    container.caption(
        f"Видеоаналитика · снижение на {reduction:.0%} · {horizon} мес. Группы отсортированы по чистому эффекту на ТС. "
        "Учитываются выбранные статьи ущерба и риск после скоринга."
    )
    container.dataframe(rows, hide_index=True, width="stretch")
    delay = widget(container.number_input, "Через сколько месяцев подключить остальные группы", "phase_delay",
                   6, min_value=1, max_value=120)
    plans = [("Только первая группа", groups[:1], 0), ("Выбранные группы", [g for g in groups if g[0] in selected], 0),
             ("Весь парк сразу", groups, 0), (f"Остальные через {delay} мес.", groups, delay)]
    options = []
    for title, subset, wait in plans:
        if subset:
            _, cost, net = rollout(subset, reduction, wait)
            covered = subset[:1] if wait >= horizon else subset
            options.append((title, sum(case.vehicles for _, case, *_ in covered), fmt(cost), signed(net)))
    container.dataframe([dict(zip(("Вариант", "Охват, ТС", f"Все затраты, {currency}",
                                   f"Чистый эффект, {currency}"), row)) for row in options],
                        hide_index=True, width="stretch")
    container.caption("Затраты и экономия возникают с подключения. Если пауза не короче горизонта, в расчёт входит только первая группа.")
    if first.net(reduction) <= 0:
        decision = "Ни одна группа не даёт положительного эффекта от видео за этот срок. До закупки уточните тариф и ущерб."
    elif any(case.net(reduction) <= 0 for _, case, *_ in groups):
        decision = f"Начните с группы «{short}». Отложите оснащение групп с неположительным эффектом."
    else:
        decision = f"По выбранным статьям все группы дают положительный эффект. Проверьте на пилоте группу «{short}» перед полным оснащением."
    container.write(decision)
    return decision, options


def pilot_program(container, groups, currency, widget):
    name, case, km, accidents, damage = groups[0]
    qty = case.vehicles
    months = widget(container.number_input, "Срок наблюдения, мес.", "pilot_months", 3, min_value=1, max_value=120)
    cohort = max(1, qty // 2)
    distance = km / qty * cohort * months / 12
    expected = accidents * distance / km
    target = case.annual_target * 1e6 / km
    plan = [
        f"«{group_label(name, short=True)}» · {cohort} ТС с видео и столько же без него. "
        f"За {months} мес. ориентир для каждой группы — {fmt(distance)} км.",
        f"До внедрения на 1 млн км по группе — {accidents * 1e6 / km:.2f} ДТП и {fmt(damage * 1e6 / km)} {currency} ущерба. "
        f"Для окупаемости нужно снизить ущерб минимум на {fmt(target)} {currency} на 1 млн км ({pct(case.threshold)} доступного ущерба).",
        "Сопоставьте маршруты, сезон, загрузку и стаж. Сравните изменение ущерба до и после в обеих группах. "
        "Оставьте скоринг и прочие условия одинаковыми.",
    ]
    if qty < 2:
        plan.append("В группе одно ТС. Для параллельного контроля потребуется сопоставимое ТС из другого парка.")
    if case.threshold > 1:
        plan.append("Даже устранения всех выбранных потерь недостаточно для окупаемости. До пилота пересмотрите условия.")
    sufficiency = f"По исходной частоте ожидается {expected:.2f} ДТП на группу за пилот. "
    if expected < 1:
        sufficiency += "Пробега недостаточно даже для одного ожидаемого ДТП. Увеличьте охват или срок. "
    sufficiency += "Плановый пробег не гарантирует статистической значимости."
    plan.append(sufficiency)
    plan.append("Проверяйте отвлечение, телефон, усталость и опасное сближение на одинаковом пробеге. "
                "Динамика предупреждений сама по себе не доказывает снижение ДТП.")
    for line in plan:
        container.write(line)
    return plan
