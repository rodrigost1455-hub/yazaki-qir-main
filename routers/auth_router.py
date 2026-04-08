"""
routers/auth_router.py — Register, login, and user-management endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from auth import (
    create_access_token,
    get_current_active_user,
    hash_password,
    require_admin,
    require_min_role,
    verify_password,
)
from database import get_db
from models import User, UserRole
from schemas import TokenResponse, UserLogin, UserOut, UserRegister


class PasswordChange(BaseModel):
    """Payload for the current user to change their own password."""
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class AdminPasswordReset(BaseModel):
    """Payload for ADMIN/SUPERVISOR to reset another user's password."""
    new_password: str = Field(..., min_length=8, max_length=128)

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(
    body: UserRegister,
    db: Session = Depends(get_db),
    _current: User = Depends(require_min_role(UserRole.SUPERVISOR)),
):
    """
    Registrar un nuevo usuario Yazaki.
    - Solo SUPERVISOR, GERENTE o ADMIN pueden registrar cuentas.
    - El correo DEBE terminar en @mx.yazaki.com (validado en el schema).
    - No se pueden crear cuentas ADMIN desde este endpoint (solo desde init_db).
    """
    if body.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="No se puede crear una cuenta ADMIN por este endpoint.",
        )
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Correo ya registrado.")

    user = User(
        email=body.email,
        full_name=body.full_name,
        job_title=body.job_title,
        plant=body.plant,
        hashed_password=hash_password(body.password),
        role=body.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/token", response_model=TokenResponse)
def login_for_token(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """OAuth2 password flow — used by Swagger UI and direct API clients."""
    user = db.query(User).filter(User.email == form.username.lower()).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Cuenta desactivada.")

    token = create_access_token({"sub": user.uid, "role": user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        full_name=user.full_name,
    )


@router.post("/login", response_model=TokenResponse)
def login_json(body: UserLogin, db: Session = Depends(get_db)):
    """JSON login endpoint — used by the web frontend."""
    user = db.query(User).filter(User.email == body.email.lower()).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Cuenta desactivada.")

    token = create_access_token({"sub": user.uid, "role": user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        full_name=user.full_name,
    )


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_active_user)):
    return current_user


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_min_role(UserRole.SUPERVISOR)),
):
    return db.query(User).order_by(User.full_name).all()


@router.patch("/users/{user_id}/deactivate", response_model=UserOut)
def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    if user.id == current.id:
        raise HTTPException(status_code=400, detail="No puedes desactivar tu propia cuenta.")
    user.is_active = False
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}/activate", response_model=UserOut)
def activate_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    user.is_active = True
    db.commit()
    db.refresh(user)
    return user


@router.patch("/me/password")
def change_my_password(
    body: PasswordChange,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Allows the authenticated user to change their own password."""
    if not verify_password(body.current_password, current.hashed_password):
        raise HTTPException(status_code=400, detail="La contraseña actual es incorrecta.")
    current.hashed_password = hash_password(body.new_password)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al actualizar la contraseña.")
    return {"ok": True, "message": "Contraseña actualizada correctamente."}


@router.patch("/users/{user_id}/password")
def reset_user_password(
    user_id: int,
    body: AdminPasswordReset,
    db: Session = Depends(get_db),
    current: User = Depends(require_min_role(UserRole.SUPERVISOR)),
):
    """SUPERVISOR+ can reset any user's password (except ADMIN unless caller is ADMIN)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    # Only ADMIN can reset another ADMIN's password
    if user.role == UserRole.ADMIN and current.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Solo un ADMIN puede cambiar la contraseña de otro ADMIN.")
    user.hashed_password = hash_password(body.new_password)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Error al actualizar la contraseña.")
    return {"ok": True, "message": f"Contraseña de {user.full_name} actualizada correctamente."}
