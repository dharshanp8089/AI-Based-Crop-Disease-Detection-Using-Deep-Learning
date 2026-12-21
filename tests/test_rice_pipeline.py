"""Automated pytest suite verifying Phase G Rice activation, Indian KB, BLB/Tungro warnings, and safety guards."""

from __future__ import annotations

import pandas as pd
import pytest

import config
from src.model_utils import load_class_indices, load_json
from src.predict import CropDiseasePredictor
from utils.crop_registry import get_crop_entry


def test_rice_model_artifacts_unseen_inference_and_indian_kb_safety() -> None:
    """Verify activated Rice model, EN/TA guidance, Tungro viral guard, BLB confusion notice, and unsupported scope."""
    from utils.pesticide_verification import VIRAL_NO_CURE_NOTICE
    from utils.recommendations import get_complete_advisory

    rice_reg = get_crop_entry("Rice")
    assert rice_reg is not None
    assert rice_reg["training_status"] == "trained"
    assert rice_reg["is_active_for_inference"] is True

    # Preserve Tomato (10), Potato (3), and Chilli (6) untouched and active
    tomato_pred = CropDiseasePredictor()
    tomato_pred.load()
    assert tomato_pred._class_meta["num_classes"] == 10

    potato_pred = CropDiseasePredictor(
        model_path=config.MODELS_DIR / "crop_models" / "potato_mobilenetv2.keras",
        class_indices_path=config.MODELS_DIR / "crop_models" / "potato_class_indices.json",
    )
    potato_pred.load()
    assert potato_pred._class_meta["num_classes"] == 3

    chilli_pred = CropDiseasePredictor(
        model_path=config.MODELS_DIR / "crop_models" / "chilli_mobilenetv2.keras",
        class_indices_path=config.MODELS_DIR / "crop_models" / "chilli_class_indices.json",
    )
    chilli_pred.load()
    assert chilli_pred._class_meta["num_classes"] == 6

    rice_model = config.MODELS_DIR / "crop_models" / "rice_mobilenetv2.keras"
    rice_indices = config.MODELS_DIR / "crop_models" / "rice_class_indices.json"
    if not rice_model.exists() or not rice_indices.exists():
        pytest.skip("Rice model not trained yet.")

    meta = load_class_indices(rice_indices)
    assert meta["num_classes"] == 4
    details = meta["class_details"]
    assert details["Rice___Bacterial_Leaf_Blight"]["condition_category"] == "infectious_bacterial"
    assert details["Rice___Brown_Spot"]["condition_category"] == "infectious_fungal"
    assert details["Rice___Healthy_Leaf"]["condition_category"] == "healthy"
    assert details["Rice___Tungro_Virus"]["condition_category"] == "infectious_viral"
    assert details["Rice___Tungro_Virus"]["viral_direct_chemical_cure"] is False

    eval_metrics = load_json(config.RESULTS_DIR / "rice" / "evaluation_metrics.json")
    assert eval_metrics["crop"] == "Rice"
    assert eval_metrics["test_samples"] == 219
    assert eval_metrics["val_samples"] == 218

    # Verify leakage-free Rice splits
    df = pd.read_csv(config.DATASET_DIR / "rice_splits_manifest.csv")
    train_g = set(df[df["split"] == "train"]["group_id"])
    val_g = set(df[df["split"] == "val"]["group_id"])
    test_g = set(df[df["split"] == "test"]["group_id"])
    assert len(train_g & val_g) == 0
    assert len(train_g & test_g) == 0
    assert len(val_g & test_g) == 0

    # Verify unseen inference + BLB/Tungro disambiguation & unsupported Blast/Sheath Blight notices
    rice_pred = CropDiseasePredictor(model_path=rice_model, class_indices_path=rice_indices)
    rice_pred.load()
    test_rows = df[df["split"] == "test"]
    blb_sample = config.BASE_DIR / test_rows[test_rows["raw_label"] == "Rice___Bacterial_Leaf_Blight"].iloc[0]["filepath"]
    out = rice_pred.predict(blb_sample, top_k=3)
    assert out["crop"] == "Rice"
    assert 0.0 <= out["confidence"] <= 1.0
    assert out["confidence_tier"] in {"low", "moderate", "high"}
    assert len(out["top_predictions"]) == 3
    assert "Rice Blast" in (out.get("unsupported_conditions_notice") or "")
    assert "Sheath Blight" in (out.get("unsupported_conditions_notice") or "")
    assert "BLB vs. Tungro" in (out.get("disambiguation_warning") or "")

    # Verify Tungro KB: viral no-cure notice, vector-only claim, Tamil guidance
    tungro_adv = get_complete_advisory("Rice", "Rice___Tungro_Virus", state="Tamil Nadu", district="Thanjavur", language="ta")
    assert tungro_adv["found"] is True
    assert tungro_adv["chemical_options"]["is_viral"] is True
    assert tungro_adv["chemical_options"]["viral_notice"] == VIRAL_NO_CURE_NOTICE
    assert len(tungro_adv["chemical_options"]["verified_claims"]) >= 1
    assert all(c["is_vector_control_only"] is True for c in tungro_adv["chemical_options"]["verified_claims"])
    assert "பச்சைத் தத்துப்பூச்சி" in tungro_adv["disease_information"]["causes"]

    # Verify BLB CIBRC bio-fungicide (Biological tab) + verified fungicide (Chemical tab) + Tamil text
    blb_adv = get_complete_advisory("Rice", "Rice___Bacterial_Leaf_Blight", state="Tamil Nadu", language="ta")
    assert blb_adv["found"] is True
    assert blb_adv["chemical_options"]["has_verified_options"] is True
    assert "Kasugamycin 1% + Tebuconazole 14% + Kresoxim methyl 20% w/w SC" in {
        c["formulation"] for c in blb_adv["chemical_options"]["verified_claims"]
    }
    bio_forms = {c["formulation"] for c in blb_adv["biological_management"]["cibrc_bio_products"]}
    assert "Pseudomonas fluorescens 2.0% AS" in bio_forms
    assert "Bacillus subtilis 2.0% AS" in bio_forms
    assert "பாக்டீரியா" in blb_adv["disease_information"]["causes"]

    # Verify Brown Spot verified CIBRC fungicide
    bs_adv = get_complete_advisory("Rice", "Rice___Brown_Spot", state="Punjab", language="en")
    assert bs_adv["found"] is True
    assert bs_adv["chemical_options"]["has_verified_options"] is True
    assert "Hexaconazole 4% + Zineb 68% WP" in {c["formulation"] for c in bs_adv["chemical_options"]["verified_claims"]}

    # Verify Healthy Rice requires zero chemicals
    healthy_adv = get_complete_advisory("Rice", "Rice___Healthy_Leaf", state="Tamil Nadu", language="en")
    assert healthy_adv["found"] is True
    assert healthy_adv["chemical_options"]["is_healthy"] is True
    assert healthy_adv["chemical_options"]["verified_claims"] == []
