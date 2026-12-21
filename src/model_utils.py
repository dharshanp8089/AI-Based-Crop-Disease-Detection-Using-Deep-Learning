"""
Model architecture builders and serialization utilities for Crop Disease Detection.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import config


class ModelNotFoundError(FileNotFoundError):
    """Raised when the trained Keras model or class mapping file is missing."""


def save_json(data: dict[str, Any], path: Path) -> None:
    """Write a dictionary to a UTF-8 JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_json(path: Path) -> dict[str, Any]:
    """Load a UTF-8 JSON file into a dictionary."""
    if not path.exists():
        raise FileNotFoundError(f"Required JSON file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_class_indices(path: Path | None = None) -> dict[str, Any]:
    """Load saved class-to-index and index-to-class mappings."""
    target = path or config.CLASS_INDICES_PATH
    if not target.exists():
        raise ModelNotFoundError(
            f"Class indices file not found at {target}. "
            "Run `python -m src.data_preprocessing` first."
        )
    return load_json(target)


def build_mobilenetv2_model(
    num_classes: int,
    input_shape: tuple[int, int, int] = config.INPUT_SHAPE,
    dense_units: int = config.DENSE_UNITS,
    dropout_rate: float = config.DROPOUT_RATE,
):
    """
    Build a MobileNetV2 transfer-learning CNN for multiclass leaf disease classification.

    Note on normalization:
        Input images arrive normalized in [0.0, 1.0]. The first Rescaling layer maps
        [0.0, 1.0] -> [-1.0, 1.0], which matches ImageNet MobileNetV2 expectations
        while keeping external preprocessing identical across training and inference.
    """
    import tensorflow as tf

    inputs = tf.keras.Input(shape=input_shape, name="leaf_image_input")
    # Convert [0, 1] normalized image to [-1, 1] for MobileNetV2 pretrained weights
    x = tf.keras.layers.Rescaling(scale=2.0, offset=-1.0, name="mobilenet_rescale")(inputs)

    base_model = tf.keras.applications.MobileNetV2(
        input_shape=input_shape,
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    # Keep base_model in inference mode during feature extraction so BatchNorm stats stay stable
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D(name="global_avg_pool")(x)
    x = tf.keras.layers.BatchNormalization(name="head_batch_norm")(x)
    x = tf.keras.layers.Dropout(dropout_rate, name="head_dropout_1")(x)
    x = tf.keras.layers.Dense(dense_units, activation="relu", name="head_dense")(x)
    x = tf.keras.layers.Dropout(dropout_rate * 0.5, name="head_dropout_2")(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax", name="disease_probs")(x)

    model = tf.keras.Model(inputs=inputs, outputs=outputs, name="TomatoDiseaseMobileNetV2")
    return model, base_model


def load_trained_model(
    model_path: Path | None = None,
    crop_name: str | None = None,
):
    """Load the saved Keras .keras model cleanly, downloading on demand if configured."""
    import tensorflow as tf

    from src.model_downloader import resolve_model_path_for_load

    target = Path(model_path) if model_path is not None else config.BEST_MODEL_PATH
    resolved_target = resolve_model_path_for_load(target, crop_name=crop_name)
    if resolved_target is None or not resolved_target.exists():
        raise ModelNotFoundError(
            f"Trained model file not found at {target}. "
            "Train the model first using `python -m src.train_model` or configure model hosting."
        )
    return tf.keras.models.load_model(resolved_target)
