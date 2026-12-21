"""Automated pytest suite for utils/image_quality.py and the Potato MobileNetV2 pipeline."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter

import config
from src.predict import CropDiseasePredictor
from utils.image_quality import assess_image_quality


def test_image_quality_valid_sharp_leaf_image(tmp_path: Path) -> None:
    """Sharp textured RGB image must pass quality checks."""
    img = Image.new("RGB", (224, 224), color=(25, 110, 35))
    draw = ImageDraw.Draw(img)
    for x in range(10, 215, 16):
        draw.line([(x, 10), (224 - x, 214)], fill=(235, 225, 140), width=4)
        draw.rectangle([x, x, x + 8, x + 8], fill=(10, 35, 15))
    path = tmp_path / "sharp_leaf.jpg"
    img.save(path, quality=95)

    report = assess_image_quality(path)
    assert report.is_valid is True
    assert report.is_corrupt is False
    assert report.is_blank is False
    assert report.is_blurry is False
    assert report.width == 224 and report.height == 224
    assert report.issues == []


def test_image_quality_detects_corrupt_blank_small_and_blurry(tmp_path: Path) -> None:
    """Verify detection of corrupt bytes, unsupported format, small dims, blank frames, and blur."""
    corrupt_path = tmp_path / "bad.jpg"
    corrupt_path.write_bytes(b"not-a-real-jpeg")
    rep_corrupt = assess_image_quality(corrupt_path)
    assert rep_corrupt.is_valid is False
    assert rep_corrupt.is_corrupt is True

    unsupported = tmp_path / "doc.txt"
    unsupported.write_text("hello", encoding="utf-8")
    assert assess_image_quality(unsupported).is_valid is False

    tiny = Image.new("RGB", (32, 32), color=(50, 120, 50))
    assert assess_image_quality(tiny).is_valid is False

    blank = Image.new("RGB", (224, 224), color=(128, 128, 128))
    rep_blank = assess_image_quality(blank)
    assert rep_blank.is_valid is False
    assert rep_blank.is_blank is True

    # Severely blurred noisy grid -> flags blur warning cleanly
    rng = np.random.default_rng(42)
    base_arr = rng.integers(30, 190, size=(224, 224, 3), dtype=np.uint8)
    blurred_img = Image.fromarray(base_arr).filter(ImageFilter.GaussianBlur(radius=6))
    rep_blur = assess_image_quality(blurred_img)
    assert rep_blur.is_blurry is True
    assert len(rep_blur.warnings) >= 1


def test_potato_trained_model_and_tomato_untouched() -> None:
    """Verify Potato trained model exists and runs unseen test predictions while Tomato remains 10 classes."""
    tomato_predictor = CropDiseasePredictor()
    tomato_predictor.load()
    assert tomato_predictor._class_meta is not None
    assert tomato_predictor._class_meta["num_classes"] == 10

    potato_model = config.MODELS_DIR / "crop_models" / "potato_mobilenetv2.keras"
    potato_indices = config.MODELS_DIR / "crop_models" / "potato_class_indices.json"
    if not potato_model.exists() or not potato_indices.exists():
        pytest.skip("Potato model not trained yet.")

    potato_pred = CropDiseasePredictor(
        model_path=potato_model,
        class_indices_path=potato_indices,
    )
    potato_pred.load()
    assert potato_pred._class_meta is not None
    assert potato_pred._class_meta["num_classes"] == 3

    manifest = config.DATASET_DIR / "potato_splits_manifest.csv"
    if manifest.exists():
        import pandas as pd

        df = pd.read_csv(manifest)
        test_rows = df[df["split"] == "test"]
        assert len(test_rows) > 0
        sample_path = config.BASE_DIR / test_rows.iloc[0]["filepath"]
        out = potato_pred.predict(sample_path, top_k=3)
        assert out["crop"] == "Potato"
        assert 0.0 <= out["confidence"] <= 1.0
        assert len(out["top_predictions"]) == 3


def test_potato_splits_zero_group_leakage_and_indian_kb() -> None:
    """Confirm Potato splits have zero near-duplicate leakage and verified Indian KB/CIBRC guidance."""
    import pandas as pd

    from utils.recommendations import get_complete_advisory

    manifest = config.DATASET_DIR / "potato_splits_manifest.csv"
    if manifest.exists():
        df = pd.read_csv(manifest)
        train_g = set(df[df["split"] == "train"]["group_id"])
        val_g = set(df[df["split"] == "val"]["group_id"])
        test_g = set(df[df["split"] == "test"]["group_id"])
        assert len(train_g & val_g) == 0
        assert len(train_g & test_g) == 0
        assert len(val_g & test_g) == 0

    adv_tn = get_complete_advisory("Potato", "Potato___Late_blight", state="Tamil Nadu", district="Nilgiris", language="en")
    assert adv_tn["found"] is True
    assert adv_tn["chemical_options"]["has_verified_options"] is True
    formulations = {c["formulation"] for c in adv_tn["chemical_options"]["verified_claims"]}
    assert "Captan 75% WP" in formulations
    assert "Copper Hydroxide 53.8% DF" in formulations
    # Ensure Tomato-only Azoxystrobin 23% SC is never leaked onto Potato
    assert "Azoxystrobin 23% SC" not in formulations

    adv_ta = get_complete_advisory("Potato", "Potato___Early_blight", state="Tamil Nadu", district="Coimbatore", language="ta")
    assert adv_ta["found"] is True
    assert "உருளை" in adv_ta["disease_information"]["causes"] or "பூஞ்சை" in adv_ta["disease_information"]["causes"]
