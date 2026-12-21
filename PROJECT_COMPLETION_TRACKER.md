# AgriScan AI — Project Completion Tracker

**Updated:** 2026-12-18  
**Automated Verification:** `.\venv\Scripts\pytest.exe -v` → **42 / 42 passed** (Phase K Five-Crop Activation Complete: Tomato, Potato, Chilli, Rice & Cotton active across **30 classes**)

---

## 1. Five-Crop Expansion Status

| Crop | Dataset & Audit | Training Status | Active in Scanner | Held-Out Test Accuracy | Macro F1 | Key Artifacts |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Tomato** | PlantVillage (18,146 clean, 10 classes) | **Trained & Active** | `True` | `93.43%` (2,724 test) | `91.81%` | `models/crop_disease_mobilenetv2.keras` |
| **Potato** | PlantVillage (2,152 clean, 3 classes) | **Trained & Active** | `True` | `96.91%` (324 test) | `96.13%` | `models/crop_models/potato_mobilenetv2.keras` |
| **Chilli** (Indian Hot Chilli) | Mendeley DOI `10.17632/ymt8k9bjkn.3` (1,852 clean, 6 classes) | **Trained & Active** | `True` | `96.77%` (279 test) | `95.39%` | `models/crop_models/chilli_mobilenetv2.keras` |
| **Rice** (`RiceLeafBD`) | Mendeley DOI `10.17632/kx9rx8p2mz.1` (1,451 clean, 4 classes) | **Trained & Active** | `True` | `85.84%` (219 test) | `86.13%` | `models/crop_models/rice_mobilenetv2.keras` |
| **Cotton** (`SAR-CLD-2024`) | Mendeley DOI `10.17632/b3jy2p6k8w.2` (2,132 clean, 7 classes) | **Trained & Active** | **`True`** | `93.42%` (319 test) | `92.39%` | `models/crop_models/cotton_mobilenetv2.keras`, `docs/agricultural_safety/COTTON_INDIAN_KNOWLEDGE_BASE.md`, `docs/agricultural_safety/COTTON_PESTICIDE_VERIFICATION_REPORT.md` |

---

## 2. Feature & Module Completion Matrix

| Feature / Module | Key File(s) | Status | Evidence & Test Results | Remaining Work |
| :--- | :--- | :--- | :--- | :--- |
| **Active Multi-Crop AI Models (Tomato, Potato, Chilli, Rice, Cotton)** | `src/predict.py`, `utils/crop_registry.py`, `FIVE_CROP_MODEL_SUMMARY.md`, `models/` | **Completed & Active** | All 5 independent MobileNetV2 models (`30` total classes) verified with leakage-free splits, BLB-vs-Tungro disambiguation, confidence uncertainty tiers, and Rice Blast/Sheath Blight unsupported notices (`42/42` pytest checks). | Benchmark accuracy reflects dataset splits; collect field photos for local validation. |
| **Cotton MobileNetV2 + Phase K Full Integration** | `src/train_cotton.py`, `docs/models/COTTON_MODEL_EVALUATION.md`, `docs/models/COTTON_CLASSIFICATION_REPORT.md`, `docs/agricultural_safety/COTTON_INDIAN_KNOWLEDGE_BASE.md`, `docs/agricultural_safety/COTTON_PESTICIDE_VERIFICATION_REPORT.md` | **Completed & Active** | `93.42%` test accuracy (`92.39%` macro F1), 7 EN/TA KB records (TNAU + ICAR-CICR + NRIIPM), 5 verified `30.09.2026` Cotton CIBRC claims (`Carboxin` & `Streptocycline` excluded; Bacterial Blight uses KVK fallback on chemical tab), non-infectious guards active, exposed cleanly in Scanner & Care Guide. | Collect wider Indian field samples for Leaf Variegation (`17` held-out test samples). |
| **CIBRC Pesticide Safety & Indian Knowledge Base** | `utils/pesticide_verification.py`, `utils/recommendations.py`, `utils/data/indian_agricultural_kb.json` | **Completed (All 5 Crops)** | Live verified PPQS (`30.09.2026`) MUP label claims, wrong-crop/expired/historical rejection, viral no-cure & non-infectious antimicrobial guards (`test_knowledge_base.py`, `test_potato_pipeline.py`, `test_chilli_pipeline.py`, `test_rice_pipeline.py`, `test_cotton_pipeline.py`). | Periodic annual MUP re-verification (Sept 2027). |
| **Indian State/UT & District Selector** | `utils/location.py`, `utils/data/india_states_districts.json` | **Completed** | All **28 States + 8 Union Territories**, dynamic districts, TNAU vs National routing (`test_location.py`). | Apply SQL migration in Supabase Dashboard if not yet executed remotely. |
| **Streamlit Multi-Crop Web UI & Bilingual Reports** | `app.py`, `utils/translations.py`, `utils/report_generator.py` | **Completed** | Multi-crop Scanner selector (`Tomato`, `Potato`, `Chilli`, `Rice` only — Cotton hidden), EN/TA language toggle, PDF + Markdown download, Care Guide active-crop isolation (`test_app.py`). | Visual screenshots optional in `screenshots/`. |
| **Supabase Auth, PostgreSQL RLS & SQLite Fallback** | `utils/supabase_client.py`, `utils/database.py`, `supabase/migrations/001_indian_knowledge_base.sql` | **Completed with Fallback** | Email Auth, single-row deletion, SQLite fallback, and live read-only Supabase connectivity verified (`test_supabase.py` 6/6). | Confirm SQL migration applied on remote Supabase project if persisting `user_profiles` cloud-side. |
