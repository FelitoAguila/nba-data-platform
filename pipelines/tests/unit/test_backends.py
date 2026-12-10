from __future__ import annotations

from dataclasses import replace
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest

from pipelines import backends
from pipelines.backends import GCSStorage, LocalStorage, get_storage
from pipelines.config import Settings


class FakeBlob:
    def __init__(self, name: str) -> None:
        self.name = name
        self.content: bytes | None = None
        self.content_type: str | None = None
        self.size: int | None = None

    def upload_from_filename(self, filename: str, content_type: str | None = None) -> None:
        self.content = Path(filename).read_bytes()
        self.content_type = content_type
        self.size = len(self.content)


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


@pytest.fixture
def gcs_settings(settings: Settings) -> Settings:
    return replace(
        settings,
        storage_backend="gcs",
        gcs_bucket="test-bucket",
        gcs_prefix="dev",
        gcs_project="test-project",
    )


@pytest.fixture
def fake_client() -> FakeClient:
    return FakeClient()


def test_get_storage_returns_local_by_default(settings: Settings) -> None:
    assert isinstance(get_storage(settings), LocalStorage)


def test_get_storage_returns_gcs_when_configured(
    gcs_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    marker = object()
    monkeypatch.setattr(backends, "GCSStorage", lambda current_settings: marker)

    assert get_storage(gcs_settings) is marker


def test_gcs_storage_requires_bucket(settings: Settings) -> None:
    with pytest.raises(ValueError, match="gcs_bucket"):
        GCSStorage(settings)


def test_gcs_write_json_uploads_prefixed_object(
    gcs_settings: Settings,
    fake_client: FakeClient,
) -> None:
    storage = GCSStorage(gcs_settings, client=fake_client)

    stored = storage.write_json(
        backends.LANDING,
        "nba_api/static_teams/teams.json",
        {"ok": True},
    )

    blob = fake_client.buckets["test-bucket"].blobs["dev/landing/nba_api/static_teams/teams.json"]
    assert stored.uri == "gs://test-bucket/dev/landing/nba_api/static_teams/teams.json"
    assert stored.bytes_written == len(blob.content or b"")
    assert blob.content_type == backends.JSON_CONTENT_TYPE
    assert b'"ok": true' in (blob.content or b"")


def test_gcs_write_json_preserves_raw_string(
    gcs_settings: Settings,
    fake_client: FakeClient,
) -> None:
    storage = GCSStorage(gcs_settings, client=fake_client)
    raw = '{"resultSets": []}'

    storage.write_json(backends.LANDING, "response.json", raw)

    blob = fake_client.buckets["test-bucket"].blobs["dev/landing/response.json"]
    assert blob.content == raw.encode()


def test_gcs_write_parquet_uploads_prefixed_object(
    gcs_settings: Settings,
    fake_client: FakeClient,
) -> None:
    storage = GCSStorage(gcs_settings, client=fake_client)
    frame = pd.DataFrame([{"id": 1, "name": "Team"}])

    stored = storage.write_parquet(
        backends.RAW,
        "nba_api/static_teams/teams.parquet",
        frame,
    )

    blob = fake_client.buckets["test-bucket"].blobs["dev/raw/nba_api/static_teams/teams.parquet"]
    assert stored.uri.startswith("gs://test-bucket/dev/raw/")
    assert blob.content_type == backends.PARQUET_CONTENT_TYPE
    assert pd.read_parquet(BytesIO(blob.content or b"")).to_dict(orient="records") == [
        {"id": 1, "name": "Team"}
    ]


def test_gcs_write_manifest_and_quarantine(
    gcs_settings: Settings,
    fake_client: FakeClient,
) -> None:
    storage = GCSStorage(gcs_settings, client=fake_client)

    manifest = storage.write_manifest("run-1", {"run_id": "run-1"})
    quarantine = storage.write_quarantine(
        "run-1",
        "player_game_logs",
        "2026-27",
        "response.json",
        "failed",
    )

    assert manifest.uri == "gs://test-bucket/dev/manifests/run-1.json"
    assert (
        quarantine.uri == "gs://test-bucket/dev/quarantine/run-1/player_game_logs/"
        "season=2026-27/response.json"
    )
