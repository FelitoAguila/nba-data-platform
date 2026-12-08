"""Static player source."""

from __future__ import annotations


def fetch_players() -> list[dict[str, object]]:
    from nba_api.stats.static import players

    return players.get_players()
