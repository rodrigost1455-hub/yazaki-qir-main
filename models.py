"""
models.py — SQLAlchemy ORM models for Yazaki QIR Generator
Updated: 8D State Machine + SLA Engine + Extensions + Notifications
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import (
    Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, func,
)

# Re-export for convenience (imported by routers)
__all__ = [
    "Base", "User", "Claim", "ClaimImage", "ClaimExtension",
    "ImprovementAction", "Notification",
    "UserRole", "Step8D", "STEP_ORDER", "ClaimStatus",
    "ImageType", "NotificationType", "Department",
]
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# ─── Enums ────────────────────────────────────────────────────────────────────

class UserRole(str, enum.Enum):
    ADMIN      = "ADMIN"
    GERENTE    = "GERENTE"
    SUPERVISOR = "SUPERVISOR"
    INGENIERO  = "INGENIERO"


class Step8D(str, enum.Enum):
    D0 = "D0"   # Preparación / Registro inicial
    D1 = "D1"   # Equipo de trabajo
    D2 = "D2"   # Descripción del problema
    D3 = "D3"   # Acciones de contención
    D4 = "D4"   # Análisis de causa raíz
    D5 = "D5"   # Acciones correctivas permanentes
    D6 = "D6"   # Implementación y validación
    D7 = "D7"   # Prevención de recurrencia
    D8 = "D8"   # Reconocimiento del equipo / Cierre


# Orden numérico para validar transiciones
STEP_ORDER = {s: i for i, s in enumerate(Step8D)}


class ClaimStatus(str, enum.Enum):
    ABIERTO    = "ABIERTO"
    EN_PROCESO = "EN_PROCESO"
    CERRADO    = "CERRADO"
    CANCELADO  = "CANCELADO"


class ImageType(str, enum.Enum):
    DEFECTO    = "DEFECTO"
    AOI_LOG    = "AOI_LOG"
    EOL_LOG    = "EOL_LOG"
    RECREACION = "RECREACION"
    PROCESO    = "PROCESO"
    INSPECCION = "INSPECCION"
    OTRO       = "OTRO"


class Department(str, enum.Enum):
    JBD    = "JBD"
    EMD    = "EMD"
    SUPPLY = "SUPPLY"
    MMD    = "MMD"
    STAMP  = "STAMP"


class NotificationType(str, enum.Enum):
    SLA_3D_WARNING  = "SLA_3D_WARNING"
    SLA_8D_WARNING  = "SLA_8D_WARNING"
    SLA_3D_OVERDUE  = "SLA_3D_OVERDUE"
    SLA_8D_OVERDUE  = "SLA_8D_OVERDUE"
    EXTENSION_GRANTED = "EXTENSION_GRANTED"


# ─── Base ─────────────────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    pass


# ─── Models ───────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    uid: Mapped[str] = mapped_column(String(36), unique=True, default=lambda: str(uuid.uuid4()), index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    job_title: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    plant: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.INGENIERO, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    claims_prepared: Mapped[List["Claim"]] = relationship("Claim", foreign_keys="Claim.prepared_by_id", back_populates="prepared_by")
    claims_reviewed: Mapped[List["Claim"]] = relationship("Claim", foreign_keys="Claim.reviewed_by_id", back_populates="reviewed_by")
    claims_approved: Mapped[List["Claim"]] = relationship("Claim", foreign_keys="Claim.approved_by_id", back_populates="approved_by")
    notifications: Mapped[List["Notification"]] = relationship("Notification", back_populates="user")

    def __repr__(self) -> str:
        return f"<User {self.email} [{self.role}]>"


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    uid: Mapped[str] = mapped_column(String(36), unique=True, default=lambda: str(uuid.uuid4()), index=True)

    # ── Identificación ──────────────────────────────────────────────────────
    control_number: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    customer_qir_number: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    toyota_part_number: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    yazaki_part_number: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    label_part_number: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    product_line: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    plant_sequence: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # ── Tipo de Queja ──────────────────────────────────────────────────────
    is_official: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ── Departamento (required) ──────────────────────────────────────────────
    department: Mapped[Optional[Department]] = mapped_column(
        Enum(Department), nullable=True
    )

    # ── Supplier Issue (D4) ─────────────────────────────────────────────────
    is_supplier_issue: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sqe_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    sqe_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # ── Descripción del Problema ────────────────────────────────────────────
    defect_title: Mapped[str] = mapped_column(String(300), nullable=False)
    defect_description: Mapped[str] = mapped_column(Text, nullable=False)
    customer_plant: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    customer_complaint: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ── Fechas ──────────────────────────────────────────────────────────────
    manufacturing_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    defect_detected_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # ── SLA Dates (auto-calculadas al crear el claim) ───────────────────────
    three_d_due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    eight_d_due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # ── Sistema de Extensiones ──────────────────────────────────────────────
    extension_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # ── 8D State Machine ────────────────────────────────────────────────────
    current_8d_step: Mapped[Step8D] = mapped_column(Enum(Step8D), default=Step8D.D0, nullable=False)

    # ── Campos por paso 8D ──────────────────────────────────────────────────
    # D1 - Equipo de trabajo
    d1_team_members: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d1_team_leader: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    d1_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # D2 - Descripción del problema (ya existe como defect_description)
    d2_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # D3 - Acciones de contención
    d3_containment_actions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d3_containment_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    d3_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # D4 - Causa raíz
    root_cause: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d4_ishikawa: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d4_five_why: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d4_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # D5 - Acciones correctivas
    corrective_actions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d5_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # D6 - Implementación y validación
    d6_implementation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d6_validation_results: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d6_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # D7 - Prevención de recurrencia
    preventive_actions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d7_systemic_actions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d7_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # D8 - Cierre
    d8_lessons_learned: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d8_team_recognition: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    d8_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # ── Campos legacy (compatibilidad) ─────────────────────────────────────
    aoi_log_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    eol_log_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    consecutive_number: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    aoi_result: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    eol_result: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    defect_recreate_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    preliminary_conclusion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    existing_controls: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    preventive_actions_legacy: Mapped[Optional[str]] = mapped_column("preventive_actions_old", Text, nullable=True)
    improvement_opportunities: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cleaning_frequency: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ── Status & Workflow ───────────────────────────────────────────────────
    status: Mapped[ClaimStatus] = mapped_column(Enum(ClaimStatus), default=ClaimStatus.ABIERTO, nullable=False)

    # ── Firmantes ────────────────────────────────────────────────────────────
    prepared_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    approved_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)

    # ── Timestamps ──────────────────────────────────────────────────────────
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    prepared_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[prepared_by_id], back_populates="claims_prepared")
    reviewed_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by_id], back_populates="claims_reviewed")
    approved_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[approved_by_id], back_populates="claims_approved")
    images: Mapped[List["ClaimImage"]] = relationship("ClaimImage", back_populates="claim", cascade="all, delete-orphan")
    improvement_actions: Mapped[List["ImprovementAction"]] = relationship("ImprovementAction", back_populates="claim", cascade="all, delete-orphan")
    extensions: Mapped[List["ClaimExtension"]] = relationship("ClaimExtension", back_populates="claim", cascade="all, delete-orphan")
    notifications: Mapped[List["Notification"]] = relationship("Notification", back_populates="claim")

    def __repr__(self) -> str:
        return f"<Claim {self.control_number} [{self.current_8d_step}]>"


class ClaimExtension(Base):
    """Historial de extensiones de fecha límite 8D."""
    __tablename__ = "claim_extensions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    claim_id: Mapped[int] = mapped_column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    extension_number: Mapped[int] = mapped_column(Integer, nullable=False)  # 1 o 2
    previous_due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    new_due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    requested_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    claim: Mapped["Claim"] = relationship("Claim", back_populates="extensions")

    def __repr__(self) -> str:
        return f"<Extension #{self.extension_number} for claim {self.claim_id}>"


class ClaimImage(Base):
    __tablename__ = "claim_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    claim_id: Mapped[int] = mapped_column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    image_type: Mapped[ImageType] = mapped_column(Enum(ImageType), default=ImageType.DEFECTO, nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    caption: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    claim: Mapped["Claim"] = relationship("Claim", back_populates="images")


class ImprovementAction(Base):
    __tablename__ = "improvement_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    claim_id: Mapped[int] = mapped_column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    responsible_dept: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    claim: Mapped["Claim"] = relationship("Claim", back_populates="improvement_actions")


class Notification(Base):
    """Notificaciones generadas por el motor de SLA."""
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    claim_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("claims.id"), nullable=True)
    notification_type: Mapped[NotificationType] = mapped_column(Enum(NotificationType), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship("User", back_populates="notifications")
    claim: Mapped[Optional["Claim"]] = relationship("Claim", back_populates="notifications")

    def __repr__(self) -> str:
        return f"<Notification [{self.notification_type}] for user {self.user_id}>"
