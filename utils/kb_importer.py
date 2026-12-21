"""
Structured Data & Official Document Import Workflow (PDF / HTML / CSV -> Draft -> Human Review).

Rules enforced:
1. Never assume websites allow unrestricted scraping (remote fetch requires explicit opt-in
   and checks robots.txt before requesting).
2. All extracted records enter ONLY as 'draft' with SHA-256 content hashes and source versions.
3. No draft becomes 'approved' without an explicit human review step recorded in the
   verification audit log.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import config

DRAFT_STORE_PATH: Path = config.DATA_DIR / "knowledge" / "draft_submissions.json"
VERIFICATION_LOG_PATH: Path = config.DATA_DIR / "knowledge" / "verification_log.json"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _content_hash(payload: str | bytes) -> str:
    raw = payload.encode("utf-8") if isinstance(payload, str) else payload
    return hashlib.sha256(raw).hexdigest()[:16]


def check_robots_txt_permitted(url: str, user_agent: str = "AgriScanAI-Bot") -> bool:
    """Check robots.txt before fetching an external official page."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return False
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(user_agent, url)
    except Exception:
        return False


def parse_csv_records(csv_path_or_text: Path | str, source_meta: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse structured agricultural CSV rows into draft knowledge/label records."""
    if isinstance(csv_path_or_text, Path):
        text = csv_path_or_text.read_text(encoding="utf-8-sig")
    else:
        text = str(csv_path_or_text)

    reader = csv.DictReader(io.StringIO(text))
    drafts: list[dict[str, Any]] = []
    for idx, row in enumerate(reader, start=1):
        crop = (row.get("crop_name") or "").strip()
        disease = (row.get("disease_name") or "").strip()
        if not crop or not disease:
            continue
        drafts.append(
            {
                "draft_id": f"csv-{_content_hash(json.dumps(row, sort_keys=True))}-{idx}",
                "record_type": row.get("record_type", "knowledge"),
                "crop_name": crop,
                "disease_name": disease,
                "state": (row.get("state") or "National").strip(),
                "district": (row.get("district") or "All Districts").strip(),
                "payload": dict(row),
                "source_meta": dict(source_meta),
                "source_hash": _content_hash(text),
                "review_status": "draft",
                "extracted_at": _utc_now(),
            }
        )
    return drafts


def parse_html_document(html_path_or_text: Path | str, source_meta: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract structured headings/paragraphs from a local HTML extension bulletin into draft records."""
    from bs4 import BeautifulSoup

    if isinstance(html_path_or_text, Path):
        raw_html = html_path_or_text.read_text(encoding="utf-8", errors="replace")
    else:
        raw_html = str(html_path_or_text)

    soup = BeautifulSoup(raw_html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else source_meta.get("document_title", "HTML Extract")
    blocks = [el.get_text(" ", strip=True) for el in soup.find_all(["h1", "h2", "h3", "p", "li"])]
    cleaned = [b for b in blocks if b]

    return [
        {
            "draft_id": f"html-{_content_hash(raw_html)}",
            "record_type": "knowledge_extract",
            "document_title": title,
            "extracted_lines": cleaned[:100],
            "source_meta": dict(source_meta),
            "source_hash": _content_hash(raw_html),
            "review_status": "draft",
            "extracted_at": _utc_now(),
        }
    ]


def parse_pdf_document(pdf_path: Path, source_meta: dict[str, Any], keyword: str = "tomato") -> list[dict[str, Any]]:
    """Extract matching lines from an official local PDF bulletin (e.g. CIBRC MUP) into draft records."""
    from pypdf import PdfReader

    raw_bytes = pdf_path.read_bytes()
    reader = PdfReader(io.BytesIO(raw_bytes))
    matched_snippets: list[dict[str, Any]] = []
    kw = keyword.strip().lower()

    for page_idx, page in enumerate(reader.pages, start=1):
        txt = page.extract_text() or ""
        if not kw or kw in txt.lower():
            lines = [ln.strip() for ln in txt.splitlines() if ln.strip() and (not kw or kw in ln.lower())]
            if lines:
                matched_snippets.append({"page": page_idx, "lines": lines[:25]})

    return [
        {
            "draft_id": f"pdf-{_content_hash(raw_bytes)}",
            "record_type": "pdf_extract",
            "document_title": source_meta.get("document_title", pdf_path.name),
            "matched_pages": matched_snippets,
            "source_meta": dict(source_meta),
            "source_hash": _content_hash(raw_bytes),
            "review_status": "draft",
            "extracted_at": _utc_now(),
        }
    ]


def _load_json_list(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json_list(path: Path, items: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def stage_draft_records(drafts: list[dict[str, Any]], draft_store_path: Path | None = None) -> list[dict[str, Any]]:
    """Persist parsed records strictly in 'draft' status awaiting human verification."""
    path = draft_store_path or DRAFT_STORE_PATH
    existing = _load_json_list(path)
    existing_ids = {item["draft_id"] for item in existing}

    staged: list[dict[str, Any]] = []
    for d in drafts:
        d["review_status"] = "draft"
        if d["draft_id"] not in existing_ids:
            existing.append(d)
            existing_ids.add(d["draft_id"])
            staged.append(d)

    _save_json_list(path, existing)
    return staged


def list_draft_records(draft_store_path: Path | None = None) -> list[dict[str, Any]]:
    return _load_json_list(draft_store_path or DRAFT_STORE_PATH)


def review_draft_record(
    draft_id: str,
    decision: str,
    reviewer: str,
    notes: str,
    *,
    draft_store_path: Path | None = None,
    log_path: Path | None = None,
) -> dict[str, Any]:
    """
    Record an explicit human review ('approved' or 'rejected' or 'outdated') for a staged draft.
    """
    allowed = {"approved", "rejected", "outdated"}
    if decision not in allowed:
        raise ValueError(f"Decision must be one of {sorted(allowed)}")
    if not reviewer.strip() or not notes.strip():
        raise ValueError("Reviewer name and verification notes are required.")

    d_path = draft_store_path or DRAFT_STORE_PATH
    l_path = log_path or VERIFICATION_LOG_PATH
    drafts = _load_json_list(d_path)

    target = next((d for d in drafts if d.get("draft_id") == draft_id), None)
    if target is None:
        raise KeyError(f"Draft record not found: {draft_id}")

    prev_status = target.get("review_status", "draft")
    target["review_status"] = decision
    target["reviewed_by"] = reviewer.strip()
    target["reviewed_at"] = _utc_now()
    _save_json_list(d_path, drafts)

    logs = _load_json_list(l_path)
    audit_entry = {
        "draft_id": draft_id,
        "previous_status": prev_status,
        "verification_status": decision,
        "reviewer": reviewer.strip(),
        "verification_notes": notes.strip(),
        "source_version": target.get("source_meta", {}).get("source_version", "unknown"),
        "source_hash": target.get("source_hash"),
        "reviewed_at": target["reviewed_at"],
    }
    logs.append(audit_entry)
    _save_json_list(l_path, logs)
    return audit_entry
