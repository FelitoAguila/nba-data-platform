from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from pipelines.config import Settings, current_season, season_range, validate_season
from pipelines.errors import ConfigurationError


def test_from_env_uses_defaults() -> None:
    settings = Settings.from_env({})

    assert settings.raw_root.name == "raw"
    assert settings.landing_root.name == "landing"
    assert settings.manifest_root.name == "manifests"
    assert settings.quarantine_root.name == "quarantine"
    assert settings.storage_backend == "local"
    assert settings.gcs_bucket is None
    assert settings.gcs_prefix == ""
    assert settings.timeout_seconds == 60
    assert settings.max_retries == 3
    assert settings.log_level == "INFO"


def test_from_env_reads_overrides(tmp_path: Path) -> None:
    env = {
        "PIPELINES_RAW_ROOT": str(tmp_path / "raw"),
        "PIPELINES_LANDING_ROOT": str(tmp_path / "landing"),
        "PIPELINES_MANIFEST_ROOT": str(tmp_path / "manifests"),
        "PIPELINES_QUARANTINE_ROOT": str(tmp_path / "quarantine"),
        "PIPELINES_STORAGE_BACKEND": "gcs",
        "PIPELINES_GCS_BUCKET": "gs://my-bucket/",
        "PIPELINES_GCS_PREFIX": "/dev/",
        "PIPELINES_GCS_PROJECT": "my-project",
        "NBA_API_TIMEOUT_SECONDS": "7",
        "NBA_API_MAX_RETRIES": "2",
        "NBA_API_RETRY_BACKOFF_SECONDS": "0.5",
        "NBA_API_REQUEST_SPACING_SECONDS": "0",
        "PIPELINES_LOG_LEVEL": "debug",
        "PIPELINES_SCHEMA_VERSION": "2",
    }

    settings = Settings.from_env(env)

    assert settings.raw_root == tmp_path / "raw"
    assert settings.storage_backend == "gcs"
    assert settings.gcs_bucket == "my-bucket"
    assert settings.gcs_prefix == "dev"
    assert settings.gcs_project == "my-project"
    assert settings.timeout_seconds == 7
    assert settings.max_retries == 2
    assert settings.retry_backoff_seconds == 0.5
    assert settings.request_spacing_seconds == 0.0
    assert settings.log_level == "DEBUG"
    assert settings.schema_version == "2"


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("NBA_API_TIMEOUT_SECONDS", "abc", "must be an integer"),
        ("NBA_API_TIMEOUT_SECONDS", "0", "must be >= 1"),
        ("NBA_API_MAX_RETRIES", "0", "must be >= 1"),
        ("NBA_API_RETRY_BACKOFF_SECONDS", "abc", "must be a number"),
        ("NBA_API_RETRY_BACKOFF_SECONDS", "-1", "must be >= 0.0"),
    ],
)
def test_invalid_numbers_raise(name: str, value: str, message: str) -> None:
    with pytest.raises(ConfigurationError, match=message):
        Settings.from_env({name: value})


def test_invalid_log_level_raises() -> None:
    with pytest.raises(ConfigurationError, match="PIPELINES_LOG_LEVEL"):
        Settings.from_env({"PIPELINES_LOG_LEVEL": "verbose"})


@pytest.mark.parametrize("season", ["2026-27", "1999-00", "2025-26"])
def test_validate_season_accepts_valid_values(season: str) -> None:
    assert validate_season(season) == season


@pytest.mark.parametrize("season", ["2026", "2026-2027", "2026-28", "abc"])
def test_validate_season_rejects_invalid_values(season: str) -> None:
    with pytest.raises(ConfigurationError):
        validate_season(season)


def test_season_range_is_inclusive() -> None:
    assert season_range("2024-25", "2026-27") == ["2024-25", "2025-26", "2026-27"]


def test_season_range_handles_century_boundary() -> None:
    assert season_range("1999-00", "2001-02") == ["1999-00", "2000-01", "2001-02"]


def test_season_range_single_season() -> None:
    assert season_range("2026-27", "2026-27") == ["2026-27"]


def test_season_range_rejects_reversed_bounds() -> None:
    with pytest.raises(ConfigurationError, match="before or equal"):
        season_range("2026-27", "2025-26")


def test_season_range_rejects_invalid_bounds() -> None:
    with pytest.raises(ConfigurationError):
        season_range("2026", "2026-27")


def test_gcs_backend_requires_bucket() -> None:
    with pytest.raises(ConfigurationError, match="PIPELINES_GCS_BUCKET"):
        Settings.from_env({"PIPELINES_STORAGE_BACKEND": "gcs"})


def test_invalid_storage_backend_raises() -> None:
    with pytest.raises(ConfigurationError, match="PIPELINES_STORAGE_BACKEND"):
        Settings.from_env({"PIPELINES_STORAGE_BACKEND": "s3"})


def test_gcs_bucket_rejects_path_segments() -> None:
    with pytest.raises(ConfigurationError, match="bucket name"):
        Settings.from_env(
            {
                "PIPELINES_STORAGE_BACKEND": "gcs",
                "PIPELINES_GCS_BUCKET": "bucket/prefix",
            }
        )


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (datetime(2026, 10, 1, tzinfo=UTC), "2026-27"),
        (datetime(2027, 1, 15, tzinfo=UTC), "2026-27"),
        (datetime(2026, 9, 30, tzinfo=UTC), "2025-26"),
        (datetime(1999, 12, 1, tzinfo=UTC), "1999-00"),
    ],
)
def test_current_season(now: datetime, expected: str) -> None:
    assert current_season(now) == expected
