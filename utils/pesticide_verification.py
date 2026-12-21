"""
CIBRC / PPQS Pesticide Safety & Label Verification Engine.

Strict safety guarantees:
1. Never recommend a chemical simply because it appears in an older agricultural article.
2. Require exact crop match, target disease/pest match, approved review status,
   current CIBRC label flag, and non-expired review date.
3. Never present chemicals as a direct cure for viral diseases; vector-control claims
   must be explicitly flagged as vector management only.
4. When verification is unavailable, return the standardized fallback message:
   "Chemical treatment could not be verified. Please consult your local KVK or agricultural officer."
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

UNVERIFIED_CHEMICAL_MSG: str = (
    "Chemical treatment could not be verified. Please consult your local KVK or agricultural officer."
)

VIRAL_NO_CURE_NOTICE: str = (
    "Viral diseases cannot be cured directly by chemical sprays. Do not spray fungicides "
    "or bactericides for a virus; manage insect vectors and rogue infected plants instead."
)


def _parse_iso_date(value: str | date | None) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def verify_pesticide_claim(
    claim: dict[str, Any],
    crop: str,
    disease_or_raw_label: str,
    *,
    is_viral: bool = False,
    region_state: str | None = None,
    sources_by_code: dict[str, dict[str, Any]] | None = None,
    reference_date: date | None = None,
) -> tuple[bool, str | None]:
    """
    Validate a single CIBRC pesticide label claim against strict Indian regulatory safety rules.

    Returns:
        (True, None) if safe and verified; otherwise (False, rejection_reason).
    """
    today = reference_date or date.today()

    if str(claim.get("review_status", "")).lower() != "approved":
        return False, f"Label claim status is '{claim.get('review_status')}' (not approved)."

    if not bool(claim.get("is_current_cibrc_label", False)):
        return False, "Not marked as a current CIBRC/PPQS statutory label claim."

    # Check expiry / review due date on the claim itself
    claim_due = _parse_iso_date(claim.get("expiry_or_review_due_date"))
    if claim_due is not None and claim_due < today:
        return False, f"Label claim review expired on {claim_due.isoformat()}."

    # Validate backing official source if source metadata is supplied
    source_code = claim.get("source_code")
    if sources_by_code is not None:
        src = sources_by_code.get(source_code or "")
        if not src:
            return False, "Missing official source record."
        if str(src.get("review_status", "")).lower() != "approved":
            return False, f"Source '{source_code}' status is '{src.get('review_status')}'."
        if src.get("source_type") != "cibrc_registration":
            return False, "Source is not a current CIBRC/PPQS pesticide registration document."
        if bool(src.get("is_historical_research", False)):
            return False, "Historical research sources cannot authorize pesticide labels."
        src_due = _parse_iso_date(src.get("expiry_or_review_due_date"))
        if src_due is not None and src_due < today:
            return False, f"Source '{source_code}' expired on {src_due.isoformat()}."

    # Exact registered crop check
    reg_crop = str(claim.get("registered_crop", "")).strip().lower()
    if not reg_crop or reg_crop != str(crop).strip().lower():
        return False, f"Wrong-crop pesticide rejected: registered for '{claim.get('registered_crop')}', not '{crop}'."

    # Target disease or mapped PlantVillage raw label check
    query_norm = str(disease_or_raw_label).strip().lower()
    mapped_labels = [str(lbl).strip().lower() for lbl in claim.get("mapped_raw_class_labels", [])]
    target_text = str(claim.get("target_pest_or_disease", "")).strip().lower()
    if query_norm not in mapped_labels and query_norm not in target_text and target_text not in query_norm:
        return False, f"Target disease mismatch: claim targets '{claim.get('target_pest_or_disease')}'."

    # Viral cure block: only allow vector management claims explicitly flagged as vector control
    is_vector_only = bool(claim.get("is_vector_control_only", False))
    if is_viral and not is_vector_only:
        return False, "Rejected: chemicals cannot be claimed as a direct cure for viral diseases."

    # Region check
    if region_state:
        states = [str(s).strip().lower() for s in claim.get("applicable_states", ["All India"])]
        if "all india" not in states and region_state.strip().lower() not in states:
            return False, f"Label claim not mapped for region '{region_state}'."

    # Mandatory label fields check
    required_fields = (
        "active_ingredient",
        "formulation",
        "approved_application_method",
        "approved_dose",
        "pre_harvest_interval_days",
    )
    for field in required_fields:
        if not str(claim.get(field, "")).strip():
            return False, f"Incomplete CIBRC label claim (missing '{field}')."

    return True, None


def filter_verified_claims(
    claims: list[dict[str, Any]],
    crop: str,
    disease_or_raw_label: str,
    *,
    is_viral: bool = False,
    region_state: str | None = None,
    sources_by_code: dict[str, dict[str, Any]] | None = None,
    reference_date: date | None = None,
) -> dict[str, Any]:
    """
    Filter a list of pesticide label claims and separate verified options from rejections.
    """
    verified: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []

    for claim in claims:
        ok, reason = verify_pesticide_claim(
            claim,
            crop=crop,
            disease_or_raw_label=disease_or_raw_label,
            is_viral=is_viral,
            region_state=region_state,
            sources_by_code=sources_by_code,
            reference_date=reference_date,
        )
        if ok:
            verified.append(claim)
        else:
            rejected.append(
                {
                    "active_ingredient": str(claim.get("active_ingredient", "Unknown")),
                    "formulation": str(claim.get("formulation", "")),
                    "reason": reason or "Verification failed",
                }
            )

    return {
        "has_verified_options": len(verified) > 0,
        "verified_claims": verified,
        "rejected_claims": rejected,
        "is_viral_disease": is_viral,
        "viral_notice": VIRAL_NO_CURE_NOTICE if is_viral else None,
        "fallback_message": UNVERIFIED_CHEMICAL_MSG if not verified else None,
    }
