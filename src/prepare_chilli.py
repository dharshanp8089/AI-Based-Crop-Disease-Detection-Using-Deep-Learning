"""
Phase B: Download, Audit, Deduplicate, and Split the Indian Hot Chilli Leaf Dataset.

Source:
    Mendeley Data DOI: 10.17632/ymt8k9bjkn.3
    Title: Image Dataset on Chili Leaf Diseases in the Krishna River Basin of the Deccan Plateau, India
    Licence: CC BY 4.0 (Creative Commons Attribution 4.0 International)

Rules enforced:
- Downloads ONLY `Chili Leaf Disease Original Dataset.zip` (~501.47 MB) + `Metadata.csv`.
- Explicitly skips `Chili Leaf Disease Augmented Dataset.zip` (4,552.10 MB) to avoid bloat
  and train/val/test leakage from pre-augmented duplicates.
- Does NOT train a Chilli model or mark Chilli as active.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import zipfile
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

CHILLI_MENDELEY_ID: str = "ymt8k9bjkn"
CHILLI_MENDELEY_VERSION: int = 3
CHILLI_ARCHIVE_DIR: Path = config.DATASET_DIR / "chilli_archive"
CHILLI_RAW_DIR: Path = config.DATASET_DIR / "chilli_raw"
CHILLI_MANIFEST_PATH: Path = config.DATASET_DIR / "chilli_splits_manifest.csv"
CHILLI_SUMMARY_PATH: Path = config.DATASET_DIR / "chilli_dataset_summary.json"
CHILLI_QUALITY_AUDIT_PATH: Path = config.DATASET_DIR / "chilli_quality_audit.json"
CHILLI_ATTRIBUTION_PATH: Path = config.DATASET_DIR / "chilli_source_attribution.json"
CHILLI_CLASS_INDICES_PATH: Path = config.MODELS_DIR / "crop_models" / "chilli_class_indices.json"


def _stream_download(url: str, target_path: Path, expected_bytes: int | None = None) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists() and expected_bytes and target_path.stat().st_size == expected_bytes:
        print(f"[INFO] Using cached verified archive: {target_path.name} ({expected_bytes/(1024**2):.2f} MB)", flush=True)
        return

    tmp_path = target_path.with_suffix(target_path.suffix + ".part")
    if tmp_path.exists() and expected_bytes and tmp_path.stat().st_size > expected_bytes:
        tmp_path.unlink(missing_ok=True)

    curl_exe = shutil.which("curl.exe") or shutil.which("curl")
    if curl_exe:
        print(f"[INFO] Downloading {target_path.name} via native curl (resumable)...", flush=True)
        proc = subprocess.run(
            [curl_exe, "-L", "--fail", "--retry", "5", "--retry-delay", "2", "-C", "-", "-sS", "-o", str(tmp_path), url],
            check=False,
        )
        if proc.returncode == 0 and tmp_path.exists() and (not expected_bytes or tmp_path.stat().st_size == expected_bytes):
            tmp_path.replace(target_path)
            print(f"[INFO] Saved {target_path.name} ({target_path.stat().st_size/(1024**2):.2f} MB)", flush=True)
            return
        print(f"[WARN] curl exited with code {proc.returncode}; falling back to Python streaming...", flush=True)

    with requests.get(url, stream=True, timeout=(15, 60), allow_redirects=True) as r:
        r.raise_for_status()
        downloaded = 0
        with tmp_path.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 512):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if downloaded % (50 * 1024 * 1024) < len(chunk):
                        f.flush()
                        print(f"  [DOWNLOAD] {target_path.name}: {downloaded/(1024**2):.1f} MB...", flush=True)
    tmp_path.replace(target_path)
    print(f"[INFO] Saved {target_path.name} ({target_path.stat().st_size/(1024**2):.2f} MB)", flush=True)


def fetch_and_extract_chilli_original() -> Path:
    """Fetch metadata, verify CC BY 4.0 license, download Original Dataset zip ONLY, and extract."""
    meta_url = f"https://data.mendeley.com/public-api/datasets/{CHILLI_MENDELEY_ID}?version={CHILLI_MENDELEY_VERSION}"
    files_url = (
        f"https://data.mendeley.com/public-api/datasets/{CHILLI_MENDELEY_ID}"
        f"/files?version={CHILLI_MENDELEY_VERSION}&folder_id=root"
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

    attribution = {
        "title": str(meta.get("name", "")).strip(),
        "doi": f"10.17632/{CHILLI_MENDELEY_ID}.{CHILLI_MENDELEY_VERSION}",
        "repository_url": f"https://data.mendeley.com/datasets/{CHILLI_MENDELEY_ID}/{CHILLI_MENDELEY_VERSION}",
        "authors": author_names,
        "licence_short_name": lic.get("short_name"),
        "licence_full_name": lic.get("full_name"),
        "licence_url": lic.get("url"),
        "downloaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "archive_selected": "Chili Leaf Disease Original Dataset.zip",
        "excluded_archive": "Chili Leaf Disease Augmented Dataset.zip (skipped intentionally)",
    }
    save_json(attribution, CHILLI_ATTRIBUTION_PATH)

    files = requests.get(files_url, timeout=20).json()
    target_zip = next(
        (f for f in files if f.get("filename") == "Chili Leaf Disease Original Dataset.zip"),
        None,
    )
    if target_zip is None:
        raise RuntimeError("Could not locate 'Chili Leaf Disease Original Dataset.zip' in Mendeley API response.")

    download_url = (target_zip.get("content_details") or {}).get("download_url")
    if not download_url:
        raise RuntimeError("Missing download_url for Original Dataset zip in Mendeley API.")

    zip_path = CHILLI_ARCHIVE_DIR / "Chili Leaf Disease Original Dataset.zip"
    _stream_download(download_url, zip_path, expected_bytes=target_zip.get("size"))

    meta_csv = next((f for f in files if f.get("filename") == "Metadata.csv"), None)
    if meta_csv and (meta_csv.get("content_details") or {}).get("download_url"):
        _stream_download(
            meta_csv["content_details"]["download_url"],
            CHILLI_ARCHIVE_DIR / "Metadata.csv",
            expected_bytes=meta_csv.get("size"),
        )

    if CHILLI_RAW_DIR.exists():
        shutil.rmtree(CHILLI_RAW_DIR)
    CHILLI_RAW_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Extracting {zip_path.name} into {CHILLI_RAW_DIR}...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(CHILLI_RAW_DIR)

    return CHILLI_RAW_DIR


def _discover_leaf_class_dirs(raw_root: Path) -> list[Path]:
    """Find deepest folders directly containing image files (handles wrapper subdirectories cleanly)."""
    class_dirs: set[Path] = set()
    for p in raw_root.rglob("*"):
        if p.is_file() and p.suffix.lower() in config.VALID_IMAGE_EXTENSIONS:
            class_dirs.add(p.parent)
    return sorted(class_dirs, key=lambda d: d.name.lower())


def audit_and_split_chilli(raw_root: Path = CHILLI_RAW_DIR) -> dict[str, Any]:
    """Inspect classes, validate quality, deduplicate, and create leakage-free 70/15/15 splits."""
    class_dirs = _discover_leaf_class_dirs(raw_root)
    if not class_dirs:
        raise RuntimeError(f"No image class folders found inside {raw_root}")

    class_names = [d.name for d in class_dirs]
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

    print(f"[INFO] Auditing {len(class_dirs)} discovered Indian Chilli classes:")
    for folder in class_dirs:
        img_files = [
            f for f in sorted(folder.iterdir())
            if f.is_file() and f.suffix.lower() in config.VALID_IMAGE_EXTENSIONS
        ]
        raw_counts[folder.name] = len(img_files)
        print(f"  - {folder.name}: {len(img_files)} files")

        for img_path in img_files:
            total_bytes += img_path.stat().st_size
            qrep = assess_image_quality(img_path)
            if qrep.is_corrupt or not qrep.is_valid:
                if qrep.is_blank:
                    blank_files.append(str(img_path.relative_to(config.BASE_DIR)))
                else:
                    corrupt_files.append(str(img_path.relative_to(config.BASE_DIR)))
                continue

            if qrep.is_blurry:
                blurry_files.append(str(img_path.relative_to(config.BASE_DIR)))
            blur_scores.append(qrep.blur_score)
            resolutions.add(f"{qrep.width}x{qrep.height}")

            try:
                rgb_img = validate_and_load_image(img_path)
            except ValueError:
                corrupt_files.append(str(img_path.relative_to(config.BASE_DIR)))
                continue

            sha = compute_sha256(img_path)
            if sha in seen_sha256:
                exact_duplicates.append(str(img_path.relative_to(config.BASE_DIR)))
                continue
            seen_sha256[sha] = str(img_path.relative_to(config.BASE_DIR))

            dhash_val = compute_dhash(rgb_img)
            raw_label = f"Chilli___{folder.name.replace(' ', '_')}"
            records.append(
                {
                    "filepath": img_path.relative_to(config.BASE_DIR).as_posix(),
                    "folder_name": folder.name,
                    "raw_label": raw_label,
                    "class_index": class_to_index[folder.name],
                    "crop": "Chilli",
                    "disease_name": folder.name,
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
        CHILLI_MANIFEST_PATH, index=False
    )

    # Save exact discovered class indices (pending training)
    class_meta: dict[str, Any] = {
        "num_classes": len(class_names),
        "class_to_index": {f"Chilli___{n.replace(' ', '_')}": i for n, i in class_to_index.items()},
        "index_to_class": {str(i): f"Chilli___{n.replace(' ', '_')}" for n, i in class_to_index.items()},
        "class_details": {
            f"Chilli___{n.replace(' ', '_')}": {
                "index": i,
                "crop": "Chilli",
                "display_name": f"Chilli {n}",
                "original_folder": n,
            }
            for n, i in class_to_index.items()
        },
    }
    CHILLI_CLASS_INDICES_PATH.parent.mkdir(parents=True, exist_ok=True)
    save_json(class_meta, CHILLI_CLASS_INDICES_PATH)

    split_counts = df["split"].value_counts().to_dict()
    per_class_splits = df.groupby(["folder_name", "split"]).size().unstack(fill_value=0).to_dict(orient="index")
    counts_vals = list(raw_counts.values())
    imbalance_ratio = round(max(counts_vals) / max(1, min(counts_vals)), 2)

    audit_summary = {
        "crop": "Chilli (Indian Hot Chilli — Capsicum annuum)",
        "audited_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source_doi": f"10.17632/{CHILLI_MENDELEY_ID}.{CHILLI_MENDELEY_VERSION}",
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
    save_json(audit_summary, CHILLI_SUMMARY_PATH)
    save_json(
        {
            "blurry_warnings_count": len(blurry_files),
            "blurry_samples": blurry_files[:15],
            "corrupt_samples": corrupt_files[:15],
            "blank_samples": blank_files[:15],
        },
        CHILLI_QUALITY_AUDIT_PATH,
    )
    print(json.dumps(audit_summary, indent=2))
    return audit_summary


def main() -> None:
    fetch_and_extract_chilli_original()
    audit_and_split_chilli()


if __name__ == "__main__":
    main()
