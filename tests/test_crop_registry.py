"""Automated pytest suite verifying the Phase 1 Five-Crop Registry preserves Tomato untouched."""

from __future__ import annotations

import config
from utils.crop_registry import (
    get_crop_entry,
    get_pending_crops,
    get_registry_summary_rows,
    get_trained_crops,
    load_five_crop_registry,
)


def test_five_crop_registry_structure_and_pending_status() -> None:
    """Verify all 5 crops (Tomato, Potato, Chilli, Rice & Cotton) are trained/active totaling 30 classes."""
    registry = load_five_crop_registry()
    crops = registry["crops"]
    assert list(crops.keys()) == ["Tomato", "Potato", "Chilli", "Rice", "Cotton"]

    assert get_trained_crops() == ["Tomato", "Potato", "Chilli", "Rice", "Cotton"]
    assert get_pending_crops() == []

    total_active_classes = sum(len(crops[c]["supported_disease_classes"]) for c in get_trained_crops())
    assert total_active_classes == 30

    tomato = get_crop_entry("Tomato")
    assert tomato is not None
    assert tomato["model_path"] == "models/crop_disease_mobilenetv2.keras"
    assert (config.BASE_DIR / tomato["model_path"]).exists()
    assert len(tomato["supported_disease_classes"]) == 10
    assert tomato["evaluation_metrics"]["test_accuracy"] == 0.9343

    potato = get_crop_entry("Potato")
    assert potato is not None
    assert potato["training_status"] == "trained"
    assert potato["is_active_for_inference"] is True
    assert potato["model_path"] == "models/crop_models/potato_mobilenetv2.keras"
    assert (config.BASE_DIR / potato["model_path"]).exists()
    assert len(potato["supported_disease_classes"]) == 3
    assert potato["evaluation_metrics"]["test_accuracy"] == 0.9691

    chilli = get_crop_entry("Chilli")
    assert chilli is not None
    assert chilli["training_status"] == "trained"
    assert chilli["is_active_for_inference"] is True
    assert chilli["model_path"] == "models/crop_models/chilli_mobilenetv2.keras"
    assert (config.BASE_DIR / chilli["model_path"]).exists()
    assert len(chilli["supported_disease_classes"]) == 6
    assert chilli["evaluation_metrics"]["test_accuracy"] == 0.9677

    rice = get_crop_entry("Rice")
    assert rice is not None
    assert rice["training_status"] == "trained"
    assert rice["is_active_for_inference"] is True
    assert rice["model_path"] == "models/crop_models/rice_mobilenetv2.keras"
    assert (config.BASE_DIR / rice["model_path"]).exists()
    assert len(rice["supported_disease_classes"]) == 4
    assert rice["evaluation_metrics"]["test_accuracy"] == 0.8584

    cotton = get_crop_entry("Cotton")
    assert cotton is not None
    assert cotton["training_status"] == "trained"
    assert cotton["is_active_for_inference"] is True
    assert len(cotton["supported_disease_classes"]) == 7
    assert (config.BASE_DIR / cotton["model_path"]).exists()
    assert cotton["evaluation_metrics"] is not None
    assert cotton["evaluation_metrics"]["test_accuracy"] == 0.9342
    assert cotton["evaluation_metrics"]["pending_review"] is False
    assert cotton["dataset_audit"]["downloaded"] is True


def test_chilli_audit_splits_have_zero_leakage() -> None:
    """Verify downloaded Indian Hot Chilli dataset split has 0 group overlaps and is active after Phase D."""
    import pandas as pd

    chilli = get_crop_entry("Chilli")
    assert chilli is not None
    assert chilli["is_active_for_inference"] is True
    assert len(chilli["candidate_classes_from_dataset"]) == 6

    manifest = config.DATASET_DIR / "chilli_splits_manifest.csv"
    if manifest.exists():
        df = pd.read_csv(manifest)
        train_g = set(df[df["split"] == "train"]["group_id"])
        val_g = set(df[df["split"] == "val"]["group_id"])
        test_g = set(df[df["split"] == "test"]["group_id"])
        assert len(train_g & val_g) == 0
        assert len(train_g & test_g) == 0
        assert len(val_g & test_g) == 0


def test_cotton_audit_splits_have_zero_leakage() -> None:
    """Verify SAR-CLD-2024 Cotton audit splits have 0 group overlaps and Cotton is active after Phase K."""
    import pandas as pd

    cotton = get_crop_entry("Cotton")
    assert cotton is not None
    assert cotton["training_status"] == "trained"
    assert cotton["is_active_for_inference"] is True
    assert cotton["dataset_audit"]["downloaded"] is True
    assert "CC BY 4.0" in cotton["dataset_licence"]
    assert "b3jy2p6k8w" in cotton["dataset_url"]
    assert len(cotton["candidate_classes_from_dataset"]) == 7

    manifest = config.DATASET_DIR / "cotton_splits_manifest.csv"
    if manifest.exists():
        df = pd.read_csv(manifest)
        train_g = set(df[df["split"] == "train"]["group_id"])
        val_g = set(df[df["split"] == "val"]["group_id"])
        test_g = set(df[df["split"] == "test"]["group_id"])
        assert len(train_g & val_g) == 0
        assert len(train_g & test_g) == 0
        assert len(val_g & test_g) == 0


def test_chilli_is_indian_hot_chilli_not_bell_pepper() -> None:
    """Indian Chilli dataset must explicitly avoid PlantVillage bell-pepper substitution."""
    chilli = get_crop_entry("Chilli")
    assert chilli is not None
    assert "Pepper,_bell" not in chilli["dataset_source"]
    assert "ymt8k9bjkn" in chilli["dataset_url"]
    assert "CC BY 4.0" in chilli["dataset_licence"]

    rows = get_registry_summary_rows()
    assert len(rows) == 5


def test_rice_audit_splits_have_zero_leakage() -> None:
    """Verify RiceLeafBD audit splits have 0 group overlaps and Rice is activated after Phase G."""
    import pandas as pd

    rice = get_crop_entry("Rice")
    assert rice is not None
    assert rice["training_status"] == "trained"
    assert rice["is_active_for_inference"] is True
    assert rice["dataset_audit"]["downloaded"] is True
    assert "CC BY 4.0" in rice["dataset_licence"]
    assert "kx9rx8p2mz" in rice["dataset_url"]
    assert len(rice["candidate_classes_from_dataset"]) == 4

    manifest = config.DATASET_DIR / "rice_splits_manifest.csv"
    if manifest.exists():
        df = pd.read_csv(manifest)
        train_g = set(df[df["split"] == "train"]["group_id"])
        val_g = set(df[df["split"] == "val"]["group_id"])
        test_g = set(df[df["split"] == "test"]["group_id"])
        assert len(train_g & val_g) == 0
        assert len(train_g & test_g) == 0
        assert len(val_g & test_g) == 0


def test_cotton_audit_splits_have_zero_leakage() -> None:
    """Verify SAR-CLD-2024 Cotton audit splits have 0 group overlaps and Cotton is active after Phase K."""
    import pandas as pd

    cotton = get_crop_entry("Cotton")
    assert cotton is not None
    assert cotton["training_status"] == "trained"
    assert cotton["is_active_for_inference"] is True
    assert cotton["dataset_audit"]["downloaded"] is True
    assert "CC BY 4.0" in cotton["dataset_licence"]
    assert "b3jy2p6k8w" in cotton["dataset_url"]
    assert len(cotton["candidate_classes_from_dataset"]) == 7

    manifest = config.DATASET_DIR / "cotton_splits_manifest.csv"
    if manifest.exists():
        df = pd.read_csv(manifest)
        train_g = set(df[df["split"] == "train"]["group_id"])
        val_g = set(df[df["split"] == "val"]["group_id"])
        test_g = set(df[df["split"] == "test"]["group_id"])
        assert len(train_g & val_g) == 0
        assert len(train_g & test_g) == 0
        assert len(val_g & test_g) == 0
