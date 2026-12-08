"""Player game-log source."""

from __future__ import annotations

import pandas as pd


def fetch_player_game_logs(season: str, timeout_seconds: int) -> tuple[str, pd.DataFrame]:
    from nba_api.stats.endpoints import leaguegamefinder

    finder = leaguegamefinder.LeagueGameFinder(
        player_or_team_abbreviation="P",
        season_type_nullable="Regular Season",
        season_nullable=season,
        timeout=timeout_seconds,
    )
    raw_json = finder.get_json()
    frame = finder.league_game_finder_results.get_data_frame()
    return raw_json, frame
