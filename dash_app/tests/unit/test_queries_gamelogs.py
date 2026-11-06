"""Unit tests for the gamelogs query builders."""

from __future__ import annotations

from dash_app.data.queries.gamelogs import home_summary_sql, player_stat_leaders_sql


def test_home_summary_sql() -> None:
    sql = home_summary_sql("my-project.gamelogs_regular_season.gamelogs")

    assert "COUNT(*) AS player_game_rows" in sql
    assert "COUNT(DISTINCT GAME_ID) AS games" in sql
    assert "COUNT(DISTINCT CAST(PLAYER_ID AS INT64)) AS players" in sql
    assert "COUNT(DISTINCT TEAM_ID) AS teams" in sql
    assert "COUNT(DISTINCT SEASON_ID) AS seasons" in sql
    assert "MIN(SAFE_CAST(GAME_DATE AS DATE)) AS first_game_date" in sql
    assert "MAX(SAFE_CAST(GAME_DATE AS DATE)) AS last_game_date" in sql
    assert "FROM `my-project.gamelogs_regular_season.gamelogs`" in sql


def test_player_stat_leaders_sql() -> None:
    sql = player_stat_leaders_sql(
        "my-project.gamelogs_regular_season.gamelogs",
        ["PTS", "REB", "FG3M"],
    )

    assert "@year IS NULL" in sql
    assert "@month IS NULL" in sql
    assert "@day IS NULL" in sql
    assert "EXTRACT(YEAR FROM game_date) = @year" in sql
    assert "EXTRACT(MONTH FROM game_date) = @month" in sql
    assert "EXTRACT(DAY FROM game_date) = @day" in sql
    assert "RANK() OVER (ORDER BY PTS DESC) AS pts_rank" in sql
    assert "RANK() OVER (ORDER BY REB DESC) AS reb_rank" in sql
    assert "RANK() OVER (ORDER BY FG3M DESC) AS fg3m_rank" in sql
    assert "pts_rank = 1" in sql
    assert "reb_rank = 1" in sql
    assert "MIN > 0" in sql
    assert "PLAYER_NAME" in sql
    assert "TEAM_ABBREVIATION" in sql
    assert "MATCHUP" in sql
    assert "FROM `my-project.gamelogs_regular_season.gamelogs`" in sql
