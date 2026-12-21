"""
Five-Crop Expansion Registry Helper (Tomato, Potato, Indian Chilli, Rice, Cotton).

Maintains strict separation between trained/evaluated crops and pending crops so
unsupported crops or disease classes are never claimed before actual training and evaluation.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import config

FIVE_CROP_REGISTRY_PATH: Path = config.BASE_DIR / "utils" / "data" / "five_crop_registry.json"


def load_five_crop_registry(registry_path: Path | None = None) -> dict[str, Any]:
    """Load the five-crop registry JSON."""
    path = registry_path or FIVE_CROP_REGISTRY_PATH
    if not path.exists():
        raise FileNotFoundError(f"Five-crop registry file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def get_crop_entry(crop_name: str, registry_path: Path | None = None) -> dict[str, Any] | None:
    """Return registry metadata for one crop (case-insensitive lookup)."""
    crops = load_five_crop_registry(registry_path).get("crops", {})
    for key, val in crops.items():
        if key.lower() == crop_name.strip().lower():
            return val
    return None


def get_trained_crops(registry_path: Path | None = None) -> list[str]:
    """Return list of crop names that currently have a trained & verified model."""
    crops = load_five_crop_registry(registry_path).get("crops", {})
    return [
        name
        for name, meta in crops.items()
        if meta.get("training_status") == "trained" and bool(meta.get("is_active_for_inference"))
    ]


def get_pending_crops(registry_path: Path | None = None) -> list[str]:
    """Return list of target crops not yet activated for live inference."""
    crops = load_five_crop_registry(registry_path).get("crops", {})
    return [
        name
        for name, meta in crops.items()
        if not bool(meta.get("is_active_for_inference"))
    ]


def get_registry_summary_rows(registry_path: Path | None = None) -> list[dict[str, Any]]:
    """Build compact summary rows suitable for UI tables or reporting."""
    crops = load_five_crop_registry(registry_path).get("crops", {})
    rows: list[dict[str, Any]] = []
    for name, meta in crops.items():
        rows.append(
            {
                "crop": name,
                "scientific_name": meta.get("scientific_name", ""),
                "training_status": meta.get("training_status", "pending"),
                "trained_classes_count": len(meta.get("supported_disease_classes", [])),
                "model_path": meta.get("model_path", ""),
                "dataset_licence": meta.get("dataset_licence", ""),
                "download_mb": meta.get("dataset_audit", {}).get("verified_download_mb", 0.0),
            }
        )
    return rows


def get_crop_hosting_info(
    crop_name: str,
    registry_path: Path | None = None,
    manifest_path: Path | None = None,
) -> dict[str, Any] | None:
    """Combine active crop registry details with cloud hosting manifest metadata."""
    from src.model_downloader import get_hosting_entry, load_hosting_manifest

    crop_entry = get_crop_entry(crop_name, registry_path=registry_path)
    if crop_entry is None:
        return None
    manifest = load_hosting_manifest(manifest_path=manifest_path)
    host_entry = get_hosting_entry(crop_name, manifest_path=manifest_path) or {}
    return {
        "crop_name": crop_entry.get("crop_name", crop_name),
        "training_status": crop_entry.get("training_status", "pending"),
        "is_active_for_inference": bool(crop_entry.get("is_active_for_inference", False)),
        "num_classes": len(crop_entry.get("supported_disease_classes", [])),
        "model_path": crop_entry.get("model_path", ""),
        "class_indices_path": crop_entry.get("class_indices_path", ""),
        "model_version": host_entry.get("model_version"),
        "remote_filename": host_entry.get("remote_filename"),
        "file_size_bytes": host_entry.get("file_size_bytes"),
        "sha256": host_entry.get("sha256"),
        "repo_id": manifest.get("recommended_repo_id"),
        "repo_visibility": manifest.get("repo_visibility", "public"),
        "pinned_revision": manifest.get("pinned_revision"),
    }
