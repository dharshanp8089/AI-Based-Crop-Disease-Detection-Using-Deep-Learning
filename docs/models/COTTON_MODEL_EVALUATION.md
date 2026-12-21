# Cotton Model Evaluation Report (`SAR-CLD-2024` — Phase I)

**Status:** `trained_pending_review` (`is_active_for_inference: false`) — **Stopped Prior to Activation Awaiting User Review**  
**Model Artifact:** `models/crop_models/cotton_mobilenetv2.keras` (`23.3 MB`, `2,592,839` parameters)  
**Dataset:** `SAR-CLD-2024` Original Images (`DOI: 10.17632/b3jy2p6k8w.2`, `CC BY 4.0`) — **2,132 clean images** (`1,492` train / `321` val / `319` test; `0` dHash group overlaps)

---

## 1. Architecture & Training Configuration

| Parameter | Configuration (`models/crop_models/cotton_model_config.json`) |
| :--- | :--- |
| **Backbone Architecture** | MobileNetV2 (`imagenet`, `include_top=False`) + GAP + BN + Dropout(`0.3`) + Dense(`256`) + Dropout(`0.15`) + Softmax(`7`) |
| **Input & Normalization** | `224 × 224 × 3` RGB; `rescale_0_1` (`1/255`) followed by internal `Rescaling(2.0, -1.0)` |
| **Class Balancing** | Balanced `class_weight` addressing the `4.98×` imbalance (`Leaf Variegation`: `2.631` vs. `Leaf Redding`: `0.528`) |
| **Augmentation Scope** | Training split ONLY (`RandomFlip`, `RandomRotation`, `RandomZoom`, `RandomContrast`) |
| **Training Schedule** | Stage 1 Head: `8` epochs (`Adam lr=1e-3`); Stage 2 Fine-Tune (`layer >= 130`): `6` epochs (`Adam lr=3e-5` + `ReduceLROnPlateau` to `1.5e-5`) |
| **Checkpointing** | `ModelCheckpoint(monitor="val_loss", mode="min", save_best_only=True)` — Epoch `14` achieved minimum `val_loss = 0.2156` |

---

## 2. Training, Validation & Held-Out Test Summary

| Metric | Measured Result |
| :--- | :---: |
| **Final Epoch Training Accuracy / Loss** (`1,492` train) | **`97.05%`** (`loss: 0.0656`) |
| **Best Validation Accuracy / Loss** (`321` val) | **`93.15%`** (`val_loss: 0.2156`) |
| **Held-Out Test Accuracy / Loss** (`319` unseen test) | **`93.42%`** (`test_loss: 0.2015`) |
| **Macro Precision / Recall / F1** | **`92.31%` / `92.89%` / `92.39%`** |
| **Weighted Precision / Recall / F1** | **`93.54%` / `93.42%` / `93.37%`** |
| **Model Size & Parameters** | **`23.3 MB`** / **`2,592,839`** params |
| **Single-Image CPU Inference Latency** (`20` timed runs + warmup) | Warmup: **`3,839.83 ms`** \| Steady-State Mean: **`3,324.68 ms`** \| p95: **`5,209.47 ms`** |

*Fit Diagnosis:* Validation (`93.15%`) and held-out test (`93.42%`) accuracy track closely (`0.27%` difference), with test loss (`0.2015`) lower than validation loss (`0.2156`), showing solid generalization across the 7 classes with minimal overfitting (`train - test = 3.63%`).

---

## 3. Visualizations & Unseen Inference Verification

- **Confusion Matrix:** `results/cotton/confusion_matrix.png`
- **Training Curves:** `results/cotton/training_curves.png`
- **Unseen Single-Image Inference (`results/cotton/unseen_predictions.json`):** `14 / 14` held-out samples (`2` per class across all 7 classes) matched their true class (`Herbicide Growth Damage` `100.0%`, `Bacterial Blight` `100.0%`, `Leaf Variegation` `100.0%`, `Healthy` `100.0%`, `Curl Virus` `87.6%–98.0%`, `Leaf Hopper Jassids` `82.8%–99.7%`, `Leaf Redding` `71.1%–99.9%`).

---

## 4. Category Safety & Verification Status Before Activation

All 7 labels in `models/crop_models/cotton_class_indices.json` and `utils/disease_info.py` enforce biological/safety separation:
- **Infectious Bacterial (`Bacterial Blight`)** — Bacterial infection; fungicides alone do not control bacteria.
- **Infectious Viral (`Curl Virus`)** — Viral disease (`viral_direct_chemical_cure: false`); NO direct chemical cure.
- **Healthy (`Healthy Leaf`)** — Healthy cotton foliage; zero treatment required.
- **Abiotic Chemical Injury (`Herbicide Growth Damage`)** — Non-infectious herbicide injury; fungicides/antibiotics must NOT be recommended.
- **Insect Pest Injury (`Leaf Hopper Jassids`)** — Sucking pest damage; ETL-based scouting required before approved vector/pest measures.
- **Physiological (`Leaf Redding`)** — Physiological leaf reddening requiring soil nutrition, drainage, or pest diagnosis rather than blind antimicrobial spraying.
- **Variegation (`Leaf Variegation`)** — Treated as non-infectious physiological/genetic variegation unless verified otherwise by a local KVK.

**Pending Before Activation:** Official Indian KB entries (`TNAU`/`ICAR`/`CICR`) and PPQS/CIBRC Cotton pesticide label claims (`indian_agricultural_kb.json`) have NOT yet been added/verified and Cotton remains excluded from the active Streamlit Scanner selector until your explicit approval.
