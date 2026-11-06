"""Unit tests for the Daily Historic Leaders feature helpers."""

from __future__ import annotations

from datetime import date

import pandas as pd

from dash_app.features import daily_historic_leaders as feature


def make_frame() -> pd.DataFrame:
    frame = pd.DataFrame(
        [
            {
                "GAME_ID": "1",
                "PLAYER_NAME": "Alice",
                "TEAM_ABBREVIATION": "LAL",
                "MATCHUP": "LAL vs. BOS",
                "WL": "W",
                "MIN": 35,
                "PTS": 40,
                "REB": 10,
                "OREB": 2,
                "DREB": 8,
                "AST": 12,
                "STL": 3,
                "BLK": 1,
                "FG3M": 5,
                "FTM": 7,
            },
            {
                "GAME_ID": "1",
                "PLAYER_NAME": "Bob",
                "TEAM_ABBREVIATION": "BOS",
                "MATCHUP": "BOS @ LAL",
                "WL": "L",
                "MIN": 38,
                "PTS": 40,
                "REB": 8,
                "OREB": 1,
                "DREB": 7,
                "AST": 11,
                "STL": 2,
                "BLK": 0,
                "FG3M": 4,
                "FTM": 6,
            },
            {
                "GAME_ID": "1",
                "PLAYER_NAME": "Carol",
                "TEAM_ABBREVIATION": "LAL",
                "MATCHUP": "LAL vs. BOS",
                "WL": "W",
                "MIN": 30,
                "PTS": 25,
                "REB": 12,
                "OREB": 4,
                "DREB": 8,
                "AST": 4,
                "STL": 1,
                "BLK": 2,
                "FG3M": 2,
                "FTM": 3,
            },
        ]
    )
    frame["games"] = 1
    frame["performances"] = 3
    frame["game_date"] = date(2024, 1, 15)
    return frame


def test_leader_rows_includes_all_tied_leaders() -> None:
    leaders = feature.leader_rows(make_frame(), "PTS")

    assert list(leaders["PLAYER_NAME"]) == ["Alice", "Bob"]
    assert set(leaders["PTS"]) == {40}


def test_leader_rows_returns_empty_frame_when_no_data() -> None:
    frame = pd.DataFrame(columns=["PLAYER_NAME", "TEAM_ABBREVIATION", "PTS"])

    leaders = feature.leader_rows(frame, "PTS")

    assert leaders.empty


def test_format_value() -> None:
    assert feature._format_value(40) == "40"
    assert feature._format_value(40.0) == "40"
    assert feature._format_value(40.5) == "40.5"
    assert feature._format_value(None) == "-"


def test_results_render_all_stats_and_ties() -> None:
    payload = str(feature._results(make_frame(), "November 6 · all years").to_plotly_json())

    for label, _ in feature.LEADER_STATS:
        assert label in payload

    assert "Alice" in payload
    assert "Bob" in payload
    assert "game ·" in payload
    assert "player performances ·" in payload
    assert "November 6 · all years" in payload
    assert "2024-01-15" in payload


def test_results_render_empty_state() -> None:
    empty = pd.DataFrame(
        columns=[
            "GAME_ID",
            "PLAYER_NAME",
            "TEAM_ABBREVIATION",
            "MATCHUP",
            "WL",
            "MIN",
            "PTS",
            "REB",
            "OREB",
            "DREB",
            "AST",
            "STL",
            "BLK",
            "FG3M",
            "FTM",
            "games",
            "performances",
            "game_date",
        ]
    )

    payload = str(feature._results(empty, "All games").to_plotly_json())

    assert "No matching games" in payload


def test_filter_label() -> None:
    assert feature._int_or_none("all") is None
    assert feature._int_or_none(None) is None
    assert feature._int_or_none(2024) == 2024
    assert feature._filter_label(None, None, None) == "All games"
    assert feature._filter_label(2024, None, None) == "2024"
    assert feature._filter_label(None, 11, 6) == "November 6 · all years"
    assert feature._filter_label(2024, 11, 6) == "November 6, 2024"
    assert feature._filter_label(None, 11, None) == "November · all years"


def test_layout_renders_filters_and_prompt() -> None:
    payload = str(feature.layout().to_plotly_json())

    assert "Daily Historic Leaders" in payload
    assert "Choose your filters" in payload
    assert "Year" in payload
    assert "Month" in payload
    assert "Day" in payload
    assert "Search" in payload
    assert "/features/daily-historic-leaders" in payload


def test_update_results_calls_repository(monkeypatch) -> None:
    calls = []

    class FakeRepository:
        def player_stat_leaders(
            self,
            stat_columns,
            *,
            year=None,
            month=None,
            day=None,
        ):
            calls.append((stat_columns, year, month, day))
            return make_frame()

    monkeypatch.setattr(feature, "get_repository", lambda: FakeRepository())

    result = feature.update_results(1, 2024, 11, 6)

    assert calls == [(feature.STAT_COLUMNS, 2024, 11, 6)]
    payload = str(result.to_plotly_json())
    assert "Alice" in payload
    assert "November 6, 2024" in payload


def test_update_results_shows_prompt_without_click() -> None:
    payload = str(feature.update_results(0, None, None, None).to_plotly_json())

    assert "Choose your filters" in payload
