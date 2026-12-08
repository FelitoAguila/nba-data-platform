"""Static team source."""

from __future__ import annotations


def fetch_teams() -> list[dict[str, object]]:
    from nba_api.stats.static import teams

    return teams.get_teams()
