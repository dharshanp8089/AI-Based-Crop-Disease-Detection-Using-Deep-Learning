"""Automated pytest suite for Indian Agricultural Knowledge Base, CIBRC verification,
regional location routing, EN/TA support, draft review workflow, and PDF reports."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PIL import Image

import config
from utils import location as loc_mod
from utils.kb_importer import (
    list_draft_records,
    parse_csv_records,
    parse_html_document,
    review_draft_record,
    stage_draft_records,
)
from utils.location import (
    get_all_states_and_uts,
    get_districts_for_state,
    get_region_advisory_context,
    save_user_location_profile,
)
from utils.pesticide_verification import (
    UNVERIFIED_CHEMICAL_MSG,
    VIRAL_NO_CURE_NOTICE,
    verify_pesticide_claim,
)
from utils.recommendations import (
    UNAVAILABLE_KNOWLEDGE_MSG,
    get_biological_management,
    get_complete_advisory,
    get_cultural_management,
    get_disease_information,
    get_prevention_guidance,
    get_recovery_guidance,
    get_supported_crop_coverage,
    get_verified_chemical_options,
)
from utils.report_generator import (
    MANDATORY_PDF_DISCLAIMER,
    generate_diagnosis_markdown,
    generate_diagnosis_pdf,
)
from utils.translations import get_text


def test_india_locations_28_states_and_8_uts() -> None:
    """Verify all 28 States + 8 UTs are present and district lookup updates dynamically."""
    states = get_all_states_and_uts()
    assert len(states) == 36
    assert states[0] == "Tamil Nadu"
    tn_districts = get_districts_for_state("Tamil Nadu")
    assert "Coimbatore" in tn_districts
    assert len(tn_districts) == 38

    ka_ctx = get_region_advisory_context("Karnataka", "Bengaluru Rural")
    assert "National" in ka_ctx["recommendation_priority"]
    assert "Tamil Nadu" not in ka_ctx["recommendation_priority"]
    assert "assuming Tamil Nadu" in ka_ctx["scope_note"]


def test_recommendation_engine_core_functions_and_regions() -> None:
    """Verify crop/disease matching, regional prioritization (TN vs other states), and core getters."""
    tn_info = get_disease_information("Tomato", "Tomato___Early_blight", state="Tamil Nadu", district="Coimbatore")
    assert tn_info["found"] is True
    assert tn_info["region_applied"].endswith("Tamil Nadu")
    assert any("TNAU" in s["source_organization"] or "Tamil Nadu" in s["source_organization"] for s in tn_info["sources"])

    mh_info = get_disease_information("Tomato", "Tomato___Early_blight", state="Maharashtra", district="Nashik")
    assert mh_info["found"] is True
    assert mh_info["region_applied"].endswith("National")

    cult = get_cultural_management("Tomato", "Tomato___Early_blight", state="Tamil Nadu")
    bio = get_biological_management("Tomato", "Tomato___Early_blight", state="Tamil Nadu")
    prev = get_prevention_guidance("Tomato", "Tomato___Early_blight", state="Tamil Nadu")
    rec = get_recovery_guidance("Tomato", "Tomato___Early_blight", state="Tamil Nadu")
    assert len(cult["cultural_control"]) >= 2
    assert len(bio["biological_control"]) >= 1
    assert len(bio["cibrc_bio_products"]) >= 1
    assert len(prev["prevention"]) >= 1
    assert len(rec["recovery_guidance"]) >= 1


def test_wrong_crop_unverified_and_expired_pesticide_rejection() -> None:
    """Reject wrong crops, unapproved/outdated labels, historical sources, and expired labels."""
    sample_claim = {
        "active_ingredient": "Azoxystrobin",
        "formulation": "Azoxystrobin 23% SC",
        "registered_crop": "Tomato",
        "target_pest_or_disease": "Early blight & Late blight",
        "mapped_raw_class_labels": ["Tomato___Early_blight"],
        "is_vector_control_only": False,
        "approved_application_method": "Foliar spray",
        "approved_dose": "500 ml/ha",
        "pre_harvest_interval_days": "3 days",
        "source_code": "CIBRC_TEST",
        "is_current_cibrc_label": True,
        "expiry_or_review_due_date": "2027-09-30",
        "review_status": "approved",
    }
    valid_sources = {
        "CIBRC_TEST": {
            "source_code": "CIBRC_TEST",
            "source_type": "cibrc_registration",
            "is_historical_research": False,
            "review_status": "approved",
            "expiry_or_review_due_date": "2027-09-30",
        }
    }

    ok, reason = verify_pesticide_claim(
        sample_claim, crop="Tomato", disease_or_raw_label="Tomato___Early_blight",
        sources_by_code=valid_sources, reference_date=date(2026, 12, 18),
    )
    assert ok is True and reason is None

    # Wrong crop must be rejected
    ok_crop, reason_crop = verify_pesticide_claim(
        sample_claim, crop="Potato", disease_or_raw_label="Early blight",
        sources_by_code=valid_sources, reference_date=date(2026, 12, 18),
    )
    assert ok_crop is False
    assert "Wrong-crop" in (reason_crop or "")

    # Expired label / source must be rejected
    ok_exp, reason_exp = verify_pesticide_claim(
        sample_claim, crop="Tomato", disease_or_raw_label="Tomato___Early_blight",
        sources_by_code=valid_sources, reference_date=date(2028, 1, 1),
    )
    assert ok_exp is False
    assert "expired" in (reason_exp or "").lower()

    # Historical research source must NEVER authorize a chemical pesticide claim
    hist_sources = {
        "CIBRC_TEST": {
            "source_code": "CIBRC_TEST",
            "source_type": "state_agricultural_university",
            "is_historical_research": True,
            "review_status": "approved",
        }
    }
    ok_hist, _ = verify_pesticide_claim(
        sample_claim, crop="Tomato", disease_or_raw_label="Tomato___Early_blight",
        sources_by_code=hist_sources, reference_date=date(2026, 12, 18),
    )
    assert ok_hist is False

    # Bacterial Spot & Leaf Mold must reject excluded/missing chemical claims with exact fallback message
    bact_chem = get_verified_chemical_options("Tomato", "Tomato___Bacterial_spot", region="Tamil Nadu")
    assert bact_chem["has_verified_options"] is False
    assert bact_chem["fallback_message"] == UNVERIFIED_CHEMICAL_MSG

    mold_chem = get_verified_chemical_options("Tomato", "Tomato___Leaf_Mold")
    assert mold_chem["has_verified_options"] is False
    assert mold_chem["fallback_message"] == UNVERIFIED_CHEMICAL_MSG


def test_viral_disease_management_and_missing_crop_handling() -> None:
    """Viral diseases never claim direct chemical cure; unsupported crops fail gracefully."""
    tylcv_chem = get_verified_chemical_options("Tomato", "Tomato___Tomato_Yellow_Leaf_Curl_Virus", region="Tamil Nadu")
    assert tylcv_chem["is_viral"] is True
    assert tylcv_chem["viral_notice"] == VIRAL_NO_CURE_NOTICE
    assert all(c.get("is_vector_control_only") is True for c in tylcv_chem["verified_claims"])

    tomv_chem = get_verified_chemical_options("Tomato", "Tomato___Tomato_mosaic_virus", region="Tamil Nadu")
    assert tomv_chem["is_viral"] is True
    assert tomv_chem["has_verified_options"] is False
    assert tomv_chem["fallback_message"] == UNVERIFIED_CHEMICAL_MSG

    # Supported vs. unsupported disease & pending Indian crops check
    missing_rice_disease = get_disease_information("Rice", "Rice Blast", state="Tamil Nadu")
    assert missing_rice_disease["found"] is False
    assert missing_rice_disease["message"] == UNAVAILABLE_KNOWLEDGE_MSG

    missing_crop = get_disease_information("Wheat", "Wheat Rust", state="Punjab")
    assert missing_crop["found"] is False
    assert missing_crop["message"] == UNAVAILABLE_KNOWLEDGE_MSG

    coverage = get_supported_crop_coverage()
    assert coverage["Tomato"]["status"] == "supported"
    assert coverage["Rice"]["status"] == "supported"
    assert coverage["Wheat"]["status"] == "pending_dataset_and_verification"


def test_tamil_and_english_display_and_pdf_report() -> None:
    """Verify bilingual advisory output and downloadable PDF + Markdown report generation."""
    advisory_ta = get_complete_advisory(
        "Tomato", "Tomato___Early_blight", state="Tamil Nadu", district="Coimbatore", language="ta"
    )
    assert advisory_ta["found"] is True
    assert advisory_ta["chemical_options"]["has_verified_options"] is True
    assert "பூஞ்சை" in advisory_ta["disease_information"]["causes"]
    assert "அறிகுறிகள்" in get_text("sec_symptoms", "ta")

    fake_pred = {
        "crop": "Tomato",
        "predicted_disease": "Tomato Early Blight",
        "raw_label": "Tomato___Early_blight",
        "confidence": 0.94,
    }
    img = Image.new("RGB", (64, 64), color=(40, 140, 60))
    pdf_bytes = generate_diagnosis_pdf(fake_pred, advisory_ta, image=img)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000

    md = generate_diagnosis_markdown(fake_pred, advisory_ta)
    assert MANDATORY_PDF_DISCLAIMER in md
    assert "Azoxystrobin 23% SC" in md


def test_ingestion_draft_and_human_review_workflow(tmp_path: Path) -> None:
    """Parsed CSV/HTML records must stay draft until explicit human approval logs audit entry."""
    csv_text = (
        "record_type,crop_name,disease_name,state,district,symptoms\n"
        "knowledge,Tomato,Test Blight,Tamil Nadu,Coimbatore,Brown rings\n"
    )
    html_text = "<html><title>TNAU Sample</title><body><h1>Tomato IPM</h1><p>Crop rotation.</p></body></html>"
    src_meta = {"document_title": "TNAU Sample", "source_version": "2026.1"}

    csv_drafts = parse_csv_records(csv_text, src_meta)
    html_drafts = parse_html_document(html_text, src_meta)
    assert csv_drafts[0]["review_status"] == "draft"
    assert html_drafts[0]["review_status"] == "draft"

    draft_file = tmp_path / "drafts.json"
    log_file = tmp_path / "verif_log.json"
    staged = stage_draft_records(csv_drafts + html_drafts, draft_store_path=draft_file)
    assert len(staged) == 2

    entry = review_draft_record(
        staged[0]["draft_id"],
        decision="approved",
        reviewer="Dr. K. Agronomist",
        notes="Verified against TNAU Crop Protection portal.",
        draft_store_path=draft_file,
        log_path=log_file,
    )
    assert entry["verification_status"] == "approved"
    updated = list_draft_records(draft_file)
    assert updated[0]["review_status"] == "approved"
    assert updated[1]["review_status"] == "draft"


def test_supabase_rls_migration_and_profile_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify SQL migration defines strict RLS policies and location save handles RLS errors."""
    sql_path = config.BASE_DIR / "supabase" / "migrations" / "001_indian_knowledge_base.sql"
    sql = sql_path.read_text(encoding="utf-8")
    for tbl in (
        "public.user_profiles",
        "public.treatment_sources",
        "public.disease_treatment_knowledge",
        "public.pesticide_label_claims",
        "public.treatment_verification_log",
    ):
        assert f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;" in sql
    assert "public.is_kb_admin()" in sql
    assert "review_status = 'approved'" in sql

    mock_client = MagicMock()
    mock_client.table.return_value.upsert.return_value.execute.side_effect = RuntimeError("PGRST205")
    monkeypatch.setattr(loc_mod, "get_supabase_client", lambda access_token=None: mock_client)

    res = save_user_location_profile(
        state="Tamil Nadu",
        district="Madurai",
        preferred_language="ta",
        user_id="user-1",
        access_token="jwt-1",
    )
    assert res["storage_backend"] == "session"
    assert "PGRST205" in (res["warning"] or "")
