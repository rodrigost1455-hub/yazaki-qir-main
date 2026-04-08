"""
routers/admin_router.py — Endpoints exclusivos para ADMIN.
Incluye el trigger manual de notificaciones SLA para pruebas.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth import require_admin
from database import get_db
from models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.post("/trigger-notifications")
async def trigger_sla_notifications(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """
    Ejecuta de inmediato el job de notificaciones SLA.
    Útil para probar que el envío de correos funciona sin esperar al cron.
    Solo accesible para usuarios con rol ADMIN.
    
    Retorna un resumen de lo ejecutado.
    """
    from email_service import send_sla_notifications_async

    logger.info("[ADMIN TRIGGER] Ejecución manual del job SLA iniciada.")

    try:
        result = await send_sla_notifications_async(db)
        result["triggered_at"] = datetime.now(timezone.utc).isoformat()
        result["triggered_by"] = "manual"

        logger.info(
            f"[ADMIN TRIGGER] Completado — "
            f"{result['claims_escaneados']} claims, "
            f"{result['correos_enviados']} correos."
        )
        return result

    except Exception as e:
        logger.error(f"[ADMIN TRIGGER] Error durante ejecución: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error durante la ejecución del job: {str(e)}",
        )


@router.get("/sla-summary")
def get_sla_summary(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """
    Resumen rápido del estado SLA de todos los claims activos.
    Útil para revisar en Railway antes de triggear notificaciones.
    """
    import pytz
    from models import Claim, ClaimStatus, Step8D

    PLANT_TZ  = pytz.timezone("America/Monterrey")
    now_local = datetime.now(PLANT_TZ)
    STEP_ORDER = ['D0','D1','D2','D3','D4','D5','D6','D7','D8']

    active = (
        db.query(Claim)
        .filter(Claim.status.in_([ClaimStatus.ABIERTO, ClaimStatus.EN_PROCESO]))
        .filter(Claim.current_8d_step != Step8D.D8)
        .all()
    )

    summary = []
    for c in active:
        step_idx = STEP_ORDER.index(c.current_8d_step.value)

        if step_idx <= 3 and c.three_d_due_date:
            due   = c.three_d_due_date.astimezone(PLANT_TZ)
            scope = "3D"
        elif c.eight_d_due_date:
            due   = c.eight_d_due_date.astimezone(PLANT_TZ)
            scope = "8D"
        else:
            due   = None
            scope = "N/A"

        days = (due - now_local).days if due else None
        status = "OVERDUE" if days is not None and days < 0 \
            else "WARNING" if days is not None and days <= 3 \
            else "OK"

        summary.append({
            "control_number":  c.control_number,
            "current_step":    c.current_8d_step.value,
            "sla_scope":       scope,
            "days_remaining":  days,
            "sla_status":      status,
            "due_date":        due.isoformat() if due else None,
            "prepared_by":     c.prepared_by.email if c.prepared_by else None,
        })

    return {
        "total_activos":    len(active),
        "en_alerta":        sum(1 for s in summary if s["sla_status"] == "WARNING"),
        "vencidos":         sum(1 for s in summary if s["sla_status"] == "OVERDUE"),
        "ok":               sum(1 for s in summary if s["sla_status"] == "OK"),
        "timestamp_local":  now_local.isoformat(),
        "claims":           summary,
    }
