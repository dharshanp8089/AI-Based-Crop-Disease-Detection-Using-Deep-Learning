"""
Central configuration file for AI-Based Crop Disease Detection Using Deep Learning.

All file paths are resolved relative to the project root directory so the project
runs portably across Windows, macOS, and Linux without hardcoded paths.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Project Root & Directory Paths
# ---------------------------------------------------------------------------
BASE_DIR: Path = Path(__file__).resolve().parent

DATASET_DIR: Path = BASE_DIR / "dataset"
RAW_DATASET_DIR: Path = DATASET_DIR / "raw"
PROCESSED_DATASET_DIR: Path = DATASET_DIR / "processed"
SPLITS_MANIFEST_PATH: Path = DATASET_DIR / "splits_manifest.csv"
DATASET_SUMMARY_PATH: Path = DATASET_DIR / "dataset_summary.json"

MODELS_DIR: Path = BASE_DIR / "models"
BEST_MODEL_PATH: Path = MODELS_DIR / "crop_disease_mobilenetv2.keras"
CLASS_INDICES_PATH: Path = MODELS_DIR / "class_indices.json"
TRAINING_HISTORY_PATH: Path = MODELS_DIR / "training_history.json"
MODEL_CONFIG_PATH: Path = MODELS_DIR / "model_config.json"
PREPROCESSING_CONFIG_PATH: Path = MODELS_DIR / "preprocessing_config.json"

RESULTS_DIR: Path = BASE_DIR / "results"
EVALUATION_METRICS_PATH: Path = RESULTS_DIR / "evaluation_metrics.json"
CLASSIFICATION_REPORT_PATH: Path = RESULTS_DIR / "classification_report.json"
CONFUSION_MATRIX_PLOT_PATH: Path = RESULTS_DIR / "confusion_matrix.png"
TRAINING_CURVES_PLOT_PATH: Path = RESULTS_DIR / "training_curves.png"

SCREENSHOTS_DIR: Path = BASE_DIR / "screenshots"
NOTEBOOKS_DIR: Path = BASE_DIR / "notebooks"

# SQLite database stored inside a dedicated data/ folder
DATA_DIR: Path = BASE_DIR / "data"
DATABASE_PATH: Path = DATA_DIR / "predictions.db"

# ---------------------------------------------------------------------------
# Dataset & Crop Scope Configuration
# ---------------------------------------------------------------------------
PLANTVILLAGE_REPO_URL: str = "https://github.com/spMohanty/PlantVillage-Dataset.git"
PLANTVILLAGE_SUBDIR: str = "raw/color"

# Crops enabled in the current pipeline. Additional crops (e.g., "Potato",
# "Pepper,_bell", "Corn_(maize)") can be added here when expanding the model.
ACTIVE_CROPS: tuple[str, ...] = ("Tomato",)

# Human-friendly crop display names mapped from PlantVillage folder prefixes
CROP_DISPLAY_NAMES: dict[str, str] = {
    "Tomato": "Tomato",
    "Potato": "Potato",
    "Pepper,_bell": "Chilli / Bell Pepper",
    "Corn_(maize)": "Corn (Maize)",
    "Apple": "Apple",
    "Grape": "Grape",
}

VALID_IMAGE_EXTENSIONS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

# ---------------------------------------------------------------------------
# Preprocessing & Splitting Configuration
# ---------------------------------------------------------------------------
IMAGE_HEIGHT: int = 224
IMAGE_WIDTH: int = 224
IMAGE_SIZE: tuple[int, int] = (IMAGE_HEIGHT, IMAGE_WIDTH)
IMAGE_CHANNELS: int = 3
INPUT_SHAPE: tuple[int, int, int] = (IMAGE_HEIGHT, IMAGE_WIDTH, IMAGE_CHANNELS)

# Normalization mode: "rescale_0_1" scales pixels from [0, 255] to [0.0, 1.0].
# The exact same normalization is applied in training, evaluation, and inference.
NORMALIZATION_MODE: str = "rescale_0_1"
RESCALE_FACTOR: float = 1.0 / 255.0

RANDOM_SEED: int = 42
TRAIN_RATIO: float = 0.70
VAL_RATIO: float = 0.15
TEST_RATIO: float = 0.15

# Perceptual dHash threshold (Hamming distance <= threshold) used to group
# near-duplicate images so they stay in the same split and prevent data leakage.
NEAR_DUPLICATE_HAMMING_THRESHOLD: int = 4

# ---------------------------------------------------------------------------
# Model & Training Hyperparameters
# ---------------------------------------------------------------------------
BACKBONE_NAME: str = "MobileNetV2"
BATCH_SIZE: int = 32
EPOCHS_HEAD: int = 8
EPOCHS_FINETUNE: int = 4
LEARNING_RATE_HEAD: float = 1e-3
LEARNING_RATE_FINETUNE: float = 1e-4
DROPOUT_RATE: float = 0.3
DENSE_UNITS: int = 256
FINE_TUNE_AT_LAYER: int = 100  # Unfreeze MobileNetV2 layers from this index upward

# ---------------------------------------------------------------------------
# Inference Configuration
# ---------------------------------------------------------------------------
TOP_K_PREDICTIONS: int = 3
LOW_CONFIDENCE_THRESHOLD: float = 0.60


def ensure_directories() -> None:
    """Create all required project directories if they do not exist."""
    for directory in (
        DATASET_DIR,
        RAW_DATASET_DIR,
        PROCESSED_DATASET_DIR,
        MODELS_DIR,
        RESULTS_DIR,
        SCREENSHOTS_DIR,
        NOTEBOOKS_DIR,
        DATA_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)


def parse_plantvillage_label(raw_folder_name: str) -> tuple[str, str]:
    """
    Parse a PlantVillage folder name like 'Tomato___Early_blight' into
    a clean (crop_name, disease_name) pair.
    """
    if "___" in raw_folder_name:
        raw_crop, raw_disease = raw_folder_name.split("___", maxsplit=1)
    else:
        raw_crop, raw_disease = "Unknown", raw_folder_name

    crop_name = CROP_DISPLAY_NAMES.get(raw_crop, raw_crop.replace("_", " ").strip())

    # Clean up redundant crop prefixes inside the disease portion
    # e.g., 'Tomato_Yellow_Leaf_Curl_Virus' -> 'Tomato Yellow Leaf Curl Virus'
    disease_clean = raw_disease.replace("_", " ").strip()
    if disease_clean.lower() == "healthy":
        disease_display = f"{crop_name} Healthy"
    elif disease_clean.lower().startswith(crop_name.lower()):
        disease_display = disease_clean
    else:
        disease_display = f"{crop_name} {disease_clean}"

    # Normalize spacing
    disease_display = " ".join(disease_display.split())
    return crop_name, disease_display
