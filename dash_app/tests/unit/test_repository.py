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
                "players": 3_590,
                "teams": 30,
                "seasons": 43,
                "first_game_date": date(1983, 10, 28),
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
        players=3_590,
        teams=30,
        seasons=43,
        first_game_date=date(1983, 10, 28),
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


def test_player_stat_leaders_passes_optional_date_parameters() -> None:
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

    result = repo.player_stat_leaders(
        ["PTS"],
        year=2024,
        month=1,
        day=15,
    )

    assert result is frame
    sql, params, query_name = runner.calls[0]
    assert "@year IS NULL" in sql
    assert "pts_rank = 1" in sql
    assert query_name == "player_stat_leaders"
    assert [param.name for param in params] == ["year", "month", "day"]
    assert [param.value for param in params] == [2024, 1, 15]
    assert [param.type_ for param in params] == ["INT64", "INT64", "INT64"]


def test_player_stat_leaders_uses_null_for_all_filters() -> None:
    runner = FakeRunner(pd.DataFrame())
    repo = BigQueryRepository(Settings(project_id="my-project"), runner=runner)

    repo.player_stat_leaders(["PTS", "REB"])

    _, params, _ = runner.calls[0]
    assert [param.value for param in params] == [None, None, None]
