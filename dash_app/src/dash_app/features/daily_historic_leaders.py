"""Daily Historic Leaders feature.

Choose optional year/month/day filters and show the single best performance for
each tracked stat. If multiple players tie for the maximum value, all tied
leaders are shown. ``All`` means the filter is ignored.
"""

from __future__ import annotations

import calendar
import logging
from datetime import date

import pandas as pd
from dash import Input, Output, State, dcc, html

from ..components import bulma as b
from ..components.page_header import page_header
from ..components.sidenav import sidenav
from ..data.errors import DataError
from ..data.provider import get_repository

logger = logging.getLogger(__name__)

FEATURE_KEY = "daily-historic-leaders"
FEATURE_TITLE = "Daily Historic Leaders"
FEATURE_ROUTE = "/features/daily-historic-leaders"

YEAR_ID = "daily-leaders-year"
MONTH_ID = "daily-leaders-month"
DAY_ID = "daily-leaders-day"
SEARCH_ID = "daily-leaders-search"
RESULTS_ID = "daily-leaders-results"

ALL = "all"
FIRST_DATA_YEAR = 1983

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
STAT_COLUMNS = tuple(stat for _, stat in LEADER_STATS)

MONTH_OPTIONS = [{"label": "All", "value": ALL}] + [
    {"label": calendar.month_name[month], "value": month}
    for month in range(1, 13)
]
DAY_OPTIONS = [{"label": "All", "value": ALL}] + [
    {"label": str(day), "value": day} for day in range(1, 32)
]


def _year_options() -> list[dict[str, object]]:
    current_year = date.today().year
    return [{"label": "All", "value": ALL}] + [
        {"label": str(year), "value": year}
        for year in range(current_year, FIRST_DATA_YEAR - 1, -1)
    ]


def _int_or_none(value: object) -> int | None:
    if value in (None, ALL):
        return None
    return int(value)


def _filter_label(
    year: int | None,
    month: int | None,
    day: int | None,
) -> str:
    if month is not None and day is not None:
        date_label = f"{calendar.month_name[month]} {day}"
    elif month is not None:
        date_label = calendar.month_name[month]
    elif day is not None:
        date_label = f"Day {day}"
    else:
        date_label = ""

    if year is not None and date_label:
        return f"{date_label}, {year}"
    if year is not None:
        return str(year)
    if date_label:
        return f"{date_label} · all years"
    return "All games"


def _format_value(value: object) -> str:
    if value is None or pd.isna(value):
        return "-"
    number = float(value)
    if number.is_integer():
        return f"{int(number):,}"
    return f"{number:g}"


def _format_game_date(value: object) -> str | None:
    if value is None or pd.isna(value):
        return None
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    return str(value)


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
                _format_game_date(row.get("game_date")),
            )
            if value is not None and pd.notna(value)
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


def _results(
    frame: pd.DataFrame,
    filter_label: str,
) -> object:
    if frame.empty:
        return b.notification(
            [
                b.title("No matching games", size=5),
                html.P(
                    f"No regular-season player performances match: {filter_label}."
                ),
            ],
            color="info",
            light=True,
        )

    games = int(frame.iloc[0]["games"]) if "games" in frame else 0
    performances = (
        int(frame.iloc[0]["performances"]) if "performances" in frame else len(frame)
    )
    game_label = "game" if games == 1 else "games"
    performance_label = (
        "player performance" if performances == 1 else "player performances"
    )
    summary = html.P(
        [
            html.Strong(f"{games:,}"),
            f" {game_label} · ",
            html.Strong(f"{performances:,}"),
            f" {performance_label} · ",
            filter_label,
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


def _initial_prompt() -> object:
    return b.notification(
        [
            b.title("Choose your filters", size=5),
            html.P(
                "Select a year, month, and day, or leave them as All, then click "
                "Search."
            ),
        ],
        color="info",
        light=True,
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


def _controls() -> html.Div:
    return b.box(
        b.columns(
            [
                b.column(
                    [
                        html.Label("Year", className="label"),
                        dcc.Dropdown(
                            id=YEAR_ID,
                            options=_year_options(),
                            value=ALL,
                            clearable=False,
                        ),
                    ],
                    size=3,
                ),
                b.column(
                    [
                        html.Label("Month", className="label"),
                        dcc.Dropdown(
                            id=MONTH_ID,
                            options=MONTH_OPTIONS,
                            value=ALL,
                            clearable=False,
                        ),
                    ],
                    size=3,
                ),
                b.column(
                    [
                        html.Label("Day", className="label"),
                        dcc.Dropdown(
                            id=DAY_ID,
                            options=DAY_OPTIONS,
                            value=ALL,
                            clearable=False,
                        ),
                    ],
                    size=3,
                ),
                b.column(
                    html.Div(
                        b.button("Search", id=SEARCH_ID, color="primary", rounded=True),
                        className="mp-daily-search",
                    ),
                    size=3,
                ),
            ],
            multiline=True,
        ),
        className="mp-daily-controls",
    )


def layout() -> html.Div:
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
                                "Choose optional date filters and search for the "
                                "best single-game performances matching them.",
                                className="subtitle is-6 has-text-grey",
                            ),
                            _controls(),
                            dcc.Loading(
                                html.Div(id=RESULTS_ID, children=_initial_prompt()),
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
        Input(SEARCH_ID, "n_clicks"),
        State(YEAR_ID, "value"),
        State(MONTH_ID, "value"),
        State(DAY_ID, "value"),
        prevent_initial_call=True,
    )
    def update_results(n_clicks, year_value, month_value, day_value):
        if not n_clicks:
            return _initial_prompt()

        year = _int_or_none(year_value)
        month = _int_or_none(month_value)
        day = _int_or_none(day_value)

        try:
            frame = get_repository().player_stat_leaders(
                STAT_COLUMNS,
                year=year,
                month=month,
                day=day,
            )
        except DataError:
            logger.exception("daily_leaders_load_failed")
            return _error_notification()

        return _results(frame, _filter_label(year, month, day))
