"""
Indian State and District Selector & Supabase User Location Profile Helper.

Supports all 28 Indian States and 8 Union Territories, prioritizes Tamil Nadu
(TNAU) guidance strictly for Tamil Nadu (never assuming TN recommendations apply
automatically to every state), and persists user profiles to Supabase `user_profiles`
with graceful local session fallback when offline or unauthenticated.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import config
from utils.supabase_client import (
    SupabaseConfigError,
    SupabaseOperationError,
    get_supabase_client,
)

LOCATIONS_JSON_PATH: Path = config.BASE_DIR / "utils" / "data" / "india_states_districts.json"


@lru_cache(maxsize=1)
def load_india_locations() -> dict[str, Any]:
    """Load the India 28 States + 8 UTs district dataset."""
    if not LOCATIONS_JSON_PATH.exists():
        raise FileNotFoundError(f"India locations dataset missing: {LOCATIONS_JSON_PATH}")
    return json.loads(LOCATIONS_JSON_PATH.read_text(encoding="utf-8"))


def get_all_states_and_uts() -> list[str]:
    """Return sorted list of all 28 States and 8 Union Territories (Tamil Nadu first)."""
    states = list(load_india_locations()["states_and_uts"].keys())
    others = sorted(s for s in states if s != "Tamil Nadu")
    return ["Tamil Nadu"] + others if "Tamil Nadu" in states else sorted(states)


def get_districts_for_state(state: str) -> list[str]:
    """Return the verified districts list for a given Indian State or UT."""
    mapping = load_india_locations()["states_and_uts"]
    entry = mapping.get(state)
    if not entry:
        return []
    return list(entry.get("districts", []))


def get_region_advisory_context(state: str | None, district: str | None = None) -> dict[str, Any]:
    """
    Build regional routing context without assuming Tamil Nadu advice applies universally.
    """
    mapping = load_india_locations()["states_and_uts"]
    chosen_state = state if state in mapping else "Tamil Nadu"
    entry = mapping[chosen_state]
    districts = entry.get("districts", [])
    chosen_district = district if district in districts else (districts[0] if districts else "All Districts")

    if chosen_state == "Tamil Nadu":
        advisory_level = "State-Level Verified Guidance (TNAU) + National CIBRC"
        scope_note = (
            f"Prioritizing Tamil Nadu Agricultural University (TNAU) & ICAR-NRIIPM IPM guidance "
            f"for {chosen_district}, Tamil Nadu, alongside national CIBRC label rules."
        )
        kvk_guidance = (
            f"District-specific field confirmation in {chosen_district}, Tamil Nadu can be obtained "
            f"via the {chosen_district} ICAR Krishi Vigyan Kendra (KVK) or TNAU extension centers."
        )
    else:
        advisory_level = "National Verified Guidance (ICAR / NRIIPM / CIBRC)"
        scope_note = (
            f"District-specific treatment tables for {chosen_district}, {chosen_state} are not yet stored "
            f"in the database; displaying national ICAR / NRIIPM / CIBRC verified guidance instead of "
            f"assuming Tamil Nadu-specific recommendations apply automatically. Consult "
            f"{entry['primary_university']} or your local KVK for state/district validation."
        )
        kvk_guidance = (
            f"Consult {entry['primary_university']} or the {chosen_district} ICAR Krishi Vigyan Kendra (KVK) "
            f"for district-level variety and seasonal advisories in {chosen_state}."
        )

    return {
        "state": chosen_state,
        "district": chosen_district,
        "territory_type": entry.get("type", "State"),
        "primary_university": entry.get("primary_university", "ICAR & Local KVK"),
        "portal_url": entry.get("portal_url", "https://icar.org.in/"),
        "recommendation_priority": list(entry.get("recommendation_priority", ["National"])),
        "advisory_level": advisory_level,
        "scope_note": scope_note,
        "kvk_guidance": kvk_guidance,
    }


def load_user_location_profile(
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """
    Load saved state/district/language from Supabase `public.user_profiles` if signed in
    and the table exists; otherwise return safe defaults.
    """
    default_profile = {
        "state": "Tamil Nadu",
        "district": "Coimbatore",
        "preferred_language": "en",
        "storage_backend": "session",
        "warning": None,
    }
    if not user_id or not access_token:
        return default_profile

    try:
        client = get_supabase_client(access_token=access_token)
        res = (
            client.table("user_profiles")
            .select("state, district, preferred_language")
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        rows = res.data or []
        if rows:
            row = rows[0]
            return {
                "state": row.get("state") or "Tamil Nadu",
                "district": row.get("district") or "Coimbatore",
                "preferred_language": row.get("preferred_language") or "en",
                "storage_backend": "supabase",
                "warning": None,
            }
        return {**default_profile, "storage_backend": "supabase"}
    except (SupabaseConfigError, SupabaseOperationError, Exception) as exc:
        return {
            **default_profile,
            "storage_backend": "session",
            "warning": f"Supabase profile unavailable (using session location): {exc}",
        }


def save_user_location_profile(
    state: str,
    district: str,
    preferred_language: str = "en",
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """
    Validate and save Indian state, district, and language preference to Supabase `user_profiles`
    when signed in, falling back gracefully to session state if migration has not run.
    """
    valid_states = load_india_locations()["states_and_uts"]
    if state not in valid_states:
        raise ValueError(f"Invalid Indian state/UT: '{state}'")
    valid_districts = valid_states[state]["districts"]
    if district not in valid_districts:
        raise ValueError(f"District '{district}' does not belong to '{state}'")
    lang = "ta" if preferred_language == "ta" else "en"

    payload = {
        "state": state,
        "district": district,
        "preferred_language": lang,
    }
    if not user_id or not access_token:
        return {**payload, "storage_backend": "session", "warning": None}

    try:
        client = get_supabase_client(access_token=access_token)
        upsert_row = {"user_id": user_id, **payload}
        client.table("user_profiles").upsert(upsert_row, on_conflict="user_id").execute()
        return {**payload, "storage_backend": "supabase", "warning": None}
    except Exception as exc:
        return {
            **payload,
            "storage_backend": "session",
            "warning": f"Saved in active session (Supabase `user_profiles` sync unavailable: {exc})",
        }
