# Rice Dataset Audit Report (`RiceLeafBD` — Phase E)

**Status:** Dataset Downloaded, Audited & Split (Leakage-Free) — **Awaiting User Review Before Model Training**  
**Crop Status in Registry:** `training_status: "pending"`, `is_active_for_inference: false`

---

## 1. Source Verification & Attribution

| Field | Verified Value |
| :--- | :--- |
| **Title** | RiceLeafBD: A Real-Field Image Dataset for Rice Leaf Disease Detection and Classification in Bangladesh |
| **Authors** | Sadia Afrin Rimi, Md Jalal Uddin Chowdhury |
| **Repository / DOI** | Mendeley Data — [10.17632/kx9rx8p2mz.1](https://data.mendeley.com/datasets/kx9rx8p2mz/1) |
| **Licence** | `CC BY 4.0` (Creative Commons Attribution 4.0 International — `http://creativecommons.org/licenses/by/4.0`) |
| **Selected Archive** | `Original Images.zip` (`474.84 MB`, `497,906,237 bytes`) |
| **Attribution File** | `dataset/rice_source_attribution.json` |

---

## 2. Dataset Quality & Deduplication Audit

Audited via `python -m src.prepare_rice` (`dataset/rice_dataset_summary.json`, `dataset/rice_quality_audit.json`):

| Audit Metric | Observed Result |
| :--- | :--- |
| **Discovered Classes** | `4` (`Bacterial Leaf Blight`, `Brown Spot`, `Healthy Leaf`, `Tungro Virus`) |
| **Total Raw Files Scanned** | `1,560` (`490.02 MB` extracted) |
| **Corrupt / Unreadable Files Removed** | `0` |
| **Blank Files Removed** | `0` |
| **Exact SHA-256 Duplicates Removed** | `109` (including duplicated files such as `..._n (2).jpg`, `..._n (3).jpg`, and cross-named exact clones) |
| **Total Clean Unique Images** | `1,451` |
| **Perceptual dHash Near-Duplicate Groups** | `1,430` unique `dHash` groups (`Hamming distance <= 4`) |
| **Disjoint Group Overlaps (`train`/`val`/`test`)** | `train ∩ val = 0`, `train ∩ test = 0`, `val ∩ test = 0` |
| **Blur Warnings (`blur_score < threshold`)** | `389` warnings (`median_blur_score: 83.12`) — natural smartphone depth-of-field bokeh on real-field high-resolution images (`~1000x2030`); all readable RGB files |
| **Class Imbalance Ratio (raw max/min)** | `2.1` (`530` Tungro Virus vs. `252` Healthy Leaf; clean `495` vs `252` = `1.96`) |

---

## 3. Class-Wise Counts & Leakage-Safe Splits (`70 / 15 / 15`)

Saved to `dataset/rice_splits_manifest.csv` and `models/crop_models/rice_class_indices.json`:

| Class Index | Raw Label (`rice_class_indices.json`) | Original Folder | Raw Files | Clean Images | Train | Val | Test |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `0` | `Rice___Bacterial_Leaf_Blight` | `Bacterial Leaf Blight` | `422` | `356` | `248` | `54` | `54` |
| `1` | `Rice___Brown_Spot` | `Brown Spot` | `356` | `348` | `244` | `51` | `53` |
| `2` | `Rice___Healthy_Leaf` | `Healthy Leaf` | `252` | `252` | `176` | `38` | `38` |
| `3` | `Rice___Tungro_Virus` | `Tungro Virus` | `530` | `495` | `346` | `75` | `74` |
| **Total** | **4 Classes** | — | **`1,560`** | **`1,451`** | **`1,014`** | **`218`** | **`219`** |

---

## 4. Key Observations & Training Considerations

1. **Significant Exact Duplication in Raw Archive (`109 / 1,560` = `7.0%`):**
   - Mainly in `Bacterial Leaf Blight` (`422 -> 356`, removing `66` duplicates) and `Tungro Virus` (`530 -> 495`, removing `35` duplicates), plus `Brown Spot` (`356 -> 348`).
   - Removing exact SHA-256 duplicates plus grouping `1,430` perceptual `dHash` clusters prevented leakage across splits (`0` overlaps).
2. **Real-Field Backgrounds & Smartphone Aspect Ratio:**
   - Sample images are portrait high-resolution field photos (`~1000x2030`) with natural backgrounds and shallow depth-of-field blur (`389` low-Laplacian warnings, `median_blur_score = 83.12`). Unlike studio PlantVillage images, this introduces real-field variability and benefits from `class_weight="balanced"` plus cautious training augmentation.
3. **Healthy Leaf Test Support (`38` images) & Mild Imbalance (`2.1x`):**
   - `Healthy Leaf` has `252` clean images (`176` train / `38` val / `38` test), making balanced class weighting appropriate when training is approved.
4. **No Training or Activation Performed Yet:**
   - Tomato (`10` classes), Potato (`3` classes), and Indian Hot Chilli (`6` classes) remain untouched and active.
   - Rice remains `pending` (`is_active_for_inference: false`) until user approval to proceed with MobileNetV2 training.
