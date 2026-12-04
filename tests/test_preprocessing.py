"""Automated pytest suite for image loading, validation, preprocessing, and class mapping."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

import config
from src.data_preprocessing import (
    compute_dhash,
    preprocess_image_for_inference,
    preprocess_pil_image,
    validate_and_load_image,
)
from src.model_utils import load_class_indices


def test_load_and_preprocess_valid_image(tmp_path: Path) -> None:
    """Valid RGB image should load, resize to 224x224, and normalize to [0.0, 1.0]."""
    img_path = tmp_path / "sample_leaf.jpg"
    raw_img = Image.new("RGB", (640, 480), color=(34, 139, 34))
    raw_img.save(img_path, format="JPEG")

    loaded = validate_and_load_image(img_path)
    assert loaded.mode == "RGB"

    batched, _ = preprocess_image_for_inference(img_path)
    assert batched.shape == (1, config.IMAGE_HEIGHT, config.IMAGE_WIDTH, config.IMAGE_CHANNELS)
    assert batched.dtype == np.float32
    assert float(batched.min()) >= 0.0
    assert float(batched.max()) <= 1.0


def test_rgba_image_converted_to_rgb() -> None:
    """RGBA images should be cleanly converted to 3-channel RGB during preprocessing."""
    rgba_img = Image.new("RGBA", (300, 300), color=(50, 160, 60, 255))
    arr = preprocess_pil_image(rgba_img)
    assert arr.shape == (config.IMAGE_HEIGHT, config.IMAGE_WIDTH, 3)


def test_invalid_or_corrupt_image_raises_value_error(tmp_path: Path) -> None:
    """Corrupt or non-image bytes must raise ValueError cleanly."""
    bad_file = tmp_path / "corrupt.jpg"
    bad_file.write_bytes(b"not-a-valid-jpeg-image")

    with pytest.raises(ValueError):
        validate_and_load_image(bad_file)


def test_dhash_similarity_on_identical_images() -> None:
    """Identical images must produce identical dHash (Hamming distance 0)."""
    img1 = Image.new("RGB", (128, 128), color=(40, 120, 50))
    img2 = Image.new("RGB", (128, 128), color=(40, 120, 50))
    assert compute_dhash(img1) == compute_dhash(img2)


def test_class_mapping_consistency(tmp_path: Path) -> None:
    """Verify class_to_index and index_to_class round-trip consistency."""
    sample_mapping = {
        "num_classes": 2,
        "class_to_index": {
            "Tomato___Early_blight": 0,
            "Tomato___healthy": 1,
        },
        "index_to_class": {
            "0": "Tomato___Early_blight",
            "1": "Tomato___healthy",
        },
        "class_details": {
            "Tomato___Early_blight": {"index": 0, "crop": "Tomato", "display_name": "Tomato Early Blight"},
            "Tomato___healthy": {"index": 1, "crop": "Tomato", "display_name": "Tomato Healthy"},
        },
    }
    mapping_path = tmp_path / "class_indices.json"
    mapping_path.write_text(json.dumps(sample_mapping), encoding="utf-8")

    loaded = load_class_indices(mapping_path)
    assert loaded["num_classes"] == 2
    for raw_name, idx in loaded["class_to_index"].items():
        assert loaded["index_to_class"][str(idx)] == raw_name
