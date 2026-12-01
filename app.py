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
from report_pdf import build_report_pdf

# Настройка страницы в строгом B2B стиле
st.set_page_config(page_title="Платформа SKAI: Калькулятор TCO и ROI", layout="wide")

# ==========================================
# ФИРМЕННЫЙ SVG ЛОГОТИП SKAI И НАСТРОЙКА ST.LOGO
# ==========================================
SKAI_LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 570 190" width="100%" height="100%">
<rect width="570" height="190" rx="28" fill="#166EFF"/>
<g transform="translate(53.15, 41.65)" fill="#FFFFFF">
<path d="M5.97,6.91H0.02v-6.9h6.96v6.9H5.97L5.97,6.91z M54.66,68.26h-5.95v-6.9h6.96v6.9H54.66L54.66,68.26z M30.32,68.26h-5.95
v-6.9h6.96v6.9H30.32L30.32,68.26z M5.97,68.26H0.02v-6.9h6.96v6.9H5.97L5.97,68.26z M30.31,47.81h-5.95v-6.9h6.96v6.9H30.31
L30.31,47.81z M5.97,47.81H0.02v-6.9h6.96v6.9H5.97L5.97,47.81z M54.66,47.81h-5.95v-6.9h6.96v6.9H54.66L54.66,47.81z M78.99,47.81
h-5.95v-6.9H80v6.9H78.99L78.99,47.81z M30.31,27.35h-5.95v-6.9h6.96v6.9H30.31L30.31,27.35z M5.97,27.36H0.02v-6.9h6.96v6.9H5.97
L5.97,27.36z M54.65,27.36H48.7v-6.9h6.96v6.9H54.65L54.65,27.36z M78.99,27.36h-5.95v-6.9H80v6.9H78.99L78.99,27.36z M30.31,6.9
h-5.95V0h6.96v6.9H30.31L30.31,6.9z M54.65,6.91H48.7v-6.9h6.96v6.9H54.65L54.65,6.91z M78.99,6.91h-5.95v-6.9H80v6.9H78.99
L78.99,6.91z M103.33,6.91h-5.95v-6.9h6.96v6.9H103.33L103.33,6.91z M103.33,27.36h-5.95v-6.9h6.96v6.9H103.33L103.33,27.36z"/>
<path d="M154.12,70.15c0.08,0.58,0.22,1.18,0.4,1.77c1.45,4.8,5.92,8,11.34,9.85c5.79,1.98,12.57,2.42,18.1,1.64
c1.44-0.2,2.83-0.5,4.08-0.88c2.25-0.67,4.59-1.63,6.5-2.97c1.73-1.22,3.12-2.77,3.71-4.73c1.64-5.38-1.13-8.69-5.27-10.79
c-4.94-2.5-11.77-3.56-16.59-4.23c-11.61-1.64-20.08-4.5-25.6-8.73c-5.94-4.54-8.54-10.52-8.03-18.05
c0.51-7.47,4.15-13.45,10.34-17.54c5.89-3.89,14.11-6,24.08-5.95c9.85,0.05,17.84,2.63,23.53,7.02c6.1,4.7,9.58,11.41,9.97,19.28
l0.14,2.93h-15.09v-2.8c0-4.01-1.88-6.86-4.64-8.8c-3.92-2.76-9.57-3.86-14.52-3.86c-6.11,0-11.03,1.07-14.41,3.03
c-2.98,1.72-4.73,4.17-4.95,7.17l-0.01,0.32c-0.1,1.94-0.47,9.06,21.5,11.89c15.04,1.9,23.88,5.83,28.95,10.57
c5.43,5.07,6.65,10.94,6.49,16.4c-0.19,6.12-3.85,13.14-11.4,18.08c-5.82,3.81-14,6.42-24.68,6.42c-9.03,0-19.55-1.97-27.38-7.12
c-6.38-4.2-10.98-10.44-11.65-19.32l-0.23-3.01h15L154.12,70.15L154.12,70.15z M0,85.76c45.1,17.53,69.53-5.53,93.13-27.8
c3.73-3.52,7.44-7.03,11.21-10.38v19.02l-1.63,1.54C76.49,92.88,49.37,118.47,0,100.9V85.76L0,85.76z M460.89,96.58h-11.46V10.11
h14.27v86.46H460.89L460.89,96.58z M396.87,64.19l-15.35-33.7l-15.35,33.7H396.87L396.87,64.19z M337.33,92.59L376,10.12h10.62
c13.55,28.8,27.05,57.63,40.55,86.45h-15.35l-8.96-19.69h-43.18l-8.86,19.69h-15.37L337.33,92.59L337.33,92.59z M266.45,58.48
l-14.09,14.74v23.45h-14.38V10.12h14.38v43.77l41.8-43.77h18.89l-36.8,38.28l40.13,48.17h-18.3L266.45,58.48L266.45,58.48z"/>
</g>
</svg>"""

logo_b64 = base64.b64encode(SKAI_LOGO_SVG.encode("utf-8")).decode("utf-8")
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
    background: light-dark(#FFFFFF, #111A2A) !important;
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
    background: #155AD5 !important;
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
    --skai-panel: light-dark(#F2F6FD, #17263D);
    --skai-tile: light-dark(#FFFFFF, #1C2E48);
    --skai-accent-soft: light-dark(#E4EFFF, #223A60);
    --skai-accent: light-dark(#155AD5, #9EC0FF);
    --skai-muted: light-dark(#4A607C, #B0C0D9);
    --skai-rule: light-dark(#DAE6F7, #304766);
    --skai-loss: light-dark(#A52C3D, #F7A5B0);
    --skai-gain: light-dark(#126B40, #87DDB0);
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
.skai-monthly-table th:last-child {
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
.skai-monthly-table td:last-child {
    position: relative;
}
.skai-monthly-table td:last-child::after {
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
[data-testid="stMainBlockContainer"]:has(.st-key-skai-wizard, .st-key-skai-result-project) h1 {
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
    background: #155AD5;
    border-color: #155AD5;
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
    background: light-dark(#F1F5FD, #252D3C);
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

# ==========================================
# СПОСОБ 2: JS-ПЕРЕХВАТЧИК НАВИГАЦИИ (STREAMLIT CLOUD)
# ==========================================
components.html("""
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
                            highlightBlock.scrollIntoView({ behavior: 'smooth', block: 'center' });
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
""", height=0, width=0)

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
presets = {
    "Магистральный тягач (Фура)": {
        "fleet_size": 50, "mileage": 120000, "consumption": 32.0, "maintenance": 60000,
        "accidents_year": 8.0, "accident_cost": 1550000, "insurance_cost": 95000,
        "video_capex": 120000, "video_opex": 2000, "video_eff": 80,
        "base_capex": 15000, "base_opex": 400, "base_eff_fuel": 6.0, "base_eff_to": 5.0, "base_eff_fines": 40,
        "safe_capex": 10000, "safe_opex": 500, "safe_eff_fuel": 10.0, "safe_eff_to": 15, "safe_eff_acc": 75,
        "fuel_capex": 25000, "fuel_opex": 600, "fuel_eff": 10
    },
    "Самосвал / Тяжелая спецтехника": {
        "fleet_size": 30, "mileage": 45000, "consumption": 45.0, "maintenance": 90000,
        "accidents_year": 6.0, "accident_cost": 1200000, "insurance_cost": 85000,
        "video_capex": 130000, "video_opex": 2000, "video_eff": 80,
        "base_capex": 15000, "base_opex": 400, "base_eff_fuel": 9.0, "base_eff_to": 6.0, "base_eff_fines": 30,
        "safe_capex": 10000, "safe_opex": 500, "safe_eff_fuel": 10.0, "safe_eff_to": 20, "safe_eff_acc": 75,
        "fuel_capex": 30000, "fuel_opex": 600, "fuel_eff": 12
    },
    "Легкий коммерческий транспорт / Корпоративные авто": {
        "fleet_size": 40, "mileage": 60000, "consumption": 13.0, "maintenance": 35000,
        "accidents_year": 7.0, "accident_cost": 650000, "insurance_cost": 45000,
        "video_capex": 110000, "video_opex": 1800, "video_eff": 80,
        "base_capex": 12000, "base_opex": 350, "base_eff_fuel": 13.0, "base_eff_to": 8.0, "base_eff_fines": 60,
        "safe_capex": 8000, "safe_opex": 400, "safe_eff_fuel": 10.0, "safe_eff_to": 12, "safe_eff_acc": 75,
        "fuel_capex": 20000, "fuel_opex": 500, "fuel_eff": 8
    }
}

default_qtys = {
    "Магистральный тягач (Фура)": 30,
    "Самосвал / Тяжелая спецтехника": 10,
    "Легкий коммерческий транспорт / Корпоративные авто": 15
}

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

money_defaults = {
    "fuel_price": 65, "emp_salary": 100000, "downtime_loss_per_day": 0,
    "disp_salary": 80000, "fine_avg_cost": 500, "reserve_cost_per_month": 25000,
    "total_loss_cost": 2500000, "b_cap_False": 15000, "b_cap_True": 2500,
    "b_op": 400, "s_cap": 40000, "s_op": 900, "v_cap": 120000, "v_op": 2000,
    "sd_cap": 10000, "sd_op": 500, "f_cap": 25000, "f_op": 600,
    "pilot_video_damage": 0, "pilot_control_damage": 0,
}
numeric_settings = {
    "reserve_fleet_qty": (int, 1, None), "total_loss_freq_years": (float, 0.1, None),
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
boolean_defaults = {
    "use_reserve_fleet": True,
    "include_total_loss": True,
    "video_include_hidden_losses": False,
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
    numeric_settings[f"qty_input_{name}"] = (int, 0, None)
    numeric_settings[f"mil_{name}"] = (int, 1000, None)
    numeric_settings[f"cons_{name}"] = (float, 1, None)
    numeric_settings[f"acc_{name}"] = (float, 0, None)
    for prefix in MODULE_TARGET_PREFIXES.values():
        boolean_defaults[f"{prefix}_target_{name}"] = prefix in ("b", "sd") or "Легк" not in name

choice_settings = {"currency": (RUB, KZT), "has_gps_status": GPS_OPTIONS, "calc_mode": (DIRECT_MODE, TCO_MODE)}
scenario = st.session_state.setdefault("scenario", {})


def parse_config(payload):
    if not isinstance(payload, dict):
        raise ValueError("ожидается объект JSON")
    if payload.get("version") == "1.5":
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

    validated = {}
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
    return validated


def remember_widget(setting, widget_key, rate):
    value = st.session_state[widget_key]
    st.session_state["scenario"][setting] = value / rate if setting in money_defaults else value


def scenario_widget(render, label, setting, default=None, **options):
    widget_key = f"scenario_widget_{setting}"
    rate = KZT_PER_RUB if scenario.get("currency") == KZT else 1
    if setting in money_defaults:
        default = money_defaults[setting]
        options.setdefault("min_value", 0.0)
        options.setdefault("format", "%.2f")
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


def fmt(val):
    return f"{val:,.0f}".replace(",", " ")


WIZARD_STEPS = (
    ("Состав парка", "Укажите валюту и количество машин. Для отсутствующей категории оставьте 0."),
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


st.sidebar.header("Сценарий")
with st.sidebar.expander("Сохранение и загрузка параметров", expanded=False):
    uploaded_config = st.file_uploader("Загрузить файл конфигурации (.json)", type=["json"], key="fleet_config_uploader")
    if uploaded_config is None:
        st.session_state.pop("last_loaded_config", None)
    else:
        file_bytes = uploaded_config.getvalue()
        if st.session_state.get("last_loaded_config") != file_bytes:
            try:
                loaded = parse_config(json.loads(file_bytes.decode("utf-8")))
            except (ValueError, TypeError, AttributeError, OverflowError) as exc:
                st.error(f"Ошибка чтения файла: {exc}")
            else:
                scenario.clear()
                scenario.update(loaded)
                st.session_state["last_loaded_config"] = file_bytes
                if not st.session_state["direct_calculator"] and st.session_state["wizard_step"] < RESULT_STEP:
                    st.session_state["wizard_step"] = 0
                    st.success("Сценарий загружен. Проверьте данные в мастере.")
                else:
                    st.success("Сценарий загружен. Проверьте параметры в боковой панели.")
    export_payload = {"version": "1.5", "money_currency": "RUB", "settings": scenario.copy()}
    st.download_button(
        label="Скачать сценарий (.json)",
        data=json.dumps(export_payload, ensure_ascii=False, indent=2, allow_nan=False),
        file_name="skai_fleet_parameters.json",
        mime="application/json",
        width="stretch",
    )

active_step = st.session_state["wizard_step"]
direct_calculator = st.session_state["direct_calculator"]
in_wizard = not direct_calculator and active_step < RESULT_STEP
main = st.container(key="skai-wizard") if in_wizard else st
main.title("Платформа SKAI: Калькулятор TCO и ROI")
if not in_wizard:
    input_step = st.sidebar.selectbox(
        "Раздел настроек", range(RESULT_STEP), format_func=lambda index: WIZARD_STEPS[index][0],
        key="calculator_section",
    )
    input_container = st.sidebar
    st.caption("Меняйте параметры в боковой панели. Результаты пересчитываются автоматически.")
    if st.button("Пройти мастер" if direct_calculator else "Пройти мастер заново",
                 key="wizard_resume" if direct_calculator else "wizard_edit"):
        st.session_state["direct_calculator"] = False
        st.session_state["wizard_step"] = 0
        st.rerun()
else:
    input_step = active_step
    input_container = main

fleet_step, operations_step, risk_step, tco_step, modules_step = (
    WizardStep(input_container if index == input_step else None) for index in range(RESULT_STEP)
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
fleet_quantities = {}
custom_fleet_params = {}
with fleet_step.section("Количество ТС по категориям", "fleet-count"):
    for group_index, (name, preset) in enumerate(presets.items()):
        qty = fleet_step.input("number_input", f"{name}, шт.", f"qty_input_{name}", default_qtys[name],
                               required=True, min_value=0, step=1,
                               help="Количество рабочих ТС в категории определяет объём затрат и стоимость оснащения. Подменные ТС учитываются отдельно.")
        fleet_quantities[name] = qty
        clean_name = name.split(" (")[0]
        default_accidents = round(preset["accidents_year"] * qty / preset["fleet_size"], 1)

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
                                        required=True, disabled=qty == 0, min_value=0.0, step=0.5,
                                        help="Укажите годовое число ДТП для всей группы. Если за период ДТП не было, введите 0.")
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
    driver_fault_slider = risk_step.input("slider", "Доля ДТП по вине водителей компании, %", "driver_fault_pct", 70,
                                          min_value=0, max_value=100, step=5,
                                          help="Данные разбора ДТП уточняют долю аварий, на которую может повлиять видеоаналитика. Значение по умолчанию — 70%.")
    fault_ratio = driver_fault_slider / 100
    total_loss_cost = 0.0
    total_loss_freq_years = scenario.get("total_loss_freq_years", 2.5)
    if risk_step.input("checkbox", "Учитывать отдельный риск тяжёлых ДТП", "include_total_loss",
                       help="Включайте, если у вас есть оценка редких крупных убытков. Укажите только ущерб сверх уже учтённого в обычных ДТП."):
        total_loss_cost = risk_step.input("number_input", f"Средний дополнительный ущерб, {curr_symbol}", "total_loss_cost",
                                         step=250000.0, help="Сумма редкого убытка уточняет ожидаемую стоимость риска для всего парка.")
        total_loss_freq_years = risk_step.input("number_input", "Средний интервал между тяжёлыми ДТП, лет", "total_loss_freq_years",
                                               2.5, min_value=0.1, step=0.5,
                                               help="Помогает перевести редкий убыток в среднемесячную оценку риска.")

with tco_step.section("Режим прогноза", "tco-mode"):
    calc_mode = tco_step.input("radio", "Модель расчёта", "calc_mode", required=True,
                               help="Полный TCO включает простой, ФОТ и штрафы. Прямой режим подходит, если вы хотите оценить эффект без этих допущений.")
with tco_step.section("Дополнительно · Водители, диспетчеризация и штрафы", "tco-personnel"):
    emp_salary = tco_step.input("number_input", f"ФОТ на одного водителя в месяц, {curr_symbol}", "emp_salary", step=5000.0,
                                help="Уточняет расходы на персонал за дни простоя после ДТП.")
    downtime_daily_loss = tco_step.input("number_input", f"Потери за день простоя одного ТС, {curr_symbol}", "downtime_loss_per_day",
                                        step=1000.0, help="Например, недополученная маржа. Оставьте 0, если убыток уже учтён в стоимости подмены.")
    downtime_days = tco_step.input("number_input", "Средний простой после ДТП, дней", "downtime_days", 14, min_value=0, step=1,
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
    manager_hourly_rate = disp_salary / 168
    time_manager_accident = 8
    time_manager_fine = 0.5

with tco_step.section("Дополнительно · Резервный парк", "tco-reserve"):
    reserve_fleet_qty = 0
    reserve_cost_per_month = 0.0
    if tco_step.input("checkbox", "Есть резервный автопарк", "use_reserve_fleet",
                      help="Уточняет базовый TCO по подменным машинам. Если резерва нет, снимите отметку."):
        reserve_fleet_qty = tco_step.input("number_input", "Количество резервных ТС", "reserve_fleet_qty", 10,
                                          min_value=1, step=1, help="Укажите только подменные машины сверх основного состава.")
        reserve_cost_per_month = tco_step.input("number_input", f"Стоимость содержания одного резервного ТС в месяц, {curr_symbol}",
                                               "reserve_cost_per_month", step=2000.0,
                                               help="Амортизация, налоги, страхование и обслуживание уточняют базовый TCO парка.")

with tco_step.section("Дополнительно · Страховая скидка", "tco-insurance"):
    insurance_discount = tco_step.input("slider", "Скидка на КАСКО и ОСАГО, %", "insurance_discount", 20, min_value=0, max_value=40,
                                         step=5, help="Для консервативного прогноза укажите 0, если страховщик ещё не подтвердил скидку.") / 100
    insurance_start_month = tco_step.input("number_input", "Первый месяц действия скидки", "insurance_start_month", 13, min_value=1,
                                            step=1, help="Дата пролонгации уточняет денежный поток и срок окупаемости. По умолчанию — 13-й месяц.")

employee_daily_cost = emp_salary / 21.7

def get_total_accident_cost(direct_cost):
    downtime_loss = downtime_days * (employee_daily_cost + downtime_daily_loss)
    management_loss = time_manager_accident * manager_hourly_rate
    return direct_cost + downtime_loss + management_loss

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
    g_tco_acc = cp["accidents_year"] * get_total_accident_cost(cp["accident_cost"])
    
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
total_loss_monthly_risk = total_loss_cost / (total_loss_freq_years * 12)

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
        clean_name = name.split(" (")[0]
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
    capex = modules_step.input("number_input", f"Оборудование на 1 ТС ({curr_symbol})", "v_cap", required=video_name in selected_modules, step=5000.0)
    opex = modules_step.input("number_input", f"АП на 1 ТС/мес ({curr_symbol})", "v_op", required=video_name in selected_modules, step=100.0)
    acc_eff = modules_step.input("slider", "Снижение аварийности со SKAI (%)", "v_eff_acc", 80, min_value=0, max_value=100,
                                 step=5, help="Процент относится к ДТП, на которые модуль может повлиять. Подставьте оценку из своего пилота, если данных достаточно.") / 100
    groups, count = module_targets(video_name)
    video_settings = {"capex": capex * count, "opex": opex * count, "acc_eff": acc_eff, "groups": groups}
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
        disp_saving = total_disp_fot_before * eff_disp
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
CHART_COLORS = ("#155AD5", "#117F9B", "#6878C4", "#466490", "#268CC5")
CHART_LOSS_COLOR = "#B53A50"
CHART_GAIN_COLOR = "#25835A"
CHART_RISK_COLOR = "#B78209"
CHART_REFERENCE_COLOR = "#738BA8"


def result_section(key, title):
    section = st.container(key=f"skai-result-{key}")
    section.subheader(title)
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


project_section = result_section("project", "Экономические показатели проекта")
fleet_section = result_section("fleet", "Состав парка и базовые риски")
video_section = result_section("video", "Оценка эффекта видеоаналитики")
cost_section = result_section("cost", "Затраты и риск ДТП")
payback_section = result_section("payback", "Динамика окупаемости")
monthly_section = result_section("monthly", "Затраты и эффект по месяцам")
method_section = result_section("method", "Методика расчёта")

distribution_segments = []
fleet_legend = []
allocated_vehicles = 0
risk_profiles = {
    "Магистральный тягач (Фура)": "Трассовые ДТП (сон/дистанция), непроизводительный ХХ на стоянках",
    "Самосвал / Тяжелая спецтехника": "Холостой ход на погрузке, маневрирование в ограниченном пространстве",
    "Легкий коммерческий транспорт / Корпоративные авто": "Плотный городской трафик, превышение скорости, отвлечение на телефон",
}

for color, (name, params) in zip(CHART_COLORS, custom_fleet_params.items()):
    qty = params["qty"]
    share = qty / total_fleet_size * 100
    if qty > 0:
        start = allocated_vehicles / total_fleet_size * 100
        allocated_vehicles += qty
        end = allocated_vehicles / total_fleet_size * 100
        distribution_segments.append(f"{color} {start:.6f}% {end:.6f}%")
    fleet_legend.append(
        f'<div class="skai-fleet-entry" role="listitem"><div class="skai-fleet-name">'
        f'<span class="skai-fleet-dot" style="--skai-dot: {color}" aria-hidden="true"></span>'
        f'{escape(name.split(" (")[0])}</div>'
        f'<div class="skai-fleet-amounts"><span>{qty} ТС</span>'
        f'<span class="skai-fleet-share">{share:.1f}% парка</span></div>'
        f'<div class="skai-tile-note">{fmt(params["mileage"] * qty)} км/год. {escape(risk_profiles[name])}</div></div>'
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
        note=f"{total_accidents_year:.1f} ДТП в год. Доля ДТП по вине водителей парка: {fault_ratio:.0%}.",
        anchor="just-accidents", status="loss" if total_direct_accident_damage_before > 0 else None,
    ),
    result_tile(
        "Содержание резерва ТС", f"≈ {fmt(total_reserve_cost_monthly_before * 12)} {curr_symbol}/год",
        note=f"Подменных ТС: {reserve_fleet_qty}.", anchor="just-reserve",
    ),
    result_tile(
        "Потери ГСМ из-за простоя и нецелевого пробега", f"≈ {fmt(total_fuel_before * 12 * 0.12)} {curr_symbol}/год",
        note="Оценка по допущению о доле потерь 12%.", anchor="just-fuel",
        status="loss" if total_fuel_before > 0 else None,
    ),
    result_tile(
        "Риск тяжёлых ДТП", f"≈ {fmt(total_loss_monthly_risk * 12)} {curr_symbol}/год",
        note=f"Из расчёта одного тяжёлого ДТП за {total_loss_freq_years:g} г.", anchor="just-totalloss",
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

horizon = 36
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
video_cost_label = "Из них на видеоаналитику" if video_name in selected_modules else "Видеоаналитика в отдельном сценарии"
investment_tiles = (
    result_tile(
        "Капитальные вложения (Стартовые инвестиции)", f"{fmt(total_capex)} {curr_symbol}", anchor="meth-capex",
        note=f"{video_cost_label}: {fmt(video_capex)} {curr_symbol}" if video_groups else "",
    ),
    result_tile(
        "Операционные расходы в месяц", f"{fmt(total_opex_monthly)} {curr_symbol}", anchor="meth-opex",
        note=f"{video_cost_label}: {fmt(video_opex)} {curr_symbol}/мес" if video_groups else "",
    ),
)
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
        f"ROI за {horizon} месяцев", roi_label, note=f"Накопленный эффект: {fmt(project_net)} {curr_symbol}",
        status=outcome_status(roi),
    ),
)
project_section.markdown(
    f'<div class="skai-project-grids">{tile_grid(investment_tiles)}{tile_grid(performance_tiles)}</div>',
    unsafe_allow_html=True,
)
pdf_download = project_section.empty()

comparison_tab, threshold_tab, pilot_tab = video_section.tabs(
    ["Сравнение сценариев", "Порог окупаемости", "Результаты пилота"]
)
comparison_rows = []
pilot_rows = []

with comparison_tab:
    st.caption("Выберите группы ТС, стоимость и базовую эффективность в разделе «Модули».")
    horizon_col, sensitivity_col = st.columns(2, gap="medium")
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
        help="Добавляет экономию на простое ТС, ФОТ водителей за дни простоя и разборе ДТП. Используются значения из раздела «Затраты и модель». Опция влияет на сравнение сценариев видеоаналитики.",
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
        cases = (
            ("Консервативный", max(0.0, base_eff - sensitivity)),
            ("Базовый", base_eff),
            ("Оптимистичный", min(1.0, base_eff + sensitivity)),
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

    with st.expander("Пример расчёта эффекта видеоаналитики"):
        st.markdown("""
        Допустим, видеоаналитикой оснащают 40 ТС. Для этих машин ожидается 6,8 ДТП в год
        с прямым ущербом 9,84 млн ₽. Рассмотрим только прямой ущерб, без страховой скидки,
        простоев, отдельного риска тяжёлых ДТП и эффекта скоринга.

        1. Модуль может повлиять на 70% ДТП и предотвращает 80% из них. Ожидаемое снижение
           по оснащённым ТС — 70% × 80% = 56%, или примерно 3,8 ДТП в год.
        2. Экономия на ущербе составляет 9,84 млн ₽ × 56% ÷ 12 = 459 200 ₽ в месяц.
           После абонплаты 80 000 ₽ остаётся 379 200 ₽ в месяц.
        3. При стартовых вложениях 4,8 млн ₽ окупаемость составляет
           4 800 000 ₽ ÷ 379 200 ₽ ≈ 12,7 месяца.
        4. За 36 месяцев чистый вклад видеоаналитики составляет
           379 200 ₽ × 36 − 4 800 000 ₽ = 8 851 200 ₽.

        Если остальные модули дают 10 млн ₽ чистого эффекта за тот же срок,
        в столбце «Эффект проекта» будет 18 851 200 ₽, а в столбце
        «Вклад видеоаналитики» — 8 851 200 ₽.

        При базовой эффективности 80% и отклонении на 20 процентных пунктов
        меняется только прогноз эффективности видеоаналитики.

        | Сценарий | Эффективность на контролируемых ДТП | Окупаемость | Чистый вклад за 36 мес. |
        | --- | ---: | ---: | ---: |
        | Консервативный | 60% | 18,2 мес. | 4,72 млн ₽ |
        | Базовый | 80% | 12,7 мес. | 8,85 млн ₽ |
        | Оптимистичный | 100% | 9,7 мес. | 12,98 млн ₽ |

        #### Что меняется при учёте скрытых потерь

        Включите «Учитывать скрытые потери от ДТП» и проверьте параметры
        в разделе «Затраты и модель». На одно ДТП приходится стоимость простоя ТС,
        ФОТ водителя за дни простоя и время бэк-офиса на разбор происшествия.

        Допустим, эти затраты составляют 120 000 ₽ на ДТП. При том же прогнозе
        в 6,8 × 56% = 3,808 предотвращённого ДТП в год добавится
        3,808 × 120 000 ₽ ÷ 12 = 38 080 ₽ экономии в месяц.
        Чистая экономия после абонплаты вырастет с 379 200 ₽ до 417 280 ₽/мес.,
        окупаемость сократится с 12,7 до 11,5 месяца,
        а чистый вклад за 36 месяцев вырастет до 10 222 080 ₽.

        Вклад видеоаналитики в таблице меняется, а строка «Без видеоаналитики»
        остаётся той же. Вкладка «Порог окупаемости» использует только прямой ущерб.
        В этом примере порог — около 1,8 предотвращённого ДТП в год
        при среднем прямом ущербе около 1,45 млн ₽ за ДТП. Базовый прогноз — 3,8 ДТП в год.
        """)

with threshold_tab:
    st.caption(
        f"Горизонт оценки из раздела «Сравнение сценариев» — {video_horizon} мес. "
        "Порог рассчитан по прямому ущербу от ДТП, без скидки на страхование, простоев и риска «Тотал»."
    )
    if not video_groups:
        st.info("Выберите группы ТС для оснащения в настройках видеоаналитики.")
    elif video_cost == 0:
        st.metric("ДТП, которые нужно предотвращать в год", "0")
        st.caption("Затраты на видеоаналитику в выбранном сценарии равны нулю.")
    elif direct_at_full_efficiency <= 0 or accidents_at_full_efficiency <= 0:
        st.info("Для порога нужен положительный прямой ущерб по ДТП, на которые видеоаналитика ещё может повлиять.")
    else:
        average_damage = direct_at_full_efficiency / accidents_at_full_efficiency
        required_accidents = video_cost / (video_horizon / 12) / average_damage
        expected_accidents = accidents_at_full_efficiency * base_eff
        required_efficiency = required_accidents / accidents_at_full_efficiency
        needed_col, expected_col = st.columns(2)
        needed_col.metric(
            "ДТП в год для окупаемости", f"{required_accidents:.1f}",
            help="Сколько ДТП в среднем за год нужно предотвращать, чтобы сэкономленный прямой ущерб покрыл стартовые вложения и абонплату за выбранный срок.",
        )
        expected_col.metric(
            "ДТП в год по базовому прогнозу", f"{expected_accidents:.1f}",
            help="Сколько ДТП в среднем за год может дополнительно предотвратить видеоаналитика при базовой эффективности и текущей аварийности выбранных групп.",
        )
        st.caption(
            f"Средний прямой ущерб по доступным для предотвращения ДТП — {fmt(average_damage)} {curr_symbol}. "
            f"Для окупаемости требуется эффективность {required_efficiency:.1%} на оставшиеся контролируемые ДТП."
        )
        if required_efficiency > 1:
            st.info("При этих условиях окупаемость за выбранный срок недостижима за счёт одного прямого ущерба.")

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
                pilot_rates[key] = (accidents / distance * 1_000_000, damage / distance * 1_000_000)

    if len(pilot_rates) == 2:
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

    with st.expander("Пример расчёта результатов пилота"):
        st.markdown("""
        Сравним две группы машин за три месяца. Одна использует видеоаналитику,
        другая ездит без неё по сопоставимым маршрутам и в похожих условиях.

        | Что вводим | С видеоаналитикой | Контрольная группа |
        | --- | ---: | ---: |
        | Суммарный пробег | 100 000 км | 200 000 км |
        | Количество ДТП | 1 | 5 |
        | Прямой ущерб от ДТП | 150 000 ₽ | 600 000 ₽ |

        Калькулятор приводит обе группы к пробегу в 1 млн км. Например,
        1 ДТП ÷ 100 000 км × 1 000 000 км = 10 ДТП на 1 млн км.

        | Показатель | С видеоаналитикой | Контрольная группа | Разница |
        | --- | ---: | ---: | ---: |
        | ДТП на 1 млн км | 10 | 25 | −60% |
        | Прямой ущерб на 1 млн км | 1,5 млн ₽ | 3 млн ₽ | −50% |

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

base_accident_damage_annual = total_tco_accident_damage_before if is_tco else total_direct_accident_damage_before
base_accident_damage_mode = base_accident_damage_annual / 12
saved_accident_damage_mode = (savings_by_cat["acc_direct"] + savings_by_cat["acc_tco"]) if is_tco else savings_by_cat["acc_direct"]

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
    ["Потери от простоя персонала при ДТП", fmt((total_tco_accident_damage_before - total_direct_accident_damage_before) / 12), fmt(savings_by_cat["acc_tco"] if is_tco else 0), "Косвенный (TCO)", "meth-downtime"],
    ["Расходы на собственный штат диспетчеров (ФОТ)", fmt(total_disp_fot_before), fmt(savings_by_cat["disp"] if is_tco else 0), "Косвенный (TCO)", "meth-disp"],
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
months = range(horizon + 1)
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
    df_payback.style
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
        gross = accumulated_savings(month, metrics["monthly_saving"], metrics["insurance"])
        accumulated_net_effect = gross - metrics["capex"] - metrics["opex"] * month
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
    chart_data, x=col_month, y="Чистый финансовый эффект", color="Продукт",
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
    payback_section.markdown(f"#### Чистый эффект по продуктам за {horizon} месяцев")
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

payback_value = f"{payback_period:.1f} мес." if math.isfinite(payback_period) else "Проект не окупается"
if project_net > 0:
    report_conclusion = f"К {horizon}-му месяцу накопленная экономия превышает затраты на {fmt(project_net)} {curr_symbol}."
elif project_net < 0:
    report_conclusion = f"К {horizon}-му месяцу для покрытия затрат не хватает {fmt(-project_net)} {curr_symbol}."
else:
    report_conclusion = f"К {horizon}-му месяцу накопленная экономия равна затратам."

report_assumptions = [
    f"База по ГСМ — пробег парка, расход на 100 км и цена {fuel_price:,.2f} {curr_symbol}/л. "
    f"Доля ДТП по вине водителей парка — {fault_ratio:.0%}. Эффект безопасности зависит от охвата модулей и оставшегося предотвратимого риска.",
    "Чистая экономия — валовая экономия за вычетом ежемесячных расходов. Окупаемость наступает, когда накопленная чистая экономия покрывает стартовые вложения. "
    "ROI за 36 месяцев — накопленный эффект, делённый на сумму стартовых вложений и ежемесячных расходов за этот период.",
    "Риск ДТП на 100 км получен делением соответствующих затрат от ДТП на пробег парка с пересчётом на 100 км.",
]
if is_tco or (comparison_rows and include_hidden_losses):
    hidden_scope = "В полном TCO проекта" if is_tco else "В сравнении сценариев видеоаналитики"
    report_assumptions.append(
        f"{hidden_scope} скрытые потери на одно ДТП составляют {fmt(get_total_accident_cost(0))} {curr_symbol}. "
        f"Учитываются {downtime_days} дн. простоя, ФОТ водителя за это время и {time_manager_accident} ч разбирательства."
    )
if total_loss_monthly_risk > 0:
    report_assumptions.append(
        f"Отдельный риск тяжёлых ДТП рассчитан из ущерба {fmt(total_loss_cost)} {curr_symbol} за случай "
        f"при среднем интервале {total_loss_freq_years:g} г. Экономия зависит от доли пробега ТС с видеоаналитикой."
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
        ("Стартовые инвестиции", f"{fmt(total_capex)} {curr_symbol}", None),
        ("Ежемесячные расходы", f"{fmt(total_opex_monthly)} {curr_symbol}", None),
        (monthly_saving_label, f"{fmt(net_monthly_benefit)} {curr_symbol}", outcome_status(net_monthly_benefit)),
        ("Окупаемость", payback_value, payback_status),
        (f"ROI за {horizon} месяцев", roi_label, outcome_status(roi)),
        ("Накопленный эффект", f"{fmt(project_net)} {curr_symbol}", outcome_status(project_net)),
    ],
    "takeaways": report_takeaways,
    "assumptions": report_assumptions,
    "fleet": [
        (name, cp["qty"], fmt(cp["mileage"]), f'{cp["consumption"]:g}', f'{cp["accidents_year"]:g}', fmt(cp["accident_cost"]))
        for name, cp in custom_fleet_params.items() if cp["qty"] > 0
    ],
    "modules": [
        (name, sum(fleet_quantities[group] for group in raw["groups"]), fmt(raw["capex"]), fmt(raw["opex"]))
        for name, raw in modules_raw.items()
    ],
    "expenses": [tuple(row[:3]) for row in tco_table_data],
    "video_description": (
        f"Горизонт сравнения — {video_horizon} мес. Стартовые затраты на видеоаналитику — {fmt(video_capex)} {curr_symbol}, "
        f"ежемесячные — {fmt(video_opex)} {curr_symbol}. Скрытые потери от ДТП "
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
    "Скачать расчёт в PDF",
    data=build_report_pdf(report_snapshot),
    file_name="SKAI-raschet-avtoparka.pdf",
    mime="application/pdf",
    key="download_report_pdf",
    icon=":material/download:",
    on_click="ignore",
)

# ==========================================
# 8. МЕТОДОЛОГИЯ И МАТЕМАТИЧЕСКИЙ АППАРАТ РАСЧЕТА
# ==========================================
with method_section.expander("Методология и математический аппарат расчетов"):
    st.markdown(r"""
    ### 1. Расчет базовых ежемесячных затрат автопарка (до внедрения SKAI)
    
    * <span id="meth-fuel"></span>**Затраты на ГСМ (Топливо):** Вычисляются на основе годового пробега, нормативного расхода на 100 км и текущей стоимости топлива:  
        $$З_{ГСМ} = \sum \left( \frac{\text{Пробег}_{ТС} \times \text{Расход}_{ТС} \times \text{Цена топлива}}{100 \times 12} \right) \times \text{Кол-во ТС}$$

    * <span id="meth-maint"></span>**Затраты на ТО и расходники:**  
        $$З_{ТО} = \sum \left( \frac{\text{Стоимость ТО в год}}{12} \right) \times \text{Кол-во ТС}$$

    * <span id="meth-acc-direct"></span>**Прямой ущерб от ДТП:** Учитывает только прямые физические повреждения или затраты на страховую франшизу:  
        $$У_{прямой} = \sum \left( \frac{\text{Кол-во ДТП в год} \times \text{Стоимость 1 ДТП}}{12} \right)$$

    * <span id="meth-insurance"></span>**Затраты на страхование (КАСКО и ОСАГО):**  
        $$З_{страх} = \sum \left( \frac{\text{Полис на 1 ТС в год}}{12} \right) \times \text{Кол-во ТС}$$

    * <span id="meth-downtime"></span>**Скрытые потери TCO от простоя при ДТП:** Включают в себя ФОТ водителя за время ремонта, прямые суточные потери от неработающего ТС (упущенная маржа/подменное авто) и трудозатраты бэк-офиса на разбор инцидента:  
        $$Потери_{простой} = \frac{\text{Кол-во ДТП в год} \times \left( Дней_{простоя} \times (\text{ФОТ}_{водителя/день} + \text{Потери}_{простоя/день}) + Часы_{бэк-офиса} \times Ставка_{часа} \right)}{12}$$

    * <span id="meth-disp"></span>**Расходы на собственный штат диспетчеров (ФОТ):**  
        $$З_{диспетчеры} = Кол-во_{диспетчеров} \times \text{ФОТ}_{диспетчера}$$

    * <span id="meth-fines"></span>**Администрирование и оплата штрафов:** Учитывает как сумму платежа, так и трудозатраты специалистов на обработку каждого постановления:  
        $$Потери_{штрафы} = \frac{\text{Штрафов на ТС в год} \times \left( Цена_{штрафа} + Время_{обработки} \times Ставка_{часа} \right)}{12} \times Всего_{ТС}$$

    * <span id="meth-reserve"></span>**Содержание резервного автопарка:**  
        $$З_{резерв} = Кол-во_{резерв} \times Стоимость_{содержания/мес}$$

    * <span id="meth-totalloss"></span>**Актуарная нагрузка риска катастрофических убытков (Тотал):**  
        $$Риск_{Тотал} = \frac{\text{Ущерб Тотал}}{\text{Период риска (лет)} \times 12}$$

    ### 2. Принцип разграничения эффектов продуктов и выборочного оснащения
    
    * **Погрупповое оснащение:** Каждый модуль внедряется строго на выбранные группы ТС. Капитальные (CAPEX) и операционные (OPEX) затраты рассчитываются только на фактически оснащенные единицы техники.
    * **Базовый Мониторинг:** Направлен исключительно на ликвидацию прямых эксплуатационных потерь (устранение нецелевого пробега, контроль регламента ТО и скоростных лимитов для снижения штрафов). Не заявляет эффект предотвращения аварий.
    * <span id="meth-safety-synergy"></span>**Видеоаналитика и Безопасное вождение:** Совокупная эффективность предотвращения аварий по каждой группе ТС рассчитывается по формуле независимых совместных вероятностей с учетом контролируемой доли вины водителя компании:
    $$E_{факт, g} = \left[ 1 - (1 - E_{видео, g}) \times (1 - E_{скоринг, g}) \right] \times Доля_{вины}$$
    * **Распределение эффекта безопасности:** Для каждой группы учитывается вклад каждого действующего модуля. Пересекающаяся часть предотвращенных ДТП делится между ними поровну.
    * **ГСМ и ТО:** При совместном оснащении процент каждого модуля применяется к расходам группы, оставшимся после предыдущего. Порядок распределения: базовый мониторинг, безопасное вождение, контроль топлива.
    * **Тяжелые ДТП:** Экономия на отдельном риске «Тотал» масштабируется по доле годового пробега ТС с видеоаналитикой.
    * **Страховой дисконт:** Прогнозная скидка применяется к полисам ТС с видеоаналитикой с указанного месяца пролонгации. Годовая скидка распределяется по месяцам действия полиса.
    * **Резервный автопарк:** Расходы на содержание подменных машин фиксируются как базовая составляющая совокупной стоимости владения (TCO).

    ### <span id="meth-risk-100km"></span>3. Расчет удельной стоимости риска ДТП на 100 км пути
    
    Отражает удельную аварийную нагрузку на логистическое плечо автопарка:
    $$Риск_{100км} = \frac{\text{Ежемесячный ущерб от ДТП (прямой или полный TCO)}}{\text{Совокупный месячный пробег автопарка (км)}} \times 100$$

    ### 4. Расчет ключевых инвестиционных показателей проекта
    
    * <span id="meth-capex"></span>**Стартовые инвестиции (Капитальные вложения):**  
        $$Кап.вложения = \sum (Стоимость_{модуля} \times Кол-во_{оснащенных ТС})$$

    * <span id="meth-opex"></span>**Операционные расходы (в месяц):**  
        $$Опер.расходы_{мес} = \sum (Абон.плата_{модуля} \times Кол-во_{оснащенных ТС})$$

    * <span id="meth-net-benefit"></span>**Чистая экономия в месяц:**  
        $$Экономия_{чистая} = Экономия_{валовая} - Опер.расходы_{мес}$$

    * <span id="meth-payback"></span>**Срок окупаемости проекта (Payback Period):**  
        Срок определяется по моменту, когда накопленная чистая экономия покрывает стартовые инвестиции. Если страховая скидка начинается позднее, до пролонгации учитывается только экономия без скидки.

    * **ROI за 36 месяцев:**
        $$ROI = \frac{\text{Накопленная валовая экономия} - \text{CAPEX} - \text{Накопленный OPEX}}{\text{CAPEX} + \text{Накопленный OPEX}} \times 100\%$$
    """, unsafe_allow_html=True)

# ==========================================
# 9. ОБОСНОВАНИЕ ПОКАЗАТЕЛЕЙ ДЛЯ РАСЧЕТА
# ==========================================
with method_section.expander("Обоснование показателей эффективности и источники данных"):
    st.markdown("""
    ### Базовый мониторинг
    * <span id="just-fuel"></span>**Сокращение пробега и ГСМ (%):**
        * **Источник:** Эксплуатационная статистика внедрений SKAI. Для магистральных перевозок потенциал исключения съездов с маршрута составляет 5–7%, для тяжелой техники — 8–10%, для городского развоза — 12–15%. При наличии ранее установленного GPS эффект составляет 3–6% за счет нормализации одометра и диспетчеризации.
        * **Влияние на расчет:** Мультипликатор применяется напрямую к ежемесячной статье «Затраты на ГСМ (Топливо)» оснащенных групп ТС.

    * <span id="just-maint"></span>**Сокращение износа и ТО (%):**
        * **Источник:** Методология SKAI. Исключение перепробегов пропорционально отдаляет плановые ТО, давая экономию 3–5% бюджета на обслуживание.
        * **Влияние на расчет:** Снижает статью «Затраты на ТО и расходники».

    * <span id="just-fines"></span>**Сокращение штрафов (%):**
        * **Источник:** Статистика диспетчеризации SKAI. Контроль превышений скоростных порогов через телематику снижает штрафы на 20–40%.
        * **Влияние на расчет:** Сокращает объем прямых штрафов и трудозатраты бэк-офиса на их оплату.

    * **Затраты перехода при наличии GPS:**
        * **Источник:** Регламент сервисной службы SKAI. Перевод существующего парка требует инспекции проводки, замены SIM-карт, перепрошивки трекеров и интеграции с ПО, что формирует реальный CAPEX в размере 2 500 руб./ТС.

    ### Издержки при ДТП, персонал и резервный автопарк
    * <span id="just-downtime"></span>**Потери от 1 дня простоя ТС:**
        * **Источник:** Практика автотранспортных предприятий. Учитывает среднесуточную чистую прибыль (маржу) ТС, которая теряется из-за срыва рейсов во время ремонта, либо стоимость суточной аренды стороннего автомобиля.
        * **Влияние на расчет:** Входит в скрытые потери TCO от простоя техники при ДТП.

    * <span id="just-reserve"></span>**Резервный автопарк:**
        * **Источник:** Финансовый аудит коммерческих парков. Содержание стоящей подменной техники (амортизация, транспортный налог, страховки, плановое ТО) обходится предприятию в 20 000 – 35 000 руб./мес на 1 ТС.
        * **Влияние на расчет:** Отражает базовую нагрузку компании на содержание резерва.

    * **Себестоимость часа работы бэк-офиса:**
        * **Источник:** Расчет на основе фонда оплаты труда диспетчерского центра из расчета 168 рабочих часов в месяц. Отражает трудозатраты инженера по БДД, юриста и бухгалтера на администрирование последствий ДТП (8 часов) и оформление штрафов (30 минут).
        * **Влияние на расчет:** Формирует косвенную TCO-нагрузку от инцидентов.

    ### Видеоаналитика
    * <span id="just-accidents"></span>**Снижение аварийности со SKAI (%):**
        * **Источник:** Аналитическая база данных SKAI (выборка 1 000 ТС, 120 млн км пробега). Предотвращение засыпаний, отвлечений на смартфон и опасных сближений снижает контролируемую аварийность на 80%.
        * **Влияние на расчет:** Сокращает прямые затраты на ремонт и франшизы, а также ожидаемые потери от простоев техники и персонала. Прогноз по страховой скидке задается отдельно.

    * <span id="just-insurance"></span>**Скидка на КАСКО и ОСАГО (%):**
        * **Источник:** Требования андеррайтинга страховых компаний. Наличие видеофиксации дорожной обстановки и действий водителя снижает показатель Loss Ratio парка и может повлиять на условия пролонгации полисов оснащенных ТС. Размер и дату начала скидки подтверждает страховщик.

    * <span id="just-totalloss"></span>**Защита от риска Тотал (катастрофических ДТП):**
        * **Источник:** Страховая статистика коммерческих перевозок. Для крупного парка (>100 ТС) с высокими пробегами вероятность тяжелого ДТП с полным списанием ТС, повреждением груза или третьих лиц составляет 1 случай в 2–3 года со средним совокупным убытком от 2,5 млн руб.

    ### Безопасное вождение
    * **Снижение аварийности от скоринга (%):**
        * **Источник:** Подтвержденный кейс внедрения SKAI в FMCG-холдинге (более 6 000 ТС). Переход 98,8% водителей в зеленую зону аккуратной езды сократил число ДТП на 1 млн км пробега в 4 раза (-75%).
        * **Влияние на расчет:** Формирует мультипликатор снижения аварийности совместно с Видеоаналитикой.
    * **Снижение расхода топлива от стиля езды (%):**
        * **Источник:** Кейс внедрения FMCG (>6 000 ТС). Устранение резких ускорений, торможений и поддержание оптимального режима оборотов двигателя снижает расход топлива на 10%.
        * **Влияние на расчет:** Дополнительно снижает статью затрат на ГСМ поверх эффекта исключения перепробегов.
    * **Экономия на ТО от бережной езды (%):**
        * **Источник:** Данные телематики SKAI. Плавное вождение продлевает ресурс тормозных колодок, резины и элементов подвески на 15–20%.
        * **Влияние на расчет:** Снижает статью затрат на ТО и расходники.

    ### Сервис реагирования и аналитики
    * <span id="just-disp"></span>**Сокращение затрат на ФОТ диспетчеров (%):**
        * **Источник:** Практика ситуационного центра SKAI. Автоматический разбор событий и круглосуточная поддержка позволяют оптимизировать штат диспетчеров парка на 60%.
        * **Влияние на расчет:** Снижает TCO-статью расходов на собственный диспетчерский персонал.

    ### Контроль топлива
    * **Прямая экономия ГСМ (сливы/карты) (%):**
        * **Источник:** Практика интеграции цифровых ДУТ и сверки с транзакциями АЗС. Пресечение сливов и махинаций сохраняет от 8% до 12% топлива на тяжелой технике и грузовиках.
        * **Влияние на расчет:** Напрямую уменьшает базовые затраты на ГСМ независимо от пробега.
    """, unsafe_allow_html=True)
