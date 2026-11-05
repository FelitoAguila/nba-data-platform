"""Environment configuration for the NBA Analytics Dash app.

This module reads project‑level settings from the environment and validates them.
It raises ``ConfigurationError`` early if the configuration is invalid or
incomplete.

The only dependency is ``errors.ConfigurationError``.

Fields:
    project_id: BigQuery project ID (required).
    bq_location: BigQuery region (default "us-central1").
    gamelogs_dataset: Dataset name for the raw game logs (default
        "gamelogs_regular_season").
    gamelogs_table: Table name for the game logs (default "gamelogs").
    leagueleaders_dataset: Dataset name for league leaders (default
        "leagueleaders").
    max_bytes_billed: Hard ceiling for a single query (default
        ``200_000_000`` bytes, ~200 MiB). Must be a positive integer.
    query_timeout_seconds: Maximum execution time for a query (default ``30``
        seconds). Must be a positive integer.
    cache_ttl_seconds: Cache lifetime for small dashboard results (default
        ``300`` seconds, 5 minutes). Must be a non‑negative integer.

Usage::

    from dash_app.settings import get_settings

    try:
        cfg = get_settings()
    except ConfigurationError as exc:
        print(f"Invalid configuration: {exc}")
        sys.exit(1)

    # Build the data layer using cfg
    repo = build_repository(cfg)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache

from dash_app.data.errors import ConfigurationError

__all__ = ["Settings", "get_settings"]


def _require_env(key: str) -> str:
    """Return ``os.getenv(key)`` or raise ``ConfigurationError``."""
    value = os.getenv(key)
    if not value:
        raise ConfigurationError(
            f"{key} is required. Set it in .env or the environment."
        )
    return value


def _int_env(key: str, default: int | None = None) -> int:
    """Parse ``key`` as int; raise ``ConfigurationError`` on failure."""
    value = os.getenv(key)
    if value is None:
        if default is None:
            raise ConfigurationError(
                f"{key} is required. Set it in .env or the environment."
            )
        return default
    try:
        return int(value)
    except ValueError:
        raise ConfigurationError(
            f"{key} must be an integer, got {value!r}."
        ) from None


def _positive_int_env(key: str, default: int | None = None) -> int:
    """Parse ``key`` as positive integer.``

    ``default`` can be supplied to make the key optional.
    """
    val = _int_env(key, default)
    if val < 0:
        raise ConfigurationError(f"{key} must be >= 0, got {val}.")
    return val


def _identifier_env(key: str, default: str | None = None) -> str:
    """Validate a dataset/table identifier: letters, numbers, underscore, hyphen.
    Returns the value or the default.
    """
    val = os.getenv(key)
    if val is None:
        if default is None:
            raise ConfigurationError(
                f"{key} is required. Set it in .env or the environment."
            )
        return default
    if not val or not all(c.isalnum() or c in "_-" for c in val):
        raise ConfigurationError(
            f"{key} must be a non‑empty alphanumeric/hyphen/underscore string, got {val!r}."
        )
    return val


@dataclass(frozen=True, slots=True)
class Settings:
    """Immutable configuration loaded from the environment.

    All fields are read‑only; they are populated by the ``from_env`` method.
    """

    # BigQuery identifiers
    project_id: str
    bq_location: str = "us-central1"
    gamelogs_dataset: str = "gamelogs_regular_season"
    gamelogs_table: str = "gamelogs"
    leagueleaders_dataset: str = "leagueleaders"

    # Operational limits
    max_bytes_billed: int = 200_000_000
    query_timeout_seconds: int = 30
    cache_ttl_seconds: int = 300

    @classmethod
    def from_env(cls) -> Settings:
        """Create a ``Settings`` instance from environment variables.

        Raises ``ConfigurationError`` if any required value is missing or
        invalid. This method should be called early, preferably at application
        startup, to fail fast.
        """
        return cls(
            project_id=_require_env("PROJECT_ID"),
            bq_location=_identifier_env("BQ_LOCATION", "us-central1"),
            gamelogs_dataset=_identifier_env("BQ_GAMELOGS_DATASET", "gamelogs_regular_season"),
            gamelogs_table=_identifier_env("BQ_GAMELOGS_TABLE", "gamelogs"),
            leagueleaders_dataset=_identifier_env("BQ_LEAGUELEADERS_DATASET", "leagueleaders"),
            max_bytes_billed=_positive_int_env("BQ_MAX_BYTES_BILLED", 200_000_000),
            query_timeout_seconds=_positive_int_env("BQ_QUERY_TIMEOUT_SECONDS", 30),
            cache_ttl_seconds=_positive_int_env("CACHE_TTL_SECONDS", 300),
        )

    @classmethod
    @lru_cache(maxsize=None)
    def _get_settings(cls) -> Settings:
        """Return a singleton instance of ``Settings``.

        The cache ensures that configuration is parsed only once per process.
        If you need to reload the settings, call ``_get_settings.cache_clear()``.
        """
        return cls.from_env()

    @staticmethod
    def get_settings() -> Settings:
        """Public accessor for the default ``Settings`` instance."""
        return Settings._get_settings()
