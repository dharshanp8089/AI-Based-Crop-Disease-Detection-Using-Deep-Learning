"""
AgriScan AI — Smart Crop Diagnosis & Indian Agricultural Management Advisor.

Run locally:
    streamlit run app.py
"""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import streamlit as st

import config
from src.model_downloader import ModelDownloadError, has_remote_model_source
from src.model_utils import ModelNotFoundError
from src.predict import CropDiseasePredictor
from utils.auth_ui import render_auth_gate
from utils.crop_registry import get_crop_entry, get_trained_crops
from utils.database import (
    clear_prediction_history,
    clear_prediction_history_supabase,
    delete_prediction,
    delete_prediction_supabase,
    fetch_prediction_history,
    save_prediction_record,
)
from utils.disease_info import DISEASE_DATABASE
from utils.location import (
    get_all_states_and_uts,
    get_districts_for_state,
    load_user_location_profile,
    save_user_location_profile,
)
from utils.recommendations import (
    get_complete_advisory,
    get_supported_crop_coverage,
)
from utils.report_generator import (
    generate_diagnosis_markdown,
    generate_diagnosis_pdf,
)
from utils.supabase_client import (
    SupabaseConfigError,
    SupabaseOperationError,
    get_supabase_credentials,
    sign_out,
)
from utils.translations import get_text
from utils.ui_components import (
    get_svg_icon,
    inject_theme_css,
    render_crop_card,
    render_dashboard_hero,
    render_empty_state,
    render_page_header,
    render_stat_card,
    render_step_rows,
    render_topbar,
)

# ---------------------------------------------------------------------------
# Page Configuration & Unified SaaS Theme
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AgriScan AI | Smart Crop Diagnosis. Healthier Harvests.",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme_css()

PAGES = [
    "🏠 Home",
    "🔬 Crop Disease Scanner",
    "🌱 Multi-Crop Care Guide",
    "🕒 Scan History",
    "👤 Profile",
]


# ---------------------------------------------------------------------------
# Session, Auth, & Model Caching Helpers
# ---------------------------------------------------------------------------
@st.cache_resource(max_entries=1)
def get_predictor(crop_name: str = "Tomato") -> CropDiseasePredictor:
    """Load and cache the trained screening engine for an active registered crop."""
    entry = get_crop_entry(crop_name)
    if entry and entry.get("is_active_for_inference"):
        model_path = config.BASE_DIR / entry["model_path"]
        indices_path = config.BASE_DIR / entry["class_indices_path"]
        predictor = CropDiseasePredictor(
            model_path=model_path,
            class_indices_path=indices_path,
            crop_name=crop_name,
        )
    else:
        predictor = CropDiseasePredictor(crop_name=crop_name)
    predictor.load()
    return predictor


def _get_auth_session() -> tuple[str | None, str | None, str | None]:
    """Return active Supabase user_id, access_token, and email from session state."""
    user = st.session_state.get("sb_user")
    if isinstance(user, dict) and user.get("user_id") and user.get("access_token"):
        return user["user_id"], user["access_token"], user.get("email")
    return None, None, None


def _is_authenticated() -> bool:
    uid, token, _ = _get_auth_session()
    return bool(uid and token)


def _get_active_location_and_lang() -> tuple[str, str, str]:
    loc = st.session_state.get("user_location", {})
    state = loc.get("state") or "Tamil Nadu"
    district = loc.get("district") or "Coimbatore"
    lang = st.session_state.get("pref_lang", loc.get("preferred_language", "en"))
    return state, district, ("ta" if lang == "ta" else "en")


def _get_user_display_name() -> str:
    user = st.session_state.get("sb_user") or {}
    full_name = str(user.get("full_name", "")).strip()
    if full_name:
        return full_name
    email = str(user.get("email", "")).strip()
    return email.split("@")[0] if "@" in email else (email or "Grower")


def _is_scanner_ready() -> bool:
    if config.BEST_MODEL_PATH.exists() and config.CLASS_INDICES_PATH.exists():
        return True
    for crop_name in get_trained_crops() or ["Tomato"]:
        entry = get_crop_entry(crop_name)
        if not entry:
            continue
        indices_path = config.BASE_DIR / entry["class_indices_path"]
        model_path = config.BASE_DIR / entry["model_path"]
        if indices_path.exists() and (model_path.exists() or has_remote_model_source(crop_name)):
            return True
    return False


def _total_verified_classes() -> int:
    total = 0
    for crop_name in get_trained_crops():
        entry = get_crop_entry(crop_name) or {}
        total += len(entry.get("supported_disease_classes", []))
    return total


def _navigate_to(page: str) -> None:
    st.session_state["nav_radio"] = page


def _select_crop_and_navigate(crop_name: str, page: str = "🔬 Crop Disease Scanner") -> None:
    st.session_state["scanner_crop_select"] = crop_name
    st.session_state["nav_radio"] = page


def _set_selected_crop(crop_name: str) -> None:
    st.session_state["scanner_crop_select"] = crop_name


def _render_app_topbar() -> None:
    state, district, _ = _get_active_location_and_lang()
    render_topbar(
        is_ready=_is_scanner_ready(),
        district=district,
        state=state,
        active_crop_count=len(get_trained_crops()),
        user_label=_get_user_display_name(),
    )


# ---------------------------------------------------------------------------
# 1. Authenticated Dashboard (Home)
# ---------------------------------------------------------------------------
def render_home_page() -> None:
    _render_app_topbar()

    user_id, access_token, user_email = _get_auth_session()
    _, history, _ = fetch_prediction_history(
        limit=200,
        user_id=user_id,
        access_token=access_token,
    )

    total_scans = len(history)
    healthy_scans = sum(
        1
        for h in history
        if "healthy" in str(h.get("raw_label", "")).lower()
        or "healthy" in str(h.get("predicted_disease", "")).lower()
    )
    flagged_scans = total_scans - healthy_scans

    active_crops = get_trained_crops()
    total_classes = _total_verified_classes()
    display_name = _get_user_display_name()

    render_dashboard_hero(
        display_name=display_name,
        active_crop_count=len(active_crops),
        total_classes=total_classes,
    )

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_stat_card("Supported Crops", str(len(active_crops)), "Active MobileNetV2 models", icon="layers")
    with k2:
        render_stat_card("Verified Classes", str(total_classes), "Across 5 crop models", icon="shield")
    with k3:
        render_stat_card("Your Total Scans", str(total_scans), f"{user_email or 'Signed In'}", icon="scan")
    with k4:
        render_stat_card("Issues Flagged", str(flagged_scans), f"Healthy checks: {healthy_scans}", icon="alert")

    st.markdown("")

    st.markdown("#### Supported Crops")
    crop_cols = st.columns(len(active_crops) or 5, gap="medium")
    for col, crop_name in zip(crop_cols, active_crops):
        entry = get_crop_entry(crop_name) or {}
        class_cnt = len(entry.get("supported_disease_classes", []))
        with col:
            render_crop_card(crop_name=crop_name, class_count=class_cnt)
            st.button(
                f"Scan {crop_name}",
                key=f"home_scan_btn_{crop_name}",
                use_container_width=True,
                on_click=_select_crop_and_navigate,
                args=(crop_name, "🔬 Crop Disease Scanner"),
            )

    st.markdown("")
    left_col, right_col = st.columns([1.2, 1.0], gap="large")

    with left_col:
        st.markdown("#### Recent Scans")
        if not history:
            render_empty_state(
                "📷",
                "No scans recorded yet",
                "Run your first leaf scan to see recent predictions and downloadable diagnosis reports here.",
            )
        else:
            recent_rows = [
                {
                    "Crop": r.get("crop_name", ""),
                    "Photo": r.get("image_filename", ""),
                    "Result": r.get("predicted_disease", ""),
                    "Confidence": f"{float(r.get('confidence_score', 0.0)) * 100:.1f}%",
                    "Date": str(r.get("predicted_at", ""))[:16],
                }
                for r in history[:5]
            ]
            st.dataframe(pd.DataFrame(recent_rows), use_container_width=True, hide_index=True)
            st.button(
                "🕒 Open Full Scan History",
                key="home_open_history_btn",
                on_click=_navigate_to,
                args=("🕒 Scan History",),
            )

    with right_col:
        st.markdown(
            """
            <div class="agri-card">
                <div style="font-size:0.78rem; font-weight:700; color:#14532D; text-transform:uppercase;">
                    ⚡ Quick Start & IPM Guidance
                </div>
                <h4 style="margin:0.3rem 0 0.45rem 0; color:#14532D;">Smart Screening Workflow</h4>
                <p style="font-size:0.88rem; color:#475569; margin-bottom:0.75rem;">
                    Upload a clear single-leaf photograph in natural daylight for AI screening paired with regional
                    TNAU / ICAR IPM advice and statutory CIBRC label verification.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_step_rows(
            [
                "<strong>Select Crop Model:</strong> Pick Tomato, Potato, Chilli, Rice, or Cotton before scanning.",
                "<strong>Sharp Single Leaf:</strong> Avoid harsh flash glare or cluttered soil backgrounds.",
                "<strong>Confirm Before Spraying:</strong> Verify chemical treatments with your local KVK or agronomist.",
            ]
        )
        st.button(
            "⚡ Launch Crop Disease Scanner",
            type="primary",
            key="home_launch_scanner_btn",
            use_container_width=True,
            on_click=_navigate_to,
            args=("🔬 Crop Disease Scanner",),
        )


# ---------------------------------------------------------------------------
# 2. Crop Disease Scanner Page
# ---------------------------------------------------------------------------
def _run_and_store_scan(image_source: Any, filename: str, crop_name: str = "Tomato") -> dict[str, Any] | None:
    try:
        if hasattr(image_source, "seek"):
            image_source.seek(0)
        predictor = get_predictor(crop_name)
        result = predictor.predict(image_source)
        try:
            user_id, access_token, _ = _get_auth_session()
            save_status = save_prediction_record(
                image_filename=filename,
                crop_name=result["crop"],
                predicted_disease=result["predicted_disease"],
                raw_label=result["raw_label"],
                confidence_score=result["confidence"],
                user_id=user_id,
                access_token=access_token,
            )
            if isinstance(save_status, dict) and save_status.get("warning"):
                st.warning(save_status["warning"])
        except Exception:
            pass
        return result
    except ModelDownloadError as exc:
        st.error(f"Could not download or verify the {crop_name} model: {exc}")
        return None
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
    state, district, lang = _get_active_location_and_lang()

    advisory = get_complete_advisory(
        crop=result["crop"],
        disease=result["raw_label"],
        state=state,
        district=district,
        language=lang,
    )
    adv_info = advisory["disease_information"]
    region_ctx = advisory["region_context"]
    cultural = advisory["cultural_management"]
    bio = advisory["biological_management"]
    chem = advisory["chemical_options"]
    prev = advisory["prevention"]
    rec = advisory["recovery"]

    icon = "✅" if is_healthy else "⚠️"
    if is_healthy:
        status_badge = '<span class="badge-healthy">Healthy Foliage</span>'
    elif result["is_low_confidence"]:
        status_badge = '<span class="badge-moderate">Verify Carefully</span>'
    else:
        status_badge = '<span class="badge-moderate">Attention Advised</span>'

    causes_text = html.escape(str(adv_info.get("causes") or info.get("pathogen_or_cause", "N/A")))
    spread_text = html.escape(str(adv_info.get("spread_method") or "N/A"))
    env_text = html.escape(str(adv_info.get("environmental_conditions") or "N/A"))

    st.markdown(
        f"""
        <div class="dark-result-card">
            <div style="display:flex; align-items:center; justify-content:space-between; gap:0.8rem;">
                <div>
                    <div style="font-size:1.32rem; font-weight:800; color:#FFFFFF;">{icon} {html.escape(result['predicted_disease'])}</div>
                    <div class="dark-sub">{html.escape(get_text('plant_identified', lang))}: {html.escape(result['crop'])} • 📍 {html.escape(district)}, {html.escape(state)}</div>
                </div>
                <div>{status_badge}</div>
            </div>
            <div style="margin-top:1rem;">
                <div style="display:flex; justify-content:space-between; font-size:0.86rem;">
                    <span style="color:#DCFCE7;">{html.escape(get_text('confidence_score', lang))}</span>
                    <span style="color:#86EFAC; font-weight:800;">{conf_pct:.1f}%</span>
                </div>
                <div class="conf-track">
                    <div class="conf-fill" style="width:{min(max(conf_pct, 2.0), 100.0):.1f}%;"></div>
                </div>
            </div>
            <div class="dark-inner-box">
                <div style="font-size:0.82rem; font-weight:700; color:#BBF7D0; margin-bottom:0.3rem;">ℹ️ {html.escape(get_text('sec_causes', lang))}</div>
                <div style="font-size:0.88rem; color:#F8FAF7; line-height:1.5; margin-bottom:0.35rem;">{causes_text}</div>
                <div style="font-size:0.79rem; color:#DCFCE7;"><strong>Spread:</strong> {spread_text} | <strong>Conditions:</strong> {env_text}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if result.get("uncertainty_warning"):
        st.warning(result["uncertainty_warning"])
    elif result["is_low_confidence"]:
        st.warning(
            f"Low certainty ({conf_pct:.1f}%). Try retaking the photo in bright daylight with one leaf centered."
        )
    if result.get("disambiguation_warning"):
        st.warning(f"🌾 {result['disambiguation_warning']}")
    if result.get("unsupported_conditions_notice"):
        st.info(f"ℹ️ {result['unsupported_conditions_notice']}")

    st.markdown(
        f"""
        <div class="agri-card" style="padding:0.9rem 1.05rem; border-left:4px solid #22C55E;">
            <div style="font-size:0.76rem; font-weight:700; color:#14532D; text-transform:uppercase;">
                📍 Your Agricultural Region
            </div>
            <div style="font-size:1.0rem; font-weight:700; color:#1E293B; margin-top:0.15rem;">
                {html.escape(region_ctx['district'])}, {html.escape(region_ctx['state'])}
            </div>
            <div style="font-size:0.82rem; color:#334155; margin-top:0.25rem;">
                <strong>Scope:</strong> {html.escape(region_ctx['advisory_level'])} • <strong>Institution:</strong> {html.escape(region_ctx['primary_university'])}
            </div>
            <div style="font-size:0.80rem; color:#475569; margin-top:0.25rem;">
                {html.escape(region_ctx['scope_note'])} {html.escape(region_ctx['kvk_guidance'])}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_sym, tab_ipm, tab_chem, tab_prev_rec, tab_src = st.tabs(
        [
            f"🔍 {get_text('sec_symptoms', lang)}",
            f"🌾 {get_text('sec_cultural', lang)}",
            f"🧪 {get_text('sec_chemical', lang)}",
            f"🛡️ {get_text('sec_prevention', lang)}",
            f"📚 {get_text('sec_sources', lang)}",
        ]
    )

    with tab_sym:
        st.markdown(f"**{get_text('sec_verified_header', lang)} — {get_text('sec_symptoms', lang)}**")
        render_step_rows(adv_info.get("symptoms") or info.get("symptoms", []))
        if adv_info.get("immediate_management"):
            st.markdown(f"**{get_text('sec_immediate', lang)}**")
            render_step_rows(adv_info["immediate_management"])

    with tab_ipm:
        st.markdown(f"**{get_text('sec_verified_header', lang)} — {get_text('sec_cultural', lang)}**")
        ipm_steps = list(cultural.get("cultural_control", [])) + list(cultural.get("mechanical_control", []))
        render_step_rows(ipm_steps)
        st.markdown(f"**{get_text('sec_biological', lang)}**")
        render_step_rows(bio.get("biological_control") or ["No verified biological agent recorded."])

    with tab_chem:
        if chem.get("viral_notice"):
            st.error(get_text("viral_notice", lang))
        if chem.get("chemical_note"):
            st.caption(chem["chemical_note"])

        if chem.get("has_verified_options"):
            st.markdown(f"**{get_text('sec_verified_header', lang)}**")
            for cl in chem["verified_claims"]:
                claim_lines = [
                    f"<strong>{html.escape(cl['formulation'])}</strong> ({html.escape(cl['active_ingredient'])})",
                    f"Target: {html.escape(cl['target_pest_or_disease'])} | Crop: {html.escape(cl['registered_crop'])}",
                    f"Method: {html.escape(cl['approved_application_method'])} | Dose: {html.escape(cl['approved_dose'])} | Dilution: {html.escape(str(cl.get('water_dilution_volume', '-')))}",
                    f"Timing: {html.escape(cl['application_timing'])} | Pre-Harvest Interval (PHI): <strong>{html.escape(str(cl['pre_harvest_interval_days']))}</strong>",
                ] + [f"Safety: {html.escape(p)}" for p in cl.get("safety_precautions", [])]
                render_step_rows(claim_lines)
        elif chem.get("is_healthy"):
            st.success(chem.get("chemical_note") or "Healthy leaf — no chemical treatment needed.")
        elif chem.get("is_non_infectious"):
            st.info(
                chem.get("chemical_note")
                or "Non-infectious / diagnostic condition — fungicides, bactericides, or antibiotics are not recommended."
            )
        else:
            st.markdown(f"**{get_text('sec_unavailable_header', lang)}**")
            st.warning(chem.get("fallback_message") or get_text("unverified_chemical_msg", lang))

    with tab_prev_rec:
        st.markdown(f"**{get_text('sec_prevention', lang)}**")
        render_step_rows(prev.get("prevention") or info.get("preventive_measures", []))
        st.markdown(f"**{get_text('sec_recovery', lang)}**")
        render_step_rows(rec.get("recovery_guidance") or [])
        st.markdown(f"**{get_text('top_predictions', lang)}**")
        top_items = [
            f"<strong>{html.escape(item['display_name'])}</strong> — {item['confidence'] * 100:.1f}% confidence"
            for item in result["top_predictions"]
        ]
        render_step_rows(top_items)

    with tab_src:
        if advisory.get("sources"):
            for src in advisory["sources"]:
                kind = "Historical University / ICAR Extension" if src.get("is_historical_research") else "Current Statutory CIBRC Label"
                pub_dt = src.get("publication_date") or "Not specified on portal"
                st.markdown(
                    f"- **{src.get('source_organization')}** — *{src.get('document_title')}*  \n"
                    f"  Type: `{kind}` | Applicable: `{result['crop']} / {result['predicted_disease']}` | "
                    f"Published: `{pub_dt}` | Last Verified: `{src.get('verification_date')}`  \n"
                    f"  URL: {src.get('source_url')}"
                )
        else:
            st.info("No official source citations verified for this entry.")

    dl1, dl2 = st.columns(2)
    with dl1:
        pdf_bytes = generate_diagnosis_pdf(
            prediction=result,
            advisory=advisory,
            image=result.get("validated_image"),
        )
        st.download_button(
            get_text("download_pdf_btn", lang),
            data=pdf_bytes,
            file_name=f"agriscan_{result['raw_label']}_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with dl2:
        md_text = generate_diagnosis_markdown(prediction=result, advisory=advisory)
        st.download_button(
            get_text("download_md_btn", lang),
            data=md_text.encode("utf-8"),
            file_name=f"agriscan_{result['raw_label']}_report.md",
            mime="text/markdown",
            use_container_width=True,
        )


def _render_placeholder_result_panel() -> None:
    st.markdown(
        """
        <div class="dark-result-card">
            <div style="font-size:1.22rem; font-weight:800; color:#FFFFFF; margin-bottom:0.25rem;">
                🔬 Ready for Leaf Diagnosis
            </div>
            <p class="dark-sub" style="margin-bottom:0.95rem;">
                Select one of the five crop cards above and upload or capture a clear leaf photo on the left.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    render_step_rows(
        [
            "<strong>Disease Detection & Confidence:</strong> Top condition class with full probability distribution.",
            "<strong>Regional IPM Guidance:</strong> Culturally and biologically verified practices adapted to your Indian State/UT.",
            "<strong>CIBRC Verified Chemical Guard:</strong> Statutory crop-specific label claims or direct KVK fallback.",
        ]
    )


def render_scanner_page() -> None:
    _render_app_topbar()
    render_page_header(
        "🔬 Crop Disease Scanner",
        "Select your crop model, upload a leaf photo or use live camera, and review verified Indian agricultural guidance.",
    )

    if not _is_scanner_ready():
        st.error("The leaf scanner model is not available yet.")
        return

    active_crops = get_trained_crops() or ["Tomato"]
    if "scanner_crop_select" not in st.session_state or st.session_state["scanner_crop_select"] not in active_crops:
        st.session_state["scanner_crop_select"] = active_crops[0]
    current_crop = st.session_state["scanner_crop_select"]

    st.markdown("##### 1. Choose Crop Model")
    crop_cols = st.columns(len(active_crops), gap="small")
    for col, crop_name in zip(crop_cols, active_crops):
        entry = get_crop_entry(crop_name) or {}
        class_cnt = len(entry.get("supported_disease_classes", []))
        with col:
            render_crop_card(
                crop_name=crop_name,
                class_count=class_cnt,
                selected=(crop_name == current_crop),
            )
            st.button(
                "Selected ✓" if crop_name == current_crop else f"Choose {crop_name}",
                key=f"scan_card_btn_{crop_name}",
                type="primary" if crop_name == current_crop else "secondary",
                use_container_width=True,
                on_click=_set_selected_crop,
                args=(crop_name,),
            )

    st.markdown("")
    left_col, right_col = st.columns([1.0, 1.15], gap="large")

    with left_col:
        selected_crop = st.selectbox(
            "Select Crop Model",
            options=active_crops,
            key="scanner_crop_select",
        )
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
                f"Drag and drop a {selected_crop} leaf image here (JPG, PNG, BMP, WEBP)",
                type=[ext.lstrip(".") for ext in config.VALID_IMAGE_EXTENSIONS],
                key="scanner_file_uploader",
            )
            if uploaded is not None:
                active_file = uploaded
                active_key = f"upload:{uploaded.name}:{uploaded.size}"
        else:
            captured = st.camera_input("Take a leaf photo", key="scanner_camera_input")
            if captured is not None:
                active_file = captured
                active_key = f"camera:{captured.name}:{captured.size}"

        if active_file is not None:
            with st.container(border=True):
                st.image(active_file, use_container_width=True)
                st.caption(f"Loaded: {active_file.name} ({active_file.size / 1024:.1f} KB)")
        else:
            st.markdown(
                f"""
                <div class="mint-dropzone-empty">
                    <div class="icon-badge" style="width:54px; height:54px; margin:0 auto;">{get_svg_icon('upload')}</div>
                    <div class="mint-dropzone-title">Drag &amp; Drop a {html.escape(selected_crop)} Leaf Photo</div>
                    <p class="mint-dropzone-sub">Upload a clear leaf photograph above or switch to Live Camera.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        analyze_clicked = st.button(
            "⚡ Analyze with AI",
            type="primary",
            key="scanner_analyze_btn",
            use_container_width=True,
            disabled=(active_file is None),
        )

        with st.expander("💡 Photography Tips for Best Results"):
            st.markdown(
                f"- Center a single **{selected_crop}** leaf inside the frame.\n"
                "- Use natural daylight without harsh flash glare.\n"
                "- Keep the camera steady so lesions, spots, and leaf margins remain sharp."
            )

    with right_col:
        if active_file is not None:
            active_key = f"{selected_crop}:{active_key}"
            already_scanned_key = st.session_state.get("last_scanned_key")
            should_run = analyze_clicked or (auto_scan and already_scanned_key != active_key)
            if should_run:
                with st.spinner(f"Analyzing {selected_crop} leaf image with AgriScan AI..."):
                    scan_result = _run_and_store_scan(active_file, active_file.name, crop_name=selected_crop)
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
# 3. Multi-Crop Care Guide Page
# ---------------------------------------------------------------------------
def render_care_guide_page() -> None:
    _render_app_topbar()
    render_page_header(
        "🌱 Multi-Crop Care Guide",
        "Search verified symptoms, causes, and Indian IPM practices across Tomato, Potato, Chilli, Rice, and Cotton.",
    )

    active_crops = get_trained_crops() or ["Tomato"]
    f_col1, f_col2 = st.columns([2.0, 1.0])
    with f_col1:
        search_query = st.text_input(
            "Search disease, symptom, or cause",
            placeholder="e.g., blight, curl, spots, tungro, boll...",
            key="care_guide_search",
        ).strip().lower()
    with f_col2:
        crop_filter = st.selectbox(
            "Filter by Crop",
            options=["All Active Crops"] + active_crops,
            key="care_guide_crop_filter",
        )

    active_crop_set = {c.lower() for c in active_crops}
    matched = []
    for raw_label, info in DISEASE_DATABASE.items():
        crop_val = str(info.get("crop", "Tomato"))
        if crop_val.lower() not in active_crop_set:
            continue
        if crop_filter != "All Active Crops" and crop_val.lower() != crop_filter.lower():
            continue
        haystack = " ".join(
            [
                crop_val,
                info.get("display_name", ""),
                info.get("pathogen_or_cause", ""),
                info.get("description", ""),
                " ".join(info.get("symptoms", [])),
            ]
        ).lower()
        if not search_query or search_query in haystack:
            matched.append((raw_label, info))

    if not matched:
        render_empty_state(
            "🔍",
            "No matching conditions found",
            "Try clearing your filter or searching another keyword like blight, virus, spot, or healthy.",
        )
    else:
        for raw_label, info in matched:
            badge = "✅ Healthy" if info["is_healthy"] else "⚠️ Condition / Pest"
            state, district, lang = _get_active_location_and_lang()
            advisory = get_complete_advisory(
                crop=info.get("crop", "Tomato"),
                disease=raw_label,
                state=state,
                district=district,
                language=lang,
            )
            adv_info = advisory["disease_information"]
            chem = advisory["chemical_options"]
            with st.expander(f"{info['display_name']}  •  {badge}", expanded=bool(search_query)):
                st.write(f"**{get_text('sec_causes', lang)}:** {adv_info.get('causes') or info['pathogen_or_cause']}")
                c1, c2 = st.columns(2, gap="large")
                with c1:
                    st.markdown(f"**{get_text('sec_symptoms', lang)}**")
                    for s in adv_info.get("symptoms") or info["symptoms"]:
                        st.markdown(f"- {s}")
                    st.markdown(f"**{get_text('sec_cultural', lang)}**")
                    for cu in advisory["cultural_management"].get("cultural_control", []):
                        st.markdown(f"- {cu}")
                with c2:
                    st.markdown(f"**{get_text('sec_prevention', lang)}**")
                    for p in advisory["prevention"].get("prevention") or info["preventive_measures"]:
                        st.markdown(f"- {p}")
                    st.markdown(f"**{get_text('sec_chemical', lang)}**")
                    if chem.get("has_verified_options"):
                        for cl in chem["verified_claims"]:
                            st.markdown(f"- **{cl['formulation']}**: {cl['approved_dose']} (PHI: {cl['pre_harvest_interval_days']})")
                    elif chem.get("is_healthy"):
                        st.markdown(f"- {chem.get('chemical_note', 'No chemical needed.')}")
                    elif chem.get("is_non_infectious"):
                        st.markdown(f"- {chem.get('chemical_note', 'Non-infectious / physiological condition — chemical spray not recommended.')}")
                    else:
                        st.markdown(f"- {chem.get('fallback_message')}")
                st.caption(advisory["region_context"]["scope_note"])

    with st.expander("🌾 Indian Crop Coverage Status (Verified vs. Pending Datasets)", expanded=False):
        coverage = get_supported_crop_coverage()
        cov_rows = [
            {
                "Crop": c_name,
                "Model & KB Status": "Verified & Active" if meta["status"] == "supported" else "Pending Dataset & Verification",
                "Verified Classes": meta["verified_classes"],
            }
            for c_name, meta in coverage.items()
        ]
        st.dataframe(pd.DataFrame(cov_rows), use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# 4. Scan History Page
# ---------------------------------------------------------------------------
def render_history_page() -> None:
    _render_app_topbar()
    render_page_header(
        "🕒 Scan History",
        "Review your previous plant scans, filter saved records, or export CSV summaries anytime.",
    )

    user_id, access_token, user_email = _get_auth_session()
    backend, records, warning = fetch_prediction_history(
        limit=250,
        user_id=user_id,
        access_token=access_token,
    )

    if backend == "supabase" and user_email:
        st.caption(f"☁️ Synced with Supabase Cloud ({user_email})")
    else:
        st.caption("💾 Showing local SQLite history (cloud fallback).")

    if warning:
        st.warning(warning)

    if not records:
        render_empty_state(
            "🕒",
            "No leaf scans recorded yet",
            "Open the Crop Disease Scanner to analyze a leaf photo and start tracking your farm scan history.",
        )
        return

    df = pd.DataFrame(records)
    df["Confidence (%)"] = (pd.to_numeric(df["confidence_score"], errors="coerce").fillna(0.0) * 100.0).round(1)

    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        render_stat_card("Total Scans", str(len(df)), "Saved diagnostic records", icon="scan")
    with c2:
        render_stat_card("Average Confidence", f"{df['Confidence (%)'].mean():.1f}%", "Mean certainty", icon="activity")
    with c3:
        render_stat_card("Most Common Result", str(df["predicted_disease"].mode().iloc[0]), "Frequent detection", icon="clock")

    st.markdown("")
    filter_text = st.text_input("Filter by photo name, crop, or disease", "", key="history_filter_input").strip().lower()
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
            | display_df["Crop"].str.lower().str.contains(filter_text, na=False)
            | display_df["Result"].str.lower().str.contains(filter_text, na=False)
        )
        display_df = display_df[mask]

    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("#### Manage Saved Records")
    option_map = {
        f"{str(r['id'])[:8]} — {r['image_filename']} ({r['predicted_disease']})": r["id"]
        for r in records
    }
    d_col1, d_col2, d_col3 = st.columns([2.2, 1.0, 1.0])
    with d_col1:
        selected_label = st.selectbox(
            "Select a scan to delete",
            options=list(option_map.keys()),
            key="delete_scan_select",
        )
    with d_col2:
        confirm_single_delete = st.checkbox("Confirm delete", key="confirm_single_delete")
    with d_col3:
        if st.button("🗑️ Delete Selected", key="delete_single_scan_btn", use_container_width=True):
            if not confirm_single_delete:
                st.warning("Please tick 'Confirm delete' before deleting a record.")
            else:
                target_id = option_map[selected_label]
                try:
                    if backend == "supabase" and user_id and access_token:
                        deleted = delete_prediction_supabase(
                            target_id,
                            user_id=user_id,
                            access_token=access_token,
                        )
                    else:
                        deleted = delete_prediction(int(target_id))
                    if deleted:
                        st.success("Selected scan deleted.")
                        st.rerun()
                    else:
                        st.warning("Record could not be deleted or was not found.")
                except (SupabaseConfigError, SupabaseOperationError, RuntimeError, ValueError) as exc:
                    st.error(f"Could not delete record: {exc}")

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
        if st.button("🗑️ Clear History", key="clear_history_btn", use_container_width=True):
            try:
                if backend == "supabase" and user_id and access_token:
                    clear_prediction_history_supabase(
                        user_id=user_id,
                        access_token=access_token,
                    )
                else:
                    clear_prediction_history()
                st.success("Scan history cleared.")
                st.rerun()
            except (SupabaseConfigError, SupabaseOperationError, RuntimeError) as exc:
                st.error(f"Could not clear history: {exc}")


# ---------------------------------------------------------------------------
# 5. Profile & Regional Settings Page
# ---------------------------------------------------------------------------
def render_profile_page() -> None:
    _render_app_topbar()
    render_page_header(
        "👤 User Profile & Regional Settings",
        "Manage your AgriScan AI account details, farm location, and preferred advisory language.",
    )

    user_id, access_token, user_email = _get_auth_session()
    state, district, lang = _get_active_location_and_lang()
    display_name = _get_user_display_name()

    c1, c2 = st.columns([1.0, 1.2], gap="large")
    with c1:
        st.markdown(
            f"""
            <div class="agri-card">
                <div style="font-size:0.78rem; font-weight:700; color:#14532D; text-transform:uppercase;">Account Identity</div>
                <h4 style="margin:0.35rem 0 0.5rem 0; color:#14532D;">{html.escape(display_name)}</h4>
                <p style="font-size:0.88rem; color:#475569; margin-bottom:0.35rem;"><strong>Email:</strong> {html.escape(user_email or 'Not available')}</p>
                <p style="font-size:0.84rem; color:#64748B; margin-bottom:0.35rem;"><strong>Security:</strong> Supabase Auth + PostgreSQL Row-Level Security</p>
                <p style="font-size:0.80rem; color:#64748B; margin-bottom:0;"><strong>Privacy:</strong> Uploaded leaf image binaries are never persisted to the database.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(get_text("logout_btn", lang), key="profile_logout_btn", use_container_width=True):
            sign_out(access_token)
            for key in ("sb_user", "last_scan_result", "last_scanned_key", "user_location"):
                st.session_state.pop(key, None)
            st.session_state["auth_view"] = "login"
            st.rerun()

    with c2:
        st.markdown("#### Farm Location & Advisory Language")
        all_states = get_all_states_and_uts()
        p_state_idx = all_states.index(state) if state in all_states else 0
        chosen_state = st.selectbox(
            get_text("state_label", lang),
            options=all_states,
            index=p_state_idx,
            key="profile_state_select",
        )
        p_districts = get_districts_for_state(chosen_state)
        p_dist_idx = p_districts.index(district) if district in p_districts else 0
        chosen_district = st.selectbox(
            get_text("district_label", lang),
            options=p_districts,
            index=p_dist_idx,
            key="profile_district_select",
        )
        chosen_lang_label = st.selectbox(
            get_text("language_label", lang),
            options=["English", "தமிழ் (Tamil)"],
            index=1 if lang == "ta" else 0,
            key="profile_lang_select",
        )
        chosen_lang = "ta" if "Tamil" in chosen_lang_label else "en"

        if st.button("Save Profile Settings", type="primary", key="profile_save_btn", use_container_width=True):
            saved_profile = save_user_location_profile(
                state=chosen_state,
                district=chosen_district,
                preferred_language=chosen_lang,
                user_id=user_id,
                access_token=access_token,
            )
            st.session_state["user_location"] = saved_profile
            st.session_state["pref_lang"] = chosen_lang
            st.success(get_text("location_saved", chosen_lang))
            if saved_profile.get("warning"):
                st.caption(saved_profile["warning"])


# ---------------------------------------------------------------------------
# Sidebar & Protected App Router
# ---------------------------------------------------------------------------
def main() -> None:
    if not _is_authenticated():
        render_auth_gate()
        return

    user_id, access_token, user_email = _get_auth_session()
    if "pref_lang" not in st.session_state:
        st.session_state["pref_lang"] = "en"
    if "user_location" not in st.session_state:
        st.session_state["user_location"] = load_user_location_profile(
            user_id=user_id,
            access_token=access_token,
        )
    if "nav_radio" not in st.session_state or st.session_state["nav_radio"] not in PAGES:
        st.session_state["nav_radio"] = "🏠 Home"

    with st.sidebar:
        st.markdown(
            f"""
            <div class="sb-brand">
                <div class="sb-logo">{get_svg_icon('leaf')}</div>
                <div>
                    <p class="sb-title">AgriScan AI</p>
                    <p class="sb-sub">Smart Crop Diagnosis. Healthier Harvests.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Navigation",
            options=PAGES,
            key="nav_radio",
            label_visibility="collapsed",
        )

        st.markdown("---")
        lang_label = st.selectbox(
            get_text("language_label", st.session_state["pref_lang"]),
            options=["English", "தமிழ் (Tamil)"],
            index=1 if st.session_state["pref_lang"] == "ta" else 0,
            key="sb_lang_select",
        )
        active_lang = "ta" if "Tamil" in lang_label else "en"
        st.session_state["pref_lang"] = active_lang

        with st.expander("📍 Agricultural Location", expanded=False):
            all_states = get_all_states_and_uts()
            saved_state = st.session_state["user_location"].get("state", "Tamil Nadu")
            state_idx = all_states.index(saved_state) if saved_state in all_states else 0
            chosen_state = st.selectbox(
                "Select State",
                options=all_states,
                index=state_idx,
                key="sb_state_select",
            )
            districts = get_districts_for_state(chosen_state)
            saved_dist = st.session_state["user_location"].get("district", "")
            dist_idx = districts.index(saved_dist) if saved_dist in districts else 0
            chosen_district = st.selectbox(
                "Select District",
                options=districts,
                index=dist_idx,
                key="sb_district_select",
            )
            st.session_state["user_location"] = {
                "state": chosen_state,
                "district": chosen_district,
                "preferred_language": active_lang,
            }
            if st.button("Save Location", key="sb_save_loc_btn", use_container_width=True):
                saved_loc = save_user_location_profile(
                    state=chosen_state,
                    district=chosen_district,
                    preferred_language=active_lang,
                    user_id=user_id,
                    access_token=access_token,
                )
                st.session_state["user_location"] = saved_loc
                st.success(get_text("location_saved", active_lang))
                if saved_loc.get("warning"):
                    st.caption(saved_loc["warning"])

        st.markdown("---")
        st.caption(f"👤 {user_email or _get_user_display_name()}")
        if st.button(get_text("logout_btn", active_lang), key="sb_signout_btn", use_container_width=True):
            sign_out(access_token)
            for key in ("sb_user", "last_scan_result", "last_scanned_key", "user_location"):
                st.session_state.pop(key, None)
            st.session_state["auth_view"] = "login"
            st.rerun()

    if selected_page == "🏠 Home":
        render_home_page()
    elif selected_page == "🔬 Crop Disease Scanner":
        render_scanner_page()
    elif selected_page == "🌱 Multi-Crop Care Guide":
        render_care_guide_page()
    elif selected_page == "🕒 Scan History":
        render_history_page()
    elif selected_page == "👤 Profile":
        render_profile_page()


if __name__ == "__main__":
    main()
