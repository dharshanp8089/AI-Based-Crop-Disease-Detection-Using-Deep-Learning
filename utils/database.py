"""
SQLite persistence module for storing and retrieving crop disease prediction history.

Uploaded image binaries are NOT stored in the database; only lightweight metadata
(filename, predicted disease, confidence score, and timestamp) is recorded.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import config


def _resolve_db_path(db_path: Path | str | None = None) -> Path:
    """Resolve database path and ensure its parent directory exists."""
    target = Path(db_path) if db_path is not None else config.DATABASE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def init_db(db_path: Path | str | None = None) -> Path:
    """Initialize the SQLite database and create the prediction_history table."""
    target = _resolve_db_path(db_path)
    try:
        with sqlite3.connect(target) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS prediction_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    image_filename TEXT NOT NULL,
                    crop_name TEXT NOT NULL,
                    predicted_disease TEXT NOT NULL,
                    raw_label TEXT NOT NULL,
                    confidence_score REAL NOT NULL,
                    predicted_at TEXT NOT NULL
                )
                """
            )
            conn.commit()
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to initialize SQLite database at {target}: {exc}") from exc
    return target


def insert_prediction(
    image_filename: str,
    crop_name: str,
    predicted_disease: str,
    raw_label: str,
    confidence_score: float,
    predicted_at: str | None = None,
    db_path: Path | str | None = None,
) -> int:
    """
    Insert a single prediction record into SQLite and return the inserted row ID.
    """
    if not image_filename or not image_filename.strip():
        raise ValueError("image_filename must be a non-empty string.")
    if not (0.0 <= float(confidence_score) <= 1.0):
        raise ValueError("confidence_score must be between 0.0 and 1.0.")

    target = init_db(db_path)
    timestamp = predicted_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with sqlite3.connect(target) as conn:
            cursor = conn.execute(
                """
                INSERT INTO prediction_history (
                    image_filename,
                    crop_name,
                    predicted_disease,
                    raw_label,
                    confidence_score,
                    predicted_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    image_filename.strip(),
                    crop_name.strip(),
                    predicted_disease.strip(),
                    raw_label.strip(),
                    float(confidence_score),
                    timestamp,
                ),
            )
            conn.commit()
            return int(cursor.lastrowid)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to insert prediction record: {exc}") from exc


def get_prediction_history(
    limit: int = 100,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """
    Fetch recent prediction history rows ordered newest-first.
    """
    target = init_db(db_path)
    try:
        with sqlite3.connect(target) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT
                    id,
                    image_filename,
                    crop_name,
                    predicted_disease,
                    raw_label,
                    confidence_score,
                    predicted_at
                FROM prediction_history
                ORDER BY id DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to query prediction history: {exc}") from exc


def clear_prediction_history(db_path: Path | str | None = None) -> int:
    """Delete all rows from prediction_history and return the number of deleted rows."""
    target = init_db(db_path)
    try:
        with sqlite3.connect(target) as conn:
            cursor = conn.execute("DELETE FROM prediction_history")
            conn.commit()
            return int(cursor.rowcount)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to clear prediction history: {exc}") from exc
