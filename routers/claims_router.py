"""
routers/claims_router.py — CRUD endpoints for QIR claims and image uploads.
Updated: robust try/except/finally transactions + department & SQE filters.
"""
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from auth import get_current_active_user, require_min_role
from config import settings
from database import get_db
from models import (
    Claim, ClaimImage, ClaimStatus, Department, ImageType,
    ImprovementAction, User, UserRole,
)
from schemas import ClaimCreate, ClaimListOut, ClaimOut, ClaimUpdate

router = APIRouter(prefix="/api/claims", tags=["Reclamos QIR"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
ALLOWED_MIMETYPES  = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_BYTES = settings.MAX_FILE_SIZE_MB * 1024 * 1024

# SLA business rules
SLA_3D_HOURS = 24
SLA_8D_DAYS  = 15


def _get_claim_or_404(claim_id: int, db: Session) -> Claim:
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Reclamo no encontrado.")
    return claim


# ─── CRUD ─────────────────────────────────────────────────────────────────────

@router.get("", response_model=List[ClaimListOut])
def list_claims(
    status: Optional[ClaimStatus] = Query(None),
    department: Optional[Department] = Query(None),
    prepared_by_id: Optional[int] = Query(None, description="Filtrar por ID del QE"),
    sla_status: Optional[str] = Query(None, description="OK | WARNING | OVERDUE"),
    search: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    import pytz
    from datetime import timezone as tz

    q = db.query(Claim)

    if status:
        q = q.filter(Claim.status == status)
    if department:
        q = q.filter(Claim.department == department)
    if prepared_by_id:
        q = q.filter(Claim.prepared_by_id == prepared_by_id)
    if search:
        like = f"%{search}%"
        q = q.filter(
            Claim.control_number.ilike(like) | Claim.defect_title.ilike(like)
        )

    claims = q.order_by(Claim.created_at.desc()).offset(offset).limit(limit).all()

    # Apply SLA filter in Python (avoids raw SQL date arithmetic differences between SQLite/PG)
    if sla_status:
        plant_tz = pytz.timezone("America/Monterrey")
        now = datetime.now(tz.utc).astimezone(plant_tz)
        STEP_ORDER_LIST = ["D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8"]

        def _sla(claim: Claim) -> str:
            step_idx = STEP_ORDER_LIST.index(claim.current_8d_step.value)
            due = claim.three_d_due_date if step_idx <= 3 else claim.eight_d_due_date
            if not due:
                return "OK"
            days = (due.astimezone(plant_tz) - now).days
            if days < 0:
                return "OVERDUE"
            if days <= 3:
                return "WARNING"
            return "OK"

        claims = [c for c in claims if _sla(c) == sla_status.upper()]

    return claims


@router.get("/{claim_id}", response_model=ClaimOut)
def get_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    return _get_claim_or_404(claim_id, db)


@router.post("", response_model=ClaimOut, status_code=201)
def create_claim(
    body: ClaimCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    if db.query(Claim).filter(Claim.control_number == body.control_number).first():
        raise HTTPException(status_code=409, detail="Número de control ya existe.")

    data = body.model_dump(exclude={"improvement_actions"})
    data["prepared_by_id"] = current.id

    now_utc = datetime.now(timezone.utc)
    data["three_d_due_date"] = now_utc + timedelta(hours=SLA_3D_HOURS)
    data["eight_d_due_date"] = now_utc + timedelta(days=SLA_8D_DAYS)

    actions = body.improvement_actions
    claim = Claim(**data)

    try:
        db.add(claim)
        db.flush()

        for idx, act in enumerate(actions):
            db.add(ImprovementAction(
                claim_id=claim.id,
                description=act.description,
                responsible_dept=act.responsible_dept,
                due_date=act.due_date,
                sort_order=act.sort_order or idx,
            ))

        db.commit()
        db.refresh(claim)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al guardar el reclamo. Por favor intente de nuevo.")

    return claim


@router.put("/{claim_id}", response_model=ClaimOut)
def update_claim(
    claim_id: int,
    body: ClaimUpdate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    claim = _get_claim_or_404(claim_id, db)

    if (
        current.role not in (UserRole.ADMIN, UserRole.GERENTE, UserRole.SUPERVISOR)
        and claim.prepared_by_id != current.id
    ):
        raise HTTPException(status_code=403, detail="Sin permiso para editar este reclamo.")

    update_data = body.model_dump(exclude_none=True, exclude={"improvement_actions"})

    try:
        for key, val in update_data.items():
            setattr(claim, key, val)

        if body.improvement_actions is not None:
            db.query(ImprovementAction).filter(
                ImprovementAction.claim_id == claim.id
            ).delete()
            for idx, act in enumerate(body.improvement_actions):
                db.add(ImprovementAction(
                    claim_id=claim.id,
                    description=act.description,
                    responsible_dept=act.responsible_dept,
                    due_date=act.due_date,
                    sort_order=act.sort_order or idx,
                ))

        db.commit()
        db.refresh(claim)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al actualizar el reclamo.")

    return claim


@router.delete("/{claim_id}", status_code=204)
def delete_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_min_role(UserRole.SUPERVISOR)),
):
    claim = _get_claim_or_404(claim_id, db)
    image_paths = [img.file_path for img in claim.images]

    try:
        db.delete(claim)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al eliminar el reclamo.")

    for path in image_paths:
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass


# ─── Image Upload ─────────────────────────────────────────────────────────────

@router.post("/{claim_id}/images", status_code=201)
async def upload_image(
    claim_id: int,
    image_type: ImageType = Form(...),
    caption: Optional[str] = Form(None),
    sort_order: int = Form(0),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    claim = _get_claim_or_404(claim_id, db)

    content_type = (file.content_type or "").lower()
    ext = os.path.splitext(file.filename or "")[-1].lower()
    ext_ok  = ext in ALLOWED_EXTENSIONS
    mime_ok = content_type in ALLOWED_MIMETYPES

    if not ext_ok and not mime_ok:
        raise HTTPException(
            status_code=400,
            detail="Extensión no permitida. Use: JPG, PNG, WEBP o GIF.",
        )

    if not ext_ok and mime_ok:
        ext = {
            "image/jpeg": ".jpg", "image/png": ".png",
            "image/webp": ".webp", "image/gif": ".gif",
        }.get(content_type, ".jpg")

    content = await file.read()
    if len(content) > MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"El archivo excede el límite de {settings.MAX_FILE_SIZE_MB} MB.",
        )

    dest_dir = os.path.join(settings.UPLOAD_DIR, str(claim_id))
    os.makedirs(dest_dir, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(dest_dir, unique_name)

    with open(dest_path, "wb") as f:
        f.write(content)

    img = ClaimImage(
        claim_id=claim.id,
        image_type=image_type,
        filename=file.filename or unique_name,
        file_path=dest_path,
        caption=caption,
        sort_order=sort_order,
    )
    try:
        db.add(img)
        db.commit()
        db.refresh(img)
    except Exception:
        db.rollback()
        if os.path.exists(dest_path):
            os.remove(dest_path)
        raise HTTPException(status_code=500, detail="Error al guardar la imagen.")

    return {"id": img.id, "file_path": img.file_path, "image_type": img.image_type}


@router.delete("/{claim_id}/images/{image_id}", status_code=204)
def delete_image(
    claim_id: int,
    image_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    img = db.query(ClaimImage).filter(
        ClaimImage.id == image_id, ClaimImage.claim_id == claim_id
    ).first()
    if not img:
        raise HTTPException(status_code=404, detail="Imagen no encontrada.")

    file_path = img.file_path
    try:
        db.delete(img)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al eliminar la imagen.")

    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            pass


# ─── Dashboard stats endpoint ─────────────────────────────────────────────────

@router.get("/stats/departments", tags=["Dashboard"])
def get_department_stats(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Retorna conteo activo/cerrado por departamento para el bento del dashboard."""
    result = {}
    for dept in Department:
        active = db.query(Claim).filter(
            Claim.department == dept,
            Claim.status.in_([ClaimStatus.ABIERTO, ClaimStatus.EN_PROCESO]),
        ).count()
        closed = db.query(Claim).filter(
            Claim.department == dept,
            Claim.status == ClaimStatus.CERRADO,
        ).count()
        result[dept.value] = {"active": active, "closed": closed}
    return result
