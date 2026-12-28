import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import plotly.express as px
import base64
import json
import math
from contextlib import contextmanager
from html import escape
from pathlib import Path
from brand_fonts import font_css
from figures import figures, group_details, grouped_input_style, headline, money, number, ratio
from report_pdf import build_report_pdf, build_quick_pdf
from economics import (
    DEFAULT_FLEET, MODEL, PRESETS, VideoCase, dispatcher_budget, expected_accidents, fleet_estimate,
    group_cases, indirect_per_incident, normalized, resize_fleet, scenarios, video_tariff,
)
from dashboard import (
    CHECKS, COMMERCIAL_GROUP, SOURCES, fmt, group_label, pct, pilot_program, priorities, quality, signed,
)

# Настройка страницы в строгом B2B стиле
st.set_page_config(page_title="Платформа SKAI: Калькулятор TCO и ROI", layout="wide")

# ==========================================
# ФИРМЕННЫЙ SVG ЛОГОТИП SKAI И НАСТРОЙКА ST.LOGO
# ==========================================
logo_path = Path(__file__).with_name("assets") / "skai-logo.svg"

logo_b64 = base64.b64encode(logo_path.read_bytes()).decode("utf-8")
st.logo(f"data:image/svg+xml;base64,{logo_b64}")

st.markdown("""<style>
/* 1. Плавная прокрутка */
html {
    scroll-behavior: smooth !important;
}

/* 2. Шапка сайдбара */
[data-testid="stSidebarHeader"] {
    position: sticky !important;
    top: 0 !important;
    z-index: 999999 !important;
    background: #0B1220 !important;
    height: auto !important;
    min-height: 75px !important;
    padding-top: 1rem !important;
    padding-bottom: 0.8rem !important;
    border-bottom: 1px solid var(--skai-rule);
}

[data-testid="stSidebarHeader"] > div,
[data-testid="stLogo"] {
    height: auto !important;
    max-height: none !important;
}

[data-testid="stSidebarHeader"] img,
[data-testid="stLogo"] img,
img[data-testid="stLogo"] {
    height: 50px !important;
    max-height: 56px !important;
    width: auto !important;
    object-fit: contain !important;
}

/* 3. Четкий векторный бейдж-якорь */
.anchor-badge {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    width: 20px !important;
    height: 20px !important;
    border-radius: 50% !important;
    background: var(--skai-accent-soft) !important;
    border: 0 !important;
    color: var(--skai-accent) !important;
    text-decoration: none !important;
    margin-left: 6px !important;
    vertical-align: middle !important;
    cursor: pointer !important;
    transition: all 0.2s ease !important;
    flex-shrink: 0 !important;
    padding: 0 !important;
}

.anchor-badge:hover {
    color: #FFFFFF !important;
    background: #166EFF !important;
    transform: translateY(-1px) !important;
}

.anchor-badge svg {
    display: block !important;
    width: 12px !important;
    height: 12px !important;
    pointer-events: none !important;
}

/* 4. Анимация мягкой светло-серой подсветки строки */
@keyframes highlightBrief {
    0% {
        background: var(--skai-accent-soft);
        box-shadow: 0 0 0 8px var(--skai-accent-soft);
    }
    65% {
        background: var(--skai-accent-soft);
        box-shadow: 0 0 0 8px var(--skai-accent-soft);
    }
    100% {
        background-color: transparent;
        box-shadow: none;
    }
}

.highlight-active {
    animation: highlightBrief 2.5s ease-out forwards !important;
    border-radius: 6px !important;
}

/* Единая палитра и блоки расчёта */
.stApp {
    --skai-panel: light-dark(#FFFFFF, #17263D);
    --skai-tile: light-dark(#FFFFFF, #1C2E48);
    --skai-accent-soft: light-dark(#E9F1FF, #223A60);
    --skai-accent: light-dark(#166EFF, #9EC0FF);
    --skai-muted: light-dark(#50667F, #B0C0D9);
    --skai-rule: light-dark(#DAE6F7, #304766);
    --skai-loss: light-dark(#CB303C, #F7A5B0);
    --skai-gain: light-dark(#007544, #87DDB0);
    --skai-risk: light-dark(#795600, #FFD36E);
    --skai-loss-fill: light-dark(#F9DAE0, #542F3B);
    --skai-gain-fill: light-dark(#D5EFDF, #234A3B);
    --skai-risk-fill: light-dark(#FFF3CD, #493A24);
    --skai-tile-gap: 0.85rem;
}
.stApp :is(h1, h2, h3, h4, h5, h6, strong, b, th, label, button, [role="tab"]) {
    font-weight: 400;
}
[data-testid="stVerticalBlock"][class*="st-key-skai-result-"] {
    background: var(--skai-panel);
    border-radius: 1.25rem;
    padding: clamp(1rem, 2vw, 1.75rem);
    margin-bottom: 0.55rem;
    gap: 1.15rem;
    container-type: inline-size;
}
[data-testid="stVerticalBlock"].st-key-skai-result-project {
    background: var(--skai-accent-soft);
}
[class*="st-key-skai-result-"] h3 {
    padding: 0;
    font-size: clamp(1.38rem, 2.3vw, 1.75rem);
    letter-spacing: -0.018em;
}
[class*="st-key-skai-result-"] h4 {
    font-size: clamp(1.02rem, 1.45vw, 1.2rem);
}
[class*="st-key-skai-result-"] [data-baseweb="tab-list"] {
    border-bottom: 1px solid var(--skai-rule);
}
[class*="st-key-skai-result-"] :is(
    [data-baseweb="tab-list"], [role="tab"], [role="tabpanel"],
    [data-testid="stExpander"] details, [data-testid="stExpander"] summary
) {
    background: transparent;
}
[class*="st-key-skai-result-"] [data-testid="stExpander"] details {
    border: 0;
}
[class*="st-key-skai-result-"] [data-testid="stExpander"] summary {
    border-bottom: 1px solid var(--skai-rule);
    color: var(--skai-accent);
}
.skai-tiles, .skai-project-grids {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--skai-tile-gap);
}
@container (min-width: 29rem) {
    .skai-tiles {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
@container (min-width: 52rem) {
    .skai-tiles {
        grid-template-columns: repeat(var(--skai-tile-columns), minmax(0, 1fr));
    }
}
.skai-tile {
    display: grid;
    align-content: start;
    gap: 0.45rem;
    border-radius: 0.9rem;
    padding: 1rem;
    background: var(--skai-tile);
}
.skai-tile-label {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.4rem;
    color: var(--skai-muted);
    font-size: 0.84rem;
    line-height: 1.4;
}
.skai-tile-value {
    font-size: clamp(1.15rem, 1rem + 0.8vw, 1.75rem);
    letter-spacing: -0.025em;
    line-height: 1.2;
    font-variant-numeric: tabular-nums;
    overflow-wrap: anywhere;
}
.skai-fleet-share {
    color: var(--skai-accent);
    background: var(--skai-accent-soft);
    border-radius: 999px;
    padding: 0.2rem 0.55rem;
    font-size: 0.78rem;
    font-variant-numeric: tabular-nums;
}
.skai-tile-note {
    color: var(--skai-muted);
    font-size: 0.79rem;
    line-height: 1.45;
}
.skai-tile-note.skai-gain {
    justify-self: start;
    padding: 0.24rem 0.6rem;
    border-radius: 999px;
    background: var(--skai-gain-fill);
    color: var(--skai-gain);
}
.skai-tile-name {
    flex: 1;
}
.skai-fleet-overview {
    display: grid;
    gap: 1.2rem;
    align-items: center;
    padding: clamp(0.9rem, 2vw, 1.35rem);
    border-radius: 0.9rem;
    background: var(--skai-tile);
}
.skai-fleet-ring {
    justify-self: center;
    display: grid;
    place-items: center;
    width: min(100%, 12rem);
    aspect-ratio: 1;
    border-radius: 50%;
    background: conic-gradient(var(--skai-fleet-segments));
}
.skai-fleet-total {
    display: grid;
    place-content: center;
    justify-items: center;
    gap: 0.32rem;
    width: 78%;
    aspect-ratio: 1;
    border-radius: 50%;
    background: var(--skai-tile);
    text-align: center;
}
.skai-fleet-total > :first-child {
    color: var(--skai-accent);
    font-size: 1.65rem;
    line-height: 1.15;
}
.skai-fleet-legend {
    display: grid;
}
.skai-fleet-entry {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 0.3rem 0.6rem;
    padding-block: 0.8rem;
}
.skai-fleet-entry + .skai-fleet-entry {
    border-top: 1px solid var(--skai-rule);
}
.skai-fleet-entry .skai-tile-note {
    grid-column: 1 / -1;
}
.skai-fleet-name, .skai-fleet-amounts {
    display: flex;
    align-items: center;
    gap: 0.45rem;
}
.skai-fleet-name {
    overflow-wrap: anywhere;
    font-size: 0.9rem;
}
.skai-fleet-amounts {
    flex-direction: column;
    align-items: flex-end;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
}
.skai-fleet-dot {
    flex: none;
    width: 0.48rem;
    height: 0.48rem;
    border-radius: 50%;
    background: var(--skai-dot);
}
@container (min-width: 39rem) {
    .skai-fleet-overview {
        grid-template-columns: 12rem minmax(0, 1fr);
        gap: 1.65rem;
    }
    .skai-fleet-amounts {
        flex-direction: row;
        align-items: center;
        gap: 0.85rem;
    }
}
.skai-table-scroll {
    width: 100%;
    overflow-x: auto;
}
.skai-table-scroll:focus-visible {
    outline: 2px solid var(--skai-accent);
    outline-offset: 2px;
}
table.skai-result-table {
    width: 100%;
    min-width: 32rem;
    margin: 0;
    border: 0;
    border-collapse: separate;
    border-spacing: 0;
    border-radius: 0.8rem;
    overflow: hidden;
    background: var(--skai-tile);
    font-size: 0.875rem;
    font-variant-numeric: tabular-nums;
}
.skai-result-table :is(th, td) {
    padding: 0.7rem 0.85rem;
    border: 0;
    border-bottom: 1px solid var(--skai-rule);
    text-align: left;
}
.skai-result-table th {
    background: var(--skai-accent-soft);
    color: var(--skai-muted);
}
.skai-result-table tbody tr:last-child td {
    border-bottom: 0;
}
.skai-result-table tbody tr:hover td {
    background-color: var(--skai-panel);
}
.skai-result-table .skai-amount,
.skai-monthly-table :is(th, td):not(:first-child) {
    text-align: right;
}
.skai-result-table td.skai-amount,
.skai-monthly-table td {
    white-space: nowrap;
}
.skai-monthly-table th:nth-child(2) {
    width: 34%;
}
.st-key-skai-result-monthly .skai-table-scroll {
    max-height: 26rem;
    overflow: auto;
}
.st-key-skai-result-monthly .skai-monthly-table {
    min-width: 25rem;
    overflow: visible;
}
.skai-monthly-table thead th {
    position: sticky;
    top: 0;
    z-index: 1;
}
.skai-monthly-table :is(th, td) {
    padding: 0.55rem 0.65rem;
}
.skai-monthly-table td:nth-child(2) {
    position: relative;
}
.skai-monthly-table td:nth-child(2)::after {
    content: "";
    position: absolute;
    inset: 0 auto 0 50%;
    border-left: 1px solid var(--skai-rule);
    pointer-events: none;
}
.skai-gain {
    color: var(--skai-gain);
}
.skai-loss {
    color: var(--skai-loss);
}
.skai-risk {
    color: var(--skai-risk);
}
.skai-tile:has(.skai-risk) {
    background: var(--skai-risk-fill);
}

/* Поля фильтров на фоне боковой панели */
[data-testid="stSidebar"] [class*="st-key-skai-sidebar-"] :is(details, summary) {
    background: transparent;
    border-color: var(--skai-rule);
}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"][class*="st-key-skai-card-"] {
    background: transparent;
    padding: 0.8rem 0 0;
    border-top: 1px solid var(--skai-rule);
    border-radius: 0;
}
:is([data-testid="stSidebar"], .st-key-skai-result-video) :is(
    [data-testid="stSelectbox"] [role="group"], [data-testid="stNumberInputContainer"],
    [data-baseweb="input"], [data-baseweb="select"] > div
) {
    background: transparent;
}

/* Поля на цветных карточках основного экрана */
[data-testid="stMain"] :is([class*="st-key-skai-fields-"], .st-key-skai-result-video) :is(
    [data-testid="stNumberInputContainer"], [data-testid="stSelectbox"] [role="group"],
    [data-baseweb="input"], [data-baseweb="select"] > div
) {
    background: light-dark(#FFFFFF, #111A2A);
    border: 0;
    box-shadow: none;
}
[data-testid="stMain"] :is([class*="st-key-skai-fields-"], .st-key-skai-result-video) :is(
    [data-testid="stNumberInputContainer"], [data-testid="stSelectbox"] [role="group"],
    [data-baseweb="input"], [data-baseweb="select"] > div
):focus-within {
    outline: 2px solid var(--skai-accent);
    outline-offset: 2px;
}

/* Мастер и группы полей */
[data-testid="stMainBlockContainer"]:has(.st-key-skai-wizard, .st-key-skai-result-project) {
    padding-top: clamp(4.4rem, 6vw, 5rem);
}
.st-key-skai-wizard {
    max-width: 960px;
    margin-inline: auto;
}
[data-testid="stMainBlockContainer"] h1 {
    font-size: clamp(1.65rem, 3.5vw, 2.65rem);
    letter-spacing: -0.035em;
}
.st-key-skai-wizard h2 {
    font-size: clamp(1.45rem, 3vw, 2rem);
    letter-spacing: -0.025em;
}
.st-key-skai-wizard .st-key-wizard_skip {
    display: flex;
    justify-content: flex-end;
}
.st-key-skai-wizard [data-testid="stBaseButton-primary"] {
    color: #fff;
    background: #166EFF;
    border-color: #166EFF;
}
.st-key-skai-wizard [data-testid="stBaseButton-primary"]:hover {
    background: #104AAF;
    border-color: #104AAF;
}
.st-key-skai-wizard button:focus-visible {
    outline: 2px solid #669BFA;
    outline-offset: 3px;
}
.st-key-skai-wizard ol.skai-stepper {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 0.65rem;
    padding: 0;
    margin: 0.2rem 0 0;
    list-style: none;
    color: inherit;
}
.skai-stepper li {
    min-width: 0;
    font-size: 0.8125rem;
    line-height: 1.3;
    padding: 0;
    margin: 0;
    overflow-wrap: anywhere;
}
.skai-stepper li::before {
    content: "";
    display: block;
    height: 0.25rem;
    border-radius: 1rem;
    background: color-mix(in srgb, currentColor 14%, transparent);
    margin-bottom: 0.55rem;
}
.skai-stepper li[data-complete]::before {
    background: #8FB6FA;
}
.skai-stepper li[aria-current="step"] {
    color: var(--skai-accent);
}
.skai-stepper li[aria-current="step"]::before {
    background: #166EFF;
}
[data-testid="stVerticalBlock"][class*="st-key-skai-card-"] {
    background: rgba(66, 133, 244, 0.09);
    background: light-dark(#EAF2FF, #252D3C);
    border-radius: 1.125rem;
    padding: clamp(0.95rem, 2vw, 1.5rem);
    gap: 1rem;
    container-type: inline-size;
}
[data-testid="stVerticalBlock"].st-key-skai-card-fuel {
    background: rgba(66, 133, 244, 0.14);
    background: light-dark(#E9F1FF, #283651);
}
.skai-card-heading {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.4rem 0.85rem;
}
.skai-card-heading h3 {
    margin: 0;
    padding: 0;
    font-size: 1.02rem;
    line-height: 1.35;
}
.skai-card-count {
    flex: 0 0 auto;
    font-size: 0.78rem;
    font-variant-numeric: tabular-nums;
    background: rgba(66, 133, 244, 0.15);
    background: light-dark(#DCE8FF, #344771);
    border-radius: 999px;
    padding: 0.25rem 0.65rem;
}
@container (min-width: 36rem) {
    [data-testid="stVerticalBlock"][class*="st-key-skai-fields-"] {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 1rem 1.25rem;
        align-items: end;
    }
    [class*="st-key-skai-fields-"] > [data-testid="stElementContainer"]:has(
        [data-testid="stCaptionContainer"], [data-testid="stRadio"]
    ) {
        grid-column: 1 / -1;
    }
}
@media (max-width: 560px) {
    .st-key-skai-wizard .st-key-wizard_skip {
        justify-content: flex-start;
    }
    .st-key-skai-wizard ol.skai-stepper {
        gap: 0.4rem;
    }
    .skai-stepper li span {
        display: none;
    }
    .skai-stepper li::before {
        margin-bottom: 0;
    }
}

/* Скрытие технического iframe контроллера */
iframe[title="skai_nav_controller"] {
    position: fixed !important;
    bottom: -200px !important;
    left: -200px !important;
    width: 1px !important;
    height: 1px !important;
    opacity: 0 !important;
    pointer-events: none !important;
}
</style>""", unsafe_allow_html=True)

if fonts := font_css():
    st.html(f"<style>{fonts}</style>")
st.html(Path(__file__).with_name("assets") / "dashboard.css")
st.html(Path(__file__).with_name("web") / "figures.css")

# СПОСОБ 2: JS-ПЕРЕХВАТЧИК НАВИГАЦИИ (STREAMLIT CLOUD)
navigation_html = """
<script>
(function() {
    function setupNav() {
        try {
            var doc = window.parent.document;
            if (!doc) return;
            
            if (doc.__skai_anchor_nav_attached) {
                doc.removeEventListener('click', doc.__skai_anchor_nav_attached, true);
            }
            
            var handler = function(e) {
                var anchor = e.target.closest('a[href^="#"]');
                if (!anchor) return;
                
                var href = anchor.getAttribute('href');
                if (!href || href === '#' || href === 'javascript:void(0);') return;
                
                // Перехватываем клик ДО того, как роутер Streamlit изменит URL на /~/+/#
                e.preventDefault();
                e.stopPropagation();
                
                var targetId = href.substring(1);
                var targetEl = doc.getElementById(targetId);
                
                if (targetEl) {
                    // Автоматически открываем свернутые спойлеры <details>
                    var p = targetEl.closest('details');
                    while (p) {
                        p.open = true;
                        p = p.parentElement ? p.parentElement.closest('details') : null;
                    }
                    
                    var highlightBlock = targetEl.closest('li') || targetEl.closest('h3') || targetEl.parentElement;
                    
                    setTimeout(function() {
                        if (highlightBlock) {
                            highlightBlock.scrollIntoView({ behavior: 'smooth', block: targetEl.matches('h3') ? 'start' : 'center' });
                            highlightBlock.classList.remove('highlight-active');
                            void highlightBlock.offsetWidth;
                            highlightBlock.classList.add('highlight-active');
                        }
                    }, 60);
                }
            };
            
            doc.__skai_anchor_nav_attached = handler;
            doc.addEventListener('click', handler, true);
        } catch(err) {
            console.warn('SKAI Nav error:', err);
        }
    }
    setupNav();
    setTimeout(setupNav, 500);
})();
</script>
"""
if hasattr(st, "iframe"):
    st.iframe(navigation_html, height=1, tab_index=-1)
else:
    components.html(navigation_html, height=0, width=0)

# Генератор векторного SVG-якоря
def make_anchor_badge(target_id, tooltip="Смотреть методологию и расчет"):
    svg_icon = (
        '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" '
        'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"></circle>'
        '<line x1="12" y1="16" x2="12" y2="12"></line>'
        '<line x1="12" y1="8" x2="12.01" y2="8"></line>'
        '</svg>'
    )
    return (
        f'<a href="#{target_id}" class="anchor-badge" title="{tooltip}">{svg_icon}</a>'
    )

# ==========================================
# 1. БАЗА ДАННЫХ ПРЕСЕТОВ
# ==========================================
presets = PRESETS
default_qtys = DEFAULT_FLEET
demo_qty = sum(default_qtys.values())
MIXED = "Сохранить состав парка"

RUB, KZT = "₽ (RUB)", "₸ (KZT)"
KZT_PER_RUB = 6.13
DIRECT_MODE = "Прямой экономический эффект (Классический)"
TCO_MODE = "Полный TCO расчет (С учетом скрытых потерь, резерва и ФОТ)"
GPS_OPTIONS = ("GPS-оборудование отсутствует", "GPS уже установлен на ТС")
MODULE_TARGET_PREFIXES = {
    "Видеоаналитика": "va",
    "Базовый Мониторинг": "b",
    "Безопасное вождение": "sd",
    "Контроль топлива": "f",
}
available_modules = [*MODULE_TARGET_PREFIXES, "Сервис аналитики и реагирования"]

video_defaults = {
    "driver_fault_pct": MODEL["driverFaultPct"],
    "v_eff_acc": MODEL["baseReductionPct"],
}
money_defaults = {
    "quick_damage": None, "quick_unit_damage": None, "extra_capex": 0, "extra_opex": 0,
    "pilot_before_damage": 0, "pilot_reference_damage": 0,
    "fuel_price": 65, "emp_salary": MODEL["driverMonthly"], "downtime_loss_per_day": 0,
    "disp_salary": MODEL["dispatcherMonthly"], "fine_avg_cost": 500, "reserve_cost_per_month": 25000,
    "total_loss_cost": MODEL["severeExtra"], "b_cap_False": 15000, "b_cap_True": 2500,
    "b_op": 400, "s_cap": 40000, "s_op": 900,
    "sd_cap": 10000, "sd_op": 500, "f_cap": 25000, "f_op": 600,
    "pilot_video_damage": 0, "pilot_control_damage": 0,
}
numeric_settings = {
    "quick_qty": (int, 1, None), "quick_count": (int, 0, None),
    "phase_delay": (int, 1, 120), "pilot_months": (int, 1, 120), "fuel_loss_pct": (int, 0, 100),
    "pilot_before_km": (int, 0, None), "pilot_reference_km": (int, 0, None),
    "pilot_before_accidents": (int, 0, None), "pilot_reference_accidents": (int, 0, None),
    "reserve_fleet_qty": (int, 1, None), "total_loss_km": (int, 1, None),
    "disp_qty": (float, 0, None), "downtime_days": (int, 0, None),
    "fines_per_car_year": (int, 0, None), "insurance_start_month": (int, 1, None),
    "driver_fault_pct": (int, 0, 100), "insurance_discount": (int, 0, 40),
    "s_eff_disp": (int, 0, 100), "v_eff_acc": (int, 0, 100),
    "sd_eff_acc": (int, 0, 100), "sd_eff_fuel": (float, 0, 25),
    "sd_eff_to": (int, 0, 40), "f_eff": (float, 0, 100),
    "video_horizon": (int, 1, 120), "video_sensitivity_pp": (int, 0, 100),
    "pilot_video_km": (int, 0, None), "pilot_control_km": (int, 0, None),
    "pilot_video_accidents": (int, 0, None), "pilot_control_accidents": (int, 0, None),
    "pilot_confirmed_alerts": (int, 0, None), "pilot_false_alerts": (int, 0, None),
}
event_types = {"phone": "Телефон", "distraction": "Отвлечение внимания",
               "fatigue": "Признаки усталости", "distance": "Опасное сближение"}
for event in event_types:
    for period in ("before", "video"):
        numeric_settings[f"event_{event}_{period}"] = (int, 0, None)
boolean_defaults = {
    "use_reserve_fleet": True,
    "include_total_loss": True,
    "video_include_hidden_losses": True,
}
for module in available_modules:
    boolean_defaults[f"module_{module}"] = module in ("Видеоаналитика", "Базовый Мониторинг")
for gps in (False, True):
    numeric_settings[f"eff_fuel_{gps}"] = (float, 0, 20)
    numeric_settings[f"eff_to_{gps}"] = (float, 0, 15)
    numeric_settings[f"eff_fines_{gps}"] = (int, 0, 100)
for name, preset in presets.items():
    for suffix, field in (("maint", "maintenance"), ("acost", "accident_cost"), ("ins", "insurance_cost")):
        money_defaults[f"{suffix}_{name}"] = preset[field]
    numeric_settings[f"quick_part_{name}"] = (int, 0, None)
    numeric_settings[f"qty_input_{name}"] = (int, 0, None)
    numeric_settings[f"mil_{name}"] = (int, 1000, None)
    numeric_settings[f"cons_{name}"] = (float, 1, None)
    numeric_settings[f"acc_{name}"] = (float, 0, None)
    for prefix in MODULE_TARGET_PREFIXES.values():
        boolean_defaults[f"{prefix}_target_{name}"] = prefix in ("b", "sd", "va") or name != COMMERCIAL_GROUP

choice_settings = {"currency": (RUB, KZT), "has_gps_status": GPS_OPTIONS, "calc_mode": (TCO_MODE, DIRECT_MODE)}
choice_settings["quick_group"] = (MIXED, *presets)
choice_settings.update({f"source_{key}": SOURCES for key in CHECKS})
scenario = st.session_state.setdefault("scenario", {})
st.session_state.setdefault("quick", True)


def parse_config(payload):
    if not isinstance(payload, dict):
        raise ValueError("ожидается объект JSON")
    if payload.get("version") in ("1.5", "1.6", "1.7"):
        if payload.get("money_currency", "RUB") != "RUB":
            raise ValueError("денежные значения в файле должны быть в RUB")
        fields = payload.get("settings")
        if not isinstance(fields, dict):
            raise ValueError("отсутствуют настройки сценария")
    elif payload.get("version") in (None, "1.4"):
        legacy_currency = payload.get("currency", RUB)
        rate = KZT_PER_RUB if legacy_currency == KZT else 1
        fields = {"currency": legacy_currency}
        for key in (*money_defaults, *numeric_settings, *boolean_defaults):
            if key in payload:
                fields[key] = payload[key] / rate if key in money_defaults else payload[key]
        if not fields.get("use_reserve_fleet", True) and fields.get("reserve_fleet_qty") == 0:
            fields.pop("reserve_fleet_qty")
            fields.pop("reserve_cost_per_month", None)
        for module, groups in payload.get("module_targets", {}).items():
            if module in MODULE_TARGET_PREFIXES:
                if not isinstance(groups, list) or any(group not in presets for group in groups):
                    raise ValueError(f"неизвестная группа ТС в модуле «{module}»")
                for name in presets:
                    fields[f"{MODULE_TARGET_PREFIXES[module]}_target_{name}"] = name in groups
        for name, group in payload.get("fleet_params", {}).items():
            if name not in presets:
                continue
            for suffix, field in (("qty_input", "qty"), ("mil", "mileage"), ("cons", "consumption"),
                                  ("maint", "maintenance"), ("acc", "accidents_year"),
                                  ("acost", "accident_cost"), ("ins", "insurance_cost")):
                if field in group:
                    key = f"{suffix}_{name}"
                    fields[key] = group[field] / rate if key in money_defaults else group[field]
    else:
        raise ValueError("неподдерживаемая версия конфигурации")

    # Earlier exports omitted unchanged percentages. Restore the values in use then.
    validated = {"driver_fault_pct": 70, "v_eff_acc": 40}
    if payload.get("version") not in ("1.6", "1.7"):
        validated.update(insurance_discount=20, include_total_loss=True, v_eff_acc=80)
    for key, value in fields.items():
        if key in boolean_defaults:
            if type(value) is not bool:
                raise ValueError(f"некорректное значение поля «{key}»")
        elif key in choice_settings:
            if value not in choice_settings[key]:
                raise ValueError(f"неизвестное значение поля «{key}»")
        elif key in money_defaults or key in numeric_settings:
            kind, minimum, maximum = numeric_settings.get(key, (float, 0, None))
            if (type(value) not in (int, float) or not math.isfinite(value) or value > 2**53 - 1
                    or value < minimum or (maximum is not None and value > maximum)
                    or (kind is int and value != int(value))):
                raise ValueError(f"некорректное число в поле «{key}»")
            value = kind(value)
        else:
            continue
        validated[key] = value
    if payload.get("version") != "1.7":
        # Old files stored changes only. Do not silently add groups or risk allowances.
        legacy = dict(zip(presets, (30, 10, 15)))
        for key in presets:
            validated.setdefault(f"qty_input_{key}", legacy.get(key, 0))
            validated.setdefault(f"va_target_{key}", key in legacy and key != COMMERCIAL_GROUP)
            validated.setdefault(f"quick_part_{key}", legacy.get(key, 0) if key != COMMERCIAL_GROUP else 0)
        validated.setdefault("calc_mode", DIRECT_MODE)
        validated.setdefault("include_total_loss", False)
        validated.setdefault("video_include_hidden_losses", validated["calc_mode"] == TCO_MODE)
        if validated["include_total_loss"]:
            interval = float(fields.get("total_loss_freq_years", payload.get("total_loss_freq_years", 2.5)))
            distance = sum(validated[f"qty_input_{k}"] * validated.get(f"mil_{k}", p["mileage"])
                           for k, p in presets.items())
            if not math.isfinite(interval) or interval < .1 or interval * distance > 2**53 - 1:
                raise ValueError("проверьте интервал между тяжёлыми ДТП")
            validated["total_loss_km"] = round(interval * distance) or MODEL["severeKm"]
    return validated


def remember_widget(setting, widget_key, rate):
    value = st.session_state[widget_key]
    if value is None:
        scenario.pop(setting, None)
    else:
        scenario[setting] = value / rate if setting in money_defaults else value


def scenario_widget(render, label, setting, default=None, **options):
    widget_key = f"scenario_widget_{setting}"
    rate = KZT_PER_RUB if scenario.get("currency") == KZT else 1
    if setting in money_defaults:
        if default is None:
            default = money_defaults[setting]
        options.setdefault("min_value", 0.0)
        options.setdefault("format", "%.2f")
    elif setting in video_defaults and default is None:
        default = video_defaults[setting]
    elif setting in boolean_defaults and default is None:
        default = boolean_defaults[setting]
    elif setting in choice_settings:
        options["options"] = choice_settings[setting]
        default = choice_settings[setting][0]
    value = scenario.get(setting, default)
    value = float(value * rate) if setting in money_defaults else value
    if render is None:
        return value
    st.session_state[widget_key] = value
    return render(label, key=widget_key, on_change=remember_widget, args=(setting, widget_key, rate), **options)


WIZARD_STEPS = (
    ("Состав парка", "Укажите валюту и количество ТС. Для отсутствующей категории оставьте 0."),
    ("Эксплуатация", "Уточните пробег, расход и цену топлива по данным парка. ТО и страхование можно уточнить отдельно."),
    ("Аварийность", "Укажите число ДТП за год и средний прямой ущерб по каждой группе. Это основа оценки видеоаналитики."),
    ("Затраты и модель", "Выберите модель расчёта. Данные о простоях, персонале и резерве уточнят полный TCO."),
    ("Модули", "Выберите модули для расчёта, проверьте охват и стоимость. Предположения об эффективности можно уточнить."),
)
RESULT_STEP = len(WIZARD_STEPS)
st.session_state.setdefault("wizard_step", 0)
st.session_state.setdefault("direct_calculator", False)


class WizardStep:
    def __init__(self, container):
        self.container = container

    def input(self, widget, label, setting, default=None, *, required=False, **options):
        if required:
            label += " *"
        return scenario_widget(getattr(self.container, widget, None), label, setting, default, **options)

    @contextmanager
    def section(self, label, key, *, count=None):
        parent = self.container
        if parent is not None:
            card = parent.container(key=f"skai-card-{key}", border=False)
            count_html = f'<span class="skai-card-count">{count} ТС</span>' if count is not None else ""
            card.markdown(
                f'<div class="skai-card-heading"><h3>{escape(label)}</h3>{count_html}</div>',
                unsafe_allow_html=True,
            )
            self.container = card.container(key=f"skai-fields-{key}")
        try:
            yield
        finally:
            self.container = parent

    def caption(self, text):
        if self.container is not None:
            self.container.caption(text)


st.sidebar.caption("Экономика автопарка")
st.sidebar.header("Сценарий")
with st.sidebar.expander("Сохранение и загрузка параметров", expanded=False):
    uploaded_config = st.file_uploader("Загрузить файл конфигурации (.json)", type=["json"], key="fleet_config_uploader")
    if uploaded_config is None:
        st.session_state.pop("last_loaded_config", None)
    else:
        file_bytes = uploaded_config.getvalue()
        if st.session_state.get("last_loaded_config") != file_bytes:
            try:
                payload = json.loads(file_bytes.decode("utf-8-sig"))
                loaded = parse_config(payload)
            except (ValueError, TypeError, AttributeError, OverflowError) as exc:
                st.error(f"Ошибка чтения файла: {exc}")
            else:
                scenario.clear()
                scenario.update(loaded)
                st.session_state["last_loaded_config"] = file_bytes
                if payload.get("version") != "1.7":
                    st.caption("Сценарий пересчитан с текущими условиями видеоаналитики. Проверьте сумму ущерба за год.")
                st.session_state["quick"] = payload.get("view") == "quick"
                if st.session_state["quick"]:
                    st.success("Экспресс-расчёт загружен.")
                elif not st.session_state["direct_calculator"] and st.session_state["wizard_step"] < RESULT_STEP:
                    st.session_state["wizard_step"] = 0
                    st.success("Сценарий загружен. Проверьте данные в мастере.")
                else:
                    st.success("Сценарий загружен. Проверьте параметры в боковой панели.")
    export_payload = {"version": "1.7", "view": "quick" if st.session_state["quick"] else "detail",
                      "money_currency": "RUB", "settings": video_defaults | scenario}
    st.download_button(
        label="Скачать сценарий (.json)",
        data=json.dumps(export_payload, ensure_ascii=False, indent=2, allow_nan=False),
        file_name="skai_fleet_parameters.json",
        mime="application/json",
        width="stretch",
    )

def navigate(step, *, quick=False):
    st.session_state.update(quick=quick, wizard_step=step, direct_calculator=step == RESULT_STEP)
    st.rerun()


def remember_mix():
    weights = {name: st.session_state[f"mix_{i}"] for i, name in enumerate(presets)}
    count = sum(weights.values())
    if not count:
        st.session_state["empty_mix"] = True
        return
    scenario["quick_qty"] = count
    scenario.update({f"quick_part_{name}": qty for name, qty in weights.items()})


def format_months(count):
    if 11 <= count % 100 <= 14:
        unit = "месяцев"
    elif count % 10 == 1:
        unit = "месяц"
    elif 2 <= count % 10 <= 4:
        unit = "месяца"
    else:
        unit = "месяцев"
    return f"{count} {unit}"


def quick_view():
    st.sidebar.button("Экспресс-диагностика", type="primary", icon=":material/speed:", width="stretch")
    if st.sidebar.button("Мастер · 5 шагов", icon=":material/checklist:", width="stretch"):
        navigate(0)
    if st.sidebar.button("Подробный расчёт", icon=":material/monitoring:", width="stretch"):
        navigate(RESULT_STEP)
    title, download = st.columns([3, 1], vertical_alignment="center")
    title.title("Окупится ли видеоаналитика?")
    export = download.container(horizontal=True, horizontal_alignment="right")
    intro = st.empty()
    inputs, results = st.columns([1, 1.9], gap="medium")
    card = inputs.container(key="skai-card-quick")
    currency = scenario_widget(card.radio, "Валюта", "currency", horizontal=True)
    unit = currency[0]
    exchange = KZT_PER_RUB if currency == KZT else 1
    initial, monthly = video_tariff(exchange)
    qty = scenario_widget(card.number_input, "ТС в расчёте", "quick_qty", demo_qty, min_value=1)
    mix = resize_fleet({key: scenario.get(f"quick_part_{key}", n) for key, n in default_qtys.items()}, qty)
    with card.expander(f"Состав парка · {sum(n > 0 for n in mix.values())} из {len(mix)} групп"):
        st.caption("Измените количество по группам или весь парк пропорционально.")
        for i, (name, n) in enumerate(mix.items()):
            st.session_state[f"mix_{i}"] = n
            st.number_input(presets[name]["title"], min_value=0, step=1, key=f"mix_{i}", on_change=remember_mix)
        if st.session_state.pop("empty_mix", False):
            st.warning("Нужно хотя бы одно ТС. Сохранили предыдущий состав.")
    modeled, expected, distance = fleet_estimate(mix)
    if "quick_count" in scenario:
        modeled = round(modeled * scenario["quick_count"] / expected)
    unit_rub = scenario.get("quick_unit_damage", modeled / qty)
    damage = scenario_widget(card.number_input, f"Годовой прямой ущерб за вычетом страховых выплат, {unit}", "quick_damage",
                             qty * unit_rub, step=10000.0, format="%.0f",
                             help="Введите сумму за весь парк, чтобы зафиксировать её при изменении числа ТС.")
    display_values = [f"{damage:.0f}"]
    if "quick_damage" in scenario:
        damage_basis = "Сумма за весь парк введена вручную"
        card.caption(damage_basis)
        card.button("Считать по числу ТС", key="restore_unit_damage", type="tertiary",
                    on_click=scenario.pop, args=("quick_damage", None))
    else:
        source = "Оценка" if "quick_unit_damage" in scenario else "Пример"
        damage_basis = f"{source} · {fmt(unit_rub * exchange)} {unit} на ТС в год"
        with card.expander(damage_basis):
            per_vehicle = scenario_widget(st.number_input, f"Прямой ущерб на ТС в год, {unit}", "quick_unit_damage",
                                          modeled / qty, step=1000.0, format="%.0f")
            display_values.append(f"{per_vehicle:.0f}")
            if "quick_unit_damage" in scenario:
                st.button("Вернуть оценку по группам", type="tertiary",
                          on_click=scenario.pop, args=("quick_unit_damage", None))
            st.html(group_details(mix, expected, scenario.get("quick_count"), modeled, exchange, unit,
                                  custom="quick_unit_damage" in scenario))
    with card.expander("Косвенный ущерб и тяжёлые ДТП"):
        count = scenario_widget(st.number_input, "Число ДТП за год, если известно", "quick_count", None,
                                min_value=0, step=1, placeholder=f"По парку — {number(expected, 3)}",
                                help="Уточняет оценку по группам и косвенный ущерб. Сумма за парк или на одно ТС, введённая вручную, сохраняется.")
        incidents = expected if count is None else count
        indirect = severe = 0.
        hidden = scenario_widget(st.checkbox, "Простой и разбор ДТП", "video_include_hidden_losses",
                                 scenario.get("calc_mode", TCO_MODE) == TCO_MODE)
        if hidden:
            days = scenario_widget(st.number_input, "Простой, рабочих дней", "downtime_days",
                                   MODEL["downtimeDays"], min_value=0, step=1)
            driver = scenario_widget(st.number_input, f"ФОТ водителя за месяц, {unit}", "emp_salary", step=1000.)
            daily = scenario_widget(st.number_input, f"Прочие потери за день простоя, {unit}", "downtime_loss_per_day", step=1000.)
            dispatcher = scenario_widget(st.number_input, f"ФОТ диспетчера за месяц, {unit}", "disp_salary", step=1000.)
            hourly, _ = dispatcher_budget(dispatcher, max(1., round(qty / 25, 1)), incidents, 0)
            per_event = indirect_per_incident(days, driver, daily, hourly, exchange)
            indirect = incidents * per_event
            display_values.extend(f"{v:.2f}" for v in (driver, daily, dispatcher))
            st.html(figures(
                (f"Простой за {number(days)} раб. дн.", money(days * (driver / MODEL["workingDays"] + daily), unit)),
                (f'Разбор за {MODEL["reviewHours"]} ч', money(hourly * MODEL["reviewHours"], unit)),
                ("На одно ДТП", money(per_event, unit)),
                ("ДТП за год", number(incidents, 3)),
                ("Косвенный ущерб за год", money(indirect, unit)),
            ))
            st.caption(f'В месяце принимаем {number(MODEL["workingDays"])} рабочего дня водителя и '
                       f'{MODEL["workingHours"]} часов диспетчера. '
                       "Если водитель продолжает работу на другом ТС, исключите его оплату за эти дни.")
        if scenario_widget(st.checkbox, "Риск тяжёлых ДТП", "include_total_loss"):
            extra = scenario_widget(st.number_input, f"Дополнительный ущерб за случай, {unit}", "total_loss_cost", step=10000.)
            interval = scenario_widget(st.number_input, "Пробег на тяжёлое ДТП, км", "total_loss_km",
                                       MODEL["severeKm"], min_value=1, step=100000)
            severe = extra * distance / interval
            display_values.extend((f"{extra:.2f}", str(interval)))
            st.html(figures(
                ("Пробег парка за год", f"{number(distance)} км"),
                ("Интервал, лет", ratio(interval / distance)),
                ("Тяжёлых ДТП в год", number(distance / interval, 3)),
                ("Риск за год", money(severe, unit)),
            ))
            st.caption("Пробег парка делим на пробег между тяжёлыми ДТП и умножаем на дополнительный ущерб. "
                       "Так оцениваем средние потери за год.")
        st.caption("Исключите статьи, если они уже вошли в ваши данные. Проверьте стоимость простоя и риск по истории парка.")
    st.html(grouped_input_style(display_values))
    combined = damage + indirect + severe
    share = scenario_widget(card.slider, "Доля ущерба по вине водителей, %", "driver_fault_pct", min_value=0, max_value=100)
    months = scenario_widget(card.number_input, "Период расчёта эффекта, мес.", "video_horizon", 36,
                             min_value=1, max_value=120,
                             help="Из экономии от снижения потерь вычитаем затраты на видеоаналитику за тот же период.")
    intro.caption(
        "Экспресс-диагностика · Введите данные о ДТП в вашем парке за последние 12 месяцев. "
        f"Калькулятор оценит чистый эффект за {format_months(months)}."
    )
    with card.expander("Сценарии снижения потерь"):
        base = scenario_widget(st.slider, "Базовое снижение, %", "v_eff_acc", min_value=0, max_value=100)
        st.caption("Снижение потерь меняет срок окупаемости и чистый эффект. Порог зависит от затрат, потерь по вине водителей и горизонта.")
        spread = scenario_widget(st.slider, "Отклонение, п. п.", "video_sensitivity_pp", 20, min_value=0, max_value=100)
    case = VideoCase(qty, combined * share / 100, qty * initial, qty * monthly, months)
    cases = scenarios(base / 100, spread / 100)
    required = case.required_unit_damage(share, base)
    check = (f"При снижении потерь на {base}% для окупаемости нужны потери до учёта вины от "
             f"{fmt(required)} {unit} на ТС в год. В расчёте — {fmt(combined / qty)} {unit}." if required else
             "При нулевой доле вины или нулевом снижении потерь экономии от предотвращения ДТП нет.")
    if "driver_fault_pct" not in scenario:
        damage_basis += " · Доля вины приведена для примера"
    breakdown = f"Прямой ущерб — {fmt(damage)} {unit}, косвенный — {fmt(indirect)} {unit}, риск тяжёлых ДТП — {fmt(severe)} {unit}."
    composition = " · ".join(f"{presets[k]['title']} {n}" for k, n in mix.items() if n)
    export.download_button("Скачать PDF", data=build_quick_pdf(case, cases, unit, breakdown, share, pct(case.threshold),
                                                                damage_basis + " · " + composition, check),
                           file_name="SKAI-express.pdf", mime="application/pdf", on_click="ignore",
                           icon=":material/download:", key="quick_pdf")
    with results:
        headline(results, case, cases, unit, breakdown=(damage, indirect, severe))
        st.write(f"При снижении на {base}% экономия до затрат составит **{fmt(case.annual_exposure * base / 100)} {unit} в год**.")
        st.caption(check)
    st.subheader("Уточнить расчёт по группам")
    st.caption("Перенос заменит подробный расчёт. Число ДТП распределим по ожидаемой частоте в группах. "
               "Сверьте пробег и суммы по реестру. Предыдущий сценарий можно сохранить в JSON.")
    group = scenario_widget(st.selectbox, "Группа ТС для переноса", "quick_group", format_func=group_label)
    if st.button("Перенести в подробный расчёт", type="primary"):
        if count == 0 and damage:
            st.warning("При положительном прямом ущербе число ДТП должно быть больше нуля.")
        else:
            keep = {"currency", "driver_fault_pct", "video_horizon", "v_eff_acc", "video_sensitivity_pp",
                    "total_loss_km", "total_loss_cost", "include_total_loss", "emp_salary", "disp_salary",
                    "downtime_days", "downtime_loss_per_day"}
            values = {k: v for k, v in scenario.items() if k.startswith("quick_") or k in keep}
            target = mix if group == MIXED else {key: qty if key == group else 0 for key in presets}
            reference_damage, reference_count, _ = fleet_estimate(target)
            for name, n in target.items():
                values[f"qty_input_{name}"] = n
                values[f"va_target_{name}"] = n > 0
                if not n:
                    continue
                default_events = expected_accidents(presets[name], n)
                frequency = (incidents / reference_count) if count is not None else 1
                if count is not None:
                    values[f"acc_{name}"] = default_events * frequency
                if count is not None or "quick_damage" in scenario or "quick_unit_damage" in scenario or group != MIXED:
                    factor = damage / exchange / reference_damage / frequency if frequency else 1
                    values[f"acost_{name}"] = presets[name]["accident_cost"] * factor
            values.update({"insurance_discount": 0, "module_Базовый Мониторинг": False,
                           "calc_mode": TCO_MODE if hidden else DIRECT_MODE, "video_include_hidden_losses": hidden,
                           "use_reserve_fleet": False, "fuel_loss_pct": 0, "fines_per_car_year": 0})
            for key in ("fleet", "damage", "fault", "costs"):
                values[f"source_{key}"] = "Уточнить"
            scenario.clear()
            scenario.update(values)
            navigate(RESULT_STEP)
    st.divider()
    st.caption("Или откройте текущую модель без переноса. Валюта, доля ущерба, горизонт и сценарии общие.")
    a, b = st.columns(2)
    if a.button("Пройти мастер", width="stretch"):
        navigate(0)
    if b.button("Пропустить мастер и открыть калькулятор", key="wizard_skip", width="stretch"):
        navigate(RESULT_STEP)


if st.session_state["quick"]:
    quick_view()
    st.stop()
if st.sidebar.button("Экспресс-диагностика", icon=":material/speed:", width="stretch"):
    navigate(0, quick=True)

active_step = st.session_state["wizard_step"]
direct_calculator = st.session_state["direct_calculator"]
in_wizard = not direct_calculator and active_step < RESULT_STEP
main = st.container(key="skai-wizard") if in_wizard else st
if in_wizard:
    main.title("Данные автопарка")
    step_containers = [main if index == active_step else None for index in range(RESULT_STEP)]
else:
    title_col, pdf_col = st.columns([3, 1], vertical_alignment="center")
    title_col.title("Экономика автопарка")
    pdf_download = pdf_col.container(horizontal=True, horizontal_alignment="right").empty()
    step_containers = [
        st.sidebar.expander(title, expanded=index == 0, key=f"skai-sidebar-{index}")
        for index, (title, _) in enumerate(WIZARD_STEPS)
    ]
    st.caption("Параметры находятся в боковой панели. Начальные значения — пример расчёта.")
    actions = st.container(horizontal=True)
    actions.markdown('[Потери](#losses) · [Оснащение](#groups) · [Экономика](#project) · [Аудит](#audit) · [Пилот](#pilot)')
    if actions.button("Пройти мастер" if direct_calculator else "Пройти мастер заново",
                 key="wizard_resume" if direct_calculator else "wizard_edit"):
        st.session_state["direct_calculator"] = False
        st.session_state["wizard_step"] = 0
        st.rerun()
fleet_step, operations_step, risk_step, tco_step, modules_step = (
    WizardStep(container) for container in step_containers
)
if in_wizard:
    progress_label, skip_action = main.columns([1, 3], vertical_alignment="center")
    progress_label.caption(f"Шаг {active_step + 1} из {RESULT_STEP}")
    if skip_action.button("Пропустить мастер и открыть калькулятор", key="wizard_skip", type="tertiary"):
        st.session_state["direct_calculator"] = True
        st.rerun()
    step_items = []
    for index, (label, _) in enumerate(WIZARD_STEPS):
        state = ' aria-current="step"' if index == active_step else " data-complete" if index < active_step else ""
        step_items.append(f'<li{state}><span>{escape(label)}</span></li>')
    main.markdown(
        f'<ol class="skai-stepper" aria-label="Этапы мастера">{"".join(step_items)}</ol>',
        unsafe_allow_html=True,
    )
    step_title, step_description = WIZARD_STEPS[active_step]
    main.subheader(step_title)
    main.write(step_description)
    main.caption("Поля со * обязательны. Проверьте предзаполненные значения и замените их данными вашего парка. В остальных полях можно оставить указанные допущения.")

with fleet_step.section("Валюта", "currency"):
    currency_choice = fleet_step.input("radio", "Валюта расчётов", "currency", required=True, horizontal=True,
                                       help="Все денежные показатели будут в этой валюте. Суммы в настройках пересчитываются по фиксированному курсу калькулятора.")
curr_symbol = "₸" if currency_choice == KZT else "₽"
with operations_step.section("Стоимость топлива", "fuel"):
    fuel_price = operations_step.input("number_input", f"Цена топлива, {curr_symbol}/л", "fuel_price", required=True, step=1.0,
                                       help="Используйте среднюю цену за тот же период, что и данные о пробеге. Цена напрямую влияет на прогноз экономии ГСМ.")
    fuel_loss = operations_step.input("slider", "Оценка потерь топлива, % расходов", "fuel_loss_pct", 12,
                                      min_value=0, max_value=100, help="Для картины потерь. Не добавляется к экономии модулей.") / 100
fleet_quantities = {}
custom_fleet_params = {}
with fleet_step.section("Количество ТС по категориям", "fleet-count"):
    for group_index, (name, preset) in enumerate(presets.items()):
        qty = fleet_step.input("number_input", f"{group_label(name)}, шт.", f"qty_input_{name}", default_qtys[name],
                               required=True, min_value=0, step=1,
                               help="Количество рабочих ТС в категории определяет объём затрат и стоимость оснащения. Подменные ТС учитываются отдельно.")
        fleet_quantities[name] = qty
        clean_name = group_label(name, short=True)
        default_accidents = expected_accidents(preset, qty)

        with operations_step.section(clean_name, f"operations-{group_index}", count=qty):
            mileage = operations_step.input("number_input", "Пробег одного ТС в год, км", f"mil_{name}", preset["mileage"],
                                            required=True, disabled=qty == 0, min_value=1000, step=1000,
                                            help="Уточняет объём ГСМ и базу для сравнения аварийности на единицу пробега.")
            consumption = operations_step.input("number_input", "Расход топлива, л/100 км", f"cons_{name}", preset["consumption"],
                                                required=True, disabled=qty == 0, min_value=1.0, step=0.5,
                                                help="Фактический расход по группе даёт более точный прогноз топливных затрат.")
            maintenance = operations_step.input("number_input", f"ТО и расходники на одно ТС в год, {curr_symbol}", f"maint_{name}",
                                                disabled=qty == 0, step=5000.0,
                                                help="Необязательно. Фактические расходы уточняют прогноз экономии на обслуживании. Если статья неприменима, укажите 0.")
            insurance_cost = operations_step.input("number_input", f"КАСКО и ОСАГО на одно ТС в год, {curr_symbol}", f"ins_{name}",
                                                   disabled=qty == 0, step=5000.0,
                                                   help="Необязательно. Фактическая премия уточняет базовые затраты и эффект подтверждённой страховщиком скидки. Если статьи нет, укажите 0.")

        with risk_step.section(clean_name, f"risk-{group_index}", count=qty):
            accidents = risk_step.input("number_input", "ДТП по всей группе в год", f"acc_{name}", default_accidents,
                                        required=True, disabled=qty == 0, min_value=0.0, step=0.5, format="%.3f",
                                        help="Укажите годовое число ДТП для всей группы. Если за период ДТП не было, введите 0.")
            if qty and f"acc_{name}" not in scenario:
                risk_step.caption(f"Пример · {number(expected_accidents(preset, 100))} ДТП на 100 ТС в год. "
                                  "Замените расчётное значение фактическим числом ДТП.")
            elif qty and risk_step.container is not None:
                risk_step.container.button("Вернуть оценку по числу ТС", key=f"auto_count_{group_index}", type="tertiary",
                                           on_click=scenario.pop, args=(f"acc_{name}", None))
            accident_cost = risk_step.input("number_input", f"Средний прямой ущерб на одно ДТП, {curr_symbol}", f"acost_{name}",
                                            required=accidents > 0, disabled=qty == 0, step=5000.0,
                                            help="Средняя сумма ремонта и франшиз, приходящаяся на ваш парк. Простой и тяжёлые ДТП можно учесть отдельно. Если прямых расходов не было, укажите 0.")

        custom_fleet_params[name] = {
            "qty": qty, "mileage": mileage, "consumption": consumption,
            "maintenance": maintenance, "accidents_year": accidents if qty > 0 else 0.0,
            "accident_cost": accident_cost, "insurance_cost": insurance_cost,
            "base_eff_fuel": preset["base_eff_fuel"],
        }


total_fleet_size = sum(fleet_quantities.values())
with fleet_step.section("Дополнительно · Оснащение парка", "fleet-gps"):
    gps_installed = fleet_step.input(
        "radio", "Наличие GPS-оборудования", "has_gps_status",
        help="Если GPS уже установлен, базовый мониторинг считает затраты на переход и экономию с учётом имеющегося оборудования.",
    ) == GPS_OPTIONS[1]

with risk_step.section("Дополнительно · Предотвратимые и тяжёлые ДТП", "risk-assumptions"):
    driver_fault_slider = risk_step.input("slider", "Доля ущерба по вине водителей компании, %", "driver_fault_pct",
                                          min_value=0, max_value=100, step=1,
                                          help="Используйте долю суммы ущерба, а не количества ДТП. Для оценки числа предотвращённых ДТП предполагается одинаковая средняя тяжесть.")
    fault_ratio = driver_fault_slider / 100
    total_loss_cost = 0.0
    severe_km = scenario.get("total_loss_km", MODEL["severeKm"])
    if risk_step.input("checkbox", "Учитывать отдельный риск тяжёлых ДТП", "include_total_loss",
                       help="Укажите только дополнительный убыток сверх прямого и косвенного ущерба."):
        total_loss_cost = risk_step.input("number_input", f"Дополнительный ущерб за случай, {curr_symbol}", "total_loss_cost",
                                         step=250000.0)
        severe_km = risk_step.input("number_input", "Пробег на одно тяжёлое ДТП, км", "total_loss_km",
                                    MODEL["severeKm"], min_value=1, step=100000)
        risk_step.caption("Дополнительный ущерб умножаем на пробег парка и делим на пробег между тяжёлыми ДТП. "
                          "Если эти потери уже включены в ущерб, отключите отдельную оценку.")

with tco_step.section("Режим прогноза", "tco-mode"):
    calc_mode = tco_step.input("radio", "Модель расчёта", "calc_mode", required=True,
                               help="Полный TCO включает простой, ФОТ и штрафы. Прямой режим подходит, если вы хотите оценить эффект без этих допущений.")
with tco_step.section("Другие затраты проекта", "additional"):
    extra_capex = tco_step.input("number_input", f"Дополнительно на старте, {curr_symbol}", "extra_capex", step=1000.0)
    extra_opex = tco_step.input("number_input", f"Дополнительно в месяц, {curr_symbol}", "extra_opex", step=100.0)
    tco_step.caption("Только общие расходы сверх тарифов. Для сравнения с видео и без него они остаются в обоих вариантах.")
with tco_step.section("Дополнительно · Водители, диспетчеризация и штрафы", "tco-personnel"):
    emp_salary = tco_step.input("number_input", f"ФОТ на одного водителя в месяц, {curr_symbol}", "emp_salary", step=5000.0,
                                help="Уточняет расходы на персонал за дни простоя после ДТП.")
    downtime_daily_loss = tco_step.input("number_input", f"Потери за день простоя одного ТС, {curr_symbol}", "downtime_loss_per_day",
                                        step=1000.0, help="Например, недополученная маржа. Оставьте 0, если убыток уже учтён в стоимости подмены.")
    downtime_days = tco_step.input("number_input", "Средний простой после ДТП, дней", "downtime_days", MODEL["downtimeDays"], min_value=0, step=1,
                                   help="Фактическая длительность ремонта уточняет потери от простоя.")
    disp_salary = tco_step.input("number_input", f"ФОТ диспетчера в месяц, {curr_symbol}", "disp_salary", step=5000.0,
                                 help="Уточняет цену обработки ДТП и штрафов, а также возможную экономию на диспетчеризации.")
    calculated_disp_qty = max(1.0, round(total_fleet_size / 25, 1))
    disp_qty = tco_step.input("number_input", "Число диспетчеров в полных ставках", "disp_qty", calculated_disp_qty,
                              min_value=0.0, step=0.5, help="Значение по умолчанию оценивается по размеру парка. Для точности укажите фактические ставки.")
    fines_per_car_year = tco_step.input("number_input", "Штрафов на одно ТС в год", "fines_per_car_year", 12, min_value=0, step=1,
                                        help="Фактическая частота штрафов уточняет эффект базового мониторинга в режиме полного TCO.")
    fine_avg_cost = tco_step.input("number_input", f"Средняя стоимость штрафа, {curr_symbol}", "fine_avg_cost",
                                  step=100.0, help="Фактическая сумма уточняет денежную экономию от предотвращённых штрафов.")
    manager_hourly_rate, unallocated_payroll = dispatcher_budget(
        disp_salary, disp_qty, sum(cp["accidents_year"] for cp in custom_fleet_params.values()),
        fines_per_car_year * total_fleet_size,
    )
    time_manager_accident = MODEL["reviewHours"]
    time_manager_fine = 0.5

with tco_step.section("Дополнительно · Резервный парк", "tco-reserve"):
    reserve_fleet_qty = 0
    reserve_cost_per_month = 0.0
    if tco_step.input("checkbox", "Есть резервный автопарк", "use_reserve_fleet",
                      help="Уточняет базовый TCO по подменным ТС. Если резерва нет, снимите отметку."):
        reserve_fleet_qty = tco_step.input("number_input", "Количество резервных ТС", "reserve_fleet_qty", 10,
                                          min_value=1, step=1, help="Укажите только подменные ТС сверх основного состава.")
        reserve_cost_per_month = tco_step.input("number_input", f"Стоимость содержания одного резервного ТС в месяц, {curr_symbol}",
                                               "reserve_cost_per_month", step=2000.0,
                                               help="Амортизация, налоги, страхование и обслуживание уточняют базовый TCO парка.")

with tco_step.section("Дополнительно · Страховая скидка", "tco-insurance"):
    insurance_discount = tco_step.input("slider", "Скидка на КАСКО и ОСАГО, %", "insurance_discount", 0, min_value=0, max_value=40,
                                         step=5, help="Для консервативного прогноза укажите 0, если страховщик ещё не подтвердил скидку.") / 100
    insurance_start_month = tco_step.input("number_input", "Первый месяц действия скидки", "insurance_start_month", 13, min_value=1,
                                            step=1, help="Дата пролонгации уточняет денежный поток и срок окупаемости. По умолчанию — 13-й месяц.")

indirect_cost = indirect_per_incident(downtime_days, emp_salary, downtime_daily_loss, manager_hourly_rate,
                                      KZT_PER_RUB if currency_choice == KZT else 1)

fine_loss_per_car_month = (fines_per_car_year * (fine_avg_cost + (time_manager_fine * manager_hourly_rate))) / 12
total_disp_fot_before = disp_qty * disp_salary

# Базовые показатели по каждой группе ТС
group_metrics = {}
total_fuel_before = 0
total_maint_before = 0
total_insurance_before = 0
total_mileage_year = 0
total_accidents_year = 0
total_direct_accident_damage_before = 0
total_tco_accident_damage_before = 0

for name, cp in custom_fleet_params.items():
    q = cp["qty"]
    g_fuel = ((cp["mileage"] / 100 * cp["consumption"] * fuel_price) / 12) * q
    g_maint = (cp["maintenance"] / 12) * q
    g_ins = (cp["insurance_cost"] / 12) * q
    g_direct_acc = cp["accidents_year"] * cp["accident_cost"]
    g_tco_acc = cp["accidents_year"] * (cp["accident_cost"] + indirect_cost)
    
    group_metrics[name] = {
        "qty": q,
        "fuel_before": g_fuel,
        "maint_before": g_maint,
        "ins_before": g_ins,
        "direct_acc_before": g_direct_acc,
        "tco_acc_before": g_tco_acc
    }
    
    total_fuel_before += g_fuel
    total_maint_before += g_maint
    total_insurance_before += g_ins
    total_mileage_year += cp["mileage"] * q
    total_accidents_year += cp["accidents_year"]
    total_direct_accident_damage_before += g_direct_acc
    total_tco_accident_damage_before += g_tco_acc

total_fines_loss_before = fine_loss_per_car_month * total_fleet_size
total_reserve_cost_monthly_before = reserve_fleet_qty * reserve_cost_per_month
total_loss_monthly_risk = total_loss_cost * total_mileage_year / severe_km / 12

# ==========================================
# 5. Настройки модулей
# ==========================================
modules_step.caption("Оставьте список пустым, чтобы сравнить парк с видеоаналитикой и без неё. Для каждого включённого модуля проверьте стоимость и охват. Если есть данные пилота, уточните проценты экономии по соответствующим статьям.")
selected_modules = [m for m in available_modules if modules_step.input("checkbox", m, f"module_{m}")]

if not selected_modules:
    modules_step.caption("Модули не выбраны. Можно сравнить сценарий парка с видеоаналитикой и без неё.")

modules_raw = {}
savings_by_cat = dict.fromkeys(
    ("fuel", "maint", "acc_direct", "acc_tco", "fines", "disp", "insurance", "total_loss"), 0.0
)


def module_targets(module):
    modules_step.caption("Группы для оснащения *" if module in selected_modules else "Группы для оснащения в сравнении")
    prefix = MODULE_TARGET_PREFIXES[module]
    groups = []
    for name, qty in fleet_quantities.items():
        clean_name = group_label(name, short=True)
        selected = modules_step.input("checkbox", f"{clean_name} ({qty} ТС)", f"{prefix}_target_{name}",
                                      disabled=qty == 0, help="В расчёт входят затраты и эффект только по оснащённой группе.")
        if selected and qty > 0:
            groups.append(name)
    count = sum(fleet_quantities[name] for name in groups)
    modules_step.caption(f"Оснащается: **{count} из {total_fleet_size} ТС**")
    return groups, count


if "Базовый Мониторинг" in selected_modules:
    with modules_step.section("Модуль: Базовый Мониторинг", "module-monitoring"):
        capex_label = "Затраты на аудит/перевод 1 ТС" if gps_installed else "Затраты на трекер + монтаж 1 ТС"
        capex = modules_step.input("number_input", f"{capex_label} ({curr_symbol})", f"b_cap_{gps_installed}", required=True, step=500.0)
        opex = modules_step.input("number_input", f"АП на 1 ТС/мес ({curr_symbol})", "b_op", required=True, step=50.0)
        avg_fuel_eff = sum(cp["qty"] * cp["base_eff_fuel"] for cp in custom_fleet_params.values()) / max(1, total_fleet_size)
        default_fuel = round(avg_fuel_eff * (0.5 if gps_installed else 1.0), 1)
        fuel_eff = modules_step.input("slider", "Сокращение нецелевого пробега и расхода ГСМ (%)", f"eff_fuel_{gps_installed}", default_fuel, min_value=0.0, max_value=20.0, step=0.5,
                                       help="Уточняет потенциальную экономию ГСМ от сокращения нецелевых поездок.") / 100
        maint_eff = modules_step.input("slider", "Сокращение износа и ТО от исключения перепробегов (%)", f"eff_to_{gps_installed}", 3.0 if gps_installed else 5.0, min_value=0.0, max_value=15.0, step=0.5,
                                        help="Уточняет экономию на обслуживании при сокращении пробега.") / 100
        fines_eff = modules_step.input("slider", "Сокращение штрафов (%)", f"eff_fines_{gps_installed}", 20 if gps_installed else 40, min_value=0, max_value=100, step=5,
                                        help="Применяется к затратам на штрафы в режиме полного TCO.") / 100
        groups, count = module_targets("Базовый Мониторинг")
        fines_saving = fine_loss_per_car_month * count * fines_eff
        modules_raw["Базовый Мониторинг"] = {
            "capex": capex * count, "opex": opex * count, "tco": fines_saving,
            "fuel_eff": fuel_eff, "maint_eff": maint_eff, "groups": groups,
        }
        savings_by_cat["fines"] = fines_saving

video_name = "Видеоаналитика"
with modules_step.section("Модуль: Видеоаналитика", "module-video"):
    if video_name not in selected_modules:
        modules_step.caption("Параметры используются для сравнения сценариев в блоке оценки видеоаналитики.")
    acc_eff = modules_step.input("slider", "Сценарное снижение потерь от ДТП (%)", "v_eff_acc", min_value=0, max_value=100,
                                 step=1, help="Процент относится к ДТП, на которые модуль может повлиять. Подставьте оценку из своего пилота, если данных достаточно.") / 100
    unit_capex, unit_opex = video_tariff(KZT_PER_RUB if currency_choice == KZT else 1)
    groups, count = module_targets(video_name)
    video_settings = {"capex": unit_capex * count, "opex": unit_opex * count, "acc_eff": acc_eff, "groups": groups}
if video_name in selected_modules:
    modules_raw[video_name] = video_settings

if "Безопасное вождение" in selected_modules:
    with modules_step.section("Модуль: Безопасное вождение", "module-scoring"):
        capex = modules_step.input("number_input", f"Стоимость модуля на 1 ТС ({curr_symbol})", "sd_cap", required=True, step=1000.0)
        opex = modules_step.input("number_input", f"АП на 1 ТС/мес ({curr_symbol})", "sd_op", required=True, step=50.0)
        acc_eff = modules_step.input("slider", "Снижение аварийности от скоринга (%)", "sd_eff_acc", 75, min_value=0, max_value=100, step=5,
                                      help="Уточняет эффект скоринга на ДТП и остаточный риск для видеоаналитики.") / 100
        fuel_eff = modules_step.input("slider", "Снижение расхода топлива от стиля езды (%)", "sd_eff_fuel", 10.0, min_value=0.0, max_value=25.0, step=0.5,
                                       help="Позволяет учесть замеры расхода после обучения водителей.") / 100
        maint_eff = modules_step.input("slider", "Экономия на ТО от бережной езды (%)", "sd_eff_to", 15, min_value=0, max_value=40, step=5,
                                        help="Уточняет экономию на обслуживании за счёт меньшего износа.") / 100
        groups, count = module_targets("Безопасное вождение")
        modules_raw["Безопасное вождение"] = {
            "capex": capex * count, "opex": opex * count, "acc_eff": acc_eff,
            "fuel_eff": fuel_eff, "maint_eff": maint_eff, "groups": groups,
        }

if "Контроль топлива" in selected_modules:
    with modules_step.section("Модуль: Контроль топлива", "module-fuel"):
        capex = modules_step.input("number_input", f"Стоимость ДУТ на 1 ТС ({curr_symbol})", "f_cap", required=True, step=2000.0)
        opex = modules_step.input("number_input", f"АП на 1 ТС/мес ({curr_symbol})", "f_op", required=True, step=50.0)
        fuel_eff = modules_step.input("slider", "Прямая экономия ГСМ (сливы/карты) (%)", "f_eff", 10.0, min_value=0.0, max_value=100.0, step=0.5,
                                       help="Используйте фактическую долю потерь по сверкам заправок и замерам топлива.") / 100
        groups, count = module_targets("Контроль топлива")
        modules_raw["Контроль топлива"] = {
            "capex": capex * count, "opex": opex * count, "fuel_eff": fuel_eff, "groups": groups,
        }

if "Сервис аналитики и реагирования" in selected_modules:
    with modules_step.section("Сервис аналитики и реагирования", "module-service"):
        capex = modules_step.input("number_input", f"Единовременные затраты ({curr_symbol})", "s_cap", required=True, step=10000.0)
        opex = modules_step.input("number_input", f"АП на 1 ТС/мес ({curr_symbol})", "s_op", required=True, step=100.0)
        eff_disp = modules_step.input("slider", "Сокращение затрат на ФОТ диспетчеров (%)", "s_eff_disp", 60, min_value=0, max_value=100, step=5,
                                       help="Укажите ожидаемую долю реально высвобождаемых затрат. Эффект входит в полный TCO.") / 100
        disp_saving = unallocated_payroll * eff_disp
        modules_raw["Сервис аналитики и реагирования"] = {
            "capex": capex, "opex": opex * total_fleet_size, "tco": disp_saving, "groups": list(group_metrics),
        }
        savings_by_cat["disp"] = disp_saving

uncovered_modules = [name for name in selected_modules if not modules_raw[name]["groups"]]
if in_wizard:
    back, forward = main.columns(2)
    if back.button("Назад", key="wizard_back", disabled=active_step == 0, width="stretch"):
        st.session_state["wizard_step"] -= 1
        st.rerun()
    final_step = active_step == RESULT_STEP - 1
    if forward.button("Показать расчёт" if final_step else "Подтвердить и продолжить", key="wizard_next", type="primary", width="stretch"):
        if total_fleet_size == 0:
            main.error("Укажите хотя бы одно ТС на шаге «Состав парка».")
        elif final_step and uncovered_modules:
            main.error(f"Выберите хотя бы одну группу с ненулевым количеством ТС для модулей: {', '.join(uncovered_modules)}.")
        else:
            st.session_state["wizard_step"] += 1
            st.rerun()
    st.stop()

if total_fleet_size == 0:
    st.warning("В разделе «Состав парка» укажите количество хотя бы для одного типа ТС.")
    st.stop()
if uncovered_modules:
    st.warning(f"В разделе «Модули» выберите группы ТС для модулей: {', '.join(uncovered_modules)}.")
    st.stop()

modules_payload = {
    name: {"capex": raw["capex"], "opex": raw["opex"], "direct": 0.0,
           "tco": raw.get("tco", 0.0), "insurance": 0.0}
    for name, raw in modules_raw.items()
}
if extra_capex or extra_opex:
    modules_payload["Общие расходы проекта"] = dict(capex=extra_capex, opex=extra_opex, direct=0, tco=0, insurance=0)

# Каждый следующий модуль применяет процент к остатку расходов той же группы.
for group, metrics in group_metrics.items():
    for category in ("fuel", "maint"):
        remaining = metrics[f"{category}_before"]
        for name, raw in modules_raw.items():
            if group in raw["groups"]:
                saving = remaining * raw.get(f"{category}_eff", 0.0)
                remaining -= saving
                modules_payload[name]["direct"] += saving
                savings_by_cat[category] += saving

scoring_name = "Безопасное вождение"
scoring = modules_raw.get(scoring_name, {})
video_groups = video_settings["groups"]
scoring_groups = scoring.get("groups", [])

for group, metrics in group_metrics.items():
    video_eff = video_settings["acc_eff"] if video_name in selected_modules and group in video_groups else 0.0
    scoring_eff = scoring.get("acc_eff", 0.0) if group in scoring_groups else 0.0
    # Пересекающуюся часть предотвращенных ДТП делим поровну.
    overlap = video_eff * scoring_eff
    for name, efficiency in ((video_name, video_eff), (scoring_name, scoring_eff)):
        if efficiency > 0:
            factor = (efficiency - overlap / 2) * fault_ratio / 12
            direct_saving = metrics["direct_acc_before"] * factor
            indirect_saving = (metrics["tco_acc_before"] - metrics["direct_acc_before"]) * factor
            modules_payload[name]["direct"] += direct_saving
            modules_payload[name]["tco"] += indirect_saving
            savings_by_cat["acc_direct"] += direct_saving
            savings_by_cat["acc_tco"] += indirect_saving

covered_mileage = sum(custom_fleet_params[g]["mileage"] * fleet_quantities[g] for g in video_groups)
video_total_loss_at_full_efficiency = total_loss_monthly_risk * covered_mileage / total_mileage_year * fault_ratio
insurance_saving = sum(group_metrics[g]["ins_before"] for g in video_groups) * insurance_discount
if video_name in selected_modules:
    total_loss_saving = video_total_loss_at_full_efficiency * video_settings["acc_eff"]
    modules_payload[video_name]["direct"] += total_loss_saving
    modules_payload[video_name]["insurance"] = insurance_saving
    savings_by_cat["total_loss"] = total_loss_saving
    savings_by_cat["insurance"] = insurance_saving

# ==========================================
# 6. РЕНДЕРИНГ ИНТЕРФЕЙСА И РАСЧЕТ МЕТРИК
# ==========================================
CHART_COLORS = ("#166EFF", "#117F9B", "#6878C4", "#466490", "#268CC5", "#9369A6")
CHART_LOSS_COLOR = "#B53A50"
CHART_GAIN_COLOR = "#25835A"
CHART_RISK_COLOR = "#B78209"
CHART_REFERENCE_COLOR = "#738BA8"


def result_section(key, title):
    section = st.container(key=f"skai-result-{key}")
    section.subheader(title, anchor={"fleet":"losses", "priority":"groups"}.get(key, key))
    return section


def outcome_status(value):
    if value is None or value == 0:
        return None
    return "gain" if value > 0 else "loss"


def result_tile(label, value, *, note="", anchor=None, status=None, improvement=False):
    badge = make_anchor_badge(anchor, f"Методика расчёта. {label}") if anchor else ""
    note_classes = "skai-tile-note skai-gain" if improvement else "skai-tile-note"
    note_html = f'<div class="{note_classes}">{escape(note)}</div>' if note else ""
    value_classes = f"skai-tile-value skai-{status}" if status else "skai-tile-value"
    return (
        f'<div class="skai-tile"><div class="skai-tile-label">'
        f'<span class="skai-tile-name">{escape(label)}</span>{badge}</div>'
        f'<span class="{value_classes}">{escape(value)}</span>{note_html}</div>'
    )


def tile_grid(tiles):
    return f'<div class="skai-tiles" style="--skai-tile-columns: {len(tiles)}">{"".join(tiles)}</div>'


def render_tiles(section, *tiles):
    section.markdown(tile_grid(tiles), unsafe_allow_html=True)


def render_result_table(section, table, label):
    section.markdown(
        f'<div class="skai-table-scroll" tabindex="0" role="region" aria-label="{escape(label)}">'
        f'{table}</div>',
        unsafe_allow_html=True,
    )


overview = result_section("overview", "Окупится ли видеоаналитика?")
fleet_section = result_section("fleet", "Потери и состав парка")
priority_section = result_section("priority", "С каких ТС начать")
project_section = result_section("project", "Экономика всего проекта")
video_section = result_section("video", "Оценка эффекта видеоаналитики")
audit_section = result_section("audit", "Что проверить на аудите")
plan_section = result_section("pilot", "Программа пилота")
cost_section = result_section("cost", "Затраты и риск ДТП")
payback_section = result_section("payback", "Динамика окупаемости")
monthly_section = result_section("monthly", "Затраты и эффект по месяцам")
method_section = result_section("method", "Методика расчёта")

distribution_segments = []
fleet_legend = []
allocated_vehicles = 0
for color, (name, params) in zip(CHART_COLORS, custom_fleet_params.items()):
    qty = params["qty"]
    share = qty / total_fleet_size * 100
    if not qty:
        continue
    start = allocated_vehicles / total_fleet_size * 100
    allocated_vehicles += qty
    end = allocated_vehicles / total_fleet_size * 100
    distribution_segments.append(f"{color} {start:.6f}% {end:.6f}%")
    fleet_legend.append(
        f'<div class="skai-fleet-entry" role="listitem"><div class="skai-fleet-name">'
        f'<span class="skai-fleet-dot" style="--skai-dot: {color}" aria-hidden="true"></span>'
        f'{escape(group_label(name, short=True))}</div>'
        f'<div class="skai-fleet-amounts"><span>{qty} ТС</span>'
        f'<span class="skai-fleet-share">{share:.1f}% парка</span></div>'
        f'<div class="skai-tile-note">{fmt(params["mileage"] * qty)} км/год. {escape(presets[name]["risk"])}</div></div>'
    )

fleet_section.markdown(
    f'<div class="skai-fleet-overview">'
    f'<div class="skai-fleet-ring" style="--skai-fleet-segments: {", ".join(distribution_segments)}">'
    f'<div class="skai-fleet-total"><span>{total_fleet_size} ТС</span>'
    f'<span class="skai-tile-note">Весь парк<br>{fmt(total_mileage_year)} км/год</span></div></div>'
    f'<div class="skai-fleet-legend" role="list" aria-label="Состав автопарка">{"".join(fleet_legend)}</div></div>',
    unsafe_allow_html=True,
)
fleet_section.markdown("#### Риски и расходы до внедрения")
render_tiles(
    fleet_section,
    result_tile(
        "Прямой ущерб от ДТП", f"≈ {fmt(total_direct_accident_damage_before)} {curr_symbol}/год",
        note=f"{total_accidents_year:g} ДТП в год. Доля ущерба по вине водителей парка: {fault_ratio:.0%}.",
        anchor="just-accidents", status="loss" if total_direct_accident_damage_before > 0 else None,
    ),
    result_tile(
        "Содержание резерва ТС", f"≈ {fmt(total_reserve_cost_monthly_before * 12)} {curr_symbol}/год",
        note=f"Подменных ТС: {reserve_fleet_qty}.", anchor="just-reserve",
    ),
    result_tile(
        "Потери ГСМ из-за простоя и нецелевого пробега", f"≈ {fmt(total_fuel_before * 12 * fuel_loss)} {curr_symbol}/год",
        note=f"Сценарное допущение — {fuel_loss:.0%} расходов.", anchor="just-fuel",
        status="loss" if total_fuel_before > 0 else None,
    ),
    result_tile(
        "Риск тяжёлых ДТП", f"≈ {fmt(total_loss_monthly_risk * 12)} {curr_symbol}/год",
        note=f"Один случай на {fmt(severe_km)} км." if total_loss_cost else "Риск исключён из расчёта.", anchor="just-totalloss",
        status="risk" if total_loss_monthly_risk > 0 else None,
    ),
)

is_tco = calc_mode == TCO_MODE
mode_title = "полного TCO расчета" if is_tco else "прямого эффекта"

total_capex = sum(m["capex"] for m in modules_payload.values())
total_opex_monthly = sum(m["opex"] for m in modules_payload.values())
video_capex = video_settings["capex"]
video_opex = video_settings["opex"]

for metrics in modules_payload.values():
    metrics["monthly_saving"] = metrics["direct"] + (metrics["tco"] if is_tco else 0)

total_monthly_saving = sum(m["monthly_saving"] for m in modules_payload.values())
total_insurance_saving = sum(m["insurance"] for m in modules_payload.values())
months_before_discount = insurance_start_month - 1
net_before_discount = total_monthly_saving - total_opex_monthly
net_monthly_benefit = net_before_discount + total_insurance_saving


def accumulated_savings(month, regular_saving, insurance_saving):
    return regular_saving * month + insurance_saving * max(0, month - months_before_discount)


def calculate_payback(capex, net_before_insurance, insurance):
    if net_before_insurance > 0 and (
        insurance == 0 or capex <= net_before_insurance * months_before_discount
    ):
        return capex / net_before_insurance
    net_after_insurance = net_before_insurance + insurance
    if net_after_insurance <= 0:
        return math.inf
    outstanding = capex - net_before_insurance * months_before_discount
    return months_before_discount + outstanding / net_after_insurance


payback_period = calculate_payback(total_capex, net_before_discount, total_insurance_saving)

horizon = scenario.get("video_horizon", 36)
project_cost = total_capex + total_opex_monthly * horizon
project_net = accumulated_savings(horizon, total_monthly_saving, total_insurance_saving) - project_cost
roi = project_net / project_cost * 100 if project_cost > 0 else None
roi_label = f"{roi:.1f}%" if roi is not None else "Н/Д"
monthly_saving_label = (
    f"Чистая экономия с {insurance_start_month}-го месяца"
    if total_insurance_saving > 0 and months_before_discount > 0
    else "Чистая экономия в месяц"
)

payback_status = None
payback_note = ""
if math.isfinite(payback_period):
    payback_status = "gain" if payback_period <= horizon else "risk"
    if payback_period > horizon:
        payback_note = f"За пределами горизонта в {horizon} мес."
elif modules_payload:
    payback_status = "loss"

project_section.caption("Модель расчёта · " + ("Полный TCO" if is_tco else "Прямой экономический эффект"))
includes_video = video_name in modules_payload
gross = accumulated_savings(horizon, total_monthly_saving, total_insurance_saving)
if includes_video:
    investment_summary = [
        (f"Затраты за {horizon} мес.", f"{fmt(project_cost)} {curr_symbol}", None),
        (f"Валовая экономия за {horizon} мес.", f"{fmt(gross)} {curr_symbol}", None),
    ]
else:
    investment_summary = [
        ("Стартовые инвестиции", f"{fmt(total_capex)} {curr_symbol}", None),
        ("Ежемесячные расходы", f"{fmt(total_opex_monthly)} {curr_symbol}", None),
    ]
investment_tiles = [result_tile(label, value) for label, value, _ in investment_summary]
performance_tiles = (
    result_tile(
        monthly_saving_label, f"{fmt(net_monthly_benefit)} {curr_symbol}",
        note=f"До скидки: {fmt(net_before_discount)} {curr_symbol}/мес" if monthly_saving_label != "Чистая экономия в месяц" else "",
        anchor="meth-net-benefit", status=outcome_status(net_monthly_benefit),
    ),
    result_tile(
        "Срок окупаемости инвестиций",
        f"{payback_period:.1f} мес." if math.isfinite(payback_period) else "Проект не окупается",
        note=payback_note, anchor="meth-payback", status=payback_status,
    ),
    result_tile(
        f"ROI за {format_months(horizon)}", roi_label, note=f"Накопленный эффект: {fmt(project_net)} {curr_symbol}",
        status=outcome_status(roi),
    ),
)
project_section.markdown(
    f'<div class="skai-project-grids">{tile_grid(investment_tiles)}{tile_grid(performance_tiles)}</div>',
    unsafe_allow_html=True,
)
comparison_tab, threshold_tab, pilot_tab = video_section.tabs(
    ["Сравнение сценариев", "Порог окупаемости", "Результаты пилота"]
)
comparison_rows = []
pilot_rows = []

with comparison_tab:
    st.caption("Выберите группы ТС и базовое снижение потерь в разделе «Модули».")
    horizon_col, sensitivity_col = overview.columns(2)
    video_horizon = scenario_widget(
        horizon_col.number_input, "Горизонт оценки, мес.", "video_horizon", 36, min_value=1, max_value=120, step=1,
        help="Период, за который складываются экономия и затраты. Этот же период используется для расчёта порога окупаемости.",
    )
    sensitivity = scenario_widget(
        sensitivity_col.number_input, "Отклонение от базовой эффективности, п. п.", "video_sensitivity_pp", 20, min_value=0, max_value=100, step=5,
        help="П. п. — процентные пункты. При базовой эффективности 70% и отклонении 20 п. п. сценарии составят 50%, 70% и 90%. Диапазон ограничен 0–100%.",
    ) / 100
    include_hidden_losses = scenario_widget(
        st.checkbox, "Учитывать скрытые потери от ДТП", "video_include_hidden_losses", is_tco,
        help="Добавляет экономию на простое ТС, ФОТ водителей за дни простоя и разборе ДТП. Используются значения из раздела «Затраты и модель». Влияет на порог и сравнение видео. Для расчёта всего проекта выберите полный TCO.",
    )

    video_cost = video_capex + video_opex * video_horizon
    direct_at_full_efficiency = 0.0
    indirect_at_full_efficiency = 0.0
    accidents_at_full_efficiency = 0.0
    for group in video_groups:
        scoring_eff = scoring["acc_eff"] if group in scoring_groups else 0.0
        residual = (1 - scoring_eff) * fault_ratio
        metrics = group_metrics[group]
        direct_at_full_efficiency += metrics["direct_acc_before"] * residual
        indirect_at_full_efficiency += (metrics["tco_acc_before"] - metrics["direct_acc_before"]) * residual
        accidents_at_full_efficiency += custom_fleet_params[group]["accidents_year"] * residual

    regular_monthly_saving = direct_at_full_efficiency / 12 + video_total_loss_at_full_efficiency
    hidden_monthly_saving = indirect_at_full_efficiency / 12
    monthly_at_full_efficiency = regular_monthly_saving + (hidden_monthly_saving if include_hidden_losses else 0)
    base_eff = video_settings["acc_eff"]
    baseline_net = (
        accumulated_savings(video_horizon, total_monthly_saving, total_insurance_saving)
        - total_capex - total_opex_monthly * video_horizon
    )
    if video_name in selected_modules:
        # Убираем вклад видеоаналитики в модели проекта, чтобы опция не меняла базу сравнения.
        project_video_monthly = regular_monthly_saving + (hidden_monthly_saving if is_tco else 0)
        baseline_net -= accumulated_savings(
            video_horizon, project_video_monthly * base_eff, insurance_saving
        ) - video_cost

    included_indirect = indirect_at_full_efficiency if include_hidden_losses else 0
    included_severe = video_total_loss_at_full_efficiency * 12
    video_exposure = direct_at_full_efficiency + included_indirect + included_severe
    video_breakdown = (f"Прямой ущерб — {fmt(direct_at_full_efficiency)} {curr_symbol}, "
                       f"косвенный — {fmt(included_indirect)} {curr_symbol}, "
                       f"риск тяжёлых ДТП — {fmt(included_severe)} {curr_symbol}.")
    video_case = VideoCase(sum(fleet_quantities[g] for g in video_groups), video_exposure,
                           video_capex, video_opex, horizon)
    cases = scenarios(base_eff, sensitivity)
    headline(overview, video_case, cases, curr_symbol, scoring=bool(set(scoring_groups) & set(video_groups)),
             breakdown=(direct_at_full_efficiency, included_indirect, included_severe), attributed=True)
    if video_groups and video_name not in selected_modules:
        overview.info("Видеоаналитика рассматривается отдельно. Её затраты и экономия не входят в выбранный проект.")
    if not video_groups:
        st.info("Выберите хотя бы одну группу с ненулевым количеством ТС.")
    else:
        st.caption(
            f"Остальные модули и состав парка одинаковы. Для остальных модулей используется режим «{mode_title}». "
            "Если выбран скоринг, видеоаналитика влияет только на остаточный риск после скоринга."
        )
        if include_hidden_losses:
            st.caption(
                f"В базовом сценарии экономия на скрытых потерях от ДТП составляет "
                f"{fmt(hidden_monthly_saving * base_eff)} {curr_symbol}/мес."
            )
        project_column = f"Эффект проекта за {video_horizon} мес., {curr_symbol}"
        change_column = f"Вклад видеоаналитики за {video_horizon} мес., {curr_symbol}"
        comparison_rows = [{
            "Сценарий": "Без видеоаналитики",
            "Эффективность на контролируемые ДТП": "—",
            project_column: fmt(baseline_net),
            change_column: "—",
            "Окупаемость видеоаналитики": "—",
        }]
        for label, efficiency in cases:
            monthly = monthly_at_full_efficiency * efficiency
            incremental_net = accumulated_savings(video_horizon, monthly, insurance_saving) - video_cost
            video_payback = calculate_payback(video_capex, monthly - video_opex, insurance_saving)
            comparison_rows.append({
                "Сценарий": label,
                "Эффективность на контролируемые ДТП": f"{efficiency:.0%}",
                project_column: fmt(baseline_net + incremental_net),
                change_column: fmt(incremental_net),
                "Окупаемость видеоаналитики": f"{video_payback:.1f} мес." if math.isfinite(video_payback) else "Не окупается",
            })
        st.dataframe(
            pd.DataFrame(comparison_rows), hide_index=True, width="stretch",
            column_config={
                "Сценарий": st.column_config.Column(
                    help="Строка «Без видеоаналитики» служит точкой сравнения. В остальных строках меняется предполагаемая эффективность видеоаналитики.",
                ),
                "Эффективность на контролируемые ДТП": st.column_config.Column(
                    help="Доля ДТП, которую видеоаналитика может предотвратить среди аварий, на которые она способна повлиять. Если подключён скоринг, процент применяется к оставшемуся риску на ТС, где работают оба модуля.",
                ),
                project_column: st.column_config.Column(
                    help="Накопленная экономия от всех модулей в сценарии за выбранный срок за вычетом их стартовых и ежемесячных затрат.",
                ),
                change_column: st.column_config.Column(
                    help="Разница между эффектом проекта с видеоаналитикой и эффектом в строке «Без видеоаналитики». Плюс означает прирост чистого эффекта, минус — его снижение.",
                ),
                "Окупаемость видеоаналитики": st.column_config.Column(
                    help="Сколько месяцев потребуется, чтобы дополнительная экономия от видеоаналитики покрыла её стартовые вложения и абонплату. Срок может превышать горизонт оценки.",
                ),
            },
        )
        if insurance_saving > 0:
            st.caption(f"В сценариях с видеоаналитикой учтена прогнозная страховая скидка с {insurance_start_month}-го месяца.")

        with st.expander("Как рассчитан вклад видеоаналитики"):
            group_damage = sum(group_metrics[group]["direct_acc_before"] for group in video_groups)
            direct_savings = direct_at_full_efficiency * base_eff
            insurance_extra = accumulated_savings(video_horizon, 0, insurance_saving)
            base_contribution = video_case.net(base_eff) + insurance_extra
            st.write(
                f"В выбранных группах {video_case.vehicles} ТС. Прямой ущерб за год — {fmt(group_damage)} {curr_symbol}. "
                f"Доля ущерба по вине водителей — {fault_ratio:.0%}. После учёта этой доли и действующего скоринга "
                f"годовая база экономии составляет {fmt(video_exposure)} {curr_symbol}."
            )
            st.write(video_breakdown)
            st.write(
                f"При снижении на {base_eff:.0%} экономия на прямом ущербе составит {fmt(direct_savings)} {curr_symbol} "
                f"в год, на косвенном ущербе и риске тяжёлых ДТП — {fmt((included_indirect + included_severe) * base_eff)} "
                f"{curr_symbol} в год. За {video_horizon} мес. дополнительно учтено {fmt(insurance_extra)} {curr_symbol} "
                f"скидки страховщика. Чистый вклад видео — **{signed(base_contribution)} {curr_symbol}**."
            )
            st.caption("Порог учитывает выбранные статьи потерь. Скидка страховщика на него не влияет.")

with threshold_tab:
    st.caption(f"Горизонт — {video_horizon} мес. Учитываем потери оснащённых групп после применения доли вины.")
    if not video_groups:
        st.info("Выберите группы ТС для оснащения в настройках видеоаналитики.")
    elif video_cost == 0:
        st.metric("ДТП, которые нужно предотвращать в год", "0")
        st.caption("Затраты на видеоаналитику в выбранном сценарии равны нулю.")
    elif video_exposure <= 0:
        st.info("Нет базы для снижения потерь. Проверьте долю вины и суммы ущерба.")
    else:
        st.write(video_breakdown)
        needed_col, expected_col = st.columns(2)
        needed_col.metric("Порог по выбранным потерям", pct(video_case.threshold))
        expected_col.metric("Только по прямому ущербу", pct(video_case.annual_target / direct_at_full_efficiency)
                            if direct_at_full_efficiency > 0 else "Нет базы")
        if direct_at_full_efficiency > 0 and accidents_at_full_efficiency > 0:
            average_damage = direct_at_full_efficiency / accidents_at_full_efficiency
            st.caption(f"Если учитывать только прямой ущерб, для окупаемости нужно предотвращать "
                       f"{video_case.annual_target / average_damage:.2f} ДТП в год при среднем ущербе "
                       f"{fmt(average_damage)} {curr_symbol}. Базовый прогноз — "
                       f"{accidents_at_full_efficiency * base_eff:.2f} ДТП в год.")
        if video_case.threshold > 1:
            st.info("Даже полное устранение этих потерь не покроет затраты за выбранный срок.")

with pilot_tab:
    st.caption(
        "Введите данные за один период для оснащённых ТС и контрольной группы без видеоаналитики. "
        "Для сравнения подбирайте ТС с похожими маршрутами и условиями эксплуатации. "
        "Показатели пилота отображаются отдельно от финансового прогноза."
    )
    pilot_rates = {}
    for key, title, column in zip(("video", "control"), ("С видеоаналитикой", "Контрольная группа"), st.columns(2)):
        with column:
            st.markdown(f"**{title}**")
            distance = scenario_widget(
                st.number_input, "Пробег, км", f"pilot_{key}_km", 0, min_value=0, step=1000,
                help="Суммарный пробег всех ТС этой группы за период наблюдения. Нужен для сравнения групп с разным пробегом.",
            )
            accidents = scenario_widget(
                st.number_input, "Количество ДТП", f"pilot_{key}_accidents", 0, min_value=0, step=1,
                help="Число зарегистрированных ДТП всей группы за тот же период. Используйте одинаковые критерии учёта для обеих групп.",
            )
            damage = scenario_widget(
                st.number_input, f"Прямой ущерб, {curr_symbol}", f"pilot_{key}_damage", step=1000.0,
                help="Сумма прямых расходов парка по этим ДТП, например на ремонт и франшизы. Вводите сумму за период по всей группе.",
            )
            if distance > 0:
                pilot_rates[key] = normalized(distance, accidents, damage)

    with st.expander("До пилота · данные обеих групп"):
        st.caption("Используйте сопоставимый период до установки. Введите и нулевые значения, если ДТП не было.")
        for key, label, col in zip(("before", "reference"), ("Будущая группа видео", "Контроль до пилота"), st.columns(2)):
            col.write(label)
            distance = scenario_widget(col.number_input, "Пробег до, км", f"pilot_{key}_km", 0, min_value=0, step=1000)
            count = scenario_widget(col.number_input, "ДТП до", f"pilot_{key}_accidents", 0, min_value=0)
            damage = scenario_widget(col.number_input, f"Ущерб до, {curr_symbol}", f"pilot_{key}_damage", step=1000.0)
            if distance:
                pilot_rates[key] = normalized(distance, count, damage)
    pilot_changes = []
    if len(pilot_rates) == 4:
        for i, label in enumerate(("ДТП", f"Ущерб, {curr_symbol}")):
            before, after, control_before, control_after = (pilot_rates[k][i] for k in ("before", "video", "reference", "control"))
            change = (after - before) - (control_after - control_before)
            pilot_changes.append(f"{label} на 1 млн км. Пилот {before:,.2f} → {after:,.2f}, контроль "
                                 f"{control_before:,.2f} → {control_after:,.2f}. Разность изменений {change:+,.2f}.".replace(",", " "))
            st.write(pilot_changes[-1])
        st.caption("Отрицательная разность означает относительное улучшение. Это наблюдение, причинная связь не установлена.")
    if len(pilot_rates) < 4 or any(rate[0] == 0 for rate in pilot_rates.values()):
        st.warning("Недостаточно данных для вывода об устойчивом снижении. Проверьте все четыре периода и расширьте наблюдение.")
    else:
        st.caption("Сравнение описательное. Для вывода о значимости нужны разброс ущерба и анализ сопоставимости групп.")

    if "video" in pilot_rates and "control" in pilot_rates:
        for index, (indicator, formatter) in enumerate((
            ("ДТП на 1 млн км", lambda value: f"{value:.2f}"),
            (f"Прямой ущерб на 1 млн км, {curr_symbol}", fmt),
        )):
            video_rate = pilot_rates["video"][index]
            control_rate = pilot_rates["control"][index]
            pilot_rows.append({
                "Показатель": indicator,
                "С видеоаналитикой": formatter(video_rate),
                "Контрольная группа": formatter(control_rate),
                "Разница с контролем": f"{(video_rate / control_rate - 1):+.1%}" if control_rate > 0 else "Н/Д",
            })
        st.dataframe(
            pd.DataFrame(pilot_rows), hide_index=True, width="stretch",
            column_config={
                "Показатель": st.column_config.Column(
                    help="Число ДТП или сумма прямого ущерба в пересчёте на 1 млн км. Показатель равен значению за период, делённому на пробег и умноженному на 1 млн.",
                ),
                "С видеоаналитикой": st.column_config.Column(help="Показатель по оснащённым ТС на 1 млн км их пробега."),
                "Контрольная группа": st.column_config.Column(help="Показатель по сопоставимым ТС без видеоаналитики на 1 млн км их пробега."),
                "Разница с контролем": st.column_config.Column(
                    help="На сколько процентов показатель оснащённой группы выше (+) или ниже (−) контрольного. «Н/Д» означает, что показатель в контрольной группе равен нулю и процент рассчитать нельзя.",
                ),
            },
        )
        st.caption("При малом числе ДТП сравнение описывает наблюдения пилота. Для оценки устойчивости эффекта нужен дополнительный пробег.")
    else:
        st.info("Для сравнения укажите пробег больше нуля в обеих группах.")

    st.markdown("**Проверка предупреждений**")
    confirmed_col, false_col = st.columns(2)
    confirmed_alerts = scenario_widget(
        confirmed_col.number_input, "Подтверждённые предупреждения", "pilot_confirmed_alerts", 0, min_value=0, step=1,
        help="Срабатывания, при проверке которых подтвердилось событие, о котором сообщила система.",
    )
    false_alerts = scenario_widget(
        false_col.number_input, "Ложные предупреждения", "pilot_false_alerts", 0, min_value=0, step=1,
        help="Проверенные срабатывания, при которых указанного системой события не было.",
    )
    reviewed_alerts = confirmed_alerts + false_alerts
    if reviewed_alerts:
        st.metric(
            "Доля ложных среди проверенных предупреждений", f"{false_alerts / reviewed_alerts:.1%}",
            help="Число ложных срабатываний делится на сумму подтверждённых и ложных. Учитываются только проверенные предупреждения.",
        )

    with st.expander("Опережающие показатели на 1 млн км"):
        st.caption("Только подтверждённые события. Используйте сопоставимые методы регистрации и пробеги группы видео до и после. Неизвестные значения оставьте пустыми.")
        for event, label in event_types.items():
            a, b = st.columns(2)
            before = scenario_widget(a.number_input, label + " · до", f"event_{event}_before", None, min_value=0)
            after = scenario_widget(b.number_input, label + " · после", f"event_{event}_video", None, min_value=0)
            if before is not None and after is not None:
                if "before" in pilot_rates and "video" in pilot_rates:
                    start = before * 1e6 / scenario["pilot_before_km"]
                    end = after * 1e6 / scenario["pilot_video_km"]
                    line = f"{label} на 1 млн км — {start:.1f} → {end:.1f}."
                    pilot_changes.append(line)
                    st.write(line)
                else:
                    st.caption("Укажите пробеги до и после пилота.")
        st.caption("Изменения событий не переводятся в предотвращённые ДТП или денежную экономию.")

    with st.expander("Пример расчёта результатов пилота"):
        st.markdown("""
        Сравним две группы ТС за три месяца. Одна использует видеоаналитику,
        другая ездит без неё по сопоставимым маршрутам и в похожих условиях.

        | Что вводим | С видеоаналитикой | Контрольная группа |
        | --- | ---: | ---: |
        | Суммарный пробег | 100 000 км | 200 000 км |
        | Количество ДТП | 1 | 5 |
        | Прямой ущерб от ДТП | 180 000 ₽ | 720 000 ₽ |

        Калькулятор приводит обе группы к пробегу в 1 млн км. Например,
        1 ДТП ÷ 100 000 км × 1 000 000 км = 10 ДТП на 1 млн км.

        | Показатель | С видеоаналитикой | Контрольная группа | Разница |
        | --- | ---: | ---: | ---: |
        | ДТП на 1 млн км | 10 | 25 | −60% |
        | Прямой ущерб на 1 млн км | 1,8 млн ₽ | 3,6 млн ₽ | −50% |

        Знак минус означает, что у оснащённой группы меньше ДТП и ниже ущерб
        на одинаковом пробеге. Если из 100 проверенных предупреждений
        80 подтвердились, а 20 оказались ложными, доля ложных составит 20%.

        Показатели пилота отображаются отдельно от финансового прогноза.
        В примере всего шесть ДТП, поэтому наблюдаемое снижение на 60%
        стоит считать предварительным. Для более уверенной оценки нужен дополнительный пробег.
        """)

# ==========================================
# РАСЧЕТ СТОИМОСТИ РИСКА ДТП НА 100 КМ ПРОБЕГА СО ССЫЛКАМИ-ЯКОРЯМИ
# ==========================================
cost_section.markdown("#### Риск ДТП на 100 км пробега")

monthly_mileage_fleet = total_mileage_year / 12 if total_mileage_year > 0 else 1.0

base_accident_damage_annual = (total_tco_accident_damage_before if is_tco else total_direct_accident_damage_before) + total_loss_monthly_risk * 12
base_accident_damage_mode = base_accident_damage_annual / 12
saved_accident_damage_mode = savings_by_cat["acc_direct"] + savings_by_cat["total_loss"] + (savings_by_cat["acc_tco"] if is_tco else 0)

risk_per_100km_before = (base_accident_damage_mode / monthly_mileage_fleet) * 100
risk_per_100km_after = ((base_accident_damage_mode - saved_accident_damage_mode) / monthly_mileage_fleet) * 100
risk_saving_per_100km = risk_per_100km_before - risk_per_100km_after

fleet_risk_reduction_pct = (saved_accident_damage_mode / base_accident_damage_mode * 100) if base_accident_damage_mode > 0 else 0.0

render_tiles(
    cost_section,
    result_tile(
        "Стоимость риска ДТП до внедрения", f"{risk_per_100km_before:.1f} {curr_symbol} / 100 км",
        note=f"Весь парк: {fmt(base_accident_damage_annual)} {curr_symbol}/год при пробеге {fmt(total_mileage_year)} км/год.",
        anchor="meth-risk-100km", status="risk" if risk_per_100km_before > 0 else None,
    ),
    result_tile(
        "Стоимость риска ДТП со SKAI", f"{risk_per_100km_after:.1f} {curr_symbol} / 100 км",
        note=f"Снижение риска на {fleet_risk_reduction_pct:.0f}%" if fleet_risk_reduction_pct > 0 else "Риск без изменений",
        anchor="meth-risk-100km", improvement=fleet_risk_reduction_pct > 0,
    ),
    result_tile(
        "Экономия на 100 км пробега", f"{risk_saving_per_100km:+.1f} {curr_symbol} / 100 км",
        anchor="meth-risk-100km", status=outcome_status(risk_saving_per_100km),
    ),
)

# ==========================================
# ТАБЛИЦА ДЕТАЛИЗАЦИИ РАСХОДОВ СО ЗНАЧКАМИ-ЯКОРЯМИ
# ==========================================
tco_table_data = [
    ["Затраты на ГСМ (Топливо)", fmt(total_fuel_before), fmt(savings_by_cat["fuel"]), "Прямой эффект", "meth-fuel"],
    ["Затраты на ТО и расходники", fmt(total_maint_before), fmt(savings_by_cat["maint"]), "Прямой эффект", "meth-maint"],
    ["Прямой ущерб от аварий / франшизы", fmt(total_direct_accident_damage_before / 12), fmt(savings_by_cat["acc_direct"]), "Прямой эффект", "meth-acc-direct"],
    [f"Затраты на страхование (КАСКО и ОСАГО), скидка с {insurance_start_month}-го мес.", fmt(total_insurance_before), fmt(savings_by_cat["insurance"]), "Прямой эффект", "meth-insurance"],
    ["Защита от риска Тотал (тяжелых ДТП)", fmt(total_loss_monthly_risk), fmt(savings_by_cat["total_loss"]), "Прямой эффект", "meth-totalloss"],
    ["Содержание резервного автопарка", fmt(total_reserve_cost_monthly_before), fmt(0), "Косвенный (TCO)", "meth-reserve"],
    ["Простой и разбор ДТП", fmt((total_tco_accident_damage_before - total_direct_accident_damage_before) / 12), fmt(savings_by_cat["acc_tco"] if is_tco else 0), "Косвенный (TCO)", "meth-downtime"],
    ["ФОТ диспетчеров сверх разбора ДТП и штрафов", fmt(unallocated_payroll), fmt(savings_by_cat["disp"] if is_tco else 0), "Косвенный (TCO)", "meth-disp"],
    ["Администрирование и оплата штрафов бэк-офисом", fmt(total_fines_loss_before), fmt(savings_by_cat["fines"] if is_tco else 0), "Косвенный (TCO)", "meth-fines"]
]

tco_rows_html = ""
for item_name, b_cost, p_sav, f_type, anchor_id in tco_table_data:
    tco_rows_html += f"""<tr>
<td>{item_name} {make_anchor_badge(anchor_id, "Смотреть методологию и формулу")}</td>
<td class="skai-amount">{b_cost}</td>
<td class="skai-amount skai-gain">{p_sav}</td>
<td>{f_type}</td>
</tr>"""

tco_table_html = f"""<table class="skai-result-table">
<thead>
<tr>
<th>Фактор / Статья расходов</th>
<th class="skai-amount">Базовые затраты до внедрения ({curr_symbol}/мес)</th>
<th class="skai-amount">Прогноз экономии от SKAI ({curr_symbol}/мес)</th>
<th>Тип фактора</th>
</tr>
</thead>
<tbody>
{tco_rows_html}
</tbody>
</table>"""

cost_section.markdown("#### Расходы и экономия по статьям")
render_result_table(cost_section, tco_table_html, "Расходы и экономия по статьям")

# Окупаемость проекта и детализация по продуктам
# Month zero is the hardware price alone in a single-vehicle video project.
months = range(1 if includes_video else 0, horizon + 1)
col_month = "Месяц"
col_costs = f"Затраты ({curr_symbol})"
col_savings = f"Экономия ({curr_symbol})"
col_effect = f"Эффект ({curr_symbol})"

payback_rows = []
for month in months:
    cum_costs = total_capex + total_opex_monthly * month
    cum_savings = accumulated_savings(month, total_monthly_saving, total_insurance_saving)
    payback_rows.append({
        col_month: month,
        col_costs: cum_costs,
        col_savings: cum_savings,
        col_effect: cum_savings - cum_costs,
    })

df_payback = pd.DataFrame(payback_rows)
monthly_effect = df_payback[col_effect]
monthly_effect_classes = monthly_effect.map(
    lambda effect: f"skai-{outcome_status(effect)}" if effect != 0 else ""
).to_frame()
effect_scale = monthly_effect.abs().max()
monthly_format = dict.fromkeys((col_costs, col_savings, col_effect), fmt)
styled_monthly = (
    df_payback[[col_month, col_effect, col_costs, col_savings]].style
    .format(monthly_format)
    .set_td_classes(monthly_effect_classes)
    .set_table_attributes('class="skai-result-table skai-monthly-table"')
    .hide(axis="index")
)
if effect_scale > 0:
    styled_monthly.bar(
        subset=[col_effect], align="zero", props="",
        vmin=-effect_scale, vmax=effect_scale,
        color=["var(--skai-loss-fill)", "var(--skai-gain-fill)"],
    )

payback_section.markdown("#### Накопленный эффект по месяцам")
render_result_table(monthly_section, styled_monthly.to_html(), "Окупаемость проекта по месяцам")
monthly_section.caption("Затраты и экономия показаны нарастающим итогом. Середина шкалы эффекта — ноль.")

chart_rows = []
total_savings_by_module = {}
for module_name, metrics in modules_payload.items():
    for month in months:
        module_gross = accumulated_savings(month, metrics["monthly_saving"], metrics["insurance"])
        accumulated_net_effect = module_gross - metrics["capex"] - metrics["opex"] * month
        chart_rows.append({
            col_month: month,
            "Продукт": module_name,
            "Чистый финансовый эффект": accumulated_net_effect,
        })
    total_savings_by_module[module_name] = accumulated_net_effect

df_chart = pd.DataFrame(chart_rows, columns=[col_month, "Продукт", "Чистый финансовый эффект"])
chart_data = pd.concat(
    [pd.DataFrame({
        col_month: df_payback[col_month],
        "Продукт": "Проект целиком",
        "Чистый финансовый эффект": monthly_effect,
    }), df_chart],
    ignore_index=True,
)
fig_line = px.line(
    chart_data, x=col_month, y="Чистый финансовый эффект", color="Продукт", markers=len(months) == 1,
    color_discrete_sequence=("#586379", *CHART_COLORS),
)
fig_line.update_traces(line_width=3, selector={"name": "Проект целиком"})
fig_line.add_hline(
    y=0, line_dash="dash", line_color=CHART_RISK_COLOR,
    annotation_text="Точка окупаемости", annotation_position="bottom right",
)
fig_line.update_layout(
    height=425,
    margin=dict(l=10, r=10, t=10, b=15),
    yaxis_title=f"Чистый финансовый эффект ({curr_symbol})",
    hovermode="x unified",
    legend=dict(title=None, orientation="h", yanchor="top", y=-0.22),
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
)
payback_section.plotly_chart(fig_line, width="stretch")

if total_savings_by_module:
    payback_section.markdown(f"#### Чистый эффект по продуктам за {format_months(horizon)}")
    effect_column = f"Чистый эффект за {horizon} мес. ({curr_symbol})"
    effects = pd.DataFrame(total_savings_by_module.items(), columns=["Продукт", effect_column])
    effects["Результат"] = np.where(effects[effect_column] < 0, "Убыток", "Чистый эффект")
    fig_effects = px.bar(
        effects, x=effect_column, y="Продукт", color="Результат",
        color_discrete_map={"Убыток": CHART_LOSS_COLOR, "Чистый эффект": CHART_GAIN_COLOR},
    )
    fig_effects.update_layout(
        height=max(200, 55 * len(effects) + 90),
        margin=dict(l=10, r=10, t=10, b=10), showlegend=False, yaxis_title=None,
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
    )
    fig_effects.add_vline(x=0, line_color=CHART_REFERENCE_COLOR)
    payback_section.plotly_chart(fig_effects, width="stretch")

# Keep the descriptive loss inventory separate from cash flows and risk estimates.
downtime = total_accidents_year * max(0, indirect_cost - time_manager_accident * manager_hourly_rate)
loss_items = {
    "Прямой ущерб от ДТП": total_direct_accident_damage_before,
    "Дополнительный риск тяжёлых ДТП": total_loss_monthly_risk * 12,
    "Простой и оплата водителей": downtime,
    "Разбор ДТП": total_accidents_year * time_manager_accident * manager_hourly_rate,
    "Оценка потерь топлива": total_fuel_before * 12 * fuel_loss,
    "Содержание резерва": total_reserve_cost_monthly_before * 12,
    "Штрафы и обработка": total_fines_loss_before * 12,
}
loss_total = sum(loss_items.values())
largest = max(loss_items, key=loss_items.get)
fleet_section.markdown("#### Структура потерь и связанных расходов")
fleet_section.caption("Годовая оценка, включая скрытые затраты. Содержание резерва показано как расход. "
                      "Тяжёлые ДТП учтены только в части дополнительных потерь. Сократить можно лишь часть общей суммы.")
render_tiles(fleet_section,
             result_tile("За год", f"{fmt(loss_total)} {curr_symbol}"),
             result_tile("На одно ТС в год", f"{fmt(loss_total / total_fleet_size)} {curr_symbol}"),
             result_tile("Скрытые потери от ДТП", f"{fmt(total_tco_accident_damage_before - total_direct_accident_damage_before)} {curr_symbol}"))
fleet_section.dataframe([
    {"Статья": label, f"За год, {curr_symbol}": fmt(value), "Доля": value / loss_total if loss_total else 0}
    for label, value in sorted(loss_items.items(), key=lambda item: -item[1])
], column_config={"Доля": st.column_config.ProgressColumn(min_value=0., max_value=1., format="percent")},
    hide_index=True, width="stretch")
if savings_by_cat["fuel"] > total_fuel_before * fuel_loss:
    fleet_section.warning("Прогноз экономии топлива выше оценки потерь ГСМ. Сверьте расход и проценты модулей.")
equipped = {group for module in modules_raw.values() for group in module["groups"]}
equipped_count = sum(fleet_quantities[group] for group in equipped)
project_totals = [] if includes_video else [
    result_tile(f"Валовая экономия за {horizon} мес.", f"{fmt(gross)} {curr_symbol}"),
    result_tile("Совокупные затраты", f"{fmt(project_cost)} {curr_symbol}"),
]
render_tiles(project_section, *project_totals,
             result_tile("Чистый эффект на оснащённое ТС",
                         f"{signed(project_net / equipped_count)} {curr_symbol}" if equipped_count else "Н/Д",
                         note=f"В проекте {equipped_count} ТС без повторов.", status=outcome_status(project_net)))
groups_ranked = group_cases(custom_fleet_params, fault_ratio, scoring, unit_capex, unit_opex, horizon, base_eff,
                            indirect=indirect_cost if include_hidden_losses else 0, severe_per_km=total_loss_cost / severe_km)
decision, rollout_rows = priorities(priority_section, groups_ranked, video_groups, base_eff, curr_symbol, scenario_widget)
checks, sources = quality(audit_section, scenario_widget)
driver = max(savings_by_cat, key=lambda key: savings_by_cat[key] * (
    max(0, horizon - months_before_discount) if key == "insurance" else
    0 if not is_tco and key in ("disp", "fines", "acc_tco") else horizon))
effect_labels = {"fuel": "топливо", "maint": "обслуживание", "acc_direct": "прямой ущерб",
                 "acc_tco": "скрытые потери", "disp": "диспетчеризация", "fines": "штрафы",
                 "total_loss": "риск тяжёлых ДТП", "insurance": "страховая скидка"}
advice = [decision]
if loss_total:
    advice.append(f"Крупнейшая статья — «{largest}», {fmt(loss_items[largest])} {curr_symbol} в год.")
if gross > 0:
    advice.append(f"Основной источник экономии проекта — {effect_labels[driver]}. Проверьте сумму и достижимость снижения.")
if video_groups:
    advice.append(f"Изменение эффективности видео на 1 п. п. меняет эффект за {horizon} мес. "
                  f"на {fmt(video_exposure * horizon / 1200)} {curr_symbol}.")
if project_net < 0:
    advice.append(f"Проект не окупается за {horizon} мес. До покрытия затрат не хватает {fmt(-project_net)} {curr_symbol}.")
for item in advice + checks:
    audit_section.write("• " + item)
pilot_plan = pilot_program(plan_section, groups_ranked, curr_symbol, scenario_widget)
plan_section.caption("Введите наблюдения в разделе «Оценка эффекта видеоаналитики» на вкладке «Результаты пилота».")

payback_value = f"{payback_period:.1f} мес." if math.isfinite(payback_period) else "Проект не окупается"
if project_net > 0:
    report_conclusion = f"К {horizon}-му месяцу накопленная экономия превышает затраты на {fmt(project_net)} {curr_symbol}."
elif project_net < 0:
    report_conclusion = f"К {horizon}-му месяцу для покрытия затрат не хватает {fmt(-project_net)} {curr_symbol}."
else:
    report_conclusion = f"К {horizon}-му месяцу накопленная экономия равна затратам."

report_assumptions = [
    f"База по ГСМ — пробег парка, расход на 100 км и цена {fuel_price:,.2f} {curr_symbol}/л. "
    f"Доля ущерба по вине водителей парка — {fault_ratio:.0%}. Эффект безопасности зависит от охвата модулей и оставшегося предотвратимого риска.",
    "Чистая экономия — валовая экономия за вычетом ежемесячных расходов. Окупаемость наступает, когда накопленная чистая экономия покрывает стартовые вложения. "
    f"ROI за {horizon} мес. — накопленный эффект, делённый на сумму стартовых вложений и ежемесячных расходов за этот период.",
    "Оценка потерь включает прямой ущерб, простой, разбор ДТП, потери топлива, резерв и штрафы. Для тяжёлых ДТП учитывается только дополнительный риск.",
    "Риск ДТП на 100 км получен делением соответствующих затрат от ДТП на пробег парка с пересчётом на 100 км.",
]
if is_tco or (comparison_rows and include_hidden_losses):
    hidden_scope = "В полном TCO проекта" if is_tco else "В сравнении сценариев видеоаналитики"
    report_assumptions.append(
        f"{hidden_scope} скрытые потери на одно ДТП составляют {fmt(indirect_cost)} {curr_symbol}. "
        f"Учитываются {downtime_days} дн. простоя, ФОТ водителя за это время и {time_manager_accident} ч разбирательства."
    )
if total_loss_monthly_risk > 0:
    report_assumptions.append(
        f"Отдельный риск тяжёлых ДТП рассчитан из ущерба {fmt(total_loss_cost)} {curr_symbol} за случай "
        f"при среднем пробеге {fmt(severe_km)} км между такими ДТП. Экономия зависит от доли пробега ТС с видеоаналитикой."
    )

report_takeaways = [
    report_conclusion,
    f"До внедрения прогнозируемый риск ДТП для парка — {fmt(base_accident_damage_annual)} {curr_symbol}/год. "
    f"На 100 км он меняется с {risk_per_100km_before:.1f} до {risk_per_100km_after:.1f} {curr_symbol} "
    f"при суммарном пробеге {fmt(total_mileage_year)} км/год.",
]
if total_insurance_saving > 0:
    report_takeaways.append(
        f"Прогнозная скидка на страхование добавляет {fmt(total_insurance_saving)} {curr_symbol}/мес. с {insurance_start_month}-го месяца. "
        f"До начала скидки чистая экономия проекта составляет {fmt(net_before_discount)} {curr_symbol}/мес."
    )

report_snapshot = {
    "currency": curr_symbol,
    "mode": "Полный TCO" if is_tco else "Прямой экономический эффект",
    "horizon": horizon,
    "fleet_size": total_fleet_size,
    "mileage": total_mileage_year,
    "summary": [
        *investment_summary,
        (monthly_saving_label, f"{fmt(net_monthly_benefit)} {curr_symbol}", outcome_status(net_monthly_benefit)),
        ("Окупаемость", payback_value, payback_status),
        (f"ROI за {format_months(horizon)}", roi_label, outcome_status(roi)),
        ("Накопленный эффект", f"{fmt(project_net)} {curr_symbol}", outcome_status(project_net)),
    ],
    "takeaways": report_takeaways,
    "portfolio": f"Оснащение — {equipped_count} из {total_fleet_size} ТС. Оценка годовых потерь и связанных расходов — "
                 f"{fmt(loss_total)} {curr_symbol}, в том числе прямой ущерб — {fmt(total_direct_accident_damage_before)} {curr_symbol}. "
                 f"Валовая экономия проекта за период — {fmt(gross)} {curr_symbol}.",
    "threshold": (f"Видео · {video_case.vehicles} ТС · порог {pct(video_case.threshold)} · цель {fmt(video_case.annual_target)} {curr_symbol}/год"
                  if video_groups else "Группы для видеоаналитики не выбраны"),
    "direct_cases": [(label, f"{rate:.0%}", video_case.net(rate)) for label, rate in cases] if video_groups else [],
    "scope": (f"База после учёта доли вины ({fault_ratio:.0%}) и скоринга. {video_breakdown} "
              "Сценарии не гарантируют результат. Общие расходы проекта в порог видео не входят. "
              + ("Видео рассматривается отдельно от проекта. " if video_name not in selected_modules else "")
              + ("Даже всех выбранных потерь недостаточно для покрытия затрат." if video_case.threshold > 1 else "")),
    "recommendations": advice, "checks": checks, "sources": sources, "rollout": rollout_rows,
    "pilot_plan": pilot_plan, "pilot_changes": pilot_changes,
    "assumptions": report_assumptions,
    "fleet": [
        (group_label(name), cp["qty"], fmt(cp["mileage"]), f'{cp["consumption"]:g}', f'{cp["accidents_year"]:g}', fmt(cp["accident_cost"]))
        for name, cp in custom_fleet_params.items() if cp["qty"] > 0
    ],
    "modules": ([("Общие расходы проекта", "—", fmt(extra_capex + extra_opex * horizon))]
                if extra_capex or extra_opex else []) + [
        (name, sum(fleet_quantities[group] for group in raw["groups"]), fmt(raw["capex"] + raw["opex"] * horizon))
        for name, raw in modules_raw.items()
    ],
    "expenses": [tuple(row[:3]) for row in tco_table_data],
    "video_description": (
        f"Горизонт сравнения — {video_horizon} мес. Затраты за весь срок — {fmt(video_cost)} {curr_symbol}. "
        "Скрытые потери от ДТП "
        f"{'учтены' if include_hidden_losses else 'не учтены'} в сравнении."
    ),
    "video_rows": [tuple(row.values()) for row in comparison_rows],
    "pilot_rows": [tuple(row.values()) for row in pilot_rows],
    "pilot_alerts": (
        f"Проверено {reviewed_alerts} предупреждений. Ложными оказались {false_alerts} ({false_alerts / reviewed_alerts:.1%})."
        if reviewed_alerts else ""
    ),
    "monthly": [(row[col_month], row[col_costs], row[col_savings], row[col_effect]) for row in payback_rows],
}
pdf_download.download_button(
    "Скачать PDF",
    data=build_report_pdf(report_snapshot),
    file_name="SKAI-raschet-avtoparka.pdf",
    mime="application/pdf",
    key="download_report_pdf",
    icon=":material/download:",
    on_click="ignore",
    wrap=True,
)

# ==========================================
# 8. МЕТОДОЛОГИЯ И МАТЕМАТИЧЕСКИЙ АППАРАТ РАСЧЕТА
# ==========================================
with method_section.expander("Методология и математический аппарат расчетов"):
    st.markdown(r"""
    ### 1. Затраты автопарка до внедрения

    Для группы $g$ обозначим $N_g$ — число ТС, $L_g$ — годовой пробег одного ТС,
    $C_g$ — расход топлива на 100 км, $D_g$ — ожидаемое число ДТП за год по всей группе.
    Затраты ниже выражены в месяц.

    * <span id="meth-fuel"></span>**ГСМ.** $P$ — цена литра топлива.
        $$З_{ГСМ} = \sum_g \frac{N_g L_g C_g P}{100 \times 12}$$

    * <span id="meth-maint"></span>**ТО и расходники.** $M_g$ — годовые расходы на одно ТС.
        $$З_{ТО} = \sum_g \frac{N_g M_g}{12}$$

    * <span id="meth-insurance"></span>**Страхование.** $I_g$ — годовая премия на одно ТС.
        $$З_{страх} = \sum_g \frac{N_g I_g}{12}$$

    * <span id="meth-acc-direct"></span>**Прямой ущерб от ДТП.** $U_g$ — средний прямой ущерб
      на происшествие в группе. $D_g$ уже относится ко всей группе.
        $$У_{прямой} = \sum_g \frac{D_g U_g}{12}$$

    * <span id="meth-downtime"></span>**Скрытые потери от ДТП.**
      Потери на одно ДТП равны числу дней простоя, умноженному на сумму
      дневного ФОТ водителя и дневных потерь от простоя, плюс стоимость 8 часов работы бэк-офиса.
      Дневной ФОТ водителя считается из 21,7 рабочего дня в месяц. Ставка бэк-офиса равна месячному
      ФОТ диспетчера, делённому на 168 часов. Если расчётные часы превышают фонд времени,
      стоимость часа пропорционально уменьшается. Затраты на разбор ДТП и штрафов вычитаются
      из базы экономии на диспетчеризации, чтобы не учитывать одни и те же часы дважды. Месячная сумма — потери на одно ДТП, умноженные на
      годовое число ДТП по парку и делённые на 12.

    * <span id="meth-disp"></span>**Штат диспетчеров.**
      Месячный ФОТ равен числу диспетчерских ставок, умноженному на месячный ФОТ на ставку.

    * <span id="meth-fines"></span>**Штрафы.**
      Годовое число штрафов на одно ТС умножается на размер парка и на стоимость одного штрафа.
      Стоимость включает сумму платежа и 0,5 часа по ставке бэк-офиса. Итог делится на 12.

    * <span id="meth-reserve"></span>**Резервный парк.**
      Месячные расходы равны числу резервных ТС, умноженному на стоимость содержания одного ТС.
      Резерв входит в исходные расходы парка. Экономия по этой статье в модели равна нулю.

    * <span id="meth-totalloss"></span>**Отдельный риск тяжёлого ДТП («Тотал»).**
      Годовой риск равен дополнительному ущербу за случай, умноженному на годовой пробег парка
      и делённому на средний пробег между тяжёлыми ДТП. Для месячного риска результат делят на 12. Указывайте только часть ущерба сверх уже учтённой в обычных ДТП.

    ### 2. Как рассчитывается эффект модулей

    * **Режимы.** Прямой эффект учитывает экономию на ГСМ, ТО, прямом ущербе,
      страховании и отдельном риске «Тотал», если он включён. Полный TCO добавляет
      экономию на скрытых потерях от ДТП, штрафах с их обработкой и ФОТ диспетчеров.
    * **Охват.** Эффект и стоимость оснащения считаются по выбранным группам.
      Сервис аналитики и реагирования рассчитывается для всего парка.
    * <span id="meth-safety-synergy"></span>**Видеоаналитика и скоринг.**
      При объединении модель предполагает независимость эффектов. Для каждой группы
      $E_{видео,g}$ и $E_{скоринг,g}$ равны нулю для модулей, которыми группа не оснащена.
        $$E_{факт,g} = \left[1-(1-E_{видео,g})(1-E_{скоринг,g})\right] \times Доля_{вины}$$
      Эффект применяется к ущербу группы. В разбивке по продуктам пересечение делится
      между видеоаналитикой и скорингом поровну. При сравнении «с видеоаналитикой / без неё»
      дополнительный эффект видеоаналитики применяется к риску, оставшемуся после скоринга.
      Выбор скрытых потерь влияет на сравнение видео, его порог и приоритеты групп. В проекте ими управляет режим TCO.
    * **ГСМ и ТО.** Каждый следующий модуль применяет процент к расходам,
      оставшимся после предыдущего. Порядок — базовый мониторинг, безопасное вождение,
      контроль топлива. Для контроля топлива учитывается только ГСМ.
    * **Тяжёлые ДТП.** Экономия по риску «Тотал» равна месячной оценке риска, умноженной
      на долю годового пробега оснащённых видеоаналитикой ТС, её эффективность и долю ДТП
      по вине водителей парка.
    * **Страхование.** Месячная экономия равна месячной премии по ТС с видеоаналитикой,
      умноженной на заданный процент скидки. Она включается с выбранного месяца пролонгации.

    ### <span id="meth-risk-100km"></span>3. Риск ДТП на 100 км

    Месячный ущерб от ДТП с учётом выбранного риска тяжёлых ДТП делится на месячный пробег парка и умножается на 100.
    В прямом режиме используется прямой ущерб, в полном TCO к нему прибавляются скрытые
    потери от ДТП. Показатель после внедрения использует ту же величину пробега и ущерб
    за вычетом прогнозируемой экономии. Страховая скидка в эту оценку не входит. Годовой показатель по парку равен месячному ущербу × 12.

    ### 4. Окупаемость и ROI

    * <span id="meth-capex"></span>**Стартовые инвестиции (CAPEX).**
      Сумма разовых затрат на оснащаемые ТС плюс единовременные затраты на сервис аналитики,
      если он включён. Они учитываются на старте проекта и входят в накопленные затраты с первого месяца.
    * <span id="meth-opex"></span>**Ежемесячные расходы (OPEX).**
      Абонплата каждого модуля умножается на количество обслуживаемых им ТС.
    * <span id="meth-net-benefit"></span>**Чистая экономия.**
      Валовая экономия за месяц за вычетом OPEX. До начала страховой скидки
      используется регулярная экономия, с месяца её начала к ней добавляется скидка.
    * <span id="meth-payback"></span>**Срок окупаемости.**
      Момент, когда накопленная чистая экономия покрывает CAPEX. Таблица показывает
      накопленные суммы на конец каждого месяца. Эффект равен накопленной валовой экономии
      за вычетом CAPEX и накопленного OPEX.
    * **Другие затраты.** Общие стартовые и ежемесячные расходы добавляются к CAPEX и OPEX
      проекта однократно. В сравнении с видео и без него они присутствуют в обоих вариантах.
    * **ROI.** Накопленный эффект к концу выбранного периода делится
      на сумму CAPEX и OPEX за этот период и умножается на 100%. При нулевых затратах
      выводится «Н/Д».
    * **Сценарии видео.** Доля вины применяется к прямому и выбранному косвенному ущербу после скоринга и к дополнительному риску, распределённому по пробегу.
      Для числа ДТП и скрытых потерь принимается такая же доля, что предполагает одинаковую среднюю тяжесть.
      Уточните её по реестру. Чистый эффект на первом экране — доступный годовой ущерб × снижение ×
      месяцы / 12 за вычетом оборудования и абонплаты видео. Порог в процентах — затраты на видео
      за период / доступный ущерб за период × 100%.
    * **Порог для видеоаналитики.** Требуемое число предотвращённых ДТП в год равно затратам
      на видеоаналитику за выбранный период, приведённым к одному году и делённым
      на средний прямой ущерб от предотвращаемого ДТП. Средний ущерб учитывает остаточный риск
      после скоринга. Этот эквивалент по числу ДТП рассчитан для прямого ущерба. Основной процентный порог учитывает выбранные статьи потерь без страховой скидки.
    """, unsafe_allow_html=True)
    st.caption(
        f"Расчёт ведётся в номинальных суммах при постоянных ценах и эффективности по месяцам. "
        f"Для перевода валют используется фиксированный курс 1 ₽ = {KZT_PER_RUB:g} ₸. "
        "При инвестиционном решении отдельно проверьте график внедрения, инфляцию, дисконтирование, налоги и условия финансирования."
    )

with method_section.expander("Обоснование показателей эффективности и источники данных"):
    st.markdown(f"""
    ### Из чего складывается прогноз

    Значения по умолчанию — сценарные допущения. Для расчёта по конкретному парку используйте
    данные телематики, реестр ДТП и франшиз, страховые договоры и фактический ФОТ за сопоставимый период.
    Коммерческие затраты сверяйте с предложением по оснащению и абонплате.

    ### Базовый мониторинг

    * <span id="just-fuel"></span>**ГСМ.** Исходные параметры экономии зависят от типа ТС.
      По умолчанию берётся среднее, взвешенное по числу ТС во всём парке. При установленном GPS
      это среднее уменьшается вдвое. В расчёте оно применяется к ГСМ оснащённых групп.
      Фактический ориентир берите из данных о нецелевых рейсах, простоях с работающим двигателем
      и расходе топлива. Оценка потерь ГСМ в карточке парка использует редактируемое допущение (по умолчанию 12%).
    * <span id="just-maint"></span>**ТО и расходники.** Стартовое допущение экономии — 5%,
      а при установленном GPS — 3%. Проверьте долю обслуживания, которая зависит от пробега.
    * <span id="just-fines"></span>**Штрафы.** Стартовое допущение — 40%, а при установленном GPS — 20%.
      Для полного TCO учитываются платежи и время обработки. Возьмите долю штрафов,
      на которую может повлиять мониторинг, из реестра парка.
    * **Переход при установленном GPS.** По умолчанию заложено 2 500 ₽ на ТС. Сверьте сумму
      с актуальной сметой аудита, переключения оборудования и интеграции.

    ### Видеоаналитика, страхование и тяжёлые ДТП

    * **Частота ДТП.** Для примера взяты условные группы с разной частотой. Введите число ДТП из реестра
      и проверьте средний ущерб после страховых выплат. Для сравнения парков разделите число ДТП за год
      на среднее число работающих ТС за тот же период и умножьте на 100. Учитывайте разницу в пробеге.
      [Данные Банка России по ОСАГО](https://www.cbr.ru/statistics/insurance/osago/) отражают выплаты
      по договорам. По ним нельзя напрямую оценить все ДТП с расходами вашего парка.
    * <span id="just-accidents"></span>**Видеоаналитика.** В примере на долю водителей приходится {MODEL["driverFaultPct"]}%
      ущерба. Базовый сценарий предполагает снижение этих потерь на {MODEL["baseReductionPct"]}%. Для прогноза по парку выделите
      такие ДТП из общего числа и сравните данные до и после внедрения с учётом пробега и охвата.
    * <span id="just-insurance"></span>**Страхование.** Скидка выключена, при включении по умолчанию действует
      с 13-го месяца. Процент и дату пролонгации возьмите из предложения страховщика.
      Если скидка пока не согласована, консервативный сценарий — 0%.
    * <span id="just-totalloss"></span>**Тяжёлые ДТП.** При включении используется сценарный дополнительный
      ущерб 2,5 млн ₽ за случай и интервал 10 125 000 км (2,5 года при годовом пробеге 4 050 000 км). Для оценки используйте собственные убытки,
      исключив суммы, уже внесённые в прямой ущерб.

    ### Персонал, простой и резерв

    * <span id="just-downtime"></span>**Простой.** Возьмите среднее время ремонта и потери маржи
      за день или стоимость замены ТС. Если подменное ТС уже учтено в расходах на резерв,
      исключите повторный учёт его стоимости в простое.
    * <span id="just-reserve"></span>**Резерв.** Включите в фактические расходы на подменные ТС
      амортизацию, налоги, страхование и обслуживание.
    * <span id="just-disp"></span>**Сервис аналитики и реагирования.** Стартовое допущение по
      экономии ФОТ диспетчеров — 60% в полном TCO. Подтвердите, какие расходы реально сократятся.
      Отделите сокращение ставок или сверхурочных от сокращения рабочего времени,
      уже оценённого в обработке штрафов и разборе ДТП.

    ### Безопасное вождение и контроль топлива

    * **Безопасное вождение.** Стартовые допущения — 75% на контролируемые ДТП,
      10% на топливо и 15% на ТО. Подстройте их по наблюдениям за тем же типом ТС, маршрутом
      и пробегом. При видеоаналитике и скоринге итог учитывает их пересечение.
    * **Контроль топлива.** Стартовое допущение — 10% на ГСМ. Оцените предотвратимые потери
      по сверке фактических заправок, показаний датчиков и транзакций топливных карт.

    ### Как использовать данные пилота

    Сравнивайте сопоставимые оснащённые и контрольные группы за одинаковый период. Частота ДТП
    и прямой ущерб приводятся к 1 млн км по фактическому пробегу. Доля ложных предупреждений
    считается среди проверенных срабатываний. Результаты пилота показаны отдельно от прогноза.
    По ним можно вручную уточнить допущения.

    Для подтверждения ориентиров в клиентском отчёте приложите источник, период,
    размер выборки, пробег, типы ТС, критерии учитываемых ДТП и способ сравнения.
    """, unsafe_allow_html=True)
