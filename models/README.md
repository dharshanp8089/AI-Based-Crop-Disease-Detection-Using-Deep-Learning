# Models Directory

This directory stores the trained CNN model and associated metadata generated during preprocessing and training.

## Expected Files

- `crop_disease_mobilenetv2.keras` — Best trained Keras model (`.keras` format), saved using `ModelCheckpoint` on validation accuracy.
- `class_indices.json` — Mapping between class index (`0..N-1`), raw folder label, crop name, and human-readable disease name.
- `training_history.json` — Epoch-by-epoch training & validation accuracy and loss metrics.
- `model_config.json` — Architecture, hyperparameters, and training run summary.
- `preprocessing_config.json` — Image dimensions, normalization formula, split ratios, and random seed.

> **Note:** Large `.keras` model binary files are excluded from Git via `.gitignore` (or can be shared via GitHub Releases / Google Drive). Run `python -m src.train_model` to generate the model locally.
