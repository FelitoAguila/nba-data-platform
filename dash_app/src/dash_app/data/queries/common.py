"""Shared SQL-building helpers for the data layer.

Query builders should use these helpers so table names, stat allowlists, and
known data quirks are handled consistently. This module never executes SQL.
"""

from __future__ import annotations

import re
from typing import Final

from ...settings import Settings
from ..errors import ConfigurationError

__all__ = [
    "GAMELOGS_STAT_COLUMNS",
    "PERCENTAGE_STATS",
    "STAT_DIRECTIONS",
    "gamelogs_table_id",
    "leagueleaders_dataset_id",
    "leagueleaders_table_id",
    "minutes_played_filter",
    "parsed_game_date",
    "player_id_expression",
    "qualified_table",
    "sort_direction",
    "stat_column",
    "team_stat_expression",
]

_PROJECT_RE = re.compile(r"^[A-Za-z0-9-]+$")
_DATASET_RE = re.compile(r"^[A-Za-z0-9_]+$")
_TABLE_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_SEASON_RE = re.compile(r"^\d{4}-\d{2}$")
_SQL_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

GAMELOGS_STAT_COLUMNS: Final[dict[str, str]] = {
    "PTS": "PTS",
    "REB": "REB",
    "AST": "AST",
    "STL": "STL",
    "BLK": "BLK",
    "FG3M": "FG3M",
    "FGM": "FGM",
    "FTM": "FTM",
    "OREB": "OREB",
    "DREB": "DREB",
    "TOV": "TOV",
    "PF": "PF",
    "PLUS_MINUS": "PLUS_MINUS",
    "FG_PCT": "FG_PCT",
    "FG3_PCT": "FG3_PCT",
    "FT_PCT": "FT_PCT",
}

PERCENTAGE_STATS: Final[dict[str, tuple[str, str]]] = {
    "FG_PCT": ("FGM", "FGA"),
    "FG3_PCT": ("FG3M", "FG3A"),
    "FT_PCT": ("FTM", "FTA"),
}

STAT_DIRECTIONS: Final[dict[str, str]] = {
    "highest": "DESC",
    "lowest": "ASC",
}


def _validate_identifier(
    value: str,
    *,
    label: str,
    pattern: re.Pattern[str],
) -> str:
    if not value or pattern.fullmatch(value) is None:
        raise ConfigurationError(f"Invalid {label} identifier: {value!r}.")
    return value


def qualified_table(project_id: str, dataset: str, table: str) -> str:
    """Return a fully qualified BigQuery table identifier.

    The parts are validated before being combined. The result is safe to place
    inside backticks in a SQL query.
    """
    _validate_identifier(project_id, label="project", pattern=_PROJECT_RE)
    _validate_identifier(dataset, label="dataset", pattern=_DATASET_RE)
    _validate_identifier(table, label="table", pattern=_TABLE_RE)
    return f"{project_id}.{dataset}.{table}"


def gamelogs_table_id(settings: Settings) -> str:
    """Return the configured fully qualified gamelogs table identifier."""
    return qualified_table(
        settings.project_id,
        settings.gamelogs_dataset,
        settings.gamelogs_table,
    )


def leagueleaders_dataset_id(settings: Settings) -> str:
    """Return the configured fully qualified league-leaders dataset identifier."""
    _validate_identifier(settings.project_id, label="project", pattern=_PROJECT_RE)
    _validate_identifier(
        settings.leagueleaders_dataset,
        label="dataset",
        pattern=_DATASET_RE,
    )
    return f"{settings.project_id}.{settings.leagueleaders_dataset}"


def leagueleaders_table_id(settings: Settings, season: str) -> str:
    """Return the league-leaders table identifier for a season.

    ``season`` must use the ``YYYY-YY`` form, for example ``"2025-26"``.
    """
    if _SEASON_RE.fullmatch(season) is None:
        raise ValueError(f"Invalid season {season!r}; expected 'YYYY-YY'.")
    return qualified_table(
        settings.project_id,
        settings.leagueleaders_dataset,
        f"season_{season}",
    )


def stat_column(stat: str) -> str:
    """Return the validated gamelogs column for a UI-facing stat name."""
    key = stat.upper()
    try:
        return GAMELOGS_STAT_COLUMNS[key]
    except KeyError:
        raise ValueError(f"Unsupported stat: {stat!r}.") from None


def team_stat_expression(stat: str) -> str:
    """Return an aggregate SQL expression for a team-level stat.

    Counting stats are summed. Percentage stats are recomputed from total
    makes and attempts rather than averaging per-player percentages.
    """
    column = stat_column(stat)
    if column in PERCENTAGE_STATS:
        made, attempts = PERCENTAGE_STATS[column]
        return f"SAFE_DIVIDE(SUM({made}), SUM({attempts}))"
    return f"SUM({column})"


def sort_direction(direction: str) -> str:
    """Return the SQL sort direction for a UI-facing direction."""
    key = direction.lower()
    try:
        return STAT_DIRECTIONS[key]
    except KeyError:
        raise ValueError(f"Unsupported direction: {direction!r}.") from None


def _alias_prefix(alias: str) -> str:
    if not alias:
        return ""
    _validate_identifier(alias, label="alias", pattern=_SQL_IDENTIFIER_RE)
    return f"{alias}."


def parsed_game_date(alias: str = "") -> str:
    """Return a SQL expression that parses ``GAME_DATE`` into a DATE.

    NBA game logs use ``YYYY-MM-DD`` strings, so ``SAFE_CAST`` is sufficient.
    Revisit this helper if a future source changes the date format.
    """
    return f"SAFE_CAST({_alias_prefix(alias)}GAME_DATE AS DATE)"


def player_id_expression(alias: str = "") -> str:
    """Return a SQL expression that casts ``PLAYER_ID`` to INT64.

    ``PLAYER_ID`` is stored as FLOAT in the raw gamelogs table.
    """
    return f"CAST({_alias_prefix(alias)}PLAYER_ID AS INT64)"


def minutes_played_filter(alias: str = "") -> str:
    """Return the standard filter for rows where a player actually played."""
    return f"{_alias_prefix(alias)}MIN > 0"
