from __future__ import annotations

import json

from helpers import (
    FakeClient,
    make_game_logs_frame,
    make_players_frame,
    make_teams_frame,
    populate_valid_dataset,
    put_landing_json,
    put_raw_parquet,
)

from audits import layout
from audits.audit import run_audit
from audits.config import Settings
from audits.gcs import GCSBucket

SEASONS = ["2024-25", "2025-26"]


def make_bucket(settings: Settings, client: FakeClient) -> GCSBucket:
    return GCSBucket(settings, client=client)


def test_quick_audit_passes_for_valid_dataset(settings: Settings) -> None:
    client = FakeClient()
    populate_valid_dataset(client, settings, SEASONS)

    report = run_audit(make_bucket(settings, client), deep=False, seasons=SEASONS)

    assert report.status == "pass"
    assert report.manifest_count == 1
    assert report.object_counts["landing"] == 4
    assert report.object_counts["raw"] == 4


def test_quick_audit_reports_missing_raw_object(settings: Settings) -> None:
    client = FakeClient()
    populate_valid_dataset(client, settings, SEASONS)
    client.bucket("test-bucket").blobs.pop(f"raw/{layout.game_logs_raw_key(SEASONS[0])}")

    report = run_audit(make_bucket(settings, client), deep=False, seasons=SEASONS)

    assert report.status == "fail"
    assert any(issue.code == "object_missing" for issue in report.errors)


def test_quick_audit_reports_missing_manifest(settings: Settings) -> None:
    client = FakeClient()
    populate_valid_dataset(client, settings, SEASONS)
    client.bucket("test-bucket").blobs.pop("manifests/run-1.json")

    report = run_audit(make_bucket(settings, client), deep=False, seasons=SEASONS)

    assert report.status == "fail"
    assert any(issue.code == "manifest_missing" for issue in report.errors)


def test_quick_audit_warns_on_quarantine(settings: Settings) -> None:
    client = FakeClient()
    populate_valid_dataset(client, settings, SEASONS)
    client.bucket("test-bucket").blob("quarantine/run-1/failed.json").data = b"{}"

    report = run_audit(make_bucket(settings, client), deep=False, seasons=SEASONS)

    assert report.status == "warn"
    assert any(issue.code == "quarantine_objects" for issue in report.warnings)


def test_deep_audit_passes_for_valid_dataset(settings: Settings) -> None:
    client = FakeClient()
    populate_valid_dataset(client, settings, SEASONS)

    report = run_audit(make_bucket(settings, client), deep=True, seasons=SEASONS)

    assert report.status == "pass"
    assert len(report.seasons) == 2
    assert report.static_rows["static_teams"] == {"landing_rows": 30, "raw_rows": 30}
    assert all(season.landing_rows == season.raw_rows for season in report.seasons)


def test_deep_audit_reports_landing_raw_mismatch(settings: Settings) -> None:
    client = FakeClient()
    populate_valid_dataset(client, settings, SEASONS)
    put_landing_json(
        client,
        settings,
        layout.game_logs_landing_key(SEASONS[0]),
        {"resultSets": [{"rowSet": [[] for _ in range(99)]}]},
    )

    report = run_audit(make_bucket(settings, client), deep=True, seasons=SEASONS)

    assert report.status == "fail"
    assert any(issue.code == "season_row_mismatch" for issue in report.errors)


def test_deep_audit_reports_duplicate_keys(settings: Settings) -> None:
    client = FakeClient()
    teams = make_teams_frame()
    players = make_players_frame()
    frame = make_game_logs_frame(SEASONS[0], teams, players)
    frame.loc[1, "GAME_ID"] = frame.loc[0, "GAME_ID"]
    frame.loc[1, "PLAYER_ID"] = frame.loc[0, "PLAYER_ID"]
    populate_valid_dataset(client, settings, SEASONS)
    put_raw_parquet(client, settings, layout.game_logs_raw_key(SEASONS[0]), frame)

    report = run_audit(make_bucket(settings, client), deep=True, seasons=SEASONS)

    assert report.status == "fail"
    assert any(issue.code == "season_duplicate_keys" for issue in report.errors)


def test_deep_audit_reports_bad_season_id_and_date(settings: Settings) -> None:
    client = FakeClient()
    teams = make_teams_frame()
    players = make_players_frame()
    frame = make_game_logs_frame(SEASONS[0], teams, players)
    frame.loc[0, "SEASON_ID"] = "21999"
    frame.loc[1, "GAME_DATE"] = "not-a-date"
    populate_valid_dataset(client, settings, SEASONS)
    put_raw_parquet(client, settings, layout.game_logs_raw_key(SEASONS[0]), frame)

    report = run_audit(make_bucket(settings, client), deep=True, seasons=SEASONS)

    assert report.status == "fail"
    assert any(issue.code == "season_id_mismatch" for issue in report.errors)
    assert any(issue.code == "date_parse" for issue in report.errors)


def test_deep_audit_warns_on_missing_static_player(settings: Settings) -> None:
    client = FakeClient()
    populate_valid_dataset(client, settings, SEASONS)
    players = make_players_frame().head(1)
    put_landing_json(
        client,
        settings,
        layout.static_players_landing_key(),
        json.loads(players.to_json(orient="records")),
    )
    put_raw_parquet(client, settings, layout.static_players_raw_key(), players)

    report = run_audit(make_bucket(settings, client), deep=True, seasons=SEASONS)

    assert report.status == "warn"
    assert any(issue.code == "missing_static_players" for issue in report.warnings)


def test_audit_supports_prefix(settings: Settings) -> None:
    prefixed = Settings(bucket=settings.bucket, prefix="dev", project=settings.project)
    client = FakeClient()
    populate_valid_dataset(client, prefixed, SEASONS)

    report = run_audit(make_bucket(prefixed, client), deep=False, seasons=SEASONS)

    assert report.status == "pass"
    assert report.prefix == "dev"


def test_deep_audit_reads_json_from_manifest_uri(settings: Settings) -> None:
    client = FakeClient()
    manifest = populate_valid_dataset(client, settings, SEASONS)
    client.bucket("test-bucket").blob("manifests/run-1.json").data = json.dumps(
        {**manifest, "status": "failed"}
    ).encode()

    report = run_audit(make_bucket(settings, client), deep=False, seasons=SEASONS)

    assert report.status == "fail"
    assert any(issue.code == "manifest_status" for issue in report.errors)
