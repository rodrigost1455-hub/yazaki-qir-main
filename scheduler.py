"""
scheduler.py — APScheduler configurado para zona horaria America/Monterrey.
Ejecuta el job de SLA diariamente a las 08:00 AM hora local de planta.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Claim, ClaimStatus, Notification, NotificationType, Step8D, User

logger = logging.getLogger(__name__)

# Zona horaria de la planta — América/Monterrey (CST/CDT)
PLANT_TZ = pytz.timezone("America/Monterrey")

# Scheduler global (iniciado en el lifespan de FastAPI)
scheduler = AsyncIOScheduler(timezone=PLANT_TZ)


# ─── Job principal ────────────────────────────────────────────────────────────

def run_sla_notifications() -> None:
    """
    Job diario: revisa todos los claims abiertos y genera notificaciones
    de SLA según los días restantes. Se ejecuta a las 08:00 AM hora Monterrey.
    """
    db: Session = SessionLocal()
    try:
        now_local = datetime.now(PLANT_TZ)
        logger.info(f"[SLA Job] Iniciando — {now_local.strftime('%Y-%m-%d %H:%M %Z')}")

        # Claims activos (cualquier paso excepto D8 cerrado)
        active_claims = (
            db.query(Claim)
            .filter(Claim.status.in_([ClaimStatus.ABIERTO, ClaimStatus.EN_PROCESO]))
            .filter(Claim.current_8d_step != Step8D.D8)
            .all()
        )

        notifications_created = 0

        for claim in active_claims:
            # ── Verificar 3D due date ─────────────────────────────────────
            if claim.three_d_due_date and claim.current_8d_step in (Step8D.D0, Step8D.D1, Step8D.D2):
                due = claim.three_d_due_date.astimezone(PLANT_TZ)
                days_remaining = (due - now_local).days
                _notify_if_needed(
                    db=db,
                    claim=claim,
                    days_remaining=days_remaining,
                    scope="3D",
                    now_local=now_local,
                )
                notifications_created += _notify_if_needed(
                    db=db, claim=claim, days_remaining=days_remaining,
                    scope="3D", now_local=now_local,
                )

            # ── Verificar 8D due date ─────────────────────────────────────
            if claim.eight_d_due_date:
                due = claim.eight_d_due_date.astimezone(PLANT_TZ)
                days_remaining = (due - now_local).days
                notifications_created += _notify_if_needed(
                    db=db, claim=claim, days_remaining=days_remaining,
                    scope="8D", now_local=now_local,
                )

        db.commit()
        logger.info(f"[SLA Job] Completado — {notifications_created} notificaciones creadas.")

    except Exception as e:
        logger.error(f"[SLA Job] Error: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()


def _notify_if_needed(
    db: Session,
    claim: Claim,
    days_remaining: int,
    scope: str,
    now_local: datetime,
) -> int:
    """
    Crea notificación si el claim está en zona de alerta.
    Retorna 1 si se creó una notificación, 0 si no.
    """
    if scope == "3D":
        warning_type  = NotificationType.SLA_3D_WARNING
        overdue_type  = NotificationType.SLA_3D_OVERDUE
    else:
        warning_type  = NotificationType.SLA_8D_WARNING
        overdue_type  = NotificationType.SLA_8D_OVERDUE

    # Umbrales de alerta: 3 días o menos → warning; negativo → overdue
    if days_remaining > 3:
        return 0

    notif_type = overdue_type if days_remaining < 0 else warning_type

    if days_remaining < 0:
        msg = (
            f"⚠️ VENCIDO: El Claim #{claim.control_number} ({scope}) "
            f"venció hace {abs(days_remaining)} día(s). Paso actual: {claim.current_8d_step}."
        )
    elif days_remaining == 0:
        msg = (
            f"🔴 URGENTE: El Claim #{claim.control_number} ({scope}) "
            f"vence HOY. Paso actual: {claim.current_8d_step}."
        )
    else:
        msg = (
            f"🟡 Recordatorio: El Claim #{claim.control_number} ({scope}) "
            f"vence en {days_remaining} día(s). Paso actual: {claim.current_8d_step}."
        )

    # Evitar duplicados del mismo día para el mismo claim + tipo
    today_start = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
    already_exists = (
        db.query(Notification)
        .filter(
            Notification.claim_id == claim.id,
            Notification.notification_type == notif_type,
            Notification.created_at >= today_start,
        )
        .first()
    )
    if already_exists:
        return 0

    # Notificar al responsable (prepared_by) y al supervisor si existe
    targets = []
    if claim.prepared_by_id:
        targets.append(claim.prepared_by_id)
    if claim.reviewed_by_id and claim.reviewed_by_id not in targets:
        targets.append(claim.reviewed_by_id)

    for user_id in targets:
        db.add(Notification(
            user_id=user_id,
            claim_id=claim.id,
            notification_type=notif_type,
            message=msg,
            is_read=False,
        ))

    return 1 if targets else 0


# ─── Inicialización ───────────────────────────────────────────────────────────

def start_scheduler() -> None:
    """Registra los jobs y arranca el scheduler. Llamar desde el lifespan de FastAPI."""
    scheduler.add_job(
        run_sla_notifications,
        trigger=CronTrigger(hour=8, minute=0, timezone=PLANT_TZ),
        id="sla_daily_check",
        name="SLA Daily Notifications — Planta Yazaki Durango",
        replace_existing=True,
        misfire_grace_time=3600,  # Si el servidor estaba caído, ejecutar hasta 1h después
    )
    scheduler.start()
    logger.info("[Scheduler] APScheduler iniciado — Job SLA: 08:00 AM América/Monterrey")


def stop_scheduler() -> None:
    """Para el scheduler limpiamente."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("[Scheduler] APScheduler detenido.")
