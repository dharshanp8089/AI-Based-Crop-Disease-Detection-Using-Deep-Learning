# AgriScan AI — Five-Crop Model Summary

**Updated:** 2026-12-18  
**Registry File:** `utils/data/five_crop_registry.json`  
**Active Crops (`get_trained_crops()`):** `["Tomato", "Potato", "Chilli", "Rice", "Cotton"]`  
**Total Active Disease & Health Classes:** **30 Classes** across 5 independent crop-specific `MobileNetV2` (`224×224×3` RGB) models

---

## 1. Unified Five-Crop Benchmark & Registry Summary

> **Important Scope Disclaimer:** All accuracies below were measured on held-out **benchmark test splits** (PlantVillage / Mendeley original subsets after deduplication and perceptual `dHash` group splitting). Benchmark test accuracy **must not** be interpreted as guaranteed real-world farm accuracy across uncontrolled field backgrounds, variable lighting, or unlisted crop conditions.

| Crop | Dataset Source & Attribution (Licence) | Clean Dataset (`Train / Val / Test`) | Classes | Model Path | Best Val Acc | Held-Out Test Acc | Macro F1 | Key Limitations |
| :--- | :--- | :---: | :---: | :--- | :---: | :---: | :---: | :--- |
| **Tomato** | PlantVillage `spMohanty/PlantVillage-Dataset` (Research / Public) | `18,146` (`12,699 / 2,723 / 2,724`) | `10` | `models/crop_disease_mobilenetv2.keras` | `92.73%` | **`93.43%`** | `91.81%` | Studio backgrounds; Early/Late Blight & Septoria field clutter can lower confidence |
| **Potato** | PlantVillage Potato Subset (Research / Public) | `2,152` (`1,506 / 322 / 324`) | `3` | `models/crop_models/potato_mobilenetv2.keras` | `96.27%` | **`96.91%`** | `96.13%` | Small Healthy test split (`24` images); studio-background bias |
| **Chilli** *(Indian Hot Chilli)* | Mendeley `10.17632/ymt8k9bjkn.3` (`CC BY 4.0`) — Krishna River Basin, India | `1,852` (`1,296 / 277 / 279`) | `6` | `models/crop_models/chilli_mobilenetv2.keras` | `97.11%` | **`96.77%`** | `95.39%` | Only `23` held-out Bacterial Spot test samples; mixed infectious vs. nutritional categories |
| **Rice** *(`RiceLeafBD`)* | Mendeley `10.17632/kx9rx8p2mz.1` (`CC BY 4.0`) — Sadia Afrin Rimi & Md Jalal Uddin Chowdhury | `1,451` (`1,014 / 218 / 219`) | `4` | `models/crop_models/rice_mobilenetv2.keras` | `88.53%` | **`85.84%`** | `86.13%` | **Rice Blast & Sheath Blight unsupported**; BLB vs. Tungro visual overlap (`10` Tungro predicted as BLB) |
| **Cotton** *(`SAR-CLD-2024`)* | Mendeley `10.17632/b3jy2p6k8w.2` (`CC BY 4.0`) — Prayma Bishshash et al. | `2,132` (`1,492 / 321 / 319`) | `7` | `models/crop_models/cotton_mobilenetv2.keras` | `93.15%` | **`93.42%`** | `92.39%` | **Leaf Variegation test support is small (`17` images)**; Leaf Hopper Jassids overlaps slightly with Leaf Redding |
| **Total** | **5 Independent Leakage-Free Datasets** | **`25,733` Clean Images** | **`30`** | **5 Separate Models** | — | — | — | Closed-set softmax per crop; preliminary screening aid only |

---

## 2. Complete Supported Disease & Condition Classes (`30` Total)

1. **Tomato (10):** `Tomato___Bacterial_spot`, `Tomato___Early_blight`, `Tomato___Late_blight`, `Tomato___Leaf_Mold`, `Tomato___Septoria_leaf_spot`, `Tomato___Spider_mites Two-spotted_spider_mite`, `Tomato___Target_Spot`, `Tomato___Tomato_Yellow_Leaf_Curl_Virus` *(viral)*, `Tomato___Tomato_mosaic_virus` *(viral)*, `Tomato___healthy` *(healthy)*.
2. **Potato (3):** `Potato___Early_blight`, `Potato___Late_blight`, `Potato___healthy` *(healthy)*.
3. **Chilli (6):** `Chilli___Bacterial_Spot` *(bacterial)*, `Chilli___Cercospora_Leaf_Spot` *(fungal)*, `Chilli___Curl_Virus` *(viral)*, `Chilli___Healthy_Leaf` *(healthy)*, `Chilli___Nutrition_Deficiency` *(non-infectious)*, `Chilli___White_spot` *(foliar lesion — unverified chemical)*.
4. **Rice (4):** `Rice___Bacterial_Leaf_Blight` *(bacterial)*, `Rice___Brown_Spot` *(fungal)*, `Rice___Healthy_Leaf` *(healthy)*, `Rice___Tungro_Virus` *(viral)*.
5. **Cotton (7):** `Cotton___Bacterial_Blight` *(bacterial)*, `Cotton___Curl_Virus` *(viral)*, `Cotton___Healthy_Leaf` *(healthy)*, `Cotton___Herbicide_Growth_Damage` *(abiotic injury)*, `Cotton___Leaf_Hopper_Jassids` *(sucking insect)*, `Cotton___Leaf_Redding` *(physiological)*, `Cotton___Leaf_Variegation` *(variegation / non-infectious default)*.

---

## 3. Agricultural Safety & Verification Rules Enforced Across All Models

- **Confidentiality & Calibration Disclaimers:** Every prediction passes through `CropDiseasePredictor.predict()`, attaching `confidence_tier` (`low < 60%`, `moderate < 80%` or top-2 margin `< 15%`), `uncertainty_warning`, Rice `BLB vs. Tungro` disambiguation, Rice unsupported disease notices, and `PRELIMINARY_WARNING`.
- **Regulatory Label Verification (`CIBRC / PPQS MUP as on 30.09.2026`):** Chemical recommendations require exact `registered_crop`, approved target pest/disease match, current label status, and non-expired review date (`2027-09-30`). Cross-crop inference, expired labels, historical recommendations, `Carboxin` for Cotton Bacterial Blight, and restricted agricultural `Streptocycline` are excluded.
- **Viral & Non-Infectious Short-Circuits:** Viral diseases (`TYLCV`, `ToMV`, `Chilli Curl Virus`, `Rice Tungro Virus`, `Cotton Curl Virus`) explicitly display `VIRAL_NO_CURE_NOTICE` and restrict verified chemicals solely to `is_vector_control_only: true` vector options. Non-infectious/healthy classes (`Healthy`, `Chilli Nutrition Deficiency`, `Cotton Herbicide Growth Damage`, `Cotton Leaf Redding`, `Cotton Leaf Variegation`) never prescribe antimicrobial sprays (`verified_claims: []`).
- **Missing Verification Fallback:** Whenever chemical options are unverified (`Cotton Bacterial Blight`, `Chilli White Spot`, `Tomato Bacterial Spot`, `Tomato Leaf Mold`), the engine returns:  
  `"Chemical treatment could not be verified. Please consult your local KVK or agricultural officer."`
