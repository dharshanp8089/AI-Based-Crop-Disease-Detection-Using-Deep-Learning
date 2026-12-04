"""Automated Streamlit AppTest suite verifying the SaaS-style AgriScan AI web application."""

from __future__ import annotations

from streamlit.testing.v1 import AppTest

import config


def test_streamlit_all_pages_render_cleanly() -> None:
    """Verify Crop Disease scanner landing, Home, Care Guide, and Scan History render cleanly."""
    app_path = str(config.BASE_DIR / "app.py")
    at = AppTest.from_file(app_path, default_timeout=30).run()
    assert not at.exception

    # Default page is Crop Disease Scanner with Analyze with AI button
    assert any("Analyze with AI" in b.label for b in at.button)

    # Navigate to Home and click Launch Crop Disease Scanner
    at.sidebar.radio[0].set_value("🏠 Home").run()
    assert not at.exception
    launch_buttons = [b for b in at.button if "Launch Crop Disease Scanner" in b.label]
    assert len(launch_buttons) == 1

    launch_buttons[0].click().run()
    assert not at.exception
    assert any("Analyze with AI" in b.label for b in at.button)

    # Navigate to Care Guide and test keyword filter
    at.sidebar.radio[0].set_value("🌱 Care Guide").run()
    assert not at.exception
    at.text_input[0].set_value("blight").run()
    assert not at.exception

    # Navigate to Scan History
    at.sidebar.radio[0].set_value("🕒 Scan History").run()
    assert not at.exception
