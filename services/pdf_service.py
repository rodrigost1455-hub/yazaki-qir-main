"""
services/pdf_service.py — QIR PDF generation engine.

Loads the Jinja2 template, injects claim data, and renders to PDF via xhtml2pdf.
"""
from __future__ import annotations

import base64
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape

from models import Claim, ClaimImage, ImageType

# ─── Jinja2 Environment ───────────────────────────────────────────────────────

TEMPLATES_DIR = Path(__file__).parent.parent / "templates" / "pdf"

_jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _image_to_base64(file_path: str) -> Optional[str]:
    """Convert an image file to a base64 data URI for embedding in HTML/PDF."""
    if not file_path or not os.path.exists(file_path):
        return None
    ext = Path(file_path).suffix.lower().lstrip(".")
    mime = {
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
        "webp": "image/webp",
        "gif": "image/gif",
    }.get(ext, "image/jpeg")
    with open(file_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:{mime};base64,{b64}"


def _fmt_date(dt: Optional[datetime], fmt: str = "%d %b %Y") -> str:
    if not dt:
        return ""
    return dt.strftime(fmt)


def _images_by_type(images: list[ClaimImage], img_type: ImageType) -> list[dict]:
    result = []
    for img in sorted(images, key=lambda i: i.sort_order):
        if img.image_type == img_type:
            result.append({
                "src": _image_to_base64(img.file_path),
                "caption": img.caption or "",
                "filename": img.filename,
            })
    return [r for r in result if r["src"]]  # exclude missing files


def _images_by_types(images: list[ClaimImage], img_types: List[ImageType], max_count: int = 4) -> list[dict]:
    """Get images matching any of the given types, limited to max_count."""
    result = []
    for img in sorted(images, key=lambda i: i.sort_order):
        if img.image_type in img_types:
            src = _image_to_base64(img.file_path)
            if src:
                result.append({
                    "src": src,
                    "caption": img.caption or "",
                    "filename": img.filename,
                })
    return result[:max_count]


# ─── Main Build Function ──────────────────────────────────────────────────────

def build_qir_context(claim: Claim) -> Dict[str, Any]:
    """
    Transform a Claim ORM object into a rich template context dictionary.
    All images are embedded as base64 data URIs so the PDF is self-contained.
    Images are grouped by 8D step for inline display.
    """
    # Group images by D step:
    # D2: defect + recreacion + aoi + eol images
    # D3: proceso images (containment-related)
    # D4: inspeccion images (root cause analysis)
    # D5-D7: otro images
    imgs_d2 = _images_by_types(claim.images, [
        ImageType.DEFECTO, ImageType.RECREACION, ImageType.AOI_LOG, ImageType.EOL_LOG
    ], max_count=4)
    imgs_d3 = _images_by_types(claim.images, [ImageType.PROCESO], max_count=3)
    imgs_d4 = _images_by_types(claim.images, [ImageType.INSPECCION], max_count=3)
    imgs_d5 = _images_by_types(claim.images, [ImageType.OTRO], max_count=2)
    # D6/D7 currently don't have dedicated image types, but we leave empty lists
    imgs_d6: list[dict] = []
    imgs_d7: list[dict] = []

    return {
        # ── Metadata ─────────────────────────────────────────────────────
        "qir_number": claim.control_number,
        "is_official": claim.is_official,
        "complaint_type": "OFICIAL" if claim.is_official else "NO OFICIAL",
        "customer_qir": claim.customer_qir_number or "",
        "toyota_pn": claim.toyota_part_number or "",
        "yazaki_pn": claim.yazaki_part_number or "",
        "label_pn": claim.label_part_number or "",
        "product_line": claim.product_line or "",
        "plant_sequence": claim.plant_sequence or "",
        "consecutive": claim.consecutive_number or "",

        # ── Defect ───────────────────────────────────────────────────────
        "defect_title": claim.defect_title,
        "defect_description": claim.defect_description,
        "customer_plant": claim.customer_plant or "",
        "customer_complaint": claim.customer_complaint or "",

        # ── Dates ────────────────────────────────────────────────────────
        "manufacturing_date": _fmt_date(claim.manufacturing_date),
        "defect_detected_date": _fmt_date(claim.defect_detected_date),
        "report_date": _fmt_date(claim.created_at),

        # ── Machine Results ───────────────────────────────────────────────
        "aoi_log": claim.aoi_log_text or "",
        "eol_log": claim.eol_log_text or "",
        "aoi_result": claim.aoi_result or "",
        "eol_result": claim.eol_result or "",

        # ── D1 — Team ───────────────────────────────────────────────────
        "d1_team_members": claim.d1_team_members or "",
        "d1_team_leader": claim.d1_team_leader or "",

        # ── D3 — Containment ────────────────────────────────────────────
        "d3_containment_actions": claim.d3_containment_actions or "",
        "d3_containment_date": _fmt_date(claim.d3_containment_date),
        "existing_controls": claim.existing_controls or "",

        # ── D4 — Root Cause ─────────────────────────────────────────────
        "root_cause": claim.root_cause or "",
        "d4_ishikawa": claim.d4_ishikawa or "",
        "d4_five_why": claim.d4_five_why or "",
        "preliminary_conclusion": claim.preliminary_conclusion or "",

        # ── D5 — Corrective Actions ─────────────────────────────────────
        "corrective_actions": claim.corrective_actions or "",
        "d5_completed_at": _fmt_date(claim.d5_completed_at),

        # ── D6 — Implementation ─────────────────────────────────────────
        "d6_implementation": claim.d6_implementation or "",
        "d6_validation_results": claim.d6_validation_results or "",
        "d6_completed_at": _fmt_date(claim.d6_completed_at),

        # ── D7 — Prevention ─────────────────────────────────────────────
        "preventive_actions": claim.preventive_actions or "",
        "d7_systemic_actions": claim.d7_systemic_actions or "",
        "improvement_opportunities": claim.improvement_opportunities or "",

        # ── D8 — Recognition ────────────────────────────────────────────
        "d8_lessons_learned": claim.d8_lessons_learned or "",
        "d8_team_recognition": claim.d8_team_recognition or "",

        # ── Other ───────────────────────────────────────────────────────
        "defect_recreate": claim.defect_recreate_description or "",
        "cleaning_frequency": claim.cleaning_frequency or "",

        # ── Improvement Actions table ─────────────────────────────────────
        "improvement_actions": [
            {
                "description": a.description,
                "responsible": a.responsible_dept or "",
                "due_date": _fmt_date(a.due_date),
                "completed": a.completed,
            }
            for a in sorted(claim.improvement_actions, key=lambda x: x.sort_order)
        ],

        # ── Signatories ──────────────────────────────────────────────────
        "prepared_by": {
            "name": claim.prepared_by.full_name if claim.prepared_by else "",
            "title": claim.prepared_by.job_title if claim.prepared_by else "",
        },
        "reviewed_by": {
            "name": claim.reviewed_by.full_name if claim.reviewed_by else "",
            "title": claim.reviewed_by.job_title if claim.reviewed_by else "",
        },
        "approved_by": {
            "name": claim.approved_by.full_name if claim.approved_by else "",
            "title": claim.approved_by.job_title if claim.approved_by else "",
        },

        # ── Images grouped by D step ─────────────────────────────────────
        "imgs_d2": imgs_d2,
        "imgs_d3": imgs_d3,
        "imgs_d4": imgs_d4,
        "imgs_d5": imgs_d5,
        "imgs_d6": imgs_d6,
        "imgs_d7": imgs_d7,

        # ── Legacy image groups (for backward compat if needed) ──────────
        "imgs_defecto":    _images_by_type(claim.images, ImageType.DEFECTO),
        "imgs_aoi":        _images_by_type(claim.images, ImageType.AOI_LOG),
        "imgs_eol":        _images_by_type(claim.images, ImageType.EOL_LOG),
        "imgs_recreacion": _images_by_type(claim.images, ImageType.RECREACION),
        "imgs_proceso":    _images_by_type(claim.images, ImageType.PROCESO),
        "imgs_inspeccion": _images_by_type(claim.images, ImageType.INSPECCION),
        "imgs_otro":       _images_by_type(claim.images, ImageType.OTRO),
    }


def render_qir_html(claim: Claim) -> str:
    """Render the QIR Jinja2 template to an HTML string."""
    template = _jinja_env.get_template("qir_report.html")
    ctx = build_qir_context(claim)
    return template.render(**ctx)


def generate_qir_pdf(claim: Claim) -> bytes:
    """
    Generate a self-contained QIR PDF using xhtml2pdf.
    Returns raw PDF bytes ready to stream to the client.
    """
    import io
    try:
        from xhtml2pdf import pisa
    except ImportError as e:
        raise RuntimeError(
            "xhtml2pdf no esta instalado. Ejecuta: pip install xhtml2pdf"
        ) from e

    html_content = render_qir_html(claim)
    pdf_buffer = io.BytesIO()
    result = pisa.CreatePDF(
        src=io.StringIO(html_content),
        dest=pdf_buffer,
        encoding="utf-8",
    )
    if result.err:
        raise RuntimeError(f"Error generando PDF: {result.err}")
    return pdf_buffer.getvalue()
