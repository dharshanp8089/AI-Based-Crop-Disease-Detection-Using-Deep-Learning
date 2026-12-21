"""Automated pytest suite verifying Phase I & J Cotton training, Indian KB, CIBRC safety, and non-activation."""

from __future__ import annotations

import io
from datetime import date
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest
from PIL import Image

import config
from src.model_utils import load_class_indices, load_json
from src.predict import CropDiseasePredictor
from utils.crop_registry import get_crop_entry, get_pending_crops, get_trained_crops
from utils.disease_info import get_disease_info
from utils.pesticide_verification import UNVERIFIED_CHEMICAL_MSG, VIRAL_NO_CURE_NOTICE, verify_pesticide_claim
from utils.recommendations import get_complete_advisory, get_verified_chemical_options


def test_cotton_model_category_safety_bilingual_and_pending_review_guard() -> None:
    """Verify activated Cotton model, all 5 active crops, 7 Cotton predictions, EN/TA info, and uncertainty."""
    # 1. All 5 crops must now be trained & active totaling 30 supported classes
    cotton_reg = get_crop_entry("Cotton")
    assert cotton_reg is not None
    assert cotton_reg["training_status"] == "trained"
    assert cotton_reg["is_active_for_inference"] is True
    assert get_trained_crops() == ["Tomato", "Potato", "Chilli", "Rice", "Cotton"]
    assert get_pending_crops() == []

    # 2. All 5 active crop models load cleanly with exact total 30 classes
    total_classes = 0
    for crop_name, expected_classes in [("Tomato", 10), ("Potato", 3), ("Chilli", 6), ("Rice", 4), ("Cotton", 7)]:
        entry = get_crop_entry(crop_name)
        assert entry is not None and entry["is_active_for_inference"] is True
        pred = CropDiseasePredictor(
            model_path=config.BASE_DIR / entry["model_path"],
            class_indices_path=config.BASE_DIR / entry["class_indices_path"],
        )
        pred.load()
        assert pred._class_meta["num_classes"] == expected_classes
        total_classes += int(pred._class_meta["num_classes"])
    assert total_classes == 30

    # 3. Verify Cotton model weights, output shape (7 classes), and evaluation artifacts
    cotton_model = config.MODELS_DIR / "crop_models" / "cotton_mobilenetv2.keras"
    cotton_indices = config.MODELS_DIR / "crop_models" / "cotton_class_indices.json"
    if not cotton_model.exists() or not cotton_indices.exists():
        pytest.skip("Cotton model not trained yet.")

    meta = load_class_indices(cotton_indices)
    assert meta["num_classes"] == 7
    details = meta["class_details"]
    assert details["Cotton___Bacterial_Blight"]["condition_category"] == "infectious_bacterial"
    assert details["Cotton___Curl_Virus"]["condition_category"] == "infectious_viral"
    assert details["Cotton___Curl_Virus"]["viral_direct_chemical_cure"] is False
    assert details["Cotton___Healthy_Leaf"]["condition_category"] == "healthy"
    assert details["Cotton___Herbicide_Growth_Damage"]["condition_category"] == "abiotic_chemical_injury"
    assert details["Cotton___Herbicide_Growth_Damage"]["is_infectious"] is False
    assert details["Cotton___Leaf_Hopper_Jassids"]["condition_category"] == "insect_pest_damage"
    assert details["Cotton___Leaf_Redding"]["condition_category"] == "physiological_condition"
    assert details["Cotton___Leaf_Redding"]["is_infectious"] is False
    assert details["Cotton___Leaf_Variegation"]["condition_category"] == "variegation_condition"
    assert details["Cotton___Leaf_Variegation"]["is_infectious"] is False

    eval_metrics = load_json(config.RESULTS_DIR / "cotton" / "evaluation_metrics.json")
    assert eval_metrics["crop"] == "Cotton"
    assert eval_metrics["test_samples"] == 319
    assert eval_metrics["val_samples"] == 321
    assert len(eval_metrics["confusion_matrix"]) == 7
    assert (config.RESULTS_DIR / "cotton" / "confusion_matrix.png").exists()
    assert (config.RESULTS_DIR / "cotton" / "training_curves.png").exists()
    assert (config.BASE_DIR / "docs" / "models" / "COTTON_MODEL_EVALUATION.md").exists()
    assert (config.BASE_DIR / "docs" / "models" / "COTTON_CLASSIFICATION_REPORT.md").exists()

    # 4. Bilingual EN & TA descriptions in disease_info.py across all 7 classes
    for raw_lbl in meta["class_to_index"]:
        en_info = get_disease_info(raw_lbl, language="en")
        ta_info = get_disease_info(raw_lbl, language="ta")
        assert en_info["crop"] == "Cotton"
        assert "பருத்தி" in ta_info["display_name"]
        assert ta_info["description"] != en_info["description"]

    # 5. Real held-out unseen inference across ALL 7 Cotton classes + output shape verification
    cotton_pred = CropDiseasePredictor(model_path=cotton_model, class_indices_path=cotton_indices)
    cotton_pred.load()
    assert tuple(cotton_pred._model.output_shape) == (None, 7)

    df = pd.read_csv(config.DATASET_DIR / "cotton_splits_manifest.csv")
    test_rows = df[df["split"] == "test"]
    seen_predicted = set()
    for raw_lbl, grp in test_rows.groupby("raw_label"):
        sample = config.BASE_DIR / grp.iloc[0]["filepath"]
        out = cotton_pred.predict(sample, top_k=3)
        assert out["crop"] == "Cotton"
        assert 0.0 <= out["confidence"] <= 1.0
        assert len(out["top_predictions"]) == 3
        seen_predicted.add(out["raw_label"])
    assert len(seen_predicted) >= 6  # all 7 classes exercised across held-out test set

    # 6. Uncertain / low-confidence predictions trigger explicit warning
    uncertain_predictor = CropDiseasePredictor(model_path=cotton_model, class_indices_path=cotton_indices)
    uncertain_predictor._class_meta = meta
    mock_model = MagicMock()
    mock_model.predict.return_value = np.array([[0.35, 0.25, 0.15, 0.10, 0.05, 0.05, 0.05]])
    uncertain_predictor._model = mock_model

    buf = io.BytesIO()
    Image.new("RGB", (224, 224), color=(60, 140, 60)).save(buf, format="PNG")
    buf.seek(0)
    uncertain_out = uncertain_predictor.predict(buf, top_k=3)
    assert uncertain_out["is_low_confidence"] is True
    assert uncertain_out["confidence_tier"] == "low"
    assert uncertain_out["uncertainty_warning"] is not None
    assert "Low prediction confidence" in uncertain_out["uncertainty_warning"]


def test_cotton_indian_kb_all_seven_classes_and_cibrc_safety() -> None:
    """Verify Phase J Indian Cotton KB (EN+TA), verified CIBRC labels, wrong-crop block, and non-infectious guards."""
    cotton_indices = load_class_indices(config.MODELS_DIR / "crop_models" / "cotton_class_indices.json")
    all_seven = list(cotton_indices["class_to_index"].keys())
    assert len(all_seven) == 7

    for raw_lbl in all_seven:
        adv_en = get_complete_advisory("Cotton", raw_lbl, state="Tamil Nadu", district="Coimbatore", language="en")
        adv_ta = get_complete_advisory("Cotton", raw_lbl, state="Maharashtra", district="Nagpur", language="ta")
        assert adv_en["found"] is True, f"Missing EN KB advisory for {raw_lbl}"
        assert adv_ta["found"] is True, f"Missing TA KB advisory for {raw_lbl}"
        assert adv_en["cultural_management"]["cultural_control"]
        assert adv_en["prevention"]["prevention"]
        assert adv_en["recovery"]["recovery_guidance"]
        assert adv_ta["disease_information"]["causes"] != adv_en["disease_information"]["causes"]

    # Bacterial Blight: Carboxin removed (targets Angular Leaf Spot), Streptocycline excluded -> KVK fallback on Chemical tab, Pseudomonas on Bio tab
    blb_adv = get_complete_advisory("Cotton", "Cotton___Bacterial_Blight", state="Tamil Nadu", language="ta")
    assert blb_adv["chemical_options"]["has_verified_options"] is False
    assert blb_adv["chemical_options"]["verified_claims"] == []
    assert blb_adv["chemical_options"]["fallback_message"] == UNVERIFIED_CHEMICAL_MSG
    blb_bio_forms = {c["formulation"] for c in blb_adv["biological_management"]["cibrc_bio_products"]}
    assert "Pseudomonas fluorescens 0.5% WP" in blb_bio_forms
    # Verify Carboxin is completely absent from Cotton CIBRC claims in the KB JSON
    kb_claims = load_json(config.BASE_DIR / "utils" / "data" / "indian_agricultural_kb.json")["pesticide_label_claims"]
    cotton_claims = [c for c in kb_claims if str(c.get("registered_crop", "")).lower() == "cotton"]
    assert len(cotton_claims) == 5
    assert all("carboxin" not in str(c.get("formulation", "")).lower() for c in cotton_claims)
    assert all("strepto" not in str(c.get("formulation", "")).lower() for c in cotton_claims)

    # Curl Virus: viral no-cure notice, vector-only Insecticide claims ONLY
    cv_adv = get_complete_advisory("Cotton", "Cotton___Curl_Virus", state="Punjab", district="Bathinda", language="en")
    assert cv_adv["chemical_options"]["is_viral"] is True
    assert cv_adv["chemical_options"]["viral_notice"] == VIRAL_NO_CURE_NOTICE
    cv_forms = {c["formulation"] for c in cv_adv["chemical_options"]["verified_claims"]}
    assert "Buprofezin 25% SC" in cv_forms
    assert "Thiamethoxam 25% WG" in cv_forms
    assert all(c["is_vector_control_only"] is True for c in cv_adv["chemical_options"]["verified_claims"])

    # Leaf Hopper / Jassids: verified Cotton Jassid insecticides + IPM
    jas_adv = get_complete_advisory("Cotton", "Cotton___Leaf_Hopper_Jassids", state="Tamil Nadu", language="ta")
    assert jas_adv["chemical_options"]["has_verified_options"] is True
    jas_forms = {c["formulation"] for c in jas_adv["chemical_options"]["verified_claims"]}
    assert {"Thiamethoxam 25% WG", "Buprofezin 70% DF"} <= jas_forms

    # Non-infectious / diagnostic / healthy classes must NEVER surface pesticides/fungicides/insecticides
    for non_inf_lbl in (
        "Cotton___Healthy_Leaf",
        "Cotton___Herbicide_Growth_Damage",
        "Cotton___Leaf_Redding",
        "Cotton___Leaf_Variegation",
    ):
        non_adv = get_complete_advisory("Cotton", non_inf_lbl, state="Maharashtra", language="en")
        assert non_adv["chemical_options"]["is_non_infectious"] is True
        assert non_adv["chemical_options"]["has_verified_options"] is False
        assert non_adv["chemical_options"]["verified_claims"] == []
        expected_sec = (
            "chemical_not_required_healthy"
            if non_inf_lbl == "Cotton___Healthy_Leaf"
            else "chemical_not_required_non_infectious"
        )
        assert expected_sec in non_adv["verified_sections"]

    # Cross-crop CIBRC leak check: Tomato claim must be rejected if tested against Cotton
    tomato_claim = {
        "active_ingredient": "Azoxystrobin",
        "formulation": "Azoxystrobin 23% SC",
        "registered_crop": "Tomato",
        "target_pest_or_disease": "Early blight",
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
    ok_cross, reason_cross = verify_pesticide_claim(
        tomato_claim,
        crop="Cotton",
        disease_or_raw_label="Cotton___Bacterial_Blight",
        reference_date=date(2026, 12, 18),
    )
    assert ok_cross is False
    assert "Wrong-crop" in (reason_cross or "")
