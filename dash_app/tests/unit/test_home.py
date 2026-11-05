"""Unit tests for the home-page dataset showcase."""

from __future__ import annotations

from datetime import date

from dash_app.components.datasets import DatasetMetric, DatasetView, dataset_card
from dash_app.data.models import HomeSummary
from dash_app.pages import home


def make_summary() -> HomeSummary:
    return HomeSummary(
        player_game_rows=1_013_087,
        games=49_117,
        players=3_590,
        teams=30,
        seasons=43,
        first_game_date=date(1983, 10, 28),
        last_game_date=date(2026, 4, 12),
    )


def test_dataset_views_use_home_summary_values() -> None:
    view = home._dataset_views(make_summary())[0]

    assert view.key == "gamelogs"
    assert view.title == "Game Logs — Regular Season"
    assert view.granularity == "Player-game"
    assert view.coverage == "1983–2026"
    assert view.metrics == (
        DatasetMetric("Games", "49,117"),
        DatasetMetric("Players", "3,590"),
        DatasetMetric("Teams", "30"),
        DatasetMetric("Seasons", "43"),
        DatasetMetric("Records", "1,013,087"),
    )


def test_dataset_view_handles_missing_dates() -> None:
    summary = HomeSummary(
        player_game_rows=10,
        games=2,
        players=2,
        teams=1,
        seasons=1,
        first_game_date=None,
        last_game_date=None,
    )

    view = home._dataset_views(summary)[0]

    assert view.coverage == "Coverage unavailable"


def test_dataset_card_renders_metrics_without_footnote() -> None:
    view = DatasetView(
        key="gamelogs",
        title="Game Logs — Regular Season",
        description="Player-level box scores.",
        granularity="Player-game",
        coverage="1983–2026",
        metrics=(
            DatasetMetric("Games", "49,117"),
            DatasetMetric("Records", "1,013,087"),
        ),
        icon="fa-solid fa-basketball",
    )

    payload = str(dataset_card(view).to_plotly_json())

    assert "mp-dataset-card" in payload
    assert "Game Logs — Regular Season" in payload
    assert "Player-game" in payload
    assert "1983–2026" in payload
    assert "49,117" in payload
    assert "1,013,087" in payload
    assert "mp-dataset-footnote" not in payload
