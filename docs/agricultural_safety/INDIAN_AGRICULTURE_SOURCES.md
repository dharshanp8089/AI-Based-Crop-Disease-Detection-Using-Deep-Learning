# Official Indian Agricultural Data Sources

**Verification Audit Date:** 2026-12-18  
All URLs below were explicitly tested during project development. Unreachable or moved links are documented honestly rather than hidden.

---

## 1. Primary Reference Portals Inspected

| # | Organization | Official URL | Live HTTP Check (2026-12-18) | Role in AgriScan AI |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **ICAR** (Indian Council of Agricultural Research) | https://icar.org.in/ | `HTTP 200` | National agricultural advisories, resistant cultivar references, KVK network context. |
| 2 | **ICAR-NRIIPM** (National Research Institute for Integrated Pest Management) | https://www.nriipm.res.in/technical-bulletins.aspx | `HTTP 200` | AESA-based IPM principles, nursery net protection, yellow sticky traps, bio-priming, ETL-based spraying. |
| 3 | **CIBRC / PPQS** (Directorate of Plant Protection, Quarantine & Storage) | https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides | `HTTP 200` | **Sole authoritative source** for current Indian pesticide & bio-fungicide label claims (`30.09.2026` MUP PDFs). |
| 4 | **IPMS** (Integrated Pest Management Portal / DPPQS) | https://ipms.gov.in/ | `HTTP 200` | National IPM advisory context. |
| 5 | **TNAU** (Tamil Nadu Agricultural University — Agritech Portal) | https://agritech.tnau.ac.in/ | `HTTP 200` | State-specific Tamil Nadu crop protection & horticultural guidance. |
| 6 | **TNAU Crop Protection Portal** | https://agritech.tnau.ac.in/Crop_Protection.html | `HTTP 200` | Symptoms, cultural/mechanical/biological practices, and Tamil Nadu resistant hybrids (e.g., ToLCV context). |
| 7 | **ICAR Krishi Vigyan Kendra (KVK) Portal** | https://kvk.icar.gov.in/ | `DNS Err` (`getaddrinfo failed` in local check) | Recommended as local agricultural extension escalation point in safety fallbacks. |
| 8 | **NHB Bharat GAP Manual** (National Horticulture Board) | https://nhb.gov.in/pdf/BGAPManualEng.pdf | `HTTP 404` (PDF path unavailable on live check) | Referenced only where corroborated via live accessible NHB/TNAU extension guidance; PDF link flagged for manual verification. |

---

## 2. Verified PPQS / CIBRC Major Uses of Pesticides (MUP) PDFs Inspected

Directly downloaded and verified from `https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides` on **2026-12-18**:

1. **Fungicides MUP (`as on 30.09.2026`):**  
   `https://ppqs.gov.in/sites/default/files/Fungicide%20MUP%20%20as%20on%2030.09.2026.pdf` (`HTTP 200`, 91 pages)
   - Verified Tomato entries inspected:
     - `Azoxystrobin 23% SC` (Page 2): Early & Late blight
     - `Captan 75% WP` (Page 4): Early blight & Late blight
     - `Copper Oxychloride 50% WP` (Page 8): Early blight, Late blight, Leaf spot
     - `Copper Sulphate 2.62% SC` (Page 9): Early blight & Late blight
     - `Mancozeb 75% WG` (Page 18): Early blight
     - `Mefentrifluconazole 200g/l + Pyraclostrobin 200g/l SC` (Page 73): Early blight & Septoria leaf spot
   - Restriction catch verified on Page 29: Older `Streptocycline` bacterial leafspot listing carries regulatory footnote constraints and is **excluded** pending Gazette confirmation.

2. **Bio-Fungicides MUP (`as on 30.09.2026`):**  
   `https://ppqs.gov.in/sites/default/files/3.%20bio%20fungicides%20MUP%20as%20on%2030.09.2026.pdf` (`HTTP 200`, 20 pages)
   - Verified Tomato entries inspected (Page 3):
     - `Pseudomonas fluorescens 1.75% WP`: Early blight (seed treatment `5 g/kg seed`; foliar spray `3 kg/ha`)
     - `Bacillus subtilis 1.50% L.F` (MTCC 25072): Early blight (*Alternaria solani*) (seed treatment `10 ml/kg seed`; foliar spray `3.0 L/ha`)

3. **Insecticides / Miticides MUP (`30.09.2026`):**  
   `https://ppqs.gov.in/sites/default/files/MUP%20%28insecticide%29%20%2030.09.2026.pdf` (`HTTP 200`, 108 pages)
   - Verified Tomato entries inspected:
     - `Abamectin 01.90% EC` (Page 2): Red spider mites and Leaf Miner
     - `Imidacloprid 17.80% SL` (Page 36): Whitefly (*Bemisia tabaci* vector management for TYLCV)

---

## 3. Source Transparency & Historical vs. Current Rule

- **Historical / University Extension Bulletins** (TNAU, ICAR-NRIIPM, NHB): Used for disease identification, symptoms, causal organisms, spread pathways, cultural practices, mechanical traps, biological agents, and state-level IPM frameworks.
- **Current Statutory Pesticide Labels** (CIBRC / PPQS MUP PDFs dated `30.09.2026`): Required exclusively before any chemical active ingredient, formulation, dose, dilution, or Pre-Harvest Interval (PHI) is displayed to users.
