"""Unit tests for provider wiring."""

from __future__ import annotations

import pytest

from dash_app.data import provider
from dash_app.data.repository import BigQueryRepository
from dash_app.settings import Settings


@pytest.fixture(autouse=True)
def clear_repository_cache():
    provider.get_repository.cache_clear()
    yield
    provider.get_repository.cache_clear()


def test_build_repository_uses_given_settings() -> None:
    repo = provider.build_repository(Settings(project_id="explicit-project"))

    assert isinstance(repo, BigQueryRepository)


def test_get_repository_is_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(project_id="test-project")
    monkeypatch.setattr(provider, "get_settings", lambda: settings)

    first = provider.get_repository()
    second = provider.get_repository()

    assert first is second


def test_get_repository_cache_can_be_cleared(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(project_id="test-project")
    monkeypatch.setattr(provider, "get_settings", lambda: settings)

    first = provider.get_repository()
    provider.get_repository.cache_clear()
    second = provider.get_repository()

    assert first is not second
