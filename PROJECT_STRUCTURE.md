# AgriScan AI — Project Structure

Final clean directory architecture covering **5 active crop models (`30` classes, `25,733` clean images)**, verified Indian agricultural advisories, Streamlit UI, Supabase PostgreSQL + SQLite fallback, and `42` automated `pytest` checks.

```text
AI PLANT/
├── app.py                              # Multi-crop Streamlit web app (EN/TA, Auth, Advisory, History)
├── config.py                           # Portable paths, 224x224 normalization & training parameters
├── requirements.txt                    # Python dependencies
├── pytest.ini                          # Pytest discovery configuration
├── .gitignore                          # Excludes raw datasets, model binaries, secrets & caches
│
├── README.md                           # Main project overview, 5-crop results & setup guide
├── FIVE_CROP_MODEL_SUMMARY.md          # Unified 5-crop (30-class) model benchmarks & attributions
├── PROJECT_COMPLETION_TRACKER.md       # Complete milestone & verification matrix
├── PROJECT_STRUCTURE.md                # This workspace architecture document
├── CLEANUP_REPORT.md                   # Log of moved, archived, and removed files
│
├── docs/                               # Organized engineering & regulatory documentation
│   ├── datasets/
│   │   ├── RICE_DATASET_AUDIT.md       # RiceLeafBD (DOI 10.17632/kx9rx8p2mz.1) quality/split audit
│   │   └── COTTON_DATASET_AUDIT.md     # SAR-CLD-2024 (DOI 10.17632/b3jy2p6k8w.2) quality/split audit
│   ├── models/
│   │   ├── COTTON_MODEL_EVALUATION.md      # Cotton MobileNetV2 training, size & latency evaluation
│   │   └── COTTON_CLASSIFICATION_REPORT.md # Per-class precision/recall/F1 & confusion analysis
│   ├── agricultural_safety/
│   │   ├── INDIAN_AGRICULTURE_SOURCES.md        # Live source portal audit
│   │   ├── PESTICIDE_VERIFICATION_GUIDE.md      # CIBRC safety gates & regulatory blocks
│   │   ├── COTTON_INDIAN_KNOWLEDGE_BASE.md      # 7-class EN/TA Indian Cotton management KB summary
│   │   └── COTTON_PESTICIDE_VERIFICATION_REPORT.md # 5 verified 30.09.2026 PPQS Cotton label claims
│   ├── architecture/
│   │   ├── LOCATION_FEATURE.md              # 28 States + 8 UTs dynamic regional routing
│   │   └── TREATMENT_DATABASE_SCHEMA.md     # Supabase PostgreSQL tables, FKs & RLS design
│   └── archive/
│       └── DATA_SOURCE_VERIFICATION_REPORT.md # Historical HTTP portal & draft ingestion audit
│
├── src/                                # ML pipelines (preprocessing, training, evaluation, prediction)
│   ├── __init__.py
│   ├── data_preprocessing.py           # SHA-256 & perceptual dHash deduplication, StratifiedGroupKFold
│   ├── model_utils.py                  # Shared MobileNetV2 transfer-learning builder & I/O
│   ├── train_model.py                  # Tomato 10-class MobileNetV2 training pipeline
│   ├── evaluate_model.py               # Held-out test evaluation & plot generation
│   ├── predict.py                      # CropDiseasePredictor + confidence/Rice/preliminary warnings
│   ├── train_potato.py                 # Potato 3-class pipeline
│   ├── prepare_chilli.py               # Indian Hot Chilli download & audit
│   ├── train_chilli.py                 # Chilli 6-class training & evaluation
│   ├── prepare_rice.py                 # RiceLeafBD download & audit
│   ├── train_rice.py                   # Rice 4-class training, blur audit & evaluation
│   ├── prepare_cotton.py               # SAR-CLD-2024 resumable download & audit
│   └── train_cotton.py                 # Cotton 7-class training, latency benchmark & evaluation
│
├── utils/                              # Advisory engine, localization, verification & database layer
│   ├── __init__.py
│   ├── crop_registry.py                # 5-crop active model lookup helpers
│   ├── disease_info.py                 # Bilingual EN/TA descriptions & category tags (30 classes)
│   ├── image_quality.py                # Corrupt, blank, resolution & blur validation
│   ├── kb_importer.py                  # Draft CSV/HTML/PDF KB ingestion & review logging
│   ├── location.py                     # Indian 36-territory state/district selector & profile sync
│   ├── pesticide_verification.py       # Strict CIBRC label validator & viral/non-infectious guards
│   ├── recommendations.py              # Six advisory getters + safe fallback enforcement
│   ├── report_generator.py             # UTF-8 Markdown & PDF (fpdf2) diagnosis export
│   ├── supabase_client.py              # Supabase Auth & RLS client (publishable key only)
│   ├── database.py                     # Cloud + SQLite history CRUD & fallback
│   ├── translations.py                 # English & Tamil (தமிழ்) UI strings
│   └── data/
│       ├── five_crop_registry.json     # Active metadata & metrics for Tomato, Potato, Chilli, Rice, Cotton
│       ├── indian_agricultural_kb.json # Verified sources, EN/TA disease KB & CIBRC label claims
│       └── india_states_districts.json # 28 States + 8 UTs district mapping
│
├── models/                             # Saved Keras weights, class indices, configs & histories
│   ├── README.md
│   ├── crop_disease_mobilenetv2.keras  # Tomato (10 classes)
│   └── crop_models/                    # Potato (3), Chilli (6), Rice (4), Cotton (7) models & configs
│
├── results/                            # Per-crop held-out metrics, confusion matrices & curves
│   ├── README.md
│   ├── evaluation_metrics.json         # Tomato metrics + confusion_matrix.png / training_curves.png
│   ├── potato/
│   ├── chilli/
│   ├── rice/
│   └── cotton/
│
├── dataset/                            # Audited image datasets, archives, summaries & manifests
│   ├── README.md
│   ├── splits_manifest.csv             # Tomato 70/15/15 manifest (raw/ images)
│   ├── potato_splits_manifest.csv      # Potato manifest (potato_raw/)
│   ├── chilli_splits_manifest.csv      # Chilli manifest (chilli_raw/, chilli_archive/)
│   ├── rice_splits_manifest.csv        # Rice manifest (rice_raw/, rice_archive/)
│   └── cotton_splits_manifest.csv      # Cotton manifest (cotton_raw/, cotton_archive/)
│
├── supabase/
│   └── migrations/
│       └── 001_indian_knowledge_base.sql # PostgreSQL schema + RLS policies (predictions preserved)
│
├── data/
│   └── predictions.db                  # Local SQLite prediction history fallback
│
├── .streamlit/
│   ├── config.toml                     # Streamlit UI theme configuration
│   └── secrets.toml                    # Local Supabase URL & publishable key (git-ignored)
│
├── notebooks/
│   └── crop_disease_training.ipynb     # Reference Jupyter training notebook
│
├── screenshots/
│   └── README.md                       # Placeholder for UI screenshots
│
└── tests/                              # Automated pytest suite (42/42 tests passing)
    ├── README.md
    ├── test_app.py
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
