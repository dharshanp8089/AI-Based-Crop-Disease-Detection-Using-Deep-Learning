# Dataset Directory

This directory holds the PlantVillage tomato leaf image dataset used for training, validation, and testing.

> **Note:** Raw and processed image files are excluded from Git tracking via `.gitignore` because of their large size.

## Dataset Source

- **Repository:** [spMohanty/PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset)
- **Subset Used:** `raw/color` (Tomato leaf disease classes + Healthy class)

## Automatic Setup (Recommended)

Run the preprocessing pipeline, which can automatically download only the required Tomato folders from GitHub using sparse checkout if they are not already present:

```bash
python -m src.data_preprocessing --download
```

## Manual Download & Organization

If automatic download fails (for example, due to network restrictions):

1. Clone or download the PlantVillage repository:
   ```bash
   git clone --depth 1 --filter=blob:none --sparse https://github.com/spMohanty/PlantVillage-Dataset.git
   cd PlantVillage-Dataset
   git sparse-checkout set raw/color/Tomato___Bacterial_spot raw/color/Tomato___Early_blight raw/color/Tomato___Late_blight raw/color/Tomato___Leaf_Mold raw/color/Tomato___Septoria_leaf_spot "raw/color/Tomato___Spider_mites Two-spotted_spider_mite" raw/color/Tomato___Target_Spot raw/color/Tomato___Tomato_Yellow_Leaf_Curl_Virus raw/color/Tomato___Tomato_mosaic_virus raw/color/Tomato___healthy
   ```
2. Copy the 10 `Tomato___*` folders into:
   ```text
   dataset/raw/
   ├── Tomato___Bacterial_spot/
   ├── Tomato___Early_blight/
   ├── Tomato___Late_blight/
   ├── Tomato___Leaf_Mold/
   ├── Tomato___Septoria_leaf_spot/
   ├── Tomato___Spider_mites Two-spotted_spider_mite/
   ├── Tomato___Target_Spot/
   ├── Tomato___Tomato_Yellow_Leaf_Curl_Virus/
   ├── Tomato___Tomato_mosaic_virus/
   └── Tomato___healthy/
   ```
3. Run the preprocessing script to validate images, remove exact duplicates, prevent split leakage across near-duplicates, and create `dataset/splits_manifest.csv` and `dataset/dataset_summary.json`:
   ```bash
   python -m src.data_preprocessing
   ```
