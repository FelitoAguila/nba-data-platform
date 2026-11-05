"""Typed results returned by the data layer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

__all__ = ["HomeSummary"]


@dataclass(frozen=True, slots=True)
class HomeSummary:
    """Aggregate statistics for the home page.

    The field names match the column aliases returned by
    ``queries.gamelogs.home_summary_sql``.
    """

    player_game_rows: int
    games: int
    players: int
    teams: int
    seasons: int
    first_game_date: date | None
    last_game_date: date | None
