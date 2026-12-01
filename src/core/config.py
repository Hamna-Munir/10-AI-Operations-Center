"""Central configuration for AI Operations Center.

All settings come from environment variables (see .env.example).
Nothing secret is hard-coded here.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Project root = two levels above this file (src/core/config.py)
BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")

VALID_MODES = ("mock", "live")


def _mode(name: str, default: str = "mock") -> str:
    """Read an integration mode and make sure it is 'mock' or 'live'."""
    value = os.getenv(name, default).strip().lower()
    if value not in VALID_MODES:
        raise ValueError(f"{name} must be one of {VALID_MODES}, got '{value}'")
    return value


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    database_path: Path
    schema_path: Path

    # LLM
    llm_provider: str
    llm_api_key: str
    llm_model: str

    # Integration modes: "mock" (simulated) or "live" (real service)
    email_mode: str
    calendar_mode: str
    crm_mode: str

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key) and self.llm_api_key != "your_api_key_here"

    @property
    def is_dev(self) -> bool:
        return self.app_env == "development"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    db_path = Path(os.getenv("DATABASE_PATH", "database/operations.db"))
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path

    return Settings(
        app_name=os.getenv("APP_NAME", "AI Operations Center"),
        app_env=os.getenv("APP_ENV", "development"),
        database_path=db_path,
        schema_path=BASE_DIR / "database" / "schema.sql",
        llm_provider=os.getenv("LLM_PROVIDER", "anthropic"),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", ""),
        email_mode=_mode("EMAIL_MODE"),
        calendar_mode=_mode("CALENDAR_MODE"),
        crm_mode=_mode("CRM_MODE"),
    )
