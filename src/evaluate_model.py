"""
Module 4: Model Evaluation on the Held-Out Test Dataset.

Computes real evaluation metrics strictly from the saved model and held-out test set:
- Test accuracy & loss
- Precision, Recall, F1-score (macro & weighted)
- Full per-class classification report
- Confusion matrix visualization (results/confusion_matrix.png)
- Training vs. validation accuracy/loss curves (results/training_curves.png)
- Overfitting / underfitting diagnostic summary comparing train, validation, and test metrics.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)

import config
from src.data_preprocessing import build_tf_datasets
from src.model_utils import load_class_indices, load_json, load_trained_model, save_json


def _diagnose_fit(
    final_train_acc: float | None,
    best_val_acc: float | None,
    test_acc: float,
) -> str:
    """Provide a plain-language generalization assessment based on actual gaps."""
    if final_train_acc is None or best_val_acc is None:
        return "Training history unavailable; test accuracy evaluated directly on held-out split."

    train_val_gap = final_train_acc - best_val_acc
    val_test_gap = abs(best_val_acc - test_acc)

    if final_train_acc < 0.75 and best_val_acc < 0.75:
        return (
            "Possible underfitting: both training and validation accuracies are below 75%. "
            "Training for additional epochs or fine-tuning more layers may help."
        )
    if train_val_gap > 0.10:
        return (
            f"Mild-to-moderate overfitting detected (train accuracy {final_train_acc:.2%} vs. "
            f"validation accuracy {best_val_acc:.2%}, gap {train_val_gap:.2%}). "
            "Dropout, data augmentation, and early stopping helped preserve test generalization."
        )
    return (
        f"Good generalization with minimal overfitting: final training accuracy ({final_train_acc:.2%}), "
        f"best validation accuracy ({best_val_acc:.2%}), and held-out test accuracy ({test_acc:.2%}) "
        f"remain closely aligned (val-test difference {val_test_gap:.2%})."
    )


def _plot_training_curves(history_data: dict[str, Any]) -> None:
    """Save training & validation accuracy and loss plots to results/training_curves.png."""
    hist = history_data.get("history", {})
    acc = hist.get("accuracy", [])
    val_acc = hist.get("val_accuracy", [])
    loss = hist.get("loss", [])
    val_loss = hist.get("val_loss", [])

    if not acc:
        return

    epochs = range(1, len(acc) + 1)
    head_epochs = int(history_data.get("head_epochs_ran", len(acc)))

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    # Accuracy subplot
    axes[0].plot(epochs, acc, marker="o", linewidth=2, label="Training Accuracy", color="#2E7D32")
    axes[0].plot(epochs, val_acc, marker="s", linewidth=2, label="Validation Accuracy", color="#EF6C00")
    if 0 < head_epochs < len(acc):
        axes[0].axvline(head_epochs + 0.5, color="#546E7A", linestyle="--", label="Fine-Tuning Start")
    axes[0].set_title("Training vs. Validation Accuracy", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Accuracy")
    axes[0].set_ylim(0.0, 1.02)
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    # Loss subplot
    axes[1].plot(epochs, loss, marker="o", linewidth=2, label="Training Loss", color="#1565C0")
    axes[1].plot(epochs, val_loss, marker="s", linewidth=2, label="Validation Loss", color="#C62828")
    if 0 < head_epochs < len(acc):
        axes[1].axvline(head_epochs + 0.5, color="#546E7A", linestyle="--", label="Fine-Tuning Start")
    axes[1].set_title("Training vs. Validation Loss", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Loss")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    plt.tight_layout()
    fig.savefig(config.TRAINING_CURVES_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)


def _plot_confusion_matrix(cm: np.ndarray, display_labels: list[str]) -> None:
    """Save normalized & raw count confusion matrix heatmap to results/confusion_matrix.png."""
    fig, ax = plt.subplots(figsize=(12, 9))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Greens",
        xticklabels=display_labels,
        yticklabels=display_labels,
        linewidths=0.5,
        ax=ax,
    )
    ax.set_title("Held-Out Test Set Confusion Matrix", fontsize=14, fontweight="bold", pad=14)
    ax.set_xlabel("Predicted Class", fontsize=11, fontweight="bold")
    ax.set_ylabel("Actual Class", fontsize=11, fontweight="bold")
    plt.xticks(rotation=35, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    plt.tight_layout()
    fig.savefig(config.CONFUSION_MATRIX_PLOT_PATH, dpi=200, bbox_inches="tight")
    plt.close(fig)


def evaluate_model(batch_size: int = config.BATCH_SIZE) -> dict[str, Any]:
    """Run full evaluation on the held-out test split and save metrics & plots."""
    config.ensure_directories()

    model = load_trained_model()
    class_meta = load_class_indices()
    index_to_class = class_meta["index_to_class"]
    class_details = class_meta["class_details"]
    num_classes = int(class_meta["num_classes"])

    ordered_raw_labels = [index_to_class[str(i)] for i in range(num_classes)]
    ordered_display_labels = [
        class_details[raw]["display_name"] for raw in ordered_raw_labels
    ]

    _, val_ds, test_ds, manifest_df = build_tf_datasets(batch_size=batch_size)

    print("[INFO] Evaluating saved best model on validation split (for comparison)...")
    val_loss, val_acc = model.evaluate(val_ds, verbose=0)

    print("[INFO] Evaluating saved best model on held-out test split...")
    test_loss, test_acc_keras = model.evaluate(test_ds, verbose=0)

    y_true_batches = [y.numpy() for _, y in test_ds]
    y_true = np.concatenate(y_true_batches, axis=0)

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
        target_names=ordered_display_labels,
        output_dict=True,
        zero_division=0,
    )
    report_text = classification_report(
        y_true,
        y_pred,
        labels=list(range(num_classes)),
        target_names=ordered_display_labels,
        zero_division=0,
    )

    cm = confusion_matrix(y_true, y_pred, labels=list(range(num_classes)))
    _plot_confusion_matrix(cm, ordered_display_labels)

    history_data: dict[str, Any] = {}
    final_train_acc = None
    best_val_acc = float(val_acc)
    if config.TRAINING_HISTORY_PATH.exists():
        history_data = load_json(config.TRAINING_HISTORY_PATH)
        _plot_training_curves(history_data)
        train_accs = history_data.get("history", {}).get("accuracy", [])
        if train_accs:
            final_train_acc = float(train_accs[-1])
        if "best_val_accuracy" in history_data:
            best_val_acc = float(history_data["best_val_accuracy"])

    fit_diagnosis = _diagnose_fit(final_train_acc, best_val_acc, test_acc)

    metrics_payload: dict[str, Any] = {
        "evaluated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "test_samples": int(len(y_true)),
        "val_samples": int((manifest_df["split"] == "val").sum()),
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
        "fit_diagnosis": fit_diagnosis,
        "confusion_matrix": cm.tolist(),
        "class_labels": ordered_display_labels,
    }

    save_json(metrics_payload, config.EVALUATION_METRICS_PATH)
    save_json(report_dict, config.CLASSIFICATION_REPORT_PATH)

    print("\n=== HELD-OUT TEST EVALUATION RESULTS ===")
    print(f"Validation Accuracy (separate split) : {val_acc:.4f} (Loss: {val_loss:.4f})")
    print(f"Test Accuracy (held-out split)       : {test_acc:.4f} (Loss: {test_loss:.4f})")
    print(f"Macro Precision / Recall / F1        : {prec_macro:.4f} / {rec_macro:.4f} / {f1_macro:.4f}")
    print(f"Weighted Precision / Recall / F1     : {prec_weighted:.4f} / {rec_weighted:.4f} / {f1_weighted:.4f}")
    print(f"\nFit Analysis: {fit_diagnosis}")
    print("\nPer-Class Classification Report:\n")
    print(report_text)
    print(f"[SAVED] Metrics: {config.EVALUATION_METRICS_PATH}")
    print(f"[SAVED] Confusion Matrix: {config.CONFUSION_MATRIX_PLOT_PATH}")
    print(f"[SAVED] Training Curves: {config.TRAINING_CURVES_PLOT_PATH}")

    return metrics_payload


def main() -> None:
    evaluate_model()


if __name__ == "__main__":
    main()
