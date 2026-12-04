"""Automated pytest suite for prediction output structure, error handling, and model inference."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest
from PIL import Image

import config
from src.model_utils import ModelNotFoundError
from src.predict import PRELIMINARY_WARNING, CropDiseasePredictor


def test_missing_model_raises_model_not_found(tmp_path: Path) -> None:
    """Predictor must raise ModelNotFoundError cleanly when model or mapping is missing."""
    img_path = tmp_path / "leaf.jpg"
    Image.new("RGB", (224, 224), color=(0, 128, 0)).save(img_path)

    predictor = CropDiseasePredictor(
        model_path=tmp_path / "nonexistent_model.keras",
        class_indices_path=tmp_path / "nonexistent_classes.json",
    )
    with pytest.raises(ModelNotFoundError):
        predictor.predict(img_path)


def test_unsupported_image_format_raises_value_error(tmp_path: Path) -> None:
    """Unsupported extensions like .txt must fail validation gracefully."""
    text_file = tmp_path / "notes.txt"
    text_file.write_text("hello", encoding="utf-8")

    mapping_path = tmp_path / "class_indices.json"
    mapping_path.write_text(
        json.dumps(
            {
                "num_classes": 1,
                "class_to_index": {"Tomato___healthy": 0},
                "index_to_class": {"0": "Tomato___healthy"},
                "class_details": {
                    "Tomato___healthy": {"index": 0, "crop": "Tomato", "display_name": "Tomato Healthy"}
                },
            }
        ),
        encoding="utf-8",
    )

    predictor = CropDiseasePredictor(
        model_path=tmp_path / "dummy.keras",
        class_indices_path=mapping_path,
    )
    predictor._model = MagicMock()
    predictor._class_meta = json.loads(mapping_path.read_text(encoding="utf-8"))

    with pytest.raises(ValueError, match="Unsupported image format"):
        predictor.predict(text_file)


def test_prediction_output_format_with_mock_or_real_model(tmp_path: Path) -> None:
    """
    Verify prediction output schema, top-3 ordering, and disclaimer using a deterministic
    mock model (plus run a real-model smoke test if the trained model exists on disk).
    """
    img_path = tmp_path / "tomato_leaf.png"
    Image.new("RGB", (256, 256), color=(60, 140, 45)).save(img_path)

    mapping_data = {
        "num_classes": 4,
        "class_to_index": {
            "Tomato___Bacterial_spot": 0,
            "Tomato___Early_blight": 1,
            "Tomato___Late_blight": 2,
            "Tomato___healthy": 3,
        },
        "index_to_class": {
            "0": "Tomato___Bacterial_spot",
            "1": "Tomato___Early_blight",
            "2": "Tomato___Late_blight",
            "3": "Tomato___healthy",
        },
        "class_details": {
            "Tomato___Bacterial_spot": {"index": 0, "crop": "Tomato", "display_name": "Tomato Bacterial Spot"},
            "Tomato___Early_blight": {"index": 1, "crop": "Tomato", "display_name": "Tomato Early Blight"},
            "Tomato___Late_blight": {"index": 2, "crop": "Tomato", "display_name": "Tomato Late Blight"},
            "Tomato___healthy": {"index": 3, "crop": "Tomato", "display_name": "Tomato Healthy"},
        },
    }
    mapping_path = tmp_path / "class_indices.json"
    mapping_path.write_text(json.dumps(mapping_data), encoding="utf-8")

    mock_model = MagicMock()
    mock_model.predict.return_value = np.array([[0.05, 0.72, 0.18, 0.05]], dtype=np.float32)

    predictor = CropDiseasePredictor(model_path=tmp_path / "m.keras", class_indices_path=mapping_path)
    predictor._model = mock_model
    predictor._class_meta = mapping_data

    result = predictor.predict(img_path, top_k=3)
    assert result["crop"] == "Tomato"
    assert result["predicted_disease"] == "Tomato Early Blight"
    assert result["raw_label"] == "Tomato___Early_blight"
    assert pytest.approx(result["confidence"], rel=1e-5) == 0.72
    assert len(result["top_predictions"]) == 3
    assert result["top_predictions"][0]["confidence"] >= result["top_predictions"][1]["confidence"]
    assert result["disclaimer"] == PRELIMINARY_WARNING
    assert "preventive_measures" in result["disease_info"]


def test_real_trained_model_inference_if_present(tmp_path: Path) -> None:
    """If the trained model exists in models/, verify real end-to-end prediction."""
    if not config.BEST_MODEL_PATH.exists() or not config.CLASS_INDICES_PATH.exists():
        pytest.skip("Trained model not yet created on disk.")

    img_path = tmp_path / "synthetic_test_leaf.jpg"
    Image.new("RGB", (320, 240), color=(45, 130, 50)).save(img_path)

    predictor = CropDiseasePredictor()
    result = predictor.predict(img_path, top_k=3)
    assert 0.0 <= result["confidence"] <= 1.0
    assert len(result["top_predictions"]) == 3
    assert result["crop"] == "Tomato"
