"""Home / platform overview page."""

from __future__ import annotations

import logging

from dash import html

from ..components import bulma as b
from ..components.cards import stat_card, stat_grid
from ..components.search import hero_banner
from ..data.errors import DataError
from ..data.models import HomeSummary
from ..data.provider import get_repository

logger = logging.getLogger(__name__)


def _stat_cards(summary: HomeSummary) -> html.Div:
    return stat_grid(
        [
            stat_card("Games", f"{summary.games:,}", icon="fa-solid fa-basketball"),
            stat_card("Players", f"{summary.players:,}", icon="fa-solid fa-users"),
            stat_card("Teams", f"{summary.teams:,}", icon="fa-solid fa-people-group"),
            stat_card("Seasons", f"{summary.seasons:,}", icon="fa-solid fa-calendar-days"),
        ]
    )


def _coverage_note(summary: HomeSummary) -> html.P:
    if summary.first_game_date and summary.last_game_date:
        coverage = f"{summary.first_game_date:%Y-%m-%d} to {summary.last_game_date:%Y-%m-%d}"
    else:
        coverage = "coverage unavailable"

    return html.P(
        [
            html.Strong(f"{summary.player_game_rows:,}"),
            " player-game records · ",
            coverage,
        ],
        className="subtitle is-6 has-text-grey",
    )


def _hero() -> html.Section:
    return html.Section(
        className="hero mp-hero",
        children=[html.Div(className="hero-body", children=[b.container(hero_banner())])],
    )


def _overview(summary: HomeSummary) -> html.Section:
    return b.section(
        b.container(
            [
                b.title("NBA Platform by the numbers", size=3),
                _stat_cards(summary),
                _coverage_note(summary),
            ]
        )
    )


def _error_overview() -> html.Section:
    return b.section(
        b.container(
            [
                b.title("NBA Platform by the numbers", size=3),
                b.notification(
                    [
                        b.title("Data temporarily unavailable", size=5),
                        html.P("The platform statistics could not be loaded. Please try again later."),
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
        return html.Div([_hero(), _error_overview()])

    return html.Div([_hero(), _overview(summary)])
