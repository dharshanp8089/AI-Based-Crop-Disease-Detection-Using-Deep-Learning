"""
Phase E: Download, Audit, Deduplicate, and Split the RiceLeafBD Rice Leaf Dataset.

Source:
    Mendeley Data DOI: 10.17632/kx9rx8p2mz.1
    Title: RiceLeafBD: A Real-Field Image Dataset for Rice Leaf Disease Detection and Classification in Bangladesh
    Licence: CC BY 4.0 (Creative Commons Attribution 4.0 International)

Rules enforced:
- Downloads ONLY `Original Images.zip` (~474.84 MB) from Mendeley API v1.
- Does NOT train a Rice model or mark Rice as active.
- Preserves CC BY 4.0 source attribution, runs image quality checks, removes exact
  SHA-256 duplicates, groups near-duplicates via perceptual dHash, and creates
  leakage-free 70/15/15 train/val/test splits.
"""

from __future__ import annotations

import json
import shutil
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

import config
from src.data_preprocessing import (
    _assign_near_duplicate_groups,
    _stratified_group_train_val_test_split,
    compute_dhash,
    compute_sha256,
    validate_and_load_image,
)
from src.model_utils import save_json
from utils.image_quality import assess_image_quality

RICE_MENDELEY_ID: str = "kx9rx8p2mz"
RICE_MENDELEY_VERSION: int = 1
RICE_ARCHIVE_FILENAME: str = "Original Images.zip"
RICE_ARCHIVE_DIR: Path = config.DATASET_DIR / "rice_archive"
RICE_RAW_DIR: Path = config.DATASET_DIR / "rice_raw"
RICE_MANIFEST_PATH: Path = config.DATASET_DIR / "rice_splits_manifest.csv"
RICE_SUMMARY_PATH: Path = config.DATASET_DIR / "rice_dataset_summary.json"
RICE_QUALITY_AUDIT_PATH: Path = config.DATASET_DIR / "rice_quality_audit.json"
RICE_ATTRIBUTION_PATH: Path = config.DATASET_DIR / "rice_source_attribution.json"
RICE_CLASS_INDICES_PATH: Path = config.MODELS_DIR / "crop_models" / "rice_class_indices.json"


def _stream_download(url: str, target_path: Path, expected_bytes: int | None = None) -> None:
    """Stream-download a Mendeley asset reliably using requests with flushed progress logs."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists() and expected_bytes and target_path.stat().st_size == expected_bytes:
        print(
            f"[INFO] Using cached verified archive: {target_path.name} ({expected_bytes / (1024 ** 2):.2f} MB)",
            flush=True,
        )
        return

    tmp_path = target_path.with_suffix(target_path.suffix + ".part")
    tmp_path.unlink(missing_ok=True)

    print(f"[INFO] Streaming {target_path.name} via HTTP GET...", flush=True)
    with requests.get(url, stream=True, timeout=(15, 60), allow_redirects=True) as r:
        r.raise_for_status()
        downloaded = 0
        last_reported_mb = 0
        with tmp_path.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 512):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    current_mb = int(downloaded // (25 * 1024 * 1024)) * 25
                    if current_mb >= last_reported_mb + 25:
                        last_reported_mb = current_mb
                        f.flush()
                        print(
                            f"  [DOWNLOAD] {target_path.name}: {downloaded / (1024 ** 2):.1f} MB...",
                            flush=True,
                        )
            f.flush()

    if expected_bytes and tmp_path.stat().st_size != expected_bytes:
        actual = tmp_path.stat().st_size
        raise RuntimeError(
            f"Incomplete download for {target_path.name}: got {actual} bytes, expected {expected_bytes} bytes."
        )

    tmp_path.replace(target_path)
    print(
        f"[INFO] Saved {target_path.name} ({target_path.stat().st_size / (1024 ** 2):.2f} MB)",
        flush=True,
    )


def fetch_and_extract_rice_original() -> Path:
    """Fetch Mendeley metadata, verify CC BY 4.0 license, download Original Images.zip ONLY, and extract."""
    meta_url = f"https://data.mendeley.com/public-api/datasets/{RICE_MENDELEY_ID}?version={RICE_MENDELEY_VERSION}"
    files_url = (
        f"https://data.mendeley.com/public-api/datasets/{RICE_MENDELEY_ID}"
        f"/files?version={RICE_MENDELEY_VERSION}&folder_id=root"
    )

    meta = requests.get(meta_url, timeout=20).json()
    lic = meta.get("data_licence", {})
    if lic.get("short_name") != "CC BY 4.0":
        raise RuntimeError(f"Unexpected Mendeley dataset licence: {lic}")

    contributors = meta.get("contributors", [])
    author_names = [
        f"{c.get('first_name', '').strip()} {c.get('last_name', '').strip()}".strip()
        for c in contributors
    ]

    files = requests.get(files_url, timeout=20).json()
    available_root_files = [
        {"filename": f.get("filename"), "size_bytes": f.get("size")} for f in files if f.get("filename")
    ]
    target_zip = next((f for f in files if f.get("filename") == RICE_ARCHIVE_FILENAME), None)
    if target_zip is None:
        raise RuntimeError(
            f"Could not locate '{RICE_ARCHIVE_FILENAME}' in Mendeley API response. Found: {available_root_files}"
        )

    download_url = (target_zip.get("content_details") or {}).get("download_url")
    if not download_url:
        raise RuntimeError(f"Missing download_url for {RICE_ARCHIVE_FILENAME} in Mendeley API.")

    attribution = {
        "title": str(meta.get("name", "")).strip(),
        "doi": f"10.17632/{RICE_MENDELEY_ID}.{RICE_MENDELEY_VERSION}",
        "repository_url": f"https://data.mendeley.com/datasets/{RICE_MENDELEY_ID}/{RICE_MENDELEY_VERSION}",
        "authors": author_names,
        "licence_short_name": lic.get("short_name"),
        "licence_full_name": lic.get("full_name"),
        "licence_url": lic.get("url"),
        "downloaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "archive_selected": RICE_ARCHIVE_FILENAME,
        "archive_size_mb": round((target_zip.get("size") or 0) / (1024 ** 2), 2),
        "other_root_files_present": available_root_files,
    }
    save_json(attribution, RICE_ATTRIBUTION_PATH)

    zip_path = RICE_ARCHIVE_DIR / RICE_ARCHIVE_FILENAME
    _stream_download(download_url, zip_path, expected_bytes=target_zip.get("size"))

    if RICE_RAW_DIR.exists():
        shutil.rmtree(RICE_RAW_DIR)
    RICE_RAW_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Extracting {zip_path.name} into {RICE_RAW_DIR}...", flush=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(RICE_RAW_DIR)

    return RICE_RAW_DIR


def _discover_class_image_groups(raw_root: Path) -> dict[str, list[Path]]:
    """Discover leaf image folders and group image paths by normalized class folder name."""
    grouped: dict[str, list[Path]] = defaultdict(list)
    for p in sorted(raw_root.rglob("*")):
        if p.is_file() and p.suffix.lower() in config.VALID_IMAGE_EXTENSIONS:
            # Skip macOS resource fork metadata files if any
            if p.name.startswith("._") or "__MACOSX" in p.parts:
                continue
            grouped[p.parent.name.strip()].append(p)
    return dict(sorted(grouped.items(), key=lambda kv: kv[0].lower()))


def _to_raw_label(folder_name: str) -> str:
    cleaned = "_".join(folder_name.strip().split())
    return f"Rice___{cleaned}"


def audit_and_split_rice(raw_root: Path = RICE_RAW_DIR) -> dict[str, Any]:
    """Inspect Rice classes, validate quality, deduplicate, and create leakage-free 70/15/15 splits."""
    class_groups = _discover_class_image_groups(raw_root)
    if not class_groups:
        raise RuntimeError(f"No image class folders found inside {raw_root}")

    class_names = list(class_groups.keys())
    class_to_index = {name: idx for idx, name in enumerate(class_names)}

    raw_counts: dict[str, int] = {}
    corrupt_files: list[str] = []
    blank_files: list[str] = []
    blurry_files: list[str] = []
    exact_duplicates: list[str] = []
    seen_sha256: dict[str, str] = {}
    blur_scores: list[float] = []
    resolutions: set[str] = set()
    records: list[dict[str, Any]] = []
    total_bytes = 0

    print(f"[INFO] Auditing {len(class_names)} discovered Rice classes:", flush=True)
    for folder_name, img_files in class_groups.items():
        img_files = sorted(img_files)
        raw_counts[folder_name] = len(img_files)
        print(f"  - {folder_name}: {len(img_files)} files", flush=True)

        for img_path in img_files:
            total_bytes += img_path.stat().st_size
            rel_str = img_path.relative_to(config.BASE_DIR).as_posix()
            qrep = assess_image_quality(img_path)
            if qrep.is_corrupt or not qrep.is_valid:
                if qrep.is_blank:
                    blank_files.append(rel_str)
                else:
                    corrupt_files.append(rel_str)
                continue

            if qrep.is_blurry:
                blurry_files.append(rel_str)
            blur_scores.append(qrep.blur_score)
            resolutions.add(f"{qrep.width}x{qrep.height}")

            try:
                rgb_img = validate_and_load_image(img_path)
            except ValueError:
                corrupt_files.append(rel_str)
                continue

            sha = compute_sha256(img_path)
            if sha in seen_sha256:
                exact_duplicates.append(rel_str)
                continue
            seen_sha256[sha] = rel_str

            dhash_val = compute_dhash(rgb_img)
            raw_label = _to_raw_label(folder_name)
            records.append(
                {
                    "filepath": rel_str,
                    "folder_name": folder_name,
                    "raw_label": raw_label,
                    "class_index": class_to_index[folder_name],
                    "crop": "Rice",
                    "disease_name": folder_name,
                    "sha256": sha,
                    "dhash": dhash_val,
                }
            )

    group_ids = _assign_near_duplicate_groups(records)
    for rec, gid in zip(records, group_ids):
        rec["group_id"] = gid

    df = pd.DataFrame(records)
    df["split"] = _stratified_group_train_val_test_split(
        df["class_index"].to_numpy(),
        df["group_id"].to_numpy(),
        seed=config.RANDOM_SEED,
    )

    train_g = set(df[df["split"] == "train"]["group_id"])
    val_g = set(df[df["split"] == "val"]["group_id"])
    test_g = set(df[df["split"] == "test"]["group_id"])

    df[["filepath", "raw_label", "class_index", "crop", "disease_name", "split", "group_id", "sha256"]].to_csv(
        RICE_MANIFEST_PATH, index=False
    )

    class_meta: dict[str, Any] = {
        "num_classes": len(class_names),
        "class_to_index": {_to_raw_label(n): i for n, i in class_to_index.items()},
        "index_to_class": {str(i): _to_raw_label(n) for n, i in class_to_index.items()},
        "class_details": {
            _to_raw_label(n): {
                "index": i,
                "crop": "Rice",
                "display_name": n if n.lower().startswith("rice") else f"Rice {n}",
                "original_folder": n,
            }
            for n, i in class_to_index.items()
        },
    }
    RICE_CLASS_INDICES_PATH.parent.mkdir(parents=True, exist_ok=True)
    save_json(class_meta, RICE_CLASS_INDICES_PATH)

    split_counts = df["split"].value_counts().to_dict()
    per_class_splits = df.groupby(["folder_name", "split"]).size().unstack(fill_value=0).to_dict(orient="index")
    counts_vals = list(raw_counts.values())
    imbalance_ratio = round(max(counts_vals) / max(1, min(counts_vals)), 2)

    audit_summary = {
        "crop": "Rice (Oryza sativa)",
        "audited_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source_doi": f"10.17632/{RICE_MENDELEY_ID}.{RICE_MENDELEY_VERSION}",
        "licence": "CC BY 4.0",
        "discovered_classes": class_names,
        "num_classes": len(class_names),
        "total_raw_files": sum(counts_vals),
        "extracted_size_mb": round(total_bytes / (1024 ** 2), 2),
        "corrupt_images_removed": len(corrupt_files),
        "blank_images_removed": len(blank_files),
        "blurry_warnings_count": len(blurry_files),
        "median_blur_score": round(float(np.median(blur_scores)), 2) if blur_scores else 0.0,
        "sample_resolutions": sorted(resolutions)[:10],
        "exact_duplicates_removed": len(exact_duplicates),
        "total_clean_images": int(len(df)),
        "near_duplicate_groups": int(df["group_id"].nunique()),
        "disjoint_group_overlaps": {
            "train_val": len(train_g & val_g),
            "train_test": len(train_g & test_g),
            "val_test": len(val_g & test_g),
        },
        "class_imbalance_ratio_max_min": imbalance_ratio,
        "split_counts": {
            "train": int(split_counts.get("train", 0)),
            "val": int(split_counts.get("val", 0)),
            "test": int(split_counts.get("test", 0)),
        },
        "per_class_raw_counts": raw_counts,
        "per_class_split_counts": per_class_splits,
        "corrupt_samples": corrupt_files[:10],
        "blank_samples": blank_files[:10],
        "exact_duplicate_samples": exact_duplicates[:10],
    }
    save_json(audit_summary, RICE_SUMMARY_PATH)
    save_json(
        {
            "blurry_warnings_count": len(blurry_files),
            "blurry_samples": blurry_files[:15],
            "corrupt_samples": corrupt_files[:15],
            "blank_samples": blank_files[:15],
        },
        RICE_QUALITY_AUDIT_PATH,
    )
    print(json.dumps(audit_summary, indent=2), flush=True)
    return audit_summary


def main() -> None:
    fetch_and_extract_rice_original()
    audit_and_split_rice()


if __name__ == "__main__":
    main()
