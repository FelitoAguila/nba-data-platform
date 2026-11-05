"""Unit tests for the connection smoke test."""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from dash_app.data import check
from dash_app.data.errors import ConfigurationError
from dash_app.settings import Settings


class FakeRunner:
    def __init__(self) -> None:
        self.query_names: list[str] = []

    def query_df(self, sql: str, params=None, *, query_name=None) -> pd.DataFrame:
        self.query_names.append(query_name or "")
        if query_name == "connection_check":
            return pd.DataFrame([{"ok": 1}])
        return pd.DataFrame(
            [
                {
                    "player_game_rows": 1_013_087,
                    "games": 49_117,
                    "players": 5_198,
                    "teams": 30,
                    "seasons": 26,
                    "first_game_date": date(2000, 10, 31),
                    "last_game_date": date(2026, 4, 12),
                }
            ]
        )


def test_run_check_prints_summary(capsys) -> None:
    runner = FakeRunner()

    result = check._run_check(
        Settings(project_id="my-project"),
        runner,
        include_summary=True,
    )

    captured = capsys.readouterr()
    assert result == 0
    assert "Connection query: OK" in captured.out
    assert "Home summary:" in captured.out
    assert "player_game_rows: 1013087" in captured.out
    assert runner.query_names == ["connection_check", "home_summary"]


def test_run_check_can_skip_summary(capsys) -> None:
    runner = FakeRunner()

    result = check._run_check(
        Settings(project_id="my-project"),
        runner,
        include_summary=False,
    )

    captured = capsys.readouterr()
    assert result == 0
    assert "Connection query: OK" in captured.out
    assert "Home summary:" not in captured.out
    assert runner.query_names == ["connection_check"]


def test_main_returns_configuration_exit_code(
    monkeypatch: pytest.MonkeyPatch,
    capsys,
) -> None:
    def raise_configuration_error():
        raise ConfigurationError("PROJECT_ID is required")

    monkeypatch.setattr(check, "get_settings", raise_configuration_error)

    result = check.main([])

    captured = capsys.readouterr()
    assert result == 2
    assert "Configuration error: PROJECT_ID is required" in captured.err
