# Cotton Held-Out Test Classification Report (`SAR-CLD-2024` — Phase I)

**Evaluated:** `2026-12-18 20:54:01`  
**Held-Out Test Samples:** `319` images (`0` dHash group overlap with training or validation splits)  
**Source JSON:** `results/cotton/classification_report.json` & `results/cotton/evaluation_metrics.json`

---

## 1. Per-Class Precision, Recall, F1-Score & Support

| Class | Category Safety Tag | Precision | Recall | F1-Score | Support |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Cotton Bacterial Blight** | `infectious_bacterial` | `0.94` (`0.9394`) | `0.84` (`0.8378`) | `0.89` (`0.8857`) | `37` |
| **Cotton Curl Virus** | `infectious_viral` | `0.95` (`0.9538`) | `0.98` (`0.9841`) | `0.97` (`0.9688`) | `63` |
| **Cotton Healthy Leaf** | `healthy` | `0.91` (`0.9143`) | `0.86` (`0.8649`) | `0.89` (`0.8889`) | `37` |
| **Cotton Herbicide Growth Damage** | `abiotic_chemical_injury` | `1.00` (`1.0000`) | `1.00` (`1.0000`) | `1.00` (`1.0000`) | `42` |
| **Cotton Leaf Hopper Jassids** | `insect_pest_damage` | `0.91` (`0.9118`) | `0.86` (`0.8611`) | `0.89` (`0.8857`) | `36` |
| **Cotton Leaf Redding** | `physiological_condition` | `0.93` (`0.9326`) | `0.95` (`0.9540`) | `0.94` (`0.9432`) | `87` |
| **Cotton Leaf Variegation** | `variegation_condition` | `0.81` (`0.8095`) | `1.00` (`1.0000`) | `0.89` (`0.8947`) | `17` |
| **Overall Accuracy** | — | — | — | **`0.9342`** | **`319`** |
| **Macro Average** | — | **`0.9231`** | **`0.9289`** | **`0.9239`** | **`319`** |
| **Weighted Average** | — | **`0.9354`** | **`0.9342`** | **`0.9337`** | **`319`** |

---

## 2. Held-Out Test Confusion Matrix (`319` Images)

Rows = Actual Class, Columns = Predicted Class (`BB`, `CV`, `HL`, `HGD`, `LHJ`, `LR`, `LV`):

```text
[[31,  0,  2,  0,  1,  3,  0],   <- Actual: Cotton Bacterial Blight (37)
 [ 1, 62,  0,  0,  0,  0,  0],   <- Actual: Cotton Curl Virus (63)
 [ 0,  2, 32,  0,  1,  0,  2],   <- Actual: Cotton Healthy Leaf (37)
 [ 0,  0,  0, 42,  0,  0,  0],   <- Actual: Cotton Herbicide Growth Damage (42)
 [ 0,  0,  1,  0, 31,  3,  1],   <- Actual: Cotton Leaf Hopper Jassids (36)
 [ 1,  1,  0,  0,  1, 83,  1],   <- Actual: Cotton Leaf Redding (87)
 [ 0,  0,  0,  0,  0,  0, 17]]   <- Actual: Cotton Leaf Variegation (17)
```

---

## 3. Targeted Class Analysis & Known Limitations

1. **Leaf Variegation (`support = 17` — Precision `0.81`, Recall `1.00`, F1 `0.89`):**
   - Balanced class weighting (`2.631`) ensured **`17/17` (`100%`) recall** on held-out `Leaf Variegation` images, while `4` non-variegated leaves (`2` Healthy, `1` Leaf Hopper Jassids, `1` Leaf Redding) were false-positived into `Leaf Variegation` (`21` total predicted as Variegation -> `17/21 = 80.95%` precision). Because test support is small (`17` images), additional field samples should be gathered before claiming high specificity on pale/chlorotic foliage.
2. **Leaf Hopper / Jassids (`support = 36` — Precision `0.91`, Recall `0.86`, F1 `0.89`):**
   - `3` early/advanced `Leaf Hopper Jassids` samples were misclassified as `Leaf Redding` (`3`), `1` as `Healthy Leaf`, and `1` as `Leaf Variegation`. Field progression from jassid hopperburn leaf-margin brick-reddening into generalized leaf reddening (`Leaf Redding`) is biologically expected, making manual underside nymph inspection (ETL scouting) essential.
3. **Bacterial Blight (`support = 37` — Precision `0.94`, Recall `0.84`, F1 `0.89`):**
   - `3` samples misclassified as `Leaf Redding`, `2` as `Healthy Leaf`, `1` as `Leaf Hopper Jassids`.
4. **Benchmark Generalization Caveat:**
   - These metrics reflect controlled `SAR-CLD-2024` (`800×800`) held-out test splits only and must not be represented as guaranteed live Indian farm accuracy across other cotton cultivars or foliar diseases absent from the 7 classes (e.g., Alternaria Leaf Spot, Myrothecium Leaf Spot, Grey Mildew).
