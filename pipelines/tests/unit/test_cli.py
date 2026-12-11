from __future__ import annotations

import pytest

from pipelines import cli
from pipelines.config import Settings
from pipelines.errors import ConfigurationError


def test_main_ingest_all_calls_entities(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, str | None]] = []

    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: settings))
    monkeypatch.setattr(
        cli,
        "ingest_static_teams",
        lambda current_settings, context: calls.append(("teams", None)),
    )
    monkeypatch.setattr(
        cli,
        "ingest_static_players",
        lambda current_settings, context: calls.append(("players", None)),
    )
    monkeypatch.setattr(
        cli,
        "ingest_player_game_logs",
        lambda current_settings, context, season: calls.append(("game_logs", season)),
    )
    monkeypatch.setattr(cli.time, "sleep", lambda seconds: None)

    assert cli.main(["ingest", "all", "--season", "2026-27"]) == 0
    assert calls == [("teams", None), ("players", None), ("game_logs", "2026-27")]

    manifests = list((settings.manifest_root).glob("*.json"))
    assert len(manifests) == 1


def test_main_game_logs_accepts_multiple_seasons(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seasons: list[str] = []

    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: settings))
    monkeypatch.setattr(
        cli,
        "ingest_player_game_logs",
        lambda current_settings, context, season: seasons.append(season),
    )
    monkeypatch.setattr(cli.time, "sleep", lambda seconds: None)

    assert (
        cli.main(
            [
                "ingest",
                "game-logs",
                "--seasons",
                "2025-26",
                "2026-27",
            ]
        )
        == 0
    )
    assert seasons == ["2025-26", "2026-27"]


def test_main_configuration_error_returns_2(monkeypatch: pytest.MonkeyPatch) -> None:
    def raise_error(cls: type[Settings]) -> Settings:
        raise ConfigurationError("bad config")

    monkeypatch.setattr(cli.Settings, "from_env", classmethod(raise_error))

    assert cli.main(["ingest", "teams"]) == 2


def test_main_game_logs_accepts_season_range(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seasons: list[str] = []

    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: settings))
    monkeypatch.setattr(
        cli,
        "ingest_player_game_logs",
        lambda current_settings, context, season: seasons.append(season),
    )
    monkeypatch.setattr(cli.time, "sleep", lambda seconds: None)

    assert (
        cli.main(
            [
                "ingest",
                "game-logs",
                "--season-start",
                "2024-25",
                "--season-end",
                "2026-27",
            ]
        )
        == 0
    )
    assert seasons == ["2024-25", "2025-26", "2026-27"]


def test_main_requires_both_range_bounds(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: settings))

    with pytest.raises(SystemExit) as exc_info:
        cli.main(["ingest", "game-logs", "--season-start", "2024-25"])

    assert exc_info.value.code == 2


def test_main_rejects_mixed_season_modes(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: settings))

    with pytest.raises(SystemExit) as exc_info:
        cli.main(
            [
                "ingest",
                "game-logs",
                "--season",
                "2026-27",
                "--season-start",
                "2024-25",
                "--season-end",
                "2025-26",
            ]
        )

    assert exc_info.value.code == 2


def test_main_game_logs_accepts_current_season(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seasons: list[str] = []

    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: settings))
    monkeypatch.setattr(cli, "current_season", lambda: "2026-27")
    monkeypatch.setattr(
        cli,
        "ingest_player_game_logs",
        lambda current_settings, context, season: seasons.append(season),
    )
    monkeypatch.setattr(cli.time, "sleep", lambda seconds: None)

    assert cli.main(["ingest", "game-logs", "--season", "current"]) == 0
    assert seasons == ["2026-27"]
