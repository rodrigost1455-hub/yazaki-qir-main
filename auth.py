"""
auth.py — JWT authentication, password hashing, and RBAC dependency guards.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from models import User, UserRole

# ─── Crypto ───────────────────────────────────────────────────────────────────

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ─── JWT ──────────────────────────────────────────────────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ─── Current User Dependency ──────────────────────────────────────────────────

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = decode_token(token)
    uid: Optional[str] = payload.get("sub")
    if not uid:
        raise HTTPException(status_code=401, detail="Token sin sujeto.")
    user = db.query(User).filter(User.uid == uid, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=401, detail="Usuario no encontrado o inactivo.")
    return user


def get_current_active_user(user: User = Depends(get_current_user)) -> User:
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Cuenta desactivada.")
    return user


# ─── Role Guards (Dependency factories) ──────────────────────────────────────

# Hierarchy: ADMIN > GERENTE > SUPERVISOR > INGENIERO
_ROLE_LEVEL = {
    UserRole.INGENIERO:  1,
    UserRole.SUPERVISOR: 2,
    UserRole.GERENTE:    3,
    UserRole.ADMIN:      4,
}


def require_roles(*roles: UserRole):
    """Return a FastAPI dependency that enforces one of the given roles."""
    def _guard(user: User = Depends(get_current_active_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Se requiere uno de los roles: {[r.value for r in roles]}.",
            )
        return user
    return _guard


def require_min_role(min_role: UserRole):
    """Return a dependency that enforces a minimum role level."""
    def _guard(user: User = Depends(get_current_active_user)) -> User:
        if _ROLE_LEVEL.get(user.role, 0) < _ROLE_LEVEL[min_role]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Se requiere al menos el rol '{min_role.value}'.",
            )
        return user
    return _guard


# Pre-built common guards
require_admin      = require_roles(UserRole.ADMIN)
require_supervisor = require_min_role(UserRole.SUPERVISOR)
require_gerente    = require_min_role(UserRole.GERENTE)
