from __future__ import annotations

import json

import pandas as pd
import pytest
from helpers import make_game_logs_frame, make_players_frame, make_teams_frame

from pipelines import paths, run
from pipelines.backends import LocalStorage
from pipelines.config import Settings
from pipelines.errors import SourceError, ValidationError
from pipelines.storage import atomic_write_json, commit_staged, stage_parquet


def make_context(settings: Settings) -> run.RunContext:
    return run.RunContext.create(LocalStorage(settings))


def _local_path(root, key: str):
    return root.joinpath(*key.split("/"))


def test_ingest_static_teams_writes_landing_and_raw(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = make_teams_frame()
    payload = json.loads(frame.to_json(orient="records"))
    monkeypatch.setattr(run.teams, "fetch_teams", lambda: payload)

    context = make_context(settings)
    result = run.ingest_static_teams(settings, context)

    assert result.rows == 30
    landing_path = _local_path(settings.landing_root, paths.static_teams_landing_key())
    raw_path = _local_path(settings.raw_root, paths.static_teams_raw_key())
    assert result.landing_uri == str(landing_path)
    assert result.raw_uri == str(raw_path)
    assert json.loads(landing_path.read_text()) == payload
    raw = pd.read_parquet(raw_path)
    assert len(raw) == 30
    assert raw.loc[0, "_entity"] == "static_teams"
    assert raw.loc[0, "_source"] == "nba_api"
    assert context.entities == [result]


def test_ingest_static_players_writes_files(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = make_players_frame()
    payload = json.loads(frame.to_json(orient="records"))
    monkeypatch.setattr(run.players, "fetch_players", lambda: payload)

    result = run.ingest_static_players(settings, make_context(settings))

    assert result.rows == 4
    assert result.games is None
    raw_path = _local_path(settings.raw_root, paths.static_players_raw_key())
    assert pd.read_parquet(raw_path).loc[0, "_entity"] == "static_players"


def test_ingest_player_game_logs_writes_exact_landing_json(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = make_game_logs_frame()
    raw_json = '{"resultSets": [{"name": "LeagueGameFinderResults"}]}'
    monkeypatch.setattr(
        run.game_logs,
        "fetch_player_game_logs",
        lambda season, timeout_seconds: (raw_json, frame),
    )

    result = run.ingest_player_game_logs(settings, make_context(settings), "2026-27")

    assert result.rows == 4
    assert result.games == 2
    landing_path = _local_path(
        settings.landing_root,
        paths.player_game_logs_landing_key("2026-27"),
    )
    raw_path = _local_path(
        settings.raw_root,
        paths.player_game_logs_raw_key("2026-27"),
    )
    assert landing_path.read_text() == raw_json
    raw = pd.read_parquet(raw_path)
    assert len(raw) == 4
    assert raw.loc[0, "_entity"] == "player_game_logs"
    assert raw.loc[0, "_season_requested"] == "2026-27"


def test_validation_failure_quarantines_landing_and_keeps_canonical(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    season = "2026-27"
    canonical_landing = _local_path(
        settings.landing_root,
        paths.player_game_logs_landing_key(season),
    )
    canonical_raw = _local_path(
        settings.raw_root,
        paths.player_game_logs_raw_key(season),
    )
    atomic_write_json(canonical_landing, "old landing")
    commit_staged(
        stage_parquet(canonical_raw, pd.DataFrame([{"old": 1}])),
        canonical_raw,
    )

    bad_frame = make_game_logs_frame().drop(columns=["PLAYER_ID"])
    monkeypatch.setattr(
        run.game_logs,
        "fetch_player_game_logs",
        lambda season, timeout_seconds: ("new landing", bad_frame),
    )
    context = make_context(settings)

    with pytest.raises(ValidationError):
        run.ingest_player_game_logs(settings, context, season)

    assert canonical_landing.read_text() == "old landing"
    assert pd.read_parquet(canonical_raw).to_dict(orient="records") == [{"old": 1}]
    quarantine_files = list((settings.quarantine_root / context.run_id).rglob("response.json"))
    assert len(quarantine_files) == 1
    assert quarantine_files[0].read_text() == "new landing"


def test_call_with_retries_succeeds_after_failures(settings: Settings) -> None:
    calls: list[int] = []

    def fetch() -> str:
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("temporary")
        return "ok"

    assert run._call_with_retries(fetch, settings, "test fetch") == "ok"
    assert len(calls) == 3


def test_call_with_retries_raises_source_error(settings: Settings) -> None:
    def fetch() -> str:
        raise RuntimeError("permanent")

    with pytest.raises(SourceError, match="failed after 4 attempts"):
        run._call_with_retries(fetch, settings, "test fetch")


def test_write_manifest(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = make_teams_frame()
    payload = json.loads(frame.to_json(orient="records"))
    monkeypatch.setattr(run.teams, "fetch_teams", lambda: payload)
    context = make_context(settings)
    run.ingest_static_teams(settings, context)

    stored = run.write_manifest(context, "success")

    manifest_path = _local_path(settings.manifest_root, paths.manifest_key(context.run_id))
    assert stored.uri == str(manifest_path)
    manifest = json.loads(manifest_path.read_text())
    assert manifest["status"] == "success"
    assert manifest["storage_backend"] == "local"
    assert manifest["run_id"] == context.run_id
    assert manifest["source"] == "nba_api"
    assert manifest["entities"][0]["entity"] == "static_teams"
    assert manifest["entities"][0]["landing_uri"].endswith("teams.json")
    assert len(manifest["entities"]) == 1
