from __future__ import annotations

import pandas as pd

from pipelines.validation import PLAYER_GAME_LOG_COLUMNS


def make_teams_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": 1_610_612_737 + index,
                "full_name": f"Team {index}",
                "abbreviation": f"T{index:02d}",
                "nickname": f"Nickname {index}",
                "city": f"City {index}",
                "state": f"State {index}",
                "year_founded": 2000,
            }
            for index in range(1, 31)
        ]
    )


def make_players_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": 100 + index,
                "full_name": f"Player {index}",
                "first_name": "First",
                "last_name": f"Last {index}",
                "is_active": True,
            }
            for index in range(4)
        ]
    )


def make_game_logs_frame(season: str = "2026-27") -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for game_index, game_id in enumerate(["0022600001", "0022600002"]):
        for player_offset in range(2):
            player_id = 1000 + game_index * 10 + player_offset
            rows.append(
                {
                    "SEASON_ID": "2" + season[:4],
                    "PLAYER_ID": player_id,
                    "PLAYER_NAME": f"Player {player_id}",
                    "TEAM_ID": 1_610_612_737 + game_index,
                    "TEAM_ABBREVIATION": f"T{game_index + 1:02d}",
                    "TEAM_NAME": f"Team {game_index + 1}",
                    "GAME_ID": game_id,
                    "GAME_DATE": f"2026-11-{20 + game_index:02d}",
                    "MATCHUP": "T01 vs. T02",
                    "WL": "W",
                    "MIN": 20,
                    "PTS": 10,
                    "FGM": 4,
                    "FGA": 8,
                    "FG_PCT": 0.5,
                    "FG3M": 1,
                    "FG3A": 2,
                    "FG3_PCT": 0.5,
                    "FTM": 1,
                    "FTA": 2,
                    "FT_PCT": 0.5,
                    "OREB": 1,
                    "DREB": 2,
                    "REB": 3,
                    "AST": 2,
                    "STL": 1,
                    "BLK": 0,
                    "TOV": 1,
                    "PF": 2,
                    "PLUS_MINUS": 3,
                }
            )
    return pd.DataFrame(rows, columns=list(PLAYER_GAME_LOG_COLUMNS))
