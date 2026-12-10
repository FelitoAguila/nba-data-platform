"""Local and GCS storage backends."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Protocol

import pandas as pd

from pipelines import paths
from pipelines.config import Settings
from pipelines.storage import commit_staged, stage_json, stage_parquet

LANDING = "landing"
RAW = "raw"
MANIFESTS = "manifests"
QUARANTINE = "quarantine"

JSON_CONTENT_TYPE = "application/json"
PARQUET_CONTENT_TYPE = "application/vnd.apache.parquet"


@dataclass(frozen=True)
class StoredObject:
    uri: str
    bytes_written: int


class StorageBackend(Protocol):
    backend_name: str

    def write_json(self, zone: str, key: str, payload: Any) -> StoredObject: ...

    def write_parquet(self, zone: str, key: str, frame: pd.DataFrame) -> StoredObject: ...

    def write_manifest(self, run_id: str, payload: Any) -> StoredObject: ...

    def write_quarantine(
        self,
        run_id: str,
        entity: str,
        season: str | None,
        filename: str,
        payload: Any,
    ) -> StoredObject: ...


class LocalStorage:
    """Filesystem storage using the existing atomic local writer."""

    backend_name = "local"

    def __init__(self, settings: Settings) -> None:
        self._roots = {
            LANDING: settings.landing_root,
            RAW: settings.raw_root,
            MANIFESTS: settings.manifest_root,
            QUARANTINE: settings.quarantine_root,
        }

    def _path(self, zone: str, key: str) -> Path:
        return self._roots[zone] / Path(*key.split("/"))

    def write_json(self, zone: str, key: str, payload: Any) -> StoredObject:
        destination = self._path(zone, key)
        temp_path = stage_json(destination, payload)
        commit_staged(temp_path, destination)
        return StoredObject(uri=str(destination), bytes_written=destination.stat().st_size)

    def write_parquet(self, zone: str, key: str, frame: pd.DataFrame) -> StoredObject:
        destination = self._path(zone, key)
        temp_path = stage_parquet(destination, frame)
        commit_staged(temp_path, destination)
        return StoredObject(uri=str(destination), bytes_written=destination.stat().st_size)

    def write_manifest(self, run_id: str, payload: Any) -> StoredObject:
        return self.write_json(MANIFESTS, paths.manifest_key(run_id), payload)

    def write_quarantine(
        self,
        run_id: str,
        entity: str,
        season: str | None,
        filename: str,
        payload: Any,
    ) -> StoredObject:
        key = paths.quarantine_key(run_id, entity, season, filename)
        return self.write_json(QUARANTINE, key, payload)


class GCSStorage:
    """Google Cloud Storage backend using Application Default Credentials."""

    backend_name = "gcs"

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        if not settings.gcs_bucket:
            raise ValueError("gcs_bucket is required for GCS storage")
        if client is None:
            from google.cloud import storage

            client = storage.Client(project=settings.gcs_project)
        self._client = client
        self._bucket_name = settings.gcs_bucket
        self._bucket = client.bucket(settings.gcs_bucket)
        self._prefix = settings.gcs_prefix

    def _blob_name(self, zone: str, key: str) -> str:
        parts = [part for part in (self._prefix, zone, key) if part]
        return "/".join(parts)

    def _uri(self, blob_name: str) -> str:
        return f"gs://{self._bucket_name}/{blob_name}"

    def _upload(self, blob_name: str, temp_path: Path, content_type: str) -> StoredObject:
        blob = self._bucket.blob(blob_name)
        blob.upload_from_filename(str(temp_path), content_type=content_type)
        size = int(blob.size if blob.size is not None else temp_path.stat().st_size)
        return StoredObject(uri=self._uri(blob_name), bytes_written=size)

    def write_json(self, zone: str, key: str, payload: Any) -> StoredObject:
        with TemporaryDirectory(prefix="pipelines-gcs-") as temp_dir:
            temp_path = stage_json(Path(temp_dir) / "payload.json", payload)
            return self._upload(
                self._blob_name(zone, key),
                temp_path,
                JSON_CONTENT_TYPE,
            )

    def write_parquet(self, zone: str, key: str, frame: pd.DataFrame) -> StoredObject:
        with TemporaryDirectory(prefix="pipelines-gcs-") as temp_dir:
            temp_path = stage_parquet(Path(temp_dir) / "payload.parquet", frame)
            return self._upload(
                self._blob_name(zone, key),
                temp_path,
                PARQUET_CONTENT_TYPE,
            )

    def write_manifest(self, run_id: str, payload: Any) -> StoredObject:
        return self.write_json(MANIFESTS, paths.manifest_key(run_id), payload)

    def write_quarantine(
        self,
        run_id: str,
        entity: str,
        season: str | None,
        filename: str,
        payload: Any,
    ) -> StoredObject:
        key = paths.quarantine_key(run_id, entity, season, filename)
        return self.write_json(QUARANTINE, key, payload)


def get_storage(settings: Settings) -> StorageBackend:
    if settings.storage_backend == "gcs":
        return GCSStorage(settings)
    return LocalStorage(settings)
