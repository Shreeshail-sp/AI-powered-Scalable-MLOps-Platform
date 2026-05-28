"""
Runtime configuration.

All values are read from environment variables so the same image runs
unchanged in dev / staging / prod (12-factor app).
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Service-level settings, loaded from env."""

    # Where the trained model lives inside the container.
    model_path: Path = Field(
        default=Path(__file__).resolve().parent.parent / "models" / "iris.joblib",
        description="Filesystem path to the joblib-serialised sklearn model.",
    )

    # Semantic version of the trained model artefact. Surfaced in /predict
    # responses and /healthz so callers can reason about which model
    # produced a prediction.
    model_version: str = Field(default="1.0.0")

    # Application-level metadata.
    app_name: str = Field(default="mlops-ml-service")
    app_version: str = Field(default="1.0.0")
    log_level: str = Field(default="INFO")

    # Server.
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
