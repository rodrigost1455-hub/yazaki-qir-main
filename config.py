"""
config.py — Application settings loaded from environment / .env file.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./yazaki_qir.db"

    # Mail
    MAIL_HOST:     str  = "sandbox.smtp.mailtrap.io"
    MAIL_PORT:     int  = 587
    MAIL_USERNAME: str  = ""
    MAIL_PASSWORD: str  = ""
    MAIL_USE_TLS:  bool = False

    # Security — MUST be overridden via env vars in production
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Admin bootstrap
    ADMIN_EMAIL: str = "rodrigo.santanat@mx.yazaki.com"
    ADMIN_PASSWORD: str = "Yazaki@Admin2025!"
    ADMIN_FULL_NAME: str = "Rodrigo Santana"

    # File storage
    UPLOAD_DIR: str = "static/uploads"
    MAX_FILE_SIZE_MB: int = 10

    # CORS — comma-separated allowed origins (e.g. "https://myapp.up.railway.app")
    ALLOWED_ORIGINS: str = ""

    # App
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    DEBUG: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
