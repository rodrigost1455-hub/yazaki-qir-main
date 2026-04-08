"""
main.py — Yazaki QIR Generator · FastAPI entry point
Updated: React frontend served from /static/app + full 8D feature set.
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from config import settings
from routers import auth_router, claims_router, pdf_router
from routers.claims_8d_router import router as router_8d
from routers.admin_router import router as router_admin

# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    from database import engine
    from models import Base
    Base.metadata.create_all(bind=engine)

    # ── Auto-migrate: add missing columns to existing tables ─────────────
    from sqlalchemy import text

    _migrations = [
        "ALTER TABLE claims ADD COLUMN is_official BOOLEAN NOT NULL DEFAULT FALSE",
        "ALTER TABLE claims ADD COLUMN department VARCHAR(20)",
        "ALTER TABLE claims ADD COLUMN is_supplier_issue BOOLEAN NOT NULL DEFAULT FALSE",
        "ALTER TABLE claims ADD COLUMN sqe_name VARCHAR(200)",
        "ALTER TABLE claims ADD COLUMN sqe_email VARCHAR(255)",
    ]
    with engine.connect() as conn:
        for stmt in _migrations:
            try:
                conn.execute(text(stmt))
                conn.commit()
            except Exception:
                conn.rollback()
    # ────────────────────────────────────────────────────────────────────

    # Auto-seed ADMIN
    from database import SessionLocal
    from models import User, UserRole
    from auth import hash_password
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.email == settings.ADMIN_EMAIL).first():
            db.add(User(
                email=settings.ADMIN_EMAIL,
                full_name=settings.ADMIN_FULL_NAME,
                job_title="Ingeniero de Calidad",
                plant="Yazaki Componentes de México — Durango",
                hashed_password=hash_password(settings.ADMIN_PASSWORD),
                role=UserRole.ADMIN,
                is_active=True,
            ))
            db.commit()
    finally:
        db.close()

    # Auto-seed default users
    _seed_users = [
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
    db = SessionLocal()
    try:
        for u in _seed_users:
            if not db.query(User).filter(User.email == u["email"]).first():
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
    finally:
        db.close()

    # Iniciar scheduler SLA
    from scheduler import start_scheduler
    start_scheduler()

    yield

    # Shutdown
    from scheduler import stop_scheduler
    stop_scheduler()


# ─── App ──────────────────────────────────────────────────────────────────────

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

app = FastAPI(
    title="Yazaki QIR PDF Generator",
    description="Sistema de gestión 8D de reclamos de calidad para Yazaki Componentes de México.",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

_origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()] if settings.ALLOWED_ORIGINS else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ─── Routers ──────────────────────────────────────────────────────────────────

app.include_router(auth_router.router)
app.include_router(claims_router.router)
app.include_router(pdf_router.router)
app.include_router(router_8d)
app.include_router(router_admin)

# ─── React SPA ────────────────────────────────────────────────────────────────
# The React build outputs to static/app (configured in vite.config.js).
# A catch-all route serves index.html for all non-API, non-static paths so
# client-side routing (react-router-dom) works correctly.

_REACT_INDEX = Path("static/app/index.html")


@app.get("/{full_path:path}", response_class=HTMLResponse, include_in_schema=False)
async def serve_react(full_path: str, request: Request):
    # Serve the React build if it exists; fall back to a redirect hint.
    if _REACT_INDEX.exists():
        return FileResponse(_REACT_INDEX)
    # During development, the React app runs on http://localhost:5173
    return HTMLResponse("""
    <html><body style="font-family:monospace;padding:2rem">
    <h2>Backend activo ✅</h2>
    <p>El frontend React aún no está compilado.</p>
    <p>Abre otra terminal y ejecuta:</p>
    <pre>cd frontend && npm install && npm run dev</pre>
    <p>Luego accede a: <a href="http://localhost:5173">http://localhost:5173</a></p>
    <hr>
    <p>API Docs: <a href="/api/docs">/api/docs</a></p>
    </body></html>
    """)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.APP_HOST, port=settings.APP_PORT, reload=settings.DEBUG)
