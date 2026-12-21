"""
Module 1 & Module 2: Dataset Collection, Validation, Deduplication, and Preprocessing.

Responsibilities:
1. Optionally download ONLY the active crop folders (e.g. Tomato___*) from the
   public PlantVillage GitHub repository using git sparse-checkout.
2. Automatically discover available disease class folders inside dataset/raw/.
3. Validate every image (format, readability, RGB decodability) and flag corrupt files.
4. Detect exact duplicates (SHA-256) and cluster near-duplicate images (perceptual dHash)
   so closely related images are never split across train, validation, and test sets.
5. Create stratified, leakage-free train / validation / test splits (70% / 15% / 15%)
   using a reproducible random seed.
6. Save dataset_summary.json, splits_manifest.csv, class_indices.json, and
   preprocessing_config.json.
7. Provide TensorFlow tf.data pipeline builders and single-image preprocessing helpers
   with identical resizing (224x224) and normalization ([0, 1]) across training and inference.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from PIL import Image, ImageOps, UnidentifiedImageError
from sklearn.model_selection import StratifiedGroupKFold

import config
from utils.disease_info import get_disease_info


# ---------------------------------------------------------------------------
# Dataset Download Helper (Sparse Checkout from GitHub PlantVillage)
# ---------------------------------------------------------------------------
KNOWN_TOMATO_PLANTVILLAGE_FOLDERS: tuple[str, ...] = (
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___healthy",
)


def download_plantvillage_crops(
    target_raw_dir: Path | None = None,
    crops: tuple[str, ...] | None = None,
    max_workers: int = 24,
) -> Path:
    """
    Download active crop folders from spMohanty/PlantVillage-Dataset via GitHub's
    Trees API + raw.githubusercontent.com CDN using concurrent resumable HTTP downloads.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from urllib.parse import quote
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry

    config.ensure_directories()
    dest_dir = target_raw_dir or config.RAW_DATASET_DIR
    dest_dir.mkdir(parents=True, exist_ok=True)
    active_crops = crops or config.ACTIVE_CROPS

    session = requests.Session()
    session.headers.update({"User-Agent": "AI-Crop-Disease-Detection-Downloader"})
    retry_strategy = Retry(
        total=6,
        backoff_factor=1.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(
        pool_connections=max_workers,
        pool_maxsize=max_workers,
        max_retries=retry_strategy,
    )
    session.mount("https://", adapter)

    print(f"[INFO] Fetching folder list for ({', '.join(active_crops)}) from PlantVillage GitHub...")
    try:
        resp = session.get(
            "https://api.github.com/repos/spMohanty/PlantVillage-Dataset/contents/raw/color",
            timeout=30,
        )
        resp.raise_for_status()
        all_entries = resp.json()
    except Exception as exc:
        raise RuntimeError(
            "Failed to query PlantVillage repository on GitHub. Check your internet connection "
            "or follow dataset/README.md for manual download.\n"
            f"Underlying error: {exc}"
        ) from exc

    matching_dirs = [
        item
        for item in all_entries
        if item.get("type") == "dir"
        and any(item["name"].startswith(f"{crop}___") for crop in active_crops)
    ]
    if not matching_dirs:
        raise RuntimeError(f"No folders matching {active_crops} found in PlantVillage raw/color.")

    download_tasks: list[tuple[str, Path]] = []
    for folder_entry in sorted(matching_dirs, key=lambda d: d["name"]):
        folder_name = folder_entry["name"]
        folder_dest = dest_dir / folder_name
        folder_dest.mkdir(parents=True, exist_ok=True)

        tree_resp = session.get(folder_entry["git_url"], timeout=30)
        tree_resp.raise_for_status()
        tree_items = tree_resp.json().get("tree", [])

        blobs = [
            entry["path"]
            for entry in tree_items
            if entry.get("type") == "blob"
            and Path(entry["path"]).suffix.lower() in config.VALID_IMAGE_EXTENSIONS
        ]
        print(f"  - Discovered {folder_name}: {len(blobs)} images")

        for filename in blobs:
            target_file = folder_dest / filename
            if target_file.exists() and target_file.stat().st_size > 0:
                continue
            raw_url = (
                "https://raw.githubusercontent.com/spMohanty/PlantVillage-Dataset/master/"
                f"{config.PLANTVILLAGE_SUBDIR}/{quote(folder_name)}/{quote(filename)}"
            )
            download_tasks.append((raw_url, target_file))

    total_to_download = len(download_tasks)
    if total_to_download == 0:
        print("[INFO] All dataset images are already downloaded locally.")
        return dest_dir

    print(f"[INFO] Downloading {total_to_download} images with {max_workers} concurrent workers...")

    def _download_one(url: str, target_path: Path) -> None:
        r = session.get(url, timeout=30)
        r.raise_for_status()
        tmp_path = target_path.with_suffix(target_path.suffix + ".part")
        tmp_path.write_bytes(r.content)
        tmp_path.replace(target_path)

    completed = 0
    failed: list[str] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_download_one, url, path): path
            for url, path in download_tasks
        }
        for future in as_completed(futures):
            path = futures[future]
            try:
                future.result()
            except Exception as exc:
                failed.append(f"{path.name}: {exc}")
            completed += 1
            if completed % 1000 == 0 or completed == total_to_download:
                print(f"  [PROGRESS] {completed}/{total_to_download} images processed...")

    if failed:
        raise RuntimeError(
            f"{len(failed)} image(s) failed to download (sample: {failed[:3]}). "
            "Re-run `python -m src.data_preprocessing --download` to resume missing files."
        )

    print(f"[INFO] Completed downloading {total_to_download} images into {dest_dir}.")
    return dest_dir


# ---------------------------------------------------------------------------
# Image Validation, Hashing & Single-Image Preprocessing
# ---------------------------------------------------------------------------
def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 hex digest for exact duplicate detection."""
    hasher = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_dhash(img: Image.Image, hash_size: int = 8) -> int:
    """
    Compute a 64-bit difference hash (dHash) for near-duplicate grouping.
    Resizes image to (hash_size + 1, hash_size) grayscale and compares adjacent pixels.
    """
    gray = img.convert("L").resize(
        (hash_size + 1, hash_size), Image.Resampling.LANCZOS
    )
    pixels = np.asarray(gray, dtype=np.int16)
    diff = pixels[:, 1:] > pixels[:, :-1]
    bit_val = 0
    for bit in diff.flatten():
        bit_val = (bit_val << 1) | int(bool(bit))
    return bit_val


def validate_and_load_image(image_source: Path | str | Any) -> Image.Image:
    """
    Validate and open an image from a file path or file-like stream,
    normalizing EXIF orientation and converting to 3-channel RGB.
    """
    try:
        with Image.open(image_source) as img:
            img.verify()
        # Re-open after verify() because PIL closes/consumes the file pointer on verify
        img = Image.open(image_source)
        img = ImageOps.exif_transpose(img)
        rgb_img = img.convert("RGB")
        rgb_img.load()
        return rgb_img
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError(f"Invalid or unreadable image input: {exc}") from exc


def preprocess_pil_image(
    rgb_img: Image.Image,
    target_size: tuple[int, int] = config.IMAGE_SIZE,
) -> np.ndarray:
    """
    Resize a PIL RGB image to (224, 224) and normalize pixel values to [0.0, 1.0].
    Used identically during evaluation/inference verification and unit tests.
    """
    if rgb_img.mode != "RGB":
        rgb_img = rgb_img.convert("RGB")
    resized = rgb_img.resize(target_size, Image.Resampling.BILINEAR)
    arr = np.asarray(resized, dtype=np.float32) * np.float32(config.RESCALE_FACTOR)
    return arr


def preprocess_image_for_inference(
    image_source: Path | str | Any,
    target_size: tuple[int, int] = config.IMAGE_SIZE,
) -> tuple[np.ndarray, Image.Image]:
    """
    Load, validate, resize, and normalize an image for CNN inference.
    Returns (batched_array of shape (1, H, W, 3), validated PIL RGB image).
    """
    rgb_img = validate_and_load_image(image_source)
    arr = preprocess_pil_image(rgb_img, target_size=target_size)
    batched = np.expand_dims(arr, axis=0)
    return batched, rgb_img


# ---------------------------------------------------------------------------
# Near-Duplicate Clustering & Leakage-Free Stratified Splitting
# ---------------------------------------------------------------------------
def _assign_near_duplicate_groups(
    records: list[dict[str, Any]],
    hamming_threshold: int = config.NEAR_DUPLICATE_HAMMING_THRESHOLD,
) -> list[int]:
    """
    Group exact-dhash matches first, then merge dhash buckets within Hamming distance
    <= hamming_threshold using Union-Find so near-duplicates share the same group_id.
    """
    n = len(records)
    if n == 0:
        return []

    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    # Bucket exact dHash matches immediately
    dhash_to_indices: dict[int, list[int]] = defaultdict(list)
    for idx, rec in enumerate(records):
        dhash_to_indices[rec["dhash"]].append(idx)

    unique_hashes = list(dhash_to_indices.keys())
    for indices in dhash_to_indices.values():
        first = indices[0]
        for other in indices[1:]:
            union(first, other)

    # Compare distinct hashes per class (near-duplicates in same class are most critical,
    # and checking per-class keeps complexity fast on ~18k images).
    if hamming_threshold > 0:
        hashes_by_class: dict[str, list[int]] = defaultdict(list)
        for h in unique_hashes:
            first_idx = dhash_to_indices[h][0]
            hashes_by_class[records[first_idx]["raw_label"]].append(h)

        for class_hashes in hashes_by_class.values():
            m = len(class_hashes)
            for i in range(m):
                hi = class_hashes[i]
                rep_i = dhash_to_indices[hi][0]
                for j in range(i + 1, m):
                    hj = class_hashes[j]
                    if (hi ^ hj).bit_count() <= hamming_threshold:
                        union(rep_i, dhash_to_indices[hj][0])

    # Normalize group IDs to 0..G-1
    root_to_gid: dict[int, int] = {}
    group_ids: list[int] = []
    for idx in range(n):
        root = find(idx)
        if root not in root_to_gid:
            root_to_gid[root] = len(root_to_gid)
        group_ids.append(root_to_gid[root])
    return group_ids


def _stratified_group_train_val_test_split(
    labels: np.ndarray,
    groups: np.ndarray,
    seed: int = config.RANDOM_SEED,
) -> np.ndarray:
    """
    Create ~70% train / 15% val / 15% test split while keeping groups intact
    and preserving class stratification.
    Using 20-fold StratifiedGroupKFold:
      - 14 folds (~70%) -> train
      - 3 folds (~15%)  -> val
      - 3 folds (~15%)  -> test
    """
    n_splits = 20
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    splits = np.empty(len(labels), dtype=object)

    for fold_idx, (_, test_idx) in enumerate(sgkf.split(np.zeros(len(labels)), labels, groups)):
        if fold_idx < 3:
            splits[test_idx] = "test"
        elif fold_idx < 6:
            splits[test_idx] = "val"
        else:
            splits[test_idx] = "train"
    return splits


# ---------------------------------------------------------------------------
# Dataset Discovery, Summary & Manifest Generation
# ---------------------------------------------------------------------------
def discover_class_folders(
    raw_dir: Path | None = None,
    active_crops: tuple[str, ...] | None = None,
) -> list[Path]:
    """
    Automatically discover valid crop class folders inside the raw dataset directory
    matching `active_crops` (defaults to `config.ACTIVE_CROPS`).
    """
    source_dir = raw_dir or config.RAW_DATASET_DIR
    crops = active_crops or config.ACTIVE_CROPS
    if not source_dir.exists():
        raise FileNotFoundError(
            f"Raw dataset directory not found: {source_dir}. "
            "Run `python -m src.data_preprocessing --download` or see dataset/README.md."
        )

    folders = [
        p
        for p in sorted(source_dir.iterdir())
        if p.is_dir() and any(p.name.startswith(f"{crop}___") for crop in crops)
    ]
    if not folders:
        raise FileNotFoundError(
            f"No folders matching {crops} found in {source_dir}. "
            "Run `python -m src.data_preprocessing --download`."
        )
    return folders


def prepare_dataset(
    raw_dir: Path | None = None,
    active_crops: tuple[str, ...] | None = None,
    manifest_path: Path | None = None,
    summary_path: Path | None = None,
    class_indices_path: Path | None = None,
    preprocessing_config_path: Path | None = None,
) -> dict[str, Any]:
    """
    Inspect raw dataset directory, validate images, remove exact duplicates, cluster
    near-duplicates, create leakage-free splits, and save manifests + configs.
    """
    config.ensure_directories()
    crops = active_crops or config.ACTIVE_CROPS
    source_dir = raw_dir or config.RAW_DATASET_DIR
    out_manifest = manifest_path or config.SPLITS_MANIFEST_PATH
    out_summary = summary_path or config.DATASET_SUMMARY_PATH
    out_class_indices = class_indices_path or config.CLASS_INDICES_PATH
    out_prep_cfg = preprocessing_config_path or config.PREPROCESSING_CONFIG_PATH

    for p in (out_manifest, out_summary, out_class_indices, out_prep_cfg):
        p.parent.mkdir(parents=True, exist_ok=True)

    class_folders = discover_class_folders(source_dir, active_crops=crops)

    raw_counts: dict[str, int] = {}
    corrupt_files: list[str] = []
    exact_duplicates: list[str] = []
    seen_sha256: dict[str, str] = {}
    records: list[dict[str, Any]] = []

    class_names = sorted(folder.name for folder in class_folders)
    class_to_index = {name: idx for idx, name in enumerate(class_names)}

    print(f"[INFO] Discovered {len(class_names)} classes in {source_dir}:")
    for folder in class_folders:
        files = [
            f
            for f in sorted(folder.iterdir())
            if f.is_file() and f.suffix.lower() in config.VALID_IMAGE_EXTENSIONS
        ]
        raw_counts[folder.name] = len(files)
        print(f"  - {folder.name}: {len(files)} images")

        crop_name, parsed_disease = config.parse_plantvillage_label(folder.name)
        info = get_disease_info(folder.name)
        display_name = info.get("display_name", parsed_disease)

        for img_path in files:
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
            rel_path = img_path.relative_to(config.BASE_DIR).as_posix()
            records.append(
                {
                    "filepath": rel_path,
                    "raw_label": folder.name,
                    "class_index": class_to_index[folder.name],
                    "crop": crop_name,
                    "disease_name": display_name,
                    "sha256": sha,
                    "dhash": dhash_val,
                }
            )

    if not records:
        raise RuntimeError("No valid images were found after validation.")

    # Group near-duplicates before splitting so related images stay together
    group_ids = _assign_near_duplicate_groups(records)
    for rec, gid in zip(records, group_ids):
        rec["group_id"] = gid

    df = pd.DataFrame(records)
    labels_arr = df["class_index"].to_numpy()
    groups_arr = df["group_id"].to_numpy()
    df["split"] = _stratified_group_train_val_test_split(
        labels_arr, groups_arr, seed=config.RANDOM_SEED
    )

    # Save manifest CSV (drop raw integer dhash or keep hex string for inspection)
    df_out = df[
        ["filepath", "raw_label", "class_index", "crop", "disease_name", "split", "group_id", "sha256"]
    ]
    df_out.to_csv(out_manifest, index=False)

    # Save class_indices.json preserving exact mapping for training & inference
    class_metadata: dict[str, Any] = {
        "num_classes": len(class_names),
        "class_to_index": class_to_index,
        "index_to_class": {str(idx): name for name, idx in class_to_index.items()},
        "class_details": {},
    }
    for name, idx in class_to_index.items():
        crop_name, parsed_disease = config.parse_plantvillage_label(name)
        info = get_disease_info(name)
        class_metadata["class_details"][name] = {
            "index": idx,
            "crop": crop_name,
            "display_name": info.get("display_name", parsed_disease),
        }

    out_class_indices.write_text(
        json.dumps(class_metadata, indent=2), encoding="utf-8"
    )

    # Save preprocessing configuration
    preprocessing_cfg = {
        "image_height": config.IMAGE_HEIGHT,
        "image_width": config.IMAGE_WIDTH,
        "channels": config.IMAGE_CHANNELS,
        "normalization_mode": config.NORMALIZATION_MODE,
        "rescale_factor": config.RESCALE_FACTOR,
        "train_ratio": config.TRAIN_RATIO,
        "val_ratio": config.VAL_RATIO,
        "test_ratio": config.TEST_RATIO,
        "random_seed": config.RANDOM_SEED,
        "near_duplicate_hamming_threshold": config.NEAR_DUPLICATE_HAMMING_THRESHOLD,
        "augmentation": {
            "applied_to": "train_only",
            "random_flip": "horizontal",
            "random_rotation_factor": 0.08,
            "random_zoom_factor": 0.10,
            "random_contrast_factor": 0.10,
        },
    }
    out_prep_cfg.write_text(
        json.dumps(preprocessing_cfg, indent=2), encoding="utf-8"
    )

    # Build and save summary
    split_counts = df_out["split"].value_counts().to_dict()
    per_class_splits = (
        df_out.groupby(["raw_label", "split"]).size().unstack(fill_value=0).to_dict(orient="index")
    )
    summary: dict[str, Any] = {
        "active_crops": list(crops),
        "num_classes": len(class_names),
        "total_raw_files_scanned": sum(raw_counts.values()),
        "corrupt_images_removed": len(corrupt_files),
        "exact_duplicates_removed": len(exact_duplicates),
        "total_clean_images": int(len(df_out)),
        "near_duplicate_groups": int(df_out["group_id"].nunique()),
        "split_counts": {
            "train": int(split_counts.get("train", 0)),
            "val": int(split_counts.get("val", 0)),
            "test": int(split_counts.get("test", 0)),
        },
        "per_class_raw_counts": raw_counts,
        "per_class_split_counts": per_class_splits,
        "corrupt_file_samples": corrupt_files[:20],
        "exact_duplicate_samples": exact_duplicates[:20],
    }
    out_summary.write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    print("\n[SUMMARY] Dataset Preparation Complete")
    print(f"  Total raw files scanned   : {summary['total_raw_files_scanned']}")
    print(f"  Corrupt images skipped    : {summary['corrupt_images_removed']}")
    print(f"  Exact duplicates removed  : {summary['exact_duplicates_removed']}")
    print(f"  Total clean images        : {summary['total_clean_images']}")
    print(f"  Near-duplicate groups     : {summary['near_duplicate_groups']}")
    print(f"  Number of disease classes : {summary['num_classes']}")
    print(f"  Train images              : {summary['split_counts']['train']}")
    print(f"  Validation images         : {summary['split_counts']['val']}")
    print(f"  Test images               : {summary['split_counts']['test']}")
    return summary


# ---------------------------------------------------------------------------
# TensorFlow tf.data Dataset Pipeline Builders
# ---------------------------------------------------------------------------
def build_tf_datasets(
    manifest_path: Path | None = None,
    batch_size: int = config.BATCH_SIZE,
    image_size: tuple[int, int] = config.IMAGE_SIZE,
    seed: int = config.RANDOM_SEED,
):
    """
    Build TensorFlow tf.data.Dataset objects for train, validation, and test splits
    from splits_manifest.csv.

    Normalization (1.0 / 255.0) is applied consistently to all splits.
    Augmentation layers are placed inside the training dataset pipeline only.
    """
    import tensorflow as tf

    csv_path = manifest_path or config.SPLITS_MANIFEST_PATH
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Splits manifest not found at {csv_path}. Run `python -m src.data_preprocessing` first."
        )

    df = pd.read_csv(csv_path)

    augmentation_layer = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal", seed=seed),
            tf.keras.layers.RandomRotation(0.08, seed=seed),
            tf.keras.layers.RandomZoom(0.10, seed=seed),
            tf.keras.layers.RandomContrast(0.10, seed=seed),
        ],
        name="train_augmentation",
    )

    def _load_and_preprocess(file_path_tensor: tf.Tensor, label_tensor: tf.Tensor):
        img_bytes = tf.io.read_file(file_path_tensor)
        img = tf.io.decode_image(img_bytes, channels=3, expand_animations=False)
        img.set_shape([None, None, 3])
        img = tf.image.resize(img, image_size, method=tf.image.ResizeMethod.BILINEAR)
        img = tf.cast(img, tf.float32) * tf.constant(config.RESCALE_FACTOR, dtype=tf.float32)
        return img, label_tensor

    def _make_split_ds(split_name: str, is_training: bool) -> tf.data.Dataset:
        sub_df = df[df["split"] == split_name].copy()
        abs_paths = [str((config.BASE_DIR / p).resolve()) for p in sub_df["filepath"]]
        labels = sub_df["class_index"].astype(np.int32).tolist()

        ds = tf.data.Dataset.from_tensor_slices((abs_paths, labels))
        if is_training:
            ds = ds.shuffle(buffer_size=min(len(abs_paths), 4096), seed=seed, reshuffle_each_iteration=True)
        ds = ds.map(_load_and_preprocess, num_parallel_calls=tf.data.AUTOTUNE)
        ds = ds.batch(batch_size)
        if is_training:
            ds = ds.map(
                lambda x, y: (augmentation_layer(x, training=True), y),
                num_parallel_calls=tf.data.AUTOTUNE,
            )
        ds = ds.prefetch(tf.data.AUTOTUNE)
        return ds

    train_ds = _make_split_ds("train", is_training=True)
    val_ds = _make_split_ds("val", is_training=False)
    test_ds = _make_split_ds("test", is_training=False)

    return train_ds, val_ds, test_ds, df


def main() -> None:
    parser = argparse.ArgumentParser(description="PlantVillage Tomato Dataset Preparation")
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download active crop folders from PlantVillage GitHub if not already present.",
    )
    args = parser.parse_args()

    if args.download or not config.RAW_DATASET_DIR.exists() or not any(config.RAW_DATASET_DIR.iterdir()):
        download_plantvillage_crops()

    prepare_dataset()


if __name__ == "__main__":
    main()
