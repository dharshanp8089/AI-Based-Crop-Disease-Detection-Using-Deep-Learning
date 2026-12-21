"""
Diagnosis & Indian Agricultural Management Report Generator (PDF & Markdown).

Produces downloadable farmer reports containing:
- AgriScan AI title & timestamp
- Identified crop, predicted disease, and model confidence score
- Selected Indian State & District + regional advisory scope
- Disease symptoms, cultural/biological management, verified CIBRC chemical table (or
  explicit unverified fallback notice), prevention, recovery, and official source citations
- Mandatory preliminary assessment disclaimer
"""

from __future__ import annotations

import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image

from utils.pesticide_verification import UNVERIFIED_CHEMICAL_MSG

MANDATORY_PDF_DISCLAIMER: str = (
    "This is an AI-generated preliminary assessment, not a confirmed agricultural diagnosis. "
    "Consult a qualified agricultural expert for important crop-management decisions."
)


def _latin_safe(text: str) -> str:
    """Sanitize Unicode characters cleanly when falling back to core PDF Helvetica font."""
    replacements = {
        "•": "-",
        "—": "-",
        "–": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "≥": ">=",
        "≤": "<=",
    }
    out = str(text)
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out.encode("latin-1", errors="replace").decode("latin-1")


def generate_diagnosis_markdown(
    prediction: dict[str, Any],
    advisory: dict[str, Any],
    generated_at: str | None = None,
) -> str:
    """Build a structured UTF-8 Markdown report (preserves Tamil & English text verbatim)."""
    ts = generated_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if advisory.get("language") == "ta":
        from utils.recommendations import get_complete_advisory

        reg = advisory.get("region_context", {})
        advisory = get_complete_advisory(
            crop=advisory.get("crop", "Tomato"),
            disease=advisory.get("disease_information", {}).get("raw_class_label")
            or advisory.get("disease", ""),
            state=reg.get("state"),
            district=reg.get("district"),
            language="en",
        )
    region = advisory.get("region_context", {})
    info = advisory.get("disease_information", {})
    cultural = advisory.get("cultural_management", {})
    bio = advisory.get("biological_management", {})
    chem = advisory.get("chemical_options", {})
    prev = advisory.get("prevention", {})
    rec = advisory.get("recovery", {})

    lines: list[str] = [
        "# AgriScan AI — Diagnosis & Indian Crop Management Report",
        f"**Generated:** {ts}",
        f"**Location:** {region.get('district', 'N/A')}, {region.get('state', 'N/A')} ({region.get('primary_university', '')})",
        "",
        "## 1. AI Screening Summary",
        f"- **Identified Crop:** {prediction.get('crop', 'Unknown')}",
        f"- **Predicted Condition:** {prediction.get('predicted_disease', 'Unknown')}",
        f"- **Model Confidence:** {float(prediction.get('confidence', 0.0)) * 100:.1f}%",
        "",
        f"> **Advisory Notice:** {MANDATORY_PDF_DISCLAIMER}",
        "",
    ]

    if info.get("found"):
        lines.extend(["## 2. Symptoms & Causes", f"- **Scientific Name:** {info.get('scientific_name', '-')}", f"- **Cause:** {info.get('causes', '-')}"])
        for s in info.get("symptoms", []):
            lines.append(f"  - {s}")
        lines.append("")

    if cultural.get("cultural_control") or cultural.get("mechanical_control"):
        lines.append("## 3. Cultural & Mechanical IPM Management")
        for c in cultural.get("cultural_control", []):
            lines.append(f"- {c}")
        for m in cultural.get("mechanical_control", []):
            lines.append(f"- {m}")
        lines.append("")

    if bio.get("biological_control"):
        lines.append("## 4. Biological Management")
        for b in bio.get("biological_control", []):
            lines.append(f"- {b}")
        lines.append("")

    lines.append("## 5. Verified Chemical Management (CIBRC)")
    if chem.get("viral_notice"):
        lines.append(f"**Viral Notice:** {chem['viral_notice']}")
    if chem.get("has_verified_options"):
        for cl in chem.get("verified_claims", []):
            lines.append(
                f"- **{cl['formulation']}** ({cl['active_ingredient']}) | Target: {cl['target_pest_or_disease']} | "
                f"Method: {cl['approved_application_method']} | Dose: {cl['approved_dose']} | "
                f"Dilution: {cl.get('water_dilution_volume', '-')} | PHI: {cl['pre_harvest_interval_days']}"
            )
    elif chem.get("is_healthy"):
        lines.append("- No chemical treatment required for healthy foliage.")
    else:
        lines.append(f"- {chem.get('fallback_message') or UNVERIFIED_CHEMICAL_MSG}")
    lines.append("")

    if prev.get("prevention"):
        lines.append("## 6. Prevention")
        for p in prev["prevention"]:
            lines.append(f"- {p}")
        lines.append("")

    if rec.get("recovery_guidance"):
        lines.append("## 7. Monitoring & Recovery")
        for r in rec["recovery_guidance"]:
            lines.append(f"- {r}")
        lines.append("")

    lines.append("## 8. Official Sources & Verification")
    for src in advisory.get("sources", []):
        lines.append(
            f"- **{src.get('source_organization')}** — {src.get('document_title')} "
            f"({src.get('source_url')}) | Verified: {src.get('verification_date')}"
        )

    return "\n".join(lines)


def generate_diagnosis_pdf(
    prediction: dict[str, Any],
    advisory: dict[str, Any],
    image: Image.Image | Any | None = None,
    generated_at: str | None = None,
) -> bytes:
    """Generate a downloadable PDF diagnosis and Indian IPM management report."""
    from fpdf import FPDF, XPos, YPos

    ts = generated_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if advisory.get("language") == "ta":
        from utils.recommendations import get_complete_advisory

        reg = advisory.get("region_context", {})
        advisory = get_complete_advisory(
            crop=advisory.get("crop", "Tomato"),
            disease=advisory.get("disease_information", {}).get("raw_class_label")
            or advisory.get("disease", ""),
            state=reg.get("state"),
            district=reg.get("district"),
            language="en",
        )
    region = advisory.get("region_context", {})
    info = advisory.get("disease_information", {})
    cultural = advisory.get("cultural_management", {})
    bio = advisory.get("biological_management", {})
    chem = advisory.get("chemical_options", {})
    prev = advisory.get("prevention", {})
    rec = advisory.get("recovery", {})

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Title banner
    pdf.set_fill_color(22, 101, 52)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(
        pdf.epw,
        12,
        _latin_safe("AgriScan AI - Diagnosis & Indian Crop Management Report"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
        fill=True,
    )
    pdf.ln(3)

    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(pdf.epw, 6, _latin_safe(f"Report Date: {ts}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(
        pdf.epw,
        6,
        _latin_safe(
            f"Selected Location: {region.get('district', 'N/A')}, {region.get('state', 'N/A')} | "
            f"Reference Authority: {region.get('primary_university', 'ICAR / KVK')}"
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(2)

    # Optional uploaded leaf image thumbnail
    if image is not None:
        try:
            pil_img = image if isinstance(image, Image.Image) else Image.fromarray(image)
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                tmp_path = Path(tmp.name)
            pil_img.convert("RGB").save(tmp_path, format="JPEG", quality=85)
            pdf.image(str(tmp_path), w=52)
            tmp_path.unlink(missing_ok=True)
            pdf.ln(3)
        except Exception:
            pass

    def _section(heading: str) -> None:
        pdf.set_x(pdf.l_margin)
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(22, 101, 52)
        pdf.cell(pdf.epw, 7, _latin_safe(heading), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_text_color(30, 41, 59)
        pdf.set_font("Helvetica", "", 9.5)

    def _write_block(text: str, height: float = 5.2) -> None:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, height, _latin_safe(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def _bullet(line: str) -> None:
        _write_block(f"- {line}", height=5.2)

    _section("1. Prediction Summary")
    _write_block(
        f"Identified Crop: {prediction.get('crop', 'Unknown')}   |   "
        f"Predicted Disease: {prediction.get('predicted_disease', 'Unknown')}   |   "
        f"Confidence: {float(prediction.get('confidence', 0.0)) * 100:.1f}%",
        height=5.5,
    )

    if info.get("found"):
        _section("2. Disease Symptoms & Cause")
        _bullet(f"Scientific Name: {info.get('scientific_name', '-')}")
        _bullet(f"Cause: {info.get('causes', '-')}")
        for sym in info.get("symptoms", []):
            _bullet(sym)

    if cultural.get("cultural_control") or cultural.get("mechanical_control"):
        _section("3. Cultural & Mechanical Management (IPM)")
        for item in cultural.get("cultural_control", []):
            _bullet(item)
        for item in cultural.get("mechanical_control", []):
            _bullet(item)

    if bio.get("biological_control"):
        _section("4. Biological Management")
        for item in bio.get("biological_control", []):
            _bullet(item)

    _section("5. Verified Chemical Management (CIBRC Label Claims)")
    if chem.get("viral_notice"):
        pdf.set_font("Helvetica", "B", 9.5)
        _write_block(f"IMPORTANT VIRAL NOTICE: {chem['viral_notice']}", height=5.2)
        pdf.set_font("Helvetica", "", 9.5)

    if chem.get("has_verified_options"):
        for cl in chem.get("verified_claims", []):
            _bullet(
                f"{cl['formulation']} ({cl['active_ingredient']}) - Target: {cl['target_pest_or_disease']} | "
                f"Method: {cl['approved_application_method']} | Dose: {cl['approved_dose']} | "
                f"Water: {cl.get('water_dilution_volume', '-')} | PHI: {cl['pre_harvest_interval_days']}"
            )
            for prec in cl.get("safety_precautions", []):
                _write_block(f"   Safety: {prec}", height=4.8)
    elif chem.get("is_healthy"):
        _bullet("Healthy leaf detected. No chemical spray required.")
    else:
        _bullet(chem.get("fallback_message") or UNVERIFIED_CHEMICAL_MSG)

    if prev.get("prevention"):
        _section("6. Prevention")
        for p in prev["prevention"]:
            _bullet(p)

    if rec.get("recovery_guidance"):
        _section("7. Monitoring & Recovery Guidance")
        for r in rec["recovery_guidance"]:
            _bullet(r)

    _section("8. Official Sources & References")
    if advisory.get("sources"):
        for src in advisory["sources"]:
            _bullet(
                f"{src.get('source_organization')} - {src.get('document_title')} "
                f"[{src.get('source_url')}] (Verified: {src.get('verification_date')})"
            )
    else:
        _bullet("No verified sources matched; consult your local KVK.")

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(180, 83, 9)
    _write_block(f"DISCLAIMER: {MANDATORY_PDF_DISCLAIMER}", height=5.2)

    raw_pdf = pdf.output()
    return bytes(raw_pdf) if isinstance(raw_pdf, (bytes, bytearray)) else raw_pdf.encode("latin-1")
