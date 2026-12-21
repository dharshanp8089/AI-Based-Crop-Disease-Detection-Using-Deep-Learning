# Cotton Dataset Audit Report (`SAR-CLD-2024` — Phase H)

**Status:** Dataset Downloaded, Audited & Split (Leakage-Free) — **Awaiting User Review Before Model Training**  
**Crop Status in Registry:** `training_status: "pending"`, `is_active_for_inference: false`

---

## 1. Source Verification & Attribution

| Field | Verified Value |
| :--- | :--- |
| **Title** | SAR-CLD-2024: A Comprehensive Dataset for Cotton Leaf Disease Detection |
| **Authors** | Prayma Bishshash, Md Asraful Sharker Nirob, Md. Habibur Shikder, Afjal Sarower |
| **Repository / DOI** | Mendeley Data — [10.17632/b3jy2p6k8w.2](https://data.mendeley.com/datasets/b3jy2p6k8w/2) |
| **Licence** | `CC BY 4.0` (Creative Commons Attribution 4.0 International — `http://creativecommons.org/licenses/by/4.0`) |
| **Selected Archive** | `Original Dataset.zip` (`258.06 MB`, `270,591,498 bytes`) |
| **Excluded Archive** | `Augmented Dataset.zip` (`1,238.17 MB`, `1,298,312,327 bytes` — excluded intentionally to avoid storage bloat and augmented data leakage) |
| **Attribution File** | `dataset/cotton_source_attribution.json` |

---

## 2. Dataset Quality & Deduplication Audit

Audited via `python -m src.prepare_cotton` (`dataset/cotton_dataset_summary.json`, `dataset/cotton_quality_audit.json`):

| Audit Metric | Observed Result |
| :--- | :--- |
| **Discovered Classes** | `7` (`Bacterial Blight`, `Curl Virus`, `Healthy Leaf`, `Herbicide Growth Damage`, `Leaf Hopper Jassids`, `Leaf Redding`, `Leaf Variegation`) |
| **Total Raw Files Scanned** | `2,137` (`286.28 MB` extracted) |
| **Sample Resolutions** | Uniform `800×800` |
| **Corrupt / Unreadable Files Removed** | `0` |
| **Blank Files Removed** | `0` |
| **Exact SHA-256 Duplicates Removed** | `5` (`HL00085.jpg`, `HL00101.jpg`, `HL00102.jpg`, `HL00103.jpg`, `HL00104.jpg` inside `Healthy Leaf`) |
| **Total Clean Unique Images** | `2,132` |
| **Perceptual dHash Near-Duplicate Groups** | `2,130` unique `dHash` groups (`Hamming distance <= 4`) |
| **Disjoint Group Overlaps (`train`/`val`/`test`)** | `train ∩ val = 0`, `train ∩ test = 0`, `val ∩ test = 0` |
| **Blur Warnings (`blur_score < threshold`)** | `182` warnings (`median_blur_score: 190.58`, generally crisp overall; inspect borderline depth-of-field bokeh before training if desired) |
| **Class Imbalance Ratio (max / min)** | `4.98` (`578` `Leaf Redding` vs. `116` `Leaf Variegation`) |

---

## 3. Class-Wise Counts & Leakage-Safe Splits (`70 / 15 / 15`)

Saved to `dataset/cotton_splits_manifest.csv` and `models/crop_models/cotton_class_indices.json`:

| Class Index | Raw Label (`cotton_class_indices.json`) | Original Folder | Raw Files | Clean Images | Train | Val | Test | Condition Type |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `0` | `Cotton___Bacterial_Blight` | `Bacterial Blight` | `250` | `250` | `175` | `38` | `37` | Infectious bacterial |
| `1` | `Cotton___Curl_Virus` | `Curl Virus` | `431` | `431` | `303` | `65` | `63` | Infectious viral (CLCuV) |
| `2` | `Cotton___Healthy_Leaf` | `Healthy Leaf` | `257` | `252` | `177` | `38` | `37` | Healthy foliage |
| `3` | `Cotton___Herbicide_Growth_Damage` | `Herbicide Growth Damage` | `280` | `280` | `196` | `42` | `42` | Chemical/abiotic injury |
| `4` | `Cotton___Leaf_Hopper_Jassids` | `Leaf Hopper Jassids` | `225` | `225` | `156` | `33` | `36` | Sucking insect pest |
| `5` | `Cotton___Leaf_Redding` | `Leaf Redding` | `578` | `578` | `404` | `87` | `87` | Physiological/pest-induced reddening |
| `6` | `Cotton___Leaf_Variegation` | `Leaf Variegation` | `116` | `116` | `81` | `18` | `17` | Genetic/physiological/viral-like variegation |
| **Total** | **7 Classes** | — | **`2,137`** | **`2,132`** | **`1,492`** | **`321`** | **`319`** | — |

---

## 4. Key Observations & Training Considerations

1. **Moderate-to-High Class Imbalance (`4.98×`):**
   - `Leaf Redding` has `578` images whereas `Leaf Variegation` has `116` (`17` held-out test samples). Balanced class weights (`class_weight`) and training-only augmentation will be essential when Cotton training is approved.
2. **Mixed Biological Categories Require Distinct Management Separation (like Chilli):**
   - Infectious bacterial (`Bacterial Blight`), infectious viral (`Curl Virus` — no chemical cure; whitefly vector control only), insect pest damage (`Leaf Hopper Jassids`), chemical injury (`Herbicide Growth Damage` — do not prescribe fungicides/antibiotics), physiological stress (`Leaf Redding` — often nutrient/waterlogging/jassid-linked), and `Leaf Variegation`.
3. **Note on Original Folder Spelling (`Leaf Redding`):**
   - Preserved verbatim from `Original Dataset.zip` (`Cotton___Leaf_Redding`) in `cotton_class_indices.json` and `cotton_splits_manifest.csv` so class mappings never diverge from verified source labels.
4. **No Training or Activation Performed Yet:**
   - Cotton remains `pending` (`is_active_for_inference: false`). Active models remain Tomato (`10`), Potato (`3`), Chilli (`6`), and Rice (`4`).
