"""
Module 5: Independent Crop Disease Prediction Module.

Provides clean, model-backed inference from an image path or uploaded file stream:
1. Validates image format & decodability.
2. Resizes to (224, 224) and applies exact training normalization [0.0, 1.0].
3. Loads the saved Keras model and class_indices.json mapping.
4. Returns top-K predictions with actual softmax confidence scores and disease info.
5. Includes explicit preliminary-diagnosis warning.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

import config
from src.data_preprocessing import preprocess_image_for_inference
from src.model_utils import ModelNotFoundError, load_class_indices, load_trained_model
from utils.disease_info import get_disease_info

PRELIMINARY_WARNING: str = (
    "Preliminary AI Screening Only: Deep learning confidence scores reflect pattern "
    "similarity to training leaf images and do NOT guarantee agricultural or pathological "
    "certainty. Please confirm any diagnosis with a qualified agricultural expert before "
    "applying treatments."
)


class CropDiseasePredictor:
    """Reusable predictor wrapping a trained Keras model and class mapping."""

    def __init__(
        self,
        model_path: Path | None = None,
        class_indices_path: Path | None = None,
    ) -> None:
        self.model_path = Path(model_path) if model_path is not None else config.BEST_MODEL_PATH
        self.class_indices_path = (
            Path(class_indices_path) if class_indices_path is not None else config.CLASS_INDICES_PATH
        )
        self._model = None
        self._class_meta: dict[str, Any] | None = None

    def load(self) -> None:
        """Load the model and class mapping if not already loaded."""
        if self._class_meta is None:
            self._class_meta = load_class_indices(self.class_indices_path)
        if self._model is None:
            self._model = load_trained_model(self.model_path)

    def predict(
        self,
        image_source: Path | str | Any,
        top_k: int = config.TOP_K_PREDICTIONS,
    ) -> dict[str, Any]:
        """
        Validate, preprocess, and classify a leaf image.

        Raises:
            ModelNotFoundError: if trained model or class mapping is missing.
            ValueError: if the uploaded image is invalid or unreadable.
        """
        self.load()
        assert self._model is not None and self._class_meta is not None

        # Validate file extension when a filesystem path is given
        if isinstance(image_source, (str, Path)):
            path_obj = Path(image_source)
            if not path_obj.exists():
                raise ValueError(f"Image file does not exist: {path_obj}")
            if path_obj.suffix.lower() not in config.VALID_IMAGE_EXTENSIONS:
                raise ValueError(
                    f"Unsupported image format '{path_obj.suffix}'. "
                    f"Supported formats: {', '.join(config.VALID_IMAGE_EXTENSIONS)}"
                )

        input_batch, rgb_image = preprocess_image_for_inference(image_source)
        probs = self._model.predict(input_batch, verbose=0)[0]
        probs = np.asarray(probs, dtype=np.float64)

        index_to_class = self._class_meta["index_to_class"]
        class_details = self._class_meta["class_details"]
        k = max(1, min(int(top_k), len(probs)))

        sorted_indices = np.argsort(probs)[::-1][:k]
        top_predictions: list[dict[str, Any]] = []
        for idx in sorted_indices:
            raw_label = index_to_class[str(int(idx))]
            details = class_details.get(raw_label, {})
            crop_name = details.get("crop", "Unknown")
            display_name = details.get("display_name", raw_label)
            top_predictions.append(
                {
                    "class_index": int(idx),
                    "raw_label": raw_label,
                    "crop": crop_name,
                    "display_name": display_name,
                    "confidence": float(probs[idx]),
                }
            )

        best = top_predictions[0]
        disease_info = get_disease_info(best["raw_label"])

        return {
            "crop": best["crop"],
            "predicted_disease": best["display_name"],
            "raw_label": best["raw_label"],
            "confidence": best["confidence"],
            "is_low_confidence": best["confidence"] < config.LOW_CONFIDENCE_THRESHOLD,
            "top_predictions": top_predictions,
            "disease_info": disease_info,
            "disclaimer": PRELIMINARY_WARNING,
            "image_size_processed": config.IMAGE_SIZE,
            "validated_image": rgb_image,
        }


def predict_disease(
    image_source: Path | str | Any,
    model_path: Path | None = None,
    class_indices_path: Path | None = None,
    top_k: int = config.TOP_K_PREDICTIONS,
) -> dict[str, Any]:
    """Convenience one-shot prediction function."""
    predictor = CropDiseasePredictor(
        model_path=model_path,
        class_indices_path=class_indices_path,
    )
    return predictor.predict(image_source=image_source, top_k=top_k)


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Predict crop disease from a leaf image")
    parser.add_argument("image_path", help="Path to leaf image file")
    args = parser.parse_args()

    try:
        result = predict_disease(args.image_path)
        printable = {k: v for k, v in result.items() if k != "validated_image"}
        print(json.dumps(printable, indent=2))
    except (ModelNotFoundError, ValueError) as err:
        print(f"[ERROR] {err}")
