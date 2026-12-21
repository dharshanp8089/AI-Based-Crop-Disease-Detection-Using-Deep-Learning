"""Dedicated pytest suite for the Indian State & District Agricultural Advisory feature."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from streamlit.testing.v1 import AppTest

import config
from utils import location as loc_mod
from utils.location import (
    get_all_states_and_uts,
    get_districts_for_state,
    get_region_advisory_context,
    load_user_location_profile,
    save_user_location_profile,
)
from utils.recommendations import get_complete_advisory


def test_dynamic_district_list_and_validation() -> None:
    """State changes must update districts dynamically; invalid state/district must raise ValueError."""
    states = get_all_states_and_uts()
    assert len(states) == 36  # 28 States + 8 Union Territories

    tn_districts = get_districts_for_state("Tamil Nadu")
    ka_districts = get_districts_for_state("Karnataka")
    ld_districts = get_districts_for_state("Ladakh")

    assert tn_districts != ka_districts
    assert "Coimbatore" in tn_districts
    assert "Mysuru" in ka_districts
    assert ld_districts == ["Kargil", "Leh"]

    with pytest.raises(ValueError, match="Invalid Indian state/UT"):
        save_user_location_profile("Atlantis", "Coimbatore")

    with pytest.raises(ValueError, match="does not belong"):
        save_user_location_profile("Tamil Nadu", "Mysuru")


def test_unauthenticated_and_supabase_user_profile_persistence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify unauthenticated session save + user-scoped Supabase upsert & retrieval."""
    unauth = save_user_location_profile("Kerala", "Wayanad", preferred_language="en")
    assert unauth["storage_backend"] == "session"
    assert unauth["state"] == "Kerala"
    assert unauth["district"] == "Wayanad"

    # Mock authenticated Supabase upsert & select scoped to user_id
    mock_client = MagicMock()
    upsert_q = MagicMock()
    upsert_q.execute.return_value = SimpleNamespace(data=[{"user_id": "user-uuid-42"}])

    select_q = MagicMock()
    for m in ("select", "eq", "limit"):
        getattr(select_q, m).return_value = select_q
    select_q.execute.return_value = SimpleNamespace(
        data=[{"state": "Punjab", "district": "Ludhiana", "preferred_language": "en"}]
    )

    table_mock = MagicMock()
    table_mock.upsert.return_value = upsert_q
    table_mock.select.return_value = select_q
    mock_client.table.return_value = table_mock

    monkeypatch.setattr(loc_mod, "get_supabase_client", lambda access_token=None: mock_client)

    saved = save_user_location_profile(
        state="Punjab",
        district="Ludhiana",
        preferred_language="en",
        user_id="user-uuid-42",
        access_token="jwt-token-42",
    )
    assert saved["storage_backend"] == "supabase"
    table_mock.upsert.assert_called_once_with(
        {
            "user_id": "user-uuid-42",
            "state": "Punjab",
            "district": "Ludhiana",
            "preferred_language": "en",
        },
        on_conflict="user_id",
    )

    loaded = load_user_location_profile(user_id="user-uuid-42", access_token="jwt-token-42")
    assert loaded["storage_backend"] == "supabase"
    assert loaded["state"] == "Punjab"
    assert loaded["district"] == "Ludhiana"
    select_q.eq.assert_called_with("user_id", "user-uuid-42")


def test_location_based_recommendation_filtering_and_missing_region() -> None:
    """Tamil Nadu must prioritize TNAU; other states must fall back transparently to National ICAR/CIBRC."""
    tn_adv = get_complete_advisory("Tomato", "Tomato___Late_blight", state="Tamil Nadu", district="Madurai")
    assert "TNAU" in tn_adv["region_context"]["advisory_level"]
    assert "TNAU" in tn_adv["disease_information"]["sources"][0]["source_organization"] or any(
        "Tamil Nadu" in s["source_organization"] for s in tn_adv["sources"]
    )

    pb_adv = get_complete_advisory("Tomato", "Tomato___Late_blight", state="Punjab", district="Ludhiana")
    assert "National Verified Guidance" in pb_adv["region_context"]["advisory_level"]
    assert pb_adv["disease_information"]["region_applied"].endswith("National")
    assert "not yet stored" in pb_adv["region_context"]["scope_note"]


def test_streamlit_sidebar_location_selector_updates_districts() -> None:
    """Changing Select State in Streamlit sidebar updates Select District choices cleanly."""
    app_path = str(config.BASE_DIR / "app.py")
    at = AppTest.from_file(app_path, default_timeout=30)
    at.session_state["sb_user"] = {
        "user_id": "test-user-loc",
        "email": "loc@agriscan.example",
        "full_name": "Farmer Test",
        "access_token": "test-jwt-token",
    }
    at.session_state["user_location"] = {
        "state": "Tamil Nadu",
        "district": "Coimbatore",
        "preferred_language": "en",
        "storage_backend": "session",
        "warning": None,
    }
    at = at.run()
    assert not at.exception

    # Sidebar selectboxes: [0] language, [1] state, [2] district
    state_sb = at.sidebar.selectbox[1]
    assert state_sb.label == "Select State"
    assert state_sb.value == "Tamil Nadu"
    assert "Coimbatore" in at.sidebar.selectbox[2].options

    state_sb.set_value("Maharashtra").run()
    assert not at.exception
    updated_dist_sb = at.sidebar.selectbox[2]
    assert updated_dist_sb.label == "Select District"
    assert "Nashik" in updated_dist_sb.options
    assert "Coimbatore" not in updated_dist_sb.options

    save_loc_btns = [b for b in at.sidebar.button if b.label == "Save Location"]
    assert len(save_loc_btns) == 1
    save_loc_btns[0].click().run()
    assert not at.exception
