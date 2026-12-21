"""
Phase C: Indian Hot Chilli Leaf Disease MobileNetV2 Training, Evaluation & Unseen Testing.

Trains a separate 6-class MobileNetV2 model using leakage-safe splits (`chilli_splits_manifest.csv`)
with balanced class weights and training-only augmentation.
Clearly distinguishes infectious diseases (Bacterial Spot, Cercospora Leaf Spot, Curl Virus, White spot)
from physiological/nutritional conditions (Nutrition Deficiency) and Healthy Leaf.
Preserves Tomato and Potato models untouched and keeps Chilli inactive until review.
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)

import config
from src.data_preprocessing import build_tf_datasets
from src.model_utils import build_mobilenetv2_model, load_class_indices, load_json, load_trained_model, save_json
from src.predict import CropDiseasePredictor
from src.train_model import _compute_balanced_class_weights

CHILLI_MANIFEST_PATH: Path = config.DATASET_DIR / "chilli_splits_manifest.csv"
CHILLI_MODELS_DIR: Path = config.MODELS_DIR / "crop_models"
CHILLI_MODEL_PATH: Path = CHILLI_MODELS_DIR / "chilli_mobilenetv2.keras"
CHILLI_CLASS_INDICES_PATH: Path = CHILLI_MODELS_DIR / "chilli_class_indices.json"
CHILLI_MODEL_CONFIG_PATH: Path = CHILLI_MODELS_DIR / "chilli_model_config.json"
CHILLI_HISTORY_PATH: Path = CHILLI_MODELS_DIR / "chilli_training_history.json"

CHILLI_RESULTS_DIR: Path = config.RESULTS_DIR / "chilli"
CHILLI_METRICS_PATH: Path = CHILLI_RESULTS_DIR / "evaluation_metrics.json"
CHILLI_REPORT_PATH: Path = CHILLI_RESULTS_DIR / "classification_report.json"
CHILLI_CM_PLOT_PATH: Path = CHILLI_RESULTS_DIR / "confusion_matrix.png"
CHILLI_CURVES_PLOT_PATH: Path = CHILLI_RESULTS_DIR / "training_curves.png"

CHILLI_CONDITION_CATEGORIES: dict[str, str] = {
    "Chilli___Bacterial_Spot": "infectious_bacterial",
    "Chilli___Cercospora_Leaf_Spot": "infectious_fungal",
    "Chilli___Curl_Virus": "infectious_viral",
    "Chilli___Healthy_Leaf": "healthy",
    "Chilli___Nutrition_Deficiency": "nutritional_deficiency",
    "Chilli___White_spot": "foliar_lesion_condition",
}


def _enrich_chilli_class_indices() -> dict[str, Any]:
    """Attach explicit infectious vs nutritional deficiency metadata to chilli_class_indices.json."""
    meta = load_class_indices(CHILLI_CLASS_INDICES_PATH)
    for raw_lbl, details in meta.get("class_details", {}).items():
        details["condition_category"] = CHILLI_CONDITION_CATEGORIES.get(raw_lbl, "other")
    save_json(meta, CHILLI_CLASS_INDICES_PATH)
    return meta


def train_chilli(
    epochs_head: int = config.EPOCHS_HEAD,
    epochs_finetune: int = config.EPOCHS_FINETUNE,
    batch_size: int = config.BATCH_SIZE,
) -> dict[str, Any]:
    """Train and save the separate 6-class Indian Hot Chilli MobileNetV2 model."""
    import tensorflow as tf

    if not CHILLI_MANIFEST_PATH.exists():
        raise FileNotFoundError(
            f"Chilli splits manifest not found at {CHILLI_MANIFEST_PATH}. "
            "Run `python -m src.prepare_chilli` first."
        )

    CHILLI_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    tf.keras.utils.set_random_seed(config.RANDOM_SEED)

    class_meta = _enrich_chilli_class_indices()
    num_classes = int(class_meta["num_classes"])

    train_ds, val_ds, _, manifest_df = build_tf_datasets(
        manifest_path=CHILLI_MANIFEST_PATH,
        batch_size=batch_size,
    )
    train_df = manifest_df[manifest_df["split"] == "train"]
    class_weights = _compute_balanced_class_weights(train_df["class_index"].to_numpy())
    print("[INFO] Chilli balanced class weights:", class_weights, flush=True)

    model, base_model = build_mobilenetv2_model(num_classes=num_classes)
    model._name = "ChilliDiseaseMobileNetV2"

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=config.LEARNING_RATE_HEAD),
        loss=tf.keras.losses.SparseCategoricalCrossentropy(),
        metrics=["accuracy"],
    )

    checkpoint_cb = tf.keras.callbacks.ModelCheckpoint(
        filepath=str(CHILLI_MODEL_PATH),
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

    print(f"\n[CHILLI STAGE 1] Feature extraction for up to {epochs_head} epochs...", flush=True)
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

    if epochs_finetune > 0:
        base_model.trainable = True
        for layer in base_model.layers[: config.FINE_TUNE_AT_LAYER]:
            layer.trainable = False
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

        print(f"\n[CHILLI STAGE 2] Fine-tuning top MobileNetV2 layers for up to {epochs_finetune} epochs...", flush=True)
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

    history_payload = {
        "crop": "Chilli",
        "head_epochs_ran": head_epochs_ran,
        "total_epochs_ran": len(merged_history["accuracy"]),
        "history": merged_history,
        "best_val_accuracy": max(merged_history["val_accuracy"]) if merged_history["val_accuracy"] else 0.0,
        "best_val_loss": min(merged_history["val_loss"]) if merged_history["val_loss"] else 0.0,
    }
    save_json(history_payload, CHILLI_HISTORY_PATH)

    model_cfg = {
        "crop": "Chilli",
        "dataset_doi": "10.17632/ymt8k9bjkn.3",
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
        "random_seed": config.RANDOM_SEED,
        "class_weighted": True,
        "class_weights": class_weights,
        "condition_categories": CHILLI_CONDITION_CATEGORIES,
        "model_path": str(CHILLI_MODEL_PATH.relative_to(config.BASE_DIR).as_posix()),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_json(model_cfg, CHILLI_MODEL_CONFIG_PATH)
    return model_cfg


def evaluate_chilli(batch_size: int = config.BATCH_SIZE) -> dict[str, Any]:
    """Evaluate saved Chilli MobileNetV2 model on validation and held-out test splits."""
    CHILLI_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    model = load_trained_model(CHILLI_MODEL_PATH)
    class_meta = load_class_indices(CHILLI_CLASS_INDICES_PATH)

    num_classes = int(class_meta["num_classes"])
    index_to_class = class_meta["index_to_class"]
    class_details = class_meta["class_details"]
    ordered_raw = [index_to_class[str(i)] for i in range(num_classes)]
    ordered_display = [class_details[raw]["display_name"] for raw in ordered_raw]

    _, val_ds, test_ds, manifest_df = build_tf_datasets(
        manifest_path=CHILLI_MANIFEST_PATH,
        batch_size=batch_size,
    )

    val_loss, val_acc = model.evaluate(val_ds, verbose=0)
    test_loss, _ = model.evaluate(test_ds, verbose=0)

    y_true = np.concatenate([y.numpy() for _, y in test_ds], axis=0)
    y_prob = model.predict(test_ds, verbose=1)
    y_pred = np.argmax(y_prob, axis=1)

    test_acc = float(accuracy_score(y_true, y_pred))
    prec_macro, rec_macro, f1_macro, _ = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    prec_weighted, rec_weighted, f1_weighted, _ = precision_recall_fscore_support(
        y_true, y_pred, average="weighted", zero_division=0
    )

    report_dict = classification_report(
        y_true,
        y_pred,
        labels=list(range(num_classes)),
        target_names=ordered_display,
        output_dict=True,
        zero_division=0,
    )
    report_text = classification_report(
        y_true,
        y_pred,
        labels=list(range(num_classes)),
        target_names=ordered_display,
        zero_division=0,
    )
    cm = confusion_matrix(y_true, y_pred, labels=list(range(num_classes)))

    # Confusion Matrix plot
    fig, ax = plt.subplots(figsize=(9, 7))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Greens",
        xticklabels=ordered_display,
        yticklabels=ordered_display,
        linewidths=0.5,
        ax=ax,
    )
    ax.set_title("Indian Hot Chilli Held-Out Test Confusion Matrix", fontsize=12, fontweight="bold")
    ax.set_xlabel("Predicted Class")
    ax.set_ylabel("Actual Class")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    fig.savefig(CHILLI_CM_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Training Curves plot
    hist_data = load_json(CHILLI_HISTORY_PATH)
    hist = hist_data.get("history", {})
    if hist.get("accuracy"):
        epochs = range(1, len(hist["accuracy"]) + 1)
        fig2, axes = plt.subplots(1, 2, figsize=(12, 4.5))
        axes[0].plot(epochs, hist["accuracy"], marker="o", label="Train Acc")
        axes[0].plot(epochs, hist["val_accuracy"], marker="s", label="Val Acc")
        axes[0].set_title("Chilli Training vs. Validation Accuracy")
        axes[0].grid(True, alpha=0.3)
        axes[0].legend()
        axes[1].plot(epochs, hist["loss"], marker="o", label="Train Loss")
        axes[1].plot(epochs, hist["val_loss"], marker="s", label="Val Loss")
        axes[1].set_title("Chilli Training vs. Validation Loss")
        axes[1].grid(True, alpha=0.3)
        axes[1].legend()
        plt.tight_layout()
        fig2.savefig(CHILLI_CURVES_PLOT_PATH, dpi=200, bbox_inches="tight")
        plt.close(fig2)

    metrics = {
        "crop": "Chilli",
        "evaluated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "val_samples": int((manifest_df["split"] == "val").sum()),
        "test_samples": int(len(y_true)),
        "validation_accuracy": float(val_acc),
        "validation_loss": float(val_loss),
        "test_accuracy": test_acc,
        "test_loss": float(test_loss),
        "precision_macro": float(prec_macro),
        "recall_macro": float(rec_macro),
        "f1_macro": float(f1_macro),
        "precision_weighted": float(prec_weighted),
        "recall_weighted": float(rec_weighted),
        "f1_weighted": float(f1_weighted),
        "confusion_matrix": cm.tolist(),
        "class_labels": ordered_display,
        "condition_categories": CHILLI_CONDITION_CATEGORIES,
    }
    save_json(metrics, CHILLI_METRICS_PATH)
    save_json(report_dict, CHILLI_REPORT_PATH)

    print("\n=== CHILLI HELD-OUT TEST EVALUATION ===")
    print(f"Validation Accuracy : {val_acc:.4f} (Loss: {val_loss:.4f})")
    print(f"Test Accuracy       : {test_acc:.4f} (Loss: {test_loss:.4f})")
    print(f"Macro P / R / F1    : {prec_macro:.4f} / {rec_macro:.4f} / {f1_macro:.4f}")
    print(f"Weighted P / R / F1 : {prec_weighted:.4f} / {rec_weighted:.4f} / {f1_weighted:.4f}")
    print("\n" + report_text)
    return metrics


def test_unseen_chilli_samples() -> list[dict[str, Any]]:
    """Run independent CropDiseasePredictor inference on one unseen held-out test image per Chilli class."""
    df = pd.read_csv(CHILLI_MANIFEST_PATH)
    test_df = df[df["split"] == "test"]
    predictor = CropDiseasePredictor(
        model_path=CHILLI_MODEL_PATH,
        class_indices_path=CHILLI_CLASS_INDICES_PATH,
    )
    results: list[dict[str, Any]] = []
    for raw_label, grp in test_df.groupby("raw_label"):
        sample_row = grp.iloc[0]
        img_path = config.BASE_DIR / sample_row["filepath"]
        pred = predictor.predict(img_path, top_k=3)
        cat = CHILLI_CONDITION_CATEGORIES.get(pred["raw_label"], "other")
        entry = {
            "actual_raw_label": str(raw_label),
            "predicted_raw_label": pred["raw_label"],
            "condition_category": cat,
            "confidence": round(float(pred["confidence"]), 4),
            "correct": str(raw_label) == pred["raw_label"],
            "filepath": str(sample_row["filepath"]),
        }
        results.append(entry)
        print(
            f"[UNSEEN CHILLI] Actual={raw_label} | Predicted={pred['raw_label']} "
            f"[{cat}] ({pred['confidence']*100:.1f}%) | Match={entry['correct']}"
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and evaluate Indian Hot Chilli MobileNetV2.")
    parser.add_argument("--eval-only", action="store_true", help="Evaluate saved Chilli model only")
    args = parser.parse_args()

    if not args.eval_only:
        train_chilli()
    evaluate_chilli()
    test_unseen_chilli_samples()


if __name__ == "__main__":
    main()
