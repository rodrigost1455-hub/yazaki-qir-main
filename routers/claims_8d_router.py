"""
routers/claims_8d_router.py — Endpoints para la máquina de estados 8D,
motor de extensiones y consulta de notificaciones.
"""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import pytz
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from auth import get_current_active_user, require_min_role
from config import settings
from database import get_db
from models import (
    Claim, ClaimExtension, ClaimImage, ClaimStatus,
    ImageType, ImprovementAction, Notification, NotificationType,
    Step8D, STEP_ORDER, User, UserRole,
)

router = APIRouter(prefix="/api/8d", tags=["8D State Machine"])

PLANT_TZ = pytz.timezone("America/Monterrey")
MAX_EXTENSIONS = 2


# ─── Schemas inline ───────────────────────────────────────────────────────────

class StepAdvancePayload(BaseModel):
    """Payload para avanzar al siguiente paso 8D."""
    # D1
    d1_team_members: Optional[str] = None
    d1_team_leader:  Optional[str] = None
    # D2 — uses defect_description from the base claim
    # D3
    d3_containment_actions: Optional[str] = None
    d3_containment_date:    Optional[datetime] = None
    # D4
    root_cause:         Optional[str] = None
    d4_ishikawa:        Optional[str] = None
    d4_five_why:        Optional[str] = None
    is_supplier_issue:  bool = False
    sqe_name:           Optional[str] = None
    sqe_email:          Optional[str] = None
    # D5
    corrective_actions: Optional[str] = None
    # D6
    d6_implementation:     Optional[str] = None
    d6_validation_results: Optional[str] = None
    # D7
    preventive_actions:  Optional[str] = None
    d7_systemic_actions: Optional[str] = None
    # D8
    d8_lessons_learned:   Optional[str] = None
    d8_team_recognition:  Optional[str] = None


class ExtensionPayload(BaseModel):
    proposed_date: datetime = Field(..., description="Nueva fecha límite propuesta")
    reason: str = Field(..., min_length=10, description="Justificación de la extensión")


class ExtensionOut(BaseModel):
    id: int
    claim_id: int
    extension_number: int
    previous_due_date: datetime
    new_due_date: datetime
    reason: str
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationOut(BaseModel):
    id: int
    claim_id: Optional[int]
    notification_type: NotificationType
    message: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class Claim8DStatus(BaseModel):
    id: int
    control_number: str
    current_8d_step: Step8D
    status: ClaimStatus
    three_d_due_date: Optional[datetime]
    eight_d_due_date: Optional[datetime]
    extension_count: int
    extensions_remaining: int
    days_to_3d: Optional[int]
    days_to_8d: Optional[int]
    sla_3d_status: str   # "OK" | "WARNING" | "OVERDUE"
    sla_8d_status: str

    model_config = {"from_attributes": True}


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _get_claim_or_404(claim_id: int, db: Session) -> Claim:
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Reclamo no encontrado.")
    return claim


def _sla_status(due: Optional[datetime], now: datetime) -> tuple[Optional[int], str]:
    if not due:
        return None, "N/A"
    days = (due.astimezone(PLANT_TZ) - now.astimezone(PLANT_TZ)).days
    if days < 0:
        return days, "OVERDUE"
    if days <= 3:
        return days, "WARNING"
    return days, "OK"


def _required_fields_for_step(step: Step8D, payload: StepAdvancePayload) -> None:
    """Validates that the payload has the minimum required fields for the given step."""
    reqs: dict = {
        Step8D.D3: [("d3_containment_actions", payload.d3_containment_actions)],
        Step8D.D4: [("root_cause", payload.root_cause)],
        Step8D.D5: [("corrective_actions", payload.corrective_actions)],
        Step8D.D6: [("d6_implementation",     payload.d6_implementation),
                    ("d6_validation_results", payload.d6_validation_results)],
        Step8D.D7: [("preventive_actions", payload.preventive_actions)],
        Step8D.D8: [("d8_lessons_learned", payload.d8_lessons_learned)],
    }

    # Extra validation: if supplier issue, SQE fields are required
    if step == Step8D.D4 and payload.is_supplier_issue:
        reqs[Step8D.D4] += [
            ("sqe_name",  payload.sqe_name),
            ("sqe_email", payload.sqe_email),
        ]

    missing = [f for f, v in reqs.get(step, []) if not v]
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"Campos requeridos para {step.value}: {missing}",
        )


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/{claim_id}/status", response_model=Claim8DStatus)
def get_8d_status(
    claim_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Retorna el estado completo del SLA y la máquina 8D para un claim."""
    claim = _get_claim_or_404(claim_id, db)
    now = datetime.now(timezone.utc)
    days_3d, status_3d = _sla_status(claim.three_d_due_date, now)
    days_8d, status_8d = _sla_status(claim.eight_d_due_date, now)

    return Claim8DStatus(
        id=claim.id,
        control_number=claim.control_number,
        current_8d_step=claim.current_8d_step,
        status=claim.status,
        three_d_due_date=claim.three_d_due_date,
        eight_d_due_date=claim.eight_d_due_date,
        extension_count=claim.extension_count,
        extensions_remaining=MAX_EXTENSIONS - claim.extension_count,
        days_to_3d=days_3d,
        days_to_8d=days_8d,
        sla_3d_status=status_3d,
        sla_8d_status=status_8d,
    )


@router.post("/{claim_id}/advance")
def advance_8d_step(
    claim_id: int,
    payload: StepAdvancePayload,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """
    Avanza el claim al siguiente paso 8D.
    Valida que los campos del paso actual estén completos antes de avanzar.
    """
    claim = _get_claim_or_404(claim_id, db)

    if claim.status == ClaimStatus.CERRADO:
        raise HTTPException(status_code=400, detail="El reclamo ya está cerrado.")

    current_step = claim.current_8d_step
    step_values = list(Step8D)
    current_idx = STEP_ORDER[current_step]

    if current_idx >= len(step_values) - 1:
        raise HTTPException(status_code=400, detail="El reclamo ya está en el paso final D8.")

    # Validar campos requeridos del paso actual antes de avanzar
    _required_fields_for_step(current_step, payload)

    now = datetime.now(timezone.utc)

    # Guardar datos del paso actual
    if current_step == Step8D.D0:
        pass  # D0 solo confirma apertura

    elif current_step == Step8D.D1:
        claim.d1_team_members = payload.d1_team_members
        claim.d1_team_leader  = payload.d1_team_leader
        claim.d1_completed_at = now

    elif current_step == Step8D.D2:
        claim.d2_completed_at = now

    elif current_step == Step8D.D3:
        claim.d3_containment_actions = payload.d3_containment_actions
        claim.d3_containment_date    = payload.d3_containment_date or now
        claim.d3_completed_at        = now

    elif current_step == Step8D.D4:
        claim.root_cause         = payload.root_cause
        claim.d4_ishikawa        = payload.d4_ishikawa
        claim.d4_five_why        = payload.d4_five_why
        claim.is_supplier_issue  = payload.is_supplier_issue
        if payload.is_supplier_issue:
            claim.sqe_name  = payload.sqe_name
            claim.sqe_email = payload.sqe_email
        claim.d4_completed_at = now

    elif current_step == Step8D.D5:
        claim.corrective_actions = payload.corrective_actions
        claim.d5_completed_at    = now

    elif current_step == Step8D.D6:
        claim.d6_implementation     = payload.d6_implementation
        claim.d6_validation_results = payload.d6_validation_results
        claim.d6_completed_at       = now

    elif current_step == Step8D.D7:
        claim.preventive_actions  = payload.preventive_actions
        claim.d7_systemic_actions = payload.d7_systemic_actions
        claim.d7_completed_at     = now

    elif current_step == Step8D.D8:
        claim.d8_lessons_learned  = payload.d8_lessons_learned
        claim.d8_team_recognition = payload.d8_team_recognition
        claim.d8_completed_at     = now

    # Advance to next step
    next_step = step_values[current_idx + 1]
    claim.current_8d_step = next_step

    if next_step == Step8D.D8:
        claim.status = ClaimStatus.CERRADO
    elif claim.status == ClaimStatus.ABIERTO:
        claim.status = ClaimStatus.EN_PROCESO

    try:
        db.commit()
        db.refresh(claim)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al guardar el paso 8D.")

    return {
        "message": f"Claim avanzado a {next_step.value} exitosamente.",
        "current_8d_step": next_step,
        "status": claim.status,
    }


@router.post("/{claim_id}/extension", response_model=ExtensionOut)
def request_extension(
    claim_id: int,
    payload: ExtensionPayload,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """
    Solicita una extensión de la fecha límite 8D.
    Máximo 2 extensiones por claim.
    """
    claim = _get_claim_or_404(claim_id, db)

    if claim.extension_count >= MAX_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Se alcanzó el máximo de {MAX_EXTENSIONS} extensiones para este reclamo.",
        )

    if claim.status == ClaimStatus.CERRADO:
        raise HTTPException(status_code=400, detail="No se pueden extender claims cerrados.")

    if payload.proposed_date <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="La fecha propuesta debe ser en el futuro.")

    # Registrar historial
    ext = ClaimExtension(
        claim_id=claim.id,
        extension_number=claim.extension_count + 1,
        previous_due_date=claim.eight_d_due_date or datetime.now(timezone.utc),
        new_due_date=payload.proposed_date,
        reason=payload.reason,
        requested_by_id=current.id,
    )
    db.add(ext)

    # Actualizar fechas
    claim.eight_d_due_date = payload.proposed_date
    claim.extension_count += 1

    # Notificar al aprobador si existe
    if claim.approved_by_id:
        db.add(Notification(
            user_id=claim.approved_by_id,
            claim_id=claim.id,
            notification_type=NotificationType.EXTENSION_GRANTED,
            message=(
                f"📅 Extensión #{claim.extension_count} concedida al Claim "
                f"#{claim.control_number}. Nueva fecha límite: "
                f"{payload.proposed_date.strftime('%d/%m/%Y')}. "
                f"Razón: {payload.reason[:80]}"
            ),
            is_read=False,
        ))

    try:
        db.commit()
        db.refresh(ext)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al registrar la extensión.")

    return ext


@router.get("/{claim_id}/extensions", response_model=List[ExtensionOut])
def get_extensions(
    claim_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Lista el historial de extensiones de un claim."""
    _get_claim_or_404(claim_id, db)
    return (
        db.query(ClaimExtension)
        .filter(ClaimExtension.claim_id == claim_id)
        .order_by(ClaimExtension.extension_number)
        .all()
    )


# ─── Notificaciones ───────────────────────────────────────────────────────────

@router.get("/notifications/me", response_model=List[NotificationOut])
def get_my_notifications(
    unread_only: bool = Query(False),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Retorna las notificaciones del usuario autenticado."""
    q = db.query(Notification).filter(Notification.user_id == current.id)
    if unread_only:
        q = q.filter(Notification.is_read == False)
    return q.order_by(Notification.created_at.desc()).limit(50).all()


@router.patch("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Marca una notificación como leída."""
    notif = db.query(Notification).filter(
        Notification.id == notif_id,
        Notification.user_id == current.id,
    ).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notificación no encontrada.")
    try:
        notif.is_read = True
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al marcar notificación.")
    return {"ok": True}


@router.patch("/notifications/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Marks all user notifications as read."""
    try:
        db.query(Notification).filter(
            Notification.user_id == current.id,
            Notification.is_read == False,
        ).update({"is_read": True})
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al actualizar notificaciones.")
    return {"ok": True}
