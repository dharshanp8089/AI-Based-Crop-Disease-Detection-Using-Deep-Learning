# AgriScan AI — Project Completion Tracker

**Updated:** 2026-12-21  
**Automated Verification:** `.\venv\Scripts\pytest.exe -v` → **70 / 70 passed** (Five-Crop Active Inference + Private Hugging Face Hosting + Split Auth UI + Deployment Readiness Verified)

---

## 1. Five-Crop Expansion Status

| Crop | Dataset & Audit | Training Status | Active in Scanner | Held-Out Test Accuracy | Macro F1 | Key Artifacts |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Tomato** | PlantVillage (18,146 clean, 10 classes) | **Trained & Active** | `True` | `93.43%` (2,724 test) | `91.81%` | `models/crop_disease_mobilenetv2.keras` |
| **Potato** | PlantVillage (2,152 clean, 3 classes) | **Trained & Active** | `True` | `96.91%` (324 test) | `96.13%` | `models/crop_models/potato_mobilenetv2.keras` |
| **Chilli** (Indian Hot Chilli) | Mendeley DOI `10.17632/ymt8k9bjkn.3` (1,852 clean, 6 classes) | **Trained & Active** | `True` | `96.77%` (279 test) | `95.39%` | `models/crop_models/chilli_mobilenetv2.keras` |
| **Rice** (`RiceLeafBD`) | Mendeley DOI `10.17632/kx9rx8p2mz.1` (1,451 clean, 4 classes) | **Trained & Active** | `True` | `85.84%` (219 test) | `86.13%` | `models/crop_models/rice_mobilenetv2.keras` |
| **Cotton** (`SAR-CLD-2024`) | Mendeley DOI `10.17632/b3jy2p6k8w.2` (2,132 clean, 7 classes) | **Trained & Active** | `True` | `93.42%` (319 test) | `92.39%` | `models/crop_models/cotton_mobilenetv2.keras`, `docs/agricultural_safety/COTTON_INDIAN_KNOWLEDGE_BASE.md` |

---

## 2. Feature & Module Completion Matrix

| Feature / Module | Key File(s) | Status | Evidence & Test Results | Remaining Work |
| :--- | :--- | :--- | :--- | :--- |
| **Active Multi-Crop AI Models (Tomato, Potato, Chilli, Rice, Cotton)** | `src/predict.py`, `utils/crop_registry.py`, `FIVE_CROP_MODEL_SUMMARY.md`, `models/` | **Completed & Active** | All 5 independent MobileNetV2 models (`30` total classes) verified with leakage-free splits, BLB-vs-Tungro disambiguation, confidence uncertainty tiers, and Rice Blast/Sheath Blight unsupported notices. | Benchmark accuracy reflects dataset splits; collect field photos for local validation. |
| **Private Hugging Face Model Hosting** | `src/model_downloader.py`, `utils/data/model_hosting_manifest.json`, `docs/deployment/MODEL_HOSTING_GUIDE.md` | **Completed & Verified** | Private repo `pdhar8089/agriscan-ai-models` pinned at commit `414ab8242498f90b62d6ad1c79cffe2b188f9370`; read-only `HF_TOKEN` scope, byte size + SHA-256 verification, and cache reuse verified (`test_model_hosting.py`: 25/25). | Set Secrets in Streamlit Cloud UI on deployment. |
| **CIBRC Pesticide Safety & Indian Knowledge Base** | `utils/pesticide_verification.py`, `utils/recommendations.py`, `utils/data/indian_agricultural_kb.json` | **Completed (All 5 Crops)** | Live verified PPQS (`30.09.2026`) label claims, wrong-crop/expired/historical rejection, viral no-cure & non-infectious antimicrobial guards (`test_knowledge_base.py` + pipeline tests). | Periodic annual MUP re-verification (Sept 2027). |
| **Indian State/UT & District Selector** | `utils/location.py`, `utils/data/india_states_districts.json` | **Completed** | All **28 States + 8 Union Territories**, dynamic districts, TNAU vs National routing (`test_location.py`). | Confirm `001_indian_knowledge_base.sql` applied on Supabase project. |
| **SaaS UI, Separate Auth Screens & Bilingual Reports** | `app.py`, `utils/auth_ui.py`, `utils/ui_components.py`, `utils/translations.py`, `utils/report_generator.py` | **Completed** | Protected dashboard, separate Login / Registration / Forgot Password views, 5 crop cards, Care Guide filter, Scan History, Profile, EN/TA language toggle, PDF + Markdown downloads (`test_app.py`, `test_ui_auth.py`). | Add optional UI screenshots into `screenshots/`. |
| **Supabase Auth, PostgreSQL RLS & SQLite Fallback** | `utils/supabase_client.py`, `utils/database.py`, `supabase/migrations/001_indian_knowledge_base.sql` | **Completed & Tested** | Email Auth, reset password, user metadata, single-row deletion, SQLite fallback, and live read-only table connectivity verified (`test_supabase.py`). | Configure Secrets & Python 3.11 during Streamlit Cloud deployment. |
