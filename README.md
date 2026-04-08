# Yazaki QIR PDF Generator

Sistema de gestión de reclamos de calidad y generación automática de reportes **Quality Incident Report (QIR)** en formato PDF ejecutivo — desarrollado exclusivamente para **Yazaki Componentes de México**.

---

## Estructura del Proyecto

```
yazaki-qir/
├── main.py                     # FastAPI app entry point
├── config.py                   # Settings (pydantic-settings + .env)
├── database.py                 # SQLAlchemy engine + session
├── models.py                   # ORM models (User, Claim, ClaimImage, etc.)
├── schemas.py                  # Pydantic v2 schemas
├── auth.py                     # JWT + bcrypt + RBAC guards
├── init_db.py                  # DB init + ADMIN seed script
├── requirements.txt
├── .env.example                # Rename to .env and fill in
│
├── routers/
│   ├── auth_router.py          # /api/auth/* (register, login, users)
│   ├── claims_router.py        # /api/claims/* (CRUD + image upload)
│   └── pdf_router.py           # /api/pdf/<id>/download
│
├── services/
│   └── pdf_service.py          # WeasyPrint PDF generation engine
│
├── templates/
│   ├── login.html              # Login page
│   ├── registro.html           # User registration page
│   ├── dashboard.html          # Main dashboard SPA
│   └── pdf/
│       └── qir_report.html     # Jinja2 QIR PDF template (multi-slide)
│
└── static/
    └── uploads/                # Uploaded evidence images (auto-created)
```

---

## Instalación y Puesta en Marcha

### 1. Dependencias del Sistema (para WeasyPrint)

**macOS:**
```bash
brew install cairo pango gdk-pixbuf libffi
```

**Ubuntu/Debian:**
```bash
sudo apt-get install libcairo2 libpango-1.0-0 libpangocairo-1.0-0 \
  libgdk-pixbuf2.0-0 libffi-dev shared-mime-info
```

**Windows:**  
Instala [GTK for Windows Runtime](https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer) o usa WSL2.

### 2. Entorno Python

```bash
python -m venv venv
source venv/bin/activate         # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Variables de Entorno

```bash
cp .env.example .env
# Edita .env con tu SECRET_KEY segura y tus credenciales
```

> **Genera un SECRET_KEY seguro:**
> ```python
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

### 4. Inicializar Base de Datos y ADMIN

```bash
python init_db.py
```

Esto crea todas las tablas y el usuario ADMIN:
- **Email:** `rodrigo.santanat@mx.yazaki.com`
- **Contraseña:** la definida en `ADMIN_PASSWORD` de tu `.env`

### 5. Arrancar el Servidor

```bash
python main.py
# o directamente:
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Visita: **http://localhost:8000**

---

## Roles y Permisos (RBAC)

| Rol        | Crear QIR | Ver QIR | Editar QIR | Registrar Usuarios | Descargar PDF |
|------------|:---------:|:-------:|:----------:|:------------------:|:-------------:|
| INGENIERO  | ✓         | ✓       | (propio)   | ✗                  | ✓             |
| SUPERVISOR | ✓         | ✓       | ✓          | ✓                  | ✓             |
| GERENTE    | ✓         | ✓       | ✓          | ✓                  | ✓             |
| ADMIN      | ✓         | ✓       | ✓          | ✓ (todos los roles)| ✓             |

> ⚠️ El registro de usuarios **solo permite correos `@mx.yazaki.com`**.  
> ⚠️ No se pueden crear cuentas `ADMIN` vía API — solo a través de `init_db.py`.

---

## API Reference

Documentación interactiva disponible en:
- **Swagger UI:** http://localhost:8000/api/docs
- **ReDoc:** http://localhost:8000/api/redoc

### Endpoints principales

| Método | Ruta                            | Descripción                    |
|--------|---------------------------------|--------------------------------|
| POST   | `/api/auth/login`               | Inicio de sesión (JSON)        |
| POST   | `/api/auth/register`            | Registrar usuario              |
| GET    | `/api/auth/me`                  | Perfil del usuario actual      |
| GET    | `/api/claims`                   | Listar reclamos                |
| POST   | `/api/claims`                   | Crear reclamo QIR              |
| GET    | `/api/claims/{id}`              | Detalle del reclamo            |
| PUT    | `/api/claims/{id}`              | Actualizar reclamo             |
| DELETE | `/api/claims/{id}`              | Eliminar reclamo (SUPERVISOR+) |
| POST   | `/api/claims/{id}/images`       | Subir imagen de evidencia      |
| DELETE | `/api/claims/{id}/images/{img}` | Eliminar imagen                |
| GET    | `/api/pdf/{id}/download`        | **Descargar PDF del QIR**      |
| GET    | `/api/pdf/{id}/preview`         | Vista previa HTML del QIR      |

---

## Estructura del Reporte PDF

El PDF generado sigue el formato ejecutivo QIR de Yazaki y contiene estas "diapositivas":

| # | Sección                          |
|---|----------------------------------|
| 1 | Portada con firmantes (Preparado / Revisado / Aprobado) |
| 2 | Descripción del Defecto + imágenes |
| 3 | Archivos de Log AOI              |
| 4 | Archivos de Log EOL              |
| 5 | Recreación del Defecto           |
| 6 | Conclusión Preliminar + Causa Raíz + Acciones |
| 7 | Inspección Conector B-to-B       |
| 8 | Tabla de Actividades de Mejora   |
| ∞ | Diapositiva de cierre            |

---

## Notas de Producción

1. **Base de datos:** Cambia SQLite por PostgreSQL en `DATABASE_URL`.
2. **Almacenamiento:** Mueve `UPLOAD_DIR` a un volumen persistente o bucket S3.
3. **Secretos:** Usa un gestor de secretos (Vault, AWS Secrets Manager) en lugar de `.env`.
4. **HTTPS:** Coloca Nginx/Caddy como reverse proxy con certificado TLS.
5. **Sesiones:** Reemplaza `sessionStorage` por cookies `httpOnly` + `Secure` en producción.
6. **CORS:** Restringe `allow_origins` a tu dominio en `main.py`.

---

© Yazaki Componentes de México. Sistema desarrollado para uso interno exclusivo.
