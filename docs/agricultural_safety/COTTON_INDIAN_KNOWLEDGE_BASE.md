# Indian Cotton Agricultural Knowledge Base (`Phase J`)

**Crop:** Cotton (*Gossypium* spp.)  
**Registry Status:** `trained_pending_review` (`is_active_for_inference: false`) — **Not Activated in Live Scanner/Care Guide Until User Review**  
**Languages Supported:** English (`en`) & Tamil (`ta`) in `utils/data/indian_agricultural_kb.json` and `utils/disease_info.py`  
**Verified Access Date:** `2026-12-18`

---

## 1. Authoritative Indian Sources Recorded

| Source Code | Institution / Portal | Document Title & Scope | URL | Publication / Version | Accessed |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **`ICAR_CICR`** | ICAR — Central Institute for Cotton Research (CICR), Nagpur | *ICAR-CICR & AICCIP Integrated Cotton Disease, CLCuD, Whitefly, Jassid & Leaf Reddening (Lalya) Advisories* | https://cicr.org.in/ | `2026-12` (portal revision) | `2026-12-18` |
| **`TNAU_AGRITECH_CP`** | Tamil Nadu Agricultural University (TNAU) Agritech Portal | *TNAU Crop Protection: Cotton Bacterial Blight, Leaf Reddening, Jassids & Leaf Curl* | https://agritech.tnau.ac.in/Crop_Protection.html | `2026-12` | `2026-12-18` |
| **`ICAR_NRIIPM_IPM`** | ICAR — National Research Institute for Integrated Pest Management (NRIIPM) | *AESA & Integrated Pest Management Framework* | https://www.nriipm.res.in/technical-bulletins.aspx | `2026-12` | `2026-12-18` |
| **`ICAR_MAIN`** | Indian Council of Agricultural Research (ICAR) | *ICAR Crop Health & KVK Escalation Guidance* | https://icar.org.in/ | `2026-12` | `2026-12-18` |
| **`CIBRC_BIOFUNGICIDE_2026`** | Directorate of Plant Protection, Quarantine & Storage (PPQS / CIBRC) | *Major Uses of Pesticides — Bio-Fungicides* | https://ppqs.gov.in/sites/default/files/3.%20bio%20fungicides%20MUP%20as%20on%2030.09.2026.pdf | `2026-09-30` | `2026-12-18` |
| **`CIBRC_FUNGICIDE_2026`** | Directorate of Plant Protection, Quarantine & Storage (PPQS / CIBRC) | *Major Uses of Pesticides — Fungicides* | https://ppqs.gov.in/sites/default/files/Fungicide%20MUP%20%20as%20on%2030.09.2026.pdf | `2026-09-30` | `2026-12-18` |
| **`CIBRC_INSECTICIDE_2026`** | Directorate of Plant Protection, Quarantine & Storage (PPQS / CIBRC) | *Major Uses of Pesticides — Insecticides & Miticides* | https://ppqs.gov.in/sites/default/files/MUP%20%28insecticide%29%20%2030.09.2026.pdf | `2026-09-30` | `2026-12-18` |

---

## 2. Category-Specific Coverage Across All 7 Cotton Classes

| Raw Label | Agricultural Category | Bilingual EN / TA | IPM & Preventive Focus | Chemical / KVK Safety Rule |
| :--- | :--- | :---: | :--- | :--- |
| `Cotton___Bacterial_Blight` | `bacterial` (Infectious bacterial) | Verified EN + TA | Acid-delinted certified seed, 2–3 yr rotation, stalk destruction (<180-day close season), stop overhead irrigation | Verified CIBRC `Pseudomonas fluorescens 0.5% WP` *(Bio-Fungicide, **p.5–7**)* only; chemical Bacterial Blight triggers **KVK/agricultural officer fallback** (`Carboxin 75% WP` & `Streptocycline` excluded) |
| `Cotton___Curl_Virus` | `viral` (Infectious Begomovirus, `is_viral=true`) | Verified EN + TA | Tolerant hybrids / *Desi* immune types, timely sowing, 2 border rows sorghum/bajra, yellow sticky traps (25/ha), weed removal | **NO direct chemical cure**; vector-only whitefly CIBRC sprays (`Buprofezin 25% SC`, `Thiamethoxam 25% WG`) triggered strictly above ETL |
| `Cotton___Healthy_Leaf` | `healthy` | Verified EN + TA | Weekly 20-plant underside AESA scouting, balanced NPK+Mg, conserve defenders | **ZERO treatments required** (`is_non_infectious=true`, `verified_claims=[]`) |
| `Cotton___Herbicide_Growth_Damage` | `abiotic_chemical_injury` | Verified EN + TA | Dedicated/triple-rinsed spray tanks, wind-safe buffer strips, light irrigation recovery monitoring | **NO fungicides, bactericides, or insecticides** (`is_non_infectious=true`); diagnose spray drift / tank history with KVK |
| `Cotton___Leaf_Hopper_Jassids` | `insect_pest_damage` | Verified EN + TA | Pubescent cotton hybrids, split N, NSKE 5%, coccinellid conservation, TNAU ETL (`2 nymphs/leaf`) | Verified Cotton Jassid CIBRC sprays (`Thiamethoxam 25% WG` @ `100 g/ha`, `Buprofezin 70% DF`) applied only above ETL |
| `Cotton___Leaf_Redding` | `physiological_condition` | Verified EN + TA | Surface rainwater drainage furrows, soil-test NPK + `0.5%–1.0% MgSO4` + micronutrients, rule out underside jassids | **Treated as physiological symptom requiring diagnosis** (`is_non_infectious=true`); ZERO antimicrobial sprays |
| `Cotton___Leaf_Variegation` | `variegation_condition` | Verified EN + TA | Mark isolated plants to verify non-spread over 7–10 days, balanced micronutrient & seed checks | **Do NOT assume infectious disease** (`is_non_infectious=true`, `17` test sample caveat); verify with local KVK before any sprays |
