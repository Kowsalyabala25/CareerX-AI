from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    app_name: str = "CareerX AI API"
    api_v1_prefix: str = "/api/v1"
    environment: str = "development"
    enable_demo_seed: bool = True
    database_url: str = "sqlite:///./careerx.db"
    jwt_secret_key: str = "careerx-dev-secret-change-in-production-9f8a7b6c"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Optional administrator bootstrap credentials (required via env/CLI in production; never hardcoded)
    admin_email: str = ""
    admin_password: str = ""
    admin_full_name: str = "CareerX Administrator"
    judge0_api_url: str = ""
    judge0_api_key: str = ""
    judge0_api_host: str = ""
    code_execution_timeout_seconds: int = 10

    # Configurable LLM API settings (kept strictly in backend environment/.env)
    llm_provider: str = "auto"  # auto | openai | gemini | groq | openrouter | ollama
    llm_api_key: str = ""
    gemini_api_key: str = ""
    openai_api_key: str = ""
    groq_api_key: str = ""
    openrouter_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""
    llm_timeout_seconds: int = 45

    # Frontend link base & optional SMTP email settings for password reset
    frontend_base_url: str = "http://127.0.0.1:5173"
    password_reset_expire_minutes: int = 15
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def validate_production_security(self) -> list[str]:
        """Enforce strict secret validation in production and return operational warnings."""
        if not self.is_production:
            return []

        secret = self.jwt_secret_key.strip()
        insecure_secrets = {
            "careerx-dev-secret-change-in-production-9f8a7b6c",
            "change-this-to-a-strong-random-secret-in-production",
        }
        if len(secret) < 32 or secret in insecure_secrets or "change-this" in secret.lower():
            raise RuntimeError(
                "Unsafe JWT_SECRET_KEY for ENVIRONMENT=production. "
                "Set a strong random secret (>= 32 characters) in backend/.env."
            )

        if self.admin_password:
            if len(self.admin_password) < 12 or self.admin_password in {"AdminX@2026", "CareerX@2026"}:
                raise RuntimeError(
                    "Unsafe ADMIN_PASSWORD for ENVIRONMENT=production. "
                    "Use a unique password of at least 12 characters."
                )

        warnings: list[str] = []
        if self.database_url.startswith("sqlite"):
            warnings.append("Production is using SQLite; configure PostgreSQL DATABASE_URL before public launch.")
        if any("localhost" in o or "127.0.0.1" in o for o in self.cors_origin_list):
            warnings.append("CORS_ORIGINS still includes localhost/127.0.0.1.")
        if not self.judge0_api_url.strip():
            warnings.append("JUDGE0_API_URL is unset; Python/Java execution falls back to host subprocesses.")
        return warnings


@lru_cache
def get_settings() -> Settings:
    return Settings()
