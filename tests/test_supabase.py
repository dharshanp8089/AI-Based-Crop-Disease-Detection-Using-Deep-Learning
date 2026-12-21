"""Automated pytest suite for Supabase PostgreSQL client, Auth, and RLS-safe DB operations."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import streamlit as st

from utils import database, supabase_client
from utils.database import (
    clear_prediction_history_supabase,
    delete_prediction,
    delete_prediction_supabase,
    fetch_prediction_history,
    get_prediction_history,
    get_prediction_history_supabase,
    init_db,
    insert_prediction,
    insert_prediction_supabase,
    save_prediction_record,
)
from utils.supabase_client import (
    SupabaseConfigError,
    SupabaseOperationError,
    get_supabase_credentials,
    sign_in_with_email,
    sign_up_with_email,
)


def _make_query_mock(rows: list[dict] | None = None, error: Exception | None = None) -> MagicMock:
    """Create a chainable PostgREST table query builder mock."""
    query = MagicMock()
    for method in ("select", "insert", "delete", "eq", "order", "limit"):
        getattr(query, method).return_value = query

    if error is not None:
        query.execute.side_effect = error
    else:
        query.execute.return_value = SimpleNamespace(data=rows if rows is not None else [])
    return query


def test_credentials_reject_missing_and_service_role_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Missing credentials or service-role keys must raise SupabaseConfigError."""
    monkeypatch.setattr(st, "secrets", {})
    monkeypatch.setattr(supabase_client.config, "BASE_DIR", tmp_path)
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)

    with pytest.raises(SupabaseConfigError):
        get_supabase_credentials()

    monkeypatch.setattr(
        st,
        "secrets",
        {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_KEY": "sb_secret_forbidden"},
    )
    with pytest.raises(SupabaseConfigError, match="Service-role"):
        get_supabase_credentials()

    monkeypatch.setattr(
        st,
        "secrets",
        {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_KEY": "sb_publishable_valid_test_key",
        },
    )
    url, key = get_supabase_credentials()
    assert url == "https://example.supabase.co"
    assert key == "sb_publishable_valid_test_key"


def test_supabase_crud_mocked_client() -> None:
    """Verify insert, select, single delete, and clear operations against public.predictions."""
    inserted_row = {
        "id": "11111111-1111-1111-1111-111111111111",
        "user_id": "user-uuid-1",
        "image_name": "tomato_leaf.jpg",
        "plant_name": "Tomato",
        "disease_name": "Tomato Early Blight",
        "confidence": 0.942,
        "created_at": "2026-12-18T10:00:00+00:00",
    }

    mock_client = MagicMock()
    insert_q = _make_query_mock(rows=[inserted_row])
    select_q = _make_query_mock(rows=[inserted_row])
    delete_q = _make_query_mock(rows=[inserted_row])
    clear_q = _make_query_mock(rows=[inserted_row])
    mock_client.table.side_effect = [insert_q, select_q, delete_q, clear_q]

    saved = insert_prediction_supabase(
        image_filename="tomato_leaf.jpg",
        crop_name="Tomato",
        predicted_disease="Tomato Early Blight",
        confidence_score=0.942,
        user_id="user-uuid-1",
        access_token="jwt-token",
        client=mock_client,
    )
    assert saved["id"] == "11111111-1111-1111-1111-111111111111"
    assert saved["predicted_disease"] == "Tomato Early Blight"
    insert_q.insert.assert_called_once_with(
        {
            "user_id": "user-uuid-1",
            "image_name": "tomato_leaf.jpg",
            "plant_name": "Tomato",
            "disease_name": "Tomato Early Blight",
            "confidence": 0.942,
        }
    )

    history = get_prediction_history_supabase(
        limit=50,
        user_id="user-uuid-1",
        access_token="jwt-token",
        client=mock_client,
    )
    assert len(history) == 1
    assert history[0]["image_filename"] == "tomato_leaf.jpg"
    assert history[0]["confidence_score"] == pytest.approx(0.942)
    select_q.eq.assert_called_with("user_id", "user-uuid-1")

    deleted_count = delete_prediction_supabase(
        "11111111-1111-1111-1111-111111111111",
        user_id="user-uuid-1",
        access_token="jwt-token",
        client=mock_client,
    )
    assert deleted_count == 1
    delete_q.eq.assert_any_call("id", "11111111-1111-1111-1111-111111111111")
    delete_q.eq.assert_any_call("user_id", "user-uuid-1")

    cleared_count = clear_prediction_history_supabase(
        user_id="user-uuid-1",
        access_token="jwt-token",
        client=mock_client,
    )
    assert cleared_count == 1
    clear_q.eq.assert_called_with("user_id", "user-uuid-1")


def test_supabase_auth_helpers_mocked(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify email sign-in and sign-up flows including confirmation state."""
    fake_client = MagicMock()
    fake_client.auth.sign_in_with_password.return_value = SimpleNamespace(
        user=SimpleNamespace(id="u-123", email="farmer@example.com"),
        session=SimpleNamespace(access_token="tok-abc", refresh_token="ref-xyz"),
    )
    fake_client.auth.sign_up.return_value = SimpleNamespace(
        user=SimpleNamespace(id="u-456", email="newfarmer@example.com"),
        session=None,
    )
    monkeypatch.setattr(supabase_client, "get_supabase_client", lambda access_token=None: fake_client)

    signed_in = sign_in_with_email("farmer@example.com", "strongpassword")
    assert signed_in["user_id"] == "u-123"
    assert signed_in["access_token"] == "tok-abc"

    signed_up = sign_up_with_email("newfarmer@example.com", "strongpassword")
    assert signed_up["user_id"] == "u-456"
    assert signed_up["requires_email_confirmation"] is True

    with pytest.raises(ValueError, match="Email and password are required"):
        sign_in_with_email("", "strongpassword")

    fake_client.auth.sign_in_with_password.side_effect = RuntimeError("Invalid login credentials")
    with pytest.raises(SupabaseOperationError, match="Invalid login credentials"):
        sign_in_with_email("farmer@example.com", "wrongpassword")


def test_rls_failure_falls_back_to_sqlite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If Supabase insert/select fails (e.g. RLS violation), operations fall back cleanly to SQLite."""
    db_file = tmp_path / "fallback.db"
    init_db(db_file)

    monkeypatch.setattr(database.config, "DATABASE_PATH", db_file)

    def _raise_rls(*args, **kwargs):
        raise SupabaseOperationError("new row violates row-level security policy")

    monkeypatch.setattr(database, "insert_prediction_supabase", _raise_rls)
    monkeypatch.setattr(database, "get_prediction_history_supabase", _raise_rls)

    saved = save_prediction_record(
        image_filename="leaf_fallback.jpg",
        crop_name="Tomato",
        predicted_disease="Tomato Healthy",
        raw_label="Tomato___healthy",
        confidence_score=0.97,
        user_id="user-1",
        access_token="token-1",
    )
    assert saved["backend"] == "sqlite"
    assert saved["warning"] is not None
    assert "row-level security" in saved["warning"]

    backend, rows, warning = fetch_prediction_history(
        limit=10,
        user_id="user-1",
        access_token="token-1",
    )
    assert backend == "sqlite"
    assert warning is not None
    assert len(rows) == 1
    assert rows[0]["image_filename"] == "leaf_fallback.jpg"


def test_sqlite_single_row_delete(tmp_path: Path) -> None:
    """Verify single-row SQLite deletion deletes only the matching row."""
    db_file = tmp_path / "single_delete.db"
    id1 = insert_prediction("a.jpg", "Tomato", "Tomato Healthy", "Tomato___healthy", 0.99, db_path=db_file)
    id2 = insert_prediction("b.jpg", "Tomato", "Tomato Early Blight", "Tomato___Early_blight", 0.85, db_path=db_file)

    assert delete_prediction(id1, db_path=db_file) == 1
    remaining = get_prediction_history(limit=10, db_path=db_file)
    assert [r["id"] for r in remaining] == [id2]


def test_live_supabase_predictions_readonly_connectivity() -> None:
    """Verify live read-only SELECT connectivity to configured Supabase public.predictions."""
    try:
        get_supabase_credentials()
    except SupabaseConfigError:
        pytest.skip("Supabase secrets not configured in this environment.")

    rows = get_prediction_history_supabase(limit=5)
    assert isinstance(rows, list)
