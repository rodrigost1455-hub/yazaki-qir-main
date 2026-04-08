"""
init_db.py — Creates all tables and seeds the ADMIN account.

Usage:
    python init_db.py
"""
import sys
from datetime import datetime

from sqlalchemy.exc import IntegrityError

from auth import hash_password
from config import settings
from database import SessionLocal, engine
from models import Base, User, UserRole


def create_tables() -> None:
    print("▶  Creando tablas en la base de datos …")
    Base.metadata.create_all(bind=engine)
    print("✔  Tablas creadas (o ya existían).")


def seed_admin() -> None:
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == settings.ADMIN_EMAIL).first()
        if existing:
            print(f"ℹ  El usuario ADMIN '{settings.ADMIN_EMAIL}' ya existe — omitiendo.")
            return

        admin = User(
            email=settings.ADMIN_EMAIL,
            full_name=settings.ADMIN_FULL_NAME,
            job_title="Ingeniero de Calidad",
            plant="Yazaki Componentes de México — Durango",
            hashed_password=hash_password(settings.ADMIN_PASSWORD),
            role=UserRole.ADMIN,
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print(f"✔  ADMIN creado: {settings.ADMIN_EMAIL}")
        print("   ⚠  Cambia la contraseña inmediatamente en producción.")
    except IntegrityError:
        db.rollback()
        print("⚠  Conflicto de integridad — el ADMIN podría ya existir.")
    finally:
        db.close()


SEED_USERS = [
    {
        "email": "luis.alvarez@mx.yazaki.com",
        "full_name": "Luis Alvarez",
        "job_title": "Supervisor de Calidad",
        "plant": "Yazaki Componentes de México — Durango",
        "password": "Yazaki@Sup2025!",
        "role": UserRole.SUPERVISOR,
    },
    {
        "email": "juan.barraza@mx.yazaki.com",
        "full_name": "Juan Barraza",
        "job_title": "Supervisor de Calidad",
        "plant": "Yazaki Componentes de México — Durango",
        "password": "Yazaki@Sup2025!",
        "role": UserRole.SUPERVISOR,
    },
    {
        "email": "horacio.martinez@us.yazaki.com",
        "full_name": "Horacio Martinez",
        "job_title": "Gerente de Calidad",
        "plant": "Yazaki North America",
        "password": "Yazaki@Ger2025!",
        "role": UserRole.GERENTE,
    },
]


def seed_users() -> None:
    db = SessionLocal()
    try:
        for u in SEED_USERS:
            existing = db.query(User).filter(User.email == u["email"]).first()
            if existing:
                print(f"ℹ  '{u['email']}' ya existe — omitiendo.")
                continue
            db.add(User(
                email=u["email"],
                full_name=u["full_name"],
                job_title=u["job_title"],
                plant=u["plant"],
                hashed_password=hash_password(u["password"]),
                role=u["role"],
                is_active=True,
            ))
            db.commit()
            print(f"✔  {u['role'].value} creado: {u['email']}")
            print("   ⚠  Cambia la contraseña inmediatamente en producción.")
    except IntegrityError:
        db.rollback()
        print("⚠  Conflicto de integridad al sembrar usuarios.")
    finally:
        db.close()


if __name__ == "__main__":
    create_tables()
    seed_admin()
    seed_users()
    print("\n✅ Base de datos inicializada correctamente.")
