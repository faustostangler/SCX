"""Centralized fail-fast application settings (pydantic-settings)."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class SCXSettings(BaseSettings):
    """Root operational configuration loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_prefix="SCX_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "staging", "production", "test"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    profiles_dir: Path = Path("profiles")
    packs_dir: Path = Path("packs")
    prompts_dir: Path = Path("prompts")
    data_dir: Path = Path("data")
