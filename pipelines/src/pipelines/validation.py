"""Critical and warning quality checks for raw data."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from pipelines.errors import ValidationError

STATIC_TEAM_COLUMNS = (
    "id",
    "full_name",
    "abbreviation",
    "nickname",
    "city",
    "state",
    "year_founded",
)
STATIC_PLAYER_COLUMNS = ("id", "full_name", "first_name", "last_name", "is_active")
PLAYER_GAME_LOG_COLUMNS = (
    "SEASON_ID",
    "PLAYER_ID",
    "PLAYER_NAME",
    "TEAM_ID",
    "TEAM_ABBREVIATION",
    "TEAM_NAME",
    "GAME_ID",
    "GAME_DATE",
    "MATCHUP",
    "WL",
    "MIN",
    "PTS",
    "FGM",
    "FGA",
    "FG_PCT",
    "FG3M",
    "FG3A",
    "FG3_PCT",
    "FTM",
    "FTA",
    "FT_PCT",
    "OREB",
    "DREB",
    "REB",
    "AST",
    "STL",
    "BLK",
    "TOV",
    "PF",
    "PLUS_MINUS",
)

EXPECTED_TEAM_ROWS = 30


@dataclass(frozen=True)
class QualityReport:
    status: str
    warnings: tuple[str, ...] = ()


def _missing_columns(frame: pd.DataFrame, expected: tuple[str, ...]) -> list[str]:
    return [column for column in expected if column not in frame.columns]


def _extra_columns(frame: pd.DataFrame, expected: tuple[str, ...]) -> list[str]:
    return [column for column in frame.columns if column not in expected]


def _require_columns(
    frame: pd.DataFrame,
    expected: tuple[str, ...],
    entity: str,
) -> None:
    missing = _missing_columns(frame, expected)
    if missing:
        raise ValidationError(f"{entity} is missing required columns: {missing}")


def _require_non_empty(frame: pd.DataFrame, entity: str) -> None:
    if frame.empty:
        raise ValidationError(f"{entity} returned an empty response")


def _require_unique(frame: pd.DataFrame, columns: list[str], entity: str) -> None:
    duplicates = int(frame.duplicated(subset=columns).sum())
    if duplicates:
        raise ValidationError(f"{entity} has {duplicates} duplicate rows on {columns}")


def _require_non_null(frame: pd.DataFrame, columns: list[str], entity: str) -> None:
    nulls = {column: int(frame[column].isna().sum()) for column in columns}
    bad = {column: count for column, count in nulls.items() if count}
    if bad:
        raise ValidationError(f"{entity} has nulls in required columns: {bad}")


def _report(
    frame: pd.DataFrame,
    expected: tuple[str, ...],
) -> QualityReport:
    extras = _extra_columns(frame, expected)
    if not extras:
        return QualityReport(status="passed")
    return QualityReport(
        status="passed_with_warnings",
        warnings=(f"unexpected extra columns: {extras}",),
    )


def validate_static_teams(frame: pd.DataFrame) -> QualityReport:
    entity = "static teams"
    _require_columns(frame, STATIC_TEAM_COLUMNS, entity)
    _require_non_empty(frame, entity)
    if len(frame) != EXPECTED_TEAM_ROWS:
        raise ValidationError(f"{entity} expected {EXPECTED_TEAM_ROWS} rows, got {len(frame)}")
    _require_unique(frame, ["id"], entity)
    _require_non_null(frame, ["id", "full_name", "abbreviation"], entity)
    if frame["full_name"].astype("string").str.strip().eq("").any():
        raise ValidationError(f"{entity} has an empty full_name")
    if frame["abbreviation"].astype("string").str.strip().eq("").any():
        raise ValidationError(f"{entity} has an empty abbreviation")
    return _report(frame, STATIC_TEAM_COLUMNS)


def validate_static_players(frame: pd.DataFrame) -> QualityReport:
    entity = "static players"
    _require_columns(frame, STATIC_PLAYER_COLUMNS, entity)
    _require_non_empty(frame, entity)
    _require_unique(frame, ["id"], entity)
    _require_non_null(frame, list(STATIC_PLAYER_COLUMNS), entity)
    values = set(frame["is_active"].dropna().unique())
    if not values.issubset({True, False}):
        raise ValidationError(f"{entity} has non-boolean is_active values: {values}")
    return _report(frame, STATIC_PLAYER_COLUMNS)


def validate_player_game_logs(frame: pd.DataFrame, season: str) -> QualityReport:
    entity = f"player game logs for {season}"
    _require_columns(frame, PLAYER_GAME_LOG_COLUMNS, entity)
    _require_non_empty(frame, entity)
    _require_non_null(frame, ["GAME_ID", "PLAYER_ID", "TEAM_ID"], entity)
    _require_unique(frame, ["GAME_ID", "PLAYER_ID"], entity)

    parsed_dates = pd.to_datetime(frame["GAME_DATE"], format="%Y-%m-%d", errors="coerce")
    date_failures = int(parsed_dates.isna().sum())
    if date_failures:
        raise ValidationError(f"{entity} has {date_failures} unparseable GAME_DATE values")

    expected_season_id = "2" + season[:4]
    season_mismatches = int((~frame["SEASON_ID"].astype("string").eq(expected_season_id)).sum())
    if season_mismatches:
        raise ValidationError(
            f"{entity} has {season_mismatches} rows with SEASON_ID != {expected_season_id}"
        )

    games = int(frame["GAME_ID"].nunique())
    if games == 0:
        raise ValidationError(f"{entity} has no distinct games")
    if len(frame) < games:
        raise ValidationError(f"{entity} has fewer rows ({len(frame)}) than games ({games})")

    return _report(frame, PLAYER_GAME_LOG_COLUMNS)
