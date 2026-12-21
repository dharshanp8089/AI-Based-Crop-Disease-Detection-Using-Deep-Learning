# AgriScan AI — Project Structure

Clean directory architecture covering **5 active crop models (`30` classes, `25,733` clean benchmark images)**, private Hugging Face model hosting (`pdhar8089/agriscan-ai-models`), split-screen Supabase Auth UI, verified Indian agricultural advisories, SQLite fallback, and `70` automated `pytest` checks.

```text
AI PLANT/
├── app.py                                    # Protected Streamlit web app (EN/TA, Auth gate, 5 pages)
├── config.py                                 # Portable paths, 224x224 normalization & training parameters
├── .python-version                           # Pins Python 3.11 for Linux / Streamlit Cloud builds
├── requirements.txt                          # Production Linux-compatible dependencies
├── requirements-dev.txt                      # Development, pytest, and Jupyter dependencies
├── pytest.ini                                # Pytest discovery configuration
├── .gitignore                                # Excludes raw datasets, .keras weights, secrets, DBs & caches
│
├── README.md                                 # Complete project documentation & setup guide
├── FIVE_CROP_MODEL_SUMMARY.md                # Unified 5-crop (30-class) model benchmarks & attributions
├── PROJECT_COMPLETION_TRACKER.md             # Complete milestone & verification matrix
├── PROJECT_STRUCTURE.md                      # This workspace architecture document
│
├── docs/                                     # Organized engineering, safety & deployment documentation
│   ├── datasets/
│   │   ├── RICE_DATASET_AUDIT.md             # RiceLeafBD (DOI 10.17632/kx9rx8p2mz.1) quality/split audit
│   │   └── COTTON_DATASET_AUDIT.md           # SAR-CLD-2024 (DOI 10.17632/b3jy2p6k8w.2) quality/split audit
│   ├── models/
│   │   ├── COTTON_MODEL_EVALUATION.md        # Cotton MobileNetV2 training, size & latency evaluation
│   │   └── COTTON_CLASSIFICATION_REPORT.md   # Per-class precision/recall/F1 & confusion analysis
│   ├── agricultural_safety/
│   │   ├── INDIAN_AGRICULTURE_SOURCES.md          # Official portal audit
│   │   ├── PESTICIDE_VERIFICATION_GUIDE.md        # CIBRC safety gates & regulatory blocks
│   │   ├── COTTON_INDIAN_KNOWLEDGE_BASE.md        # 7-class EN/TA Indian Cotton management KB summary
│   │   └── COTTON_PESTICIDE_VERIFICATION_REPORT.md # 5 verified 30.09.2026 PPQS Cotton label claims
│   ├── architecture/
│   │   ├── LOCATION_FEATURE.md               # 28 States + 8 UTs dynamic regional routing
│   │   └── TREATMENT_DATABASE_SCHEMA.md      # Supabase PostgreSQL tables, FKs & RLS design
│   └── deployment/
│       ├── DEPLOYMENT_READINESS_REPORT.md    # Streamlit Cloud readiness audit & blockers check
│       ├── MODEL_HOSTING_GUIDE.md            # Private Hugging Face hosting & Secrets config
│       ├── PHASE_2_MODEL_HOSTING_REPORT.md   # Pinned private repo inventory & SHA-256 checks
│       └── hf_repo/README.md                 # Staged Hugging Face Model Card documentation
│
├── src/                                      # ML pipelines, downloader & prediction modules
│   ├── __init__.py
│   ├── data_preprocessing.py                 # SHA-256 & perceptual dHash deduplication, StratifiedGroupKFold
│   ├── model_downloader.py                   # Private HF downloader (HF_TOKEN), size/SHA-256 verify & cache
│   ├── model_utils.py                        # Shared MobileNetV2 builder & downloader-backed loader
│   ├── train_model.py                        # Tomato 10-class MobileNetV2 training pipeline
│   ├── evaluate_model.py                     # Held-out test evaluation & plot generation
│   ├── predict.py                            # CropDiseasePredictor + confidence/Rice/preliminary warnings
│   ├── train_potato.py                       # Potato 3-class pipeline
│   ├── prepare_chilli.py / train_chilli.py   # Indian Hot Chilli 6-class prep & training
│   ├── prepare_rice.py / train_rice.py       # RiceLeafBD 4-class prep, blur audit & training
│   └── prepare_cotton.py / train_cotton.py   # SAR-CLD-2024 7-class prep & training
│
├── utils/                                    # UI, auth, advisory engine, localization & database layer
│   ├── __init__.py
│   ├── auth_ui.py                            # Separate Login, Registration & Forgot Password screens
│   ├── ui_components.py                      # Reusable AgriTech SaaS CSS, SVG icons & cards
│   ├── crop_registry.py                      # 5-crop active model & hosting lookup helpers
│   ├── disease_info.py                       # Bilingual EN/TA descriptions & category tags (30 classes)
│   ├── image_quality.py                      # Corrupt, blank, resolution & blur validation
│   ├── kb_importer.py                        # Draft CSV/HTML/PDF KB ingestion & review logging
│   ├── location.py                           # Indian 36-territory state/district selector & profile sync
│   ├── pesticide_verification.py             # Strict CIBRC label validator & viral/non-infectious guards
│   ├── recommendations.py                    # Six advisory getters + safe fallback enforcement
│   ├── report_generator.py                   # UTF-8 Markdown & PDF (fpdf2) diagnosis export
│   ├── supabase_client.py                    # Supabase Auth & RLS client (publishable key only)
│   ├── database.py                           # Cloud + SQLite history CRUD & fallback
│   ├── translations.py                       # English & Tamil (தமிழ்) UI strings
│   └── data/
│       ├── five_crop_registry.json           # Active metadata & metrics for all 5 crops
│       ├── indian_agricultural_kb.json       # Verified sources, EN/TA disease KB & CIBRC label claims
│       ├── india_states_districts.json       # 28 States + 8 UTs district mapping
│       └── model_hosting_manifest.json       # Private HF manifest, pinned commit & SHA-256 digests
│
├── models/                                   # Local .keras weights (gitignored) & JSON mappings (tracked)
│   ├── README.md
│   ├── class_indices.json / model_config.json / preprocessing_config.json / training_history.json
│   └── crop_models/                          # Potato, Chilli, Rice & Cotton JSON configs & class mappings
│
├── results/                                  # Per-crop held-out metrics, confusion matrices & curves
│   ├── README.md
│   ├── evaluation_metrics.json / classification_report.json / confusion_matrix.png / training_curves.png
│   ├── potato/
│   ├── chilli/
│   ├── rice/
│   └── cotton/
│
├── dataset/                                  # Audited dataset summaries, attributions & split manifests
│   ├── README.md                             # Raw image directories & archives stay gitignored
│   ├── splits_manifest.csv
│   ├── potato_splits_manifest.csv / potato_dataset_summary.json / potato_quality_audit.json
│   ├── chilli_splits_manifest.csv / chilli_dataset_summary.json / chilli_quality_audit.json / chilli_source_attribution.json
│   ├── rice_splits_manifest.csv / rice_dataset_summary.json / rice_quality_audit.json / rice_source_attribution.json
│   └── cotton_splits_manifest.csv / cotton_dataset_summary.json / cotton_quality_audit.json / cotton_source_attribution.json
│
├── supabase/
│   └── migrations/
│       └── 001_indian_knowledge_base.sql     # PostgreSQL schema + RLS policies (predictions preserved)
│
├── .streamlit/
│   ├── config.toml                           # Streamlit UI theme configuration
│   ├── secrets.toml.example                  # Credential-free secrets template
│   └── secrets.toml                          # Local credentials (strictly git-ignored)
│
├── notebooks/
│   └── crop_disease_training.ipynb           # Reference Jupyter training notebook
│
├── screenshots/
│   └── README.md                             # UI screenshots placeholder directory
│
└── tests/                                    # Automated pytest suite (70/70 tests passing)
    ├── README.md
    ├── test_app.py
    ├── test_ui_auth.py
    ├── test_model_hosting.py
    ├── test_crop_registry.py
    ├── test_potato_pipeline.py
    ├── test_chilli_pipeline.py
    ├── test_rice_pipeline.py
    ├── test_cotton_pipeline.py
    ├── test_knowledge_base.py
    ├── test_location.py
    ├── test_prediction.py
    ├── test_preprocessing.py
    ├── test_database.py
    └── test_supabase.py
```
