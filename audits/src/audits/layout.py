"""Expected GCS layout shared by the audit checks."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from audits.errors import ConfigurationError

SOURCE = "nba_api"
LANDING = "landing"
RAW = "raw"
MANIFESTS = "manifests"
QUARANTINE = "quarantine"
ZONES = (LANDING, RAW, MANIFESTS, QUARANTINE)

DEFAULT_START_SEASON = "1983-84"
SEASON_PATTERN = re.compile(r"^(\d{4})-(\d{2})$")


def season_label(start_year: int) -> str:
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def validate_season(season: str) -> str:
    match = SEASON_PATTERN.fullmatch(season)
    if not match:
        raise ConfigurationError(f"season must use YYYY-YY format, got {season!r}")
    start_year = int(match.group(1))
    end_year = int(match.group(2))
    if end_year != (start_year + 1) % 100:
        raise ConfigurationError(f"season end year must follow start year, got {season!r}")
    return season


def season_range(start: str, end: str) -> list[str]:
    start = validate_season(start)
    end = validate_season(end)
    start_year = int(start[:4])
    end_year = int(end[:4])
    if start_year > end_year:
        raise ConfigurationError(
            f"season start must be before or equal to season end, got {start!r} to {end!r}"
        )
    return [season_label(year) for year in range(start_year, end_year + 1)]


def current_season(now: datetime | None = None) -> str:
    current = now or datetime.now(UTC)
    start_year = current.year if current.month >= 10 else current.year - 1
    return season_label(start_year)


def static_teams_landing_key() -> str:
    return f"{SOURCE}/static_teams/teams.json"


def static_teams_raw_key() -> str:
    return f"{SOURCE}/static_teams/teams.parquet"


def static_players_landing_key() -> str:
    return f"{SOURCE}/static_players/players.json"


def static_players_raw_key() -> str:
    return f"{SOURCE}/static_players/players.parquet"


def game_logs_landing_key(season: str) -> str:
    return f"{SOURCE}/player_game_logs/season={season}/response.json"


def game_logs_raw_key(season: str) -> str:
    return f"{SOURCE}/player_game_logs/season={season}/player_game_logs.parquet"
