"""Unit tests for the repository."""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from dash_app.data.errors import DataError
from dash_app.data.models import HomeSummary
from dash_app.data.repository import BigQueryRepository
from dash_app.settings import Settings


class FakeRunner:
    def __init__(self, frame: pd.DataFrame):
        self.frame = frame
        self.calls: list[tuple[str, object, str | None]] = []

    def query_df(self, sql: str, params=None, *, query_name=None) -> pd.DataFrame:
        self.calls.append((sql, params, query_name))
        return self.frame


def make_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "player_game_rows": 1_013_087,
                "games": 49_117,
                "players": 5_198,
                "teams": 30,
                "seasons": 26,
                "first_game_date": date(2000, 10, 31),
                "last_game_date": pd.Timestamp("2026-04-12"),
            }
        ]
    )


def test_home_summary_maps_result() -> None:
    runner = FakeRunner(make_frame())
    repo = BigQueryRepository(Settings(project_id="my-project"), runner=runner)

    summary = repo.home_summary()

    assert summary == HomeSummary(
        player_game_rows=1_013_087,
        games=49_117,
        players=5_198,
        teams=30,
        seasons=26,
        first_game_date=date(2000, 10, 31),
        last_game_date=date(2026, 4, 12),
    )
    assert len(runner.calls) == 1
    sql, params, query_name = runner.calls[0]
    assert "my-project.gamelogs_regular_season.gamelogs" in sql
    assert params is None
    assert query_name == "home_summary"


def test_home_summary_is_cached() -> None:
    runner = FakeRunner(make_frame())
    repo = BigQueryRepository(Settings(project_id="my-project"), runner=runner)

    first = repo.home_summary()
    second = repo.home_summary()

    assert first is second
    assert len(runner.calls) == 1


def test_home_summary_force_bypasses_cache() -> None:
    runner = FakeRunner(make_frame())
    repo = BigQueryRepository(Settings(project_id="my-project"), runner=runner)

    repo.home_summary()
    repo.home_summary(force=True)

    assert len(runner.calls) == 2


def test_clear_cache() -> None:
    runner = FakeRunner(make_frame())
    repo = BigQueryRepository(Settings(project_id="my-project"), runner=runner)

    repo.home_summary()
    repo.clear_cache()
    repo.home_summary()

    assert len(runner.calls) == 2


def test_null_dates_are_mapped_to_none() -> None:
    frame = make_frame()
    frame.loc[0, "first_game_date"] = None
    frame.loc[0, "last_game_date"] = pd.NaT
    runner = FakeRunner(frame)
    repo = BigQueryRepository(Settings(project_id="my-project"), runner=runner)

    summary = repo.home_summary()

    assert summary.first_game_date is None
    assert summary.last_game_date is None


def test_empty_result_raises_data_error() -> None:
    empty = pd.DataFrame(
        columns=[
            "player_game_rows",
            "games",
            "players",
            "teams",
            "seasons",
            "first_game_date",
            "last_game_date",
        ]
    )
    runner = FakeRunner(empty)
    repo = BigQueryRepository(Settings(project_id="my-project"), runner=runner)

    with pytest.raises(DataError, match="Unexpected home summary query result"):
        repo.home_summary()


def test_missing_column_raises_data_error() -> None:
    runner = FakeRunner(pd.DataFrame([{"games": 1}]))
    repo = BigQueryRepository(Settings(project_id="my-project"), runner=runner)

    with pytest.raises(DataError, match="Unexpected home summary query result"):
        repo.home_summary()


def test_player_games_on_date_passes_date_parameter() -> None:
    frame = pd.DataFrame(
        [
            {
                "GAME_ID": "1",
                "PLAYER_NAME": "Player One",
                "TEAM_ABBREVIATION": "LAL",
                "MATCHUP": "LAL vs. BOS",
                "WL": "W",
                "MIN": 35,
                "PTS": 40,
            }
        ]
    )
    runner = FakeRunner(frame)
    repo = BigQueryRepository(Settings(project_id="my-project"), runner=runner)

    result = repo.player_games_on_date(date(2024, 1, 15))

    assert result is frame
    sql, params, query_name = runner.calls[0]
    assert "SAFE_CAST(GAME_DATE AS DATE) = @game_date" in sql
    assert query_name == "player_games_on_date"
    assert len(params) == 1
    assert params[0].name == "game_date"
    assert params[0].value == date(2024, 1, 15)
    assert params[0].type_ == "DATE"
