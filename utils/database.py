"""
Dual-backend persistence module supporting Supabase PostgreSQL (`public.predictions`)
with local SQLite (`data/predictions.db`) preserved for offline fallback and local testing.

Verified Supabase `public.predictions` schema:
    id, user_id, image_name, plant_name, disease_name, confidence, created_at

Uploaded image binaries are NEVER stored in either database; only lightweight
metadata is persisted.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import config
from utils.supabase_client import (
    SupabaseConfigError,
    SupabaseOperationError,
    get_supabase_client,
)


# ---------------------------------------------------------------------------
# Local SQLite Persistence (Preserved)
# ---------------------------------------------------------------------------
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


def _validate_prediction_fields(image_filename: str, confidence_score: float) -> None:
    if not image_filename or not image_filename.strip():
        raise ValueError("image_filename must be a non-empty string.")
    if not (0.0 <= float(confidence_score) <= 1.0):
        raise ValueError("confidence_score must be between 0.0 and 1.0.")


def insert_prediction(
    image_filename: str,
    crop_name: str,
    predicted_disease: str,
    raw_label: str,
    confidence_score: float,
    predicted_at: str | None = None,
    db_path: Path | str | None = None,
) -> int:
    """Insert a single prediction record into local SQLite and return row ID."""
    _validate_prediction_fields(image_filename, confidence_score)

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
    """Fetch recent SQLite prediction history rows ordered newest-first."""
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


def delete_prediction(record_id: int | str, db_path: Path | str | None = None) -> int:
    """Delete a single prediction row by ID from SQLite."""
    target = init_db(db_path)
    try:
        with sqlite3.connect(target) as conn:
            cursor = conn.execute(
                "DELETE FROM prediction_history WHERE id = ?",
                (int(record_id),),
            )
            conn.commit()
            return int(cursor.rowcount)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to delete prediction record: {exc}") from exc


def clear_prediction_history(db_path: Path | str | None = None) -> int:
    """Delete all rows from SQLite prediction_history and return deleted count."""
    target = init_db(db_path)
    try:
        with sqlite3.connect(target) as conn:
            cursor = conn.execute("DELETE FROM prediction_history")
            conn.commit()
            return int(cursor.rowcount)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to clear prediction history: {exc}") from exc


# ---------------------------------------------------------------------------
# Supabase PostgreSQL (`public.predictions`) Operations
# ---------------------------------------------------------------------------
def _normalize_supabase_row(row: dict[str, Any]) -> dict[str, Any]:
    """Map Supabase `public.predictions` columns into UI-compatible keys."""
    created_raw = str(row.get("created_at") or "")
    formatted_time = created_raw[:19].replace("T", " ") if "T" in created_raw else created_raw
    return {
        "id": row.get("id"),
        "user_id": row.get("user_id"),
        "image_filename": row.get("image_name", ""),
        "crop_name": row.get("plant_name", ""),
        "predicted_disease": row.get("disease_name", ""),
        "raw_label": "",
        "confidence_score": float(row.get("confidence") or 0.0),
        "predicted_at": formatted_time,
        "source": "supabase",
    }


def insert_prediction_supabase(
    image_filename: str,
    crop_name: str,
    predicted_disease: str,
    confidence_score: float,
    user_id: str,
    access_token: str,
    client=None,
) -> dict[str, Any]:
    """
    Insert a prediction record into Supabase `public.predictions` under the
    authenticated user's JWT session (enforcing RLS).
    """
    _validate_prediction_fields(image_filename, confidence_score)
    if not user_id or not access_token:
        raise SupabaseOperationError(
            "Authentication required: sign in with Supabase to save predictions to the cloud."
        )

    sb = client or get_supabase_client(access_token=access_token)
    payload = {
        "user_id": user_id,
        "image_name": image_filename.strip(),
        "plant_name": crop_name.strip(),
        "disease_name": predicted_disease.strip(),
        "confidence": float(confidence_score),
    }
    try:
        res = sb.table("predictions").insert(payload).execute()
    except Exception as exc:
        raise SupabaseOperationError(f"Supabase insert failed: {exc}") from exc

    rows = getattr(res, "data", None) or []
    if not rows:
        raise SupabaseOperationError("Supabase insert returned no record (check RLS policies).")
    return _normalize_supabase_row(rows[0])


def get_prediction_history_supabase(
    limit: int = 100,
    user_id: str | None = None,
    access_token: str | None = None,
    client=None,
) -> list[dict[str, Any]]:
    """Fetch recent predictions from Supabase `public.predictions` ordered newest-first."""
    sb = client or get_supabase_client(access_token=access_token)
    try:
        query = (
            sb.table("predictions")
            .select("id,user_id,image_name,plant_name,disease_name,confidence,created_at")
            .order("created_at", desc=True)
            .limit(int(limit))
        )
        if user_id:
            query = query.eq("user_id", user_id)
        res = query.execute()
    except Exception as exc:
        raise SupabaseOperationError(f"Supabase history query failed: {exc}") from exc

    rows = getattr(res, "data", None) or []
    return [_normalize_supabase_row(r) for r in rows]


def delete_prediction_supabase(
    prediction_id: Any,
    user_id: str,
    access_token: str,
    client=None,
) -> int:
    """
    Safely delete a single prediction owned by `user_id` from Supabase `public.predictions`.
    Always scopes deletion by both `id` and `user_id` and requires an authenticated JWT.
    """
    if not prediction_id:
        raise ValueError("prediction_id is required for deletion.")
    if not user_id or not access_token:
        raise SupabaseOperationError("Authentication required to delete cloud predictions.")

    sb = client or get_supabase_client(access_token=access_token)
    try:
        res = (
            sb.table("predictions")
            .delete()
            .eq("id", prediction_id)
            .eq("user_id", user_id)
            .execute()
        )
    except Exception as exc:
        raise SupabaseOperationError(f"Supabase delete failed: {exc}") from exc

    deleted_rows = getattr(res, "data", None) or []
    return len(deleted_rows)


def clear_prediction_history_supabase(
    user_id: str,
    access_token: str,
    client=None,
) -> int:
    """Safely delete all prediction rows belonging to `user_id` in Supabase."""
    if not user_id or not access_token:
        raise SupabaseOperationError("Authentication required to clear cloud history.")

    sb = client or get_supabase_client(access_token=access_token)
    try:
        res = sb.table("predictions").delete().eq("user_id", user_id).execute()
    except Exception as exc:
        raise SupabaseOperationError(f"Supabase clear history failed: {exc}") from exc

    deleted_rows = getattr(res, "data", None) or []
    return len(deleted_rows)


# ---------------------------------------------------------------------------
# Unified Facade for Streamlit (`app.py`): Supabase when signed in, SQLite fallback
# ---------------------------------------------------------------------------
def save_prediction_record(
    image_filename: str,
    crop_name: str,
    predicted_disease: str,
    raw_label: str,
    confidence_score: float,
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """
    Persist prediction to Supabase when authenticated (while also keeping local SQLite
    backup intact). Falls back cleanly to SQLite if unauthenticated or offline.
    """
    local_id = insert_prediction(
        image_filename=image_filename,
        crop_name=crop_name,
        predicted_disease=predicted_disease,
        raw_label=raw_label,
        confidence_score=confidence_score,
    )

    if user_id and access_token:
        try:
            sb_row = insert_prediction_supabase(
                image_filename=image_filename,
                crop_name=crop_name,
                predicted_disease=predicted_disease,
                confidence_score=confidence_score,
                user_id=user_id,
                access_token=access_token,
            )
            return {"backend": "supabase", "record": sb_row, "sqlite_backup_id": local_id}
        except (SupabaseConfigError, SupabaseOperationError) as exc:
            return {
                "backend": "sqlite",
                "record_id": local_id,
                "warning": f"Saved locally to SQLite; cloud sync skipped ({exc})",
            }

    return {"backend": "sqlite", "record_id": local_id}


def fetch_prediction_history(
    limit: int = 100,
    user_id: str | None = None,
    access_token: str | None = None,
) -> tuple[str, list[dict[str, Any]], str | None]:
    """
    Fetch history from Supabase when authenticated; otherwise return local SQLite history.
    Returns (backend_name, rows, optional_warning_message).
    """
    if user_id and access_token:
        try:
            rows = get_prediction_history_supabase(
                limit=limit,
                user_id=user_id,
                access_token=access_token,
            )
            return "supabase", rows, None
        except (SupabaseConfigError, SupabaseOperationError) as exc:
            sqlite_rows = get_prediction_history(limit=limit)
            return "sqlite", sqlite_rows, f"Cloud history unavailable ({exc}); showing local SQLite history."

    return "sqlite", get_prediction_history(limit=limit), None
