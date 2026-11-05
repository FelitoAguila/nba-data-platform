"""Home / platform overview page."""

from __future__ import annotations

import logging

from dash import html

from ..components import bulma as b
from ..components.datasets import DatasetMetric, DatasetView, dataset_card
from ..components.search import hero_banner
from ..data.errors import DataError
from ..data.models import HomeSummary
from ..data.provider import get_repository

logger = logging.getLogger(__name__)


def _coverage_label(summary: HomeSummary) -> str:
    if summary.first_game_date and summary.last_game_date:
        return f"{summary.first_game_date:%Y}–{summary.last_game_date:%Y}"
    return "Coverage unavailable"


def _dataset_views(summary: HomeSummary) -> list[DatasetView]:
    return [
        DatasetView(
            key="gamelogs",
            title="Game Logs — Regular Season",
            description=(
                "Player-level box scores for every regular-season game, including "
                "scoring, rebounding, assists, and shooting splits."
            ),
            granularity="Player-game",
            coverage=_coverage_label(summary),
            metrics=(
                DatasetMetric("Games", f"{summary.games:,}"),
                DatasetMetric("Players", f"{summary.players:,}"),
                DatasetMetric("Teams", f"{summary.teams:,}"),
                DatasetMetric("Seasons", f"{summary.seasons:,}"),
                DatasetMetric("Records", f"{summary.player_game_rows:,}"),
            ),
            icon="fa-solid fa-basketball",
        )
    ]


def _hero() -> html.Section:
    return html.Section(
        className="hero mp-hero",
        children=[html.Div(className="hero-body", children=[b.container(hero_banner())])],
    )


def _datasets_section(summary: HomeSummary) -> html.Section:
    return b.section(
        b.container(
            [
                b.title("Datasets", size=3),
                html.P(
                    "Explore the NBA data currently available on the platform.",
                    className="subtitle is-6 has-text-grey",
                ),
                html.Div(
                    [dataset_card(view) for view in _dataset_views(summary)],
                    className="mp-dataset-grid",
                ),
            ]
        )
    )


def _error_datasets() -> html.Section:
    return b.section(
        b.container(
            [
                b.title("Datasets", size=3),
                b.notification(
                    [
                        b.title("Data temporarily unavailable", size=5),
                        html.P("The dataset summary could not be loaded. Please try again later."),
                    ],
                    color="warning",
                    light=True,
                ),
            ]
        )
    )


def layout() -> html.Div:
    try:
        summary = get_repository().home_summary()
    except DataError:
        logger.exception("home_summary_failed")
        return html.Div([_hero(), _error_datasets()])

    return html.Div([_hero(), _datasets_section(summary)])
