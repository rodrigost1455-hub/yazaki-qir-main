# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

Yazaki QIR PDF Generator — a FastAPI web app for managing quality incident reports (QIRs) using the 8D methodology. Built for Yazaki Componentes de México (Durango plant). Features: RBAC, 8D state machine, SLA tracking with email alerts, PDF generation, and image evidence management.

## Commands

```bash
# First-time setup: copy env and install deps
cp .env.example .env   # then edit .env with SECRET_KEY and SMTP credentials
pip install -r requirements.txt

# Run the app locally
python init_db.py && uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Initialize/seed database only
python init_db.py

# Docker build and run
docker build -t yazaki-qir . && docker run -p 8000:8000 yazaki-qir
```

There are no tests or linting configured in this project.

Interactive API docs: `http://localhost:8000/api/docs` (Swagger) · `http://localhost:8000/api/redoc`

## Architecture

**Stack:** FastAPI + SQLAlchemy ORM (SQLite dev / PostgreSQL prod) + Jinja2 templates + xhtml2pdf + vanilla JS frontend.

### Key Files

- `main.py` — App entry point. Lifespan handles: table creation, auto-migration of missing columns (ALTER TABLE), user seeding (ADMIN + SUPERVISOR), APScheduler startup.
- `models.py` — 6 ORM models: `User`, `Claim`, `ClaimImage`, `ClaimExtension`, `ImprovementAction`, `Notification`. Key enums: `UserRole`, `ClaimStatus`, `ImageType`, `NotificationType`.
- `auth.py` — JWT (HS256, 480-minute expiry) + bcrypt. Role hierarchy: INGENIERO(1) < SUPERVISOR(2) < GERENTE(3) < ADMIN(4). Dependency guards: `get_current_user`, `require_min_role()`, `require_roles()`.
- `schemas.py` — Pydantic v2 validation. Email must end in `@mx.yazaki.com`. Password: 8+ chars, 1 upper, 1 digit, 1 special.
- `config.py` — Pydantic-settings from `.env`. All config via environment variables.
- `database.py` — SQLAlchemy engine + `SessionLocal`. Provides `get_db()` FastAPI dependency (yields a session).
- `email_service.py` — SMTP email via thread pool (`run_in_executor`). Renders `templates/email/sla_reminder.html`. SLA alerts sent when ≤3 days remain or overdue.
- `scheduler.py` — APScheduler runs daily 08:00 AM America/Monterrey. Checks 3D (24h) and 8D (15d) SLA deadlines, creates notifications, sends emails.

### Routers (all under `/api/`)

| Router | Prefix | Purpose |
|--------|--------|---------|
| `auth_router.py` | `/api/auth/` | Register, login, JWT token, list users |
| `claims_router.py` | `/api/claims` | CRUD claims + image upload/delete |
| `claims_8d_router.py` | `/api/8d/` | 8D step advancement (D0→D8), extensions (max 2), notifications |
| `pdf_router.py` | `/api/pdf/` | PDF download + HTML preview |
| `admin_router.py` | `/api/admin/` | Trigger SLA job manually, SLA summary |

### 8D State Machine

Claims progress through steps D0→D8. Each step has required fields validated on advance (in `claims_8d_router.py`). SLA: 3D due in 24 hours (D0-D2), 8D due in 15 days. Extensions can be requested (max 2 per claim).

### PDF Generation (`services/pdf_service.py`)

Uses xhtml2pdf (NOT WeasyPrint despite comments). Template at `templates/pdf/qir_report.html`. **Critical constraint:** xhtml2pdf only supports CSS2 — no flexbox, CSS variables, calc(), clip-path, rgba(), nth-child. Use table-based layouts and direct hex colors only. Images are embedded as base64 data URIs.

### Frontend

Single-page app in `templates/dashboard.html` (vanilla JS, Tailwind CSS). JWT stored in sessionStorage. Login at `templates/login.html`, registration at `templates/registro.html`. Role-aware UI — buttons/forms shown based on `user.role`.

### Seeded Users

- **ADMIN:** rodrigo.santanat@mx.yazaki.com / `Yazaki@Admin2025!` — app administrator only, job title "Ingeniero de Calidad", should NOT appear in signatory dropdowns
- **SUPERVISOR:** luis.alvarez@mx.yazaki.com / `Yazaki@Sup2025!` — "Supervisor de Calidad"

Both passwords come from `config.py` defaults and can be overridden via `.env`.

### Signatory Dropdowns (dashboard.html `loadSignatoryDropdowns`)

- "Revisado por" → SUPERVISOR + GERENTE roles only
- "Aprobado por" → GERENTE role only
- ADMIN is excluded from both lists

## Important Patterns

- Auto-migration in `main.py` lifespan uses raw `ALTER TABLE` with try/except for idempotency — add new columns here when the schema changes
- `Claim.is_official` (BOOLEAN, default FALSE) was added via auto-migration; always check this field exists when working with claims
- Claim `control_number` is unique; `uid` (UUID) used in JWT/URLs
- Image files stored at `static/uploads/{claim_id}/{uuid}.ext`
- All dates stored as UTC; converted to America/Monterrey for display/SLA calculations
- Notifications deduplicated per day per claim per type (scheduler checks `created_at` date)
- CORS: defaults to `["*"]`; in production set `ALLOWED_ORIGINS` to comma-separated domains in `.env`
