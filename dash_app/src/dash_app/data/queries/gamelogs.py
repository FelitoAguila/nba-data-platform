"""SQL builders for the ``gamelogs_regular_season`` dataset."""

from __future__ import annotations

from textwrap import dedent

from .common import parsed_game_date, player_id_expression

__all__ = ["home_summary_sql"]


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
