"""
Indian Agricultural Disease-Management Recommendation Engine.

Design guarantees:
- Queries approved records from Supabase (`disease_treatment_knowledge`,
  `treatment_sources`, `pesticide_label_claims`) when migrated & available,
  falling back seamlessly to the verified local JSON store (`indian_agricultural_kb.json`).
- Never generates pesticide prescriptions from model confidence or free-text LLMs.
- Enforces `utils.pesticide_verification.filter_verified_claims()` on every chemical lookup.
- Respects regional boundaries (e.g. Tamil Nadu TNAU guidance prioritized for Tamil Nadu;
  national ICAR/NRIIPM/CIBRC guidance used cleanly for other Indian states without
  assuming Tamil Nadu rules automatically apply nationwide).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import config
from utils.location import get_region_advisory_context
from utils.pesticide_verification import (
    UNVERIFIED_CHEMICAL_MSG,
    VIRAL_NO_CURE_NOTICE,
    filter_verified_claims,
)
from utils.supabase_client import get_supabase_client

KB_JSON_PATH: Path = config.BASE_DIR / "utils" / "data" / "indian_agricultural_kb.json"

UNAVAILABLE_KNOWLEDGE_MSG: str = (
    "Verified management information is not currently available. "
    "Please contact your nearest Krishi Vigyan Kendra or agricultural officer."
)

UNAVAILABLE_KNOWLEDGE_MSG_TA: str = (
    "சரிபார்க்கப்பட்ட நோய் மேலாண்மைத் தகவல் தற்போது இல்லை. "
    "தயவுசெய்து அருகிலுள்ள வேளாண் அறிவியல் நிலையம் (KVK) அல்லது வேளாண் அதிகாரியைத் தொடர்பு கொள்ளவும்."
)


def _load_local_kb(kb_path: Path | None = None) -> dict[str, Any]:
    path = kb_path or KB_JSON_PATH
    if not path.exists():
        raise FileNotFoundError(f"Indian agricultural knowledge base not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _fetch_supabase_kb() -> dict[str, Any] | None:
    """
    Attempt to read approved records from Supabase PostgreSQL tables.
    Returns None cleanly if the knowledge base tables have not been migrated or are empty.
    """
    try:
        client = get_supabase_client()
        src_res = client.table("treatment_sources").select("*").eq("review_status", "approved").execute()
        kn_res = client.table("disease_treatment_knowledge").select("*").eq("review_status", "approved").execute()
        pest_res = (
            client.table("pesticide_label_claims")
            .select("*")
            .eq("review_status", "approved")
            .eq("is_current_cibrc_label", True)
            .execute()
        )
        sources = src_res.data or []
        knowledge = kn_res.data or []
        claims = pest_res.data or []
        if not knowledge:
            return None

        src_by_id = {s["id"]: s for s in sources if "id" in s}
        for s in sources:
            if "source_code" not in s:
                s["source_code"] = s.get("id", "")
        for rec in knowledge:
            src_obj = src_by_id.get(rec.get("source_id"))
            rec["source_codes"] = [src_obj["source_code"]] if src_obj else []
        for c in claims:
            src_obj = src_by_id.get(c.get("source_id"))
            c["source_code"] = src_obj["source_code"] if src_obj else ""

        return {
            "sources": sources,
            "knowledge_records": knowledge,
            "pesticide_label_claims": claims,
            "backend": "supabase",
        }
    except Exception:
        return None


def _get_active_kb(kb_path: Path | None = None, use_supabase: bool = False) -> dict[str, Any]:
    if use_supabase and kb_path is None:
        sb_kb = _fetch_supabase_kb()
        if sb_kb is not None:
            return sb_kb
    data = _load_local_kb(kb_path)
    data["backend"] = "local_verified_kb"
    return data


def _matches_crop_and_disease(rec: dict[str, Any], crop: str, disease: str) -> bool:
    if str(rec.get("crop_name", "")).strip().lower() != str(crop).strip().lower():
        return False
    query = str(disease).strip().lower()
    raw_lbl = str(rec.get("raw_class_label", "")).strip().lower()
    d_name = str(rec.get("disease_name", "")).strip().lower()
    sci_name = str(rec.get("scientific_name", "")).strip().lower()
    return query == raw_lbl or query == d_name or query in d_name or (sci_name and query == sci_name)


def _select_regional_record(
    records: list[dict[str, Any]],
    crop: str,
    disease: str,
    state: str | None = None,
    district: str | None = None,
) -> dict[str, Any] | None:
    """
    Pick the highest-priority approved record matching (crop, disease, region):
    1. Exact approved district match (if present in DB)
    2. Exact approved state match (e.g. Tamil Nadu -> TNAU record)
    3. Approved National record (ICAR / NRIIPM) — never forces Tamil Nadu onto other states!
    """
    approved = [
        r
        for r in records
        if str(r.get("review_status", "")).lower() == "approved"
        and _matches_crop_and_disease(r, crop, disease)
    ]
    if not approved:
        return None

    chosen_state = (state or "National").strip()
    chosen_district = (district or "All Districts").strip()

    # 1. Exact district match
    for rec in approved:
        if (
            rec.get("state", "").lower() == chosen_state.lower()
            and rec.get("district", "").lower() == chosen_district.lower()
            and chosen_district.lower() != "all districts"
        ):
            return rec

    # 2. Exact state match
    for rec in approved:
        if rec.get("state", "").lower() == chosen_state.lower():
            return rec

    # 3. National verified fallback
    for rec in approved:
        if rec.get("state", "").lower() == "national":
            return rec

    # Only fall back to another state's record if caller explicitly asked without state restriction
    if state is None:
        return approved[0]
    return None


def _localized_field(rec: dict[str, Any], field: str, language: str) -> Any:
    if language == "ta":
        ta_val = rec.get(f"{field}_ta")
        if ta_val:
            return ta_val
    return rec.get(field)


def _resolve_sources(rec: dict[str, Any], sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_code = {s.get("source_code"): s for s in sources}
    resolved = []
    for code in rec.get("source_codes", []):
        src = by_code.get(code)
        if src and str(src.get("review_status", "")).lower() == "approved":
            resolved.append(src)
    return resolved


def get_disease_information(
    crop: str,
    disease: str,
    state: str | None = None,
    district: str | None = None,
    language: str = "en",
    *,
    kb_path: Path | None = None,
    use_supabase: bool = False,
) -> dict[str, Any]:
    """Retrieve approved disease profile, symptoms, causes, spread, and sources."""
    kb = _get_active_kb(kb_path=kb_path, use_supabase=use_supabase)
    rec = _select_regional_record(kb["knowledge_records"], crop, disease, state=state, district=district)
    if rec is None:
        return {
            "found": False,
            "crop": crop,
            "disease": disease,
            "message": UNAVAILABLE_KNOWLEDGE_MSG_TA if language == "ta" else UNAVAILABLE_KNOWLEDGE_MSG,
            "sources": [],
        }

    sources = _resolve_sources(rec, kb["sources"])
    return {
        "found": True,
        "crop": rec["crop_name"],
        "disease": rec["disease_name"],
        "raw_class_label": rec["raw_class_label"],
        "scientific_name": rec.get("scientific_name"),
        "disease_category": rec.get("disease_category"),
        "is_viral": bool(rec.get("is_viral", False)),
        "region_applied": f"{rec.get('district', 'All Districts')}, {rec.get('state', 'National')}",
        "region_scope": rec.get("region_scope", "national"),
        "symptoms": _localized_field(rec, "symptoms", language) or [],
        "causes": _localized_field(rec, "causes", language) or "",
        "spread_method": _localized_field(rec, "spread_method", language) or "",
        "environmental_conditions": _localized_field(rec, "environmental_conditions", language) or "",
        "immediate_management": _localized_field(rec, "immediate_management", language) or [],
        "mechanical_control": _localized_field(rec, "mechanical_control", language) or [],
        "verification_date": rec.get("verification_date"),
        "publication_date": rec.get("publication_date"),
        "review_status": rec.get("review_status"),
        "sources": sources,
    }


def get_cultural_management(
    crop: str,
    disease: str,
    state: str | None = None,
    district: str | None = None,
    language: str = "en",
    *,
    kb_path: Path | None = None,
    use_supabase: bool = False,
) -> dict[str, Any]:
    """Retrieve verified cultural & mechanical IPM management steps."""
    kb = _get_active_kb(kb_path=kb_path, use_supabase=use_supabase)
    rec = _select_regional_record(kb["knowledge_records"], crop, disease, state=state, district=district)
    if rec is None:
        return {
            "found": False,
            "cultural_control": [],
            "mechanical_control": [],
            "message": UNAVAILABLE_KNOWLEDGE_MSG_TA if language == "ta" else UNAVAILABLE_KNOWLEDGE_MSG,
            "sources": [],
        }

    return {
        "found": True,
        "region_applied": f"{rec.get('district', 'All Districts')}, {rec.get('state', 'National')}",
        "cultural_control": _localized_field(rec, "cultural_control", language) or [],
        "mechanical_control": _localized_field(rec, "mechanical_control", language) or [],
        "sources": _resolve_sources(rec, kb["sources"]),
    }


def get_biological_management(
    crop: str,
    disease: str,
    state: str | None = None,
    district: str | None = None,
    language: str = "en",
    *,
    kb_path: Path | None = None,
    use_supabase: bool = False,
) -> dict[str, Any]:
    """Retrieve verified biological control guidance and CIBRC bio-fungicides where applicable."""
    kb = _get_active_kb(kb_path=kb_path, use_supabase=use_supabase)
    rec = _select_regional_record(kb["knowledge_records"], crop, disease, state=state, district=district)
    if rec is None:
        return {
            "found": False,
            "biological_control": [],
            "cibrc_bio_products": [],
            "message": UNAVAILABLE_KNOWLEDGE_MSG_TA if language == "ta" else UNAVAILABLE_KNOWLEDGE_MSG,
            "sources": [],
        }

    sources_by_code = {s.get("source_code"): s for s in kb["sources"]}
    bio_claims = [
        c for c in kb["pesticide_label_claims"] if c.get("product_category") == "bio_fungicide"
    ]
    bio_check = filter_verified_claims(
        bio_claims,
        crop=crop,
        disease_or_raw_label=rec["raw_class_label"],
        is_viral=bool(rec.get("is_viral", False)),
        region_state=state,
        sources_by_code=sources_by_code,
    )

    return {
        "found": True,
        "region_applied": f"{rec.get('district', 'All Districts')}, {rec.get('state', 'National')}",
        "biological_control": _localized_field(rec, "biological_control", language) or [],
        "cibrc_bio_products": bio_check["verified_claims"],
        "sources": _resolve_sources(rec, kb["sources"]),
    }


def get_verified_chemical_options(
    crop: str,
    disease: str,
    region: str | dict[str, Any] | None = None,
    language: str = "en",
    *,
    kb_path: Path | None = None,
    use_supabase: bool = False,
    reference_date: date | None = None,
) -> dict[str, Any]:
    """
    Retrieve strictly verified current CIBRC pesticide label claims for (crop, disease, region).
    Rejects wrong crops, expired sources, non-current labels, and viral-cure claims.
    """
    region_state: str | None = None
    if isinstance(region, dict):
        region_state = region.get("state")
    elif isinstance(region, str) and region.strip():
        region_state = region.strip()

    kb = _get_active_kb(kb_path=kb_path, use_supabase=use_supabase)
    rec = _select_regional_record(kb["knowledge_records"], crop, disease, state=region_state)

    if rec is None:
        return {
            "found": False,
            "is_healthy": False,
            "is_viral": False,
            "has_verified_options": False,
            "verified_claims": [],
            "rejected_claims": [],
            "chemical_note": "",
            "viral_notice": None,
            "fallback_message": UNVERIFIED_CHEMICAL_MSG,
            "sources": [],
        }

    is_healthy = rec.get("disease_category") == "healthy"
    is_non_infectious_cat = rec.get("disease_category") in {
        "healthy",
        "nutritional_deficiency",
        "abiotic_chemical_injury",
        "physiological_condition",
        "variegation_condition",
    }
    is_viral = bool(rec.get("is_viral", False))
    sources_by_code = {s.get("source_code"): s for s in kb["sources"]}

    if is_non_infectious_cat:
        return {
            "found": True,
            "is_healthy": is_healthy,
            "is_non_infectious": True,
            "is_viral": False,
            "has_verified_options": False,
            "verified_claims": [],
            "rejected_claims": [],
            "chemical_note": _localized_field(rec, "chemical_management_note", language) or "",
            "viral_notice": None,
            "fallback_message": None,
            "sources": [],
        }

    non_bio_claims = [
        c for c in kb["pesticide_label_claims"] if c.get("product_category") != "bio_fungicide"
    ]
    checked = filter_verified_claims(
        non_bio_claims,
        crop=crop,
        disease_or_raw_label=rec["raw_class_label"],
        is_viral=is_viral,
        region_state=region_state,
        sources_by_code=sources_by_code,
        reference_date=reference_date,
    )

    verified_sources: list[dict[str, Any]] = []
    seen_codes: set[str] = set()
    for claim in checked["verified_claims"]:
        code = claim.get("source_code")
        if code and code not in seen_codes and code in sources_by_code:
            seen_codes.add(code)
            verified_sources.append(sources_by_code[code])

    return {
        "found": True,
        "is_healthy": False,
        "is_viral": is_viral,
        "has_verified_options": checked["has_verified_options"],
        "verified_claims": checked["verified_claims"],
        "rejected_claims": checked["rejected_claims"],
        "chemical_note": _localized_field(rec, "chemical_management_note", language) or "",
        "viral_notice": VIRAL_NO_CURE_NOTICE if is_viral else None,
        "fallback_message": None if checked["has_verified_options"] else UNVERIFIED_CHEMICAL_MSG,
        "sources": verified_sources,
    }


def get_prevention_guidance(
    crop: str,
    disease: str,
    state: str | None = None,
    district: str | None = None,
    language: str = "en",
    *,
    kb_path: Path | None = None,
    use_supabase: bool = False,
) -> dict[str, Any]:
    """Retrieve verified preventive agricultural practices."""
    kb = _get_active_kb(kb_path=kb_path, use_supabase=use_supabase)
    rec = _select_regional_record(kb["knowledge_records"], crop, disease, state=state, district=district)
    if rec is None:
        return {
            "found": False,
            "prevention": [],
            "message": UNAVAILABLE_KNOWLEDGE_MSG_TA if language == "ta" else UNAVAILABLE_KNOWLEDGE_MSG,
            "sources": [],
        }

    return {
        "found": True,
        "region_applied": f"{rec.get('district', 'All Districts')}, {rec.get('state', 'National')}",
        "prevention": _localized_field(rec, "prevention", language) or [],
        "sources": _resolve_sources(rec, kb["sources"]),
    }


def get_recovery_guidance(
    crop: str,
    disease: str,
    state: str | None = None,
    district: str | None = None,
    language: str = "en",
    *,
    kb_path: Path | None = None,
    use_supabase: bool = False,
) -> dict[str, Any]:
    """Retrieve verified monitoring and post-intervention crop recovery guidance."""
    kb = _get_active_kb(kb_path=kb_path, use_supabase=use_supabase)
    rec = _select_regional_record(kb["knowledge_records"], crop, disease, state=state, district=district)
    if rec is None:
        return {
            "found": False,
            "recovery_guidance": [],
            "message": UNAVAILABLE_KNOWLEDGE_MSG_TA if language == "ta" else UNAVAILABLE_KNOWLEDGE_MSG,
            "sources": [],
        }

    return {
        "found": True,
        "region_applied": f"{rec.get('district', 'All Districts')}, {rec.get('state', 'National')}",
        "recovery_guidance": _localized_field(rec, "recovery_guidance", language) or [],
        "sources": _resolve_sources(rec, kb["sources"]),
    }


def get_complete_advisory(
    crop: str,
    disease: str,
    state: str | None = "Tamil Nadu",
    district: str | None = "Coimbatore",
    language: str = "en",
    *,
    kb_path: Path | None = None,
    use_supabase: bool = False,
) -> dict[str, Any]:
    """
    Assemble the complete structured Indian disease-management advisory, clearly separating
    verified guidance from unavailable/unverified sections.
    """
    region_ctx = get_region_advisory_context(state=state, district=district)
    applied_state = region_ctx["state"]
    applied_district = region_ctx["district"]

    info = get_disease_information(
        crop, disease, state=applied_state, district=applied_district, language=language,
        kb_path=kb_path, use_supabase=use_supabase,
    )
    cultural = get_cultural_management(
        crop, disease, state=applied_state, district=applied_district, language=language,
        kb_path=kb_path, use_supabase=use_supabase,
    )
    biological = get_biological_management(
        crop, disease, state=applied_state, district=applied_district, language=language,
        kb_path=kb_path, use_supabase=use_supabase,
    )
    chemical = get_verified_chemical_options(
        crop, disease, region={"state": applied_state, "district": applied_district}, language=language,
        kb_path=kb_path, use_supabase=use_supabase,
    )
    prevention = get_prevention_guidance(
        crop, disease, state=applied_state, district=applied_district, language=language,
        kb_path=kb_path, use_supabase=use_supabase,
    )
    recovery = get_recovery_guidance(
        crop, disease, state=applied_state, district=applied_district, language=language,
        kb_path=kb_path, use_supabase=use_supabase,
    )

    # Deduplicate all verified sources referenced across sections
    merged_sources: list[dict[str, Any]] = []
    seen_codes: set[str] = set()
    for block in (info, cultural, biological, chemical, prevention, recovery):
        for src in block.get("sources", []):
            code = src.get("source_code") or src.get("source_url")
            if code and code not in seen_codes:
                seen_codes.add(code)
                merged_sources.append(src)

    verified_sections: list[str] = []
    unavailable_sections: list[dict[str, str]] = []

    if info["found"]:
        verified_sections.extend(["disease_information", "cultural_management", "biological_management", "prevention", "recovery"])
    else:
        unavailable_sections.append({"section": "disease_information", "reason": info["message"]})

    if chemical["is_healthy"]:
        verified_sections.append("chemical_not_required_healthy")
    elif chemical.get("is_non_infectious"):
        verified_sections.append("chemical_not_required_non_infectious")
    elif chemical["has_verified_options"]:
        verified_sections.append("verified_chemical_management")
    else:
        unavailable_sections.append(
            {
                "section": "chemical_management",
                "reason": chemical.get("fallback_message") or UNVERIFIED_CHEMICAL_MSG,
            }
        )

    return {
        "found": info["found"],
        "crop": crop,
        "disease": info.get("disease", disease),
        "region_context": region_ctx,
        "language": language,
        "disease_information": info,
        "cultural_management": cultural,
        "biological_management": biological,
        "chemical_options": chemical,
        "prevention": prevention,
        "recovery": recovery,
        "sources": merged_sources,
        "verified_sections": verified_sections,
        "unavailable_sections": unavailable_sections,
    }


def get_supported_crop_coverage(kb_path: Path | None = None) -> dict[str, Any]:
    """Return explicit crop coverage statuses so unsupported crops are never overstated."""
    kb = _load_local_kb(kb_path)
    return dict(kb.get("target_indian_crops_status", {}))
