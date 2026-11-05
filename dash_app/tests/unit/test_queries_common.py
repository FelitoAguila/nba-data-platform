"""Unit tests for shared query helpers."""

from __future__ import annotations

import pytest

from dash_app.data.errors import ConfigurationError
from dash_app.data.queries import common
from dash_app.settings import Settings


def make_settings() -> Settings:
    return Settings(project_id="my-project")


def test_gamelogs_table_id() -> None:
    assert (
        common.gamelogs_table_id(make_settings())
        == "my-project.gamelogs_regular_season.gamelogs"
    )


def test_leagueleaders_ids() -> None:
    settings = make_settings()

    assert common.leagueleaders_dataset_id(settings) == "my-project.leagueleaders"
    assert (
        common.leagueleaders_table_id(settings, "2025-26")
        == "my-project.leagueleaders.season_2025-26"
    )


def test_invalid_qualified_table_raises() -> None:
    with pytest.raises(ConfigurationError, match="Invalid table identifier"):
        common.qualified_table("my-project", "dataset", "bad table")


def test_invalid_season_raises() -> None:
    with pytest.raises(ValueError, match="Invalid season"):
        common.leagueleaders_table_id(make_settings(), "2025_26")


def test_stat_column_is_case_insensitive() -> None:
    assert common.stat_column("pts") == "PTS"
    assert common.stat_column("FG3M") == "FG3M"


def test_unsupported_stat_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported stat"):
        common.stat_column("UNKNOWN")


def test_team_stat_expression() -> None:
    assert common.team_stat_expression("PTS") == "SUM(PTS)"
    assert common.team_stat_expression("FG_PCT") == "SAFE_DIVIDE(SUM(FGM), SUM(FGA))"


def test_sort_direction() -> None:
    assert common.sort_direction("highest") == "DESC"
    assert common.sort_direction("LOWEST") == "ASC"

    with pytest.raises(ValueError, match="Unsupported direction"):
        common.sort_direction("sideways")


def test_data_quirk_expressions() -> None:
    assert common.parsed_game_date() == "SAFE_CAST(GAME_DATE AS DATE)"
    assert common.parsed_game_date("g") == "SAFE_CAST(g.GAME_DATE AS DATE)"
    assert common.player_id_expression("g") == "CAST(g.PLAYER_ID AS INT64)"
    assert common.minutes_played_filter("g") == "g.MIN > 0"


def test_invalid_alias_raises() -> None:
    with pytest.raises(ConfigurationError, match="Invalid alias identifier"):
        common.parsed_game_date("bad alias")
