# AgriScan AI — Cloud Model Hosting Architecture & Deployment Guide

This document records AgriScan AI's model-loading pipeline, documents the **private** Hugging Face Hub repository integration, specifies the SHA-256 and exact byte-size verified on-demand downloader, and provides deployment configuration instructions.

> **Hosting Status:** All five `.keras` weights are hosted on the **private** Hugging Face Hub repository `pdhar8089/agriscan-ai-models` at pinned commit `414ab8242498f90b62d6ad1c79cffe2b188f9370`. Local inference continues using existing weights in `models/` untouched.

---

## 1. Existing Model-Loading Architecture

Four core modules coordinate model discovery and loading:

1. [`utils/crop_registry.py`](../../utils/crop_registry.py)
   - Reads `utils/data/five_crop_registry.json`.
   - Exposes `get_trained_crops()`, `get_crop_entry(crop_name)`, and `get_crop_hosting_info(crop_name)` combining crop registry metadata with [`utils/data/model_hosting_manifest.json`](../../utils/data/model_hosting_manifest.json).
2. [`app.py`](../../app.py)
   - `_is_scanner_ready()` verifies whether active crops have class mappings and either local `.keras` weights or an authenticated remote hosting source (`has_remote_model_source()`).
   - `get_predictor(crop_name)` uses `@st.cache_resource(max_entries=1)` (preventing excessive RAM consumption when switching among the five models on Streamlit Community Cloud) and instantiates `CropDiseasePredictor(model_path=..., class_indices_path=..., crop_name=crop_name)`.
   - `_run_and_store_scan()` catches both `ModelNotFoundError` and `ModelDownloadError` cleanly without crashing or exposing secrets.
3. [`src/predict.py`](../../src/predict.py)
   - `CropDiseasePredictor.load()` loads the JSON `class_indices` metadata first via `load_class_indices()`, then delegates weight loading to `load_trained_model(self.model_path, crop_name=self.crop_name)`.
4. [`src/model_utils.py`](../../src/model_utils.py)
   - `load_trained_model()` resolves weights via `resolve_model_path_for_load(target, crop_name=crop_name)` in `src/model_downloader.py`, preserving `ModelNotFoundError` when neither local/cached weights nor a remote source exist.

---

## 2. Private Hugging Face Repository Specification

- **Repository:** `pdhar8089/agriscan-ai-models`
- **Visibility:** **Private** *(must remain private; requires read-only `HF_TOKEN` for remote downloads)*
- **Pinned Immutable Revision:** `414ab8242498f90b62d6ad1c79cffe2b188f9370`

| Crop | Model Version | Classes | Local Path | Remote Filename | Exact Size (Bytes / MB) | SHA-256 Checksum |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Tomato** | `tomato-mnv2-v1.0.0` | 10 | `models/crop_disease_mobilenetv2.keras` | `crop_disease_mobilenetv2.keras` | 28,379,762 (27.07 MB) | `9185a8fb7245f10107f603ab34b026393ba55859b49a5242337cbe7107aa24b6` |
| **Potato** | `potato-mnv2-v1.0.0` | 3 | `models/crop_models/potato_mobilenetv2.keras` | `potato_mobilenetv2.keras` | 13,627,752 (13.00 MB) | `6e5ac10d207e29922c92a22f0121d919ca3723c7825362aaf0aaf01b034027e5` |
| **Chilli** | `chilli-mnv2-v1.0.0` | 6 | `models/crop_models/chilli_mobilenetv2.keras` | `chilli_mobilenetv2.keras` | 28,367,425 (27.05 MB) | `bd2041f39a16ec76d737abfe86f1b1c479c0e56f0ce8b26dee92714c2b33f398` |
| **Rice** | `rice-mnv2-v1.0.0` | 4 | `models/crop_models/rice_mobilenetv2.keras` | `rice_mobilenetv2.keras` | 13,630,836 (13.00 MB) | `e07e2f658fa002b431e1a8afa7412910ea32602024effb3e0189ce106bea5427` |
| **Cotton** | `cotton-mnv2-v1.0.0` | 7 | `models/crop_models/cotton_mobilenetv2.keras` | `cotton_mobilenetv2.keras` | 24,433,930 (23.30 MB) | `2aaf5fc4bc40c6b79f4e18a0e55e70dc27f09531b3d5254fa65dc954eba8f06a` |

Total across all five crops: **30 classes**, **108,439,705 bytes (~103.42 MB)**.

---

## 3. Security, Integrity & Caching Guarantees

Implemented in [`src/model_downloader.py`](../../src/model_downloader.py):

1. **Local-First Execution:** If the `.keras` file already exists locally in `models/`, exact byte size and SHA-256 are verified and loaded immediately. **Zero network requests are made and valid local files are never overwritten.**
2. **Versioned Cache Reuse:** Remote downloads save to `<AGRISCAN_MODEL_CACHE_DIR or ~/.cache/agriscan_ai/models>/<model_version>/<remote_filename>`. Subsequent runs reuse verified cache copies without re-downloading.
3. **Private Token Validation Before Network Requests:** If `repo_visibility` is `"private"` (or `requires_auth_for_remote: true`) and `HF_TOKEN` is missing, `_stream_verified_download()` fails immediately with `ModelDownloadError` without attempting unauthenticated calls.
4. **Secure Bearer Auth & Secret Scrubbing:** Passes `Authorization: Bearer <HF_TOKEN>` exclusively to `huggingface.co` URLs; converts HTTP `401`/`403`/`404` into safe guidance errors without printing or logging tokens.
5. **Exact Size + SHA-256 Atomic Verification:** Checks `Content-Length`, actual byte count, and SHA-256 digest on a temporary `.part` file before atomic rename, deleting `.part` on any error.

---

## 4. Deployment Secrets Configuration (Streamlit Community Cloud / `.streamlit/secrets.toml`)

Never commit `.streamlit/secrets.toml` or `HF_TOKEN` to Git. Copy `.streamlit/secrets.toml.example` and populate your runtime secrets:

```toml
# Private Hugging Face Model Repository (immutable pinned commit)
HF_MODEL_REPO_ID = "pdhar8089/agriscan-ai-models"
HF_MODEL_REVISION = "414ab8242498f90b62d6ad1c79cffe2b188f9370"

# Required for downloading from the private Hugging Face repository (read-only fine-grained token)
HF_TOKEN = "<your-read-only-hf-token>"

# Recommended writable container cache location on Streamlit Community Cloud
AGRISCAN_MODEL_CACHE_DIR = "/tmp/agriscan_models"
```
