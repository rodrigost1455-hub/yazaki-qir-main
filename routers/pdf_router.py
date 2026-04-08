"""
routers/pdf_router.py — Endpoint to generate and stream the QIR PDF.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from auth import get_current_active_user
from database import get_db
from models import Claim, User
from services.pdf_service import generate_qir_pdf

router = APIRouter(prefix="/api/pdf", tags=["Generación PDF"])


@router.get("/{claim_id}/download")
def download_qir_pdf(
    claim_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """
    Generate and stream the QIR PDF for the given claim.
    Returns the PDF as an attachment with a descriptive filename.
    """
    claim: Claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Reclamo no encontrado.")

    try:
        pdf_bytes = generate_qir_pdf(claim)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    safe_name = claim.control_number.replace(" ", "_").replace("/", "-")
    filename = f"QIR_{safe_name}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{claim_id}/preview", response_class=Response)
def preview_qir_html(
    claim_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """
    Preview the QIR report as rendered HTML (useful for development/debugging).
    """
    from services.pdf_service import render_qir_html

    claim: Claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Reclamo no encontrado.")

    html = render_qir_html(claim)
    return Response(content=html, media_type="text/html")
