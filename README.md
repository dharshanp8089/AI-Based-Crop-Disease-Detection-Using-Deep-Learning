# AgriScan AI — AI-Based Crop Disease Detection and Indian Agricultural Management Advisor

**AgriScan AI** is an end-to-end computer vision, deep learning, and Indian agricultural advisory web platform built with **TensorFlow/Keras (`MobileNetV2`)**, **Streamlit**, **Supabase Authentication & PostgreSQL (with SQLite fallback)**, and **Hugging Face Hub** private model hosting. It screens uploaded or camera-captured leaf photographs across **five crops and 30 disease/health classes**, pairs results with bilingual (**English** and **Tamil**) crop-management guidance tailored to **28 Indian States and 8 Union Territories**, validates chemical recommendations strictly against current **CIBRC / PPQS** registrations, and exports structured **PDF** and **Markdown** reports.

**Live Application:** [https://agriscan-ai-crop-disease-detection.streamlit.app/](https://agriscan-ai-crop-disease-detection.streamlit.app/)

---

## 1. Project Overview

**Tagline:** *Smart Crop Diagnosis. Healthier Harvests.*

AgriScan AI addresses rapid preliminary foliar disease screening for Indian agriculture. Each crop runs through its own dedicated, leakage-free **MobileNetV2** model trained on deduplicated public benchmark splits rather than a naive mixed-label multi-crop classifier. Predictions include real softmax confidence scores, top-3 condition rankings, low-confidence and differential warnings (e.g., Rice Bacterial Leaf Blight vs. Tungro Virus), regional Indian advisory routing (TNAU for Tamil Nadu; verified ICAR / NRIIPM / CIBRC national guidance elsewhere), and authenticated per-user prediction history.

---

## 2. Problem Statement

Field farmers often depend on manual visual inspection or delayed visits to agricultural extension offices to identify foliar crop diseases. Late identification or guesswork between fungal, bacterial, viral, insect, and nutrient conditions leads to crop loss and unnecessary or improper chemical spraying. Farmers need an accessible screening tool that:
1. Identifies foliar conditions rapidly from ordinary photographs.
2. Clearly separates infectious diseases from viral and non-infectious abiotic/nutritional stresses.
3. Never fabricates unverified pesticide dosages or claims direct chemical cures for plant viruses.

---

## 3. Project Objectives

1. Build reproducible, leakage-free dataset preprocessing pipelines using SHA-256 exact deduplication and perceptual `dHash` near-duplicate clustering via `StratifiedGroupKFold`.
2. Train and evaluate independent class-weighted **MobileNetV2** (`224×224×3` RGB) models for five core Indian crops (`30` total classes).
3. Securely host trained `.keras` weights in a **private Hugging Face Hub** repository with immutable commit pinning, byte-size checks, SHA-256 verification, and local caching.
4. Provide authenticated Streamlit access via **Supabase Auth**, PostgreSQL Row-Level Security (`RLS`), and automatic **SQLite** fallback when offline.
5. Enforce statutory **CIBRC / PPQS** pesticide label safety rules and deliver bilingual **English / தமிழ் (Tamil)** disease explanations and downloadable reports.

---

## 4. Key Features

- **Five Crop-Specific MobileNetV2 Models (`30` Classes):** Independent inference routing for **Tomato** (`10`), **Potato** (`3`), **Indian Hot Chilli** (`6`), **Rice** (`4`), and **Cotton** (`7`).
- **Separate Supabase Authentication Screens:** Dedicated **Login**, **Registration** (with live password requirement indicators and email confirmation support), and **Forgot Password** recovery views protecting dashboard pages.
- **Real-Time Leaf Scanner Workspace:** Interactive crop selection cards, drag-and-drop image upload (`JPG`, `JPEG`, `PNG`, `BMP`, `WEBP`), live camera capture, auto-analyze switch, confidence meter bar, top-3 predictions, and uncertainty warnings.
- **Verified Indian Agricultural Advisory & Pesticide Safety:**
  - Supports **28 Indian States + 8 Union Territories** with dynamic district selection persisted to `public.user_profiles`.
  - Enforces exact crop + target matching against verified CIBRC label entries (`utils/pesticide_verification.py`), blocks restricted/outdated chemicals, separates vector control from viral no-cure rules, and displays KVK consultation notices when verification is unavailable.
- **Bilingual English & Tamil (தமிழ்) Interface + Exportable Reports:** Switch languages across UI views, advisories, and downloadable UTF-8 Markdown / `fpdf2` PDF reports.
- **Authenticated Cloud Scan History & SQLite Fallback:** User-scoped PostgreSQL storage in `public.predictions` (no uploaded image binaries persisted), single-record deletion, CSV export, and offline `data/predictions.db` fallback.

---

## 5. Supported Crops and Disease Classes (`30` Total)

| Crop | Classes | Supported Labels |
| :--- | :---: | :--- |
| **Tomato** | **10** | Bacterial Spot, Early Blight, Late Blight, Leaf Mold, Septoria Leaf Spot, Spider Mites (Two-Spotted Spider Mite), Target Spot, Tomato Yellow Leaf Curl Virus (TYLCV), Tomato Mosaic Virus (ToMV), Healthy |
| **Potato** | **3** | Early Blight, Late Blight, Healthy |
| **Chilli** *(Indian Hot Chilli)* | **6** | Bacterial Spot, Cercospora Leaf Spot, Curl Virus, Healthy Leaf, Nutrition Deficiency, White Spot |
| **Rice** | **4** | Bacterial Leaf Blight, Brown Spot, Healthy Leaf, Tungro Virus *(Rice Blast & Sheath Blight unsupported)* |
| **Cotton** | **7** | Bacterial Blight, Curl Virus, Healthy Leaf, Herbicide Growth Damage, Leaf Hopper / Jassids, Leaf Redding, Leaf Variegation |
| **Total** | **30** | **5 independent crop-specific MobileNetV2 classifiers** |

---

## 6. Technology Stack

- **Programming Language:** Python (`3.11` pinned for cloud parity via `.python-version`)
- **Deep Learning:** TensorFlow (`>=2.22.0,<2.23.0`), Keras (`MobileNetV2` transfer learning)
- **Web Frontend:** Streamlit (`app.py`, `utils/ui_components.py`, `utils/auth_ui.py`)
- **Image Processing:** OpenCV (`opencv-python-headless`), Pillow
- **Data Processing & Evaluation:** NumPy, Pandas, Scikit-learn, Matplotlib, Seaborn
- **Database & Auth:** Supabase Auth + PostgreSQL (Row-Level Security) with SQLite (`sqlite3`) fallback
- **Model Hosting:** Private Hugging Face Hub (`pdhar8089/agriscan-ai-models`) with SHA-256 on-demand verification (`src/model_downloader.py`)
- **Report Export & Parsing:** `fpdf2` (PDF reports), `beautifulsoup4`, `pypdf`
- **Automated Testing:** `pytest` (in `requirements-dev.txt`)

---

## 7. System Architecture

```text
  [ User Browser (Streamlit Web App - Login / Register / Forgot Password) ]
                                     |
                        Supabase Auth (JWT + RLS)
                                     v
  [ Authenticated Workspace: Home | Scanner | Care Guide | History | Profile ]
        |                            |                               |
        v                            v                               v
  crop_registry.py          src/predict.py                   utils/recommendations.py
  (5 Active Crops)      (224x224 RGB [0,1] Norm)             (TNAU / ICAR / KVK Router)
        |                            |                               |
        +------> src/model_downloader.py                             v
                 - Local weights first (models/)          utils/pesticide_verification.py
                 - Cached weights (/tmp or ~/.cache)      (CIBRC Crop & Target Label Gate)
                 - Private HF Hub (Bearer HF_TOKEN,                  |
                   pinned SHA, byte-size + SHA-256)                  v
                                                          utils/database.py (RLS / SQLite)
```

---

## 8. Project Folder Structure

```text
AI PLANT/
├── app.py                              # Protected multi-page Streamlit application
├── config.py                           # Portable paths, hyperparameters, crop defaults
├── .python-version                     # Pins Python 3.11 for deterministic Linux/cloud builds
├── requirements.txt                    # Production dependencies (headless OpenCV, TF >=2.22.0,<2.23.0)
├── requirements-dev.txt                # Dev, Jupyter notebook, and pytest dependencies
├── pytest.ini                          # Pytest test discovery configuration
├── .gitignore                          # Excludes secrets, .keras binaries, raw datasets, DBs & caches
├── README.md                           # Main project & setup documentation
├── FIVE_CROP_MODEL_SUMMARY.md          # Complete 5-crop metrics, licences, and safety notes
├── PROJECT_COMPLETION_TRACKER.md       # Feature completion matrix and evidence
├── PROJECT_STRUCTURE.md                # Full repository directory architecture
├── .streamlit/
│   ├── config.toml                     # Brand light theme (#14532D / #F8FAF7)
│   └── secrets.toml.example            # Credential-free template for Supabase & HF secrets
├── src/
│   ├── data_preprocessing.py           # Validation, SHA-256/dHash dedup, StratifiedGroupKFold
│   ├── model_utils.py                  # MobileNetV2 builder & downloader-backed model loader
│   ├── model_downloader.py             # Private HF downloader, size/SHA-256 verify, local cache
│   ├── predict.py                      # CropDiseasePredictor, uncertainty & crop-specific notices
│   ├── evaluate_model.py               # Held-out test evaluation & plot generation
│   ├── train_model.py                  # Tomato 10-class training pipeline
│   ├── prepare_chilli.py / _cotton.py / _rice.py
│   └── train_potato.py / _chilli.py / _rice.py / _cotton.py
├── utils/
│   ├── auth_ui.py                      # Separate Login, Registration, and Forgot Password screens
│   ├── ui_components.py                # Reusable SaaS styling, SVG icons, cards, hero & empty states
│   ├── crop_registry.py                # 5-crop registry & hosting metadata integration
│   ├── disease_info.py                 # Bilingual disease metadata across all 30 classes
│   ├── image_quality.py                # Corrupt, blank, resolution, and blur validation
│   ├── kb_importer.py                  # Draft KB ingestion & verification workflow
│   ├── location.py                     # 28 States + 8 UTs district data & user_profiles sync
│   ├── pesticide_verification.py       # CIBRC crop/target verification & viral/abiotic guards
│   ├── recommendations.py              # Six regional advisory query getters + safe fallback
│   ├── report_generator.py             # PDF & Markdown diagnosis report exporter
│   ├── supabase_client.py              # Anon-key Supabase Auth & RLS client
│   ├── database.py                     # Supabase CRUD + SQLite local fallback
│   ├── translations.py                 # English & Tamil localization dictionary
│   └── data/
│       ├── five_crop_registry.json
│       ├── india_states_districts.json
│       ├── indian_agricultural_kb.json
│       └── model_hosting_manifest.json
├── models/
│   ├── README.md
│   ├── class_indices.json / model_config.json / training_history.json
│   └── crop_models/                    # Class-index, config & history JSONs for Potato/Chilli/Rice/Cotton
├── dataset/                            # Audited dataset summaries, attributions & CSV split manifests
├── results/                            # Per-crop evaluation JSONs, confusion matrices & training curves
├── supabase/
│   └── migrations/
│       └── 001_indian_knowledge_base.sql
├── docs/
│   ├── agricultural_safety/
│   ├── architecture/
│   ├── datasets/
│   ├── deployment/
│   └── models/
├── screenshots/                        # Placeholder directory for UI screenshots
└── tests/                              # Complete automated pytest suite (70 tests)
```

---

## 9. Installation Instructions (Windows) & Python 3.11 Setup

### Step 1: Set up Python `3.11` Virtual Environment
Install **Python 3.11** (matching [`.python-version`](.python-version) and Streamlit Community Cloud's supported runtime) and create an isolated environment:

```powershell
py -3.11 -m venv venv
.\venv\Scripts\activate
```

*(If running locally with a newer Python ≥ 3.10 such as Python 3.13, `tensorflow>=2.22.0,<2.23.0` also installs cleanly.)*

### Step 2: Install Dependencies
- For application execution (production dependencies only):
  ```powershell
  pip install -r requirements.txt
  ```
- For local testing and notebook work (includes `pytest`, `jupyter`, `nbformat`, `ipykernel`):
  ```powershell
  pip install -r requirements-dev.txt
  ```

---

## 10. Environment, Private Hugging Face & Supabase Configuration

Copy [`.streamlit/secrets.toml.example`](.streamlit/secrets.toml.example) to `.streamlit/secrets.toml` (already excluded by `.gitignore` — **never commit real credentials to Git**):

```toml
# Supabase PostgreSQL & Auth (anon / publishable key only; never use service_role)
SUPABASE_URL = "https://<your-project-id>.supabase.co"
SUPABASE_KEY = "<your-supabase-anon-or-publishable-key>"

# Private Hugging Face Model Hosting (immutable pinned commit)
HF_MODEL_REPO_ID = "pdhar8089/agriscan-ai-models"
HF_MODEL_REVISION = "414ab8242498f90b62d6ad1c79cffe2b188f9370"

# Fine-grained read-only token for the private repository
HF_TOKEN = "<your-read-only-hf-token>"

# Writable cache directory on Linux / Streamlit Community Cloud
AGRISCAN_MODEL_CACHE_DIR = "/tmp/agriscan_models"
```

### Private Hugging Face Hosting Setup
- Trained `.keras` weights (`108,439,705` bytes total) are hosted privately at `pdhar8089/agriscan-ai-models` pinned to commit `414ab8242498f90b62d6ad1c79cffe2b188f9370` (see [docs/deployment/MODEL_HOSTING_GUIDE.md](docs/deployment/MODEL_HOSTING_GUIDE.md)).
- Locally, `src/model_downloader.py` uses valid `.keras` weights in `models/` first without network calls; in cloud environments without local binaries, it streams only the selected crop on demand using `Authorization: Bearer <HF_TOKEN>`, validates `Content-Length`, exact `file_size_bytes`, and `sha256` checksums before caching.

### Supabase Configuration
1. Create a Supabase project and enable Email Authentication.
2. Execute [`supabase/migrations/001_indian_knowledge_base.sql`](supabase/migrations/001_indian_knowledge_base.sql) in **Supabase Dashboard → SQL Editor** to configure `public.user_profiles` and knowledge-base tables alongside existing `public.predictions` under strict Row-Level Security (`auth.uid() = user_id`).
3. Configure `SUPABASE_URL` and the public/publishable `SUPABASE_KEY` in `.streamlit/secrets.toml` (never `service_role`).

---

## 11. Running the Streamlit Application

```powershell
.\venv\Scripts\streamlit.exe run app.py
```

### Application Pages & Features
- **Authentication Gate ([`utils/auth_ui.py`](utils/auth_ui.py)):**
  - **Login:** Email/password sign-in via Supabase Auth, show/hide password toggle, session email recall convenience, Forgot Password link, and English/Tamil toggle.
  - **Registration:** Full name, email, password strength checklist (`>= 8` chars, letter, digit, confirmation match), disclaimer acceptance, duplicate-submission prevention, and email confirmation guidance.
  - **Forgot Password:** Triggers Supabase `reset_password_for_email`.
- **Home Dashboard:** Real KPI counts (`5` crops, `30` classes, user's actual scans & flagged detections), five quick-launch crop cards, recent scan table, and IPM workflow tips.
- **Crop Disease Detection Scanner:** Five interactive crop cards synced with crop model selector, drag-and-drop photo uploader & live camera capture, auto-analyze option, top-3 predictions, bilingual diagnostic tabs, and downloadable **PDF / Markdown** reports.
- **Multi-Crop Care Guide:** Keyword search + crop filter across all `30` classes, displaying localized symptoms, cultural/biological IPM, verified CIBRC options, and Indian crop coverage status.
- **Scan History:** Searchable prediction log with single-record deletion, bulk clear, CSV export, and automatic local SQLite fallback status indicator.
- **Profile:** Displays signed-in account metadata, regional **State/UT (36 total) + District** selector persisted to `user_profiles`, preferred display language, and Sign Out button.

---

## 12. English, Tamil & Indian Agricultural Advisory Safety

- **Bilingual Support ([`utils/translations.py`](utils/translations.py)):** Toggle seamlessly between **English** and **தமிழ் (Tamil)** on both authentication screens and inside the authenticated workspace.
- **Regional Advisory Routing ([`utils/location.py`](utils/location.py), [`utils/recommendations.py`](utils/recommendations.py)):**
  - When **Tamil Nadu** is selected, advisories prioritize verified **Tamil Nadu Agricultural University (TNAU)** IPM practices combined with national CIBRC labels and district KVK escalation.
  - For the remaining **27 States and 8 Union Territories**, the system applies verified national **ICAR / ICAR-NRIIPM / CIBRC** guidance without assuming Tamil Nadu state rules apply nationwide.
- **Pesticide Safety Gate ([`utils/pesticide_verification.py`](utils/pesticide_verification.py)):**
  - Every chemical option requires verified crop, target, formulation, dose, dilution, and pre-harvest interval (`PHI`).
  - Viral conditions (*TYLCV*, *ToMV*, *Chilli Curl Virus*, *Rice Tungro Virus*, *Cotton Curl Virus*) explicitly warn that chemical sprays cannot cure viral infections and isolate vector-control notes cleanly.
  - Non-infectious/healthy outputs (`Healthy`, `Chilli Nutrition Deficiency`, `Cotton Herbicide Growth Damage`, `Cotton Leaf Redding`, `Cotton Leaf Variegation`) block antimicrobial spray suggestions.
  - Unverified entries display `"Chemical treatment could not be verified. Please consult your local KVK or agricultural officer."`

---

## 13. Model Evaluation Results

All accuracies below were measured on held-out **dataset test splits** (`70% / 15% / 15%` stratified group splits after SHA-256 & perceptual `dHash` deduplication). **Important:** These numbers represent dataset test-split performance on benchmark imagery and **not guaranteed real-world farm accuracy** under uncontrolled field conditions.

| Crop | Dataset Source & Licence | Clean Dataset (`Train / Val / Test`) | Classes | Best Val Acc | Held-Out Test Acc | Macro F1 | Evaluation Reports & Plots |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Tomato** | PlantVillage (`spMohanty/PlantVillage-Dataset`, Research/Public) | `18,146` (`12,699 / 2,723 / 2,724`) | `10` | `92.73%` | **`93.43%`** | `91.81%` | [`results/`](results/) |
| **Potato** | PlantVillage Potato Subset (Research/Public) | `2,152` (`1,506 / 322 / 324`) | `3` | `96.27%` | **`96.91%`** | `96.13%` | [`results/potato/`](results/potato/) |
| **Chilli** *(Indian Hot Chilli)* | Mendeley [`10.17632/ymt8k9bjkn.3`](https://doi.org/10.17632/ymt8k9bjkn.3) (`CC BY 4.0`) | `1,852` (`1,296 / 277 / 279`) | `6` | `97.11%` | **`96.77%`** | `95.39%` | [`results/chilli/`](results/chilli/) |
| **Rice** *(`RiceLeafBD`)* | Mendeley [`10.17632/kx9rx8p2mz.1`](https://doi.org/10.17632/kx9rx8p2mz.1) (`CC BY 4.0`) | `1,451` (`1,014 / 218 / 219`) | `4` | `88.53%` | **`85.84%`** | `86.13%` | [`results/rice/`](results/rice/) |
| **Cotton** *(`SAR-CLD-2024`)* | Mendeley [`10.17632/b3jy2p6k8w.2`](https://doi.org/10.17632/b3jy2p6k8w.2) (`CC BY 4.0`) | `2,132` (`1,492 / 321 / 319`) | `7` | `93.15%` | **`93.42%`** | `92.39%` | [`results/cotton/`](results/cotton/) |
| **Total** | **5 Audited Datasets** | **`25,733` Clean Images** | **`30`** | — | — | — | — |

---

## 14. Screenshots & Evaluation Visuals

- **UI Screenshots Placeholder:** No captured UI screenshots are bundled yet. Add PNG screenshots (`login.png`, `dashboard.png`, `scanner.png`, `history.png`) inside [`screenshots/`](screenshots/README.md) when ready.
- **Model Evaluation Charts:** Real confusion matrices and training/validation curves are stored in [`results/`](results/) (e.g., [`results/confusion_matrix.png`](results/confusion_matrix.png), [`results/potato/confusion_matrix.png`](results/potato/confusion_matrix.png), [`results/chilli/confusion_matrix.png`](results/chilli/confusion_matrix.png), [`results/rice/confusion_matrix.png`](results/rice/confusion_matrix.png), [`results/cotton/confusion_matrix.png`](results/cotton/confusion_matrix.png)).

---

## 15. Security & Privacy

- **Zero Exposed Credentials:** Secrets (`.streamlit/secrets.toml`), SQLite databases (`/data/`), local caches (`models/.cache/`), and `.keras` weights remain excluded via [`.gitignore`](.gitignore). Only public/anon Supabase keys and fine-grained read-only Hugging Face tokens (`repo.content.read`) are supported.
- **Row-Level Security:** All Supabase user history (`predictions`) and location settings (`user_profiles`) isolate per-user access via `auth.uid() = user_id`.
- **No Stored Leaf Image Binaries:** Uploaded photographs are processed strictly in memory during inference and never stored in SQLite or Supabase PostgreSQL.

---

## 16. Testing Instructions

Run the complete automated verification suite:

```powershell
.\venv\Scripts\pytest.exe -v
```

Latest verified test run covers **`70 passed`** checks across:
- UI & Authentication screens ([`test_app.py`](tests/test_app.py), [`test_ui_auth.py`](tests/test_ui_auth.py))
- Private Hugging Face hosting, pinned commit resolution, SHA-256/byte-size checks, and local cache reuse ([`test_model_hosting.py`](tests/test_model_hosting.py))
- Preprocessing, image quality, and five-crop training/evaluation/safety pipelines ([`test_preprocessing.py`](tests/test_preprocessing.py), [`test_prediction.py`](tests/test_prediction.py), [`test_crop_registry.py`](tests/test_crop_registry.py), [`test_potato_pipeline.py`](tests/test_potato_pipeline.py), [`test_chilli_pipeline.py`](tests/test_chilli_pipeline.py), [`test_rice_pipeline.py`](tests/test_rice_pipeline.py), [`test_cotton_pipeline.py`](tests/test_cotton_pipeline.py))
- Supabase Auth/RLS, SQLite fallback, Indian locations, and CIBRC knowledge base safety ([`test_supabase.py`](tests/test_supabase.py), [`test_database.py`](tests/test_database.py), [`test_location.py`](tests/test_location.py), [`test_knowledge_base.py`](tests/test_knowledge_base.py))

---

## 17. Limitations

- **Benchmark Split Generalization:** Held-out test metrics reflect curated dataset distributions rather than uncontrolled natural farm variability.
- **Closed-Set Crop & Condition Scope:** Users select the crop first; unlisted diseases (such as Rice Blast or Rice Sheath Blight) cannot be classified as novel labels and trigger explicit unsupported-condition notices.
- **Small Test Sub-Samples:** Minority classes (`Potato Healthy`: `24` test images; `Chilli Bacterial Spot`: `23`; `Cotton Leaf Variegation`: `17`) require additional Indian field samples for broader robustness.
- **Preliminary Screening Only:** Always verify field diagnosis and chemical intervention decisions with an authorized local KVK or agricultural extension officer.

---

## 18. Future Enhancements

- Train a Stage-1 automated plant-species router and non-leaf out-of-distribution rejection model.
- Expand Rice coverage to Rice Blast and Sheath Blight and incorporate real farm photographs for minority classes.
- Add Grad-CAM lesion localization overlays for prediction explainability.
- Support quantized TensorFlow Lite inference for offline mobile edge clients.

---

## 19. Documentation Index

- [`FIVE_CROP_MODEL_SUMMARY.md`](FIVE_CROP_MODEL_SUMMARY.md) — Benchmark metrics, class list, attributions, and safety rules
- [`PROJECT_COMPLETION_TRACKER.md`](PROJECT_COMPLETION_TRACKER.md) — Engineering milestones & verification tracker
- [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md) — Clean workspace tree & file roles
- [`docs/deployment/MODEL_HOSTING_GUIDE.md`](docs/deployment/MODEL_HOSTING_GUIDE.md) — Private Hugging Face hosting & Secrets guide
- [`docs/deployment/DEPLOYMENT_READINESS_REPORT.md`](docs/deployment/DEPLOYMENT_READINESS_REPORT.md) — Streamlit Community Cloud & dependency readiness audit
- [`docs/deployment/PHASE_2_MODEL_HOSTING_REPORT.md`](docs/deployment/PHASE_2_MODEL_HOSTING_REPORT.md) — Pinned private model inventory & checksums
- [`docs/datasets/`](docs/datasets/) — Rice (`RICE_DATASET_AUDIT.md`) & Cotton (`COTTON_DATASET_AUDIT.md`) dataset audits
- [`docs/models/`](docs/models/) — Cotton classification & evaluation reports
- [`docs/agricultural_safety/`](docs/agricultural_safety/) — Official Indian sources, CIBRC rules, and Cotton KB/safety verification
- [`docs/architecture/`](docs/architecture/) — Regional routing (`LOCATION_FEATURE.md`) & Supabase schema (`TREATMENT_DATABASE_SCHEMA.md`)

---

## 20. Live Application, Author & GitHub Repository

- **Live Web App (Streamlit Community Cloud):** [https://agriscan-ai-crop-disease-detection.streamlit.app/](https://agriscan-ai-crop-disease-detection.streamlit.app/)
- **Maintainer:** Dharshan P (`pdhar8089` / `dharshanp8089`)
- **GitHub Repository:** [https://github.com/dharshanp8089/AI-Based-Crop-Disease-Detection-Using-Deep-Learning](https://github.com/dharshanp8089/AI-Based-Crop-Disease-Detection-Using-Deep-Learning)
