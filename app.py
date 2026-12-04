"""
AgriScan AI — Real-Time AI Crop Disease Detection Web Application.

Run locally:
    streamlit run app.py
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

import config
from src.model_utils import ModelNotFoundError
from src.predict import CropDiseasePredictor
from utils.database import (
    clear_prediction_history,
    get_prediction_history,
    init_db,
    insert_prediction,
)
from utils.disease_info import DISEASE_DATABASE

# ---------------------------------------------------------------------------
# Page Configuration & Modern SaaS Agritech Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AgriScan AI | Smart Crop Disease Detection",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

SAAS_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Main light canvas */
    .stApp {
        background-color: #f3f6f4;
        color: #0f172a;
    }

    /* Keep Streamlit top header subtle and hide Deploy/footer clutter */
    header[data-testid="stHeader"] {
        background: transparent !important;
        height: 2.6rem;
    }
    [data-testid="stAppDeployButton"],
    footer {
        display: none !important;
    }

    /* Reduce extra top padding */
    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 2rem !important;
        max-width: 1320px;
    }

    /* Dark Navy Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #111827 !important;
        border-right: 1px solid #1f2937;
    }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] div {
        color: #e2e8f0;
    }

    /* Sidebar Radio Navigation styled as SaaS Menu Pills */
    section[data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 0.35rem;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        background-color: transparent;
        border-radius: 10px;
        padding: 0.6rem 0.85rem !important;
        margin: 0 !important;
        width: 100%;
        cursor: pointer;
        transition: background-color 0.15s ease;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background-color: #1f2937;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child {
        display: none !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label p {
        color: #cbd5e1 !important;
        font-weight: 500 !important;
        font-size: 0.95rem !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background: linear-gradient(90deg, #16a34a 0%, #10b981 100%) !important;
        box-shadow: 0 4px 14px rgba(22, 163, 74, 0.35);
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
        color: #ffffff !important;
        font-weight: 600 !important;
    }

    /* Sidebar Brand & Bottom Promo Card */
    .sb-brand {
        display: flex;
        align-items: center;
        gap: 0.7rem;
        padding: 0.2rem 0 0.8rem 0;
    }
    .sb-logo {
        width: 38px;
        height: 38px;
        border-radius: 10px;
        background: linear-gradient(135deg, #22c55e, #059669);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.25rem;
        flex-shrink: 0;
    }
    .sb-title {
        font-size: 1.08rem;
        font-weight: 700;
        color: #ffffff !important;
        margin: 0;
        line-height: 1.2;
    }
    .sb-sub {
        font-size: 0.74rem;
        color: #94a3b8 !important;
        margin: 0;
    }
    .sb-assistant-card {
        background: linear-gradient(145deg, #064e3b 0%, #065f46 100%);
        border: 1px solid #047857;
        border-radius: 12px;
        padding: 0.95rem 1rem;
        margin-top: 1.2rem;
    }
    .sb-assistant-title {
        font-size: 0.88rem;
        font-weight: 700;
        color: #6ee7b7 !important;
        margin-bottom: 0.25rem;
    }
    .sb-assistant-copy {
        font-size: 0.77rem;
        color: #d1fae5 !important;
        line-height: 1.45;
        margin: 0;
    }

    /* Top SaaS Header Bar inside Main View */
    .topbar {
        background-color: #111827;
        border-radius: 14px;
        padding: 0.7rem 1.2rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 1.4rem;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.12);
    }
    .topbar-left {
        display: flex;
        align-items: center;
        gap: 0.7rem;
    }
    .topbar-pill {
        background-color: #064e3b;
        color: #6ee7b7 !important;
        border: 1px solid #047857;
        border-radius: 999px;
        padding: 0.22rem 0.75rem;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .topbar-right {
        display: flex;
        align-items: center;
        gap: 0.65rem;
    }
    .topbar-badge {
        background-color: #1f2937;
        color: #e2e8f0 !important;
        border: 1px solid #374151;
        border-radius: 8px;
        padding: 0.28rem 0.7rem;
        font-size: 0.78rem;
        font-weight: 500;
    }
    .topbar-cta {
        background-color: #16a34a;
        color: #ffffff !important;
        border-radius: 8px;
        padding: 0.28rem 0.8rem;
        font-size: 0.78rem;
        font-weight: 600;
    }

    /* Centered Page Title */
    .page-hero-title {
        text-align: center;
        font-size: 2rem;
        font-weight: 800;
        color: #15803d !important;
        margin-bottom: 0.35rem;
        letter-spacing: -0.02em;
    }
    .page-hero-subtitle {
        text-align: center;
        font-size: 0.98rem;
        color: #475569 !important;
        max-width: 640px;
        margin: 0 auto 1.6rem auto;
        line-height: 1.5;
    }

    /* Light Surface Cards & Mint Dropzone */
    .mint-dropzone {
        background-color: #dce7e0;
        border: 2px dashed #86a896;
        border-radius: 16px;
        padding: 1.25rem;
        text-align: center;
        margin-bottom: 0.85rem;
    }
    .mint-dropzone-empty {
        background-color: #e4ede7;
        border: 2px dashed #7da18e;
        border-radius: 16px;
        padding: 3.1rem 1.5rem;
        text-align: center;
        margin-bottom: 0.85rem;
    }
    .mint-dropzone-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #14532d !important;
        margin-bottom: 0.25rem;
    }
    .mint-dropzone-sub {
        font-size: 0.86rem;
        color: #475569 !important;
        margin: 0;
    }

    .light-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 1.2rem 1.35rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    }

    /* Dark Slate Result Panel (Right side of scanner) */
    .dark-result-card {
        background-color: #131c2e;
        border: 1px solid #24324a;
        border-radius: 16px;
        padding: 1.45rem 1.55rem;
        color: #f8fafc !important;
        box-shadow: 0 12px 28px rgba(15, 23, 42, 0.16);
        margin-bottom: 0.9rem;
    }
    .dark-result-card h2,
    .dark-result-card h3,
    .dark-result-card h4,
    .dark-result-card p,
    .dark-result-card span,
    .dark-result-card div {
        color: #f8fafc;
    }
    .dark-sub {
        color: #94a3b8 !important;
        font-size: 0.86rem;
    }
    .dark-inner-box {
        background-color: #1c283d;
        border: 1px solid #2a3a54;
        border-radius: 12px;
        padding: 1rem 1.15rem;
        margin-top: 0.9rem;
    }
    .dark-step-row {
        background-color: #192436;
        border: 1px solid #26354d;
        border-radius: 10px;
        padding: 0.72rem 0.9rem;
        margin-bottom: 0.55rem;
        display: flex;
        align-items: flex-start;
        gap: 0.7rem;
    }
    .dark-step-num {
        width: 24px;
        height: 24px;
        border-radius: 999px;
        background-color: #16a34a;
        color: #ffffff !important;
        font-size: 0.78rem;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        margin-top: 1px;
    }
    .dark-step-text {
        color: #e2e8f0 !important;
        font-size: 0.9rem;
        line-height: 1.45;
    }
    .badge-healthy {
        display: inline-block;
        background-color: #064e3b;
        color: #6ee7b7 !important;
        border: 1px solid #047857;
        border-radius: 999px;
        padding: 0.22rem 0.7rem;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .badge-moderate {
        display: inline-block;
        background-color: #78350f;
        color: #fde68a !important;
        border: 1px solid #b45309;
        border-radius: 999px;
        padding: 0.22rem 0.7rem;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .conf-track {
        width: 100%;
        height: 8px;
        background-color: #273449;
        border-radius: 999px;
        overflow: hidden;
        margin-top: 0.35rem;
    }
    .conf-fill {
        height: 100%;
        background: linear-gradient(90deg, #22c55e, #10b981);
        border-radius: 999px;
    }

    /* Native widget contrast guards on light main canvas */
    .main h1, .main h2, .main h3, .main h4 {
        color: #0f172a;
    }
    [data-testid="stExpander"] {
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 12px !important;
    }
    [data-testid="stExpander"] summary p {
        color: #0f172a !important;
        font-weight: 600 !important;
    }
    [data-testid="stTextInput"] input {
        background-color: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #cbd5e1 !important;
    }
    [data-testid="stFileUploader"] section {
        background-color: #ffffff !important;
        border: 1px dashed #64748b !important;
        border-radius: 12px !important;
    }

    /* Purple/Indigo secondary action button styling on scanner */
    div.analyze-btn button {
        background: linear-gradient(90deg, #7c3aed 0%, #6d28d9 100%) !important;
        color: #ffffff !important;
        border: none !important;
        font-weight: 600 !important;
    }
    div.analyze-btn button:hover {
        background: linear-gradient(90deg, #6d28d9 0%, #5b21b6 100%) !important;
    }
</style>
"""
st.markdown(SAAS_CSS, unsafe_allow_html=True)

PAGES = [
    "🏠 Home",
    "🔬 Crop Disease",
    "🌱 Care Guide",
    "🕒 Scan History",
]


@st.cache_resource
def get_predictor() -> CropDiseasePredictor:
    """Load and cache the trained screening engine across sessions."""
    predictor = CropDiseasePredictor()
    predictor.load()
    return predictor


def _navigate_to(page_name: str) -> None:
    st.session_state["nav_radio"] = page_name


def _is_scanner_ready() -> bool:
    return config.BEST_MODEL_PATH.exists() and config.CLASS_INDICES_PATH.exists()


def _render_topbar() -> None:
    ready = _is_scanner_ready()
    status_text = "🟢 AI Engine Online" if ready else "🟡 Setup Needed"
    st.markdown(
        f"""
        <div class="topbar">
            <div class="topbar-left">
                <span style="color:#ffffff; font-weight:700; font-size:0.95rem;">🌿 AgriScan AI</span>
                <span class="topbar-pill">✨ AI-Powered Screening</span>
            </div>
            <div class="topbar-right">
                <span class="topbar-badge">{status_text}</span>
                <span class="topbar-badge">🍅 Tomato • 10 Classes</span>
                <span class="topbar-cta">Real-Time Scanner</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# 1. Home Page
# ---------------------------------------------------------------------------
def render_home_page() -> None:
    _render_topbar()

    try:
        init_db()
        history = get_prediction_history(limit=200)
    except RuntimeError:
        history = []

    total_scans = len(history)
    healthy_scans = sum(1 for h in history if h.get("raw_label") == "Tomato___healthy")
    flagged_scans = total_scans - healthy_scans

    st.markdown(
        '<div class="page-hero-title">🌿 Smart Crop Health Companion</div>'
        '<p class="page-hero-subtitle">Instant tomato leaf disease screening from your camera or photo library, '
        'paired with clear symptoms and safe preventive care steps.</p>',
        unsafe_allow_html=True,
    )

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    kpis = [
        ("Scanner Status", "🟢 Online" if _is_scanner_ready() else "🟡 Offline"),
        ("Supported Crop", "🍅 Tomato (10 Classes)"),
        ("Leaf Scans Done", str(total_scans)),
        ("Issues Flagged", str(flagged_scans)),
    ]
    for col, (label, val) in zip((k1, k2, k3, k4), kpis):
        with col:
            st.markdown(
                f"""
                <div class="light-card" style="padding:1rem 1.15rem;">
                    <div style="font-size:0.75rem; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.04em;">{label}</div>
                    <div style="font-size:1.35rem; font-weight:800; color:#0f172a; margin-top:0.2rem;">{val}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("")
    c_left, c_right = st.columns([1.2, 1.0], gap="large")

    with c_left:
        st.markdown(
            """
            <div class="dark-result-card">
                <div class="badge-healthy" style="margin-bottom:0.6rem;">INSTANT LEAF SCREENING</div>
                <h3 style="margin:0 0 0.4rem 0; color:#ffffff;">Catch Leaf Diseases Early</h3>
                <p class="dark-sub" style="margin-bottom:0.9rem;">
                    Point your camera at a tomato leaf or upload a clear photo. You get top-3 predictions,
                    real confidence scores, visible symptoms, and practical prevention steps in seconds.
                </p>
                <div class="dark-step-row">
                    <span class="dark-step-num">1</span>
                    <span class="dark-step-text"><strong>Capture or Upload:</strong> Works with JPG, PNG, BMP, WEBP, or live webcam.</span>
                </div>
                <div class="dark-step-row">
                    <span class="dark-step-num">2</span>
                    <span class="dark-step-text"><strong>Real-Time AI Screening:</strong> Checks against 10 tomato health conditions.</span>
                </div>
                <div class="dark-step-row" style="margin-bottom:0;">
                    <span class="dark-step-num">3</span>
                    <span class="dark-step-text"><strong>Care & Log:</strong> View preventive practices and save results automatically.</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c_right:
        st.markdown(
            """
            <div class="light-card" style="margin-bottom:0.9rem;">
                <h4 style="margin:0 0 0.5rem 0; color:#14532d;">Quick Actions</h4>
                <p style="color:#475569; font-size:0.92rem; margin-bottom:0;">
                    Launch the Crop Disease scanner to analyze a leaf right now, or browse the Care Guide
                    for symptoms and preventive field practices.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "📷 Launch Crop Disease Scanner",
            type="primary",
            use_container_width=True,
            on_click=_navigate_to,
            args=("🔬 Crop Disease",),
        )
        st.button(
            "🌱 Browse Crop Care Guide",
            use_container_width=True,
            on_click=_navigate_to,
            args=("🌱 Care Guide",),
        )
        st.button(
            "🕒 View Scan History",
            use_container_width=True,
            on_click=_navigate_to,
            args=("🕒 Scan History",),
        )


# ---------------------------------------------------------------------------
# 2. Crop Disease Scanner (Matches Reference Split Layout)
# ---------------------------------------------------------------------------
def _run_and_store_scan(image_source: Any, filename: str) -> dict[str, Any] | None:
    try:
        if hasattr(image_source, "seek"):
            image_source.seek(0)
        predictor = get_predictor()
        result = predictor.predict(image_source)
        try:
            insert_prediction(
                image_filename=filename,
                crop_name=result["crop"],
                predicted_disease=result["predicted_disease"],
                raw_label=result["raw_label"],
                confidence_score=result["confidence"],
            )
        except RuntimeError:
            pass
        return result
    except ModelNotFoundError:
        st.error("The screening engine is currently offline because the trained model was not found.")
        return None
    except ValueError as exc:
        st.error(f"Could not read this image: {exc}")
        return None
    except Exception as exc:
        st.error(f"Unexpected error during analysis: {exc}")
        return None


def _render_result_panel(result: dict[str, Any]) -> None:
    info = result["disease_info"]
    is_healthy = bool(info.get("is_healthy", False))
    conf_pct = result["confidence"] * 100.0

    icon = "✅" if is_healthy else "⚠️"
    if is_healthy:
        status_badge = '<span class="badge-healthy">Healthy Foliage</span>'
    elif result["is_low_confidence"]:
        status_badge = '<span class="badge-moderate">Verify Carefully</span>'
    else:
        status_badge = '<span class="badge-moderate">Attention Advised</span>'

    st.markdown(
        f"""
        <div class="dark-result-card">
            <div style="display:flex; align-items:center; justify-content:space-between; gap:0.8rem;">
                <div>
                    <div style="font-size:1.35rem; font-weight:700; color:#ffffff;">{icon} {result['predicted_disease']}</div>
                    <div class="dark-sub">AI Analysis Complete • Crop: {result['crop']}</div>
                </div>
                <div>{status_badge}</div>
            </div>
            <div style="margin-top:1rem;">
                <div style="display:flex; justify-content:space-between; font-size:0.86rem;">
                    <span style="color:#cbd5e1;">Model Confidence</span>
                    <span style="color:#4ade80; font-weight:700;">{conf_pct:.1f}%</span>
                </div>
                <div class="conf-track">
                    <div class="conf-fill" style="width:{min(max(conf_pct, 2.0), 100.0):.1f}%;"></div>
                </div>
            </div>
            <div class="dark-inner-box">
                <div style="font-size:0.82rem; font-weight:700; color:#93c5fd; margin-bottom:0.35rem;">ℹ️ Description & Likely Cause</div>
                <div style="font-size:0.88rem; color:#e2e8f0; line-height:1.5; margin-bottom:0.4rem;">{info.get('description', '')}</div>
                <div style="font-size:0.82rem; color:#94a3b8;"><strong>Cause:</strong> {info.get('pathogen_or_cause', 'N/A')}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if result["is_low_confidence"]:
        st.warning(
            f"Low certainty ({conf_pct:.1f}%). Try retaking the photo in bright daylight with one leaf centered."
        )

    tab_prev, tab_sym, tab_next, tab_top3 = st.tabs(
        ["🛡️ Prevention", "🔍 Symptoms", "📋 Next Steps", "📊 Top 3 Matches"]
    )

    def _render_dark_steps(items: list[str]) -> None:
        rows_html = "".join(
            f'<div class="dark-step-row"><span class="dark-step-num">{idx}</span>'
            f'<span class="dark-step-text">{text}</span></div>'
            for idx, text in enumerate(items, start=1)
        )
        st.markdown(
            f'<div class="dark-result-card" style="padding:1rem 1.1rem;">{rows_html}</div>',
            unsafe_allow_html=True,
        )

    with tab_prev:
        _render_dark_steps(info.get("preventive_measures", []))
    with tab_sym:
        _render_dark_steps(info.get("symptoms", []))
    with tab_next:
        _render_dark_steps(info.get("management_recommendations", []))
        st.info(
            "Preliminary screening only — please confirm diagnosis with a local agricultural expert "
            "before applying any chemical treatments."
        )
    with tab_top3:
        top_items = [
            f"<strong>{item['display_name']}</strong> — {item['confidence'] * 100:.1f}% confidence"
            for item in result["top_predictions"]
        ]
        _render_dark_steps(top_items)


def _render_placeholder_result_panel() -> None:
    st.markdown(
        """
        <div class="dark-result-card">
            <div class="badge-healthy" style="margin-bottom:0.7rem;">READY FOR ANALYSIS</div>
            <h3 style="margin:0 0 0.35rem 0; color:#ffffff;">AI Diagnosis Panel</h3>
            <p class="dark-sub" style="margin-bottom:1rem;">
                Upload or capture a tomato leaf photo on the left to view live screening results here.
            </p>
            <div class="dark-step-row">
                <span class="dark-step-num">1</span>
                <span class="dark-step-text"><strong>Instant Identification:</strong> Matches against 10 healthy & diseased tomato classes.</span>
            </div>
            <div class="dark-step-row">
                <span class="dark-step-num">2</span>
                <span class="dark-step-text"><strong>Real Confidence Score:</strong> Displays model certainty and top-3 possibilities.</span>
            </div>
            <div class="dark-step-row" style="margin-bottom:0;">
                <span class="dark-step-num">3</span>
                <span class="dark-step-text"><strong>Actionable Care Guide:</strong> Symptoms, preventive measures, and expert advice.</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_scanner_page() -> None:
    _render_topbar()
    st.markdown(
        '<div class="page-hero-title">📷 AI Crop Disease Detection</div>'
        '<p class="page-hero-subtitle">Upload a photo of your leaf or capture live for instant AI-powered '
        'disease identification with personalized care recommendations</p>',
        unsafe_allow_html=True,
    )

    if not _is_scanner_ready():
        st.error("The leaf scanner model is not available yet.")
        return

    left_col, right_col = st.columns([1.0, 1.15], gap="large")

    with left_col:
        input_mode = st.radio(
            "Input Method",
            options=["📁 Upload Photo", "📷 Live Camera"],
            horizontal=True,
            label_visibility="collapsed",
        )
        auto_scan = st.toggle("Auto-analyze immediately when photo is selected", value=True)

        active_file = None
        active_key = None

        if input_mode == "📁 Upload Photo":
            uploaded = st.file_uploader(
                "Choose a tomato leaf image",
                type=[ext.lstrip(".") for ext in config.VALID_IMAGE_EXTENSIONS],
                label_visibility="collapsed",
            )
            if uploaded is not None:
                active_file = uploaded
                active_key = f"upload:{uploaded.name}:{uploaded.size}"
        else:
            captured = st.camera_input("Take a leaf photo", label_visibility="collapsed")
            if captured is not None:
                active_file = captured
                active_key = f"camera:{captured.name}:{captured.size}"

        if active_file is not None:
            st.markdown('<div class="mint-dropzone">', unsafe_allow_html=True)
            st.image(active_file, use_container_width=True)
            st.markdown(
                f'<p class="mint-dropzone-sub" style="margin-top:0.5rem;">Loaded: <strong>{active_file.name}</strong> '
                f'({active_file.size / 1024:.1f} KB)</p></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class="mint-dropzone-empty">
                    <div class="mint-dropzone-title">🌿 No Leaf Photo Selected Yet</div>
                    <p class="mint-dropzone-sub">Drag & drop a JPG/PNG leaf image above or switch to Live Camera.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown('<div class="analyze-btn">', unsafe_allow_html=True)
        analyze_clicked = st.button("⚡ Analyze with AI", use_container_width=True, disabled=(active_file is None))
        st.markdown("</div>", unsafe_allow_html=True)

        with st.expander("💡 Photography Tips for Best Results"):
            st.markdown(
                "- Center a single tomato leaf in the frame.\n"
                "- Use bright natural daylight without harsh shadows.\n"
                "- Hold the camera steady so spots and edges stay sharp."
            )

    with right_col:
        if active_file is not None:
            already_scanned_key = st.session_state.get("last_scanned_key")
            should_run = analyze_clicked or (auto_scan and already_scanned_key != active_key)
            if should_run:
                with st.spinner("Analyzing leaf image with AI..."):
                    scan_result = _run_and_store_scan(active_file, active_file.name)
                if scan_result is not None:
                    st.session_state["last_scanned_key"] = active_key
                    st.session_state["last_scan_result"] = scan_result

            if st.session_state.get("last_scanned_key") == active_key and st.session_state.get("last_scan_result"):
                _render_result_panel(st.session_state["last_scan_result"])
            else:
                _render_placeholder_result_panel()
        else:
            _render_placeholder_result_panel()


# ---------------------------------------------------------------------------
# 3. Care Guide Page
# ---------------------------------------------------------------------------
def render_care_guide_page() -> None:
    _render_topbar()
    st.markdown(
        '<div class="page-hero-title">🌱 Tomato Crop Care Guide</div>'
        '<p class="page-hero-subtitle">Search visible leaf symptoms, causes, and safe preventive practices.</p>',
        unsafe_allow_html=True,
    )

    search_query = st.text_input(
        "Search disease, symptom, or cause",
        placeholder="e.g., blight, curl, spots, mites, mold...",
    ).strip().lower()

    matched = []
    for raw_label, info in DISEASE_DATABASE.items():
        haystack = " ".join(
            [
                info.get("display_name", ""),
                info.get("pathogen_or_cause", ""),
                info.get("description", ""),
                " ".join(info.get("symptoms", [])),
            ]
        ).lower()
        if not search_query or search_query in haystack:
            matched.append((raw_label, info))

    if not matched:
        st.info("No matching conditions found. Try another search term.")
        return

    for _, info in matched:
        badge = "✅ Healthy" if info["is_healthy"] else "⚠️ Disease / Pest"
        with st.expander(f"{info['display_name']}  •  {badge}", expanded=bool(search_query)):
            st.write(f"**Cause:** {info['pathogen_or_cause']}")
            st.write(info["description"])
            c1, c2 = st.columns(2, gap="large")
            with c1:
                st.markdown("**Common Symptoms**")
                for s in info["symptoms"]:
                    st.markdown(f"- {s}")
            with c2:
                st.markdown("**Preventive Practices**")
                for p in info["preventive_measures"]:
                    st.markdown(f"- {p}")
            st.caption(info["expert_note"])


# ---------------------------------------------------------------------------
# 4. Scan History Page
# ---------------------------------------------------------------------------
def render_history_page() -> None:
    _render_topbar()
    st.markdown(
        '<div class="page-hero-title">🕒 Leaf Scan History</div>'
        '<p class="page-hero-subtitle">Review your previous leaf scans and download CSV summaries anytime.</p>',
        unsafe_allow_html=True,
    )

    try:
        init_db()
        records = get_prediction_history(limit=250)
    except RuntimeError as exc:
        st.error(f"Could not load scan history: {exc}")
        return

    if not records:
        st.info("No scans recorded yet. Go to Crop Disease to analyze your first leaf photo.")
        return

    df = pd.DataFrame(records)
    df["Confidence (%)"] = (df["confidence_score"] * 100.0).round(1)

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Scans", len(df))
    c2.metric("Average Confidence", f"{df['Confidence (%)'].mean():.1f}%")
    c3.metric("Most Common Result", df["predicted_disease"].mode().iloc[0])

    filter_text = st.text_input("Filter by photo name or disease", "").strip().lower()
    display_df = df[
        ["id", "image_filename", "crop_name", "predicted_disease", "Confidence (%)", "predicted_at"]
    ].rename(
        columns={
            "id": "Scan #",
            "image_filename": "Photo",
            "crop_name": "Crop",
            "predicted_disease": "Result",
            "predicted_at": "Date & Time",
        }
    )

    if filter_text:
        mask = (
            display_df["Photo"].str.lower().str.contains(filter_text, na=False)
            | display_df["Result"].str.lower().str.contains(filter_text, na=False)
        )
        display_df = display_df[mask]

    st.dataframe(display_df, use_container_width=True, hide_index=True)

    b1, b2 = st.columns(2)
    with b1:
        st.download_button(
            "⬇️ Export CSV Report",
            data=display_df.to_csv(index=False).encode("utf-8"),
            file_name="agriscan_leaf_history.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with b2:
        if st.button("🗑️ Clear History", use_container_width=True):
            clear_prediction_history()
            st.success("Scan history cleared.")
            st.rerun()


# ---------------------------------------------------------------------------
# Sidebar & App Router
# ---------------------------------------------------------------------------
def main() -> None:
    if "nav_radio" not in st.session_state:
        st.session_state["nav_radio"] = "🔬 Crop Disease"

    with st.sidebar:
        st.markdown(
            """
            <div class="sb-brand">
                <div class="sb-logo">🌿</div>
                <div>
                    <p class="sb-title">AgriScan AI</p>
                    <p class="sb-sub">Smart Agriculture Companion</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Menu",
            options=PAGES,
            key="nav_radio",
            label_visibility="collapsed",
        )

        st.markdown(
            """
            <div class="sb-assistant-card">
                <div class="sb-assistant-title">⚡ Live Field Assistant</div>
                <p class="sb-assistant-copy">
                    Instant AI leaf screening for 10 tomato conditions. Confirm major treatments with a local agronomist.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if selected_page == "🏠 Home":
        render_home_page()
    elif selected_page == "🔬 Crop Disease":
        render_scanner_page()
    elif selected_page == "🌱 Care Guide":
        render_care_guide_page()
    elif selected_page == "🕒 Scan History":
        render_history_page()


if __name__ == "__main__":
    main()
