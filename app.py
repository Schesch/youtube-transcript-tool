"""
app.py – Streamlit-Einstiegspunkt der YouTube-Transkript-App.
"""

import logging
import streamlit as st
from utils.config import load_env
from ui import youtube_view

# ── Logging konfigurieren ────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)
logger.info("App wird geladen")

# ── Seiteneinstellungen ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="YouTube Transkripte",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── SBS Design System CSS ────────────────────────────────────────────────────
st.markdown("""
<style>
    /* ── Font: Jost (Google Fonts) ────────────────────────────── */
    @import url('https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500;600;700&display=swap');

    /* ── Basis ────────────────────────────────────────────────── */
    .stApp {
        background-color: #FFFFFF;
    }

    html, body, .stApp, .stMarkdown, p, div, span, li, td, th, label,
    .stTextInput label, .stTextArea label, .stNumberInput label,
    [class*="stMarkdown"] p {
        font-family: 'Jost', sans-serif !important;
    }

    /* ── Hauptinhalt zentriert und begrenzt ───────────────────── */
    .block-container {
        max-width: 960px;
        padding-top: 2rem;
        padding-bottom: 2rem;
        margin: 0 auto;
    }

    /* ── Typografie ───────────────────────────────────────────── */
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Jost', sans-serif !important;
        color: #161616 !important;
        font-weight: 600;
    }

    h1 { font-size: 1.75rem !important; }
    h2 { font-size: 1.4rem !important; }
    h3 { font-size: 1.15rem !important; }

    p, div, span, li {
        color: #6B6B6B;
        line-height: 1.65;
    }

    /* Captions / Hilfetexte */
    .stCaption, [data-testid="stCaptionContainer"] {
        color: #9A9A9A !important;
        font-size: 0.82rem !important;
    }

    /* ── Buttons ──────────────────────────────────────────────── */

    /* Primärer Button (Start-Aktionen) */
    .stButton > button {
        font-family: 'Jost', sans-serif !important;
        background-color: #2F76A3 !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 6px !important;
        padding: 0.5rem 1.25rem !important;
        font-weight: 500 !important;
        font-size: 0.9rem !important;
        transition: background-color 0.15s !important;
    }

    .stButton > button:hover {
        background-color: #256389 !important;
        color: #FFFFFF !important;
    }

    .stButton > button:active {
        background-color: #1C4F6E !important;
        color: #FFFFFF !important;
    }

    .stButton > button:focus {
        background-color: #2F76A3 !important;
        color: #FFFFFF !important;
        box-shadow: 0 0 0 2px rgba(47, 118, 163, 0.3) !important;
    }

    .stButton > button:disabled {
        background-color: #B0C4D4 !important;
        color: #FFFFFF !important;
        cursor: not-allowed !important;
    }

    .stButton > button p, .stButton > button span {
        color: #FFFFFF !important;
    }

    /* Download-Buttons: sekundärer Stil */
    .stDownloadButton > button {
        font-family: 'Jost', sans-serif !important;
        background-color: #FFFFFF !important;
        color: #2F76A3 !important;
        border: 1.5px solid #D0D8DD !important;
        border-radius: 6px !important;
        padding: 0.45rem 1rem !important;
        font-weight: 500 !important;
        font-size: 0.85rem !important;
        transition: border-color 0.15s, background-color 0.15s !important;
    }

    .stDownloadButton > button:hover {
        border-color: #4B80A2 !important;
        background-color: #F7FAFB !important;
        color: #2F76A3 !important;
    }

    /* Mehrzeilige Button-Labels (Vorlagen-Buttons im Chat) */
    .stButton > button p {
        white-space: pre-line !important;
        line-height: 1.35 !important;
        margin: 0 !important;
    }

    /* ── Input-Felder ─────────────────────────────────────────── */
    .stTextInput input, .stTextArea textarea, .stNumberInput input {
        font-family: 'Jost', sans-serif !important;
        border: 1.5px solid #E0E0E0 !important;
        border-radius: 6px !important;
        padding: 0.6rem 0.75rem !important;
        color: #161616 !important;
        background-color: #FAFAFA !important;
        font-size: 0.9rem !important;
        transition: border-color 0.15s !important;
        caret-color: #2F76A3 !important;
    }

    .stTextInput input:focus, .stTextArea textarea:focus, .stNumberInput input:focus {
        border-color: #4B80A2 !important;
        box-shadow: 0 0 0 1px rgba(75, 128, 162, 0.15) !important;
        caret-color: #2F76A3 !important;
    }

    /* Labels für Inputs */
    .stTextInput label, .stTextArea label, .stNumberInput label {
        font-family: 'Jost', sans-serif !important;
        color: #161616 !important;
        font-weight: 500 !important;
        font-size: 0.88rem !important;
    }

    /* ── Chat Input ───────────────────────────────────────────── */
    [data-testid="stChatInput"] {
        border-color: #1C2A44 !important;
        background-color: #1C2A44 !important;
        border-radius: 8px !important;
        padding: 0.15rem 0.25rem !important;
    }
    [data-testid="stChatInput"] textarea {
        font-family: 'Jost', sans-serif !important;
        color: #FFFFFF !important;
        font-size: 0.95rem !important;
        min-height: 52px !important;
        caret-color: #FFFFFF !important;
    }
    [data-testid="stChatInput"] textarea::placeholder {
        color: rgba(255, 255, 255, 0.45) !important;
    }
    [data-testid="stChatInput"] button {
        color: #FFFFFF !important;
    }
    [data-testid="stChatInput"] button svg {
        fill: #FFFFFF !important;
        stroke: #FFFFFF !important;
    }

    /* Chat Messages */
    [data-testid="stChatMessage"] {
        font-family: 'Jost', sans-serif !important;
    }
    [data-testid="stChatMessage"] p {
        color: #161616 !important;
    }

    /* ── Chat Close-Buttons (Antwort entfernen) ────────────────── */
    [data-testid="stHorizontalBlock"] .stButton > button[kind="secondary"] {
        background-color: transparent !important;
        border: none !important;
        color: #9A9A9A !important;
        font-size: 0.85rem !important;
        padding: 0.15rem 0.5rem !important;
        min-height: auto !important;
        opacity: 0.5;
        transition: opacity 0.15s, color 0.15s !important;
    }
    [data-testid="stHorizontalBlock"] .stButton > button[kind="secondary"]:hover {
        opacity: 1;
        color: #E05555 !important;
        background-color: transparent !important;
    }

    /* ── Status-Alerts: ruhiger ────────────────────────────────── */
    .stAlert {
        font-family: 'Jost', sans-serif !important;
        border-radius: 6px !important;
        font-size: 0.88rem !important;
    }

    /* ── Divider subtiler ─────────────────────────────────────── */
    hr {
        border: none !important;
        border-top: 1px solid #F0F0F0 !important;
        margin: 1.5rem 0 !important;
    }

    /* ── Spinner ──────────────────────────────────────────────── */
    .stSpinner > div {
        font-family: 'Jost', sans-serif !important;
        color: #6B6B6B !important;
    }

    /* ── Progress bar mit SBS-Farbe ───────────────────────────── */
    .stProgress > div > div > div {
        background-color: #4B80A2 !important;
    }

    /* ── DataFrames / Tabellen ────────────────────────────────── */
    .stDataFrame {
        border-radius: 6px !important;
    }

    /* ── Sidebar ausblenden ───────────────────────────────────── */
    [data-testid="stSidebar"] { display: none; }

    /* ── Header-Bereich ───────────────────────────────────────── */
    .sbs-header {
        text-align: center;
        padding: 0.5rem 0 1.25rem 0;
    }
    .sbs-title {
        font-family: 'Jost', sans-serif;
        font-size: 1.6rem;
        font-weight: 600;
        color: #161616;
        margin: 0;
        letter-spacing: -0.01em;
    }
    .sbs-subtitle {
        font-family: 'Jost', sans-serif;
        font-size: 0.88rem;
        color: #9A9A9A;
        margin-top: 0.2rem;
        font-weight: 400;
    }

</style>
""", unsafe_allow_html=True)

# ── .env laden und Konfiguration prüfen ──────────────────────────────────────
env_status = load_env()

# ── Header: nur Titel und Untertitel ─────────────────────────────────────────
st.markdown(
    """
    <div class="sbs-header">
        <p class="sbs-title">YouTube Transkripte</p>
        <p class="sbs-subtitle">Extraktion und Auswertung mit KI</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Konfigurationsstatus (nur bei Problemen anzeigen) ────────────────────────
if not env_status["env_file_found"]:
    st.warning(
        "Keine `.env`-Datei gefunden. "
        "Bitte legen Sie eine `.env`-Datei im Projektverzeichnis an "
        "und tragen Sie Ihren Anthropic API Key ein (`ANTHROPIC_API_KEY=...`)."
    )
elif not env_status["api_key_configured"]:
    st.warning(
        "Der Anthropic API Key ist nicht konfiguriert. "
        "Bitte `ANTHROPIC_API_KEY` in Ihrer `.env`-Datei eintragen. "
        "Die Chat-Funktion steht erst nach Konfiguration zur Verfügung."
    )

# ── Hauptansicht ─────────────────────────────────────────────────────────────
youtube_view.render()
