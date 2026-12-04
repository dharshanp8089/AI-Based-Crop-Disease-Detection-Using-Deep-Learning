"""Automated pytest suite for SQLite prediction history persistence."""

from __future__ import annotations

from pathlib import Path

import pytest

from utils.database import (
    clear_prediction_history,
    get_prediction_history,
    init_db,
    insert_prediction,
)


def test_database_insert_retrieve_and_clear(tmp_path: Path) -> None:
    """Verify table initialization, insertion, newest-first retrieval, and clearing."""
    db_file = tmp_path / "test_predictions.db"
    init_db(db_file)
    assert db_file.exists()

    row1 = insert_prediction(
        image_filename="leaf_01.jpg",
        crop_name="Tomato",
        predicted_disease="Tomato Early Blight",
        raw_label="Tomato___Early_blight",
        confidence_score=0.9145,
        predicted_at="2026-12-03 10:00:00",
        db_path=db_file,
    )
    row2 = insert_prediction(
        image_filename="leaf_02.png",
        crop_name="Tomato",
        predicted_disease="Tomato Healthy",
        raw_label="Tomato___healthy",
        confidence_score=0.9820,
        predicted_at="2026-12-03 10:05:00",
        db_path=db_file,
    )
    assert row2 > row1

    history = get_prediction_history(limit=10, db_path=db_file)
    assert len(history) == 2
    assert history[0]["image_filename"] == "leaf_02.png"
    assert history[1]["predicted_disease"] == "Tomato Early Blight"

    deleted = clear_prediction_history(db_path=db_file)
    assert deleted == 2
    assert get_prediction_history(limit=10, db_path=db_file) == []


def test_database_rejects_invalid_inputs(tmp_path: Path) -> None:
    """Empty filename or out-of-range confidence must raise ValueError."""
    db_file = tmp_path / "test_invalid.db"

    with pytest.raises(ValueError):
        insert_prediction(
            image_filename="   ",
            crop_name="Tomato",
            predicted_disease="Tomato Healthy",
            raw_label="Tomato___healthy",
            confidence_score=0.8,
            db_path=db_file,
        )

    with pytest.raises(ValueError):
        insert_prediction(
            image_filename="leaf.jpg",
            crop_name="Tomato",
            predicted_disease="Tomato Healthy",
            raw_label="Tomato___healthy",
            confidence_score=1.25,
            db_path=db_file,
        )
