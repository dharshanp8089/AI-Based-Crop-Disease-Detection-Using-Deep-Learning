# AgriScan AI — Phase 2: Private Hugging Face Integration Report

**Date:** 2026-12-21  
**Repository:** `pdhar8089/agriscan-ai-models` (**Private**)  
**Pinned Immutable Revision:** `414ab8242498f90b62d6ad1c79cffe2b188f9370`  
**Status:** Private Hugging Face integration implemented and verified (`pytest` suite); **live remote download awaits runtime `HF_TOKEN` setup and explicit deployment approval.**

---

## 1. Verified Upload Inventory & Local Integrity

All five models are confirmed present on `pdhar8089/agriscan-ai-models` and match [`utils/data/model_hosting_manifest.json`](../../utils/data/model_hosting_manifest.json) and existing local weights across filenames, byte sizes, SHA-256 checksums, and 30 supported classes:

| Crop | Model Version | Classes | Local Path | Remote Filename | Exact Byte Size | SHA-256 Digest | Local Verification |
| :--- | :--- | :---: | :--- | :--- | :---: | :--- | :---: |
| **Tomato** | `tomato-mnv2-v1.0.0` | 10 | `models/crop_disease_mobilenetv2.keras` | `crop_disease_mobilenetv2.keras` | `28,379,762` | `9185a8fb7245f10107f603ab34b026393ba55859b49a5242337cbe7107aa24b6` | Verified |
| **Potato** | `potato-mnv2-v1.0.0` | 3 | `models/crop_models/potato_mobilenetv2.keras` | `potato_mobilenetv2.keras` | `13,627,752` | `6e5ac10d207e29922c92a22f0121d919ca3723c7825362aaf0aaf01b034027e5` | Verified |
| **Chilli** | `chilli-mnv2-v1.0.0` | 6 | `models/crop_models/chilli_mobilenetv2.keras` | `chilli_mobilenetv2.keras` | `28,367,425` | `bd2041f39a16ec76d737abfe86f1b1c479c0e56f0ce8b26dee92714c2b33f398` | Verified |
| **Rice** | `rice-mnv2-v1.0.0` | 4 | `models/crop_models/rice_mobilenetv2.keras` | `rice_mobilenetv2.keras` | `13,630,836` | `e07e2f658fa002b431e1a8afa7412910ea32602024effb3e0189ce106bea5427` | Verified |
| **Cotton** | `cotton-mnv2-v1.0.0` | 7 | `models/crop_models/cotton_mobilenetv2.keras` | `cotton_mobilenetv2.keras` | `24,433,930` | `2aaf5fc4bc40c6b79f4e18a0e55e70dc27f09531b3d5254fa65dc954eba8f06a` | Verified |

---

## 2. Updates Implemented

- **[`utils/data/model_hosting_manifest.json`](../../utils/data/model_hosting_manifest.json):** Configured `recommended_repo_id` (`pdhar8089/agriscan-ai-models`), `repo_visibility` (`private`), `pinned_revision` (`414ab8242498f90b62d6ad1c79cffe2b188f9370`), `auth_token_env_var` (`HF_TOKEN`), and `requires_auth_for_remote: true`.
- **[`src/model_downloader.py`](../../src/model_downloader.py):**
  - Reads `HF_TOKEN`, `HF_MODEL_REPO_ID`, `HF_MODEL_REVISION`, and `AGRISCAN_MODEL_CACHE_DIR` cleanly from `st.secrets`, environment variables, or `.streamlit/secrets.toml` fallback without printing or exposing secrets.
  - Rejects missing `HF_TOKEN` before hitting private Hugging Face endpoints (`ModelDownloadError`).
  - Maps HTTP `401` / `403` / `404` responses safely to clear authentication errors while scrubbing any token substring from exception text.
  - Verifies both exact `file_size_bytes` (`Content-Length` + on-disk byte count) and `sha256` on `.part` files before atomic move into versioned cache.
  - Resolves pinned commit revision `414ab8242498f90b62d6ad1c79cffe2b188f9370` automatically when using the private repository.
- **[`utils/crop_registry.py`](../../utils/crop_registry.py):** Added `get_crop_hosting_info(crop_name)` integrating the five-crop registry with hosting manifest metadata without modifying active crops or class lists.
- **[`.streamlit/secrets.toml.example`](../../.streamlit/secrets.toml.example) & [`docs/deployment/MODEL_HOSTING_GUIDE.md`](./MODEL_HOSTING_GUIDE.md):** Updated with `pdhar8089/agriscan-ai-models`, `414ab8242498f90b62d6ad1c79cffe2b188f9370`, and read-only `HF_TOKEN` instructions (no secrets stored).
- **[`tests/test_model_hosting.py`](../../tests/test_model_hosting.py):** Expanded coverage for private Bearer auth across all five crops, missing `HF_TOKEN`, rejected HTTP `401`/`403` responses, file-size mismatches, SHA-256 mismatches, network failures, cache reuse, local-first priority, and `get_crop_hosting_info()`.

---

## 3. Security & Remaining Deployment Requirements

- **Repository Privacy:** `pdhar8089/agriscan-ai-models` stays **private**.
- **No Exposed Secrets:** Zero tokens are stored in code, manifests, examples, logs, or exceptions; `.streamlit/secrets.toml` and `models/.cache/` remain gitignored.
- **Remaining Step Before Cloud Deployment (Phase 3):**
  1. Generate a fine-grained read-only Hugging Face token with read permission on `pdhar8089/agriscan-ai-models`.
  2. Set `HF_TOKEN`, `HF_MODEL_REPO_ID = "pdhar8089/agriscan-ai-models"`, and `HF_MODEL_REVISION = "414ab8242498f90b62d6ad1c79cffe2b188f9370"` inside Streamlit Cloud Secrets (and locally in `.streamlit/secrets.toml` if running live private download verification).
