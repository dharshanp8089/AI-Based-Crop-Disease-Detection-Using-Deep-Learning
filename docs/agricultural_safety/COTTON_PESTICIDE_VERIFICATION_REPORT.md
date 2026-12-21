# Cotton Pesticide & Label Safety Verification Report (`Phase J.1 Final Audit`)

**Verification Standard:** Directorate of Plant Protection, Quarantine & Storage (PPQS / CIBRC) Major Uses of Pesticides (MUP) PDFs as on `30.09.2026`  
**Verified Date:** `2026-12-18` | **Review Expiry Window:** `2027-09-30`  
**Audit Action:** Removed `Carboxin 75% WP` (its MUP p.7 target is `Angular Leaf spot`, not `Bacterial Leaf blight`). Cotton `Bacterial_Blight` now returns the standardized KVK/agricultural officer fallback for chemical sprays while retaining the verbatim `Pseudomonas fluorescens 0.5% WP` bio-fungicide option.

---

## 1. Re-Verified Official Cotton CIBRC Label Claims (`5` Claims)

| Claim ID | Active Ingredient & Formulation | Crop | Exact MUP Target Pest/Disease | Mapped Class | Approved Dose & Method | Dilution in Water | PHI (Days) | Source PDF & Exact Page |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: | :---: | :--- |
| `cibrc-cotton-pseudomonas-05wp` | `Pseudomonas fluorescens 0.5% WP` *(TNAU Strain ITCC BE 0005, Bio-Fungicide)* | `Cotton` | `Bacterial Leaf blight` | `Cotton___Bacterial_Blight` *(Bio tab)* | `10 g/kg of seeds` seed treatment + `0.2%` foliar spray | Not specified in L/ha on MUP p.7 | `Nil` | Bio-Fungicides MUP (`30.09.2026`), **p.5–7** |
| `cibrc-cotton-buprofezin-25sc-vector` | `Buprofezin 25% SC` *(Vector Control ONLY)* | `Cotton` | `Whitefly, Aphids, Jassids, Thrips` *(Whitefly vector for CLCuV — NOT a viral cure)* | `Cotton___Curl_Virus` | Foliar spray: `250.0 g a.i./ha` (`1000 ml/ha`) | `500–750 L/ha` | `20 days` | Insecticide MUP (`30.09.2026`), **p.10** |
| `cibrc-cotton-thiamethoxam-25wg-vector` | `Thiamethoxam 25% WG` *(Vector Control ONLY)* | `Cotton` | `Whitefly` *(Whitefly vector for CLCuV — NOT a viral cure)* | `Cotton___Curl_Virus` | Foliar spray: `50 g a.i./ha` (`200 g/ha`) | `500–750 L/ha` | `21 days` | Insecticide MUP (`30.09.2026`), **p.52** |
| `cibrc-cotton-thiamethoxam-25wg-jassids` | `Thiamethoxam 25% WG` *(Insecticide)* | `Cotton` | `Jassid, Aphid, Thrips` | `Cotton___Leaf_Hopper_Jassids` | Foliar spray: `25 g a.i./ha` (`100 g/ha`) | `500–750 L/ha` | `21 days` | Insecticide MUP (`30.09.2026`), **p.52** |
| `cibrc-cotton-buprofezin-70df-jassids` | `Buprofezin 70% DF` *(Insecticide)* | `Cotton` | `Jassids, Whitefly` | `Cotton___Leaf_Hopper_Jassids` | Foliar spray: `250–300 g a.i./ha` (`357–429 g/ha`) | `500 L/ha` | `20 days` | Insecticide MUP (`30.09.2026`), **p.10** |

---

## 2. Excluded Chemicals & Safety Safeguards

1. **Removed `Carboxin 75% WP` (`Cotton___Bacterial_Blight`):**
   - Excluded because Fungicide MUP **p.7** lists `Angular Leaf spot`, not `Bacterial Leaf blight`. `get_verified_chemical_options("Cotton", "Cotton___Bacterial_Blight")` now returns `has_verified_options: False` and **`"Chemical treatment could not be verified. Please consult your local KVK or agricultural officer."`**.
2. **Excluded `Streptocycline` (`Fungicide MUP p.32`):**
   - Omitted due to Indian agricultural Streptomycin + Tetracycline phase-out restrictions unless individually cleared via local extension.
3. **Curl Virus (`Cotton___Curl_Virus`) Vector-Only Guard:**
   - Marked `is_viral: True` with `VIRAL_NO_CURE_NOTICE`; only `is_vector_control_only: True` Whitefly labels (`Buprofezin 25% SC`, `Thiamethoxam 25% WG`) appear.
4. **Abiotic, Physiological, Variegation & Healthy Short-Circuit:**
   - `Herbicide Growth Damage` (`abiotic_chemical_injury`), `Leaf Redding` (`physiological_condition`), `Leaf Variegation` (`variegation_condition`), and `Healthy Leaf` (`healthy`) enforce `is_non_infectious: True` with `verified_claims: []` — blocking all fungicides, bactericides, and insecticides.
5. **No Cross-Crop Inference:**
   - All verified claims require `registered_crop == "Cotton"`; Potato, Tomato, Chilli, and Rice claims are rejected automatically.
