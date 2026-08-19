import streamlit as st
import os
import shutil
import subprocess
import tempfile
import html
import time
import textwrap
import sqlite3
import hashlib
import secrets
from pathlib import Path
from datetime import datetime, timezone


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="VideoMerge Pro",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# APPLICATION CONSTANTS
# ============================================================

APP_NAME = "VideoMerge Pro"
APP_VERSION = "1.0"

BASE_DIR = Path(__file__).resolve().parent

DATABASE_PATH = BASE_DIR / "videomerge.db"
STORAGE_DIR = BASE_DIR / "storage"

SUPPORTED_FORMATS = [
    "mp4",
    "mov",
    "avi",
    "mkv",
    "webm",
    "mpeg",
    "mpg",
    "m4v",
    "wmv",
]

MAX_FILE_SIZE_MB = 200
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

OUTPUT_WIDTH = 1280
OUTPUT_HEIGHT = 720
OUTPUT_FPS = 30
OUTPUT_VIDEO_CODEC = "H.264"
OUTPUT_AUDIO_CODEC = "AAC"
OUTPUT_FORMAT = "MP4"

PASSWORD_MIN_LENGTH = 8


# ============================================================
# SESSION STATE
# ============================================================

DEFAULT_STATE = {
    "logged_in": False,
    "user_id": None,
    "username": "",
    "email": "",
    "current_page": "merge",
    "auth_page": "login",

    "merged_video": None,
    "merged_filename": "VideoMerge_Output.mp4",
    "merged_record_id": None,
    "merge_complete": False,
    "file_signature": None,
    "merged_count": 0,
    "merged_size": 0,

    "registration_success": False,
    "delete_confirmation_id": None,
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ============================================================
# HTML RENDERING HELPER
# ============================================================

def render_html(markup):
    """
    Safely render custom HTML.

    st.html() is preferred because it bypasses Markdown parsing.
    The fallback supports older Streamlit versions.
    """

    if markup is None:
        return

    cleaned = textwrap.dedent(str(markup)).strip()

    cleaned = "\n".join(
        line.strip()
        for line in cleaned.splitlines()
    )

    if hasattr(st, "html"):
        st.html(cleaned)
    else:
        st.markdown(
            cleaned,
            unsafe_allow_html=True,
        )


# ============================================================
# GLOBAL CSS
# ============================================================

render_html(
    """
    <style>

    @import url(
        'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap'
    );

    /* ========================================================
       GLOBAL
       ======================================================== */

    html,
    body,
    [class*="css"] {
        font-family: "Inter", sans-serif;
    }

    .stApp {
        min-height: 100vh;

        background:
            radial-gradient(
                circle at 15% 10%,
                rgba(37, 99, 235, 0.16),
                transparent 28%
            ),
            radial-gradient(
                circle at 85% 15%,
                rgba(14, 165, 233, 0.10),
                transparent 25%
            ),
            radial-gradient(
                circle at 50% 100%,
                rgba(59, 130, 246, 0.08),
                transparent 35%
            ),
            #050a13;

        color: #f8fafc;
    }

    .main {
        background: transparent !important;
    }

    .block-container {
        max-width: 1450px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }


    /* ========================================================
       HIDE STREAMLIT DEFAULT UI
       ======================================================== */

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    header {
        visibility: hidden;
    }

    [data-testid="stHeader"] {
        background: transparent !important;
    }

    [data-testid="stToolbar"] {
        visibility: hidden;
    }

    [data-testid="stDecoration"] {
        display: none;
    }


    /* ========================================================
       SIDEBAR
       ======================================================== */

    section[data-testid="stSidebar"] {
        background:
            linear-gradient(
                180deg,
                #07101d 0%,
                #081421 55%,
                #050b14 100%
            ) !important;

        border-right:
            1px solid
            rgba(148, 163, 184, 0.12);
    }

    section[data-testid="stSidebar"] > div {
        padding: 0 !important;
    }

    .sidebar-content {
        padding: 28px 18px 20px 18px;
        min-height: 100vh;
    }

    .brand {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 8px 8px 28px 8px;
    }

    .brand-icon {
        width: 44px;
        height: 44px;

        flex-shrink: 0;

        display: flex;
        align-items: center;
        justify-content: center;

        border-radius: 13px;

        background:
            linear-gradient(
                135deg,
                #2563eb,
                #0ea5e9
            );

        box-shadow:
            0 10px 30px
            rgba(37, 99, 235, 0.35);

        font-size: 22px;
    }

    .brand-text {
        line-height: 1.1;
    }

    .brand-name {
        font-size: 18px;
        font-weight: 800;
        color: #f8fafc;
    }

    .brand-pro {
        color: #60a5fa;
    }

    .brand-tagline {
        margin-top: 5px;
        font-size: 11px;
        color: #64748b;
    }

    .sidebar-section-title {
        padding: 0 10px;
        margin: 20px 0 8px 0;

        color: #64748b;

        font-size: 10px;
        font-weight: 700;

        letter-spacing: 1.2px;
        text-transform: uppercase;
    }

    .nav-item {
        display: flex;
        align-items: center;
        gap: 12px;

        padding: 12px 13px;
        margin: 5px 0;

        border-radius: 10px;

        color: #94a3b8;

        font-size: 14px;
        font-weight: 500;

        border: 1px solid transparent;
    }

    .nav-item.active {
        color: white;

        background:
            linear-gradient(
                90deg,
                rgba(37, 99, 235, 0.30),
                rgba(14, 165, 233, 0.12)
            );

        border:
            1px solid
            rgba(59, 130, 246, 0.25);

        box-shadow:
            inset 3px 0 0 #3b82f6;
    }

    .nav-icon {
        width: 22px;
        text-align: center;
        font-size: 16px;
    }

    .sidebar-spacer {
        height: 38px;
    }

    .sidebar-premium {
        margin: 15px 4px;
        padding: 20px 17px;

        border-radius: 16px;

        background:
            radial-gradient(
                circle at 20% 0%,
                rgba(37, 99, 235, 0.25),
                transparent 50%
            ),
            linear-gradient(
                145deg,
                #101d31,
                #0a1422
            );

        border:
            1px solid
            rgba(59, 130, 246, 0.18);
    }

    .premium-icon {
        font-size: 28px;
        margin-bottom: 12px;
    }

    .premium-title {
        font-weight: 700;
        font-size: 14px;
        color: white;
        margin-bottom: 6px;
    }

    .premium-text {
        color: #94a3b8;
        font-size: 11px;
        line-height: 1.6;
    }

    .premium-button {
        margin-top: 15px;

        padding: 10px 12px;

        text-align: center;

        border-radius: 9px;

        background:
            linear-gradient(
                135deg,
                #2563eb,
                #0284c7
            );

        color: white;

        font-size: 12px;
        font-weight: 700;

        box-shadow:
            0 8px 25px
            rgba(37, 99, 235, 0.25);
    }

    .sidebar-bottom {
        margin-top: 25px;
        padding: 0 10px;

        color: #475569;
        font-size: 10px;
    }

    .sidebar-user {
        margin: 18px 4px 10px 4px;
        padding: 14px;

        border-radius: 14px;

        background:
            rgba(15, 23, 42, 0.78);

        border:
            1px solid
            rgba(148, 163, 184, 0.10);
    }

    .sidebar-user-icon {
        font-size: 22px;
        margin-bottom: 7px;
    }

    .sidebar-user-name {
        color: #f8fafc;
        font-size: 13px;
        font-weight: 700;
    }

    .sidebar-user-email {
        color: #64748b;
        font-size: 10px;
        margin-top: 4px;
        word-break: break-word;
    }


    /* ========================================================
       REAL STREAMLIT SIDEBAR NAVIGATION
       ======================================================== */

    section[data-testid="stSidebar"] .nav-button-wrap {
        margin: 5px 0;
    }

    section[data-testid="stSidebar"] .nav-button-wrap .stButton {
        margin: 0 !important;
    }

    section[data-testid="stSidebar"] .nav-button-wrap .stButton > button {
        width: 100% !important;
        min-height: 46px !important;

        justify-content: flex-start !important;
        text-align: left !important;

        padding: 12px 13px !important;

        border-radius: 10px !important;

        color: #94a3b8 !important;

        background: transparent !important;

        border: 1px solid transparent !important;

        box-shadow: none !important;

        transform: none !important;

        font-size: 14px !important;
        font-weight: 500 !important;
    }

    section[data-testid="stSidebar"] .nav-button-wrap .stButton > button:hover {
        color: white !important;

        background:
            rgba(37, 99, 235, 0.12) !important;

        border:
            1px solid
            rgba(59, 130, 246, 0.18) !important;
    }

    section[data-testid="stSidebar"] .nav-button-wrap.active .stButton > button {
        color: white !important;

        background:
            linear-gradient(
                90deg,
                rgba(37, 99, 235, 0.30),
                rgba(14, 165, 233, 0.12)
            ) !important;

        border:
            1px solid
            rgba(59, 130, 246, 0.25) !important;

        box-shadow:
            inset 3px 0 0 #3b82f6 !important;
    }

    section[data-testid="stSidebar"] .logout-button .stButton > button {
        min-height: 42px !important;

        background:
            rgba(127, 29, 29, 0.16) !important;

        border:
            1px solid
            rgba(248, 113, 113, 0.16) !important;

        color: #fca5a5 !important;

        box-shadow: none !important;
    }

    section[data-testid="stSidebar"] .logout-button .stButton > button:hover {
        background:
            rgba(127, 29, 29, 0.28) !important;

        border-color:
            rgba(248, 113, 113, 0.30) !important;
    }


    /* ========================================================
       AUTHENTICATION
       ======================================================== */

    .auth-wrapper {
        max-width: 500px;
        margin: 60px auto 0 auto;
    }

    .auth-brand {
        text-align: center;
        margin-bottom: 28px;
    }

    .auth-brand-icon {
        width: 66px;
        height: 66px;

        margin: 0 auto 15px auto;

        display: flex;
        align-items: center;
        justify-content: center;

        border-radius: 18px;

        background:
            linear-gradient(
                135deg,
                #2563eb,
                #0ea5e9
            );

        box-shadow:
            0 15px 45px
            rgba(37, 99, 235, 0.35);

        font-size: 30px;
    }

    .auth-title {
        color: #f8fafc;
        font-size: 32px;
        font-weight: 800;
    }

    .auth-subtitle {
        color: #64748b;
        font-size: 13px;
        margin-top: 7px;
    }

    .auth-card {
        padding: 30px;

        border-radius: 20px;

        background:
            radial-gradient(
                circle at 50% 0%,
                rgba(37, 99, 235, 0.13),
                transparent 45%
            ),
            linear-gradient(
                145deg,
                rgba(15, 23, 42, 0.98),
                rgba(7, 13, 25, 0.98)
            );

        border:
            1px solid
            rgba(59, 130, 246, 0.18);

        box-shadow:
            0 30px 80px
            rgba(0, 0, 0, 0.28);
    }

    .auth-info {
        color: #64748b;
        font-size: 11px;
        line-height: 1.6;
        text-align: center;
        margin-top: 18px;
    }

    .auth-footer {
        color: #475569;
        font-size: 10px;
        text-align: center;
        margin-top: 24px;
    }

    .auth-card input {
        background:
            rgba(15, 23, 42, 0.85) !important;

        color: #f8fafc !important;

        border-color:
            rgba(148, 163, 184, 0.15) !important;
    }


    /* ========================================================
       TOP BAR
       ======================================================== */

    .topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;

        margin-bottom: 30px;
        padding-bottom: 20px;

        border-bottom:
            1px solid
            rgba(148, 163, 184, 0.10);
    }

    .breadcrumb {
        color: #64748b;
        font-size: 12px;
    }

    .breadcrumb span {
        color: #cbd5e1;
    }

    .top-status {
        display: flex;
        align-items: center;
        gap: 9px;

        padding: 8px 13px;

        border-radius: 20px;

        background:
            rgba(15, 23, 42, 0.75);

        border:
            1px solid
            rgba(148, 163, 184, 0.12);

        color: #94a3b8;
        font-size: 11px;
    }

    .status-dot {
        width: 7px;
        height: 7px;

        border-radius: 50%;

        background: #22c55e;

        box-shadow:
            0 0 10px
            rgba(34, 197, 94, 0.8);
    }


    /* ========================================================
       HERO
       ======================================================== */

    .hero {
        margin-bottom: 28px;
    }

    .hero-title {
        font-size: 36px;

        font-weight: 800;

        letter-spacing: -1px;

        color: #f8fafc;

        margin-bottom: 8px;
    }

    .hero-title .gradient {
        background:
            linear-gradient(
                90deg,
                #ffffff,
                #93c5fd,
                #38bdf8
            );

        -webkit-background-clip: text;
        background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .hero-subtitle {
        color: #94a3b8;

        font-size: 14px;

        line-height: 1.6;

        max-width: 700px;
    }


    /* ========================================================
       STATUS CARDS
       ======================================================== */

    .status-grid {
        width: 100%;
    }

    .status-card {
        padding: 17px 18px;

        border-radius: 13px;

        background:
            rgba(15, 23, 42, 0.78);

        border:
            1px solid
            rgba(148, 163, 184, 0.10);

        min-height: 75px;
    }

    .status-label {
        color: #64748b;

        font-size: 10px;

        text-transform: uppercase;

        letter-spacing: 0.8px;

        margin-bottom: 7px;
    }

    .status-value {
        color: #f8fafc;

        font-size: 15px;

        font-weight: 700;
    }

    .status-ready {
        color: #4ade80;
    }

    .status-blue {
        color: #60a5fa;
    }


    /* ========================================================
       UPLOAD CARD
       ======================================================== */

    .upload-card {
        margin-top: 28px;

        padding: 28px;

        border-radius: 18px;

        background:
            radial-gradient(
                circle at 50% 0%,
                rgba(37, 99, 235, 0.14),
                transparent 45%
            ),
            linear-gradient(
                145deg,
                rgba(15, 23, 42, 0.96),
                rgba(7, 13, 25, 0.96)
            );

        border:
            1px solid
            rgba(59, 130, 246, 0.18);
    }

    .section-heading {
        display: flex;
        align-items: center;
        gap: 12px;

        color: #f8fafc;

        font-size: 20px;

        font-weight: 700;
    }

    .section-description {
        color: #64748b;

        font-size: 12px;

        margin-top: 7px;

        margin-bottom: 20px;
    }

    .upload-icon {
        width: 44px;
        height: 44px;

        display: flex;
        align-items: center;
        justify-content: center;

        border-radius: 12px;

        background:
            linear-gradient(
                135deg,
                rgba(37, 99, 235, 0.30),
                rgba(14, 165, 233, 0.20)
            );

        border:
            1px solid
            rgba(59, 130, 246, 0.25);

        font-size: 20px;
    }


    /* ========================================================
       FILE UPLOADER
       ======================================================== */

    [data-testid="stFileUploader"] {
        width: 100%;
        margin-top: -4px;
    }

    [data-testid="stFileUploaderDropzone"] {
        background:
            linear-gradient(
                145deg,
                rgba(14, 24, 42, 0.95),
                rgba(9, 17, 30, 0.95)
            ) !important;

        border:
            1.5px dashed
            rgba(59, 130, 246, 0.45) !important;

        border-radius: 15px !important;

        min-height: 155px !important;

        transition:
            all 0.25s ease;
    }

    [data-testid="stFileUploaderDropzone"]:hover {
        border-color:
            #3b82f6 !important;

        background:
            linear-gradient(
                145deg,
                rgba(18, 35, 60, 0.98),
                rgba(10, 21, 38, 0.98)
            ) !important;

        box-shadow:
            0 0 35px
            rgba(37, 99, 235, 0.10);
    }

    [data-testid="stFileUploaderDropzoneInstructions"] {
        color: #94a3b8 !important;
    }

    [data-testid="stFileUploaderDropzoneInstructions"] span {
        color: #cbd5e1 !important;
    }

    [data-testid="stFileUploaderDropzone"] button {
        background:
            linear-gradient(
                135deg,
                #2563eb,
                #0284c7
            ) !important;

        color: white !important;

        border: none !important;

        border-radius: 8px !important;

        font-weight: 600 !important;
    }


    /* ========================================================
       EMPTY STATE
       ======================================================== */

    .empty-state {
        margin-top: 18px;

        padding: 25px;

        border-radius: 14px;

        text-align: center;

        background:
            rgba(15, 23, 42, 0.55);

        border:
            1px solid
            rgba(148, 163, 184, 0.08);
    }

    .empty-icon {
        font-size: 34px;
        margin-bottom: 10px;
    }

    .empty-title {
        color: #e2e8f0;

        font-size: 15px;

        font-weight: 600;
    }

    .empty-text {
        color: #64748b;

        font-size: 11px;

        margin-top: 5px;
    }


    /* ========================================================
       METRIC CARDS
       ======================================================== */

    .metric-card {
        padding: 18px;

        border-radius: 13px;

        background:
            linear-gradient(
                145deg,
                rgba(16, 26, 44, 0.95),
                rgba(8, 15, 28, 0.95)
            );

        border:
            1px solid
            rgba(148, 163, 184, 0.10);
    }

    .metric-label {
        color: #64748b;

        font-size: 10px;

        text-transform: uppercase;

        letter-spacing: 0.7px;
    }

    .metric-value {
        color: #f8fafc;

        font-size: 23px;

        font-weight: 800;

        margin-top: 6px;
    }

    .metric-accent {
        color: #60a5fa;
    }


    /* ========================================================
       VIDEO CARDS
       ======================================================== */

    .video-card {
        padding: 17px;

        margin-bottom: 12px;

        border-radius: 14px;

        background:
            linear-gradient(
                145deg,
                rgba(15, 23, 42, 0.94),
                rgba(8, 15, 27, 0.94)
            );

        border:
            1px solid
            rgba(148, 163, 184, 0.10);
    }

    .video-number {
        width: 38px;
        height: 38px;

        display: flex;
        align-items: center;
        justify-content: center;

        flex-shrink: 0;

        border-radius: 10px;

        background:
            linear-gradient(
                135deg,
                #2563eb,
                #0284c7
            );

        color: white;

        font-weight: 800;

        font-size: 14px;
    }

    .video-name {
        color: #e2e8f0;

        font-size: 14px;

        font-weight: 600;

        white-space: nowrap;

        overflow: hidden;

        text-overflow: ellipsis;
    }

    .video-meta {
        color: #64748b;

        font-size: 10px;

        margin-top: 5px;
    }


    /* ========================================================
       MERGE PANEL
       ======================================================== */

    .merge-panel {
        margin-top: 25px;

        padding: 25px;

        border-radius: 16px;

        background:
            radial-gradient(
                circle at 100% 0%,
                rgba(37, 99, 235, 0.14),
                transparent 35%
            ),
            linear-gradient(
                145deg,
                rgba(15, 23, 42, 0.96),
                rgba(8, 14, 26, 0.96)
            );

        border:
            1px solid
            rgba(59, 130, 246, 0.15);
    }

    .settings-row {
        display: flex;

        flex-wrap: wrap;

        gap: 9px;

        margin-top: 15px;
    }

    .setting-chip {
        padding: 7px 11px;

        border-radius: 8px;

        background:
            rgba(30, 41, 59, 0.7);

        border:
            1px solid
            rgba(148, 163, 184, 0.10);

        color: #94a3b8;

        font-size: 10px;
    }

    .setting-chip strong {
        color: #cbd5e1;
    }


    /* ========================================================
       STREAMLIT BUTTONS
       ======================================================== */

    .stButton > button {
        border-radius: 10px !important;

        min-height: 46px !important;

        font-weight: 700 !important;

        border:
            1px solid
            rgba(59, 130, 246, 0.25) !important;

        background:
            linear-gradient(
                135deg,
                #2563eb,
                #0284c7
            ) !important;

        color: white !important;

        box-shadow:
            0 10px 30px
            rgba(37, 99, 235, 0.20) !important;

        transition:
            all 0.2s ease !important;
    }

    .stButton > button:hover {
        transform:
            translateY(-1px);

        box-shadow:
            0 14px 35px
            rgba(37, 99, 235, 0.30) !important;
    }

    .stDownloadButton > button {
        border-radius: 10px !important;

        min-height: 46px !important;

        font-weight: 700 !important;

        background:
            linear-gradient(
                135deg,
                #2563eb,
                #0284c7
            ) !important;

        color: white !important;

        border: none !important;

        box-shadow:
            0 10px 30px
            rgba(37, 99, 235, 0.20) !important;
    }


    /* ========================================================
       PROGRESS
       ======================================================== */

    [data-testid="stProgressBar"] > div {
        background: #172033;
    }

    [data-testid="stProgressBar"] > div > div {
        background:
            linear-gradient(
                90deg,
                #2563eb,
                #38bdf8
            );
    }


    /* ========================================================
       ALERTS
       ======================================================== */

    [data-testid="stAlert"] {
        background:
            rgba(15, 23, 42, 0.80) !important;

        border-radius: 11px !important;

        border:
            1px solid
            rgba(148, 163, 184, 0.10) !important;

        color: #cbd5e1 !important;
    }


    /* ========================================================
       VIDEO PLAYER
       ======================================================== */

    [data-testid="stVideo"] {
        border-radius: 13px;

        overflow: hidden;

        border:
            1px solid
            rgba(148, 163, 184, 0.12);

        background: #020617;
    }


    /* ========================================================
       SUCCESS PAGE
       ======================================================== */

    .success-hero {
        padding: 30px;

        border-radius: 18px;

        background:
            radial-gradient(
                circle at 50% 0%,
                rgba(34, 197, 94, 0.12),
                transparent 40%
            ),
            linear-gradient(
                145deg,
                rgba(15, 31, 28, 0.95),
                rgba(8, 18, 22, 0.95)
            );

        border:
            1px solid
            rgba(34, 197, 94, 0.16);

        margin-bottom: 25px;
    }

    .success-icon {
        width: 52px;
        height: 52px;

        display: flex;
        align-items: center;
        justify-content: center;

        border-radius: 50%;

        background:
            rgba(34, 197, 94, 0.15);

        border:
            1px solid
            rgba(34, 197, 94, 0.25);

        font-size: 24px;

        margin-bottom: 15px;
    }

    .success-title {
        color: #f8fafc;

        font-size: 30px;

        font-weight: 800;
    }

    .success-description {
        color: #94a3b8;

        font-size: 13px;

        margin-top: 6px;
    }


    /* ========================================================
       RESULT SUMMARY
       ======================================================== */

    .summary-card {
        padding: 24px;

        border-radius: 14px;

        background:
            linear-gradient(
                145deg,
                rgba(16, 26, 44, 0.95),
                rgba(8, 15, 28, 0.95)
            );

        border:
            1px solid
            rgba(148, 163, 184, 0.10);
    }

    .summary-title {
        font-size: 18px;
        font-weight: 700;
        color: #f8fafc;
        margin-bottom: 22px;
    }

    .summary-row {
        display: flex;
        justify-content: space-between;
        align-items: center;

        padding: 13px 0;

        border-bottom:
            1px solid
            rgba(148, 163, 184, 0.08);
    }

    .summary-label {
        color: #64748b;
        font-size: 12px;
    }

    .summary-value {
        color: #e2e8f0;
        font-size: 12px;
        font-weight: 600;
    }

    .ready-message {
        margin-top: 18px;

        padding: 13px;

        border-radius: 10px;

        background:
            rgba(34, 197, 94, 0.08);

        border:
            1px solid
            rgba(34, 197, 94, 0.16);

        color: #86efac;

        font-size: 11px;

        line-height: 1.5;
    }


    /* ========================================================
       DATA / CONTENT CARDS
       ======================================================== */

    .content-card {
        padding: 24px;

        border-radius: 16px;

        background:
            linear-gradient(
                145deg,
                rgba(15, 23, 42, 0.96),
                rgba(8, 15, 27, 0.96)
            );

        border:
            1px solid
            rgba(148, 163, 184, 0.10);

        margin-bottom: 18px;
    }

    .content-card-title {
        color: #f8fafc;
        font-size: 17px;
        font-weight: 700;
        margin-bottom: 8px;
    }

    .content-card-text {
        color: #94a3b8;
        font-size: 12px;
        line-height: 1.7;
    }

    .file-row {
        padding: 17px;

        border-radius: 13px;

        background:
            rgba(15, 23, 42, 0.82);

        border:
            1px solid
            rgba(148, 163, 184, 0.09);

        margin-bottom: 12px;
    }

    .file-title {
        color: #e2e8f0;
        font-size: 14px;
        font-weight: 700;
        word-break: break-word;
    }

    .file-meta {
        color: #64748b;
        font-size: 10px;
        margin-top: 6px;
    }

    .page-title {
        color: #f8fafc;
        font-size: 32px;
        font-weight: 800;
        letter-spacing: -0.8px;
    }

    .page-subtitle {
        color: #64748b;
        font-size: 13px;
        margin-top: 7px;
        margin-bottom: 25px;
    }

    .help-item {
        padding: 18px;
        border-radius: 13px;
        background:
            rgba(15, 23, 42, 0.70);
        border:
            1px solid
            rgba(148, 163, 184, 0.09);
        margin-bottom: 12px;
    }

    .help-title {
        color: #e2e8f0;
        font-size: 14px;
        font-weight: 700;
        margin-bottom: 7px;
    }

    .help-text {
        color: #94a3b8;
        font-size: 11px;
        line-height: 1.7;
    }

    .setting-card {
        padding: 20px;
        border-radius: 14px;
        background:
            linear-gradient(
                145deg,
                rgba(16, 26, 44, 0.95),
                rgba(8, 15, 28, 0.95)
            );
        border:
            1px solid
            rgba(148, 163, 184, 0.10);
        margin-bottom: 12px;
    }

    .setting-label {
        color: #64748b;
        font-size: 10px;
        text-transform: uppercase;
        letter-spacing: 0.7px;
    }

    .setting-value {
        color: #f8fafc;
        font-size: 18px;
        font-weight: 800;
        margin-top: 7px;
    }


    /* ========================================================
       FOOTER
       ======================================================== */

    .app-footer {
        margin-top: 55px;

        padding-top: 20px;

        border-top:
            1px solid
            rgba(148, 163, 184, 0.08);

        display: flex;

        justify-content: space-between;

        color: #475569;

        font-size: 10px;
    }


    /* ========================================================
       RESPONSIVE
       ======================================================== */

    @media (max-width: 900px) {

        .hero-title {
            font-size: 28px;
        }

        .page-title {
            font-size: 26px;
        }

        .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }

        .app-footer {
            flex-direction: column;
            gap: 8px;
        }
    }

    </style>
    """
)


# ============================================================
# DATABASE
# ============================================================

def get_db_connection():
    """
    Create a SQLite connection with Row objects.
    """

    connection = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=30,
    )

    connection.row_factory = sqlite3.Row

    return connection


def init_database():
    """
    Create database and required tables automatically.
    """

    STORAGE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS merged_videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER NOT NULL DEFAULT 0,
                video_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                is_favorite INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """
        )

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_merged_videos_user_id
            ON merged_videos(user_id)
            """
        )

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_merged_videos_user_favorite
            ON merged_videos(user_id, is_favorite)
            """
        )

        connection.commit()

    finally:
        connection.close()


init_database()


# ============================================================
# PASSWORD SECURITY
# ============================================================

def hash_password(password):
    """
    Securely hash a password using PBKDF2-HMAC-SHA256.
    """

    salt = secrets.token_bytes(32)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        310000,
    )

    return (
        "pbkdf2_sha256$310000$"
        + salt.hex()
        + "$"
        + password_hash.hex()
    )


def verify_password(password, stored_hash):
    """
    Verify a plaintext password against a stored PBKDF2 hash.
    """

    try:

        algorithm, iterations, salt_hex, hash_hex = (
            stored_hash.split("$")
        )

        if algorithm != "pbkdf2_sha256":
            return False

        iterations = int(iterations)

        salt = bytes.fromhex(salt_hex)

        expected_hash = bytes.fromhex(hash_hex)

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
        )

        return secrets.compare_digest(
            actual_hash,
            expected_hash,
        )

    except Exception:
        return False


# ============================================================
# DATABASE USER FUNCTIONS
# ============================================================

def get_user_by_login(login_value):
    """
    Find a user by username or email.
    """

    connection = get_db_connection()

    try:

        cursor = connection.execute(
            """
            SELECT
                id,
                username,
                email,
                password_hash,
                created_at
            FROM users
            WHERE username = ?
               OR email = ?
            LIMIT 1
            """,
            (
                login_value.strip(),
                login_value.strip().lower(),
            ),
        )

        return cursor.fetchone()

    finally:
        connection.close()


def get_user_by_id(user_id):
    """
    Retrieve a user by ID.
    """

    connection = get_db_connection()

    try:

        cursor = connection.execute(
            """
            SELECT
                id,
                username,
                email,
                created_at
            FROM users
            WHERE id = ?
            LIMIT 1
            """,
            (user_id,),
        )

        return cursor.fetchone()

    finally:
        connection.close()


def create_user(username, email, password):
    """
    Create a new user.
    """

    username = username.strip()
    email = email.strip().lower()

    password_hash = hash_password(password)

    connection = get_db_connection()

    try:

        connection.execute(
            """
            INSERT INTO users (
                username,
                email,
                password_hash,
                created_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                username,
                email,
                password_hash,
                datetime.now(timezone.utc).isoformat(),
            ),
        )

        connection.commit()

        return True, None

    except sqlite3.IntegrityError as error:

        message = str(error).lower()

        if "username" in message:
            return False, "Username already exists."

        if "email" in message:
            return False, "Email already exists."

        return False, "An account with these details already exists."

    except sqlite3.Error:

        return False, "Could not create the account."

    finally:
        connection.close()


# ============================================================
# MERGED VIDEO DATABASE FUNCTIONS
# ============================================================

def insert_merged_video(
    user_id,
    filename,
    file_path,
    file_size,
    video_count,
):
    """
    Save merged video metadata.
    """

    connection = get_db_connection()

    try:

        cursor = connection.execute(
            """
            INSERT INTO merged_videos (
                user_id,
                filename,
                file_path,
                file_size,
                video_count,
                created_at,
                is_favorite
            )
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            (
                user_id,
                filename,
                str(Path(file_path).resolve()),
                int(file_size),
                int(video_count),
                datetime.now(timezone.utc).isoformat(),
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_user_merged_videos(user_id, favorites_only=False):
    """
    Get videos belonging only to the logged-in user.
    """

    connection = get_db_connection()

    try:

        if favorites_only:

            cursor = connection.execute(
                """
                SELECT *
                FROM merged_videos
                WHERE user_id = ?
                  AND is_favorite = 1
                ORDER BY id DESC
                """,
                (user_id,),
            )

        else:

            cursor = connection.execute(
                """
                SELECT *
                FROM merged_videos
                WHERE user_id = ?
                ORDER BY id DESC
                """,
                (user_id,),
            )

        return cursor.fetchall()

    finally:
        connection.close()


def get_user_merged_video(user_id, video_id):
    """
    Retrieve a specific merged video only when it belongs
    to the logged-in user.
    """

    connection = get_db_connection()

    try:

        cursor = connection.execute(
            """
            SELECT *
            FROM merged_videos
            WHERE id = ?
              AND user_id = ?
            LIMIT 1
            """,
            (
                video_id,
                user_id,
            ),
        )

        return cursor.fetchone()

    finally:
        connection.close()


def set_favorite(user_id, video_id, favorite):
    """
    Update favorite status for a user's own video.
    """

    connection = get_db_connection()

    try:

        cursor = connection.execute(
            """
            UPDATE merged_videos
            SET is_favorite = ?
            WHERE id = ?
              AND user_id = ?
            """,
            (
                1 if favorite else 0,
                video_id,
                user_id,
            ),
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def delete_merged_video(user_id, video_id):
    """
    Delete a user's merged video record and physical file.
    """

    connection = get_db_connection()

    try:

        cursor = connection.execute(
            """
            SELECT *
            FROM merged_videos
            WHERE id = ?
              AND user_id = ?
            LIMIT 1
            """,
            (
                video_id,
                user_id,
            ),
        )

        record = cursor.fetchone()

        if not record:
            return False, "Video not found."

        file_path = Path(record["file_path"]).resolve()

        if not is_user_file_path(
            user_id,
            file_path,
        ):
            return False, "Invalid file location."

        if file_path.exists():

            try:
                file_path.unlink()

            except OSError:
                return False, "Could not delete the video file."

        connection.execute(
            """
            DELETE FROM merged_videos
            WHERE id = ?
              AND user_id = ?
            """,
            (
                video_id,
                user_id,
            ),
        )

        connection.commit()

        return True, None

    finally:
        connection.close()


# ============================================================
# STORAGE SECURITY
# ============================================================

def get_user_storage_dir(user_id):
    """
    Return controlled storage directory for a user.
    """

    user_dir = STORAGE_DIR / f"user_{int(user_id)}"

    user_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    return user_dir


def get_user_merged_dir(user_id):
    """
    Return merged video directory for a user.
    """

    merged_dir = (
        get_user_storage_dir(user_id)
        / "merged"
    )

    merged_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    return merged_dir


def is_user_file_path(user_id, file_path):
    """
    Ensure a path belongs to the logged-in user's storage.
    """

    try:

        expected_root = (
            get_user_storage_dir(user_id)
            .resolve()
        )

        resolved_file = (
            Path(file_path)
            .resolve()
        )

        resolved_file.relative_to(
            expected_root
        )

        return True

    except Exception:
        return False


def safe_output_filename():
    """
    Generate a controlled output filename.
    """

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    random_part = secrets.token_hex(4)

    return (
        f"VideoMerge_{timestamp}_"
        f"{random_part}.mp4"
    )


# ============================================================
# GENERAL HELPERS
# ============================================================

def find_ffmpeg():
    return shutil.which("ffmpeg")


def find_ffprobe():
    return shutil.which("ffprobe")


def format_size(size_bytes):
    if size_bytes is None:
        return "0 B"

    if size_bytes < 1024:
        return f"{size_bytes} B"

    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"

    if size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"

    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def format_datetime(value):
    """
    Convert ISO UTC timestamp into a readable format.
    """

    try:

        parsed = datetime.fromisoformat(
            value
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        return parsed.astimezone().strftime(
            "%d %b %Y, %I:%M %p"
        )

    except Exception:
        return value or "Unknown"


def normalize_email(email):
    return email.strip().lower()


def valid_email(email):
    email = normalize_email(email)

    if not email:
        return False

    if "@" not in email:
        return False

    local, domain = email.rsplit("@", 1)

    return (
        bool(local)
        and bool(domain)
        and "." in domain
    )


def valid_username(username):
    """
    Keep usernames simple and safe.
    """

    username = username.strip()

    if not username:
        return False

    if len(username) < 3 or len(username) > 30:
        return False

    allowed = (
        "abcdefghijklmnopqrstuvwxyz"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "0123456789"
        "_"
        "-"
    )

    return all(
        character in allowed
        for character in username
    )


def valid_password(password):
    return (
        len(password) >= PASSWORD_MIN_LENGTH
        and any(character.isalpha() for character in password)
        and any(character.isdigit() for character in password)
    )


def has_audio_stream(ffprobe_path, video_path):
    """
    Check whether a video contains an audio stream.
    """

    if not ffprobe_path:
        return False

    command = [
        ffprobe_path,
        "-v",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        "stream=codec_type",
        "-of",
        "csv=p=0",
        str(video_path),
    ]

    try:

        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=60,
        )

        return (
            result.returncode == 0
            and bool(result.stdout.strip())
        )

    except Exception:
        return False


# ============================================================
# FFMPEG PROCESSING
# ============================================================

def normalize_video(
    ffmpeg_path,
    ffprobe_path,
    input_path,
    output_path,
):
    """
    Normalize each video to:

    1280x720
    30 FPS
    H.264
    AAC
    Stereo
    MP4
    """

    audio_exists = has_audio_stream(
        ffprobe_path,
        input_path,
    )

    video_filter = (
        f"scale={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:"
        "force_original_aspect_ratio=decrease,"
        f"pad={OUTPUT_WIDTH}:{OUTPUT_HEIGHT}:"
        "(ow-iw)/2:"
        "(oh-ih)/2,"
        f"fps={OUTPUT_FPS},"
        "format=yuv420p"
    )

    if audio_exists:

        command = [
            ffmpeg_path,
            "-y",
            "-i",
            str(input_path),

            "-vf",
            video_filter,

            "-map",
            "0:v:0",

            "-map",
            "0:a:0",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "23",

            "-c:a",
            "aac",

            "-b:a",
            "128k",

            "-ar",
            "48000",

            "-ac",
            "2",

            "-movflags",
            "+faststart",

            str(output_path),
        ]

    else:

        command = [
            ffmpeg_path,
            "-y",

            "-i",
            str(input_path),

            "-f",
            "lavfi",

            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=48000",

            "-map",
            "0:v:0",

            "-map",
            "1:a:0",

            "-vf",
            video_filter,

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "23",

            "-c:a",
            "aac",

            "-b:a",
            "128k",

            "-ar",
            "48000",

            "-ac",
            "2",

            "-shortest",

            "-movflags",
            "+faststart",

            str(output_path),
        ]

    return subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def create_concat_file(
    normalized_paths,
    concat_path,
):
    """
    Create FFmpeg concat demuxer input.
    """

    with open(
        concat_path,
        "w",
        encoding="utf-8",
    ) as file:

        for path in normalized_paths:

            resolved_path = (
                Path(path)
                .resolve()
                .as_posix()
            )

            escaped_path = (
                resolved_path
                .replace("\\", "\\\\")
                .replace("'", "'\\''")
            )

            file.write(
                f"file '{escaped_path}'\n"
            )


def merge_normalized_videos(
    ffmpeg_path,
    concat_path,
    output_path,
):
    """
    Merge normalized MP4 files.
    """

    command = [
        ffmpeg_path,
        "-y",

        "-f",
        "concat",

        "-safe",
        "0",

        "-i",
        str(concat_path),

        "-c",
        "copy",

        "-movflags",
        "+faststart",

        str(output_path),
    ]

    return subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def cleanup_directory(directory):
    try:

        if directory and os.path.exists(directory):

            shutil.rmtree(
                directory,
                ignore_errors=True,
            )

    except Exception:
        pass


# ============================================================
# SYSTEM CHECK
# ============================================================

ffmpeg_path = find_ffmpeg()
ffprobe_path = find_ffprobe()


# ============================================================
# AUTHENTICATION
# ============================================================

def logout_user():
    """
    Clear authenticated and temporary user state.
    """

    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.username = ""
    st.session_state.email = ""

    st.session_state.current_page = "merge"
    st.session_state.auth_page = "login"

    st.session_state.merged_video = None
    st.session_state.merged_filename = "VideoMerge_Output.mp4"
    st.session_state.merged_record_id = None
    st.session_state.merge_complete = False
    st.session_state.file_signature = None
    st.session_state.merged_count = 0
    st.session_state.merged_size = 0

    st.session_state.delete_confirmation_id = None


def render_auth_header():
    render_html(
        """
        <div class="auth-wrapper">

            <div class="auth-brand">

                <div class="auth-brand-icon">
                    🎬
                </div>

                <div class="auth-title">
                    VideoMerge <span class="brand-pro">Pro</span>
                </div>

                <div class="auth-subtitle">
                    Simple. Fast. Professional.
                </div>

            </div>

        </div>
        """
    )


def render_login_page():

    render_auth_header()

    left, center, right = st.columns(
        [1, 2, 1]
    )

    with center:

        render_html(
            """
            <div class="auth-card">

                <div style="
                    color:#f8fafc;
                    font-size:20px;
                    font-weight:800;
                    margin-bottom:6px;
                ">
                    Welcome back
                </div>

                <div style="
                    color:#64748b;
                    font-size:11px;
                    margin-bottom:22px;
                ">
                    Sign in to access your VideoMerge workspace.
                </div>

            </div>
            """
        )

        with st.form(
            "login_form",
            clear_on_submit=False,
        ):

            login_value = st.text_input(
                "Email or Username",
                placeholder="Enter your email or username",
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
            )

            submitted = st.form_submit_button(
                "🔐  Login",
                use_container_width=True,
            )

            if submitted:

                if not login_value.strip():

                    st.error(
                        "Please enter your email or username."
                    )

                elif not password:

                    st.error(
                        "Please enter your password."
                    )

                else:

                    try:

                        user = get_user_by_login(
                            login_value
                        )

                        if (
                            user
                            and verify_password(
                                password,
                                user["password_hash"],
                            )
                        ):

                            st.session_state.logged_in = True
                            st.session_state.user_id = user["id"]
                            st.session_state.username = user["username"]
                            st.session_state.email = user["email"]

                            st.session_state.current_page = "merge"
                            st.session_state.auth_page = "login"

                            st.session_state.merged_video = None
                            st.session_state.merge_complete = False
                            st.session_state.merged_record_id = None
                            st.session_state.file_signature = None

                            st.rerun()

                        else:

                            st.error(
                                "Invalid email/username or password."
                            )

                    except sqlite3.Error:

                        st.error(
                            "Unable to access the account database."
                        )

        render_html(
            """
            <div style="
                height:10px;
            "></div>
            """
        )

        if st.button(
            "Create Account",
            use_container_width=True,
            key="go_register",
        ):

            st.session_state.auth_page = "register"
            st.rerun()

        render_html(
            """
            <div class="auth-info">
                Your password is securely hashed and is never
                displayed or stored as plain text.
            </div>

            <div class="auth-footer">
                VideoMerge Pro v1.0
            </div>
            """
        )


def render_register_page():

    render_auth_header()

    left, center, right = st.columns(
        [1, 2, 1]
    )

    with center:

        render_html(
            """
            <div class="auth-card">

                <div style="
                    color:#f8fafc;
                    font-size:20px;
                    font-weight:800;
                    margin-bottom:6px;
                ">
                    Create your account
                </div>

                <div style="
                    color:#64748b;
                    font-size:11px;
                    margin-bottom:22px;
                ">
                    Your videos and favorites will be stored
                    securely under your account.
                </div>

            </div>
            """
        )

        with st.form(
            "register_form",
            clear_on_submit=False,
        ):

            username = st.text_input(
                "Username",
                placeholder="Choose a username",
            )

            email = st.text_input(
                "Email",
                placeholder="you@example.com",
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder=f"Minimum {PASSWORD_MIN_LENGTH} characters",
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Re-enter your password",
            )

            submitted = st.form_submit_button(
                "✨  Create Account",
                use_container_width=True,
            )

            if submitted:

                username = username.strip()
                email = normalize_email(email)

                if not valid_username(username):

                    st.error(
                        "Username must be 3–30 characters and may contain "
                        "letters, numbers, underscores, or hyphens."
                    )

                elif not valid_email(email):

                    st.error(
                        "Please enter a valid email address."
                    )

                elif not password:

                    st.error(
                        "Please enter a password."
                    )

                elif not valid_password(password):

                    st.error(
                        f"Password must be at least "
                        f"{PASSWORD_MIN_LENGTH} characters and contain "
                        "at least one letter and one number."
                    )

                elif password != confirm_password:

                    st.error(
                        "Passwords do not match."
                    )

                else:

                    success, error_message = create_user(
                        username,
                        email,
                        password,
                    )

                    if success:

                        st.session_state.auth_page = "login"
                        st.session_state.registration_success = True

                        st.rerun()

                    else:

                        st.error(
                            error_message
                            or
                            "Could not create account."
                        )

        if st.session_state.registration_success:

            st.success(
                "Account created successfully. "
                "You can now log in."
            )

            st.session_state.registration_success = False

        render_html(
            """
            <div style="height:10px;"></div>
            """
        )

        if st.button(
            "← Back to Login",
            use_container_width=True,
            key="back_login",
        ):

            st.session_state.auth_page = "login"
            st.rerun()

        render_html(
            """
            <div class="auth-info">
                Passwords are protected using PBKDF2-HMAC-SHA256.
            </div>

            <div class="auth-footer">
                VideoMerge Pro v1.0
            </div>
            """
        )


# ============================================================
# AUTH ROUTING
# ============================================================

if not st.session_state.logged_in:

    if st.session_state.auth_page == "register":
        render_register_page()
    else:
        render_login_page()

    st.stop()


# ============================================================
# SIDEBAR
# ============================================================

PAGE_INFO = {
    "merge": (
        "Workspace",
        "Merge Videos",
        "Ready to create",
    ),
    "recent": (
        "Workspace",
        "Recent Files",
        "Your recent videos",
    ),
    "favorites": (
        "Workspace",
        "Favorites",
        "Your favorite videos",
    ),
    "help": (
        "Support",
        "Help & Support",
        "Support center",
    ),
    "settings": (
        "Preferences",
        "Settings",
        "Processing profile",
    ),
}


def sidebar_navigation_button(
    page_key,
    label,
):
    active_class = (
        "active"
        if st.session_state.current_page == page_key
        else ""
    )

    render_html(
        f"""
        <div class="nav-button-wrap {active_class}">
        """
    )

    clicked = st.button(
        label,
        use_container_width=True,
        key=f"nav_{page_key}",
    )

    render_html(
        """
        </div>
        """
    )

    if clicked:

        if (
            st.session_state.current_page
            != page_key
        ):

            st.session_state.current_page = page_key

            st.session_state.merged_video = None
            st.session_state.merge_complete = False

            st.rerun()


with st.sidebar:

    render_html(
        """
        <div class="sidebar-content">

            <div class="brand">

                <div class="brand-icon">
                    🎬
                </div>

                <div class="brand-text">

                    <div class="brand-name">
                        VideoMerge
                        <span class="brand-pro">Pro</span>
                    </div>

                    <div class="brand-tagline">
                        Simple. Fast. Professional.
                    </div>

                </div>

            </div>

            <div class="sidebar-section-title">
                Workspace
            </div>
        """
    )

    sidebar_navigation_button(
        "merge",
        "🎬  Merge Videos",
    )

    sidebar_navigation_button(
        "recent",
        "📁  Recent Files",
    )

    sidebar_navigation_button(
        "favorites",
        "⭐  Favorites",
    )

    render_html(
        """
            <div class="sidebar-section-title">
                Support
            </div>
        """
    )

    sidebar_navigation_button(
        "help",
        "❓  Help & Support",
    )

    sidebar_navigation_button(
        "settings",
        "⚙️  Settings",
    )

    render_html(
        f"""
            <div class="sidebar-premium">

                <div class="premium-icon">
                    ✨
                </div>

                <div class="premium-title">
                    Create without limits
                </div>

                <div class="premium-text">
                    Merge your videos quickly and
                    keep your workflow simple.
                </div>

                <div class="premium-button">
                    VideoMerge Pro
                </div>

            </div>

            <div class="sidebar-user">

                <div class="sidebar-user-icon">
                    👤
                </div>

                <div class="sidebar-user-name">
                    {html.escape(st.session_state.username)}
                </div>

                <div class="sidebar-user-email">
                    {html.escape(st.session_state.email)}
                </div>

            </div>
        """
    )

    render_html(
        """
        <div class="logout-button">
        """
    )

    logout_clicked = st.button(
        "↪  Logout",
        use_container_width=True,
        key="logout_button",
    )

    render_html(
        """
        </div>
        """
    )

    if logout_clicked:

        logout_user()
        st.rerun()

    render_html(
        f"""
            <div class="sidebar-bottom">
                VideoMerge Pro v{APP_VERSION}
            </div>

        </div>
        """
    )


# ============================================================
# TOP BAR
# ============================================================

breadcrumb_root, page_title, status_label = PAGE_INFO.get(
    st.session_state.current_page,
    PAGE_INFO["merge"],
)

render_html(
    f"""
    <div class="topbar">

        <div class="breadcrumb">
            {html.escape(breadcrumb_root)}
            &nbsp;/&nbsp;
            <span>
                {html.escape(page_title)}
            </span>
        </div>

        <div class="top-status">

            <div class="status-dot"></div>

            {html.escape(status_label)}

        </div>

    </div>
    """
)


# ============================================================
# PAGE: HELP & SUPPORT
# ============================================================

def render_help_page():

    render_html(
        """
        <div class="page-title">
            Help & Support
        </div>

        <div class="page-subtitle">
            Everything you need to upload, merge and manage
            your videos with VideoMerge Pro.
        </div>
        """
    )

    help_sections = [
        (
            "📤 How to Upload Videos",
            """
            1. Open Merge Videos from the sidebar.
            <br>
            2. Click Upload Videos.
            <br>
            3. Select two or more supported video files.
            <br>
            4. Review the uploaded videos.
            <br>
            5. Click Merge Videos to begin processing.
            """,
        ),
        (
            "🎞 Supported Formats",
            "MP4, MOV, AVI, MKV, WEBM, MPEG, MPG, M4V and WMV.",
        ),
        (
            "📦 Maximum File Size",
            f"Each uploaded video can be up to <strong>{MAX_FILE_SIZE_MB} MB</strong>.",
        ),
        (
            "🔗 How Merging Works",
            """
            Every source video is normalized before concatenation.
            VideoMerge Pro converts different resolutions, frame rates
            and audio configurations into a consistent processing format.
            This allows the normalized videos to be safely combined.
            """,
        ),
        (
            "🎬 Output",
            f"""
            <strong>Format:</strong> {OUTPUT_FORMAT}
            <br>
            <strong>Video:</strong> {OUTPUT_VIDEO_CODEC}
            <br>
            <strong>Audio:</strong> {OUTPUT_AUDIO_CODEC}
            <br>
            <strong>Resolution:</strong> {OUTPUT_WIDTH} × {OUTPUT_HEIGHT}
            <br>
            <strong>Frame Rate:</strong> {OUTPUT_FPS} FPS
            """,
        ),
        (
            "⚙️ FFmpeg Requirement",
            """
            FFmpeg and FFprobe must be installed on the machine and
            available through the system PATH. VideoMerge Pro uses
            FFmpeg for normalization and final concatenation and
            FFprobe for audio-stream analysis.
            """,
        ),
    ]

    for title, description in help_sections:

        render_html(
            f"""
            <div class="help-item">

                <div class="help-title">
                    {title}
                </div>

                <div class="help-text">
                    {description}
                </div>

            </div>
            """
        )

    render_html(
        """
        <div class="content-card">

            <div class="content-card-title">
                🔧 Troubleshooting
            </div>

            <div class="content-card-text">

                <strong>FFmpeg not detected</strong><br>
                Install FFmpeg and make sure its executable is available
                in your system PATH.<br><br>

                <strong>FFprobe not detected</strong><br>
                Make sure FFprobe is installed together with FFmpeg
                and available in PATH.<br><br>

                <strong>Unsupported video</strong><br>
                Confirm that the file uses one of the supported formats
                listed above.<br><br>

                <strong>File too large</strong><br>
                Each file must be within the configured
                {MAX_FILE_SIZE_MB} MB limit.<br><br>

                <strong>Corrupted video</strong><br>
                Try opening the original file in a media player first.
                A damaged source file may not be processable by FFmpeg.<br><br>

                <strong>Merge failure</strong><br>
                Review the technical details shown by the application
                when available. Different or damaged source files can
                cause FFmpeg processing to fail.

            </div>

        </div>
        """
    )

    render_html(
        """
        <div class="app-footer">

            <div>
                VideoMerge Pro
            </div>

            <div>
                Combine moments. Create memories. ♥
            </div>

        </div>
        """
    )


# ============================================================
# PAGE: SETTINGS
# ============================================================

def render_settings_page():

    render_html(
        """
        <div class="page-title">
            Settings
        </div>

        <div class="page-subtitle">
            Current processing configuration used by VideoMerge Pro.
        </div>

        <div class="content-card">

            <div class="content-card-title">
                Current Processing Profile
            </div>

            <div class="content-card-text">
                These values are intentionally displayed as a
                read-only profile so the processing pipeline remains
                stable and predictable.
            </div>

        </div>
        """
    )

    columns = st.columns(5)

    settings = [
        (
            "Resolution",
            f"{OUTPUT_WIDTH} × {OUTPUT_HEIGHT}",
        ),
        (
            "Frame Rate",
            f"{OUTPUT_FPS} FPS",
        ),
        (
            "Video Codec",
            OUTPUT_VIDEO_CODEC,
        ),
        (
            "Audio Codec",
            OUTPUT_AUDIO_CODEC,
        ),
        (
            "Output Format",
            OUTPUT_FORMAT,
        ),
    ]

    for column, (
        label,
        value,
    ) in zip(columns, settings):

        with column:

            render_html(
                f"""
                <div class="setting-card">

                    <div class="setting-label">
                        {html.escape(label)}
                    </div>

                    <div class="setting-value">
                        {html.escape(value)}
                    </div>

                </div>
                """
            )

    render_html(
        """
        <div class="content-card">

            <div class="content-card-title">
                Processing Pipeline
            </div>

            <div class="content-card-text">

                Upload
                → Temporary Input
                → Normalize
                → 1280 × 720
                → 30 FPS
                → H.264
                → AAC
                → Concat
                → MP4
                → Persistent User Storage
                → SQLite Metadata

            </div>

        </div>
        """
    )

    render_html(
        """
        <div class="app-footer">

            <div>
                VideoMerge Pro
            </div>

            <div>
                Stable processing profile
            </div>

        </div>
        """
    )


# ============================================================
# PAGE: RECENT FILES
# ============================================================

def render_video_record(record, favorites_page=False):

    video_id = int(record["id"])

    file_path = Path(
        record["file_path"]
    ).resolve()

    file_exists = (
        file_path.exists()
        and file_path.is_file()
        and is_user_file_path(
            st.session_state.user_id,
            file_path,
        )
    )

    render_html(
        f"""
        <div class="file-row">

            <div class="file-title">
                {html.escape(record["filename"])}
            </div>

            <div class="file-meta">
                {record["video_count"]} videos
                &nbsp; • &nbsp;
                {format_size(record["file_size"])}
                &nbsp; • &nbsp;
                {html.escape(format_datetime(record["created_at"]))}
                &nbsp; • &nbsp;
                {"⭐ Favorite" if record["is_favorite"] else "☆ Not favorite"}
            </div>

        </div>
        """
    )

    if not file_exists:

        st.warning(
            "This video file is no longer available."
        )

        if st.session_state.delete_confirmation_id == video_id:

            confirm_col, cancel_col = st.columns(2)

            with confirm_col:

                if st.button(
                    "Confirm Remove",
                    key=f"confirm_missing_{video_id}",
                    use_container_width=True,
                ):

                    success, error_message = delete_merged_video(
                        st.session_state.user_id,
                        video_id,
                    )

                    st.session_state.delete_confirmation_id = None

                    if success:

                        st.success(
                            "Missing video record removed."
                        )

                        st.rerun()

                    else:

                        st.error(
                            error_message
                            or
                            "Could not remove the record."
                        )

            with cancel_col:

                if st.button(
                    "Cancel",
                    key=f"cancel_missing_{video_id}",
                    use_container_width=True,
                ):

                    st.session_state.delete_confirmation_id = None
                    st.rerun()

        else:

            if st.button(
                "🗑 Remove Missing Record",
                key=f"remove_missing_{video_id}",
                use_container_width=True,
            ):

                st.session_state.delete_confirmation_id = video_id
                st.rerun()

        return

    if favorites_page:
        button_columns = st.columns(4)
    else:
        button_columns = st.columns(5)

    with button_columns[0]:

        preview_clicked = st.button(
            "▶ Preview",
            key=f"preview_{video_id}",
            use_container_width=True,
        )

    with button_columns[1]:

        with open(
            file_path,
            "rb",
        ) as video_handle:

            video_bytes = video_handle.read()

        st.download_button(
            "⬇ Download",
            data=video_bytes,
            file_name=record["filename"],
            mime="video/mp4",
            key=f"download_{video_id}",
            use_container_width=True,
        )

    with button_columns[2]:

        favorite_text = (
            "⭐ Remove Favorite"
            if record["is_favorite"]
            else "☆ Add Favorite"
        )

        favorite_clicked = st.button(
            favorite_text,
            key=f"favorite_{video_id}",
            use_container_width=True,
        )

        if favorite_clicked:

            success = set_favorite(
                st.session_state.user_id,
                video_id,
                not bool(record["is_favorite"]),
            )

            if success:
                st.rerun()
            else:
                st.error(
                    "Could not update favorite status."
                )

    with button_columns[3]:

        delete_clicked = st.button(
            "🗑 Delete",
            key=f"delete_{video_id}",
            use_container_width=True,
        )

        if delete_clicked:

            st.session_state.delete_confirmation_id = video_id
            st.rerun()

    if st.session_state.delete_confirmation_id == video_id:

        render_html(
            """
            <div style="
                margin-top:10px;
                margin-bottom:10px;
                color:#fca5a5;
                font-size:11px;
            ">
                Are you sure you want to permanently delete this
                merged video?
            </div>
            """
        )

        confirm_col, cancel_col = st.columns(2)

        with confirm_col:

            if st.button(
                "Confirm Delete",
                key=f"confirm_delete_{video_id}",
                use_container_width=True,
            ):

                success, error_message = delete_merged_video(
                    st.session_state.user_id,
                    video_id,
                )

                st.session_state.delete_confirmation_id = None

                if success:

                    if (
                        st.session_state.merged_record_id
                        == video_id
                    ):

                        st.session_state.merged_record_id = None
                        st.session_state.merged_video = None
                        st.session_state.merge_complete = False

                    st.rerun()

                else:

                    st.error(
                        error_message
                        or
                        "Could not delete the video."
                    )

        with cancel_col:

            if st.button(
                "Cancel",
                key=f"cancel_delete_{video_id}",
                use_container_width=True,
            ):

                st.session_state.delete_confirmation_id = None
                st.rerun()

    if preview_clicked:

        with st.expander(
            f"▶  Preview {record['filename']}",
            expanded=True,
        ):

            if file_exists:

                st.video(
                    str(file_path)
                )

            else:

                st.warning(
                    "This video file is no longer available."
                )


def render_recent_page():

    render_html(
        """
        <div class="page-title">
            Recent Files
        </div>

        <div class="page-subtitle">
            Your previously merged videos are stored persistently
            under your account.
        </div>
        """
    )

    try:

        records = get_user_merged_videos(
            st.session_state.user_id
        )

    except sqlite3.Error:

        st.error(
            "Unable to load recent files."
        )

        return

    if not records:

        render_html(
            """
            <div class="empty-state">

                <div class="empty-icon">
                    📁
                </div>

                <div class="empty-title">
                    No recent files yet
                </div>

                <div class="empty-text">
                    Your merged videos will appear here.
                </div>

            </div>
            """
        )

        return

    for record in records:

        render_video_record(
            record,
            favorites_page=False,
        )

    render_html(
        """
        <div class="app-footer">

            <div>
                VideoMerge Pro
            </div>

            <div>
                Persistent local video storage
            </div>

        </div>
        """
    )


# ============================================================
# PAGE: FAVORITES
# ============================================================

def render_favorites_page():

    render_html(
        """
        <div class="page-title">
            Favorites
        </div>

        <div class="page-subtitle">
            Quickly access the merged videos you marked as favorites.
        </div>
        """
    )

    try:

        records = get_user_merged_videos(
            st.session_state.user_id,
            favorites_only=True,
        )

    except sqlite3.Error:

        st.error(
            "Unable to load favorites."
        )

        return

    if not records:

        render_html(
            """
            <div class="empty-state">

                <div class="empty-icon">
                    ⭐
                </div>

                <div class="empty-title">
                    No favorites yet
                </div>

                <div class="empty-text">
                    Favorite your merged videos to access them quickly here.
                </div>

            </div>
            """
        )

        return

    for record in records:

        render_video_record(
            record,
            favorites_page=True,
        )

    render_html(
        """
        <div class="app-footer">

            <div>
                VideoMerge Pro
            </div>

            <div>
                Your favorite merged videos
            </div>

        </div>
        """
    )


# ============================================================
# PAGE: MERGE VIDEOS
# ============================================================

def render_merge_page():

    # --------------------------------------------------------
    # SUCCESS RESULT
    # --------------------------------------------------------

    if (
        st.session_state.merged_record_id
        and st.session_state.merge_complete
    ):

        record = None

        try:

            record = get_user_merged_video(
                st.session_state.user_id,
                st.session_state.merged_record_id,
            )

        except sqlite3.Error:

            record = None

        if record:

            stored_path = Path(
                record["file_path"]
            ).resolve()

            valid_stored_path = (
                stored_path.exists()
                and stored_path.is_file()
                and is_user_file_path(
                    st.session_state.user_id,
                    stored_path,
                )
            )

            if valid_stored_path:

                render_html(
                    """
                    <div class="success-hero">

                        <div class="success-icon">
                            ✓
                        </div>

                        <div class="success-title">
                            Merge Complete!
                        </div>

                        <div class="success-description">
                            Your videos have been successfully
                            combined into one persistent MP4 file.
                        </div>

                    </div>
                    """
                )

                top_col1, top_col2 = st.columns(
                    [3, 1]
                )

                with top_col1:

                    render_html(
                        """
                        <div style="
                            color:#64748b;
                            font-size:12px;
                            margin-bottom:10px;
                        ">
                            FINAL VIDEO
                        </div>
                        """
                    )

                with top_col2:

                    if st.button(
                        "↻  Merge Another",
                        use_container_width=True,
                        key="merge_another",
                    ):

                        st.session_state.merged_video = None
                        st.session_state.merge_complete = False
                        st.session_state.merged_record_id = None
                        st.session_state.file_signature = None

                        st.rerun()

                result_left, result_right = st.columns(
                    [2.2, 1]
                )

                with result_left:

                    st.video(
                        str(stored_path)
                    )

                with result_right:

                    render_html(
                        """
                        <div class="summary-card">

                            <div class="summary-title">
                                Merge Summary
                            </div>

                        </div>
                        """
                    )

                    summary_data = [
                        (
                            "Total Videos",
                            str(record["video_count"]),
                        ),
                        (
                            "Output Size",
                            format_size(record["file_size"]),
                        ),
                        (
                            "Format",
                            OUTPUT_FORMAT,
                        ),
                        (
                            "Resolution",
                            f"{OUTPUT_WIDTH} × {OUTPUT_HEIGHT}",
                        ),
                        (
                            "Frame Rate",
                            f"{OUTPUT_FPS} FPS",
                        ),
                    ]

                    for label, value in summary_data:

                        render_html(
                            f"""
                            <div class="summary-row">

                                <span class="summary-label">
                                    {html.escape(label)}
                                </span>

                                <span class="summary-value">
                                    {html.escape(value)}
                                </span>

                            </div>
                            """
                        )

                    render_html(
                        f"""
                        <div class="ready-message">
                            ✓ Your video is safely stored in your
                            VideoMerge Pro library.
                            {"⭐ Favorite" if record["is_favorite"] else "☆ Not favorite"}
                        </div>

                        <div style="height:12px;"></div>
                        """
                    )

                    with open(
                        stored_path,
                        "rb",
                    ) as output_file:

                        persistent_bytes = output_file.read()

                    st.download_button(
                        label="⬇  Download Video",
                        data=persistent_bytes,
                        file_name=record["filename"],
                        mime="video/mp4",
                        use_container_width=True,
                        key="success_download",
                    )

                    favorite_label = (
                        "⭐ Remove from Favorites"
                        if record["is_favorite"]
                        else "☆ Add to Favorites"
                    )

                    if st.button(
                        favorite_label,
                        use_container_width=True,
                        key="success_favorite",
                    ):

                        set_favorite(
                            st.session_state.user_id,
                            record["id"],
                            not bool(record["is_favorite"]),
                        )

                        st.rerun()

                render_html(
                    """
                    <div style="
                        margin-top:32px;
                        margin-bottom:16px;
                        font-size:18px;
                        font-weight:700;
                        color:#f8fafc;
                    ">
                        Merge Information
                    </div>
                    """
                )

                render_html(
                    f"""
                    <div class="content-card">

                        <div class="content-card-title">
                            Persistent Storage
                        </div>

                        <div class="content-card-text">
                            This merged video is stored in your
                            private application storage and its
                            metadata is associated with your account
                            in SQLite.
                            <br><br>
                            <strong>Created:</strong>
                            {html.escape(format_datetime(record["created_at"]))}
                        </div>

                    </div>
                    """
                )

                render_html(
                    """
                    <div class="app-footer">

                        <div>
                            VideoMerge Pro
                        </div>

                        <div>
                            Combine moments. Create memories. ♥
                        </div>

                    </div>
                    """
                )

                return

            else:

                st.warning(
                    "This video is no longer available in storage."
                )

                st.session_state.merged_video = None
                st.session_state.merge_complete = False
                st.session_state.merged_record_id = None

        else:

            st.session_state.merged_video = None
            st.session_state.merge_complete = False
            st.session_state.merged_record_id = None

    # --------------------------------------------------------
    # MAIN HERO
    # --------------------------------------------------------

    render_html(
        """
        <div class="hero">

            <div class="hero-title">
                Merge your videos,
                <span class="gradient">
                    beautifully.
                </span>
            </div>

            <div class="hero-subtitle">
                Combine multiple video files into one
                seamless, high-quality MP4.
                Simple workflow, professional result.
            </div>

        </div>
        """
    )

    # --------------------------------------------------------
    # SYSTEM STATUS
    # --------------------------------------------------------

    status1, status2, status3 = st.columns(3)

    with status1:

        if ffmpeg_path:

            render_html(
                """
                <div class="status-card">

                    <div class="status-label">
                        Video Processing
                    </div>

                    <div class="status-value status-ready">
                        ● Ready
                    </div>

                </div>
                """
            )

        else:

            render_html(
                """
                <div class="status-card">

                    <div class="status-label">
                        Video Processing
                    </div>

                    <div
                        class="status-value"
                        style="color:#f87171;"
                    >
                        ● Unavailable
                    </div>

                </div>
                """
            )

    with status2:

        if ffprobe_path:

            render_html(
                """
                <div class="status-card">

                    <div class="status-label">
                        Video Analysis
                    </div>

                    <div class="status-value status-ready">
                        ● Ready
                    </div>

                </div>
                """
            )

        else:

            render_html(
                """
                <div class="status-card">

                    <div class="status-label">
                        Video Analysis
                    </div>

                    <div
                        class="status-value"
                        style="color:#f87171;"
                    >
                        ● Unavailable
                    </div>

                </div>
                """
            )

    with status3:

        render_html(
            f"""
            <div class="status-card">

                <div class="status-label">
                    Upload Limit
                </div>

                <div class="status-value status-blue">
                    {MAX_FILE_SIZE_MB} MB / file
                </div>

            </div>
            """
        )

    # --------------------------------------------------------
    # UPLOAD CARD
    # --------------------------------------------------------

    render_html(
        """
        <div class="upload-card">

            <div class="section-heading">

                <div class="upload-icon">
                    ↑
                </div>

                <div>
                    Upload Videos
                </div>

            </div>

            <div class="section-description">
                Select two or more videos.
                They will be merged in the order you upload them.
            </div>

        </div>
        """
    )

    uploaded_files = st.file_uploader(
        "Upload Videos",
        type=SUPPORTED_FORMATS,
        accept_multiple_files=True,
        help=(
            "Supported formats: MP4, MOV, AVI, MKV, "
            "WEBM, MPEG, MPG, M4V and WMV."
        ),
        label_visibility="collapsed",
        key="merge_uploader",
    )

    # --------------------------------------------------------
    # EMPTY STATE
    # --------------------------------------------------------

    if not uploaded_files:

        render_html(
            """
            <div class="empty-state">

                <div class="empty-icon">
                    📁
                </div>

                <div class="empty-title">
                    Your videos will appear here
                </div>

                <div class="empty-text">
                    Upload two or more videos to start merging.
                </div>

            </div>
            """
        )

        render_html(
            """
            <div style="
                margin-top:32px;
                margin-bottom:18px;
                font-size:18px;
                font-weight:700;
                color:#f8fafc;
            ">
                How it works
            </div>
            """
        )

        h1, h2, h3, h4 = st.columns(4)

        steps = [
            (
                "01",
                "Upload",
                "Choose your video files.",
            ),
            (
                "02",
                "Review",
                "Check your videos before merging.",
            ),
            (
                "03",
                "Merge",
                "Create one seamless MP4.",
            ),
            (
                "04",
                "Download",
                "Save your finished video.",
            ),
        ]

        for column, data in zip(
            [h1, h2, h3, h4],
            steps,
        ):

            number, title, description = data

            with column:

                render_html(
                    f"""
                    <div class="metric-card">

                        <div style="
                            color:#60a5fa;
                            font-size:11px;
                            font-weight:800;
                        ">
                            {html.escape(number)}
                        </div>

                        <div style="
                            margin-top:9px;
                            color:#e2e8f0;
                            font-size:14px;
                            font-weight:700;
                        ">
                            {html.escape(title)}
                        </div>

                        <div style="
                            margin-top:6px;
                            color:#64748b;
                            font-size:10px;
                            line-height:1.5;
                        ">
                            {html.escape(description)}
                        </div>

                    </div>
                    """
                )

        render_html(
            """
            <div class="app-footer">

                <div>
                    VideoMerge Pro
                </div>

                <div>
                    Combine moments. Create memories. ♥
                </div>

            </div>
            """
        )

        return

    # --------------------------------------------------------
    # FILE SIGNATURE
    # --------------------------------------------------------

    current_file_signature = tuple(
        (
            file.name,
            file.size,
        )
        for file in uploaded_files
    )

    if (
        st.session_state.file_signature
        != current_file_signature
    ):

        st.session_state.file_signature = (
            current_file_signature
        )

        st.session_state.merged_video = None
        st.session_state.merge_complete = False
        st.session_state.merged_record_id = None

    # --------------------------------------------------------
    # VALIDATE FILE SIZES
    # --------------------------------------------------------

    oversized_files = []

    for uploaded_file in uploaded_files:

        if uploaded_file.size > MAX_FILE_SIZE_BYTES:

            oversized_files.append(
                uploaded_file.name
            )

    # --------------------------------------------------------
    # UPLOAD STATISTICS
    # --------------------------------------------------------

    total_files = len(uploaded_files)

    total_size = sum(
        file.size
        for file in uploaded_files
    )

    render_html(
        """
        <div style="
            margin-top:30px;
            margin-bottom:15px;
            font-size:18px;
            font-weight:700;
            color:#f8fafc;
        ">
            Upload Summary
        </div>
        """
    )

    metric1, metric2, metric3, metric4 = st.columns(4)

    with metric1:

        render_html(
            f"""
            <div class="metric-card">

                <div class="metric-label">
                    Videos
                </div>

                <div class="metric-value">
                    {total_files}
                </div>

            </div>
            """
        )

    with metric2:

        render_html(
            f"""
            <div class="metric-card">

                <div class="metric-label">
                    Total Size
                </div>

                <div class="metric-value">
                    {format_size(total_size)}
                </div>

            </div>
            """
        )

    with metric3:

        render_html(
            """
            <div class="metric-card">

                <div class="metric-label">
                    Output
                </div>

                <div class="metric-value metric-accent">
                    MP4
                </div>

            </div>
            """
        )

    with metric4:

        processing_status = (
            "Ready"
            if ffmpeg_path
            else "Unavailable"
        )

        safe_processing_status = html.escape(
            processing_status
        )

        render_html(
            f"""
            <div class="metric-card">

                <div class="metric-label">
                    Processing
                </div>

                <div
                    class="metric-value"
                    style="font-size:18px;"
                >
                    {safe_processing_status}
                </div>

            </div>
            """
        )

    # --------------------------------------------------------
    # OVERSIZED WARNING
    # --------------------------------------------------------

    if oversized_files:

        st.error(
            f"Some files exceed the "
            f"{MAX_FILE_SIZE_MB} MB limit."
        )

        for filename in oversized_files:

            st.write(
                f"• {filename}"
            )

    # --------------------------------------------------------
    # VIDEO LIST
    # --------------------------------------------------------

    render_html(
        """
        <div style="
            margin-top:32px;
            margin-bottom:5px;
            font-size:18px;
            font-weight:700;
            color:#f8fafc;
        ">
            Your Videos
        </div>
        """
    )

    render_html(
        """
        <div style="
            color:#64748b;
            font-size:11px;
            margin-bottom:18px;
        ">
            Videos will be merged in the order shown below.
        </div>
        """
    )

    for index, video_file in enumerate(
        uploaded_files
    ):

        extension = (
            Path(video_file.name)
            .suffix
            .upper()
            .replace(".", "")
        )

        safe_name = html.escape(
            video_file.name
        )

        render_html(
            f"""
            <div class="video-card">

                <div style="
                    display:flex;
                    align-items:center;
                    gap:13px;
                ">

                    <div class="video-number">
                        {index + 1}
                    </div>

                    <div style="
                        flex:1;
                        min-width:0;
                    ">

                        <div class="video-name">
                            {safe_name}
                        </div>

                        <div class="video-meta">
                            {format_size(video_file.size)}
                            &nbsp; • &nbsp;
                            {html.escape(extension)}
                        </div>

                    </div>

                </div>

            </div>
            """
        )

        with st.expander(
            f"▶  Preview {video_file.name}",
        ):

            try:

                st.video(
                    video_file
                )

            except Exception:

                st.warning(
                    "This video could not be previewed."
                )

    # --------------------------------------------------------
    # MERGE PANEL
    # --------------------------------------------------------

    render_html(
        f"""
        <div class="merge-panel">

            <div class="section-heading">
                🔗 Ready to merge?
            </div>

            <div class="section-description">
                Your videos will be normalized automatically
                so different resolutions, frame rates and
                audio configurations can be combined safely.
            </div>

            <div class="settings-row">

                <div class="setting-chip">
                    <strong>Resolution</strong>
                    &nbsp;{OUTPUT_WIDTH} × {OUTPUT_HEIGHT}
                </div>

                <div class="setting-chip">
                    <strong>Frame Rate</strong>
                    &nbsp;{OUTPUT_FPS} FPS
                </div>

                <div class="setting-chip">
                    <strong>Video</strong>
                    &nbsp;{OUTPUT_VIDEO_CODEC}
                </div>

                <div class="setting-chip">
                    <strong>Audio</strong>
                    &nbsp;{OUTPUT_AUDIO_CODEC}
                </div>

                <div class="setting-chip">
                    <strong>Output</strong>
                    &nbsp;{OUTPUT_FORMAT}
                </div>

            </div>

        </div>
        """
    )

    # --------------------------------------------------------
    # MERGE VALIDATION
    # --------------------------------------------------------

    can_merge = True

    if len(uploaded_files) < 2:

        st.warning(
            "Please upload at least 2 videos."
        )

        can_merge = False

    if oversized_files:

        can_merge = False

    if not ffmpeg_path:

        st.error(
            "Video processing is currently unavailable. "
            "FFmpeg is not installed or is not available in PATH."
        )

        can_merge = False

    if not ffprobe_path:

        st.error(
            "Video analysis is currently unavailable. "
            "FFprobe is not available in PATH."
        )

        can_merge = False

    # --------------------------------------------------------
    # MERGE BUTTON
    # --------------------------------------------------------

    if can_merge:

        render_html(
            """
            <div style="height:20px;"></div>
            """
        )

        merge_clicked = st.button(
            "🔗  Merge Videos",
            use_container_width=True,
            key="merge_videos_button",
        )

        if merge_clicked:

            temp_dir = None

            try:

                # ------------------------------------------------
                # TEMP DIRECTORY
                # ------------------------------------------------

                temp_dir = tempfile.mkdtemp(
                    prefix="videomerge_"
                )

                input_dir = Path(temp_dir) / "input"
                normalized_dir = Path(temp_dir) / "normalized"

                input_dir.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                normalized_dir.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                # ------------------------------------------------
                # PROCESSING UI
                # ------------------------------------------------

                render_html(
                    """
                    <div style="
                        margin-top:25px;
                        margin-bottom:10px;
                        color:#e2e8f0;
                        font-size:15px;
                        font-weight:700;
                    ">
                        Processing your videos
                    </div>
                    """
                )

                progress = st.progress(0)

                status_text = st.empty()

                status_text.markdown(
                    """
                    <div style="
                        color:#94a3b8;
                        font-size:11px;
                    ">
                        📥 Preparing uploaded videos...
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # ------------------------------------------------
                # SAVE UPLOADS TEMPORARILY
                # ------------------------------------------------

                saved_files = []

                total_uploads = len(
                    uploaded_files
                )

                for index, uploaded_file in enumerate(
                    uploaded_files
                ):

                    extension = (
                        Path(uploaded_file.name)
                        .suffix
                        .lower()
                    )

                    if not extension:
                        extension = ".mp4"

                    input_path = (
                        input_dir
                        / f"video_{index + 1}{extension}"
                    )

                    with open(
                        input_path,
                        "wb",
                    ) as output_file:

                        output_file.write(
                            uploaded_file.getbuffer()
                        )

                    saved_files.append(
                        input_path
                    )

                    progress.progress(
                        int(
                            (
                                (index + 1)
                                /
                                total_uploads
                            )
                            * 10
                        )
                    )

                # ------------------------------------------------
                # NORMALIZE
                # ------------------------------------------------

                normalized_files = []

                total_videos = len(
                    saved_files
                )

                for index, input_path in enumerate(
                    saved_files
                ):

                    status_text.markdown(
                        f"""
                        <div style="
                            color:#93c5fd;
                            font-size:11px;
                        ">
                            🎬 Processing video
                            {index + 1}
                            of
                            {total_videos}
                            &nbsp;•&nbsp;
                            {html.escape(input_path.name)}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    normalized_path = (
                        normalized_dir
                        / f"normalized_{index + 1}.mp4"
                    )

                    result = normalize_video(
                        ffmpeg_path,
                        ffprobe_path,
                        input_path,
                        normalized_path,
                    )

                    if result.returncode != 0:

                        st.error(
                            f"Could not process video "
                            f"{index + 1}."
                        )

                        with st.expander(
                            "Show processing details"
                        ):

                            st.code(
                                result.stderr[-8000:]
                            )

                        return

                    if (
                        not normalized_path.exists()
                        or
                        normalized_path.stat().st_size == 0
                    ):

                        st.error(
                            f"Video {index + 1} "
                            f"produced an empty output."
                        )

                        return

                    normalized_files.append(
                        normalized_path
                    )

                    progress.progress(
                        10
                        +
                        int(
                            (
                                (index + 1)
                                /
                                total_videos
                            )
                            * 65
                        )
                    )

                # ------------------------------------------------
                # CONCAT
                # ------------------------------------------------

                status_text.markdown(
                    """
                    <div style="
                        color:#93c5fd;
                        font-size:11px;
                    ">
                        🔗 Preparing final merge...
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                concat_file = (
                    Path(temp_dir)
                    / "concat.txt"
                )

                create_concat_file(
                    normalized_files,
                    concat_file,
                )

                progress.progress(82)

                # ------------------------------------------------
                # FINAL TEMP OUTPUT
                # ------------------------------------------------

                temp_output = (
                    Path(temp_dir)
                    / "VideoMerge_Output.mp4"
                )

                status_text.markdown(
                    """
                    <div style="
                        color:#93c5fd;
                        font-size:11px;
                    ">
                        🎬 Creating your final video...
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                result = merge_normalized_videos(
                    ffmpeg_path,
                    concat_file,
                    temp_output,
                )

                progress.progress(95)

                # ------------------------------------------------
                # VERIFY OUTPUT
                # ------------------------------------------------

                if (
                    result.returncode != 0
                    or
                    not temp_output.exists()
                    or
                    temp_output.stat().st_size == 0
                ):

                    st.error(
                        "Video merging failed."
                    )

                    with st.expander(
                        "Show processing details"
                    ):

                        st.code(
                            result.stderr[-10000:]
                        )

                    return

                # ------------------------------------------------
                # PERSIST OUTPUT
                # ------------------------------------------------

                user_merged_dir = get_user_merged_dir(
                    st.session_state.user_id
                )

                output_filename = safe_output_filename()

                persistent_output = (
                    user_merged_dir
                    / output_filename
                )

                shutil.copy2(
                    temp_output,
                    persistent_output,
                )

                if (
                    not persistent_output.exists()
                    or
                    persistent_output.stat().st_size == 0
                ):

                    st.error(
                        "The merged video could not be saved "
                        "to persistent storage."
                    )

                    return

                final_size = (
                    persistent_output.stat().st_size
                )

                # ------------------------------------------------
                # DATABASE RECORD
                # ------------------------------------------------

                record_id = insert_merged_video(
                    user_id=st.session_state.user_id,
                    filename=output_filename,
                    file_path=persistent_output,
                    file_size=final_size,
                    video_count=len(uploaded_files),
                )

                # ------------------------------------------------
                # SESSION STATE
                # ------------------------------------------------

                st.session_state.merged_video = str(
                    persistent_output
                )

                st.session_state.merged_filename = (
                    output_filename
                )

                st.session_state.merged_record_id = (
                    record_id
                )

                st.session_state.merge_complete = True

                st.session_state.merged_count = (
                    len(uploaded_files)
                )

                st.session_state.merged_size = (
                    final_size
                )

                progress.progress(100)

                status_text.markdown(
                    """
                    <div style="
                        color:#4ade80;
                        font-size:12px;
                        font-weight:600;
                    ">
                        ✓ Merge completed successfully
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                time.sleep(0.4)

                st.rerun()

            except sqlite3.Error as error:

                st.error(
                    "The video was processed, but its database "
                    "record could not be saved."
                )

                with st.expander(
                    "Show technical details"
                ):

                    st.code(
                        str(error)
                    )

            except FileNotFoundError:

                st.error(
                    "Video processing engine could not be found."
                )

            except PermissionError:

                st.error(
                    "The application does not have permission "
                    "to access the required file."
                )

            except OSError as error:

                st.error(
                    "A file-system error occurred while processing "
                    "your videos."
                )

                with st.expander(
                    "Show technical details"
                ):

                    st.code(
                        str(error)
                    )

            except Exception as error:

                st.error(
                    "Something went wrong while processing your videos."
                )

                with st.expander(
                    "Show technical details"
                ):

                    st.code(
                        str(error)
                    )

            finally:

                if temp_dir:

                    cleanup_directory(
                        temp_dir
                    )

    # --------------------------------------------------------
    # FOOTER
    # --------------------------------------------------------

    render_html(
        """
        <div class="app-footer">

            <div>
                VideoMerge Pro
            </div>

            <div>
                Combine moments. Create memories. ♥
            </div>

        </div>
        """
    )


# ============================================================
# MAIN PAGE ROUTER
# ============================================================

current_page = st.session_state.current_page

if current_page == "merge":

    render_merge_page()

elif current_page == "recent":

    render_recent_page()

elif current_page == "favorites":

    render_favorites_page()

elif current_page == "help":

    render_help_page()

elif current_page == "settings":

    render_settings_page()

else:

    st.session_state.current_page = "merge"
    st.rerun()