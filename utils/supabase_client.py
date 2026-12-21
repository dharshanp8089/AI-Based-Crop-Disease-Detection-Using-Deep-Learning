"""
Reusable Supabase client and authentication helper for AgriScan AI.

Security rules:
- Reads SUPABASE_URL and SUPABASE_KEY from st.secrets (with optional .env / TOML fallback
  for non-Streamlit CLI/test contexts).
- Uses ONLY the public/publishable anon key and user JWT sessions so PostgreSQL
  Row-Level Security (RLS) is always enforced.
- Explicitly rejects service-role / secret keys.
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

from supabase import Client, create_client

import config


class SupabaseConfigError(RuntimeError):
    """Raised when Supabase credentials are missing, invalid, or unsafe."""


class SupabaseOperationError(RuntimeError):
    """Raised when a Supabase API / Auth / PostgREST call fails."""


def _is_secret_or_service_key(key: str) -> bool:
    lowered = key.strip().lower()
    return lowered.startswith("sb_secret_") or "service_role" in lowered


def get_supabase_credentials() -> tuple[str, str]:
    """
    Resolve SUPABASE_URL and SUPABASE_KEY securely from Streamlit secrets,
    falling back to environment variables or .streamlit/secrets.toml when outside Streamlit.
    """
    url = ""
    key = ""

    # 1. Primary source: st.secrets
    try:
        import streamlit as st

        if "SUPABASE_URL" in st.secrets:
            url = str(st.secrets["SUPABASE_URL"]).strip()
        if "SUPABASE_KEY" in st.secrets:
            key = str(st.secrets["SUPABASE_KEY"]).strip()
    except Exception:
        pass

    # 2. Environment variable fallback
    if not url:
        url = os.getenv("SUPABASE_URL", "").strip()
    if not key:
        key = os.getenv("SUPABASE_KEY", "").strip()

    # 3. Direct TOML fallback (useful for pytest / CLI scripts)
    if not url or not key:
        secrets_file = config.BASE_DIR / ".streamlit" / "secrets.toml"
        if secrets_file.exists():
            try:
                parsed = tomllib.loads(secrets_file.read_text(encoding="utf-8"))
                url = url or str(parsed.get("SUPABASE_URL", "")).strip()
                key = key or str(parsed.get("SUPABASE_KEY", "")).strip()
            except Exception as exc:
                raise SupabaseConfigError(
                    f"Unable to parse .streamlit/secrets.toml: {exc}"
                ) from exc

    if not url or not key:
        raise SupabaseConfigError(
            "SUPABASE_URL and SUPABASE_KEY must be configured in .streamlit/secrets.toml."
        )
    if not url.startswith("https://"):
        raise SupabaseConfigError("SUPABASE_URL must be a valid https:// Supabase project URL.")
    if _is_secret_or_service_key(key):
        raise SupabaseConfigError(
            "Service-role / secret keys must never be used in the client application. "
            "Provide the publishable/anon SUPABASE_KEY instead."
        )

    return url, key


def get_supabase_client(access_token: str | None = None) -> Client:
    """
    Create a Supabase client using SUPABASE_URL and SUPABASE_KEY.
    When an authenticated user's access_token is provided, attach it to PostgREST
    so RLS policies evaluate against that user's auth.uid() without mutating a shared global.
    """
    url, key = get_supabase_credentials()
    try:
        client = create_client(url, key)
        if access_token:
            client.postgrest.auth(access_token)
        return client
    except Exception as exc:
        raise SupabaseOperationError(f"Failed to initialize Supabase client: {exc}") from exc


def sign_in_with_email(email: str, password: str) -> dict[str, Any]:
    """Authenticate an existing Supabase Auth user via email & password."""
    if not email or not email.strip() or not password:
        raise ValueError("Email and password are required.")

    client = get_supabase_client()
    try:
        response = client.auth.sign_in_with_password(
            {"email": email.strip().lower(), "password": password}
        )
    except Exception as exc:
        raise SupabaseOperationError(f"Sign-in failed: {exc}") from exc

    user = getattr(response, "user", None)
    session = getattr(response, "session", None)
    if user is None or session is None:
        raise SupabaseOperationError(
            "Sign-in did not return an active session. Confirm your email address and try again."
        )

    user_meta = getattr(user, "user_metadata", None) or {}
    return {
        "user_id": str(user.id),
        "email": str(getattr(user, "email", email.strip().lower())),
        "full_name": str(user_meta.get("full_name", "")).strip(),
        "access_token": str(session.access_token),
        "refresh_token": str(getattr(session, "refresh_token", "")),
    }


def sign_up_with_email(
    email: str,
    password: str,
    full_name: str | None = None,
) -> dict[str, Any]:
    """Register a new Supabase Auth user via email & password (with optional full_name metadata)."""
    if not email or not email.strip():
        raise ValueError("A valid email address is required.")
    if not password or len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")

    payload: dict[str, Any] = {"email": email.strip().lower(), "password": password}
    if full_name and full_name.strip():
        payload["options"] = {"data": {"full_name": full_name.strip()}}

    client = get_supabase_client()
    try:
        response = client.auth.sign_up(payload)
    except Exception as exc:
        raise SupabaseOperationError(f"Registration failed: {exc}") from exc

    user = getattr(response, "user", None)
    session = getattr(response, "session", None)
    if user is None:
        raise SupabaseOperationError("Registration failed: no user returned by Supabase Auth.")

    user_meta = getattr(user, "user_metadata", None) or {}
    resolved_name = (
        str(user_meta.get("full_name", "")).strip()
        or (full_name.strip() if full_name else "")
    )
    return {
        "user_id": str(user.id),
        "email": str(getattr(user, "email", email.strip().lower())),
        "full_name": resolved_name,
        "access_token": str(session.access_token) if session else None,
        "refresh_token": str(getattr(session, "refresh_token", "")) if session else None,
        "requires_email_confirmation": session is None,
    }


def send_password_reset_email(email: str) -> None:
    """Trigger a Supabase Auth password reset email without exposing credentials."""
    if not email or not email.strip():
        raise ValueError("A valid email address is required.")

    client = get_supabase_client()
    try:
        client.auth.reset_password_for_email(email.strip().lower())
    except Exception as exc:
        raise SupabaseOperationError(f"Could not send reset email: {exc}") from exc


def sign_out(access_token: str | None = None) -> None:
    """Sign out the current Supabase Auth session safely."""
    try:
        client = get_supabase_client(access_token=access_token)
        client.auth.sign_out()
    except Exception:
        pass
