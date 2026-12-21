# AI-Based Crop Disease Detection Using Deep Learning

An end-to-end computer vision, deep learning, and Indian agricultural advisory web application (**AgriScan AI**) that screens leaf photographs across **5 active crops and 30 health/disease categories** (**Tomato**, **Potato**, **Indian Hot Chilli**, **Rice**, and **Cotton**) using independent crop-specific **MobileNetV2 transfer-learning** models, **TensorFlow/Keras**, **Supabase PostgreSQL + SQLite fallback**, and **Streamlit**.

---

## 1. Abstract

Early and accurate detection of foliar diseases is essential to protect crop yields and minimize unnecessary pesticide application. This project develops a complete, modular AI-powered screening system built around Convolutional Neural Networks (CNNs). Starting with tomato leaves from the public PlantVillage dataset (`18,160` raw images across 10 classes), the pipeline enforces strict leakage-free dataset splitting using SHA-256 exact deduplication and perceptual-hash (`dHash`) near-duplicate clustering before training a two-stage `MobileNetV2` classifier. On the held-out test split of `2,724` unseen images, the model achieves **93.43% test accuracy** and **91.81% macro F1-score**. A responsive Streamlit web application provides real-time leaf upload, top-3 probability breakdowns, non-chemical preventive guidance, model performance inspection, and SQLite prediction history tracking.

---

## 2. Problem Statement

Farmers—especially smallholders in rural regions—often rely on manual visual inspection or delayed visits from agricultural extension officers to identify leaf diseases. Misdiagnosis or late detection leads to rapid disease spread, yield loss, and overuse of chemical sprays. Manual laboratory testing is reliable but expensive and slow. There is a need for an accessible, fast, and transparent preliminary leaf disease screening tool.

---

## 3. Existing System vs. Proposed System

| Aspect | Existing System | Proposed System |
| :--- | :--- | :--- |
| **Diagnosis Speed** | Slow manual inspection or lab turnaround | Instant CNN screening in seconds |
| **Accessibility** | Requires physical access to specialists | Runs locally in any browser via Streamlit |
| **Data Splitting** | Naive academic demos often leak near-duplicates across splits | SHA-256 deduplication + dHash near-duplicate grouping via `StratifiedGroupKFold` |
| **Transparency** | Black-box single label without caveats | Top-3 probabilities, low-confidence warning (`< 60%`), and expert confirmation disclaimer |
| **Record Keeping** | Paper notes or none | Lightweight SQLite history (`data/predictions.db`) without storing raw image bloat |

---

## 4. Project Objectives

1. Build a reproducible, leakage-free image preprocessing pipeline for PlantVillage leaf images.
2. Train and fine-tune a CPU-friendly transfer-learning CNN (`MobileNetV2`) with balanced class weights.
3. Evaluate model generalization honestly on a strictly held-out test dataset.
4. Provide structured agricultural reference guidance separating general prevention from expert-approved treatments.
5. Deliver a clean, multi-page Streamlit web interface backed by SQLite history and automated pytest tests.
6. Architect `config.py` and `utils/` cleanly so additional crops (Rice, Potato, Chilli) can be added easily later.

---

## 5. Features

- **Automated Dataset Acquisition & Auditing:** Resumable sparse download of Tomato classes from PlantVillage GitHub, image integrity verification, exact SHA-256 duplicate removal, and near-duplicate `dHash` clustering.
- **Two-Stage CNN Training:** Frozen ImageNet feature extraction followed by selective top-layer fine-tuning with `ModelCheckpoint`, `EarlyStopping`, and `ReduceLROnPlateau`.
- **Honest Evaluation Dashboard:** Clear separation of validation vs. held-out test metrics, per-class Precision/Recall/F1 table, training curves, and confusion matrix heatmap.
- **Interactive Disease Detection:** Photo upload (`JPG`, `JPEG`, `PNG`, `BMP`, `WEBP`) + live camera scan, top-3 confidence chart, preliminary warning banner, separated **Verified vs. Unavailable** management panels, and downloadable **PDF / Markdown** diagnosis reports.
- **Indian State & District Location Advisory:** Covers all **28 Indian States and 8 Union Territories** with dynamic district dropdowns, prioritizing **TNAU** advisories for Tamil Nadu and verified **ICAR / ICAR-NRIIPM / CIBRC** national guidance elsewhere without inventing district claims.
- **Verified Indian Pesticide Safety:** Validates chemical options strictly against current **PPQS / CIBRC (`30.09.2026`)** label claims (crop, target, formulation, dose, dilution, PHI), blocks viral-cure claims & restricted/expired chemicals, and displays KVK consultation notices whenever unverified.
- **English & Tamil (தமிழ்) Interface:** Bilingual UI navigation, disease explanations, cultural/biological guidance, and safety disclaimers.
- **Supabase Cloud Auth + SQLite Fallback:** User sign-in/sign-up, RLS-protected `public.predictions` history & `public.user_profiles` location persistence, single-row deletion, and offline SQLite fallback (`data/predictions.db`).

---

## 6. Technology Stack

- **Language:** Python 3.13
- **Deep Learning:** TensorFlow 2.22, Keras (`MobileNetV2`)
- **Image Processing:** Pillow, OpenCV
- **Data & Metrics:** NumPy, Pandas, Scikit-learn
- **Visualization:** Matplotlib, Seaborn
- **Web Frontend:** Streamlit (with English & தமிழ் localization, `fpdf2` PDF reports)
- **Cloud Database & Auth:** Supabase PostgreSQL + Supabase Auth (Row-Level Security) + SQLite fallback (`sqlite3`)
- **Official Data Parsing:** `beautifulsoup4`, `pypdf`
- **Testing & Notebooks:** Pytest (`42/42` passing), Jupyter Notebook (`nbformat`)

---

## 7. Dataset Details

- **Source:** [spMohanty/PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset) (`raw/color`)
- **Active Five-Crop Scope:** **30 total classes** (`25,733` clean images across Tomato `10`, Potato `3`, Indian Hot Chilli `6`, Rice `4`, Cotton `7`) — see [FIVE_CROP_MODEL_SUMMARY.md](FIVE_CROP_MODEL_SUMMARY.md) for per-crop datasets, licences, and evaluation metrics.
- **Audited Counts:**
  - Total raw files scanned: `18,160`
  - Corrupt images skipped: `0`
  - Exact SHA-256 duplicates removed: `14`
  - Total clean images: `18,146` (`18,116` near-duplicate `dHash` groups)
  - Leakage-free splits (`70% / 15% / 15%`): **Train:** `12,699` | **Validation:** `2,723` | **Test:** `2,724`

| PlantVillage Folder | Display Name | Raw Image Count |
| :--- | :--- | :---: |
| `Tomato___Bacterial_spot` | Tomato Bacterial Spot | 2,127 |
| `Tomato___Early_blight` | Tomato Early Blight | 1,000 |
| `Tomato___Late_blight` | Tomato Late Blight | 1,909 |
| `Tomato___Leaf_Mold` | Tomato Leaf Mold | 952 |
| `Tomato___Septoria_leaf_spot` | Tomato Septoria Leaf Spot | 1,771 |
| `Tomato___Spider_mites Two-spotted_spider_mite` | Tomato Spider Mites (Two-Spotted Spider Mite) | 1,676 |
| `Tomato___Target_Spot` | Tomato Target Spot | 1,404 |
| `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | Tomato Yellow Leaf Curl Virus (TYLCV) | 5,357 |
| `Tomato___Tomato_mosaic_virus` | Tomato Mosaic Virus (ToMV) | 373 |
| `Tomato___healthy` | Tomato Healthy | 1,591 |

---

## 8. System Architecture

```text
+-----------------------+      +-----------------------------+      +---------------------------+
| PlantVillage Raw Data | ---> | Data Preprocessing (Module) | ---> | Leakage-Free Splits (CSV) |
| (10 Tomato Classes)   |      | RGB, 224x224, [0,1], dHash  |      | Train / Val / Test        |
+-----------------------+      +-----------------------------+      +---------------------------+
                                                                                 |
                                                                                 v
+-----------------------+      +-----------------------------+      +---------------------------+
| Streamlit Web UI      | <--- | Independent Predictor       | <--- | MobileNetV2 CNN (.keras)  |
| (app.py - 4 Pages)    |      | (src/predict.py)            |      | 2-Stage Transfer Learning |
+-----------------------+      +-----------------------------+      +---------------------------+
         |                                      |
         v                                      v
+-----------------------+      +-----------------------------+
| SQLite History DB     |      | Disease Knowledge Base      |
| (data/predictions.db) |      | (utils/disease_info.py)     |
+-----------------------+      +-----------------------------+
```

---

## 9. Project Folder Structure

```text
AI-Based-Crop-Disease-Detection/
├── app.py                        # Multi-page Streamlit frontend
├── config.py                     # Central paths, hyperparameters, crop mapping
├── requirements.txt              # Python dependencies
├── pytest.ini                    # Pytest path configuration
├── README.md                     # Project documentation
├── .gitignore
├── dataset/
│   ├── README.md                 # Dataset download & setup guide
│   ├── dataset_summary.json      # Audited class & split counts
│   └── splits_manifest.csv       # Leakage-free train/val/test manifest
├── models/
│   ├── README.md                 # Model artifacts guide
│   ├── crop_disease_mobilenetv2.keras
│   ├── class_indices.json
│   ├── model_config.json
│   ├── preprocessing_config.json
│   └── training_history.json
├── notebooks/
│   └── crop_disease_training.ipynb
├── src/
│   ├── __init__.py
│   ├── data_preprocessing.py     # Download, validation, dedup, splits, tf.data
│   ├── model_utils.py            # MobileNetV2 builder & model loader
│   ├── train_model.py            # 2-stage training with class weights
│   ├── evaluate_model.py         # Held-out test metrics & plots
│   └── predict.py                # Independent inference module
├── utils/
│   ├── __init__.py
│   ├── disease_info.py           # Tomato educational disease cards
│   ├── database.py               # Supabase + SQLite prediction history CRUD
│   ├── supabase_client.py        # Reusable Supabase Auth & RLS client
│   ├── location.py               # 28 States + 8 UTs selector & profile sync
│   ├── pesticide_verification.py # CIBRC label safety validation & rejections
│   ├── recommendations.py        # Verified Indian regional IPM engine
│   ├── kb_importer.py            # CSV/HTML/PDF draft ingestion & human review log
│   ├── translations.py           # English & Tamil localization
│   ├── report_generator.py       # PDF & Markdown diagnosis report generator
│   └── data/
│       ├── india_states_districts.json
│       └── indian_agricultural_kb.json
├── supabase/
│   └── migrations/
│       └── 001_indian_knowledge_base.sql
├── results/
│   ├── README.md
│   ├── evaluation_metrics.json
│   ├── classification_report.json
│   ├── confusion_matrix.png
│   └── training_curves.png
├── screenshots/
│   └── README.md
└── tests/
    ├── README.md
    ├── test_app.py
    ├── test_database.py
    ├── test_knowledge_base.py
    ├── test_location.py
    ├── test_prediction.py
    ├── test_preprocessing.py
    └── test_supabase.py
```

---

## 10. Installation & Execution Instructions (Windows)

### Step 1: Create and activate virtual environment

```powershell
python -m venv venv
venv\Scripts\activate
```

### Step 2: Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 3: Download and preprocess the dataset

```powershell
python -m src.data_preprocessing --download
```

### Step 4: Train the MobileNetV2 CNN model

```powershell
python -m src.train_model
```

### Step 5: Evaluate on the held-out test set

```powershell
python -m src.evaluate_model
```

### Step 6: Run automated tests

```powershell
pytest -v
```

*(Latest verified run: `42 passed` across preprocessing, five-crop MobileNetV2 prediction & uncertainty checks, Rice BLB/Tungro disambiguation, Cotton 7-class category safety, SQLite/Supabase database & auth, location selector, CIBRC safety verification, bilingual reports, and Streamlit UI.)*

### Step 7: Optional Supabase Cloud Migration

1. Configure `.streamlit/secrets.toml` with `SUPABASE_URL` and your public/publishable `SUPABASE_KEY` (never use a service-role key in app code).
2. Run `supabase/migrations/001_indian_knowledge_base.sql` in the Supabase Dashboard → SQL Editor to create `user_profiles`, `treatment_sources`, `disease_treatment_knowledge`, `pesticide_label_claims`, and `treatment_verification_log` with Row-Level Security.

### Step 8: Launch the Streamlit web application

```powershell
streamlit run app.py
```

---

## 11. Five-Crop Model Benchmark Results & Dataset Attributions

All metrics below were measured directly on **held-out benchmark test splits** after SHA-256 deduplication and perceptual `dHash` group splitting (no cross-split leakage):

| Crop | Dataset Source & Licence Attribution | Clean Images (`Train / Val / Test`) | Classes | Best Val Acc | Held-Out Test Acc | Macro F1 | Results Directory |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Tomato** | PlantVillage (`spMohanty/PlantVillage-Dataset`, Research/Public) | `18,146` (`12,699 / 2,723 / 2,724`) | `10` | `92.73%` | **`93.43%`** | `91.81%` | `results/` |
| **Potato** | PlantVillage Potato Subset (Research/Public) | `2,152` (`1,506 / 322 / 324`) | `3` | `96.27%` | **`96.91%`** | `96.13%` | `results/potato/` |
| **Chilli** *(Indian Hot Chilli)* | Mendeley `DOI: 10.17632/ymt8k9bjkn.3` (`CC BY 4.0`, Krishna River Basin, India) | `1,852` (`1,296 / 277 / 279`) | `6` | `97.11%` | **`96.77%`** | `95.39%` | `results/chilli/` |
| **Rice** *(`RiceLeafBD`)* | Mendeley `DOI: 10.17632/kx9rx8p2mz.1` (`CC BY 4.0`, Rimi & Chowdhury) | `1,451` (`1,014 / 218 / 219`) | `4` | `88.53%` | **`85.84%`** | `86.13%` | `results/rice/` |
| **Cotton** *(`SAR-CLD-2024`)* | Mendeley `DOI: 10.17632/b3jy2p6k8w.2` (`CC BY 4.0`, Bishshash et al.) | `2,132` (`1,492 / 321 / 319`) | `7` | `93.15%` | **`93.42%`** | `92.39%` | `results/cotton/` |
| **Total** | **5 Audited Datasets** | **`25,733` Clean Images** | **`30`** | — | — | — | `results/` |

---

## 12. Application Screenshots

Live UI verification can be launched locally with `streamlit run app.py` and screenshots stored in `screenshots/`. Evaluation plots for all 5 crops (`training_curves.png`, `confusion_matrix.png`) are saved under `results/`.

---

## 13. Limitations & Safety Disclaimer

- Benchmark held-out test accuracies (`85.84%–96.91%`) reflect audited public dataset splits (PlantVillage / Mendeley) and **must not be represented as guaranteed real-world farm accuracy** under uncontrolled lighting, background clutter, or regional cultivar variation.
- Closed-set per-crop softmax classifiers: unlisted diseases (e.g., *Rice Blast*, *Rice Sheath Blight*, *Cotton Alternaria/Grey Mildew*) are unsupported and flagged with explicit warnings.
- Screening & decision-support aid only — viral diseases cannot be cured by chemical sprays, non-infectious conditions block antimicrobial recommendations, and every major treatment should be confirmed with a local KVK or certified agricultural officer.

---

## 14. Future Enhancements

- Add an automated Stage-1 crop-routing classifier and out-of-distribution / non-leaf rejection model.
- Expand Rice to cover **Rice Blast** and **Sheath Blight**, and collect wider field photographs for minority classes (`Cotton Leaf Variegation`, `Potato Healthy`, `Chilli Bacterial Spot`).
- Integrate **Grad-CAM** lesion heatmaps for visual explainability on predictions.
- Export quantized **TensorFlow Lite** weights for offline mobile deployment.

---

## 15. References

1. Hughes, D. P., & Salathé, M. (2015). *An open access repository of images on plant health to enable the development of mobile disease diagnostics.* ([PlantVillage GitHub](https://github.com/spMohanty/PlantVillage-Dataset))
2. Rimi, S. A., & Chowdhury, M. J. U. *RiceLeafBD: A Real-Field Image Dataset for Rice Leaf Disease Detection and Classification in Bangladesh.* Mendeley Data (`DOI: 10.17632/kx9rx8p2mz.1`, `CC BY 4.0`).
3. Bishshash, P. et al. *SAR-CLD-2024: A Comprehensive Dataset for Cotton Leaf Disease Detection.* Mendeley Data (`DOI: 10.17632/b3jy2p6k8w.2`, `CC BY 4.0`).
4. Krishna River Basin Indian Hot Chilli Leaf Dataset. Mendeley Data (`DOI: 10.17632/ymt8k9bjkn.3`, `CC BY 4.0`).
5. Sandler, M. et al. (2018). *MobileNetV2: Inverted Residuals and Linear Bottlenecks.* CVPR.
6. Official Indian Agricultural Authorities: **ICAR**, **ICAR-CICR**, **ICAR-NRIIPM**, **TNAU Agritech Portal**, and **PPQS / CIBRC** (`Major Uses of Pesticides as on 30.09.2026`).

---

## 16. Project Documentation Directory

- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) — Clean final directory tree & role of each folder
- [FIVE_CROP_MODEL_SUMMARY.md](FIVE_CROP_MODEL_SUMMARY.md) — Unified 5-crop architecture, 30 classes, dataset licences, benchmark metrics, and limitations
- [PROJECT_COMPLETION_TRACKER.md](PROJECT_COMPLETION_TRACKER.md) — Audit tracker with verified completion evidence (`42/42` pytest checks)
- [CLEANUP_REPORT.md](CLEANUP_REPORT.md) — Complete log of files moved, archived, and removed during cleanup
- [docs/datasets/](docs/datasets/) — Rice & Cotton dataset audits (`RICE_DATASET_AUDIT.md`, `COTTON_DATASET_AUDIT.md`)
- [docs/models/](docs/models/) — Cotton model evaluation & classification reports
- [docs/agricultural_safety/](docs/agricultural_safety/) — Official Indian sources, CIBRC pesticide verification rules, and Cotton KB/safety reports
- [docs/architecture/](docs/architecture/) — State/District selector & Supabase SQL schema docs

---

## 17. License

Released under the **MIT License** for academic and educational use.
