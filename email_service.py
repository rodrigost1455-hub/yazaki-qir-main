"""
email_service.py — Servicio de envío de correos corporativos Yazaki.
Usa smtplib async-friendly via run_in_executor.
Compatible con Mailtrap (testing) y cualquier SMTP en producción.
"""
from __future__ import annotations

import logging
import smtplib
import asyncio
from concurrent.futures import ThreadPoolExecutor
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from pathlib import Path
from typing import Optional

import pytz
from jinja2 import Environment, FileSystemLoader, select_autoescape

from config import settings

logger = logging.getLogger(__name__)

PLANT_TZ = pytz.timezone("America/Monterrey")

# ─── Jinja2 para templates de email ───────────────────────────────────────────
_email_env = Environment(
    loader=FileSystemLoader(str(Path(__file__).parent / "templates" / "email")),
    autoescape=select_autoescape(["html"]),
)

# Thread pool para operaciones SMTP bloqueantes
_executor = ThreadPoolExecutor(max_workers=3)


# ─── Config SMTP desde .env ───────────────────────────────────────────────────

def _get_smtp_config() -> dict:
    return {
        "host":     settings.MAIL_HOST,
        "port":     settings.MAIL_PORT,
        "username": settings.MAIL_USERNAME,
        "password": settings.MAIL_PASSWORD,
        "use_tls":  settings.MAIL_USE_TLS,
    }


# ─── Función de envío sincrónico (ejecutada en thread pool) ──────────────────

def _send_email_sync(
    to_email: str,
    to_name: str,
    subject: str,
    html_body: str,
) -> bool:
    """Envía un correo vía SMTP. Retorna True si fue exitoso."""
    cfg = _get_smtp_config()
    sender = f"QMS Yazaki Alertas <no-reply@mx.yazaki.com>"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = sender
    msg["To"]      = f"{to_name} <{to_email}>"

    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        if cfg["use_tls"]:
            server = smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=10)
        else:
            server = smtplib.SMTP(cfg["host"], cfg["port"], timeout=10)
            server.starttls()

        server.login(cfg["username"], cfg["password"])
        server.sendmail(sender, [to_email], msg.as_string())
        server.quit()

        logger.info(f"[EMAIL] ✓ Enviado a {to_email} | Asunto: {subject}")
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error(f"[EMAIL] ✗ Error de autenticación SMTP para {to_email}")
        return False
    except smtplib.SMTPConnectError as e:
        logger.error(f"[EMAIL] ✗ No se pudo conectar al servidor SMTP: {e}")
        return False
    except Exception as e:
        logger.error(f"[EMAIL] ✗ Error inesperado enviando a {to_email}: {e}", exc_info=True)
        return False


# ─── Wrapper asíncrono ────────────────────────────────────────────────────────

async def send_email_async(
    to_email: str,
    to_name: str,
    subject: str,
    html_body: str,
) -> bool:
    """Envía un correo de forma asíncrona usando thread pool."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        _executor,
        _send_email_sync,
        to_email,
        to_name,
        subject,
        html_body,
    )


# ─── Renderizar template SLA ──────────────────────────────────────────────────

def render_sla_email(
    engineer_name: str,
    control_number: str,
    customer_plant: str,
    days_remaining: int,
    due_date: datetime,
    current_step: str,
    scope: str,           # "3D" o "8D"
    claim_url: str = "",
) -> str:
    """Renderiza el HTML del correo de alerta SLA."""
    template = _email_env.get_template("sla_reminder.html")

    due_local = due_date.astimezone(PLANT_TZ)
    status = "VENCIDO" if days_remaining < 0 else ("HOY" if days_remaining == 0 else "ACTIVO")

    return template.render(
        engineer_name=engineer_name,
        control_number=control_number,
        customer_plant=customer_plant or "—",
        days_remaining=days_remaining,
        due_date_str=due_local.strftime("%d/%m/%Y %H:%M"),
        current_step=current_step,
        scope=scope,
        status=status,
        claim_url=claim_url,
        abs_days=abs(days_remaining),
    )


# ─── Función principal: escanea DB y envía correos ───────────────────────────

async def send_sla_notifications_async(db) -> dict:
    """
    Escanea todos los claims activos, genera correos de SLA y los envía.
    Retorna un resumen: {"claims_escaneados": N, "correos_enviados": M}
    """
    from models import Claim, ClaimStatus, Step8D, User
    import pytz
    from datetime import timezone

    now_utc   = datetime.now(timezone.utc)
    now_local = datetime.now(PLANT_TZ)

    logger.info(f"[SLA EMAIL] Iniciando escaneo — {now_local.strftime('%Y-%m-%d %H:%M %Z')}")

    active_claims = (
        db.query(Claim)
        .filter(Claim.status.in_([ClaimStatus.ABIERTO, ClaimStatus.EN_PROCESO]))
        .filter(Claim.current_8d_step != Step8D.D8)
        .all()
    )

    claims_escaneados = len(active_claims)
    correos_enviados  = 0
    STEP_ORDER = ['D0','D1','D2','D3','D4','D5','D6','D7','D8']

    for claim in active_claims:
        step_idx = STEP_ORDER.index(claim.current_8d_step.value)

        # Determinar qué SLA aplica
        if step_idx <= 3 and claim.three_d_due_date:
            due      = claim.three_d_due_date
            scope    = "3D"
            days_rem = (due.astimezone(PLANT_TZ) - now_local).days
        elif claim.eight_d_due_date:
            due      = claim.eight_d_due_date
            scope    = "8D"
            days_rem = (due.astimezone(PLANT_TZ) - now_local).days
        else:
            logger.warning(f"[SLA EMAIL] Claim #{claim.control_number} sin fechas SLA — omitiendo.")
            continue

        # Solo notificar si está en zona de alerta (≤3 días o vencido)
        if days_rem > 3:
            logger.info(f"[SLA EMAIL] Claim #{claim.control_number} — {days_rem}d restantes, sin alerta.")
            continue

        # Obtener destinatarios
        recipients = []
        if claim.prepared_by:
            recipients.append(claim.prepared_by)
        if claim.reviewed_by and claim.reviewed_by.id != getattr(claim.prepared_by, 'id', None):
            recipients.append(claim.reviewed_by)

        if not recipients:
            logger.warning(f"[SLA EMAIL] Claim #{claim.control_number} — sin destinatarios, omitiendo.")
            continue

        subject = (
            f"[URGENTE] Claim #{claim.control_number} — SLA {scope} "
            f"{'VENCIDO' if days_rem < 0 else f'vence en {days_rem} día(s)'}"
        )

        for user in recipients:
            html = render_sla_email(
                engineer_name=user.full_name,
                control_number=claim.control_number,
                customer_plant=claim.customer_plant or "—",
                days_remaining=days_rem,
                due_date=due,
                current_step=claim.current_8d_step.value,
                scope=scope,
            )

            logger.info(
                f"[SLA EMAIL] Enviando a {user.email} | "
                f"Claim #{claim.control_number} | {scope} | {days_rem}d restantes"
            )

            ok = await send_email_async(
                to_email=user.email,
                to_name=user.full_name,
                subject=subject,
                html_body=html,
            )

            if ok:
                correos_enviados += 1

        # If it's a supplier issue and SQE is recorded, also notify the SQE
        if getattr(claim, "is_supplier_issue", False) and claim.sqe_email:
            sqe_name = claim.sqe_name or "SQE"
            html_sqe = render_sla_email(
                engineer_name=sqe_name,
                control_number=claim.control_number,
                customer_plant=claim.customer_plant or "—",
                days_remaining=days_rem,
                due_date=due,
                current_step=claim.current_8d_step.value,
                scope=scope,
            )
            subject_sqe = (
                f"[ACCIÓN REQUERIDA - PROVEEDOR] Claim #{claim.control_number} — "
                f"SLA {scope} {'VENCIDO' if days_rem < 0 else f'vence en {days_rem} día(s)'}"
            )
            logger.info(
                f"[SLA EMAIL] Enviando a SQE {claim.sqe_email} | "
                f"Claim #{claim.control_number} (problema de proveedor)"
            )
            ok_sqe = await send_email_async(
                to_email=claim.sqe_email,
                to_name=sqe_name,
                subject=subject_sqe,
                html_body=html_sqe,
            )
            if ok_sqe:
                correos_enviados += 1

    logger.info(
        f"[SLA EMAIL] Completado — "
        f"{claims_escaneados} claims escaneados, "
        f"{correos_enviados} correos enviados."
    )

    return {
        "claims_escaneados": claims_escaneados,
        "correos_enviados":  correos_enviados,
    }
