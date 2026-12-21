# Indian Pesticide Safety & CIBRC Verification Guide

**Validator Module:** [pesticide_verification.py](file:///d:/COLLEGE/Project/AI%20PLANT/utils/pesticide_verification.py)

---

## 1. Mandatory Regulatory Safety Rules

1. **No Unverified or Legacy Chemical Recommendations:** Chemicals cited only in older extension bulletins are blocked unless backed by a current **CIBRC / PPQS Major Uses of Pesticides (MUP)** registration entry.
   - *Verified Example in Codebase:* Older references to `Streptocycline` for Tomato Bacterial Leaf Spot carry footnote/regulatory restrictions on Page 29 of `Fungicide MUP as on 30.09.2026.pdf`; it is explicitly marked `review_status = "outdated"` and **blocked**.
2. **Exact Crop & Target Match Required:** A label claim registered for `Tomato` is rejected if queried for `Potato` (`Wrong-crop pesticide rejected`).
3. **Current Label & Expiry Check:** Historical research sources (`is_historical_research = True`) cannot authorize pesticide doses. Claims past `expiry_or_review_due_date` are automatically rejected.
4. **Viral Disease Protection (`VIRAL_NO_CURE_NOTICE`):**
   - For `Tomato Yellow Leaf Curl Virus (TYLCV)` and `Tomato Mosaic Virus (ToMV)`, the UI clearly warns that chemicals cannot cure viral infection.
   - Only explicit `is_vector_control_only = True` claims (e.g., `Imidacloprid 17.80% SL` targeting the whitefly vector *Bemisia tabaci* on healthy surrounding plants) are permitted for TYLCV; ToMV shows no foliar chemical cure.
5. **Mandatory Fallback Notice:** Whenever verification is unavailable (e.g. `Tomato___Bacterial_spot`, `Tomato___Leaf_Mold`, `Tomato___Target_Spot`, `Tomato___Tomato_mosaic_virus`, or unsupported crops), the engine outputs:
   > `"Chemical treatment could not be verified. Please consult your local KVK or agricultural officer."`

---

## 2. Verified Tomato CIBRC Label Claims (`as on 30.09.2026`)

| Formulation | Active Ingredient | Target Disease / Pest | Method & Dose | Water | PHI | Source PDF |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `Azoxystrobin 23% SC` | Azoxystrobin | Early & Late blight | Foliar: 125 g a.i./ha (`500 ml/ha`) | `500 L/ha` | `3 days` | Fungicide MUP p.2 |
| `Captan 75% WP` | Captan | Early blight & Late blight | Foliar: 1250 g a.i./ha (`1667 g/ha`) | `1000 L/ha` | `6 days` | Fungicide MUP p.4 |
| `Copper Sulphate 2.62% SC` | Copper Sulphate | Early blight & Late blight | Foliar: `1 L/ha` | `500 L/ha` | `3 days` | Fungicide MUP p.9 |
| `Mancozeb 75% WG` | Mancozeb | Early blight | Foliar: 750 g a.i./ha (`1000 g/ha`) | `500 L/ha` | `5-6 days` | Fungicide MUP p.18 |
| `Mefentrifluconazole 200g/l + Pyraclostrobin 200g/l SC` | Mefentrifluconazole + Pyraclostrobin | Early blight & Septoria leaf spot | Foliar: 160–200 g a.i./ha (`400–500 ml/ha`) | `500 L/ha` | `7 days` | Fungicide MUP p.73 |
| `Pseudomonas fluorescens 1.75% WP` | *Pseudomonas fluorescens* | Early blight (Bio-Fungicide) | Seed: `5 g/kg`; Foliar: `3 kg/ha` (`6 g/L`) | `500 L/ha` | N/A | Bio-Fungicide MUP p.3 |
| `Abamectin 01.90% EC` | Abamectin | Red spider mites & Leaf Miner | Foliar: 8.6–11.4 g a.i./ha (`450–600 ml/ha`) | `500 L/ha` | `3 days` | Insecticide MUP p.2 |
| `Imidacloprid 17.80% SL` *(Vector Only)* | Imidacloprid | Whitefly (*Bemisia tabaci* vector for TYLCV) | Foliar: 30–35 g a.i./ha (`150–175 ml/ha`) | `500 L/ha` | `3 days` | Insecticide MUP p.36 |
