"""Automated pytest suite verifying the Phase C Indian Hot Chilli model and class separation."""

from __future__ import annotations

import pandas as pd
import pytest

import config
from src.model_utils import load_class_indices
from src.predict import CropDiseasePredictor
from utils.crop_registry import get_crop_entry


def test_chilli_model_artifacts_and_infectious_vs_nutritional_metadata() -> None:
    """Verify activated Chilli model distinguishes infectious, viral, nutritional & unverified classes."""
    from utils.pesticide_verification import UNVERIFIED_CHEMICAL_MSG, VIRAL_NO_CURE_NOTICE
    from utils.recommendations import get_complete_advisory

    chilli_reg = get_crop_entry("Chilli")
    assert chilli_reg is not None
    assert chilli_reg["training_status"] == "trained"
    assert chilli_reg["is_active_for_inference"] is True

    chilli_model = config.MODELS_DIR / "crop_models" / "chilli_mobilenetv2.keras"
    chilli_indices = config.MODELS_DIR / "crop_models" / "chilli_class_indices.json"
    if not chilli_model.exists() or not chilli_indices.exists():
        pytest.skip("Chilli model not trained yet.")

    meta = load_class_indices(chilli_indices)
    assert meta["num_classes"] == 6
    details = meta["class_details"]
    assert details["Chilli___Bacterial_Spot"]["condition_category"] == "infectious_bacterial"
    assert details["Chilli___Cercospora_Leaf_Spot"]["condition_category"] == "infectious_fungal"
    assert details["Chilli___Curl_Virus"]["condition_category"] == "infectious_viral"
    assert details["Chilli___Healthy_Leaf"]["condition_category"] == "healthy"
    assert details["Chilli___Nutrition_Deficiency"]["condition_category"] == "nutritional_deficiency"

    # Preserve Tomato & Potato untouched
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
        model_path=chilli_model,
        class_indices_path=chilli_indices,
    )
    chilli_pred.load()
    manifest = config.DATASET_DIR / "chilli_splits_manifest.csv"
    df = pd.read_csv(manifest)
    test_rows = df[df["split"] == "test"]
    sample = config.BASE_DIR / test_rows.iloc[0]["filepath"]
    out = chilli_pred.predict(sample, top_k=3)
    assert out["crop"] == "Chilli"
    assert 0.0 <= out["confidence"] <= 1.0
    assert len(out["top_predictions"]) == 3

    # Non-infectious Nutrition Deficiency must NEVER recommend antimicrobial sprays
    nutr_adv = get_complete_advisory("Chilli", "Chilli___Nutrition_Deficiency", state="Tamil Nadu", district="Guntur")
    assert nutr_adv["found"] is True
    assert nutr_adv["chemical_options"]["has_verified_options"] is False
    assert nutr_adv["chemical_options"]["verified_claims"] == []
    assert "chemical_not_required_non_infectious" in nutr_adv["verified_sections"]
    assert "Do NOT recommend or apply antimicrobial sprays" in nutr_adv["chemical_options"]["chemical_note"]

    # Viral Curl Virus must NOT claim direct viral cure and only show verified vector control
    curl_adv = get_complete_advisory("Chilli", "Chilli___Curl_Virus", state="Tamil Nadu", district="Coimbatore")
    assert curl_adv["chemical_options"]["is_viral"] is True
    assert curl_adv["chemical_options"]["viral_notice"] == VIRAL_NO_CURE_NOTICE
    assert all(c["is_vector_control_only"] is True for c in curl_adv["chemical_options"]["verified_claims"])

    # Bacterial Spot & Cercospora must surface exact verified CIBRC claims (Kasugamycin / Hexaconazole / Cymbopogon)
    bact_adv = get_complete_advisory("Chilli", "Chilli___Bacterial_Spot", state="Tamil Nadu", language="ta")
    assert bact_adv["chemical_options"]["has_verified_options"] is True
    assert "Kasugamycin 3% SL" in {c["formulation"] for c in bact_adv["chemical_options"]["verified_claims"]}
    assert "பாக்டீரியா" in bact_adv["disease_information"]["causes"]

    # White spot has no verified CIBRC pesticide claim -> standardized fallback message
    ws_adv = get_complete_advisory("Chilli", "Chilli___White_spot", state="Maharashtra")
    assert ws_adv["chemical_options"]["has_verified_options"] is False
    assert ws_adv["chemical_options"]["fallback_message"] == UNVERIFIED_CHEMICAL_MSG
