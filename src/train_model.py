"""
Module 3: CNN Model Development and Training Pipeline.

Trains a MobileNetV2 transfer-learning model on the leakage-free PlantVillage splits:
1. Phase 1 (Feature Extraction): Trains the custom classification head with the
   MobileNetV2 ImageNet backbone frozen.
2. Phase 2 (Fine-Tuning): Unfreezes top backbone layers from FINE_TUNE_AT_LAYER
   with a lower learning rate to adapt features to tomato leaf textures and lesions.

Saves:
- models/crop_disease_mobilenetv2.keras (best validation accuracy checkpoint)
- models/training_history.json
- models/model_config.json
"""

from __future__ import annotations

import argparse
from datetime import datetime
from typing import Any

import numpy as np
from sklearn.utils.class_weight import compute_class_weight

import config
from src.data_preprocessing import build_tf_datasets
from src.model_utils import build_mobilenetv2_model, load_class_indices, save_json


def _compute_balanced_class_weights(train_labels: np.ndarray) -> dict[int, float]:
    """Compute balanced class weights so minority disease classes are weighted fairly."""
    unique_classes = np.unique(train_labels)
    weights = compute_class_weight(
        class_weight="balanced",
        classes=unique_classes,
        y=train_labels,
    )
    return {int(cls): float(w) for cls, w in zip(unique_classes, weights)}


def train_model(
    epochs_head: int = config.EPOCHS_HEAD,
    epochs_finetune: int = config.EPOCHS_FINETUNE,
    batch_size: int = config.BATCH_SIZE,
) -> dict[str, Any]:
    """Execute full two-stage training and persist model artifacts."""
    import tensorflow as tf

    config.ensure_directories()
    tf.keras.utils.set_random_seed(config.RANDOM_SEED)

    class_meta = load_class_indices()
    num_classes = int(class_meta["num_classes"])

    train_ds, val_ds, _, manifest_df = build_tf_datasets(batch_size=batch_size)
    train_df = manifest_df[manifest_df["split"] == "train"]
    class_weights = _compute_balanced_class_weights(train_df["class_index"].to_numpy())

    print(f"[INFO] Training classes: {num_classes} | Train samples: {len(train_df)}")
    print(f"[INFO] Building {config.BACKBONE_NAME} transfer-learning model...")
    model, base_model = build_mobilenetv2_model(num_classes=num_classes)

    # ------------------------------------------------------------------
    # Stage 1: Train classification head (backbone frozen)
    # ------------------------------------------------------------------
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=config.LEARNING_RATE_HEAD),
        loss=tf.keras.losses.SparseCategoricalCrossentropy(),
        metrics=["accuracy"],
    )

    checkpoint_cb = tf.keras.callbacks.ModelCheckpoint(
        filepath=str(config.BEST_MODEL_PATH),
        monitor="val_accuracy",
        mode="max",
        save_best_only=True,
        verbose=1,
    )
    early_stop_head = tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=3,
        restore_best_weights=True,
        verbose=1,
    )
    reduce_lr_cb = tf.keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=2,
        min_lr=1e-6,
        verbose=1,
    )

    print(f"\n[STAGE 1] Feature extraction for up to {epochs_head} epochs...")
    history_head = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs_head,
        class_weight=class_weights,
        callbacks=[checkpoint_cb, early_stop_head, reduce_lr_cb],
        verbose=1,
    )

    merged_history: dict[str, list[float]] = {
        "accuracy": [float(v) for v in history_head.history.get("accuracy", [])],
        "val_accuracy": [float(v) for v in history_head.history.get("val_accuracy", [])],
        "loss": [float(v) for v in history_head.history.get("loss", [])],
        "val_loss": [float(v) for v in history_head.history.get("val_loss", [])],
    }
    head_epochs_ran = len(merged_history["accuracy"])

    # ------------------------------------------------------------------
    # Stage 2: Fine-tune top layers of MobileNetV2
    # ------------------------------------------------------------------
    if epochs_finetune > 0:
        base_model.trainable = True
        for layer in base_model.layers[: config.FINE_TUNE_AT_LAYER]:
            layer.trainable = False
        # Keep BatchNormalization layers frozen for stable fine-tuning on small batches
        for layer in base_model.layers:
            if isinstance(layer, tf.keras.layers.BatchNormalization):
                layer.trainable = False

        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=config.LEARNING_RATE_FINETUNE),
            loss=tf.keras.losses.SparseCategoricalCrossentropy(),
            metrics=["accuracy"],
        )

        early_stop_ft = tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=3,
            restore_best_weights=True,
            verbose=1,
        )

        print(f"\n[STAGE 2] Fine-tuning top MobileNetV2 layers for up to {epochs_finetune} epochs...")
        history_ft = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=head_epochs_ran + epochs_finetune,
            initial_epoch=head_epochs_ran,
            class_weight=class_weights,
            callbacks=[checkpoint_cb, early_stop_ft, reduce_lr_cb],
            verbose=1,
        )

        for key in ("accuracy", "val_accuracy", "loss", "val_loss"):
            merged_history[key].extend(float(v) for v in history_ft.history.get(key, []))

    history_payload: dict[str, Any] = {
        "head_epochs_ran": head_epochs_ran,
        "total_epochs_ran": len(merged_history["accuracy"]),
        "history": merged_history,
        "best_val_accuracy": max(merged_history["val_accuracy"]) if merged_history["val_accuracy"] else 0.0,
        "best_val_loss": min(merged_history["val_loss"]) if merged_history["val_loss"] else 0.0,
    }
    save_json(history_payload, config.TRAINING_HISTORY_PATH)

    model_config_payload: dict[str, Any] = {
        "backbone": config.BACKBONE_NAME,
        "input_shape": list(config.INPUT_SHAPE),
        "num_classes": num_classes,
        "batch_size": batch_size,
        "epochs_head_configured": epochs_head,
        "epochs_finetune_configured": epochs_finetune,
        "head_epochs_ran": head_epochs_ran,
        "total_epochs_ran": len(merged_history["accuracy"]),
        "learning_rate_head": config.LEARNING_RATE_HEAD,
        "learning_rate_finetune": config.LEARNING_RATE_FINETUNE,
        "dropout_rate": config.DROPOUT_RATE,
        "dense_units": config.DENSE_UNITS,
        "fine_tune_at_layer": config.FINE_TUNE_AT_LAYER,
        "optimizer": "Adam",
        "loss": "SparseCategoricalCrossentropy",
        "random_seed": config.RANDOM_SEED,
        "class_weighted": True,
        "model_path": str(config.BEST_MODEL_PATH.relative_to(config.BASE_DIR).as_posix()),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_json(model_config_payload, config.MODEL_CONFIG_PATH)

    print(f"\n[DONE] Best model saved to: {config.BEST_MODEL_PATH}")
    print(f"[DONE] Best validation accuracy: {history_payload['best_val_accuracy']:.4f}")
    return history_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Train MobileNetV2 Crop Disease CNN")
    parser.add_argument("--epochs-head", type=int, default=config.EPOCHS_HEAD)
    parser.add_argument("--epochs-finetune", type=int, default=config.EPOCHS_FINETUNE)
    parser.add_argument("--batch-size", type=int, default=config.BATCH_SIZE)
    args = parser.parse_args()

    train_model(
        epochs_head=args.epochs_head,
        epochs_finetune=args.epochs_finetune,
        batch_size=args.batch_size,
    )


if __name__ == "__main__":
    main()
