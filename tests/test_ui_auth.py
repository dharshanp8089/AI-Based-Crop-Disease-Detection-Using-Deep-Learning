"""Tests for AgriScan AI separate authentication pages, validators, and UI components."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from streamlit.testing.v1 import AppTest

import config
from utils import supabase_client
from utils.auth_ui import (
    validate_email_format,
    validate_password_strength,
    validate_registration_inputs,
)
from utils.supabase_client import send_password_reset_email, sign_up_with_email


def test_auth_validation_helpers() -> None:
    """Email, password strength, confirmation, and terms validation return actionable errors."""
    assert validate_email_format("") is not None
    assert validate_email_format("invalid-email") is not None
    assert validate_email_format("farmer@tnau.org") is None

    assert len(validate_password_strength("short")) == 2  # <8 chars + no digit
    assert len(validate_password_strength("onlyletters")) == 1  # no digit
    assert len(validate_password_strength("12345678")) == 1  # no letter
    assert validate_password_strength("AgriScan2026") == []

    errs = validate_registration_inputs(
        full_name="A",
        email="bad",
        password="abc",
        confirm_password="xyz",
        accepted_terms=False,
    )
    assert len(errs) >= 5

    ok = validate_registration_inputs(
        full_name="Ravi Kumar",
        email="ravi@example.com",
        password="Harvest2026",
        confirm_password="Harvest2026",
        accepted_terms=True,
    )
    assert ok == []


def test_supabase_auth_signup_metadata_and_reset_password(monkeypatch: pytest.MonkeyPatch) -> None:
    """sign_up_with_email preserves metadata safely and send_password_reset_email invokes Supabase."""
    mock_client = MagicMock()
    mock_user = SimpleNamespace(
        id="uid-999",
        email="ravi@example.com",
        user_metadata={"full_name": "Ravi Kumar"},
    )
    mock_client.auth.sign_up.return_value = SimpleNamespace(user=mock_user, session=None)
    monkeypatch.setattr(supabase_client, "get_supabase_client", lambda access_token=None: mock_client)

    reg = sign_up_with_email("Ravi@Example.com", "Harvest2026", full_name="Ravi Kumar")
    assert reg["full_name"] == "Ravi Kumar"
    assert reg["requires_email_confirmation"] is True
    mock_client.auth.sign_up.assert_called_once_with(
        {
            "email": "ravi@example.com",
            "password": "Harvest2026",
            "options": {"data": {"full_name": "Ravi Kumar"}},
        }
    )

    send_password_reset_email("Ravi@Example.com")
    mock_client.auth.reset_password_for_email.assert_called_once_with("ravi@example.com")

    with pytest.raises(ValueError):
        send_password_reset_email("")


def test_unauthenticated_access_blocks_dashboard_and_navigates_three_auth_screens() -> None:
    """Unauthenticated users see Login, can switch to Register and Forgot Password, and never see dashboard."""
    app_path = str(config.BASE_DIR / "app.py")
    at = AppTest.from_file(app_path, default_timeout=30).run()
    assert not at.exception

    # Protected dashboard navigation is hidden when unauthenticated
    assert len(at.sidebar.radio) == 0
    assert not any("Analyze with AI" in b.label for b in at.button)

    # Screen A: Login page
    assert any("Sign In to AgriScan AI" in b.label for b in at.button)
    assert any("Create an account" in b.label for b in at.button)
    assert any("Forgot password?" in b.label for b in at.button)

    # Switch to Screen B: Registration page
    reg_nav = [b for b in at.button if b.label == "Create an account"][0]
    reg_nav.click().run()
    assert not at.exception
    assert any("Create Account" in b.label for b in at.button)
    assert any("Full Name" in ti.label for ti in at.text_input)

    # Back to Login -> Screen C: Forgot Password
    back_login = [b for b in at.button if b.label == "Back to Login"][0]
    back_login.click().run()
    assert not at.exception
    forgot_nav = [b for b in at.button if b.label == "Forgot password?"][0]
    forgot_nav.click().run()
    assert not at.exception
    assert any("Send Reset Link" in b.label for b in at.button)

    # Switch language to Tamil on auth screen cleanly
    auth_lang = [sb for sb in at.selectbox if "Display Language" in sb.label][0]
    auth_lang.set_value("தமிழ் (Tamil)").run()
    assert not at.exception
