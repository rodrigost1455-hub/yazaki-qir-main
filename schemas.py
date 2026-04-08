"""
schemas.py — Pydantic v2 schemas for Yazaki QIR Generator
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from models import ClaimStatus, Department, ImageType, Step8D, UserRole

YAZAKI_DOMAINS = ("@mx.yazaki.com", "@us.yazaki.com")


# ─── Auth ─────────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=3, max_length=200)
    job_title: Optional[str] = Field(None, max_length=150)
    plant: Optional[str] = Field(None, max_length=100)
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = UserRole.INGENIERO

    @field_validator("email")
    @classmethod
    def must_be_yazaki_email(cls, v: str) -> str:
        if not any(v.lower().endswith(d) for d in YAZAKI_DOMAINS):
            raise ValueError(
                f"Solo se permiten correos corporativos con dominios: {', '.join(YAZAKI_DOMAINS)}."
            )
        return v.lower()

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Z]", v):
            raise ValueError("La contraseña debe contener al menos una letra mayúscula.")
        if not re.search(r"[0-9]", v):
            raise ValueError("La contraseña debe contener al menos un número.")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("La contraseña debe contener al menos un carácter especial.")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole
    full_name: str


class UserOut(BaseModel):
    id: int
    uid: str
    email: str
    full_name: str
    job_title: Optional[str]
    plant: Optional[str]
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Improvement Actions ──────────────────────────────────────────────────────

class ImprovementActionIn(BaseModel):
    description: str = Field(..., min_length=5)
    responsible_dept: Optional[str] = None
    due_date: Optional[datetime] = None
    sort_order: int = 0


class ImprovementActionOut(ImprovementActionIn):
    id: int
    completed: bool

    model_config = {"from_attributes": True}


# ─── Claims ───────────────────────────────────────────────────────────────────

class ClaimCreate(BaseModel):
    control_number: str = Field(..., min_length=3, max_length=80)
    customer_qir_number: Optional[str] = None
    toyota_part_number: Optional[str] = None
    yazaki_part_number: Optional[str] = None
    label_part_number: Optional[str] = None
    product_line: Optional[str] = None
    plant_sequence: Optional[str] = None

    is_official: bool = False
    department: Department = Field(..., description="Departamento responsable: JBD, EMD, SUPPLY, MMD, STAMP")

    defect_title: str = Field(..., min_length=5, max_length=300)
    defect_description: str = Field(..., min_length=10)
    customer_plant: Optional[str] = None
    customer_complaint: Optional[str] = None

    manufacturing_date: Optional[datetime] = None
    defect_detected_date: Optional[datetime] = None

    aoi_log_text: Optional[str] = None
    eol_log_text: Optional[str] = None
    consecutive_number: Optional[str] = None
    aoi_result: Optional[str] = Field(None, pattern="^(OK|NG|)$")
    eol_result: Optional[str] = Field(None, pattern="^(OK|NG|)$")

    defect_recreate_description: Optional[str] = None
    preliminary_conclusion: Optional[str] = None
    root_cause: Optional[str] = None
    corrective_actions: Optional[str] = None
    preventive_actions: Optional[str] = None
    improvement_opportunities: Optional[str] = None
    existing_controls: Optional[str] = None
    cleaning_frequency: Optional[str] = None

    reviewed_by_id: Optional[int] = None
    approved_by_id: Optional[int] = None

    improvement_actions: List[ImprovementActionIn] = []


class ClaimUpdate(ClaimCreate):
    control_number: Optional[str] = None      # type: ignore[assignment]
    defect_title: Optional[str] = None        # type: ignore[assignment]
    defect_description: Optional[str] = None  # type: ignore[assignment]
    department: Optional[Department] = None   # type: ignore[assignment]
    status: Optional[ClaimStatus] = None


class ClaimImageOut(BaseModel):
    id: int
    image_type: ImageType
    filename: str
    file_path: str
    caption: Optional[str]
    sort_order: int
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class ClaimOut(BaseModel):
    id: int
    uid: str
    control_number: str
    customer_qir_number: Optional[str]
    toyota_part_number: Optional[str]
    yazaki_part_number: Optional[str]
    label_part_number: Optional[str]
    product_line: Optional[str]
    plant_sequence: Optional[str]
    is_official: bool
    department: Optional[Department]
    is_supplier_issue: bool = False
    sqe_name: Optional[str] = None
    sqe_email: Optional[str] = None
    defect_title: str
    defect_description: str
    customer_plant: Optional[str]
    customer_complaint: Optional[str]
    manufacturing_date: Optional[datetime]
    defect_detected_date: Optional[datetime]
    aoi_log_text: Optional[str]
    eol_log_text: Optional[str]
    consecutive_number: Optional[str]
    aoi_result: Optional[str]
    eol_result: Optional[str]
    defect_recreate_description: Optional[str]
    preliminary_conclusion: Optional[str]
    root_cause: Optional[str]
    corrective_actions: Optional[str]
    preventive_actions: Optional[str]
    improvement_opportunities: Optional[str]
    existing_controls: Optional[str]
    cleaning_frequency: Optional[str]
    status: ClaimStatus
    created_at: datetime
    updated_at: datetime
    prepared_by: Optional[UserOut]
    reviewed_by: Optional[UserOut]
    approved_by: Optional[UserOut]
    images: List[ClaimImageOut] = []
    improvement_actions: List[ImprovementActionOut] = []

    model_config = {"from_attributes": True}


class ClaimListOut(BaseModel):
    id: int
    uid: str
    control_number: str
    is_official: bool
    department: Optional[Department]
    defect_title: str
    status: ClaimStatus
    current_8d_step: Step8D
    three_d_due_date: Optional[datetime]
    eight_d_due_date: Optional[datetime]
    manufacturing_date: Optional[datetime]
    created_at: datetime
    prepared_by: Optional[UserOut]

    model_config = {"from_attributes": True}
