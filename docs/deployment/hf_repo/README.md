---
license: cc-by-4.0
library_name: keras
tags:
  - image-classification
  - plant-disease-detection
  - agriculture
  - mobilenetv2
  - tensorflow
  - keras
  - india
---

# AgriScan AI — Five-Crop MobileNetV2 Disease Detection Models

Pretrained crop-specific MobileNetV2 image classification models for **AgriScan AI** covering **5 crops** (**Tomato**, **Potato**, **Chilli**, **Rice**, and **Cotton**) and **30 classes** (`224×224×3` RGB inputs).

> **Agricultural Safety & Scope Disclaimer:** These models are trained on curated benchmark datasets and serve as a **preliminary screening aid only**. Benchmark held-out test accuracy does not guarantee real-world field accuracy under arbitrary lighting, occlusion, mixed infections, or unlisted diseases. Always confirm treatment decisions with a local Krishi Vigyan Kendra (KVK) or authorized agricultural officer.

---

## 1. Model Inventory & Integrity Checksums

| Crop | Model Version | Architecture | Classes | Filename | Exact Size (Bytes) | Held-Out Test Acc | SHA-256 Digest |
| :--- | :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| **Tomato** | `tomato-mnv2-v1.0.0` | MobileNetV2 | 10 | `crop_disease_mobilenetv2.keras` | `28379762` (27.07 MB) | `93.43%` | `9185a8fb7245f10107f603ab34b026393ba55859b49a5242337cbe7107aa24b6` |
| **Potato** | `potato-mnv2-v1.0.0` | MobileNetV2 | 3 | `potato_mobilenetv2.keras` | `13627752` (13.00 MB) | `96.91%` | `6e5ac10d207e29922c92a22f0121d919ca3723c7825362aaf0aaf01b034027e5` |
| **Chilli** | `chilli-mnv2-v1.0.0` | MobileNetV2 | 6 | `chilli_mobilenetv2.keras` | `28367425` (27.05 MB) | `96.77%` | `bd2041f39a16ec76d737abfe86f1b1c479c0e56f0ce8b26dee92714c2b33f398` |
| **Rice** | `rice-mnv2-v1.0.0` | MobileNetV2 | 4 | `rice_mobilenetv2.keras` | `13630836` (13.00 MB) | `85.84%` | `e07e2f658fa002b431e1a8afa7412910ea32602024effb3e0189ce106bea5427` |
| **Cotton** | `cotton-mnv2-v1.0.0` | MobileNetV2 | 7 | `cotton_mobilenetv2.keras` | `24433930` (23.30 MB) | `93.42%` | `2aaf5fc4bc40c6b79f4e18a0e55e70dc27f09531b3d5254fa65dc954eba8f06a` |

Total across all 5 files: **108,439,705 bytes (~103.42 MB)**, **30 classes**.

---

## 2. Usage & Preprocessing Requirements

Each `.keras` model includes a built-in `Rescaling(scale=2.0, offset=-1.0)` input layer expecting `float32` tensors normalized to **`[0.0, 1.0]`** at **`(224, 224, 3)` RGB** resolution:

```python
import numpy as np
import tensorflow as tf
from PIL import Image

model = tf.keras.models.load_model("potato_mobilenetv2.keras")
img = Image.open("leaf.jpg").convert("RGB").resize((224, 224))
batch = np.expand_dims(np.asarray(img, dtype=np.float32) / 255.0, axis=0)
probs = model.predict(batch, verbose=0)[0]
```

In the AgriScan AI application, configure `.streamlit/secrets.toml` or environment variables with:
- `HF_MODEL_REPO_ID`: `<username>/agriscan-ai-models`
- `HF_MODEL_REVISION`: pinned 40-character commit SHA from this repository
- `AGRISCAN_MODEL_CACHE_DIR`: writable local cache directory

---

## 3. Supported Classes (`30` Total)

1. **Tomato (10):** `Tomato___Bacterial_spot`, `Tomato___Early_blight`, `Tomato___Late_blight`, `Tomato___Leaf_Mold`, `Tomato___Septoria_leaf_spot`, `Tomato___Spider_mites Two-spotted_spider_mite`, `Tomato___Target_Spot`, `Tomato___Tomato_Yellow_Leaf_Curl_Virus`, `Tomato___Tomato_mosaic_virus`, `Tomato___healthy`
2. **Potato (3):** `Potato___Early_blight`, `Potato___Late_blight`, `Potato___healthy`
3. **Chilli (6 — Indian Hot Chilli):** `Chilli___Bacterial_Spot`, `Chilli___Cercospora_Leaf_Spot`, `Chilli___Curl_Virus`, `Chilli___Healthy_Leaf`, `Chilli___Nutrition_Deficiency`, `Chilli___White_spot`
4. **Rice (4):** `Rice___Bacterial_Leaf_Blight`, `Rice___Brown_Spot`, `Rice___Healthy_Leaf`, `Rice___Tungro_Virus` *(Note: Rice Blast and Sheath Blight are unsupported)*
5. **Cotton (7):** `Cotton___Bacterial_Blight`, `Cotton___Curl_Virus`, `Cotton___Healthy_Leaf`, `Cotton___Herbicide_Growth_Damage`, `Cotton___Leaf_Hopper_Jassids`, `Cotton___Leaf_Redding`, `Cotton___Leaf_Variegation`

---

## 4. Dataset Attributions & Licences

Models were trained on leakage-free, perceptual-`dHash`-deduplicated splits from verified public datasets:
- **Tomato:** PlantVillage (`spMohanty/PlantVillage-Dataset`, research/public benchmark)
- **Potato:** PlantVillage Potato subset (research/public benchmark)
- **Chilli:** Indian Hot Chilli Leaf Dataset (Krishna River Basin, India) — Mendeley Data DOI: [`10.17632/ymt8k9bjkn.3`](https://doi.org/10.17632/ymt8k9bjkn.3) (**CC BY 4.0**)
- **Rice:** `RiceLeafBD` — Mendeley Data DOI: [`10.17632/kx9rx8p2mz.1`](https://doi.org/10.17632/kx9rx8p2mz.1) (**CC BY 4.0**, Sadia Afrin Rimi & Md Jalal Uddin Chowdhury)
- **Cotton:** `SAR-CLD-2024` — Mendeley Data DOI: [`10.17632/b3jy2p6k8w.2`](https://doi.org/10.17632/b3jy2p6k8w.2) (**CC BY 4.0**, Prayma Bishshash et al.)
