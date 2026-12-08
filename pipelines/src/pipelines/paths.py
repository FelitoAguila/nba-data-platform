"""Canonical local paths for raw and landing data."""

from __future__ import annotations

from pathlib import Path

from pipelines.config import Settings

SOURCE = "nba_api"


def static_teams_landing(settings: Settings) -> Path:
    return settings.landing_root / SOURCE / "static_teams" / "teams.json"


def static_teams_raw(settings: Settings) -> Path:
    return settings.raw_root / SOURCE / "static_teams" / "teams.parquet"


def static_players_landing(settings: Settings) -> Path:
    return settings.landing_root / SOURCE / "static_players" / "players.json"


def static_players_raw(settings: Settings) -> Path:
    return settings.raw_root / SOURCE / "static_players" / "players.parquet"


def player_game_logs_landing(settings: Settings, season: str) -> Path:
    return (
        settings.landing_root / SOURCE / "player_game_logs" / f"season={season}" / "response.json"
    )


def player_game_logs_raw(settings: Settings, season: str) -> Path:
    return (
        settings.raw_root
        / SOURCE
        / "player_game_logs"
        / f"season={season}"
        / "player_game_logs.parquet"
    )
