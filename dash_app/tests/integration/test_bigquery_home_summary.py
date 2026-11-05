"""Opt-in integration test against real BigQuery.

Run with:

    RUN_BQ_INTEGRATION=1 uv run --project dash_app --env-file .env pytest \
        dash_app/tests/integration -q
"""

from __future__ import annotations

import os

import pytest

from dash_app.data.provider import build_repository
from dash_app.settings import get_settings

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_BQ_INTEGRATION") != "1",
    reason="Set RUN_BQ_INTEGRATION=1 to run BigQuery integration tests.",
)


def test_home_summary_against_bigquery() -> None:
    get_settings.cache_clear()
    repository = build_repository(get_settings())

    summary = repository.home_summary(force=True)

    assert summary.player_game_rows > 0
    assert summary.games > 0
    assert summary.players > 0
    assert summary.teams > 0
    assert summary.seasons > 0
    assert summary.first_game_date is not None
    assert summary.last_game_date is not None
    assert summary.first_game_date <= summary.last_game_date
    assert summary.player_game_rows >= summary.games
