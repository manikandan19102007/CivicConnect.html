"""Application configuration loaded exclusively from environment variables."""

from functools import lru_cache
import os
from pathlib import Path
import secrets
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATABASE_DIR = PROJECT_ROOT / "database"
IS_VERCEL = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))


class Settings(BaseSettings):
    app_name: str = "CivicConnect API"
    environment: str = "development"
    database_url: str = f"sqlite:///{(DATABASE_DIR / 'civicconnect.db').as_posix()}"

    secret_key: str = secrets.token_urlsafe(32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 720

    cors_origins: str = "http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5500,https://manikandan19102007.github.io,null"
    cors_origin_regex: str = r"https://.*\.(github\.io|vercel\.app|netlify\.app|onrender\.com|up\.railway\.app)"

    # Optional admin bootstrap from environment variables (never hardcoded password)
    admin_bootstrap_name: str = "Municipal Administrator"
    admin_bootstrap_email: str = "admin@civicconnect.gov.local"
    admin_bootstrap_mobile: str = "9000000000"
    admin_bootstrap_password: str = ""

    # AI / LLM Settings (optional; JARVIS uses structured fallback router if unset)
    llm_provider: str = "gemini"
    llm_model: str = "gemini-2.5-flash"
    llm_api_key: str = ""

    ai_rate_limit_per_minute: int = 20
    max_upload_mb: int = 5

    upload_dir: Path = Path("/tmp/civicconnect_uploads") if IS_VERCEL else (BASE_DIR / "uploads")

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resolved_database_url(self) -> str:
        url = (self.database_url or "").strip()
        if IS_VERCEL or url.startswith("sqlite"):
            for env_key in ("DATABASE_URL_POOLED", "POSTGRES_URL", "POSTGRES_PRISMA_URL", "SUPABASE_DB_URL"):
                candidate = (os.getenv(env_key) or "").strip()
                if candidate and (url.startswith("sqlite") or not os.getenv("DATABASE_URL")):
                    url = candidate
                    break
        if url.startswith("postgres://"):
            return "postgresql+psycopg2://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg2://" + url[len("postgresql://"):]
        if url.startswith("sqlite"):
            if IS_VERCEL:
                return "sqlite:////tmp/civicconnect.db"
            if url.startswith("sqlite:///./"):
                rel_name = url[len("sqlite:///./"):]
                DATABASE_DIR.mkdir(parents=True, exist_ok=True)
                return f"sqlite:///{(DATABASE_DIR / rel_name).as_posix()}"
        return url

    @property
    def database_mode(self) -> str:
        resolved = self.resolved_database_url
        if resolved.startswith("postgresql"):
            return "postgresql"
        if resolved == "sqlite:////tmp/civicconnect.db":
            return "ephemeral_tmp_sqlite"
        return "sqlite"

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["http://127.0.0.1:8000", "http://localhost:8000"]


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    if not IS_VERCEL:
        DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    return settings
