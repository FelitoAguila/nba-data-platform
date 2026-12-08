from __future__ import annotations

import pandas as pd
import pytest
from helpers import (
    make_game_logs_frame,
    make_players_frame,
    make_teams_frame,
)

from pipelines.errors import ValidationError
from pipelines.validation import (
    validate_player_game_logs,
    validate_static_players,
    validate_static_teams,
)


def test_static_teams_valid() -> None:
    report = validate_static_teams(make_teams_frame())

    assert report.status == "passed"
    assert report.warnings == ()


def test_static_teams_requires_30_rows() -> None:
    with pytest.raises(ValidationError, match="expected 30 rows"):
        validate_static_teams(make_teams_frame().head(29))


def test_static_teams_rejects_duplicate_ids() -> None:
    frame = make_teams_frame()
    frame.loc[1, "id"] = frame.loc[0, "id"]

    with pytest.raises(ValidationError, match="duplicate"):
        validate_static_teams(frame)


def test_static_players_valid() -> None:
    report = validate_static_players(make_players_frame())

    assert report.status == "passed"


def test_static_players_rejects_non_boolean_active() -> None:
    frame = make_players_frame()
    frame["is_active"] = frame["is_active"].astype(object)
    frame.loc[0, "is_active"] = "yes"

    with pytest.raises(ValidationError, match="non-boolean"):
        validate_static_players(frame)


def test_player_game_logs_valid() -> None:
    report = validate_player_game_logs(make_game_logs_frame(), "2026-27")

    assert report.status == "passed"


def test_player_game_logs_rejects_missing_columns() -> None:
    frame = make_game_logs_frame().drop(columns=["PLAYER_ID"])

    with pytest.raises(ValidationError, match="missing required columns"):
        validate_player_game_logs(frame, "2026-27")


def test_player_game_logs_rejects_empty_response() -> None:
    frame = make_game_logs_frame().iloc[0:0]

    with pytest.raises(ValidationError, match="empty response"):
        validate_player_game_logs(frame, "2026-27")


def test_player_game_logs_rejects_duplicate_key() -> None:
    frame = make_game_logs_frame()
    frame.loc[1, "GAME_ID"] = frame.loc[0, "GAME_ID"]
    frame.loc[1, "PLAYER_ID"] = frame.loc[0, "PLAYER_ID"]

    with pytest.raises(ValidationError, match="duplicate"):
        validate_player_game_logs(frame, "2026-27")


def test_player_game_logs_rejects_bad_dates() -> None:
    frame = make_game_logs_frame()
    frame.loc[0, "GAME_DATE"] = "11/20/2026"

    with pytest.raises(ValidationError, match="unparseable GAME_DATE"):
        validate_player_game_logs(frame, "2026-27")


def test_player_game_logs_rejects_wrong_season() -> None:
    frame = make_game_logs_frame()
    frame.loc[0, "SEASON_ID"] = "22025"

    with pytest.raises(ValidationError, match="SEASON_ID"):
        validate_player_game_logs(frame, "2026-27")


def test_player_game_logs_warns_on_extra_columns() -> None:
    frame = make_game_logs_frame()
    frame["UNEXPECTED"] = "value"

    report = validate_player_game_logs(frame, "2026-27")

    assert report.status == "passed_with_warnings"
    assert "UNEXPECTED" in report.warnings[0]


def test_player_game_logs_rejects_null_required_ids() -> None:
    frame = make_game_logs_frame()
    frame.loc[0, "PLAYER_ID"] = None

    with pytest.raises(ValidationError, match="nulls in required columns"):
        validate_player_game_logs(frame, "2026-27")


def test_player_game_logs_accepts_pandas_nullable_values() -> None:
    frame = make_game_logs_frame()
    frame["MIN"] = pd.array([20] * len(frame), dtype="Int64")

    assert validate_player_game_logs(frame, "2026-27").status == "passed"
