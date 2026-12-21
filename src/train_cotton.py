"""
Phase I: Cotton (SAR-CLD-2024) MobileNetV2 Training, Evaluation & Unseen Testing.

Trains a separate 7-class MobileNetV2 model using the audited, leakage-safe splits
(`dataset/cotton_splits_manifest.csv`) with balanced class weights (for 4.98x imbalance)
and training-only augmentation.

Preserves Tomato, Potato, Chilli, and Rice models completely untouched and keeps
Cotton `is_active_for_inference: false` (`trained_pending_review`) until explicit
user review and approval.

Seven SAR-CLD-2024 classes & category safety:
1. Cotton___Bacterial_Blight        -> infectious_bacterial
2. Cotton___Curl_Virus              -> infectious_viral (NO direct chemical cure)
3. Cotton___Healthy_Leaf            -> healthy (no treatment required)
4. Cotton___Herbicide_Growth_Damage -> abiotic_chemical_injury (non-infectious)
5. Cotton___Leaf_Hopper_Jassids     -> insect_pest_damage (sucking pest damage)
6. Cotton___Leaf_Redding            -> physiological_condition (requires diagnosis)
7. Cotton___Leaf_Variegation        -> variegation_condition (do not assume infectious)
"""

from __future__ import annotations

import argparse
import time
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

COTTON_MANIFEST_PATH: Path = config.DATASET_DIR / "cotton_splits_manifest.csv"
COTTON_MODELS_DIR: Path = config.MODELS_DIR / "crop_models"
COTTON_MODEL_PATH: Path = COTTON_MODELS_DIR / "cotton_mobilenetv2.keras"
COTTON_CLASS_INDICES_PATH: Path = COTTON_MODELS_DIR / "cotton_class_indices.json"
COTTON_MODEL_CONFIG_PATH: Path = COTTON_MODELS_DIR / "cotton_model_config.json"
COTTON_HISTORY_PATH: Path = COTTON_MODELS_DIR / "cotton_training_history.json"

COTTON_RESULTS_DIR: Path = config.RESULTS_DIR / "cotton"
COTTON_METRICS_PATH: Path = COTTON_RESULTS_DIR / "evaluation_metrics.json"
COTTON_REPORT_PATH: Path = COTTON_RESULTS_DIR / "classification_report.json"
COTTON_CM_PLOT_PATH: Path = COTTON_RESULTS_DIR / "confusion_matrix.png"
COTTON_CURVES_PLOT_PATH: Path = COTTON_RESULTS_DIR / "training_curves.png"
COTTON_UNSEEN_PATH: Path = COTTON_RESULTS_DIR / "unseen_predictions.json"

COTTON_CONDITION_METADATA: dict[str, dict[str, Any]] = {
    "Cotton___Bacterial_Blight": {
        "condition_category": "infectious_bacterial",
        "is_infectious": True,
        "safety_note": "Infectious bacterial disease (Xanthomonas citri pv. malvacearum); verify before input use.",
    },
    "Cotton___Curl_Virus": {
        "condition_category": "infectious_viral",
        "is_infectious": True,
        "viral_direct_chemical_cure": False,
        "safety_note": "Viral disease (Cotton Leaf Curl Virus); NO direct chemical cure. Manage whitefly vectors and rogue infected plants.",
    },
    "Cotton___Healthy_Leaf": {
        "condition_category": "healthy",
        "is_infectious": False,
        "safety_note": "Healthy cotton foliage; no chemical or therapeutic treatment required.",
    },
    "Cotton___Herbicide_Growth_Damage": {
        "condition_category": "abiotic_chemical_injury",
        "is_infectious": False,
        "safety_note": "Abiotic herbicide drift/phytotoxicity injury; do NOT prescribe fungicides or antibiotics.",
    },
    "Cotton___Leaf_Hopper_Jassids": {
        "condition_category": "insect_pest_damage",
        "is_infectious": False,
        "safety_note": "Sucking pest injury caused by cotton leafhoppers/jassids; scout pest population against ETL before control.",
    },
    "Cotton___Leaf_Redding": {
        "condition_category": "physiological_condition",
        "is_infectious": False,
        "safety_note": "Physiological leaf reddening (commonly nutrient/magnesium/waterlogging/jassid stress); requires field diagnosis rather than blind antimicrobial sprays.",
    },
    "Cotton___Leaf_Variegation": {
        "condition_category": "variegation_condition",
        "is_infectious": False,
        "safety_note": "Leaf variegation pattern (genetic, chlorophyll/physiological, or stress-associated); do NOT assume infectious bacterial/fungal spread without KVK verification.",
    },
}


def _enrich_cotton_class_indices() -> dict[str, Any]:
    """Attach explicit agricultural category and safety metadata to cotton_class_indices.json."""
    meta = load_class_indices(COTTON_CLASS_INDICES_PATH)
    for raw_lbl, details in meta.get("class_details", {}).items():
        extra = COTTON_CONDITION_METADATA.get(raw_lbl, {})
        details.update(extra)
    save_json(meta, COTTON_CLASS_INDICES_PATH)
    return meta


def train_cotton(
    epochs_head: int = config.EPOCHS_HEAD,
    epochs_finetune: int = 6,
    batch_size: int = config.BATCH_SIZE,
) -> dict[str, Any]:
    """Train and save the separate 7-class Cotton MobileNetV2 model."""
    import tensorflow as tf

    if not COTTON_MANIFEST_PATH.exists():
        raise FileNotFoundError(
            f"Cotton splits manifest not found at {COTTON_MANIFEST_PATH}. Run `python -m src.prepare_cotton` first."
        )

    COTTON_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    tf.keras.utils.set_random_seed(config.RANDOM_SEED)

    class_meta = _enrich_cotton_class_indices()
    num_classes = int(class_meta["num_classes"])

    train_ds, val_ds, _, manifest_df = build_tf_datasets(
        manifest_path=COTTON_MANIFEST_PATH,
        batch_size=batch_size,
    )
    train_df = manifest_df[manifest_df["split"] == "train"]
    class_weights = _compute_balanced_class_weights(train_df["class_index"].to_numpy())
    print("[INFO] Cotton balanced class weights (addressing 4.98x imbalance):", class_weights, flush=True)

    model, base_model = build_mobilenetv2_model(num_classes=num_classes)
    model._name = "CottonDiseaseMobileNetV2"

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=config.LEARNING_RATE_HEAD),
        loss=tf.keras.losses.SparseCategoricalCrossentropy(),
        metrics=["accuracy"],
    )

    checkpoint_cb = tf.keras.callbacks.ModelCheckpoint(
        filepath=str(COTTON_MODEL_PATH),
        monitor="val_loss",
        mode="min",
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

    print(f"\n[COTTON STAGE 1] Feature extraction for up to {epochs_head} epochs...", flush=True)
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

    fine_tune_from_layer = 130
    fine_tune_lr = 3e-5
    if epochs_finetune > 0:
        base_model.trainable = True
        for layer in base_model.layers[:fine_tune_from_layer]:
            layer.trainable = False
        for layer in base_model.layers:
            if isinstance(layer, tf.keras.layers.BatchNormalization):
                layer.trainable = False

        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=fine_tune_lr),
            loss=tf.keras.losses.SparseCategoricalCrossentropy(),
            metrics=["accuracy"],
        )
        early_stop_ft = tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=3,
            restore_best_weights=True,
            verbose=1,
        )

        print(f"\n[COTTON STAGE 2] Gentle fine-tuning (layer>={fine_tune_from_layer}) for up to {epochs_finetune} epochs...", flush=True)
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
        "crop": "Cotton",
        "head_epochs_ran": head_epochs_ran,
        "total_epochs_ran": len(merged_history["accuracy"]),
        "history": merged_history,
        "best_val_accuracy": max(merged_history["val_accuracy"]) if merged_history["val_accuracy"] else 0.0,
        "best_val_loss": min(merged_history["val_loss"]) if merged_history["val_loss"] else 0.0,
    }
    save_json(history_payload, COTTON_HISTORY_PATH)

    model_size_mb = round(COTTON_MODEL_PATH.stat().st_size / (1024 ** 2), 2) if COTTON_MODEL_PATH.exists() else 0.0
    total_params = int(model.count_params())

    model_cfg = {
        "crop": "Cotton",
        "dataset_doi": "10.17632/b3jy2p6k8w.2",
        "backbone": config.BACKBONE_NAME,
        "input_shape": list(config.INPUT_SHAPE),
        "normalization_mode": config.NORMALIZATION_MODE,
        "num_classes": num_classes,
        "batch_size": batch_size,
        "epochs_head_configured": epochs_head,
        "epochs_finetune_configured": epochs_finetune,
        "head_epochs_ran": head_epochs_ran,
        "total_epochs_ran": len(merged_history["accuracy"]),
        "learning_rate_head": config.LEARNING_RATE_HEAD,
        "learning_rate_finetune": fine_tune_lr,
        "fine_tune_at_layer": fine_tune_from_layer,
        "checkpoint_monitor": "val_loss",
        "random_seed": config.RANDOM_SEED,
        "class_weighted": True,
        "class_weights": class_weights,
        "training_only_augmentation": True,
        "total_parameters": total_params,
        "model_size_mb": model_size_mb,
        "condition_categories": {k: v["condition_category"] for k, v in COTTON_CONDITION_METADATA.items()},
        "model_path": str(COTTON_MODEL_PATH.relative_to(config.BASE_DIR).as_posix()),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_json(model_cfg, COTTON_MODEL_CONFIG_PATH)
    return model_cfg


def _measure_single_image_latency(predictor: CropDiseasePredictor, image_paths: list[Path]) -> dict[str, float]:
    """Measure steady-state per-image inference latency after warmup."""
    if not image_paths:
        return {"warmup_ms": 0.0, "mean_ms": 0.0, "p95_ms": 0.0}
    t0 = time.perf_counter()
    predictor.predict(image_paths[0], top_k=3)
    warmup_ms = (time.perf_counter() - t0) * 1000.0

    timings: list[float] = []
    for p in image_paths[:20]:
        s = time.perf_counter()
        predictor.predict(p, top_k=3)
        timings.append((time.perf_counter() - s) * 1000.0)
    return {
        "warmup_ms": round(warmup_ms, 2),
        "mean_ms": round(float(np.mean(timings)), 2),
        "p95_ms": round(float(np.percentile(timings, 95)), 2),
        "samples_timed": len(timings),
    }


def evaluate_cotton(batch_size: int = config.BATCH_SIZE) -> dict[str, Any]:
    """Evaluate saved Cotton MobileNetV2 model on validation and held-out test splits."""
    COTTON_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    model = load_trained_model(COTTON_MODEL_PATH)
    class_meta = load_class_indices(COTTON_CLASS_INDICES_PATH)

    num_classes = int(class_meta["num_classes"])
    index_to_class = class_meta["index_to_class"]
    class_details = class_meta["class_details"]
    ordered_raw = [index_to_class[str(i)] for i in range(num_classes)]
    ordered_display = [class_details[raw]["display_name"] for raw in ordered_raw]

    _, val_ds, test_ds, manifest_df = build_tf_datasets(
        manifest_path=COTTON_MANIFEST_PATH,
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
    fig, ax = plt.subplots(figsize=(10, 8))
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
    ax.set_title("Cotton (SAR-CLD-2024) Held-Out Test Confusion Matrix", fontsize=12, fontweight="bold")
    ax.set_xlabel("Predicted Class")
    ax.set_ylabel("Actual Class")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    fig.savefig(COTTON_CM_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Training Curves plot
    hist_data = load_json(COTTON_HISTORY_PATH)
    hist = hist_data.get("history", {})
    if hist.get("accuracy"):
        epochs = range(1, len(hist["accuracy"]) + 1)
        fig2, axes = plt.subplots(1, 2, figsize=(12, 4.5))
        axes[0].plot(epochs, hist["accuracy"], marker="o", label="Train Acc")
        axes[0].plot(epochs, hist["val_accuracy"], marker="s", label="Val Acc")
        axes[0].set_title("Cotton Training vs. Validation Accuracy")
        axes[0].grid(True, alpha=0.3)
        axes[0].legend()
        axes[1].plot(epochs, hist["loss"], marker="o", label="Train Loss")
        axes[1].plot(epochs, hist["val_loss"], marker="s", label="Val Loss")
        axes[1].set_title("Cotton Training vs. Validation Loss")
        axes[1].grid(True, alpha=0.3)
        axes[1].legend()
        plt.tight_layout()
        fig2.savefig(COTTON_CURVES_PLOT_PATH, dpi=200, bbox_inches="tight")
        plt.close(fig2)

    # Benchmark model size and inference latency
    predictor = CropDiseasePredictor(
        model_path=COTTON_MODEL_PATH,
        class_indices_path=COTTON_CLASS_INDICES_PATH,
    )
    predictor.load()
    test_paths = [
        config.BASE_DIR / fp for fp in manifest_df[manifest_df["split"] == "test"]["filepath"].tolist()
    ]
    latency = _measure_single_image_latency(predictor, test_paths)
    model_size_mb = round(COTTON_MODEL_PATH.stat().st_size / (1024 ** 2), 2)

    metrics = {
        "crop": "Cotton",
        "evaluated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "train_samples": int((manifest_df["split"] == "train").sum()),
        "val_samples": int((manifest_df["split"] == "val").sum()),
        "test_samples": int(len(y_true)),
        "final_train_accuracy": float(hist.get("accuracy", [0.0])[-1]),
        "final_train_loss": float(hist.get("loss", [0.0])[-1]),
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
        "model_size_mb": model_size_mb,
        "total_parameters": int(model.count_params()),
        "inference_latency_ms": latency,
        "condition_categories": {k: v["condition_category"] for k, v in COTTON_CONDITION_METADATA.items()},
    }
    save_json(metrics, COTTON_METRICS_PATH)
    save_json(report_dict, COTTON_REPORT_PATH)

    print("\n=== COTTON HELD-OUT TEST EVALUATION ===")
    print(f"Model Size / Params : {model_size_mb} MB / {int(model.count_params()):,}")
    print(f"Latency (mean/p95)  : {latency['mean_ms']} ms / {latency['p95_ms']} ms (warmup {latency['warmup_ms']} ms)")
    print(f"Validation Accuracy : {val_acc:.4f} (Loss: {val_loss:.4f})")
    print(f"Test Accuracy       : {test_acc:.4f} (Loss: {test_loss:.4f})")
    print(f"Macro P / R / F1    : {prec_macro:.4f} / {rec_macro:.4f} / {f1_macro:.4f}")
    print(f"Weighted P / R / F1 : {prec_weighted:.4f} / {rec_weighted:.4f} / {f1_weighted:.4f}")
    print("\n" + report_text, flush=True)
    return metrics


def test_unseen_cotton_samples(samples_per_class: int = 2) -> list[dict[str, Any]]:
    """Run independent CropDiseasePredictor inference on unseen held-out test images per Cotton class."""
    df = pd.read_csv(COTTON_MANIFEST_PATH)
    test_df = df[df["split"] == "test"]
    predictor = CropDiseasePredictor(
        model_path=COTTON_MODEL_PATH,
        class_indices_path=COTTON_CLASS_INDICES_PATH,
    )
    results: list[dict[str, Any]] = []
    for raw_label, grp in test_df.groupby("raw_label"):
        for _, sample_row in grp.head(samples_per_class).iterrows():
            img_path = config.BASE_DIR / sample_row["filepath"]
            pred = predictor.predict(img_path, top_k=3)
            cat = COTTON_CONDITION_METADATA.get(pred["raw_label"], {}).get("condition_category", "other")
            entry = {
                "actual_raw_label": str(raw_label),
                "predicted_raw_label": pred["raw_label"],
                "condition_category": cat,
                "confidence": round(float(pred["confidence"]), 4),
                "confidence_tier": pred.get("confidence_tier", ""),
                "correct": str(raw_label) == pred["raw_label"],
                "filepath": str(sample_row["filepath"]),
            }
            results.append(entry)
            print(
                f"[UNSEEN COTTON] Actual={raw_label} | Predicted={pred['raw_label']} "
                f"[{cat}] ({pred['confidence']*100:.1f}%) | Match={entry['correct']}",
                flush=True,
            )
    save_json({"samples": results, "total": len(results), "matched": sum(1 for r in results if r["correct"])}, COTTON_UNSEEN_PATH)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and evaluate SAR-CLD-2024 Cotton MobileNetV2.")
    parser.add_argument("--eval-only", action="store_true", help="Evaluate saved Cotton model only")
    args = parser.parse_args()

    if not args.eval_only:
        train_cotton()
    evaluate_cotton()
    test_unseen_cotton_samples()


if __name__ == "__main__":
    main()
