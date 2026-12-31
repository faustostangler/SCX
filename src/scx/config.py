"""Centralized fail-fast operational settings for SCX.

Loads typed runtime configuration from `SCX_`-prefixed environment variables and
an optional `.env` file via `pydantic-settings`. Exposes `SCXSettings` as the
single configuration root with no import-time side effects.
"""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class SCXSettings(BaseSettings):
    """Root operational configuration backed by `pydantic_settings.BaseSettings`.

    Enforces closed literal sets for environment and log level at construction,
    reading `SCX_`-prefixed variables and `.env` while ignoring unknown keys.

    Attributes:
        model_config: Pydantic settings configuration declaring env prefix and `.env`.
        environment: Target deployment environment (`development`, `staging`,
            `production`, or `test`).
        log_level: Root logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`,
            or `CRITICAL`).
        profiles_dir: Directory containing domain profile definitions.
        packs_dir: Directory containing compiled knowledge packs.
        prompts_dir: Directory containing versioned prompt templates.
        data_dir: Root directory for isolated domain data workspaces.
    """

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
