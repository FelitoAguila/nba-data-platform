"""Daily Historic Leaders feature.

Pick a date and show the single best performance for each tracked stat. If
multiple players tie for the maximum value, all tied leaders are shown.
"""

from __future__ import annotations

import logging
from datetime import date

import pandas as pd
from dash import Input, Output, dcc, html

from ..components import bulma as b
from ..components.page_header import page_header
from ..components.sidenav import sidenav
from ..data.errors import DataError
from ..data.provider import get_repository

logger = logging.getLogger(__name__)

FEATURE_KEY = "daily-historic-leaders"
FEATURE_TITLE = "Daily Historic Leaders"
FEATURE_ROUTE = "/features/daily-historic-leaders"
DATE_PICKER_ID = "daily-leaders-date"
RESULTS_ID = "daily-leaders-results"

LEADER_STATS: tuple[tuple[str, str], ...] = (
    ("Points", "PTS"),
    ("Rebounds", "REB"),
    ("Off. Rebounds", "OREB"),
    ("Def. Rebounds", "DREB"),
    ("Assists", "AST"),
    ("Steals", "STL"),
    ("Blocks", "BLK"),
    ("3-Pointers", "FG3M"),
    ("Free Throws", "FTM"),
)


def _format_value(value: object) -> str:
    if value is None or pd.isna(value):
        return "-"
    number = float(value)
    if number.is_integer():
        return f"{int(number):,}"
    return f"{number:g}"


def leader_rows(frame: pd.DataFrame, stat: str) -> pd.DataFrame:
    """Return all players tied for the maximum value of ``stat``."""
    if frame.empty or stat not in frame.columns:
        return frame.iloc[0:0]

    valid = frame.loc[frame[stat].notna()]
    if valid.empty:
        return valid

    maximum = valid[stat].max()
    return valid.loc[valid[stat] == maximum].sort_values(
        ["PLAYER_NAME", "TEAM_ABBREVIATION"]
    )


def _leader_card(label: str, stat: str, leaders: pd.DataFrame) -> html.Div:
    if leaders.empty:
        return html.Div(
            [
                html.P(label, className="mp-leader-label"),
                html.P("No qualifying performances", className="mp-leader-empty"),
            ],
            className="mp-leader-card",
        )

    player_blocks = []
    for _, row in leaders.iterrows():
        meta = " · ".join(
            str(value)
            for value in (
                row.get("TEAM_ABBREVIATION"),
                row.get("MATCHUP"),
                row.get("WL"),
            )
            if pd.notna(value)
        )
        player_blocks.append(
            html.Div(
                [
                    html.P(row["PLAYER_NAME"], className="mp-leader-player-name"),
                    html.P(meta, className="mp-leader-player-meta"),
                ],
                className="mp-leader-player",
            )
        )

    return html.Div(
        [
            html.P(label, className="mp-leader-label"),
            html.P(_format_value(leaders.iloc[0][stat]), className="mp-leader-value"),
            html.Div(player_blocks, className="mp-leader-players"),
        ],
        className="mp-leader-card",
    )


def _results(frame: pd.DataFrame, game_date: date) -> object:
    if frame.empty:
        return b.notification(
            [
                b.title("No games on this date", size=5),
                html.P(
                    f"No regular-season player performances were found for "
                    f"{game_date:%Y-%m-%d}."
                ),
            ],
            color="info",
            light=True,
        )

    games = frame["GAME_ID"].nunique() if "GAME_ID" in frame else 0
    game_label = "game" if games == 1 else "games"
    performance_label = (
        "player performance" if len(frame) == 1 else "player performances"
    )
    summary = html.P(
        [
            html.Strong(f"{games:,}"),
            f" {game_label} · ",
            html.Strong(f"{len(frame):,}"),
            f" {performance_label} · ",
            f"{game_date:%Y-%m-%d}",
        ],
        className="mp-daily-summary",
    )

    cards = [
        _leader_card(label, stat, leader_rows(frame, stat))
        for label, stat in LEADER_STATS
    ]

    return html.Div(
        [summary, html.Div(cards, className="mp-daily-leaders-grid")],
        className="mp-daily-leaders",
    )


def _error_notification() -> object:
    return b.notification(
        [
            b.title("Data temporarily unavailable", size=5),
            html.P("The daily leaders could not be loaded. Please try again later."),
        ],
        color="warning",
        light=True,
    )


def _sidebar() -> html.Div:
    from .catalog import sidebar_sections

    return sidenav(sidebar_sections(FEATURE_KEY))


def _controls(default_date: date) -> html.Div:
    return b.box(
        html.Div(
            [
                html.Label("Date", className="label"),
                dcc.DatePickerSingle(
                    id=DATE_PICKER_ID,
                    date=default_date.isoformat(),
                    display_format="YYYY-MM-DD",
                    first_day_of_week=1,
                    clearable=False,
                ),
            ],
            className="mp-daily-controls",
        )
    )


def layout() -> html.Div:
    default_date = date.today()
    try:
        initial_results = _results(
            get_repository().player_games_on_date(default_date),
            default_date,
        )
    except DataError:
        logger.exception("daily_leaders_initial_load_failed")
        initial_results = _error_notification()

    return html.Div(
        className="mp-dashboard",
        children=[
            _sidebar(),
            html.Div(
                className="mp-dashboard-main",
                children=[
                    page_header(
                        FEATURE_TITLE,
                        [
                            ("Home", "/"),
                            ("Features", "/features"),
                            (FEATURE_TITLE, FEATURE_ROUTE),
                        ],
                        icon="fa-solid fa-calendar-day",
                        action=b.button(
                            "All features",
                            href="/features",
                            color="light",
                            rounded=True,
                        ),
                    ),
                    html.Div(
                        className="mp-dashboard-body",
                        children=[
                            html.P(
                                "Pick a date to see the top single-game performances "
                                "from that day.",
                                className="subtitle is-6 has-text-grey",
                            ),
                            _controls(default_date),
                            dcc.Loading(
                                html.Div(id=RESULTS_ID, children=initial_results),
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )


def register_callbacks(app) -> None:
    @app.callback(
        Output(RESULTS_ID, "children"),
        Input(DATE_PICKER_ID, "date"),
        prevent_initial_call=True,
    )
    def update_results(date_value):
        if not date_value:
            return b.notification(
                "Choose a date to see the daily leaders.",
                color="info",
                light=True,
            )

        try:
            game_date = date.fromisoformat(date_value)
        except ValueError:
            return b.notification(
                "The selected date is not valid.",
                color="warning",
                light=True,
            )

        try:
            frame = get_repository().player_games_on_date(game_date)
        except DataError:
            logger.exception("daily_leaders_load_failed")
            return _error_notification()

        return _results(frame, game_date)
