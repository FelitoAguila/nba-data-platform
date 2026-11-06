"""Unit tests for environment settings."""

from __future__ import annotations

import pytest

from dash_app.data.errors import ConfigurationError
from dash_app.settings import Settings, get_settings

OPTIONAL_ENV_VARS = [
    "BQ_LOCATION",
    "BQ_GAMELOGS_DATASET",
    "BQ_GAMELOGS_TABLE",
    "BQ_LEAGUELEADERS_DATASET",
    "BQ_MAX_BYTES_BILLED",
    "BQ_QUERY_TIMEOUT_SECONDS",
    "CACHE_TTL_SECONDS",
]


@pytest.fixture(autouse=True)
def clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def clear_optional_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in OPTIONAL_ENV_VARS:
        monkeypatch.delenv(key, raising=False)


def test_from_env_uses_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROJECT_ID", "test-project")
    clear_optional_env(monkeypatch)

    settings = Settings.from_env()

    assert settings.project_id == "test-project"
    assert settings.bq_location == "us-central1"
    assert settings.gamelogs_dataset == "gamelogs_regular_season"
    assert settings.gamelogs_table == "gamelogs"
    assert settings.leagueleaders_dataset == "leagueleaders"
    assert settings.max_bytes_billed == 200_000_000
    assert settings.query_timeout_seconds == 30
    assert settings.cache_ttl_seconds == 300


def test_from_env_reads_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROJECT_ID", "test-project")
    monkeypatch.setenv("BQ_LOCATION", "europe-west1")
    monkeypatch.setenv("BQ_GAMELOGS_DATASET", "custom_gamelogs")
    monkeypatch.setenv("BQ_GAMELOGS_TABLE", "games")
    monkeypatch.setenv("BQ_LEAGUELEADERS_DATASET", "leaders")
    monkeypatch.setenv("BQ_MAX_BYTES_BILLED", "12345")
    monkeypatch.setenv("BQ_QUERY_TIMEOUT_SECONDS", "7")
    monkeypatch.setenv("CACHE_TTL_SECONDS", "60")

    settings = Settings.from_env()

    assert settings.bq_location == "europe-west1"
    assert settings.gamelogs_dataset == "custom_gamelogs"
    assert settings.gamelogs_table == "games"
    assert settings.leagueleaders_dataset == "leaders"
    assert settings.max_bytes_billed == 12_345
    assert settings.query_timeout_seconds == 7
    assert settings.cache_ttl_seconds == 60


def test_missing_project_id_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PROJECT_ID", raising=False)

    with pytest.raises(ConfigurationError, match="PROJECT_ID is required"):
        Settings.from_env()


def test_invalid_integer_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROJECT_ID", "test-project")
    monkeypatch.setenv("BQ_MAX_BYTES_BILLED", "not-an-int")

    with pytest.raises(ConfigurationError, match="must be an integer"):
        Settings.from_env()


def test_negative_integer_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROJECT_ID", "test-project")
    monkeypatch.setenv("CACHE_TTL_SECONDS", "-1")

    with pytest.raises(ConfigurationError, match="must be >= 0"):
        Settings.from_env()


def test_zero_max_bytes_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROJECT_ID", "test-project")
    monkeypatch.setenv("BQ_MAX_BYTES_BILLED", "0")

    with pytest.raises(ConfigurationError, match="must be > 0"):
        Settings.from_env()


def test_zero_query_timeout_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROJECT_ID", "test-project")
    monkeypatch.setenv("BQ_QUERY_TIMEOUT_SECONDS", "0")

    with pytest.raises(ConfigurationError, match="must be > 0"):
        Settings.from_env()


def test_zero_cache_ttl_is_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROJECT_ID", "test-project")
    monkeypatch.setenv("CACHE_TTL_SECONDS", "0")

    assert Settings.from_env().cache_ttl_seconds == 0


def test_invalid_identifier_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROJECT_ID", "test-project")
    monkeypatch.setenv("BQ_GAMELOGS_DATASET", "bad dataset")

    with pytest.raises(ConfigurationError, match="BQ_GAMELOGS_DATASET"):
        Settings.from_env()


def test_get_settings_is_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROJECT_ID", "test-project")
    clear_optional_env(monkeypatch)

    first = get_settings()
    second = get_settings()

    assert first is second

    monkeypatch.setenv("BQ_GAMELOGS_TABLE", "changed")
    assert get_settings() is first

    get_settings.cache_clear()
    assert get_settings().gamelogs_table == "changed"
