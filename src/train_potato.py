"""
Phase 3 & Phase 4: Potato Leaf Disease Dataset Preparation, Quality Audit, Training & Evaluation.

Preserves all existing Tomato dataset, model, and evaluation artifacts untouched.
Outputs strictly to:
- dataset/potato_raw/
- dataset/potato_splits_manifest.csv
- dataset/potato_dataset_summary.json
- dataset/potato_quality_audit.json
- models/crop_models/potato_mobilenetv2.keras
- models/crop_models/potato_class_indices.json
- models/crop_models/potato_model_config.json
- models/crop_models/potato_training_history.json
- results/potato/evaluation_metrics.json
- results/potato/classification_report.json
- results/potato/confusion_matrix.png
- results/potato/training_curves.png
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
from src.data_preprocessing import (
    build_tf_datasets,
    download_plantvillage_crops,
    prepare_dataset,
)
from src.model_utils import build_mobilenetv2_model, load_class_indices, load_json, load_trained_model, save_json
from src.predict import CropDiseasePredictor
from src.train_model import _compute_balanced_class_weights
from utils.image_quality import assess_image_quality

POTATO_RAW_DIR: Path = config.DATASET_DIR / "potato_raw"
POTATO_MANIFEST_PATH: Path = config.DATASET_DIR / "potato_splits_manifest.csv"
POTATO_SUMMARY_PATH: Path = config.DATASET_DIR / "potato_dataset_summary.json"
POTATO_QUALITY_AUDIT_PATH: Path = config.DATASET_DIR / "potato_quality_audit.json"

POTATO_MODELS_DIR: Path = config.MODELS_DIR / "crop_models"
POTATO_MODEL_PATH: Path = POTATO_MODELS_DIR / "potato_mobilenetv2.keras"
POTATO_CLASS_INDICES_PATH: Path = POTATO_MODELS_DIR / "potato_class_indices.json"
POTATO_PREPROCESSING_CFG_PATH: Path = POTATO_MODELS_DIR / "potato_preprocessing_config.json"
POTATO_MODEL_CONFIG_PATH: Path = POTATO_MODELS_DIR / "potato_model_config.json"
POTATO_HISTORY_PATH: Path = POTATO_MODELS_DIR / "potato_training_history.json"

POTATO_RESULTS_DIR: Path = config.RESULTS_DIR / "potato"
POTATO_METRICS_PATH: Path = POTATO_RESULTS_DIR / "evaluation_metrics.json"
POTATO_REPORT_PATH: Path = POTATO_RESULTS_DIR / "classification_report.json"
POTATO_CM_PLOT_PATH: Path = POTATO_RESULTS_DIR / "confusion_matrix.png"
POTATO_CURVES_PLOT_PATH: Path = POTATO_RESULTS_DIR / "training_curves.png"


def run_potato_quality_audit(raw_dir: Path = POTATO_RAW_DIR) -> dict[str, Any]:
    """Audit downloaded Potato images using utils.image_quality before training."""
    total_files = 0
    total_bytes = 0
    corrupt_files: list[str] = []
    blank_files: list[str] = []
    blurry_files: list[str] = []
    blur_scores: list[float] = []
    per_class: dict[str, dict[str, Any]] = {}

    for folder in sorted(raw_dir.iterdir()):
        if not folder.is_dir():
            continue
        cls_files = [
            p for p in sorted(folder.iterdir())
            if p.is_file() and p.suffix.lower() in config.VALID_IMAGE_EXTENSIONS
        ]
        cls_bytes = sum(p.stat().st_size for p in cls_files)
        total_files += len(cls_files)
        total_bytes += cls_bytes

        cls_corrupt = 0
        cls_blank = 0
        cls_blurry = 0
        for img_path in cls_files:
            rep = assess_image_quality(img_path)
            if rep.is_corrupt:
                cls_corrupt += 1
                corrupt_files.append(str(img_path.relative_to(config.BASE_DIR)))
            if rep.is_blank:
                cls_blank += 1
                blank_files.append(str(img_path.relative_to(config.BASE_DIR)))
            if rep.is_blurry:
                cls_blurry += 1
                blurry_files.append(str(img_path.relative_to(config.BASE_DIR)))
            if rep.blur_score > 0:
                blur_scores.append(rep.blur_score)

        per_class[folder.name] = {
            "files": len(cls_files),
            "size_mb": round(cls_bytes / (1024 ** 2), 2),
            "corrupt": cls_corrupt,
            "blank": cls_blank,
            "blurry_warnings": cls_blurry,
        }

    audit = {
        "audited_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_files": total_files,
        "total_size_mb": round(total_bytes / (1024 ** 2), 2),
        "corrupt_count": len(corrupt_files),
        "blank_count": len(blank_files),
        "blurry_warning_count": len(blurry_files),
        "median_blur_score": round(float(np.median(blur_scores)), 2) if blur_scores else 0.0,
        "per_class": per_class,
        "corrupt_samples": corrupt_files[:10],
        "blank_samples": blank_files[:10],
    }
    save_json(audit, POTATO_QUALITY_AUDIT_PATH)
    return audit


def train_potato(
    epochs_head: int = config.EPOCHS_HEAD,
    epochs_finetune: int = config.EPOCHS_FINETUNE,
    batch_size: int = config.BATCH_SIZE,
) -> dict[str, Any]:
    """Train and save the separate Potato MobileNetV2 model."""
    import tensorflow as tf

    POTATO_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    tf.keras.utils.set_random_seed(config.RANDOM_SEED)

    class_meta = load_class_indices(POTATO_CLASS_INDICES_PATH)
    num_classes = int(class_meta["num_classes"])

    train_ds, val_ds, _, manifest_df = build_tf_datasets(
        manifest_path=POTATO_MANIFEST_PATH,
        batch_size=batch_size,
    )
    train_df = manifest_df[manifest_df["split"] == "train"]
    class_weights = _compute_balanced_class_weights(train_df["class_index"].to_numpy())
    print("[INFO] Potato balanced class weights:", class_weights)

    model, base_model = build_mobilenetv2_model(num_classes=num_classes)
    model._name = "PotatoDiseaseMobileNetV2"

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=config.LEARNING_RATE_HEAD),
        loss=tf.keras.losses.SparseCategoricalCrossentropy(),
        metrics=["accuracy"],
    )

    checkpoint_cb = tf.keras.callbacks.ModelCheckpoint(
        filepath=str(POTATO_MODEL_PATH),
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

    print(f"\n[POTATO STAGE 1] Feature extraction for up to {epochs_head} epochs...")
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

        print(f"\n[POTATO STAGE 2] Fine-tuning top MobileNetV2 layers for up to {epochs_finetune} epochs...")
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
        "crop": "Potato",
        "head_epochs_ran": head_epochs_ran,
        "total_epochs_ran": len(merged_history["accuracy"]),
        "history": merged_history,
        "best_val_accuracy": max(merged_history["val_accuracy"]) if merged_history["val_accuracy"] else 0.0,
        "best_val_loss": min(merged_history["val_loss"]) if merged_history["val_loss"] else 0.0,
    }
    save_json(history_payload, POTATO_HISTORY_PATH)

    model_cfg = {
        "crop": "Potato",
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
        "model_path": str(POTATO_MODEL_PATH.relative_to(config.BASE_DIR).as_posix()),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_json(model_cfg, POTATO_MODEL_CONFIG_PATH)
    return model_cfg


def evaluate_potato(batch_size: int = config.BATCH_SIZE) -> dict[str, Any]:
    """Evaluate saved Potato MobileNetV2 model on validation and held-out test splits."""
    POTATO_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    model = load_trained_model(POTATO_MODEL_PATH)
    class_meta = load_class_indices(POTATO_CLASS_INDICES_PATH)

    num_classes = int(class_meta["num_classes"])
    index_to_class = class_meta["index_to_class"]
    class_details = class_meta["class_details"]
    ordered_raw = [index_to_class[str(i)] for i in range(num_classes)]
    ordered_display = [class_details[raw]["display_name"] for raw in ordered_raw]

    _, val_ds, test_ds, manifest_df = build_tf_datasets(
        manifest_path=POTATO_MANIFEST_PATH,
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

    # Plot Confusion Matrix
    fig, ax = plt.subplots(figsize=(7, 5.5))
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
    ax.set_title("Potato Held-Out Test Confusion Matrix", fontsize=12, fontweight="bold")
    ax.set_xlabel("Predicted Class")
    ax.set_ylabel("Actual Class")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    fig.savefig(POTATO_CM_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Plot Training Curves
    hist_data = load_json(POTATO_HISTORY_PATH)
    hist = hist_data.get("history", {})
    if hist.get("accuracy"):
        epochs = range(1, len(hist["accuracy"]) + 1)
        fig2, axes = plt.subplots(1, 2, figsize=(12, 4.5))
        axes[0].plot(epochs, hist["accuracy"], marker="o", label="Train Acc")
        axes[0].plot(epochs, hist["val_accuracy"], marker="s", label="Val Acc")
        axes[0].set_title("Potato Training vs. Validation Accuracy")
        axes[0].grid(True, alpha=0.3)
        axes[0].legend()
        axes[1].plot(epochs, hist["loss"], marker="o", label="Train Loss")
        axes[1].plot(epochs, hist["val_loss"], marker="s", label="Val Loss")
        axes[1].set_title("Potato Training vs. Validation Loss")
        axes[1].grid(True, alpha=0.3)
        axes[1].legend()
        plt.tight_layout()
        fig2.savefig(POTATO_CURVES_PLOT_PATH, dpi=200, bbox_inches="tight")
        plt.close(fig2)

    metrics = {
        "crop": "Potato",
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
    }
    save_json(metrics, POTATO_METRICS_PATH)
    save_json(report_dict, POTATO_REPORT_PATH)

    print("\n=== POTATO HELD-OUT TEST EVALUATION ===")
    print(f"Validation Accuracy : {val_acc:.4f} (Loss: {val_loss:.4f})")
    print(f"Test Accuracy       : {test_acc:.4f} (Loss: {test_loss:.4f})")
    print(f"Macro P / R / F1    : {prec_macro:.4f} / {rec_macro:.4f} / {f1_macro:.4f}")
    print("\n" + report_text)
    return metrics


def test_unseen_potato_samples() -> list[dict[str, Any]]:
    """Run independent CropDiseasePredictor inference on one unseen test image per Potato class."""
    df = pd.read_csv(POTATO_MANIFEST_PATH)
    test_df = df[df["split"] == "test"]
    predictor = CropDiseasePredictor(
        model_path=POTATO_MODEL_PATH,
        class_indices_path=POTATO_CLASS_INDICES_PATH,
    )
    results: list[dict[str, Any]] = []
    for raw_label, grp in test_df.groupby("raw_label"):
        sample_row = grp.iloc[0]
        img_path = config.BASE_DIR / sample_row["filepath"]
        pred = predictor.predict(img_path, top_k=3)
        entry = {
            "actual_raw_label": str(raw_label),
            "predicted_raw_label": pred["raw_label"],
            "predicted_disease": pred["predicted_disease"],
            "confidence": round(float(pred["confidence"]), 4),
            "correct": str(raw_label) == pred["raw_label"],
            "filepath": str(sample_row["filepath"]),
        }
        results.append(entry)
        print(
            f"[UNSEEN TEST] Actual={raw_label} | Predicted={pred['raw_label']} "
            f"({pred['confidence']*100:.1f}%) | Match={entry['correct']}"
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Download, prepare, train, and evaluate Potato MobileNetV2.")
    parser.add_argument("--skip-download", action="store_true", help="Skip download if dataset/potato_raw exists")
    parser.add_argument("--eval-only", action="store_true", help="Run evaluation & unseen sample check on saved model")
    args = parser.parse_args()

    if not args.eval_only:
        if not args.skip_download:
            download_plantvillage_crops(target_raw_dir=POTATO_RAW_DIR, crops=("Potato",), max_workers=24)

        audit = run_potato_quality_audit(POTATO_RAW_DIR)
        print(f"[QUALITY AUDIT] Files={audit['total_files']}, Size={audit['total_size_mb']} MB, Corrupt={audit['corrupt_count']}, Blank={audit['blank_count']}, BlurryWarnings={audit['blurry_warning_count']}")

        prepare_dataset(
            raw_dir=POTATO_RAW_DIR,
            active_crops=("Potato",),
            manifest_path=POTATO_MANIFEST_PATH,
            summary_path=POTATO_SUMMARY_PATH,
            class_indices_path=POTATO_CLASS_INDICES_PATH,
            preprocessing_config_path=POTATO_PREPROCESSING_CFG_PATH,
        )
        train_potato()

    evaluate_potato()
    test_unseen_potato_samples()


if __name__ == "__main__":
    main()
