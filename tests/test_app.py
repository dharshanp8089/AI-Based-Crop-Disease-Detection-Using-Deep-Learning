"""Automated Streamlit AppTest suite verifying authenticated AgriScan AI UI pages and workflows."""

from __future__ import annotations

from streamlit.testing.v1 import AppTest

import config


def _authenticated_apptest(app_path: str) -> AppTest:
    at = AppTest.from_file(app_path, default_timeout=30)
    at.session_state["sb_user"] = {
        "user_id": "test-user-001",
        "email": "ravi@agriscan.example",
        "full_name": "Ravi Kumar",
        "access_token": "test-jwt-token",
    }
    at.session_state["user_location"] = {
        "state": "Tamil Nadu",
        "district": "Coimbatore",
        "preferred_language": "en",
        "storage_backend": "session",
        "warning": None,
    }
    return at.run()


def test_streamlit_all_pages_render_cleanly() -> None:
    """Verify authenticated Home, Crop Disease Scanner, Care Guide, History, and Profile pages render cleanly."""
    app_path = str(config.BASE_DIR / "app.py")
    at = _authenticated_apptest(app_path)
    assert not at.exception

    # Default authenticated page is Home with Quick Launch + 5 crop scan buttons
    assert any("Launch Crop Disease Scanner" in b.label for b in at.button)
    for crop in ("Tomato", "Potato", "Chilli", "Rice", "Cotton"):
        assert any(f"Scan {crop}" == b.label for b in at.button)

    launch_buttons = [b for b in at.button if "Launch Crop Disease Scanner" in b.label]
    assert len(launch_buttons) == 1
    launch_buttons[0].click().run()
    assert not at.exception

    # Crop Disease Scanner shows 5 crop cards + Select Crop Model + Analyze with AI
    assert any("Analyze with AI" in b.label for b in at.button)
    crop_selectors = [sb for sb in at.selectbox if sb.label == "Select Crop Model"]
    assert len(crop_selectors) == 1
    assert crop_selectors[0].options == ["Tomato", "Potato", "Chilli", "Rice", "Cotton"]

    # Navigate to Multi-Crop Care Guide and test keyword filter
    at.sidebar.radio[0].set_value("🌱 Multi-Crop Care Guide").run()
    assert not at.exception
    at.text_input[0].set_value("blight").run()
    assert not at.exception

    # Navigate to Scan History
    at.sidebar.radio[0].set_value("🕒 Scan History").run()
    assert not at.exception

    # Navigate to Profile
    at.sidebar.radio[0].set_value("👤 Profile").run()
    assert not at.exception
    assert any("Save Profile Settings" in b.label for b in at.button)

    # Sign out must clear session and return cleanly to Login screen
    signout_btns = [b for b in at.sidebar.button if b.label in ("Sign Out", "வெளியேறு (Sign Out)")]
    assert len(signout_btns) == 1
    signout_btns[0].click().run()
    assert not at.exception
    assert len(at.sidebar.radio) == 0
    assert any("Sign In to AgriScan AI" in b.label for b in at.button)
