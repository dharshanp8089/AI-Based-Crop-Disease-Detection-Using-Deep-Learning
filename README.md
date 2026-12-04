# AI-Based Crop Disease Detection Using Deep Learning

An end-to-end computer vision and deep learning web application that screens tomato leaf photographs for **10 plant health categories** (healthy foliage and 9 common diseases/pests) using **MobileNetV2 transfer learning**, **TensorFlow/Keras**, **SQLite**, and **Streamlit**.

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
- **Interactive Disease Detection:** Drag-and-drop image upload (`JPG`, `JPEG`, `PNG`, `BMP`, `WEBP`), top-3 confidence chart, preliminary warning banner, and tabbed disease info.
- **SQLite Prediction History:** Logs filename, crop, predicted disease, confidence score, and timestamp with CSV export.

---

## 6. Technology Stack

- **Language:** Python 3.13
- **Deep Learning:** TensorFlow 2.22, Keras (`MobileNetV2`)
- **Image Processing:** Pillow, OpenCV
- **Data & Metrics:** NumPy, Pandas, Scikit-learn
- **Visualization:** Matplotlib, Seaborn
- **Web Frontend:** Streamlit
- **Database:** SQLite (`sqlite3`)
- **Testing & Notebooks:** Pytest, Jupyter Notebook (`nbformat`)

---

## 7. Dataset Details

- **Source:** [spMohanty/PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset) (`raw/color`)
- **Active Crop Scope:** Tomato (`10` classes)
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
│   ├── disease_info.py           # Agricultural disease reference cards
│   └── database.py               # SQLite prediction history CRUD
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
    ├── test_prediction.py
    └── test_preprocessing.py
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

### Step 7: Launch the Streamlit web application

```powershell
streamlit run app.py
```

---

## 11. Model Evaluation Results (Measured)

All results below were measured directly on the **2,724 held-out test images** after two-stage MobileNetV2 training (8 head epochs at `lr=1e-3` + 4 fine-tuning epochs from layer `100` onward with `ReduceLROnPlateau` down to `5e-5`):

| Metric | Measured Value |
| :--- | :---: |
| **Validation Accuracy** (separate `2,723`-image split) | **92.73%** (`val_loss: 0.2206`) |
| **Held-Out Test Accuracy** (`2,724` unseen images) | **93.43%** (`test_loss: 0.2143`) |
| **Macro Precision / Recall / F1-Score** | **92.97% / 91.24% / 91.81%** |
| **Weighted Precision / Recall / F1-Score** | **93.75% / 93.43% / 93.36%** |

- **Overfitting / Generalization Check:** Final training accuracy (`93.15%`), best validation accuracy (`92.73%`), and held-out test accuracy (`93.43%`) are closely aligned (validation–test difference `0.70%`), confirming strong generalization without overfitting.
- Visual artifacts generated in `results/`:
  - [Training & Validation Curves](results/training_curves.png)
  - [Held-Out Test Confusion Matrix](results/confusion_matrix.png)

---

## 12. Application Screenshots

Live UI verification can be launched locally with `streamlit run app.py` and screenshots stored in `screenshots/`. Evaluation plots generated from the trained model are available in `results/training_curves.png` and `results/confusion_matrix.png`.

---

## 13. Limitations

- Trained on PlantVillage images captured mostly against uniform studio backgrounds; real-world farm photographs with cluttered backgrounds, harsh shadows, or water droplets may receive lower confidence.
- Closed-set 10-class softmax classifier: non-tomato leaves or non-plant objects will still be assigned to the closest tomato class.
- Screening aid only — does not replace laboratory diagnostics or certified agronomist advice.

---

## 14. Future Enhancements

- Expand `ACTIVE_CROPS` in `config.py` to support **Potato**, **Chilli / Bell Pepper**, and **Rice**.
- Integrate **Grad-CAM** lesion heatmaps for visual explainability on predictions.
- Add field-captured leaf datasets and an out-of-distribution / non-leaf rejection threshold.
- Export to **TensorFlow Lite** for offline mobile deployment with regional language support.

---

## 15. References

1. Hughes, D. P., & Salathé, M. (2015). *An open access repository of images on plant health to enable the development of mobile disease diagnostics.* ([PlantVillage GitHub](https://github.com/spMohanty/PlantVillage-Dataset))
2. Sandler, M., Howard, A., Zhu, M., Zhmoginov, A., & Chen, L.-C. (2018). *MobileNetV2: Inverted Residuals and Linear Bottlenecks.* CVPR.
3. TensorFlow & Keras Documentation: [https://www.tensorflow.org/](https://www.tensorflow.org/)
4. Streamlit Documentation: [https://docs.streamlit.io/](https://docs.streamlit.io/)

---

## 16. License

Released under the **MIT License** for academic and educational use.
