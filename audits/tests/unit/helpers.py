from __future__ import annotations

import json
from io import BytesIO
from typing import Any

import pandas as pd

from audits import layout
from audits.config import Settings
from audits.gcs import GCSBucket


class FakeBlob:
    def __init__(self, name: str, data: bytes = b"") -> None:
        self.name = name
        self.data = data

    @property
    def size(self) -> int:
        return len(self.data)

    def download_as_bytes(self) -> bytes:
        return self.data


class FakeBucket:
    def __init__(self) -> None:
        self.blobs: dict[str, FakeBlob] = {}

    def blob(self, name: str) -> FakeBlob:
        return self.blobs.setdefault(name, FakeBlob(name))


class FakeClient:
    def __init__(self) -> None:
        self.buckets: dict[str, FakeBucket] = {}

    def bucket(self, name: str) -> FakeBucket:
        return self.buckets.setdefault(name, FakeBucket())

    def list_blobs(self, bucket_name: str, prefix: str | None = None) -> list[FakeBlob]:
        bucket = self.bucket(bucket_name)
        blobs = sorted(bucket.blobs.values(), key=lambda blob: blob.name)
        if prefix is None:
            return blobs
        return [blob for blob in blobs if blob.name.startswith(prefix)]


def put_json(client: FakeClient, settings: Settings, name: str, payload: Any) -> None:
    full_name = f"{settings.prefix}/{name}" if settings.prefix else name
    client.bucket(settings.require_bucket()).blob(full_name).data = json.dumps(payload).encode()


def put_parquet(client: FakeClient, settings: Settings, name: str, frame: pd.DataFrame) -> None:
    buffer = BytesIO()
    frame.to_parquet(buffer, index=False)
    full_name = f"{settings.prefix}/{name}" if settings.prefix else name
    client.bucket(settings.require_bucket()).blob(full_name).data = buffer.getvalue()


def put_landing_json(
    client: FakeClient,
    settings: Settings,
    key: str,
    payload: Any,
) -> None:
    put_json(client, settings, f"{layout.LANDING}/{key}", payload)


def put_raw_parquet(
    client: FakeClient,
    settings: Settings,
    key: str,
    frame: pd.DataFrame,
) -> None:
    put_parquet(client, settings, f"{layout.RAW}/{key}", frame)


def make_teams_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": 1_610_612_737 + index,
                "full_name": f"Team {index}",
                "abbreviation": f"T{index:02d}",
            }
            for index in range(1, 31)
        ]
    )


def make_players_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"id": 100 + index, "full_name": f"Player {index}", "is_active": True}
            for index in range(4)
        ]
    )


def make_game_logs_frame(season: str, teams: pd.DataFrame, players: pd.DataFrame) -> pd.DataFrame:
    team_id = int(teams.iloc[0]["id"])
    team_name = str(teams.iloc[0]["full_name"])
    rows = []
    for offset, player_id in enumerate(players["id"].head(2).tolist()):
        rows.append(
            {
                "SEASON_ID": "2" + season[:4],
                "PLAYER_ID": int(player_id),
                "TEAM_ID": team_id,
                "TEAM_NAME": team_name,
                "GAME_ID": f"002{season[:4]}{offset:04d}",
                "GAME_DATE": f"{season[:4]}-11-{20 + offset:02d}",
                "MATCHUP": "T01 vs. T02",
                "_source": "nba_api",
                "_entity": "player_game_logs",
                "_endpoint": "LeagueGameFinder",
                "_source_package_version": "1.12.0",
                "_ingested_at": "2026-12-10T00:00:00Z",
                "_run_id": "run-1",
                "_season_requested": season,
                "_schema_version": "1",
            }
        )
    return pd.DataFrame(rows)


def populate_valid_dataset(
    client: FakeClient,
    settings: Settings,
    seasons: list[str],
) -> dict[str, Any]:
    bucket = GCSBucket(settings, client=client)
    teams = make_teams_frame()
    players = make_players_frame()

    put_landing_json(
        client,
        settings,
        layout.static_teams_landing_key(),
        json.loads(teams.to_json(orient="records")),
    )
    put_raw_parquet(client, settings, layout.static_teams_raw_key(), teams)
    put_landing_json(
        client,
        settings,
        layout.static_players_landing_key(),
        json.loads(players.to_json(orient="records")),
    )
    put_raw_parquet(client, settings, layout.static_players_raw_key(), players)

    entities = [
        {
            "entity": "static_teams",
            "season": None,
            "rows": len(teams),
            "games": None,
            "files_written": 2,
            "bytes_written": 1,
            "quality_checks": "passed",
            "warnings": [],
            "landing_uri": bucket.uri(
                bucket.object_name(layout.LANDING, layout.static_teams_landing_key())
            ),
            "raw_uri": bucket.uri(bucket.object_name(layout.RAW, layout.static_teams_raw_key())),
        },
        {
            "entity": "static_players",
            "season": None,
            "rows": len(players),
            "games": None,
            "files_written": 2,
            "bytes_written": 1,
            "quality_checks": "passed",
            "warnings": [],
            "landing_uri": bucket.uri(
                bucket.object_name(layout.LANDING, layout.static_players_landing_key())
            ),
            "raw_uri": bucket.uri(bucket.object_name(layout.RAW, layout.static_players_raw_key())),
        },
    ]

    for season in seasons:
        frame = make_game_logs_frame(season, teams, players)
        put_landing_json(
            client,
            settings,
            layout.game_logs_landing_key(season),
            {"resultSets": [{"rowSet": [[] for _ in range(len(frame))]}]},
        )
        put_raw_parquet(client, settings, layout.game_logs_raw_key(season), frame)
        entities.append(
            {
                "entity": "player_game_logs",
                "season": season,
                "rows": len(frame),
                "games": 1,
                "files_written": 2,
                "bytes_written": 1,
                "quality_checks": "passed",
                "warnings": [],
                "landing_uri": bucket.uri(
                    bucket.object_name(layout.LANDING, layout.game_logs_landing_key(season))
                ),
                "raw_uri": bucket.uri(
                    bucket.object_name(layout.RAW, layout.game_logs_raw_key(season))
                ),
            }
        )

    manifest = {
        "run_id": "run-1",
        "source": "nba_api",
        "source_package_version": "1.12.0",
        "storage_backend": "gcs",
        "mode": "manual",
        "started_at": "2026-12-10T00:00:00Z",
        "finished_at": "2026-12-10T00:01:00Z",
        "status": "success",
        "error": None,
        "entities": entities,
    }
    put_json(client, settings, f"{layout.MANIFESTS}/run-1.json", manifest)
    return manifest
