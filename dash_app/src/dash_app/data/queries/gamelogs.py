"""SQL builders for the ``gamelogs_regular_season`` dataset."""

from __future__ import annotations

from collections.abc import Sequence
from textwrap import dedent

from .common import (
    minutes_played_filter,
    parsed_game_date,
    player_id_expression,
    stat_column,
)

__all__ = ["home_summary_sql", "player_stat_leaders_sql"]


def home_summary_sql(table_id: str) -> str:
    """Return SQL for the home-page summary statistics.

    ``table_id`` must be a validated fully qualified table identifier, normally
    produced by ``common.gamelogs_table_id(settings)``.
    """
    date_expr = parsed_game_date()
    player_id_expr = player_id_expression()

    return dedent(
        f"""
        SELECT
          COUNT(*) AS player_game_rows,
          COUNT(DISTINCT GAME_ID) AS games,
          COUNT(DISTINCT {player_id_expr}) AS players,
          COUNT(DISTINCT TEAM_ID) AS teams,
          COUNT(DISTINCT SEASON_ID) AS seasons,
          MIN({date_expr}) AS first_game_date,
          MAX({date_expr}) AS last_game_date
        FROM `{table_id}`
        """
    ).strip()


def player_stat_leaders_sql(table_id: str, stat_columns: Sequence[str]) -> str:
    """Return SQL for single-game stat leaders matching optional date filters.

    ``stat_columns`` are validated against the shared stat allowlist. The query
    expects nullable ``INT64`` parameters named ``year``, ``month``, and ``day``.
    Rows tied for the maximum value of each stat are returned.
    """
    columns: list[str] = []
    for stat in stat_columns:
        column = stat_column(stat)
        if column not in columns:
            columns.append(column)

    if not columns:
        raise ValueError("At least one stat column is required.")

    date_expr = parsed_game_date()
    minutes_filter = minutes_played_filter()

    select_columns = [
        "GAME_ID",
        f"{date_expr} AS game_date",
        "PLAYER_NAME",
        "TEAM_ABBREVIATION",
        "MATCHUP",
        "WL",
        "MIN",
        *columns,
    ]
    select_sql = ",\n            ".join(select_columns)
    rank_expressions = ",\n            ".join(
        f"RANK() OVER (ORDER BY {column} DESC) AS {column.lower()}_rank"
        for column in columns
    )
    leader_filter = "\n            OR ".join(
        f"{column.lower()}_rank = 1" for column in columns
    )

    return dedent(
        f"""
        WITH source AS (
          SELECT
            {select_sql}
          FROM `{table_id}`
          WHERE {minutes_filter}
        ),
        filtered AS (
          SELECT *
          FROM source
          WHERE (@year IS NULL OR EXTRACT(YEAR FROM game_date) = @year)
            AND (@month IS NULL OR EXTRACT(MONTH FROM game_date) = @month)
            AND (@day IS NULL OR EXTRACT(DAY FROM game_date) = @day)
        ),
        counts AS (
          SELECT
            COUNT(*) AS performances,
            COUNT(DISTINCT GAME_ID) AS games
          FROM filtered
        ),
        ranked AS (
          SELECT
            *,
            {rank_expressions}
          FROM filtered
        )
        SELECT ranked.*, counts.games, counts.performances
        FROM ranked
        CROSS JOIN counts
        WHERE {leader_filter}
        """
    ).strip()
