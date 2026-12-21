"""
Phase H: Download, Audit, Deduplicate, and Split the SAR-CLD-2024 Cotton Leaf Dataset.

Source:
    Mendeley Data DOI: 10.17632/b3jy2p6k8w.2
    Title: SAR-CLD-2024: A Comprehensive Dataset for Cotton Leaf Disease Detection
    Licence: CC BY 4.0 (Creative Commons Attribution 4.0 International)

Rules enforced:
- Downloads ONLY `Original Dataset.zip` (~258.06 MB).
- Explicitly excludes `Augmented Dataset.zip` (~1,238.17 MB) to prevent bloat and
  train/val/test leakage from pre-augmented duplicates.
- Does NOT train a Cotton model or mark Cotton as active.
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

COTTON_MENDELEY_ID: str = "b3jy2p6k8w"
COTTON_MENDELEY_VERSION: int = 2
COTTON_ARCHIVE_FILENAME: str = "Original Dataset.zip"
COTTON_EXCLUDED_FILENAME: str = "Augmented Dataset.zip"
COTTON_ARCHIVE_DIR: Path = config.DATASET_DIR / "cotton_archive"
COTTON_RAW_DIR: Path = config.DATASET_DIR / "cotton_raw"
COTTON_MANIFEST_PATH: Path = config.DATASET_DIR / "cotton_splits_manifest.csv"
COTTON_SUMMARY_PATH: Path = config.DATASET_DIR / "cotton_dataset_summary.json"
COTTON_QUALITY_AUDIT_PATH: Path = config.DATASET_DIR / "cotton_quality_audit.json"
COTTON_ATTRIBUTION_PATH: Path = config.DATASET_DIR / "cotton_source_attribution.json"
COTTON_CLASS_INDICES_PATH: Path = config.MODELS_DIR / "crop_models" / "cotton_class_indices.json"


def _stream_download(
    url_provider: Any,
    target_path: Path,
    expected_bytes: int | None = None,
    max_attempts: int = 5,
) -> None:
    """Stream-download a Mendeley asset with Range-resume and automatic timeout retries."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists() and expected_bytes and target_path.stat().st_size == expected_bytes:
        print(
            f"[INFO] Using cached verified archive: {target_path.name} ({expected_bytes / (1024 ** 2):.2f} MB)",
            flush=True,
        )
        return

    tmp_path = target_path.with_suffix(target_path.suffix + ".part")

    for attempt in range(1, max_attempts + 1):
        url = url_provider() if callable(url_provider) else str(url_provider)
        existing = tmp_path.stat().st_size if tmp_path.exists() else 0
        if expected_bytes and existing > expected_bytes:
            tmp_path.unlink(missing_ok=True)
            existing = 0

        headers = {"Range": f"bytes={existing}-"} if existing > 0 else {}
        print(
            f"[INFO] Attempt {attempt}/{max_attempts}: streaming {target_path.name} "
            f"(offset={existing / (1024 ** 2):.1f} MB)...",
            flush=True,
        )
        try:
            with requests.get(url, headers=headers, stream=True, timeout=(20, 180), allow_redirects=True) as r:
                if r.status_code == 206 and existing > 0:
                    mode = "ab"
                    downloaded = existing
                    print(f"  [RESUME] Server accepted HTTP 206 at {existing / (1024 ** 2):.1f} MB", flush=True)
                else:
                    r.raise_for_status()
                    mode = "wb"
                    downloaded = 0

                last_reported_mb = int(downloaded // (25 * 1024 * 1024)) * 25
                with tmp_path.open(mode) as f:
                    for chunk in r.iter_content(chunk_size=1024 * 128):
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
                raise RuntimeError(
                    f"Incomplete download ({tmp_path.stat().st_size} != {expected_bytes})"
                )
            tmp_path.replace(target_path)
            print(
                f"[INFO] Saved {target_path.name} ({target_path.stat().st_size / (1024 ** 2):.2f} MB)",
                flush=True,
            )
            return
        except (requests.RequestException, RuntimeError) as exc:
            print(f"[WARN] Download attempt {attempt} interrupted: {exc}", flush=True)
            if attempt == max_attempts:
                raise


def fetch_and_extract_cotton_original() -> Path:
    """Fetch Mendeley metadata, verify CC BY 4.0 license, download Original Dataset.zip ONLY, and extract."""
    meta_url = f"https://data.mendeley.com/public-api/datasets/{COTTON_MENDELEY_ID}?version={COTTON_MENDELEY_VERSION}"
    files_url = (
        f"https://data.mendeley.com/public-api/datasets/{COTTON_MENDELEY_ID}"
        f"/files?version={COTTON_MENDELEY_VERSION}&folder_id=root"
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

    def _get_files_and_url() -> tuple[list[dict[str, Any]], dict[str, Any], str]:
        files = requests.get(files_url, timeout=20).json()
        target = next((f for f in files if f.get("filename") == COTTON_ARCHIVE_FILENAME), None)
        if target is None:
            raise RuntimeError(f"Could not locate '{COTTON_ARCHIVE_FILENAME}' in Mendeley API response.")
        d_url = (target.get("content_details") or {}).get("download_url")
        if not d_url:
            raise RuntimeError(f"Missing download_url for {COTTON_ARCHIVE_FILENAME} in Mendeley API.")
        return files, target, d_url

    files, target_zip, _ = _get_files_and_url()
    available_root_files = [
        {"filename": f.get("filename"), "size_bytes": f.get("size")} for f in files if f.get("filename")
    ]

    attribution = {
        "title": str(meta.get("name", "")).strip(),
        "doi": f"10.17632/{COTTON_MENDELEY_ID}.{COTTON_MENDELEY_VERSION}",
        "repository_url": f"https://data.mendeley.com/datasets/{COTTON_MENDELEY_ID}/{COTTON_MENDELEY_VERSION}",
        "authors": author_names,
        "licence_short_name": lic.get("short_name"),
        "licence_full_name": lic.get("full_name"),
        "licence_url": lic.get("url"),
        "downloaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "archive_selected": COTTON_ARCHIVE_FILENAME,
        "archive_size_mb": round((target_zip.get("size") or 0) / (1024 ** 2), 2),
        "excluded_archive": f"{COTTON_EXCLUDED_FILENAME} (skipped intentionally)",
        "other_root_files_present": available_root_files,
    }
    save_json(attribution, COTTON_ATTRIBUTION_PATH)

    zip_path = COTTON_ARCHIVE_DIR / COTTON_ARCHIVE_FILENAME
    _stream_download(
        lambda: _get_files_and_url()[2],
        zip_path,
        expected_bytes=target_zip.get("size"),
    )

    if COTTON_RAW_DIR.exists():
        shutil.rmtree(COTTON_RAW_DIR)
    COTTON_RAW_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Extracting {zip_path.name} into {COTTON_RAW_DIR}...", flush=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(COTTON_RAW_DIR)

    return COTTON_RAW_DIR


def _discover_class_image_groups(raw_root: Path) -> dict[str, list[Path]]:
    """Discover leaf image folders and group image paths by normalized class folder name."""
    grouped: dict[str, list[Path]] = defaultdict(list)
    for p in sorted(raw_root.rglob("*")):
        if p.is_file() and p.suffix.lower() in config.VALID_IMAGE_EXTENSIONS:
            if p.name.startswith("._") or "__MACOSX" in p.parts:
                continue
            grouped[p.parent.name.strip()].append(p)
    return dict(sorted(grouped.items(), key=lambda kv: kv[0].lower()))


def _to_raw_label(folder_name: str) -> str:
    cleaned = "_".join(folder_name.strip().replace("-", " ").split())
    return f"Cotton___{cleaned}"


def audit_and_split_cotton(raw_root: Path = COTTON_RAW_DIR) -> dict[str, Any]:
    """Inspect Cotton classes, validate quality, deduplicate, and create leakage-free 70/15/15 splits."""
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

    print(f"[INFO] Auditing {len(class_names)} discovered SAR-CLD-2024 Cotton classes:", flush=True)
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
                    "crop": "Cotton",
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
        COTTON_MANIFEST_PATH, index=False
    )

    class_meta: dict[str, Any] = {
        "num_classes": len(class_names),
        "class_to_index": {_to_raw_label(n): i for n, i in class_to_index.items()},
        "index_to_class": {str(i): _to_raw_label(n) for n, i in class_to_index.items()},
        "class_details": {
            _to_raw_label(n): {
                "index": i,
                "crop": "Cotton",
                "display_name": n if n.lower().startswith("cotton") else f"Cotton {n}",
                "original_folder": n,
            }
            for n, i in class_to_index.items()
        },
    }
    COTTON_CLASS_INDICES_PATH.parent.mkdir(parents=True, exist_ok=True)
    save_json(class_meta, COTTON_CLASS_INDICES_PATH)

    split_counts = df["split"].value_counts().to_dict()
    per_class_splits = df.groupby(["folder_name", "split"]).size().unstack(fill_value=0).to_dict(orient="index")
    counts_vals = list(raw_counts.values())
    imbalance_ratio = round(max(counts_vals) / max(1, min(counts_vals)), 2)

    audit_summary = {
        "crop": "Cotton (Gossypium spp.)",
        "audited_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source_doi": f"10.17632/{COTTON_MENDELEY_ID}.{COTTON_MENDELEY_VERSION}",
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
    save_json(audit_summary, COTTON_SUMMARY_PATH)
    save_json(
        {
            "blurry_warnings_count": len(blurry_files),
            "blurry_samples": blurry_files[:15],
            "corrupt_samples": corrupt_files[:15],
            "blank_samples": blank_files[:15],
        },
        COTTON_QUALITY_AUDIT_PATH,
    )
    print(json.dumps(audit_summary, indent=2), flush=True)
    return audit_summary


def main() -> None:
    fetch_and_extract_cotton_original()
    audit_and_split_cotton()


if __name__ == "__main__":
    main()
