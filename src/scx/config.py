"""Centralized fail-fast application settings (pydantic-settings).

Populated incrementally as infrastructure adapters are introduced in Step 3.
"""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class SCXSettings(BaseSettings):
    """Root configuration loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_prefix="SCX_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "staging", "production", "test"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    profiles_dir: Path = Path("profiles")
    prompts_dir: Path = Path("prompts")
    cache_dir: Path = Path(".cache/scx")
