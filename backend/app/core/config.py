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
    database_url: str = "sqlite:///./careerx.db"
    jwt_secret_key: str = "careerx-dev-secret-change-in-production-9f8a7b6c"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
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
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
