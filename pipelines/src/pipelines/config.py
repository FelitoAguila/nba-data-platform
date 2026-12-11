"""Configuration for raw ingestion runs."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from pipelines.errors import ConfigurationError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAW_ROOT = PROJECT_ROOT / "data" / "raw"
DEFAULT_LANDING_ROOT = PROJECT_ROOT / "data" / "landing"
DEFAULT_MANIFEST_ROOT = PROJECT_ROOT / "data" / "manifests"
DEFAULT_QUARANTINE_ROOT = PROJECT_ROOT / "data" / "quarantine"

SEASON_PATTERN = re.compile(r"^(\d{4})-(\d{2})$")
LOG_LEVELS = {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}
STORAGE_BACKENDS = {"local", "gcs"}


def season_label(start_year: int) -> str:
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def current_season(now: datetime | None = None) -> str:
    """Return the most recent NBA season label for the current date."""
    current = now or datetime.now(UTC)
    start_year = current.year if current.month >= 10 else current.year - 1
    return season_label(start_year)


def validate_season(season: str) -> str:
    """Return a valid NBA season string or raise ``ConfigurationError``."""
    match = SEASON_PATTERN.fullmatch(season)
    if not match:
        raise ConfigurationError(f"season must use YYYY-YY format, got {season!r}")

    start_year = int(match.group(1))
    end_year = int(match.group(2))
    if end_year != (start_year + 1) % 100:
        raise ConfigurationError(f"season end year must follow start year, got {season!r}")
    return season


def season_range(start: str, end: str) -> list[str]:
    """Return an inclusive list of seasons from ``start`` through ``end``."""
    start = validate_season(start)
    end = validate_season(end)
    start_year = int(start[:4])
    end_year = int(end[:4])
    if start_year > end_year:
        raise ConfigurationError(
            f"season start must be before or equal to season end, got {start!r} to {end!r}"
        )
    return [season_label(year) for year in range(start_year, end_year + 1)]


def _read_int(
    environ: Mapping[str, str],
    name: str,
    default: int,
    *,
    minimum: int = 0,
) -> int:
    raw = environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be an integer, got {raw!r}") from exc
    if value < minimum:
        raise ConfigurationError(f"{name} must be >= {minimum}, got {value}")
    return value


def _read_float(
    environ: Mapping[str, str],
    name: str,
    default: float,
    *,
    minimum: float = 0.0,
) -> float:
    raw = environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be a number, got {raw!r}") from exc
    if value < minimum:
        raise ConfigurationError(f"{name} must be >= {minimum}, got {value}")
    return value


def _read_path(environ: Mapping[str, str], name: str, default: Path) -> Path:
    raw = environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return Path(raw).expanduser()


@dataclass(frozen=True)
class Settings:
    """Runtime settings for raw ingestion."""

    storage_backend: str = "local"
    raw_root: Path = DEFAULT_RAW_ROOT
    landing_root: Path = DEFAULT_LANDING_ROOT
    manifest_root: Path = DEFAULT_MANIFEST_ROOT
    quarantine_root: Path = DEFAULT_QUARANTINE_ROOT
    gcs_bucket: str | None = None
    gcs_prefix: str = ""
    gcs_project: str | None = None
    timeout_seconds: int = 60
    max_retries: int = 3
    retry_backoff_seconds: float = 2.0
    request_spacing_seconds: float = 1.0
    log_level: str = "INFO"
    schema_version: str = "1"

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if environ is None else environ
        log_level = env.get("PIPELINES_LOG_LEVEL", "INFO").upper()
        if log_level not in LOG_LEVELS:
            raise ConfigurationError(
                f"PIPELINES_LOG_LEVEL must be one of {sorted(LOG_LEVELS)}, got {log_level!r}"
            )

        storage_backend = env.get("PIPELINES_STORAGE_BACKEND", "local").strip().lower()
        if storage_backend not in STORAGE_BACKENDS:
            raise ConfigurationError(
                f"PIPELINES_STORAGE_BACKEND must be one of {sorted(STORAGE_BACKENDS)}, "
                f"got {storage_backend!r}"
            )

        gcs_bucket = env.get("PIPELINES_GCS_BUCKET", "").strip().removeprefix("gs://").strip("/")
        gcs_prefix = env.get("PIPELINES_GCS_PREFIX", "").strip().strip("/")
        gcs_project = env.get("PIPELINES_GCS_PROJECT", "").strip() or None

        if storage_backend == "gcs" and not gcs_bucket:
            raise ConfigurationError("PIPELINES_GCS_BUCKET is required when using GCS storage")
        if gcs_bucket and "/" in gcs_bucket:
            raise ConfigurationError(
                f"PIPELINES_GCS_BUCKET must be a bucket name, got {gcs_bucket!r}"
            )

        return cls(
            storage_backend=storage_backend,
            raw_root=_read_path(env, "PIPELINES_RAW_ROOT", DEFAULT_RAW_ROOT),
            landing_root=_read_path(env, "PIPELINES_LANDING_ROOT", DEFAULT_LANDING_ROOT),
            manifest_root=_read_path(env, "PIPELINES_MANIFEST_ROOT", DEFAULT_MANIFEST_ROOT),
            quarantine_root=_read_path(env, "PIPELINES_QUARANTINE_ROOT", DEFAULT_QUARANTINE_ROOT),
            gcs_bucket=gcs_bucket or None,
            gcs_prefix=gcs_prefix,
            gcs_project=gcs_project,
            timeout_seconds=_read_int(env, "NBA_API_TIMEOUT_SECONDS", 60, minimum=1),
            max_retries=_read_int(env, "NBA_API_MAX_RETRIES", 3, minimum=1),
            retry_backoff_seconds=_read_float(env, "NBA_API_RETRY_BACKOFF_SECONDS", 2.0),
            request_spacing_seconds=_read_float(env, "NBA_API_REQUEST_SPACING_SECONDS", 1.0),
            log_level=log_level,
            schema_version=env.get("PIPELINES_SCHEMA_VERSION", "1"),
        )
