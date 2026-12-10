"""Relative object keys shared by local and GCS storage."""

from __future__ import annotations

SOURCE = "nba_api"


def static_teams_landing_key() -> str:
    return f"{SOURCE}/static_teams/teams.json"


def static_teams_raw_key() -> str:
    return f"{SOURCE}/static_teams/teams.parquet"


def static_players_landing_key() -> str:
    return f"{SOURCE}/static_players/players.json"


def static_players_raw_key() -> str:
    return f"{SOURCE}/static_players/players.parquet"


def player_game_logs_landing_key(season: str) -> str:
    return f"{SOURCE}/player_game_logs/season={season}/response.json"


def player_game_logs_raw_key(season: str) -> str:
    return f"{SOURCE}/player_game_logs/season={season}/player_game_logs.parquet"


def manifest_key(run_id: str) -> str:
    return f"{run_id}.json"


def quarantine_key(
    run_id: str,
    entity: str,
    season: str | None,
    filename: str,
) -> str:
    season_part = f"season={season}" if season else "_"
    return f"{run_id}/{entity}/{season_part}/{filename}"
