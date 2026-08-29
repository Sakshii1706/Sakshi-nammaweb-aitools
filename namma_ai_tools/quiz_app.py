
import base64
import os
import re
import json
import time
import hashlib
import unicodedata
import random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

import streamlit as st
import fitz

try:
    import pytesseract
    if os.path.exists("/usr/bin/tesseract"):
        pytesseract.pytesseract.tesseract_cmd = "/usr/bin/tesseract"
    from PIL import Image, ImageOps
    TESSERACT_AVAILABLE = True
except Exception:
    pytesseract = None
    Image = None
    ImageOps = None
    TESSERACT_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False


st.set_page_config(
    page_title="NammaWeb AI Quiz Generator",
    page_icon="M",
    layout="wide",
)


# ============================================================
# PREMIUM STREAMLIT UI
# Presentation-only layer: backend/generation logic is unchanged.
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

    :root {
        --nm-bg: #0a0f1d;
        --nm-panel: #11182a;
        --nm-card: #151e33;
        --nm-card-hover: #1b2741;
        --nm-border: #2a3856;
        --nm-text: #f7f8ff;
        --nm-text-soft: #d7dcef;
        --nm-muted: #929db7;
        --nm-primary: #806cff;
        --nm-primary-dark: #6d5bea;
        --nm-soft: rgba(128,108,255,.13);
        --nm-success: #42d39e;
        --nm-warning: #ffc45e;
        --nm-error: #ff7186;
        --nm-info: #55b9ff;
    }

    /* ========================================================
       APP / PAGE
       ======================================================== */
    .stApp,
    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(circle at 85% 0%, rgba(128,108,255,.14), transparent 30rem),
            radial-gradient(circle at 5% 80%, rgba(85,185,255,.055), transparent 26rem),
            var(--nm-bg) !important;
        color: var(--nm-text) !important;
        font-family: 'DM Sans', sans-serif !important;
    }

    [data-testid="stHeader"] {
        background: rgba(10,15,29,.92) !important;
        border-bottom: 1px solid rgba(255,255,255,.035) !important;
    }

    [data-testid="stToolbar"] {
        visibility: visible !important;
        height: auto !important;
    }

    .block-container {
        max-width: 1120px !important;
        padding-top: 2rem !important;
        padding-bottom: 4rem !important;
    }

    /* ========================================================
       TYPOGRAPHY
       ======================================================== */
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        color: var(--nm-text) !important;
        letter-spacing: -0.025em !important;
    }

    h1 { font-size: 2.45rem !important; line-height: 1.1 !important; font-weight: 800 !important; }
    h2 { font-size: 1.5rem !important; font-weight: 800 !important; }
    h3 { font-size: 1.12rem !important; font-weight: 750 !important; }

    p, li, label {
        color: var(--nm-text-soft);
    }

    [data-testid="stCaptionContainer"] {
        color: var(--nm-muted) !important;
    }

    /* ========================================================
       HERO
       ======================================================== */
    .nm-hero {
        position: relative;
        overflow: hidden;
        padding: 2.2rem 2.35rem;
        border: 1px solid rgba(128,108,255,.24);
        border-radius: 24px;
        background:
            radial-gradient(circle at 92% 15%, rgba(128,108,255,.20), transparent 17rem),
            linear-gradient(135deg, #151e33 0%, #101729 100%);
        box-shadow: 0 18px 50px rgba(0,0,0,.22);
        margin-bottom: 1.7rem;
    }

    .nm-hero::after {
        content: "";
        position: absolute;
        width: 180px;
        height: 180px;
        right: -80px;
        bottom: -100px;
        border-radius: 50%;
        background: rgba(85,185,255,.07);
        pointer-events: none;
    }

    .nm-kicker {
        display: inline-flex;
        align-items: center;
        gap: .45rem;
        padding: .38rem .78rem;
        border-radius: 999px;
        background: var(--nm-soft);
        border: 1px solid rgba(128,108,255,.18);
        color: #bcb5ff;
        font-size: .75rem;
        font-weight: 800;
        letter-spacing: .05em;
        text-transform: uppercase;
        margin-bottom: .8rem;
    }

    .nm-hero-title {
        position: relative;
        z-index: 1;
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 2.45rem;
        font-weight: 800;
        line-height: 1.08;
        color: #ffffff;
        margin: 0 0 .6rem;
    }

    .nm-hero-copy {
        position: relative;
        z-index: 1;
        color: #aeb7cc;
        font-size: 1rem;
        max-width: 760px;
        line-height: 1.65;
        margin: 0;
    }

    /* ========================================================
       SIDEBAR — PRODUCT-STYLE WORKSPACE
       ======================================================== */
    [data-testid="stSidebar"] {
        background:
            radial-gradient(circle at 20% 0%, rgba(128,108,255,.12), transparent 16rem),
            linear-gradient(180deg, #0e1628 0%, #090e1a 100%) !important;
        border-right: 1px solid rgba(104,122,160,.28) !important;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding: 1.15rem .95rem 1rem !important;
    }

    .nm-sidebar-brand {
        display: flex;
        align-items: center;
        gap: .78rem;
        padding: .55rem .35rem 1.05rem;
    }

    .nm-brand-mark {
        width: 42px;
        height: 42px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 13px;
        background: linear-gradient(145deg, #806cff, #5e50cf);
        color: #fff;
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.08rem;
        font-weight: 800;
        box-shadow: 0 9px 24px rgba(91,76,210,.30);
    }

    .nm-brand-name {
        color: #fff;
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.02rem;
        line-height: 1.15;
        font-weight: 800;
        letter-spacing: -.02em;
    }

    .nm-brand-sub {
        color: #7f8aa4;
        font-size: .70rem;
        font-weight: 600;
        margin-top: .2rem;
    }

    .nm-sidebar-rule {
        height: 1px;
        background: linear-gradient(90deg, rgba(73,91,128,.55), rgba(73,91,128,0));
        margin: 0 .25rem 1.15rem;
    }

    .nm-sidebar-section-label {
        color: #697692;
        font-size: .65rem;
        font-weight: 800;
        letter-spacing: .12em;
        margin: 0 .35rem .75rem;
    }

    [data-testid="stSidebar"] .stSelectbox,
    [data-testid="stSidebar"] .stSlider {
        margin-bottom: .65rem;
    }

    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #aeb8ce !important;
        font-size: .77rem !important;
        font-weight: 700 !important;
        letter-spacing: .01em;
    }

    .nm-provider-status {
        display: flex;
        align-items: center;
        gap: .68rem;
        padding: .82rem .82rem;
        margin: .75rem .05rem .45rem;
        border-radius: 13px;
        border: 1px solid;
        box-shadow: 0 8px 22px rgba(0,0,0,.13);
    }

    .nm-provider-ready {
        background: rgba(66,211,158,.075);
        border-color: rgba(66,211,158,.20);
    }

    .nm-provider-error {
        background: rgba(255,113,134,.075);
        border-color: rgba(255,113,134,.20);
    }

    .nm-status-dot {
        width: 8px;
        height: 8px;
        flex: 0 0 8px;
        border-radius: 50%;
        background: #42d39e;
        box-shadow: 0 0 0 4px rgba(66,211,158,.10);
    }

    .nm-provider-error .nm-status-dot {
        background: #ff7186;
        box-shadow: 0 0 0 4px rgba(255,113,134,.10);
    }

    .nm-status-title {
        color: #eafbf5;
        font-size: .76rem;
        font-weight: 800;
    }

    .nm-provider-error .nm-status-title {
        color: #ffe4e8;
    }

    .nm-status-copy {
        color: #7edebc;
        font-size: .69rem;
        line-height: 1.4;
        margin-top: .12rem;
        word-break: break-word;
    }

    .nm-provider-error .nm-status-copy {
        color: #ffabb8;
    }

    .nm-sidebar-footer {
        display: flex;
        align-items: center;
        gap: .42rem;
        margin: 1.05rem .35rem .15rem;
        padding-top: .8rem;
        border-top: 1px solid rgba(73,91,128,.22);
        color: #626e87;
        font-size: .64rem;
        font-weight: 600;
    }

    .nm-footer-dot {
        width: 4px;
        height: 4px;
        border-radius: 50%;
        background: #42d39e;
    }

    /* ========================================================
       SIDEBAR
       ======================================================== */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f1729 0%, #0a0f1d 100%) !important;
        border-right: 1px solid #26334f !important;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding: 1.35rem 1rem !important;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #ffffff !important;
    }

    [data-testid="stSidebar"] label {
        color: #aeb7cc !important;
        font-size: .82rem !important;
        font-weight: 600 !important;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background: #121b2f !important;
        border: 1px solid #2d3a59 !important;
        border-radius: 11px !important;
        color: #f8f9ff !important;
        min-height: 42px !important;
        transition: .16s ease !important;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] > div:hover {
        border-color: var(--nm-primary) !important;
        box-shadow: 0 0 0 3px rgba(128,108,255,.08) !important;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] * {
        color: #f8f9ff !important;
    }

    [data-baseweb="popover"],
    [data-baseweb="menu"] {
        background: #151e33 !important;
        border: 1px solid #2d3a59 !important;
        box-shadow: 0 18px 45px rgba(0,0,0,.38) !important;
    }

    [role="option"] {
        background: #151e33 !important;
        color: #f5f7ff !important;
    }

    [role="option"]:hover,
    [role="option"][aria-selected="true"] {
        background: #222d49 !important;
        color: #ffffff !important;
    }

    [data-testid="stSlider"] label {
        color: #aeb7cc !important;
    }

    [data-testid="stSlider"] [role="slider"] {
        background: var(--nm-primary) !important;
        border-color: var(--nm-primary) !important;
        box-shadow: 0 0 0 4px rgba(128,108,255,.14) !important;
    }

    [data-testid="stSlider"] [data-baseweb="slider"] > div > div {
        background: #2a3651 !important;
    }

    /* ========================================================
       SECTION HEADERS / READY CARD
       ======================================================== */
    .nm-section {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin: 1.45rem 0 .85rem;
    }

    .nm-section-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.28rem;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
    }

    .nm-section-subtitle {
        color: var(--nm-muted);
        font-size: .87rem;
        margin-top: .18rem;
    }

    .nm-ready {
        border: 1px solid rgba(128,108,255,.26);
        background: linear-gradient(135deg, rgba(128,108,255,.12), rgba(85,185,255,.055));
        border-radius: 15px;
        padding: .95rem 1.05rem;
        color: #c7c1ff;
        font-weight: 700;
        margin: 1rem 0 1.1rem;
        box-shadow: 0 8px 24px rgba(0,0,0,.12);
    }

    /* ========================================================
       FILE UPLOADER
       ======================================================== */
    [data-testid="stFileUploader"] {
        background: transparent !important;
    }

    [data-testid="stFileUploaderDropzone"] {
        border: 1.5px dashed #3b4a6e !important;
        border-radius: 18px !important;
        background: linear-gradient(135deg, #151e33, #10182b) !important;
        padding: 1.3rem !important;
        transition: .18s ease !important;
    }

    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: var(--nm-primary) !important;
        background: rgba(128,108,255,.075) !important;
        box-shadow: 0 0 0 4px rgba(128,108,255,.045) !important;
    }

    [data-testid="stFileUploaderDropzone"] * {
        color: var(--nm-text-soft) !important;
    }

    [data-testid="stFileUploaderDropzone"] button {
        background: #222d48 !important;
        border: 1px solid #394866 !important;
        color: #ffffff !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
    }

    [data-testid="stFileUploaderDropzone"] button:hover {
        background: #2b3856 !important;
        border-color: var(--nm-primary) !important;
    }

    [data-testid="stFileUploaderFile"] {
        background: #172139 !important;
        border: 1px solid #2d3a59 !important;
        border-radius: 10px !important;
    }

    [data-testid="stFileUploaderFile"] * {
        color: #e4e8f3 !important;
    }

    /* ========================================================
       EXPANDERS / SOURCE LISTS
       ======================================================== */
    [data-testid="stExpander"] {
        background: var(--nm-panel) !important;
        border: 1px solid var(--nm-border) !important;
        border-radius: 15px !important;
        overflow: hidden !important;
        box-shadow: 0 8px 25px rgba(0,0,0,.13) !important;
        margin-bottom: .7rem !important;
    }

    [data-testid="stExpander"] details,
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] > div {
        background: transparent !important;
    }

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary * {
        color: #dce1ef !important;
    }

    [data-testid="stExpander"] summary:hover {
        background: rgba(128,108,255,.055) !important;
    }

    /* ========================================================
       BUTTONS
       ======================================================== */
    .stButton > button,
    .stDownloadButton > button {
        background: #18233b !important;
        color: #f7f8ff !important;
        border: 1px solid #31405f !important;
        border-radius: 11px !important;
        font-weight: 700 !important;
        min-height: 2.65rem !important;
        transition: all .16s ease !important;
        box-shadow: 0 5px 15px rgba(0,0,0,.14) !important;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        background: #222f4c !important;
        color: #ffffff !important;
        border-color: var(--nm-primary) !important;
        transform: translateY(-1px);
        box-shadow: 0 9px 22px rgba(0,0,0,.22) !important;
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, var(--nm-primary), var(--nm-primary-dark)) !important;
        border-color: #8f82ff !important;
        color: #ffffff !important;
        min-height: 3.05rem !important;
        font-size: 1rem !important;
        box-shadow: 0 10px 28px rgba(128,108,255,.25) !important;
    }

    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #9182ff, #735ff2) !important;
        box-shadow: 0 13px 32px rgba(128,108,255,.35) !important;
    }

    .stButton > button:disabled {
        opacity: .42 !important;
        background: #141c2e !important;
        color: #8d97ad !important;
        border-color: #27334c !important;
        transform: none !important;
    }

    /* ========================================================
       ALERTS / STATUS
       ======================================================== */
    [data-testid="stAlert"] {
        border-radius: 14px !important;
        border-width: 1px !important;
        background: var(--nm-panel) !important;
        color: var(--nm-text-soft) !important;
    }

    [data-testid="stAlert"] p,
    [data-testid="stAlert"] span,
    [data-testid="stAlert"] div {
        color: inherit !important;
    }

    [data-testid="stAlert"][kind="success"] {
        background: rgba(66,211,158,.10) !important;
        border-color: rgba(66,211,158,.24) !important;
        color: #85eac6 !important;
    }

    [data-testid="stAlert"][kind="info"] {
        background: rgba(85,185,255,.10) !important;
        border-color: rgba(85,185,255,.22) !important;
        color: #91d0ff !important;
    }

    [data-testid="stAlert"][kind="warning"] {
        background: rgba(255,196,94,.09) !important;
        border-color: rgba(255,196,94,.22) !important;
        color: #ffd98e !important;
    }

    [data-testid="stAlert"][kind="error"] {
        background: rgba(255,113,134,.10) !important;
        border-color: rgba(255,113,134,.24) !important;
        color: #ff9cab !important;
    }

    /* ========================================================
       QUIZ OPTIONS
       ======================================================== */
    [data-testid="stRadio"] {
        padding: .25rem 0 .2rem !important;
    }

    [data-testid="stRadio"] > label,
    [data-testid="stRadio"] [data-testid="stWidgetLabel"] {
        color: var(--nm-muted) !important;
    }

    [data-testid="stRadio"] [role="radiogroup"] {
        gap: .5rem !important;
    }

    [data-testid="stRadio"] [role="radiogroup"] > label {
        width: 100% !important;
        box-sizing: border-box !important;
        padding: .74rem .88rem !important;
        margin: 0 !important;
        border: 1px solid #2c3957 !important;
        border-radius: 12px !important;
        background: #141d31 !important;
        color: #e8ebf5 !important;
        transition: .15s ease !important;
    }

    [data-testid="stRadio"] [role="radiogroup"] > label:hover {
        background: #1b2741 !important;
        border-color: #6156d8 !important;
    }

    [data-testid="stRadio"] [role="radiogroup"] > label p,
    [data-testid="stRadio"] [role="radiogroup"] > label span,
    [data-testid="stRadio"] [role="radiogroup"] > label div {
        color: #e8ebf5 !important;
        background: transparent !important;
    }

    [data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) {
        background: rgba(128,108,255,.13) !important;
        border-color: var(--nm-primary) !important;
        box-shadow: 0 0 0 1px rgba(128,108,255,.08) inset !important;
    }

    [data-testid="stRadio"] input {
        accent-color: var(--nm-primary) !important;
    }

    /* ========================================================
       CHECKBOXES
       ======================================================== */
    [data-testid="stCheckbox"] label {
        color: #dce1ef !important;
    }

    [data-testid="stCheckbox"] label:hover {
        color: #ffffff !important;
    }

    [data-testid="stCheckbox"] input:checked + div {
        background-color: var(--nm-primary) !important;
        border-color: var(--nm-primary) !important;
    }

    /* ========================================================
       QUESTION / FLASHCARD
       ======================================================== */
    .nm-question-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.13rem;
        line-height: 1.55;
        font-weight: 700;
        color: #ffffff;
        margin-bottom: .48rem;
    }

    .nm-source-badge {
        display: inline-block;
        padding: .3rem .62rem;
        border-radius: 999px;
        background: rgba(128,108,255,.13);
        border: 1px solid rgba(128,108,255,.17);
        color: #bcb5ff;
        font-size: .72rem;
        font-weight: 800;
        margin-bottom: .68rem;
    }

    .nm-flashcard {
        border: 1px solid var(--nm-border);
        border-radius: 24px;
        background:
            radial-gradient(circle at 88% 15%, rgba(128,108,255,.14), transparent 15rem),
            linear-gradient(145deg, #151e33, #10182b);
        padding: 2.4rem;
        min-height: 270px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        box-shadow: 0 16px 38px rgba(0,0,0,.22);
        margin: .5rem 0 1rem;
    }

    .nm-flash-label {
        color: #aaa1ff;
        font-size: .74rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: .09em;
        margin-bottom: .78rem;
    }

    .nm-flash-front {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.55rem;
        line-height: 1.45;
        font-weight: 700;
        color: #ffffff;
    }

    /* ========================================================
       CODE / DIAGNOSTICS / DIVIDERS
       ======================================================== */
    [data-testid="stCodeBlock"] {
        border: 1px solid #293754 !important;
        border-radius: 12px !important;
        background: #0b1221 !important;
    }

    hr {
        border-color: #24304a !important;
        opacity: .8 !important;
    }

    [data-testid="stDownloadButton"] > button {
        width: 100% !important;
    }

    /* ========================================================
       GENERAL INPUTS
       ======================================================== */
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div {
        background: #0f1729 !important;
        border-color: var(--nm-border) !important;
        color: var(--nm-text) !important;
    }

    input, textarea {
        color: var(--nm-text) !important;
    }

    /* ========================================================
       MOBILE
       ======================================================== */
    @media (max-width: 800px) {
        .block-container {
            padding-top: 1rem !important;
        }

        .nm-hero {
            padding: 1.5rem;
            border-radius: 19px;
        }

        .nm-hero-title {
            font-size: 1.9rem;
        }

        .nm-flashcard {
            padding: 1.6rem;
            min-height: 230px;
        }
    }

    /* ========================================================
       NAMMAWEB AI — FINAL UI POLISH
       Presentation-only overrides. No generation/state logic.
       ======================================================== */

    [data-testid="stSidebar"] {
        background:
            radial-gradient(circle at 12% 0%, rgba(128,108,255,.14), transparent 15rem),
            linear-gradient(180deg, #0d1526 0%, #080d18 100%) !important;
        border-right: 1px solid rgba(112,128,165,.24) !important;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding: 1.25rem 1rem .95rem !important;
    }

    .nm-sidebar-brand {
        padding: .35rem .35rem 1.15rem !important;
        gap: .72rem !important;
    }

    .nm-brand-mark {
        width: 44px !important;
        height: 44px !important;
        border-radius: 14px !important;
        background: transparent !important;
        box-shadow: none !important;
        overflow: hidden !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }

    .nm-brand-mark img {
        width: 44px !important;
        height: 44px !important;
        object-fit: contain !important;
        display: block !important;
    }

    .nm-brand-name {
        font-size: 1rem !important;
        letter-spacing: -.025em !important;
    }

    .nm-brand-sub {
        color: #77839d !important;
        font-size: .68rem !important;
    }

    .nm-sidebar-section-label {
        color: #71809d !important;
        font-size: .62rem !important;
        letter-spacing: .14em !important;
        margin-bottom: .8rem !important;
    }

    [data-testid="stSidebar"] .stCaption {
        color: #8490a9 !important;
        font-size: .72rem !important;
        line-height: 1.55 !important;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background: rgba(14,22,39,.88) !important;
        border: 1px solid #293754 !important;
        border-radius: 10px !important;
        min-height: 40px !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,.02) !important;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] > div:hover {
        border-color: rgba(128,108,255,.75) !important;
        box-shadow: 0 0 0 3px rgba(128,108,255,.07) !important;
    }

    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #b5bfd3 !important;
        font-size: .74rem !important;
        font-weight: 700 !important;
    }

    [data-testid="stSlider"] [role="slider"] {
        width: 14px !important;
        height: 14px !important;
    }

    .nm-provider-status {
        border-radius: 12px !important;
        padding: .72rem .78rem !important;
        margin: .7rem .05rem .4rem !important;
        background: rgba(66,211,158,.055) !important;
        border-color: rgba(66,211,158,.19) !important;
    }

    .nm-provider-error {
        background: rgba(255,113,134,.055) !important;
        border-color: rgba(255,113,134,.18) !important;
    }

    .nm-status-title {
        font-size: .72rem !important;
        letter-spacing: .01em !important;
    }

    .nm-status-copy {
        font-size: .66rem !important;
    }

    .nm-sidebar-footer {
        margin-top: 1rem !important;
        color: #59657d !important;
        font-size: .61rem !important;
    }

    .nm-hero {
        border-radius: 22px !important;
        padding: 2.15rem 2.25rem !important;
        margin-bottom: 1.8rem !important;
        border-color: rgba(128,108,255,.28) !important;
        box-shadow: 0 20px 55px rgba(0,0,0,.20) !important;
    }

    .nm-kicker {
        color: #c1bbff !important;
        background: rgba(128,108,255,.10) !important;
        border-color: rgba(128,108,255,.20) !important;
        font-size: .68rem !important;
        letter-spacing: .08em !important;
    }

    .nm-hero-title {
        font-size: clamp(2rem, 3vw, 2.55rem) !important;
        letter-spacing: -.035em !important;
    }

    .nm-hero-copy {
        color: #aeb8cc !important;
        font-size: .96rem !important;
    }

    .nm-section {
        margin: 1.65rem 0 .8rem !important;
    }

    .nm-section-title {
        font-size: 1.2rem !important;
        letter-spacing: -.025em !important;
    }

    .nm-section-subtitle {
        color: #7f8aa2 !important;
        font-size: .82rem !important;
    }

    [data-testid="stFileUploaderDropzone"] {
        min-height: 84px !important;
        border-radius: 16px !important;
        background: linear-gradient(135deg, rgba(21,30,51,.92), rgba(13,21,37,.92)) !important;
        border-color: #344260 !important;
    }

    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: #7768f3 !important;
        box-shadow: 0 0 0 4px rgba(128,108,255,.055), 0 12px 30px rgba(0,0,0,.12) !important;
    }

    [data-testid="stFileUploaderFile"] {
        background: #131d32 !important;
        border-color: #2d3a59 !important;
    }

    .nm-ready {
        border-radius: 13px !important;
        padding: .86rem 1rem !important;
        background: linear-gradient(135deg, rgba(128,108,255,.105), rgba(85,185,255,.045)) !important;
        color: #c8c3ff !important;
        font-size: .82rem !important;
    }

    .stButton > button,
    .stDownloadButton > button {
        border-radius: 10px !important;
        min-height: 2.55rem !important;
        font-size: .86rem !important;
        font-weight: 700 !important;
        letter-spacing: -.005em !important;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        transform: translateY(-1px) !important;
    }

    .stButton > button[kind="primary"] {
        border-radius: 10px !important;
        min-height: 2.85rem !important;
    }

    .nm-flashcard {
        position: relative !important;
        overflow: hidden !important;
        border-radius: 22px !important;
        min-height: 285px !important;
        padding: 2.65rem !important;
        border-color: rgba(91,107,145,.48) !important;
        background:
            radial-gradient(circle at 88% 12%, rgba(128,108,255,.16), transparent 17rem),
            linear-gradient(145deg, #151e33 0%, #10182b 100%) !important;
        box-shadow: 0 18px 42px rgba(0,0,0,.22) !important;
        transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease !important;
    }

    .nm-flashcard::before {
        content: "";
        position: absolute;
        left: 0;
        top: 0;
        bottom: 0;
        width: 3px;
        background: linear-gradient(180deg, #8b7cff, rgba(128,108,255,.08));
        opacity: .9;
    }

    .nm-flashcard:hover {
        transform: translateY(-2px) !important;
        border-color: rgba(128,108,255,.48) !important;
        box-shadow: 0 22px 50px rgba(0,0,0,.28) !important;
    }

    .nm-flash-label {
        color: #a9a1ff !important;
        font-size: .68rem !important;
        letter-spacing: .13em !important;
    }

    .nm-flash-front {
        font-size: clamp(1.35rem, 2.2vw, 1.7rem) !important;
        line-height: 1.52 !important;
        letter-spacing: -.02em !important;
    }

    .nm-progress-track {
        height: 4px;
        width: 100%;
        margin: .65rem 0 1.15rem;
        overflow: hidden;
        border-radius: 999px;
        background: #202b43;
    }

    .nm-progress-fill {
        height: 100%;
        border-radius: inherit;
        background: linear-gradient(90deg, #806cff, #9a8eff);
        box-shadow: 0 0 12px rgba(128,108,255,.24);
    }

    [data-testid="stAlert"] {
        border-radius: 12px !important;
    }

    .stCaption {
        color: #77839c !important;
        line-height: 1.55 !important;
    }

    [data-testid="stExpander"] {
        border-radius: 13px !important;
        border-color: #293754 !important;
        box-shadow: 0 7px 22px rgba(0,0,0,.10) !important;
    }

    [data-testid="stExpander"] summary {
        min-height: 44px !important;
    }

    [data-testid="stRadio"] [role="radiogroup"] > label {
        border-radius: 11px !important;
        padding: .78rem .9rem !important;
        background: #121b2e !important;
        border-color: #2b3956 !important;
        transition: transform .14s ease, border-color .14s ease, background .14s ease !important;
    }

    [data-testid="stRadio"] [role="radiogroup"] > label:hover {
        transform: translateX(2px) !important;
        background: #18243c !important;
        border-color: rgba(128,108,255,.72) !important;
    }

    [data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) {
        background: rgba(128,108,255,.12) !important;
        border-color: #806cff !important;
    }

    .stDownloadButton > button {
        background: #111a2d !important;
        border-color: #293754 !important;
    }

    .stDownloadButton > button:hover {
        background: #17223a !important;
    }

    @media (max-width: 800px) {
        .nm-hero {
            padding: 1.45rem !important;
            border-radius: 18px !important;
        }

        .nm-flashcard {
            min-height: 235px !important;
            padding: 1.65rem !important;
            border-radius: 18px !important;
        }

        .nm-flash-front {
            font-size: 1.3rem !important;
        }
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# CONFIGURATION
# ============================================================

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.7-flash",
)

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b",
)

# Limited concurrency.
# Do NOT increase this to 5/10/etc. during deadline testing.
MAX_WORKERS = 1

# Two sources per AI request.
# English/Hindi multiple PDFs therefore get combined into small requests.
# Kannada 11 sources become approximately 6 requests.
SOURCES_PER_BATCH = 1

# Maximum application-level attempts per request.
# The Gemini SDK also has its own retry layer, so keep this low.
MAX_RETRIES = 2
RETRY_BASE_SECONDS = 15.0
RETRY_MAX_SECONDS = 45.0

# Groq currently has an 8,000 tokens-per-minute limit for this key.
# These are intentionally conservative because TPM includes both the
# input prompt and generated completion.
GROQ_TPM_LIMIT = 8000
GROQ_REQUEST_SAFETY_TOKENS = 6500
GROQ_MAX_SOURCE_CHARS = {
    "English": 5000,
    "Hindi": 3000,
    "Kannada": 2500,
}
GEMINI_MAX_SOURCE_CHARS = 24000

# Preserve the existing default completion budget. Higher slider values
# receive a little more room so JSON is less likely to be cut off.
MAX_COMPLETION_TOKENS = 1800
GROQ_MAX_COMPLETION_TOKENS_BY_COUNT = {
    1: 1800, 2: 1800, 3: 1800, 4: 1800, 5: 1800,
    6: 2000, 7: 2200, 8: 2400, 9: 2500, 10: 2700,
}

# Give Gemini more time for large textbook JSON responses.
GEMINI_TIMEOUT_MS = 180000
GROQ_TIMEOUT_SECONDS = 90

# MAX_WORKERS remains 1. This only adds a small gap between
# sequential Gemini calls to reduce burst-rate pressure.
# Keep Gemini comfortably below a bursty free-tier request rate.
GEMINI_REQUEST_STAGGER_SECONDS = 10.0

# Temporarily prefer Groq after Gemini starts returning transient
# 429/503/504 errors, instead of repeatedly hitting Gemini.
GEMINI_COOLDOWN_SECONDS = 90.0

KANNADA_TOC_SCAN_PAGES = 18
KANNADA_TOC_DPI = 180
KANNADA_SOURCE_OCR_DPI = 140

KANNADA_TOC_MIN_SOURCES = 2
KANNADA_TOC_MAX_SOURCES = 30

KANNADA_TOC_KEYWORDS = (
    "ಪರಿವಿಡಿ",
    "ವಿಷಯಸೂಚಿ",
    "ವಿಷಯ ಸೂಚಿ",
    "ಅನುಕ್ರಮಣಿಕೆ",
)

KANNADA_DIGIT_MAP = str.maketrans({
    "೦": "0",
    "೧": "1",
    "೨": "2",
    "೩": "3",
    "೪": "4",
    "೫": "5",
    "೬": "6",
    "೭": "7",
    "೮": "8",
    "೯": "9",
})


# ============================================================
# SESSION STATE
# ============================================================

def init_state():
    defaults = {
        "file_hash": None,
        "documents": [],
        "sources": [],
        "source_content_cache": {},
        "quiz": [],
        "flashcards": [],
        "flashcard_index": 0,
        "show_answer": False,
        "generation_errors": [],
        "timing_log": [],
        # Added only for Kannada source selection.
        "selected_kannada_source_ids": set(),
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()


# Provider pacing/cache state.
# These do not touch Streamlit session_state from worker threads.
_gemini_request_lock = Lock()
_last_gemini_request_time = 0.0
_gemini_cooldown_until = 0.0
_groq_cache_lock = Lock()
_groq_client_cache = {}
_groq_model_cache = {}


# ============================================================
# SECRETS
# ============================================================

def get_secret(name, default=""):
    try:
        value = st.secrets.get(name, "")
        if value:
            return str(value)
    except Exception:
        pass

    return os.getenv(name, default)


def get_gemini_key():
    return get_secret("GEMINI_API_KEY", "")


def get_groq_key():
    return get_secret("GROQ_API_KEY", "")


def available_providers():
    providers = []

    if get_gemini_key():
        providers.append("Gemini")

    if get_groq_key():
        providers.append("Groq")

    return providers


# ============================================================
# TIMING
# ============================================================

def timing_log(message, seconds=None):
    now = time.strftime("%H:%M:%S")

    if seconds is None:
        line = f"[{now}] {message}"
    else:
        line = f"[{now}] {message}: {seconds:.2f}s"

    print(line, flush=True)

    st.session_state.setdefault(
        "timing_log",
        []
    ).append(line)

    return line


def runtime_log(message):
    """
    Worker-safe logging.
    Worker threads must NOT touch Streamlit session_state.
    """
    print(
        f"[{time.strftime('%H:%M:%S')}] {message}",
        flush=True
    )


# ============================================================
# ERROR CLASSIFICATION
# ============================================================

def is_quota_exhausted_error(exc):
    msg = str(exc).lower()
    normalized = re.sub(
        r"[\s_\-]+",
        " ",
        msg
    )

    if (
        "429" not in normalized
        and "too many requests" not in normalized
    ):
        return False

    markers = (
        "quota exceeded",
        "quota failure",
        "quota metric",
        "quota value 0",
        "requests per day",
        "generate requests per day",
        "generaterequestsperday",
        "daily quota",
        "daily limit",
        "resource exhausted",
    )

    return any(
        marker in normalized
        for marker in markers
    )


def is_retryable_error(exc):
    if is_quota_exhausted_error(exc):
        return False

    msg = str(exc).lower()

    return any(
        token in msg
        for token in (
            "429",
            "502",
            "503",
            "504",
            "unavailable",
            "timeout",
            "temporarily",
            "rate limit",
            "internal server error",
            "connection reset",
            "deadline",
        )
    )


def mark_gemini_cooldown():
    global _gemini_cooldown_until

    _gemini_cooldown_until = (
        time.monotonic()
        + GEMINI_COOLDOWN_SECONDS
    )

    runtime_log(
        "Gemini temporarily cooled down after a transient "
        "rate/availability error; fallback provider will be preferred."
    )


def gemini_is_in_cooldown():
    return (
        time.monotonic()
        < _gemini_cooldown_until
    )


# ============================================================
# PROVIDER SELECTION
# ============================================================

def choose_provider(requested, config):
    available = []

    if config.get("gemini_key"):
        available.append("Gemini")

    if config.get("groq_key"):
        available.append("Groq")

    if requested == "Gemini":
        if "Gemini" not in available:
            raise RuntimeError(
                "GEMINI_API_KEY is not configured."
            )
        return "Gemini"

    if requested == "Groq":
        if "Groq" not in available:
            raise RuntimeError(
                "GROQ_API_KEY is not configured."
            )
        return "Groq"

    if "Gemini" in available:
        return "Gemini"

    if "Groq" in available:
        return "Groq"

    raise RuntimeError(
        "No AI provider is configured."
    )


# ============================================================
# PDF HELPERS
# ============================================================

def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def combined_hash(files):
    h = hashlib.sha256()

    for name, data in files:
        h.update(
            name.encode(
                "utf-8",
                errors="ignore"
            )
        )
        h.update(data)

    return h.hexdigest()


@st.cache_data(show_spinner=False)
def pdf_page_count_cached(pdf_bytes):
    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    try:
        return len(doc)
    finally:
        doc.close()


@st.cache_data(show_spinner=False)
def extract_text_sample(pdf_bytes, max_pages=3):
    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    try:
        return "\n".join(
            doc[i].get_text("text") or ""
            for i in range(
                min(
                    max_pages,
                    len(doc)
                )
            )
        )
    finally:
        doc.close()


def normalize_text(text):
    text = unicodedata.normalize(
        "NFKC",
        text or ""
    )

    text = text.replace(
        "\x00",
        " "
    )

    text = text.replace(
        "\ufffd",
        " "
    )

    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    return text.strip()


def normalize_kannada_text(text):
    return normalize_text(text).translate(
        KANNADA_DIGIT_MAP
    )


def count_script_chars(text, start, end):
    return sum(
        start <= ord(ch) <= end
        for ch in (text or "")
    )


def has_bad_unicode(text):
    if not isinstance(text, str):
        return True

    return any(
        ch in text
        for ch in (
            "�",
            "▯",
            "□",
        )
    )


def clean_title(title):
    return " ".join(
        str(title)
        .replace(
            "\u00a0",
            " "
        )
        .split()
    ).strip(
        " -:|•"
    )


def looks_like_boilerplate_title(title):
    low = clean_title(
        title
    ).casefold()

    exact = {
        "contents",
        "index",
        "activity",
        "activities",
        "exercise",
        "exercises",
        "questions",
        "answers",
        "acknowledgement",
        "acknowledgements",
        "preface",
        "foreword",
        "copyright",
        "references",
        "chapter",
        "lesson",
        "ಅಭ್ಯಾಸ",
        "ಚಟುವಟಿಕೆ",
        "ಪ್ರಶ್ನೆಗಳು",
        "ಉತ್ತರಗಳು",
        "ವ್ಯಾಕರಣ",
        "अभ्यास",
        "प्रश्न",
        "उत्तर",
        "व्याकरण",
    }

    if low in exact:
        return True

    forbidden = (
        "check your understanding",
        "learning beyond the text",
        "writing task",
        "questions and answers",
        "ಪಾಠದಿಂದ ಮುಂದೆ",
        "ಪಾಠದಿಂದ",
    )

    return any(
        item in low
        for item in forbidden
    )


def first_good_title(pdf_bytes, filename):
    stem = clean_title(
        Path(filename).stem
    )

    if stem:
        return stem

    sample = extract_text_sample(
        pdf_bytes,
        2
    )

    for line in sample.splitlines():
        line = clean_title(line)

        if not line:
            continue

        if re.fullmatch(
            r"[\d\s./-]+",
            line
        ):
            continue

        if (
            has_bad_unicode(line)
            or looks_like_boilerplate_title(line)
        ):
            continue

        if 2 <= len(line) <= 160:
            return line

    return "Uploaded textbook source"


# ============================================================
# OCR
# ============================================================

def render_page(pdf_bytes, page_number, dpi):
    if not TESSERACT_AVAILABLE:
        raise RuntimeError(
            "Tesseract/Pillow is not available."
        )

    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    try:
        if (
            page_number < 1
            or page_number > len(doc)
        ):
            raise ValueError(
                f"Invalid PDF page {page_number}."
            )

        page = doc[
            page_number - 1
        ]

        pix = page.get_pixmap(
            matrix=fitz.Matrix(
                dpi / 72.0,
                dpi / 72.0
            ),
            alpha=False,
            colorspace=fitz.csRGB,
        )

        return Image.frombytes(
            "RGB",
            [
                pix.width,
                pix.height
            ],
            pix.samples,
        )

    finally:
        doc.close()


@st.cache_data(show_spinner=False)
def ocr_page_cached(
    pdf_bytes,
    page_number,
    language,
    dpi=160
):
    if not TESSERACT_AVAILABLE:
        return ""

    lang = {
        "Kannada": "kan",
        "Hindi": "hin",
        "English": "eng",
    }.get(
        language,
        "eng"
    )

    image = render_page(
        pdf_bytes,
        page_number,
        dpi
    )

    image = ImageOps.autocontrast(
        ImageOps.grayscale(image)
    )

    try:
        text = pytesseract.image_to_string(
            image,
            lang=lang,
            config="--psm 6",
        )
    except Exception:
        text = pytesseract.image_to_string(
            image,
            config="--psm 6",
        )

    return normalize_text(text)


def page_text_quality(text, language):
    text = text or ""

    if len(text.strip()) < 80:
        return 0.0

    if has_bad_unicode(text):
        return 0.0

    if language == "Kannada":
        script = count_script_chars(
            text,
            0x0C80,
            0x0CFF
        )
        return min(
            1.0,
            script / 100.0
        )

    if language == "Hindi":
        script = count_script_chars(
            text,
            0x0900,
            0x097F
        )
        return min(
            1.0,
            script / 100.0
        )

    alpha = sum(
        ch.isalpha()
        for ch in text
    )

    return min(
        1.0,
        alpha / 300.0
    )


# ============================================================
# LANGUAGE DETECTION
# ============================================================

def detect_language(pdf_bytes, filename):
    sample = extract_text_sample(
        pdf_bytes,
        3
    )

    # IMPORTANT:
    # The real Kannada PDF has a legacy embedded font.
    # Its extracted text looks Latin-like.
    # Therefore filename is checked BEFORE Latin detection.
    low = filename.casefold()

    if any(
        x in low
        for x in (
            "kannada",
            "ಕನ್ನಡ",
            "kan",
        )
    ):
        return "Kannada"

    if any(
        x in low
        for x in (
            "hindi",
            "हिंदी",
            "hin",
        )
    ):
        return "Hindi"

    kannada = count_script_chars(
        sample,
        0x0C80,
        0x0CFF
    )

    devanagari = count_script_chars(
        sample,
        0x0900,
        0x097F
    )

    latin = sum(
        ch.isalpha()
        and ord(ch) < 0x0250
        for ch in sample
    )

    if kannada >= 20:
        return "Kannada"

    if devanagari >= 20:
        return "Hindi"

    if latin >= 20:
        return "English"

    if TESSERACT_AVAILABLE:
        try:
            ktext = ocr_page_cached(
                pdf_bytes,
                1,
                "Kannada",
                120
            )

            if count_script_chars(
                ktext,
                0x0C80,
                0x0CFF
            ) >= 10:
                return "Kannada"

            htext = ocr_page_cached(
                pdf_bytes,
                1,
                "Hindi",
                120
            )

            if count_script_chars(
                htext,
                0x0900,
                0x097F
            ) >= 10:
                return "Hindi"

        except Exception:
            pass

    return "English"


# ============================================================
# TEXT CLEANING
# ============================================================

def clean_page_lines(text):
    lines = []

    for raw in (text or "").splitlines():
        line = " ".join(
            raw.split()
        ).strip()

        if not line:
            continue

        if re.fullmatch(
            r"[0-9०-९೦-೯\s|./-]{1,12}",
            line
        ):
            continue

        if re.fullmatch(
            r"(?i)(page|pg)\s*[0-9]+",
            line
        ):
            continue

        if line.casefold() in {
            "www",
            "www.",
            "contents",
            "index",
            "copyright",
        }:
            continue

        lines.append(line)

    return lines


def remove_repeated_lines(page_texts):
    total = len(page_texts)

    if total < 3:
        return page_texts

    counts = {}

    for text in page_texts:
        seen = set(
            clean_page_lines(text)
        )

        for line in seen:
            if len(line) >= 5:
                counts[line] = (
                    counts.get(line, 0) + 1
                )

    repeated = {
        line
        for line, count in counts.items()
        if count >= max(
            3,
            int(total * 0.65)
        )
    }

    cleaned = []

    for text in page_texts:
        kept = [
            line
            for line in clean_page_lines(text)
            if line not in repeated
        ]

        cleaned.append(
            "\n".join(kept)
        )

    return cleaned


# ============================================================
# WORKER-SAFE SOURCE EXTRACTION
# ============================================================

def extract_source_text_uncached(
    pdf_bytes,
    start_page,
    end_page,
    language
):
    """
    Pure function.

    It does NOT access Streamlit session_state.
    """

    page_texts = []

    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    try:
        for page_number in range(
            start_page,
            end_page + 1
        ):
            raw = normalize_text(
                doc[
                    page_number - 1
                ].get_text("text")
                or ""
            )

            quality = page_text_quality(
                raw,
                language
            )

            if quality >= 0.35:
                page_texts.append(
                    f"[PDF PAGE {page_number}]\n{raw}"
                )
                continue

            if not TESSERACT_AVAILABLE:
                if raw:
                    page_texts.append(
                        f"[PDF PAGE {page_number}]\n{raw}"
                    )
                continue

            page = doc[
                page_number - 1
            ]

            pix = page.get_pixmap(
                matrix=fitz.Matrix(
                    140 / 72.0,
                    140 / 72.0
                ),
                alpha=False,
                colorspace=fitz.csRGB,
            )

            image = Image.frombytes(
                "RGB",
                [
                    pix.width,
                    pix.height
                ],
                pix.samples,
            )

            image = ImageOps.autocontrast(
                ImageOps.grayscale(image)
            )

            lang = {
                "Kannada": "kan",
                "Hindi": "hin",
                "English": "eng",
            }.get(
                language,
                "eng"
            )

            try:
                ocr = pytesseract.image_to_string(
                    image,
                    lang=lang,
                    config="--psm 6",
                )
            except Exception:
                ocr = pytesseract.image_to_string(
                    image,
                    config="--psm 6",
                )

            ocr = normalize_text(
                ocr
            )

            if ocr:
                page_texts.append(
                    f"[PDF PAGE {page_number}]\n{ocr}"
                )
            elif raw:
                page_texts.append(
                    f"[PDF PAGE {page_number}]\n{raw}"
                )

    finally:
        doc.close()

    return "\n\n".join(
        remove_repeated_lines(
            page_texts
        )
    ).strip()


@st.cache_data(show_spinner=False)
def extract_source_text_cached(
    pdf_bytes,
    start_page,
    end_page,
    language
):
    return extract_source_text_uncached(
        pdf_bytes,
        start_page,
        end_page,
        language
    )


# ============================================================
# KANNADA TOC DETECTION
# ============================================================

def find_kannada_toc_page_fast(
    pdf_bytes,
    page_count
):
    """
    Fast path.

    The real sample Kannada PDF contains a legacy TOC marker such as
    ¥Àj«r in its embedded text. Therefore we do not OCR all first 18 pages.
    """

    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    try:
        for page in range(
            1,
            min(
                page_count,
                KANNADA_TOC_SCAN_PAGES
            ) + 1
        ):
            text = (
                doc[
                    page - 1
                ].get_text("text")
                or ""
            )

            if any(
                marker in text
                for marker in (
                    "ಪರಿವಿಡಿ",
                    "ವಿಷಯಸೂಚಿ",
                    "ವಿಷಯ ಸೂಚಿ",
                    "¥Àj«r",
                    "PÀæ. ¸ÀA.",
                )
            ):
                return page

    finally:
        doc.close()

    return None


def find_kannada_toc_page(
    pdf_bytes,
    page_count
):
    """
    Slower OCR fallback if the embedded TOC marker is unavailable.
    """

    if not TESSERACT_AVAILABLE:
        return None

    best_page = None
    best_score = 0

    for page in range(
        1,
        min(
            page_count,
            KANNADA_TOC_SCAN_PAGES
        ) + 1
    ):
        text = normalize_kannada_text(
            ocr_page_cached(
                pdf_bytes,
                page,
                "Kannada",
                KANNADA_TOC_DPI
            )
        )

        low = text.casefold()
        score = 0

        if any(
            key.casefold() in low
            for key in KANNADA_TOC_KEYWORDS
        ):
            score += 20

        if (
            "ಗದ್ಯಭಾಗ" in text
            or "ಪದ್ಯಭಾಗ" in text
        ):
            score += 5

        if len(
            re.findall(
                r"(?m)^\s*[0-9]+\s*[.)-]",
                text
            )
        ) >= 3:
            score += 5

        if len(text) > 250:
            score += 1

        if score > best_score:
            best_score = score
            best_page = page

    if best_score >= 20:
        return best_page

    return None


def group_ocr_words_by_line(
    data,
    min_conf=40
):
    words = []

    for i, raw in enumerate(
        data.get("text", [])
    ):
        text = str(raw).strip()

        if not text:
            continue

        try:
            conf = float(
                data["conf"][i]
            )
        except Exception:
            conf = 0

        if conf < min_conf:
            continue

        x = int(
            data["left"][i]
        )
        y = int(
            data["top"][i]
        )

        words.append(
            (y, x, text)
        )

    words.sort()

    groups = []

    for y, x, text in words:
        if (
            not groups
            or y - groups[-1]["y"] > 30
        ):
            groups.append({
                "y": y,
                "words": [
                    (x, text)
                ]
            })
        else:
            groups[-1]["words"].append(
                (x, text)
            )
            groups[-1]["y"] = int(
                (
                    groups[-1]["y"]
                    + y
                ) / 2
            )

    return groups


def extract_kannada_toc_rows(
    pdf_bytes,
    toc_page
):
    """
    Extract titles from the left/title column.

    This is tuned to the actual sample TOC layout.
    """

    if not TESSERACT_AVAILABLE:
        return []

    image = render_page(
        pdf_bytes,
        toc_page,
        KANNADA_TOC_DPI
    )

    try:
        data = pytesseract.image_to_data(
            image,
            lang="kan",
            config="--psm 4",
            output_type=pytesseract.Output.DICT,
        )
    except Exception:
        data = pytesseract.image_to_data(
            image,
            config="--psm 4",
            output_type=pytesseract.Output.DICT,
        )

    groups = group_ocr_words_by_line(
        data,
        min_conf=40
    )

    # Important:
    # Keep only left/title column.
    # Author and printed-page columns are to the right.
    x_limit = image.width * 0.44

    title_groups = []

    for group in groups:
        filtered = [
            (x, text)
            for x, text
            in group["words"]
            if x < x_limit
        ]

        if filtered:
            title_groups.append({
                "y": group["y"],
                "words": filtered,
            })

    rows = []
    current_kind = "other"

    for group in title_groups:
        line = clean_title(
            " ".join(
                text
                for _, text
                in sorted(
                    group["words"]
                )
            )
        )

        if not line:
            continue

        if "ಗದ್ಯಭಾಗ" in line:
            current_kind = "prose"
            continue

        if "ಪದ್ಯಭಾಗ" in line:
            current_kind = "poem"
            continue

        if "ಪೂರಕ" in line:
            current_kind = "other"
            continue

        if "ರಚನೆ" in line:
            current_kind = "other"
            continue

        if (
            "ಪಾಠದ ಹೆಸರು" in line
            or line == "ಹೆಸರು"
        ):
            continue

        line = re.sub(
            r"^[0-9೦-೯\s.)-]+",
            "",
            line
        ).strip()

        if " - " in line:
            line = line.split(
                " - ",
                1
            )[0].strip()

        line = clean_title(
            line
        )

        if not line:
            continue

        if len(line) > 100:
            continue

        if count_script_chars(
            line,
            0x0C80,
            0x0CFF
        ) < 2:
            continue

        if looks_like_boilerplate_title(
            line
        ):
            continue

        if any(
            row["label"] == line
            for row in rows
        ):
            continue

        rows.append({
            "label": line,
            "kind": current_kind,
            "toc_order": len(rows),
        })

    # The actual sample has four prose + four poems + three other sources.
    # Only apply this when exactly 11 rows are recovered.
    if len(rows) == 11:
        for i, row in enumerate(rows):
            if i < 4:
                row["kind"] = "prose"
            elif i < 8:
                row["kind"] = "poem"
            else:
                row["kind"] = "other"

    return rows


def extract_toc_printed_page_starts(
    pdf_bytes,
    toc_page
):
    """
    The real sample TOC's embedded text contains the printed source starts:
    1, 7, 15, 22, 29, 33, 36, 41, 46, 49, 50.
    """

    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    try:
        raw = (
            doc[
                toc_page - 1
            ].get_text("text")
            or ""
        )
    finally:
        doc.close()

    return [
        int(x)
        for x in re.findall(
            r"(?m)^\s*(\d{1,3})\s*$",
            raw
        )
    ]


def find_kannada_marker_pages(
    pdf_bytes,
    page_count
):
    """
    Find real lesson-start markers from the embedded text layer.

    The sample legacy font represents 'ಪಾಠ ಪ್ರವೇಶ' approximately as:
    ¥ÁoÀ ¥ÀæªÉÃ±À
    """

    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    markers = []

    try:
        for page in range(
            1,
            page_count + 1
        ):
            text = (
                doc[
                    page - 1
                ].get_text("text")
                or ""
            )

            if (
                "ಪಾಠ ಪ್ರವೇಶ" in text
                or "¥ÁoÀ ¥ÀæªÉÃ±À" in text
            ):
                markers.append(page)

    finally:
        doc.close()

    return markers


def validate_kannada_sources(
    sources,
    page_count,
    toc_page
):
    if not (
        KANNADA_TOC_MIN_SOURCES
        <= len(sources)
        <= KANNADA_TOC_MAX_SOURCES
    ):
        return False

    previous = toc_page
    titles = set()
    starts = set()

    for source in sources:
        title = clean_title(
            source.get(
                "label",
                ""
            )
        )

        try:
            start = int(
                source["page_start"]
            )
            end = int(
                source["page_end"]
            )
        except Exception:
            return False

        if (
            not title
            or has_bad_unicode(title)
        ):
            return False

        if (
            start <= previous
            or start > page_count
        ):
            return False

        if (
            end < start
            or end > page_count
        ):
            return False

        if start in starts:
            return False

        if title.casefold() in titles:
            return False

        starts.add(start)
        titles.add(title.casefold())
        previous = start

    return True


def find_kannada_source_start_pages(
    pdf_bytes,
    toc_page,
    toc_rows,
    page_count
):
    """
    Fast Kannada source-boundary detection.

    1. Read source titles from TOC OCR.
    2. Read printed starting pages from the embedded TOC text.
    3. Find first real lesson marker.
    4. Infer PDF offset.
    5. Map every TOC printed page to PDF page.
    6. Trim every source to next_source_start - 1.
    """

    if not toc_rows:
        return []

    rows = sorted(
        toc_rows,
        key=lambda x: x["toc_order"]
    )

    printed = extract_toc_printed_page_starts(
        pdf_bytes,
        toc_page
    )

    if len(printed) != len(rows):
        return []

    marker_pages = find_kannada_marker_pages(
        pdf_bytes,
        page_count
    )

    if not marker_pages:
        return []

    first_printed = printed[0]
    first_pdf = marker_pages[0]

    offset = (
        first_pdf
        - first_printed
    )

    mapped = [
        number + offset
        for number in printed
    ]

    if any(
        page < 1
        or page > page_count
        for page in mapped
    ):
        return []

    if any(
        mapped[i] >= mapped[i + 1]
        for i in range(
            len(mapped) - 1
        )
    ):
        return []

    # Validate known lesson markers.
    # Supplementary sources do not necessarily contain the marker,
    # so marker_pages may be fewer than total sources.
    for index, marker in enumerate(
        marker_pages
    ):
        if index >= len(mapped):
            break

        if mapped[index] != marker:
            return []

    sources = []

    for row, start_page in zip(
        rows,
        mapped
    ):
        sources.append({
            "label": clean_title(
                row["label"]
            ),
            "kind": row.get(
                "kind",
                "other"
            ),
            "page_start": start_page,
            "page_end": page_count,
        })

    # CRITICAL SOURCE ISOLATION.
    for i in range(
        len(sources) - 1
    ):
        sources[i]["page_end"] = (
            sources[i + 1]["page_start"]
            - 1
        )

    if sources:
        sources[-1]["page_end"] = page_count

    return sources


# ============================================================
# GEMINI SOURCE FALLBACK
# ============================================================

KANNADA_SOURCE_DETECTION_SCHEMA = {
    "type": "object",
    "properties": {
        "sources": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string"
                    },
                    "kind": {
                        "type": "string",
                        "enum": [
                            "lesson",
                            "poem",
                            "story",
                            "vachana",
                            "prose",
                            "other",
                        ],
                    },
                    "page_start": {
                        "type": "integer"
                    },
                    "page_end": {
                        "type": "integer"
                    },
                },
                "required": [
                    "title",
                    "kind",
                    "page_start",
                    "page_end",
                ],
            },
        }
    },
    "required": [
        "sources"
    ],
}


def detect_kannada_sources_gemini_text(
    pdf_bytes,
    filename,
    page_count
):
    text = extract_source_text_cached(
        pdf_bytes,
        1,
        page_count,
        "Kannada"
    )

    prompt = f"""
You are identifying REAL instructional sources in a Kannada school textbook.

FILE: {filename}
TOTAL PDF PAGES: {page_count}

Return ONLY the JSON object requested by the schema.

A real source can be:
- lesson
- poem
- story
- vachana
- prose unit
- supplementary reading
- clearly separate composition unit

Do NOT create sources from:
- exercises
- activities
- questions
- answers
- grammar
- index
- contents
- publisher pages
- copyright pages
- page headers
- page footers
- "do it yourself"
- "now find out"

One source continues until the next REAL source begins.

Use the [PDF PAGE N] markers from the supplied text.

TEXT:
{text[:180000]}
"""

    raw, _provider = generate_ai(
        prompt,
        KANNADA_SOURCE_DETECTION_SCHEMA,
        "Gemini",
        {
            "gemini_key": get_gemini_key(),
            "groq_key": get_groq_key(),
        },
        allow_groq_fallback=False,
    )

    items = (
        raw.get(
            "sources",
            []
        )
        if isinstance(raw, dict)
        else []
    )

    sources = []

    for item in items:
        title = clean_title(
            item.get(
                "title",
                ""
            )
        )

        try:
            start = int(
                item.get(
                    "page_start"
                )
            )
            end = int(
                item.get(
                    "page_end"
                )
            )
        except Exception:
            continue

        if (
            not title
            or start < 1
            or end < start
            or end > page_count
        ):
            continue

        if (
            has_bad_unicode(title)
            or looks_like_boilerplate_title(title)
        ):
            continue

        sources.append({
            "label": title,
            "kind": str(
                item.get(
                    "kind",
                    "other"
                )
            ).lower(),
            "page_start": start,
            "page_end": end,
        })

    sources.sort(
        key=lambda x: x["page_start"]
    )

    for i in range(
        len(sources) - 1
    ):
        sources[i]["page_end"] = min(
            sources[i]["page_end"],
            sources[i + 1]["page_start"] - 1
        )

    return [
        source
        for source in sources
        if source["page_start"]
        <= source["page_end"]
    ]


def detect_kannada_sources(
    pdf_bytes,
    filename,
    page_count
):
    started = time.perf_counter()

    timing_log(
        f"Kannada source detection START: {filename}"
    )

    if TESSERACT_AVAILABLE:
        try:
            toc_page = find_kannada_toc_page_fast(
                pdf_bytes,
                page_count
            )

            if toc_page is None:
                toc_page = find_kannada_toc_page(
                    pdf_bytes,
                    page_count
                )

            if toc_page:
                timing_log(
                    f"Kannada TOC located at PDF page {toc_page}"
                )

                rows = extract_kannada_toc_rows(
                    pdf_bytes,
                    toc_page
                )

                timing_log(
                    f"Kannada TOC OCR recovered {len(rows)} source titles"
                )

                if len(rows) >= KANNADA_TOC_MIN_SOURCES:
                    sources = find_kannada_source_start_pages(
                        pdf_bytes,
                        toc_page,
                        rows,
                        page_count
                    )

                    if validate_kannada_sources(
                        sources,
                        page_count,
                        toc_page
                    ):
                        timing_log(
                            f"Kannada local TOC SUCCESS: "
                            f"{len(sources)} sources",
                            time.perf_counter()
                            - started
                        )

                        return sources

                    timing_log(
                        "Kannada local TOC failed validation"
                    )

        except Exception as exc:
            timing_log(
                f"Kannada local TOC failed: {exc}"
            )

    # Last resort:
    # Gemini gets extracted/OCR text, NOT the original PDF.
    if get_gemini_key():
        try:
            sources = detect_kannada_sources_gemini_text(
                pdf_bytes,
                filename,
                page_count
            )

            if len(sources) >= 2:
                timing_log(
                    f"Kannada Gemini source fallback SUCCESS: "
                    f"{len(sources)} sources",
                    time.perf_counter()
                    - started
                )

                return sources

        except Exception as exc:
            timing_log(
                f"Kannada Gemini source fallback failed: {exc}"
            )

    raise RuntimeError(
        "Could not reliably detect Kannada textbook sources."
    )


# ============================================================
# SOURCE DETECTION
# ============================================================

def detect_sources_for_pdf(
    pdf_bytes,
    filename,
    page_count,
    language
):
    if language == "Kannada":
        return detect_kannada_sources(
            pdf_bytes,
            filename,
            page_count
        )

    # English/Hindi:
    # one uploaded chapter/lesson PDF = one source.
    return [{
        "label": first_good_title(
            pdf_bytes,
            filename
        ),
        "kind": "lesson",
        "page_start": 1,
        "page_end": page_count,
    }]


# ============================================================
# SOURCE CACHE
# ============================================================

def prepare_sources(documents):
    result = []
    counter = 1

    for document in documents:
        for source in document["sources"]:
            item = dict(source)

            item.update({
                "source_id": f"S{counter}",
                "source_pdf": document["filename"],
                "pdf_bytes": document["bytes"],
                "language": document["language"],
            })

            result.append(item)
            counter += 1

    return result


def get_source_cache_key(source):
    return (
        f"{sha256_bytes(source['pdf_bytes'])}:"
        f"{source['page_start']}:"
        f"{source['page_end']}:"
        f"{source['language']}"
    )


def prepare_all_source_texts(sources):
    """
    OCR/text extraction happens ONCE.

    Tesseract is CPU-heavy on the Windows environment used for this project,
    so source extraction is kept sequential and cached.
    AI generation is where limited parallelism is used.
    """

    started = time.perf_counter()

    timing_log(
        f"SOURCE TEXT PREPARATION START: {len(sources)} sources"
    )

    missing = []

    for source in sources:
        key = get_source_cache_key(
            source
        )

        if (
            key
            not in st.session_state.source_content_cache
        ):
            missing.append(source)

    if missing:
        progress = st.progress(
            0,
            text="Preparing textbook source text..."
        )

        for index, source in enumerate(
            missing,
            start=1
        ):
            source_started = time.perf_counter()

            text = extract_source_text_uncached(
                source["pdf_bytes"],
                source["page_start"],
                source["page_end"],
                source["language"]
            )

            if len(text.strip()) < 100:
                progress.empty()

                raise RuntimeError(
                    "Too little readable content for "
                    f"source '{source['label']}'."
                )

            st.session_state.source_content_cache[
                get_source_cache_key(source)
            ] = text

            progress.progress(
                index / len(missing),
                text=(
                    f"Prepared source "
                    f"{index}/{len(missing)}: "
                    f"{source['label']}"
                )
            )

            timing_log(
                f"Source text ready: {source['source_id']}",
                time.perf_counter()
                - source_started
            )

        progress.empty()

    timing_log(
        f"SOURCE TEXT PREPARATION COMPLETE: "
        f"{len(sources)} sources",
        time.perf_counter()
        - started
    )


# ============================================================
# JSON SCHEMAS
# ============================================================

def quiz_item_schema(
    closed=False
):
    schema = {
        "type": "object",
        "properties": {
            "source_id": {
                "type": "string"
            },
            "question": {
                "type": "string"
            },
            "options": {
                "type": "array",
                "items": {
                    "type": "string"
                },
            },
            "correct_answer": {
                "type": "string",
                "enum": [
                    "A",
                    "B",
                    "C",
                    "D",
                ],
            },
            "explanation": {
                "type": "string"
            },
            "source_evidence": {
                "type": "string"
            },
        },
        "required": [
            "source_id",
            "question",
            "options",
            "correct_answer",
            "explanation",
            "source_evidence",
        ],
    }

    if closed:
        schema["additionalProperties"] = False

    return schema


def flashcard_item_schema(
    closed=False
):
    schema = {
        "type": "object",
        "properties": {
            "source_id": {
                "type": "string"
            },
            "front": {
                "type": "string"
            },
            "back": {
                "type": "string"
            },
            "source_evidence": {
                "type": "string"
            },
        },
        "required": [
            "source_id",
            "front",
            "back",
            "source_evidence",
        ],
    }

    if closed:
        schema["additionalProperties"] = False

    return schema


def generation_schema(
    mode,
    closed=False
):
    item = (
        quiz_item_schema(closed)
        if mode == "Quiz"
        else flashcard_item_schema(closed)
    )

    schema = {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": item,
            }
        },
        "required": [
            "items"
        ],
    }

    if closed:
        schema["additionalProperties"] = False

    return schema


def strip_additional_properties(
    schema
):
    """
    Gemini-compatible schema.

    This fixes the exact 400 INVALID_ARGUMENT problem where
    additional_properties/additionalProperties was rejected.
    """

    if isinstance(schema, dict):
        return {
            key: strip_additional_properties(
                value
            )
            for key, value in schema.items()
            if key != "additionalProperties"
        }

    if isinstance(schema, list):
        return [
            strip_additional_properties(
                item
            )
            for item in schema
        ]

    return schema


def add_closed_objects(schema):
    """
    Groq strict JSON-schema mode requires closed objects.
    """

    if isinstance(schema, dict):
        result = {
            key: add_closed_objects(
                value
            )
            for key, value in schema.items()
        }

        if result.get("type") == "object":
            result[
                "additionalProperties"
            ] = False

        return result

    if isinstance(schema, list):
        return [
            add_closed_objects(
                item
            )
            for item in schema
        ]

    return schema


# ============================================================
# PROMPT SIZE CONTROL
# ============================================================

def estimate_prompt_tokens(text, language):
    """
    Conservative token estimate used only for Groq request budgeting.
    Indic scripts intentionally use a more conservative estimate.
    """
    text = text or ""

    if language == "Kannada":
        chars_per_token = 1.0
    elif language == "Hindi":
        chars_per_token = 1.05
    else:
        chars_per_token = 3.5

    return int(len(text) / chars_per_token) + 1


def groq_source_char_budget(language):
    return GROQ_MAX_SOURCE_CHARS.get(
        language,
        GROQ_MAX_SOURCE_CHARS["English"]
    )


def completion_tokens_for_count(count):
    try:
        count = int(count)
    except Exception:
        count = 5

    count = max(1, min(10, count))

    return GROQ_MAX_COMPLETION_TOKENS_BY_COUNT.get(
        count,
        MAX_COMPLETION_TOKENS
    )


def compact_source_text(
    text,
    max_chars,
    language="English",
    target_tokens=None
):
    """
    Keep a representative beginning/middle/end excerpt.

    The character cap is combined with a conservative token estimate
    when a token target is supplied.
    """
    text = normalize_text(text)

    if target_tokens is not None:
        if language == "Kannada":
            chars_per_token = 1.0
        elif language == "Hindi":
            chars_per_token = 1.05
        else:
            chars_per_token = 3.5

        token_char_cap = int(
            max(1, target_tokens) * chars_per_token
        )
        max_chars = min(max_chars, token_char_cap)

    if len(text) <= max_chars:
        return text

    first = int(max_chars * 0.55)
    middle = int(max_chars * 0.25)
    last = max_chars - first - middle

    midpoint = len(text) // 2
    middle_start = max(
        0,
        midpoint - middle // 2
    )

    return (
        text[:first]
        + "\n\n[...middle of source omitted to keep request small...]\n\n"
        + text[middle_start:middle_start + middle]
        + "\n\n[...section omitted to keep request small...]\n\n"
        + text[-last:]
    )


# ============================================================
# PROMPTS
# ============================================================

def language_rule(language):
    if language == "Kannada":
        return (
            "Write all generated content in natural, grammatically "
            "correct Kannada script. Do not transliterate."
        )

    if language == "Hindi":
        return (
            "Write all generated content in natural, grammatically "
            "correct Hindi Devanagari. Do not transliterate."
        )

    return "Write all generated content in clear natural English."


def build_source_manifest(
    batch
):
    return "\n".join(
        f"SOURCE_ID={source['source_id']} | "
        f"TITLE={source['label']} | "
        f"TYPE={source['kind']} | "
        f"PAGES={source['page_start']}-{source['page_end']}"
        for source in batch
    )


def build_quiz_prompt(
    batch,
    count,
    source_texts,
    provider="Gemini"
):
    blocks = []

    for source in batch:
        text = source_texts[
            source["source_id"]
        ]

        blocks.append(
            f"""
===== BEGIN SOURCE {source['source_id']} =====
TITLE: {source['label']}
TYPE: {source['kind']}
PDF PAGES: {source['page_start']}-{source['page_end']}

CONTENT:
{compact_source_text(
                text,
                (
                    GEMINI_MAX_SOURCE_CHARS
                    if provider == "Gemini"
                    else groq_source_char_budget(
                        source["language"]
                    )
                ),
                source["language"]
            )}

===== END SOURCE {source['source_id']} =====
"""
        )

    expected = (
        len(batch) * count
    )

    return f"""
You are a careful school textbook MCQ generator.

Generate EXACTLY {count} questions for EACH source.
TOTAL REQUIRED: {expected}

SOURCE MANIFEST:
{build_source_manifest(batch)}

{language_rule(batch[0]['language'])}

STRICT RULES:

1. Use ONLY the supplied textbook content.
2. Do NOT use outside knowledge.
3. NEVER mix information between different sources.
4. Every question MUST use the SOURCE_ID of the source it came from.
5. Create normal single-answer MCQs.
6. Do NOT create fill-in-the-blank questions.
7. Exactly four distinct options: A, B, C, D.
8. Exactly one option is correct.
9. Questions should test important concepts, events, meanings,
   relationships, sequence, cause/effect and comprehension.
10. Avoid trivial questions about wording or page numbers.
11. Never ask about PDF metadata, OCR or SOURCE_ID.
12. Never invent names, dates, facts or examples.
13. The explanation must be supported by the same source.
14. source_evidence must be a SHORT faithful phrase or sentence
    from the same source.
15. Never output replacement characters such as � or ▯.
16. Return exactly {count} valid questions for every SOURCE_ID.
17. Return ONLY the JSON object.

QUALITY ANCHOR:
Generate questions strictly from the provided textbook source.
Do not introduce external facts, even if those facts are generally true.

SOURCE CONTENT:
{''.join(blocks)}
"""


def build_flashcard_prompt(
    batch,
    count,
    source_texts,
    provider="Gemini"
):
    blocks = []

    for source in batch:
        text = source_texts[
            source["source_id"]
        ]

        blocks.append(
            f"""
===== BEGIN SOURCE {source['source_id']} =====
TITLE: {source['label']}
TYPE: {source['kind']}
PDF PAGES: {source['page_start']}-{source['page_end']}

CONTENT:
{compact_source_text(
                text,
                (
                    GEMINI_MAX_SOURCE_CHARS
                    if provider == "Gemini"
                    else groq_source_char_budget(
                        source["language"]
                    )
                ),
                source["language"]
            )}

===== END SOURCE {source['source_id']} =====
"""
        )

    expected = (
        len(batch) * count
    )

    return f"""
You are a careful school textbook revision-flashcard generator.

Generate EXACTLY {count} flashcards for EACH source.
TOTAL REQUIRED: {expected}

SOURCE MANIFEST:
{build_source_manifest(batch)}

{language_rule(batch[0]['language'])}

STRICT RULES:

1. Use ONLY the supplied textbook content.
2. Never use outside knowledge.
3. Never mix information between sources.
4. Every card MUST use its correct SOURCE_ID.
5. Front = a concise textbook-based question/concept/prompt.
6. Back = the answer supported by the same source.
7. source_evidence must support the back.
8. Do not ask about PDF metadata, OCR or page numbers.
9. Do not invent facts.
10. Never output replacement characters such as � or ▯.
11. Return exactly {count} cards for every SOURCE_ID.
12. Return exactly ONE JSON OBJECT at the root.
13. The root object MUST contain an "items" array.
14. NEVER return an array as the root JSON value.
15. NEVER wrap the object inside another array.
16. Each element of "items" MUST be one complete flashcard object.
17. Do not output any text before or after the JSON.

SOURCE CONTENT:
{''.join(blocks)}
"""


# ============================================================
# GEMINI
# ============================================================

def wait_for_gemini_slot():
    global _last_gemini_request_time

    with _gemini_request_lock:
        now = time.monotonic()
        elapsed = now - _last_gemini_request_time

        if (
            _last_gemini_request_time > 0
            and elapsed < GEMINI_REQUEST_STAGGER_SECONDS
        ):
            time.sleep(
                GEMINI_REQUEST_STAGGER_SECONDS - elapsed
            )

        _last_gemini_request_time = time.monotonic()


def sleep_backoff(attempt):
    import time
    delay = min(2 ** (attempt - 1), 8)
    time.sleep(delay)


def gemini_generate(
    prompt,
    schema,
    api_key
):
    if not api_key:
        raise RuntimeError(
            "Gemini API key is not configured."
        )

    try:
        from google import genai
        from google.genai import types

        try:
            # Disable the SDK's own transient retry multiplication.
            # The application owns the retry policy.
            retry_options = types.HttpRetryOptions(
                attempts=1
            )

            http_options = types.HttpOptions(
                timeout=GEMINI_TIMEOUT_MS,
                retry_options=retry_options
            )

            client = genai.Client(
                api_key=api_key,
                http_options=http_options
            )

        except Exception:
            # Compatibility fallback for older google-genai versions.
            try:
                http_options = types.HttpOptions(
                    timeout=GEMINI_TIMEOUT_MS
                )

                client = genai.Client(
                    api_key=api_key,
                    http_options=http_options
                )

            except Exception:
                client = genai.Client(
                    api_key=api_key
                )

    except Exception as exc:
        raise RuntimeError(
            f"Could not initialize Gemini client: {exc}"
        ) from exc

    last_error = None

    for attempt in range(
        1,
        MAX_RETRIES + 1
    ):
        try:
            started = time.perf_counter()

            wait_for_gemini_slot()

            runtime_log(
                f"Gemini request START attempt {attempt}"
            )

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=(
                    types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=strip_additional_properties(
                            schema
                        ),
                    )
                    if GEMINI_MODEL.startswith(
                        "gemini-3.7"
                    )
                    else types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=strip_additional_properties(
                            schema
                        ),
                        temperature=0.1,
                    )
                ),
            )

            text = getattr(
                response,
                "text",
                None
            )

            if not text:
                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            result = json.loads(
                text
            )

            if not isinstance(result, dict):
                raise RuntimeError(
                    "Gemini returned JSON, but the top-level value "
                    "was not an object."
                )

            if not isinstance(result.get("items"), list):
                raise RuntimeError(
                    "Gemini returned JSON without a valid 'items' array."
                )

            runtime_log(
                "Gemini request COMPLETE "
                f"attempt {attempt} "
                f"({time.perf_counter() - started:.2f}s)"
            )

            return result

        except Exception as exc:
            last_error = exc

            if is_quota_exhausted_error(
                exc
            ):
                raise RuntimeError(
                    "Gemini daily/request quota is exhausted. "
                    "Stopped without additional retries."
                ) from exc

            # Previous project error:
            # 400 INVALID_ARGUMENT because additionalProperties was sent.
            # We already strip it, but keep a JSON-only fallback for SDK/API
            # schema incompatibility.
            if (
                "400" in str(exc)
                or "invalid_argument"
                in str(exc).lower()
            ):
                try:
                    wait_for_gemini_slot()

                    runtime_log(
                        "Gemini structured schema rejected; "
                        "trying JSON-only fallback"
                    )

                    response = client.models.generate_content(
                        model=GEMINI_MODEL,
                        contents=(
                            prompt
                            + """
Return syntactically valid JSON only.
Use exactly this structure:
{
  "items": [
    {
      "source_id": "...",
      "...": "..."
    }
  ]
}
"""
                        ),
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            temperature=0.1,
                        ),
                    )

                    text = getattr(
                        response,
                        "text",
                        None
                    )

                    if not text:
                        raise RuntimeError(
                            "Gemini JSON fallback returned empty output."
                        )

                    fallback_result = json.loads(
                        text
                    )

                    if not isinstance(
                        fallback_result,
                        dict
                    ):
                        raise RuntimeError(
                            "Gemini JSON fallback returned a non-object."
                        )

                    if not isinstance(
                        fallback_result.get("items"),
                        list
                    ):
                        raise RuntimeError(
                            "Gemini JSON fallback returned no valid 'items' array."
                        )

                    return fallback_result

                except Exception as fallback_exc:
                    last_error = fallback_exc

            error_text = str(exc)

            transient_gemini_error = (
                "429" in error_text
                or "503" in error_text
                or "504" in error_text
                or "unavailable" in error_text.lower()
                or "timeout" in error_text.lower()
                or "deadline" in error_text.lower()
            )

            if transient_gemini_error:
                mark_gemini_cooldown()

            if (
                transient_gemini_error
                and attempt < MAX_RETRIES
            ):
                runtime_log(
                    "Gemini transient error; "
                    f"retrying with exponential backoff "
                    f"(attempt {attempt + 1}/{MAX_RETRIES})"
                )

                sleep_backoff(
                    attempt
                )

                continue

            break

    raise RuntimeError(
        str(last_error)
    )


# ============================================================
# GROQ MODEL DISCOVERY
# ============================================================


def get_groq_client(api_key):
    """Create one Groq client per API key."""
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not configured."
        )

    with _groq_cache_lock:
        if api_key in _groq_client_cache:
            return _groq_client_cache[api_key]

        try:
            from groq import Groq
        except ImportError as exc:
            raise RuntimeError(
                "Groq package is not installed. "
                "Run: pip install -U groq"
            ) from exc

        try:
            client = Groq(
                api_key=api_key,
                timeout=GROQ_TIMEOUT_SECONDS
            )
        except TypeError:
            client = Groq(
                api_key=api_key
            )

        _groq_client_cache[api_key] = client
        return client


def resolve_groq_model_for_key(api_key):
    """Resolve the accessible Groq model once per API key."""
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not configured."
        )

    with _groq_cache_lock:
        cached = _groq_model_cache.get(api_key)

    if cached:
        return cached

    preferred = [
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
        "qwen/qwen3.6-27b",
    ]

    client = get_groq_client(api_key)

    try:
        models = client.models.list()
        ids = []

        for item in getattr(models, "data", []) or []:
            model_id = getattr(item, "id", None)
            if model_id:
                ids.append(str(model_id))

        runtime_log(
            "Groq accessible models: " + ", ".join(ids)
        )

        selected = None

        for model_id in preferred:
            if model_id in ids:
                selected = model_id
                break

        if selected is None:
            for model_id in ids:
                low = model_id.lower()
                if (
                    "whisper" not in low
                    and "prompt-guard" not in low
                    and "orpheus" not in low
                    and "compound" not in low
                ):
                    selected = model_id
                    break

        if selected:
            with _groq_cache_lock:
                _groq_model_cache[api_key] = selected
            return selected

    except Exception as exc:
        runtime_log(
            f"Groq model discovery failed: {exc}"
        )

    with _groq_cache_lock:
        _groq_model_cache[api_key] = GROQ_MODEL

    return GROQ_MODEL


# ============================================================
# GROQ
# ============================================================

def groq_generate(
    prompt,
    schema,
    api_key,
    max_completion_tokens=MAX_COMPLETION_TOKENS,
    use_json_object=False
):
    """Generate structured JSON using the verified Groq model."""

    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not configured."
        )

    client = get_groq_client(api_key)

    # Resolve the model once for the SAME API key used by this app.
    active_model = resolve_groq_model_for_key(api_key)
    runtime_log(f"Groq selected model: {active_model}")

    # Groq strict JSON Schema requires every object to be closed.
    groq_schema = add_closed_objects(schema)
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            started = time.perf_counter()

            runtime_log(
                f"Groq request START attempt {attempt} "
                f"model={active_model}"
            )

            completion = client.chat.completions.create(
                model=active_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a careful school textbook quiz "
                            "and flashcard generator. Use ONLY the "
                            "provided textbook content. Do not use "
                            "outside knowledge. Return ONLY the JSON "
                            "object required by the schema."
                        ),
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                reasoning_effort="low",
                temperature=0.1,
                max_completion_tokens=max_completion_tokens,
                response_format=(
                    {
                        "type": "json_object"
                    }
                    if use_json_object
                    else {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "namma_generation",
                            "strict": True,
                            "schema": groq_schema,
                        },
                    }
                ),
            )

            content = completion.choices[0].message.content

            if not content:
                raise RuntimeError(
                    "Groq returned empty content. "
                    "The model produced no final JSON response."
                )

            result = json.loads(content)

            # Flashcard JSON mode can occasionally return:
            # [{"items": [...]}]
            # instead of:
            # {"items": [...]}
            # Safely unwrap that single wrapper. The actual
            # flashcard objects are still validated later by
            # normalize_flashcard().
            if use_json_object and isinstance(result, list):
                if (
                    len(result) == 1
                    and isinstance(result[0], dict)
                    and isinstance(result[0].get("items"), list)
                ):
                    runtime_log(
                        "Groq flashcard JSON wrapper detected; "
                        "unwrapping single-item root array."
                    )
                    result = result[0]

            if not isinstance(result, dict):
                raise RuntimeError(
                    "Groq returned JSON, but the top-level value "
                    "was not an object."
                )

            if not isinstance(result.get("items"), list):
                raise RuntimeError(
                    "Groq returned JSON without a valid 'items' array."
                )

            runtime_log(
                f"Groq request COMPLETE attempt {attempt} "
                f"({time.perf_counter() - started:.2f}s) "
                f"items={len(result['items'])}"
            )

            return result

        except Exception as exc:
            last_error = exc
            error_text = str(exc)
            lower_error = error_text.lower()

            runtime_log(f"Groq ERROR: {error_text}")

            if (
                "401" in error_text
                or "authentication" in lower_error
                or "invalid api key" in lower_error
            ):
                raise RuntimeError(
                    "Groq API key is invalid or not being loaded "
                    "by Streamlit. Check GROQ_API_KEY in "
                    ".streamlit/secrets.toml."
                ) from exc

            if "403" in error_text:
                raise RuntimeError(
                    "Groq returned HTTP 403 Forbidden. "
                    "The API key/account/project was denied access."
                ) from exc

            if (
                "404" in error_text
                or "model_not_found" in lower_error
                or "does not exist" in lower_error
            ):
                raise RuntimeError(
                    f"Groq model '{active_model}' was rejected by the API. "
                    "The app queried the models endpoint using the same key "
                    "before generation. Check the Streamlit terminal log for "
                    "the accessible model list."
                ) from exc

            if (
                "413" in error_text
                or "request too large" in lower_error
                or (
                    "rate_limit_exceeded" in lower_error
                    and "tokens per minute" in lower_error
                )
            ):
                raise RuntimeError(
                    "Groq request was too large for the current 8,000 TPM limit. "
                    "The app now uses one source per request, smaller textbook excerpts, "
                    "and a lower completion-token limit."
                ) from exc

            if "429" in error_text:
                if attempt < MAX_RETRIES:
                    runtime_log(
                        "Groq rate limit; retrying after backoff."
                    )
                    sleep_backoff(attempt)
                    continue
                raise RuntimeError(
                    "Groq rate limit reached after retries."
                ) from exc

            if is_retryable_error(exc) and attempt < MAX_RETRIES:
                runtime_log(
                    "Groq transient error; retrying after backoff."
                )
                sleep_backoff(attempt)
                continue

            break

    raise RuntimeError(
        f"Groq generation failed: {last_error}"
    )


# ============================================================
# AI ROUTER
# ============================================================

def generate_ai(
    prompt,
    schema,
    requested_provider,
    config,
    allow_groq_fallback=True,
    groq_completion_tokens=MAX_COMPLETION_TOKENS,
    groq_json_object=False
):
    if isinstance(prompt, dict):
        prompts = prompt
    else:
        prompts = {
            "Gemini": prompt,
            "Groq": prompt,
        }

    primary = choose_provider(
        requested_provider,
        config
    )

    # Once Gemini is known to be rate-limited/unavailable, do not
    # hammer it again for every remaining textbook source.
    if (
        primary == "Gemini"
        and gemini_is_in_cooldown()
        and config.get("groq_key")
        and allow_groq_fallback
    ):
        order = ["Groq"]
        runtime_log(
            "Gemini is in cooldown; using Groq for this request."
        )
    else:
        order = [primary]

    if requested_provider == "Auto" and order == [primary]:
        if (
            primary == "Gemini"
            and allow_groq_fallback
            and config.get("groq_key")
        ):
            order.append("Groq")
        elif (
            primary == "Groq"
            and config.get("gemini_key")
        ):
            order.append("Gemini")

    elif (
        order == [primary]
        and requested_provider == "Gemini"
        and allow_groq_fallback
        and config.get("groq_key")
    ):
        # Deadline-safe fallback: Gemini quota exhaustion can switch
        # to the verified Groq GPT-OSS 20B model.
        order.append("Groq")

    errors = []

    for provider in order:
        try:
            if provider == "Gemini":
                result = gemini_generate(
                    prompts.get(
                        "Gemini",
                        prompts.get("Groq", "")
                    ),
                    schema,
                    config.get("gemini_key", "")
                )
            else:
                result = groq_generate(
                    prompts.get(
                        "Groq",
                        prompts.get("Gemini", "")
                    ),
                    schema,
                    config.get("groq_key", ""),
                    max_completion_tokens=groq_completion_tokens,
                    use_json_object=groq_json_object
                )

            return result, provider

        except Exception as exc:
            errors.append(
                f"{provider}: {exc}"
            )

            # Gemini can temporarily return 503/429/unavailable.
            # If Groq is configured, fall back for any Gemini failure.
            if provider == "Gemini" and "Groq" in order:
                if is_retryable_error(exc) or any(
                    code in str(exc)
                    for code in ("429", "503", "504")
                ):
                    mark_gemini_cooldown()

                runtime_log(
                    "Gemini failed; falling back to verified Groq model."
                )
                continue

            if requested_provider == "Auto" and provider == "Gemini":
                continue

            if requested_provider != "Auto":
                break

    raise RuntimeError(
        " | ".join(errors)
    )


# ============================================================
# QUALITY VALIDATION
# ============================================================

def meaningful_tokens(
    text,
    language
):
    text = (
        text or ""
    ).casefold()

    if language == "Kannada":
        return set(
            token
            for token
            in re.findall(
                r"[\u0C80-\u0CFF]+",
                text
            )
            if len(token) >= 2
        )

    if language == "Hindi":
        return set(
            token
            for token
            in re.findall(
                r"[\u0900-\u097F]+",
                text
            )
            if len(token) >= 2
        )

    stop_words = {
        "the",
        "and",
        "that",
        "this",
        "with",
        "from",
        "which",
        "what",
        "when",
        "where",
        "were",
        "their",
        "there",
        "about",
    }

    return set(
        token
        for token
        in re.findall(
            r"[a-zA-Z]{3,}",
            text
        )
        if token not in stop_words
    )


def evidence_is_grounded(
    evidence,
    source_text,
    language
):
    evidence_tokens = meaningful_tokens(
        evidence,
        language
    )

    source_tokens = meaningful_tokens(
        source_text,
        language
    )

    if (
        not evidence_tokens
        or not source_tokens
    ):
        return True

    overlap = (
        len(
            evidence_tokens
            & source_tokens
        )
        / len(evidence_tokens)
    )

    return overlap >= 0.30


def normalize_question(
    item,
    source,
    source_text
):
    if not isinstance(
        item,
        dict
    ):
        return None

    if (
        str(
            item.get(
                "source_id",
                ""
            )
        )
        != source["source_id"]
    ):
        return None

    question = str(
        item.get(
            "question",
            ""
        )
    ).strip()

    options = item.get(
        "options"
    )

    answer = str(
        item.get(
            "correct_answer",
            ""
        )
    ).strip().upper()

    explanation = str(
        item.get(
            "explanation",
            ""
        )
    ).strip()

    evidence = str(
        item.get(
            "source_evidence",
            ""
        )
    ).strip()

    if not question:
        return None

    if (
        not isinstance(
            options,
            list
        )
        or len(options) != 4
    ):
        return None

    options = [
        str(option).strip()
        for option in options
    ]

    if any(
        not option
        for option in options
    ):
        return None

    if len(
        {
            option.casefold()
            for option in options
        }
    ) != 4:
        return None

    if answer not in {
        "A",
        "B",
        "C",
        "D",
    }:
        return None

    if (
        not explanation
        or not evidence
    ):
        return None

    all_text = " ".join(
        [
            question,
            *options,
            explanation,
            evidence,
        ]
    )

    if has_bad_unicode(
        all_text
    ):
        return None

    forbidden = (
        "fill in the blank",
        "fill in the blanks",
        "रिक्त स्थान",
        "खाली स्थान",
        "खाली जगह",
        "ಖಾಲಿ ಜಾಗ",
    )

    if any(
        item in question.casefold()
        for item in forbidden
    ):
        return None

    if not evidence_is_grounded(
        evidence,
        source_text,
        source["language"]
    ):
        return None

    answer_index = (
        "ABCD".index(answer)
    )

    return {
        "question": question,
        "options": options,
        "answer": answer,
        "answer_text": options[
            answer_index
        ],
        "explanation": explanation,
        "source_evidence": evidence,
        "source": source["label"],
        "source_pdf": source["source_pdf"],
        "language": source["language"],
        "page_start": source["page_start"],
        "page_end": source["page_end"],
    }


def normalize_flashcard(
    item,
    source,
    source_text
):
    if not isinstance(
        item,
        dict
    ):
        return None

    if (
        str(
            item.get(
                "source_id",
                ""
            )
        )
        != source["source_id"]
    ):
        return None

    front = str(
        item.get(
            "front",
            ""
        )
    ).strip()

    back = str(
        item.get(
            "back",
            ""
        )
    ).strip()

    evidence = str(
        item.get(
            "source_evidence",
            ""
        )
    ).strip()

    if (
        not front
        or not back
        or not evidence
    ):
        return None

    if has_bad_unicode(
        front
        + " "
        + back
        + " "
        + evidence
    ):
        return None

    if not evidence_is_grounded(
        evidence,
        source_text,
        source["language"]
    ):
        return None

    return {
        "front": front,
        "back": back,
        "source_evidence": evidence,
        "source": source["label"],
        "source_pdf": source["source_pdf"],
        "language": source["language"],
        "page_start": source["page_start"],
        "page_end": source["page_end"],
    }


# ============================================================
# BATCH GENERATION
# ============================================================

def chunk_sources(
    sources,
    size
):
    for i in range(
        0,
        len(sources),
        size
    ):
        yield sources[
            i:i + size
        ]


def generate_batch(
    batch,
    count,
    mode,
    provider,
    source_texts,
    ai_config
):
    schema = generation_schema(
        mode
    )

    if mode == "Quiz":
        prompts = {
            "Gemini": build_quiz_prompt(
                batch,
                count,
                source_texts,
                provider="Gemini"
            ),
            "Groq": build_quiz_prompt(
                batch,
                count,
                source_texts,
                provider="Groq"
            ),
        }
    else:
        prompts = {
            "Gemini": build_flashcard_prompt(
                batch,
                count,
                source_texts,
                provider="Gemini"
            ),
            "Groq": build_flashcard_prompt(
                batch,
                count,
                source_texts,
                provider="Groq"
            ),
        }

    raw, _provider = generate_ai(
        prompts,
        schema,
        provider,
        ai_config,
        allow_groq_fallback=True,
        groq_completion_tokens=completion_tokens_for_count(
            count
        ),
        groq_json_object=(mode == "Flashcards")
    )

    items = (
        raw.get(
            "items",
            []
        )
        if isinstance(
            raw,
            dict
        )
        else []
    )

    by_id = {
        source["source_id"]: source
        for source in batch
    }

    results = []

    for item in items:
        source_id = str(
            item.get(
                "source_id",
                ""
            )
        )

        source = by_id.get(
            source_id
        )

        if source is None:
            continue

        source_text = source_texts[
            source_id
        ]

        if mode == "Quiz":
            normalized = normalize_question(
                item,
                source,
                source_text
            )
        else:
            normalized = normalize_flashcard(
                item,
                source,
                source_text
            )

        if normalized:
            results.append(
                (
                    source_id,
                    normalized
                )
            )

    return results


def retry_missing_source(
    source,
    missing_count,
    mode,
    provider,
    source_texts,
    ai_config
):
    if missing_count <= 0:
        return []

    return generate_batch(
        [source],
        missing_count,
        mode,
        provider,
        source_texts,
        ai_config
    )


def run_generation(
    sources,
    count,
    mode,
    provider
):
    if not sources:
        return [], []

    ai_config = {
        "gemini_key": get_gemini_key(),
        "groq_key": get_groq_key(),
    }

    total_target = (
        len(sources)
        * count
    )

    errors = []

    results_by_source = {
        source["source_id"]: []
        for source in sources
    }

    # --------------------------------------------------------
    # SOURCE TEXT PREPARATION
    # --------------------------------------------------------

    prepare_all_source_texts(
        sources
    )

    source_texts = {
        source["source_id"]:
            st.session_state
            .source_content_cache[
                get_source_cache_key(
                    source
                )
            ]
        for source in sources
    }

    # --------------------------------------------------------
    # BATCHES
    # --------------------------------------------------------

    batches = list(
        chunk_sources(
            sources,
            SOURCES_PER_BATCH
        )
    )

    timing_log(
        f"GENERATION START: "
        f"{len(sources)} sources, "
        f"{len(batches)} batches, "
        f"target={total_target}, "
        f"mode={mode}"
    )

    if provider == "Auto":
        timing_log(
            "Provider mode: Auto (Gemini → Groq), "
            "with Gemini cooldown protection enabled."
        )

    progress = st.progress(
        0,
        text=(
            f"Generating batch "
            f"0/{len(batches)}..."
        )
    )

    def worker(batch):
        started = time.perf_counter()

        try:
            result = generate_batch(
                batch,
                count,
                mode,
                provider,
                source_texts,
                ai_config
            )

            return (
                batch,
                result,
                None,
                time.perf_counter()
                - started
            )

        except Exception as exc:
            return (
                batch,
                [],
                str(exc),
                time.perf_counter()
                - started
            )

    # Only network generation is parallel.
    # Streamlit state is NOT touched from worker threads.
    with ThreadPoolExecutor(
        max_workers=min(
            MAX_WORKERS,
            len(batches)
        )
    ) as executor:

        futures = {
            executor.submit(
                worker,
                batch
            ): batch
            for batch in batches
        }

        completed = 0

        for future in as_completed(
            futures
        ):
            (
                batch,
                result,
                error,
                elapsed
            ) = future.result()

            completed += 1

            for (
                source_id,
                item
            ) in result:

                existing = (
                    results_by_source[
                        source_id
                    ]
                )

                current_key = (
                    item["question"]
                    if mode == "Quiz"
                    else item["front"]
                ).casefold()

                duplicate = any(
                    current_key
                    == (
                        old["question"]
                        if mode == "Quiz"
                        else old["front"]
                    ).casefold()
                    for old in existing
                )

                if not duplicate:
                    existing.append(
                        item
                    )

            if error:
                errors.append({
                    "source": ", ".join(
                        source["label"]
                        for source in batch
                    ),
                    "error": error,
                })

            generated = sum(
                len(items)
                for items
                in results_by_source.values()
            )

            timing_log(
                f"Batch complete "
                f"{completed}/{len(batches)} "
                f"({len(result)} valid items)",
                elapsed
            )

            progress.progress(
                completed
                / len(batches),
                text=(
                    f"Completed batch "
                    f"{completed}/{len(batches)} • "
                    f"Generated "
                    f"{generated}/{total_target}"
                )
            )

    progress.empty()

    # --------------------------------------------------------
    # RETRY ONLY INCOMPLETE SOURCES
    # --------------------------------------------------------

    missing = []

    for source in sources:
        current = len(
            results_by_source[
                source["source_id"]
            ]
        )

        if current < count:
            missing.append(
                (
                    source,
                    count - current
                )
            )

    if missing:
        retry_progress = st.progress(
            0,
            text=(
                "Retrying incomplete "
                "sources only..."
            )
        )

        for index, (
            source,
            missing_count
        ) in enumerate(
            missing,
            start=1
        ):
            try:
                retry_result = (
                    retry_missing_source(
                        source,
                        missing_count,
                        mode,
                        provider,
                        source_texts,
                        ai_config
                    )
                )

                existing = (
                    results_by_source[
                        source["source_id"]
                    ]
                )

                for (
                    source_id,
                    item
                ) in retry_result:

                    if len(existing) >= count:
                        break

                    current_key = (
                        item["question"]
                        if mode == "Quiz"
                        else item["front"]
                    ).casefold()

                    duplicate = any(
                        current_key
                        == (
                            old["question"]
                            if mode == "Quiz"
                            else old["front"]
                        ).casefold()
                        for old in existing
                    )

                    if not duplicate:
                        existing.append(
                            item
                        )

            except Exception as exc:
                errors.append({
                    "source": source["label"],
                    "error": (
                        "Retry failed: "
                        f"{exc}"
                    ),
                })

            retry_progress.progress(
                index / len(missing),
                text=(
                    f"Retrying incomplete "
                    f"source {index}/"
                    f"{len(missing)}"
                )
            )

        retry_progress.empty()

    # --------------------------------------------------------
    # ORDER RESULTS
    # --------------------------------------------------------

    ordered = []

    for source in sources:
        ordered.extend(
            results_by_source[
                source["source_id"]
            ][:count]
        )

    timing_log(
        f"GENERATION COMPLETE: "
        f"{len(ordered)}/{total_target}"
    )

    return ordered, errors


# ============================================================
# PDF EXPORT
# ============================================================

def register_unicode_fonts():
    if not REPORTLAB_AVAILABLE:
        return

    candidates = [
        (
            "NotoSans",
            r"C:\Windows\Fonts\NotoSans-Regular.ttf"
        ),
        (
            "NotoSansDeva",
            r"C:\Windows\Fonts\NotoSansDevanagari-Regular.ttf"
        ),
        (
            "NotoSansKannada",
            r"C:\Windows\Fonts\NotoSansKannada-Regular.ttf"
        ),
        (
            "NotoSans",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
        ),
        (
            "NotoSansDeva",
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"
        ),
        (
            "NotoSansKannada",
            "/usr/share/fonts/truetype/noto/NotoSansKannada-Regular.ttf"
        ),
    ]

    registered = (
        pdfmetrics.getRegisteredFontNames()
    )

    for name, path in candidates:
        if (
            os.path.exists(path)
            and name not in registered
        ):
            try:
                pdfmetrics.registerFont(
                    TTFont(
                        name,
                        path
                    )
                )
            except Exception:
                pass


def export_font_for(language):
    if not REPORTLAB_AVAILABLE:
        return "Helvetica"

    names = (
        pdfmetrics.getRegisteredFontNames()
    )

    if (
        language == "Kannada"
        and "NotoSansKannada" in names
    ):
        return "NotoSansKannada"

    if (
        language == "Hindi"
        and "NotoSansDeva" in names
    ):
        return "NotoSansDeva"

    if "NotoSans" in names:
        return "NotoSans"

    return "Helvetica"


def make_quiz_pdf(quiz):
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError(
            "ReportLab is not installed."
        )

    register_unicode_fonts()

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = (
        getSampleStyleSheet()
    )

    story = [
        Paragraph(
            "NammaWeb AI Quiz",
            styles["Title"]
        ),
        Spacer(1, 12),
    ]

    for i, question in enumerate(
        quiz,
        1
    ):
        font = export_font_for(
            question.get(
                "language",
                "English"
            )
        )

        style = ParagraphStyle(
            f"q{i}",
            parent=styles[
                "BodyText"
            ],
            fontName=font,
            leading=15,
            spaceAfter=5,
        )

        story.append(
            Paragraph(
                f"Q{i}. "
                f"{question['question']}",
                style
            )
        )

        for letter, option in zip(
            "ABCD",
            question["options"]
        ):
            story.append(
                Paragraph(
                    f"{letter}. {option}",
                    style
                )
            )

        story.append(
            Paragraph(
                "Correct answer: "
                f"{question['answer']}. "
                f"{question['answer_text']}",
                style
            )
        )

        story.append(
            Paragraph(
                "Explanation: "
                f"{question['explanation']}",
                style
            )
        )

        story.append(
            Paragraph(
                "Source: "
                f"{question['source']} — "
                f"{question['source_pdf']} "
                f"pages "
                f"{question['page_start']}-"
                f"{question['page_end']}",
                style
            )
        )

        story.append(
            Spacer(1, 10)
        )

    doc.build(story)

    return buffer.getvalue()


def make_flashcards_pdf(cards):
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError(
            "ReportLab is not installed."
        )

    register_unicode_fonts()

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = (
        getSampleStyleSheet()
    )

    story = [
        Paragraph(
            "NammaWeb AI Flashcards",
            styles["Title"]
        ),
        Spacer(1, 12),
    ]

    for i, card in enumerate(
        cards,
        1
    ):
        font = export_font_for(
            card.get(
                "language",
                "English"
            )
        )

        style = ParagraphStyle(
            f"c{i}",
            parent=styles[
                "BodyText"
            ],
            fontName=font,
            leading=15,
            spaceAfter=5,
        )

        story.append(
            Paragraph(
                f"Card {i}: "
                f"{card['front']}",
                style
            )
        )

        story.append(
            Paragraph(
                f"Answer: {card['back']}",
                style
            )
        )

        story.append(
            Paragraph(
                "Source evidence: "
                f"{card['source_evidence']}",
                style
            )
        )

        story.append(
            Paragraph(
                "Source: "
                f"{card['source']} — "
                f"{card['source_pdf']} "
                f"pages "
                f"{card['page_start']}-"
                f"{card['page_end']}",
                style
            )
        )

        story.append(
            Spacer(1, 10)
        )

    doc.build(story)

    return buffer.getvalue()


# ============================================================
# LOGO HELPER — presentation-only fix
# ============================================================

def get_nammaweb_logo_html():
    """
    Embed the existing local logo as a data URI so Streamlit's
    HTML renderer does not try to resolve assets/... as a web URL.
    No generation/state/UI workflow is changed.
    """
    candidates = [
        Path(__file__).resolve().parent / "assets" / "nammaweb_logo_mark.png",
        Path.cwd() / "assets" / "nammaweb_logo_mark.png",
    ]

    logo_path = next((p for p in candidates if p.is_file()), None)

    if logo_path:
        try:
            encoded = base64.b64encode(
                logo_path.read_bytes()
            ).decode("ascii")
            return (
                '<img src="data:image/png;base64,'
                + encoded
                + '" alt="NammaWeb">'
            )
        except Exception:
            pass

    # Safe visual fallback only if the asset is genuinely unavailable.
    return '<span style="font-weight:800;font-size:1.08rem;color:#fff;">N</span>'


# ============================================================
# MAIN UI
# ============================================================

def main():
    st.markdown(
        """
        <div class="nm-hero">
            <div class="nm-kicker">NAMMAWEB AI &nbsp;•&nbsp; LEARNING STUDIO</div>
            <div class="nm-hero-title">NammaWeb AI: Quiz & Flashcard Generator</div>
            <p class="nm-hero-copy">Upload your school textbook PDFs and turn every lesson, poem or vachana into focused practice questions and revision flashcards.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        logo_html = get_nammaweb_logo_html()
        st.markdown(
            f"""
            <div class="nm-sidebar-brand">
                <div class="nm-brand-mark">
                    {logo_html}
                </div>
                <div class="nm-brand-copy">
                    <div class="nm-brand-name">NammaWeb AI</div>
                    <div class="nm-brand-sub">Learning workspace</div>
                </div>
            </div>
            <div class="nm-sidebar-rule"></div>
            <div class="nm-sidebar-section-label">WORKSPACE</div>
            """,
            unsafe_allow_html=True,
        )
        st.caption("Configure your study set without changing the generation workflow.")

        mode = st.selectbox(
            "Study mode",
            [
                "Quiz",
                "Flashcards"
            ]
        )

        provider_label = st.selectbox(
            "AI provider",
            [
                "Auto (Gemini → Groq)",
                "Gemini",
                "Groq",
            ],
            index=0
        )

        provider = (
            "Auto"
            if provider_label.startswith(
                "Auto"
            )
            else provider_label
        )

        count = st.slider(
            "Items per source",
            1,
            10,
            5
        )

        st.caption(
            "Each detected lesson, poem or vachana is treated as a separate source."
        )

        configured = (
            available_providers()
        )

        if configured:
            st.markdown(
                f"""
                <div class="nm-provider-status nm-provider-ready">
                    <div class="nm-status-dot"></div>
                    <div>
                        <div class="nm-status-title">Provider ready</div>
                        <div class="nm-status-copy">{", ".join(configured)}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class="nm-provider-status nm-provider-error">
                    <div class="nm-status-dot"></div>
                    <div>
                        <div class="nm-status-title">Provider setup needed</div>
                        <div class="nm-status-copy">Add GEMINI_API_KEY and/or GROQ_API_KEY to Streamlit secrets.</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            """
            <div class="nm-sidebar-footer">
                <span>Study workspace</span>
                <span class="nm-footer-dot"></span>
                <span>Ready</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="nm-section">
            <div>
                <div class="nm-section-title">Upload your textbooks</div>
                <div class="nm-section-subtitle">Add one or more PDF chapters or complete textbooks.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded = st.file_uploader(
        "Drop PDF files here or browse",
        type=["pdf"],
        accept_multiple_files=True
    )

    if not uploaded:
        st.info(
            "Upload one or more textbook PDFs "
            "to begin."
        )
        return

    files = [
        (
            file.name,
            file.getvalue()
        )
        for file in uploaded
    ]

    current_hash = combined_hash(
        files
    )

    # --------------------------------------------------------
    # PARSE ONLY WHEN FILES CHANGE
    # --------------------------------------------------------

    if (
        st.session_state.file_hash
        != current_hash
    ):
        st.session_state.file_hash = (
            current_hash
        )

        st.session_state.documents = []
        st.session_state.sources = []
        st.session_state.source_content_cache = {}
        st.session_state.quiz = []
        st.session_state.flashcards = []
        st.session_state.flashcard_index = 0
        st.session_state.show_answer = False
        st.session_state.generation_errors = []
        st.session_state.timing_log = []
        # Reset Kannada checklist when the uploaded PDF set changes.
        st.session_state.selected_kannada_source_ids = set()

        for filename, data in files:
            try:
                started = (
                    time.perf_counter()
                )

                pages = (
                    pdf_page_count_cached(
                        data
                    )
                )

                language = detect_language(
                    data,
                    filename
                )

                timing_log(
                    f"ANALYSIS START: "
                    f"{filename} | "
                    f"language={language} | "
                    f"pages={pages}"
                )

                source_list = (
                    detect_sources_for_pdf(
                        data,
                        filename,
                        pages,
                        language
                    )
                )

                st.session_state.documents.append({
                    "filename": filename,
                    "bytes": data,
                    "page_count": pages,
                    "language": language,
                    "sources": source_list,
                })

                timing_log(
                    f"ANALYSIS COMPLETE: "
                    f"{filename} | "
                    f"sources="
                    f"{len(source_list)}",
                    time.perf_counter()
                    - started
                )

            except Exception as exc:
                st.error(
                    f"Could not analyse "
                    f"{filename}: {exc}"
                )

        st.session_state.sources = (
            prepare_sources(
                st.session_state.documents
            )
        )

    documents = (
        st.session_state.documents
    )

    sources = (
        st.session_state.sources
    )

    if not sources:
        st.warning(
            "No valid textbook sources "
            "were detected."
        )
        return

    # --------------------------------------------------------
    # DETECTED SOURCES
    # --------------------------------------------------------

    st.markdown(
        """
        <div class="nm-section">
            <div>
                <div class="nm-section-title">Your textbook sources</div>
                <div class="nm-section-subtitle">NammaWeb AI has identified the learning units it can generate from.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for document in documents:
        with st.expander(
            f"{document['filename']} — "
            f"{document['language']} — "
            f"{document['page_count']} PDF pages",
            expanded=True
        ):
            st.write(
                f"Detected "
                f"{len(document['sources'])} "
                f"real source(s)."
            )

            for source in document[
                "sources"
            ]:
                st.markdown(
                    f"- **{source['label']}** "
                    f"(PDF pages "
                    f"{source['page_start']}–"
                    f"{source['page_end']})"
                )

    # --------------------------------------------------------
    # KANNADA SOURCE CHECKLIST
    # --------------------------------------------------------
    # IMPORTANT:
    # This only filters the already-detected Kannada sources.
    # The existing OCR, source extraction, prompts, provider
    # selection, Gemini -> Groq fallback, batching and generation
    # functions are NOT changed.
    kannada_sources = [
        source
        for source in sources
        if source.get("language") == "Kannada"
    ]

    non_kannada_sources = [
        source
        for source in sources
        if source.get("language") != "Kannada"
    ]

    if kannada_sources:
        st.markdown(
            """
            <div class="nm-section">
                <div>
                    <div class="nm-section-title">Select Kannada sources</div>
                    <div class="nm-section-subtitle">Choose the lessons, poems or vachanas you want to practice.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.caption(
            "Choose only the Kannada sources for which you want "
            "questions/cards to be generated. English and Hindi "
            "sources remain selected automatically."
        )

        all_kannada_ids = {
            source["source_id"]
            for source in kannada_sources
        }

        # Remove IDs that no longer exist, if the source list changed.
        st.session_state.selected_kannada_source_ids = {
            source_id
            for source_id in st.session_state.selected_kannada_source_ids
            if source_id in all_kannada_ids
        }

        select_col, clear_col = st.columns(2)

        if select_col.button(
            "Select All Kannada Sources",
            key="select_all_kannada_sources"
        ):
            st.session_state.selected_kannada_source_ids = set(
                all_kannada_ids
            )
            st.rerun()

        if clear_col.button(
            "Clear Kannada Sources",
            key="clear_all_kannada_sources"
        ):
            st.session_state.selected_kannada_source_ids = set()
            st.rerun()

        for document in documents:
            document_kannada_sources = [
                source
                for source in kannada_sources
                if source["source_pdf"] == document["filename"]
            ]

            if not document_kannada_sources:
                continue

            with st.expander(
                f"{document['filename']} — Kannada",
                expanded=True
            ):
                for source in document_kannada_sources:
                    source_id = source["source_id"]
                    checked = st.checkbox(
                        (
                            f"{source['label']} "
                            f"(PDF pages "
                            f"{source['page_start']}–"
                            f"{source['page_end']})"
                        ),
                        value=(
                            source_id
                            in st.session_state.selected_kannada_source_ids
                        ),
                        key=f"kannada_source_checkbox_{source_id}"
                    )

                    if checked:
                        st.session_state.selected_kannada_source_ids.add(
                            source_id
                        )
                    else:
                        st.session_state.selected_kannada_source_ids.discard(
                            source_id
                        )

        selected_kannada_ids = set(
            st.session_state.selected_kannada_source_ids
        )

        # English/Hindi stay untouched and are always included.
        selected_sources = (
            non_kannada_sources
            + [
                source
                for source in kannada_sources
                if source["source_id"] in selected_kannada_ids
            ]
        )

        st.info(
            f"Kannada selected: "
            f"{len(selected_kannada_ids)}/{len(kannada_sources)} "
            f"sources."
        )
    else:
        # Existing English/Hindi behaviour: every detected source
        # continues to be included automatically.
        selected_sources = sources

    target = (
        len(selected_sources)
        * count
    )

    if not selected_sources:
        st.warning(
            "No sources are selected. Select at least one Kannada "
            "lesson/poem/vachana before generating."
        )
    else:
        st.markdown(
            f"<div class=\"nm-ready\">Ready to generate &nbsp;•&nbsp; {len(documents)} PDF(s) &nbsp;•&nbsp; {len(selected_sources)} source(s) &nbsp;•&nbsp; {target} {'questions' if mode == 'Quiz' else 'cards'}</div>",
            unsafe_allow_html=True,
        )

    # --------------------------------------------------------
    # QUIZ
    # --------------------------------------------------------

    if mode == "Quiz":

        if st.button(
            "Generate Complete Quiz",
            type="primary",
            disabled=not selected_sources
        ):
            st.session_state.quiz = []
            st.session_state.generation_errors = []
            st.session_state.timing_log = []

            try:
                started = (
                    time.perf_counter()
                )

                timing_log(
                    f"QUIZ PIPELINE START: "
                    f"sources={len(sources)}, "
                    f"count={count}"
                )

                quiz, errors = (
                    run_generation(
                        selected_sources,
                        count,
                        "Quiz",
                        provider
                    )
                )

                elapsed = (
                    time.perf_counter()
                    - started
                )

                st.session_state.quiz = quiz
                st.session_state.generation_errors = errors

                if len(quiz) == target:
                    st.success(
                        f"Generated "
                        f"{len(quiz)}/{target} "
                        f"questions successfully "
                        f"in {elapsed:.1f}s."
                    )
                else:
                    st.warning(
                        f"Generated "
                        f"{len(quiz)}/{target} "
                        f"in {elapsed:.1f}s. "
                        "Some sources were incomplete. "
                        "No questions were borrowed "
                        "from another source."
                    )

            except Exception as exc:
                st.error(
                    f"Quiz generation failed: {exc}"
                )

        if st.session_state.generation_errors:
            with st.expander(
                "Generation errors",
                expanded=True
            ):
                for error in (
                    st.session_state.generation_errors
                ):
                    st.write(
                        f"**{error['source']}**: "
                        f"{error['error']}"
                    )

        if st.session_state.timing_log:
            with st.expander(
                "Diagnostic timing log"
            ):
                st.code(
                    "\n".join(
                        st.session_state.timing_log
                    )
                )

        if st.session_state.quiz:
            st.markdown(
                """<div class="nm-section"><div><div class="nm-section-title">Your generated quiz</div><div class="nm-section-subtitle">Answer each question and get instant feedback.</div></div></div>""",
                unsafe_allow_html=True,
            )

            for index, question in enumerate(
                st.session_state.quiz
            ):
                st.markdown(
                    f"<div class=\"nm-source-badge\">Q{index + 1} · {question['source']}</div>"
                    f"<div class=\"nm-question-title\">{question['question']}</div>",
                    unsafe_allow_html=True,
                )

                selected = st.radio(
                    "Choose your answer",
                    [
                        "-- Select --",
                        f"A. {question['options'][0]}",
                        f"B. {question['options'][1]}",
                        f"C. {question['options'][2]}",
                        f"D. {question['options'][3]}",
                    ],
                    key=(
                        f"q_{index}_"
                        f"{question['source_pdf']}_"
                        f"{question['page_start']}"
                    )
                )

                if selected != "-- Select --":
                    answer = selected[0]

                    if answer == question["answer"]:
                        st.success(
                            "Correct!"
                        )
                    else:
                        st.error(
                            "Incorrect. "
                            f"Correct answer: "
                            f"{question['answer']}. "
                            f"{question['answer_text']}"
                        )

                    st.info(
                        question["explanation"]
                    )

                with st.expander(
                    "Source evidence"
                ):
                    st.write(
                        question[
                            "source_evidence"
                        ]
                    )

                    st.caption(
                        f"{question['source']} • "
                        f"{question['source_pdf']} • "
                        f"PDF pages "
                        f"{question['page_start']}–"
                        f"{question['page_end']}"
                    )

                st.divider()

            st.download_button(
                "Download Quiz JSON",
                data=json.dumps(
                    st.session_state.quiz,
                    ensure_ascii=False,
                    indent=2
                ),
                file_name="mammaweb_quiz.json",
                mime="application/json"
            )

            if REPORTLAB_AVAILABLE:
                try:
                    st.download_button(
                        "Download Quiz PDF",
                        data=make_quiz_pdf(
                            st.session_state.quiz
                        ),
                        file_name="mammaweb_quiz.pdf",
                        mime="application/pdf"
                    )
                except Exception as exc:
                    st.warning(
                        f"Quiz PDF export unavailable: "
                        f"{exc}"
                    )

    # --------------------------------------------------------
    # FLASHCARDS
    # --------------------------------------------------------

    else:

        if st.button(
            "Generate Complete Flashcards",
            type="primary",
            disabled=not selected_sources
        ):
            st.session_state.flashcards = []
            st.session_state.generation_errors = []
            st.session_state.flashcard_index = 0
            st.session_state.show_answer = False
            st.session_state.timing_log = []

            try:
                started = (
                    time.perf_counter()
                )

                timing_log(
                    f"FLASHCARD PIPELINE START: "
                    f"sources={len(sources)}, "
                    f"count={count}"
                )

                cards, errors = (
                    run_generation(
                        selected_sources,
                        count,
                        "Flashcards",
                        provider
                    )
                )

                elapsed = (
                    time.perf_counter()
                    - started
                )

                st.session_state.flashcards = cards
                st.session_state.generation_errors = errors

                if len(cards) == target:
                    st.success(
                        f"Generated "
                        f"{len(cards)}/{target} "
                        f"flashcards successfully "
                        f"in {elapsed:.1f}s."
                    )
                else:
                    st.warning(
                        f"Generated "
                        f"{len(cards)}/{target} "
                        f"in {elapsed:.1f}s. "
                        "Some sources were incomplete. "
                        "No cards were borrowed "
                        "from another source."
                    )

            except Exception as exc:
                st.error(
                    f"Flashcard generation failed: {exc}"
                )

        if st.session_state.generation_errors:
            with st.expander(
                "Generation errors",
                expanded=True
            ):
                for error in (
                    st.session_state.generation_errors
                ):
                    st.write(
                        f"**{error['source']}**: "
                        f"{error['error']}"
                    )

        if st.session_state.timing_log:
            with st.expander(
                "Diagnostic timing log"
            ):
                st.code(
                    "\n".join(
                        st.session_state.timing_log
                    )
                )

        cards = (
            st.session_state.flashcards
        )

        if cards:
            total = len(cards)

            index = max(
                0,
                min(
                    st.session_state.flashcard_index,
                    total - 1
                )
            )

            card = cards[index]

            st.markdown(
                f"""
                <div class=\"nm-section\">
                    <div style="width:100%;">
                        <div class=\"nm-section-title\">Flashcard {index + 1} / {total}</div>
                        <div class=\"nm-section-subtitle\">Tap below when you're ready to reveal the answer.</div>
                        <div class=\"nm-progress-track\">
                            <div class=\"nm-progress-fill\" style="width:{((index + 1) / total) * 100:.1f}%;"></div>
                        </div>
                    </div>
                </div>
                <div class=\"nm-flashcard\">
                    <div class=\"nm-flash-label\">Question</div>
                    <div class=\"nm-flash-front\">{card['front']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button(
                "Show Answer",
                key=f"show_answer_{index}"
            ):
                st.session_state.show_answer = True

            if st.session_state.show_answer:
                st.info(
                    card["back"]
                )

                st.caption(
                    card[
                        "source_evidence"
                    ]
                )

            col1, col2 = st.columns(2)

            if col1.button(
                "Previous",
                disabled=index == 0,
                key=f"previous_{index}"
            ):
                st.session_state.flashcard_index -= 1
                st.session_state.show_answer = False
                st.rerun()

            if col2.button(
                "Next",
                disabled=index == total - 1,
                key=f"next_{index}"
            ):
                st.session_state.flashcard_index += 1
                st.session_state.show_answer = False
                st.rerun()

            st.download_button(
                "Download Flashcards JSON",
                data=json.dumps(
                    cards,
                    ensure_ascii=False,
                    indent=2
                ),
                file_name="mammaweb_flashcards.json",
                mime="application/json"
            )

            if REPORTLAB_AVAILABLE:
                try:
                    st.download_button(
                        "Download Flashcards PDF",
                        data=make_flashcards_pdf(
                            cards
                        ),
                        file_name="mammaweb_flashcards.pdf",
                        mime="application/pdf"
                    )
                except Exception as exc:
                    st.warning(
                        f"Flashcard PDF export unavailable: "
                        f"{exc}"
                    )


if __name__ == "__main__":
    main()