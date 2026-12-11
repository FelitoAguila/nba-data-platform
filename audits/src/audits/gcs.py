"""Read-only GCS helpers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from audits.config import Settings


@dataclass(frozen=True)
class GCSObject:
    name: str
    size: int


class GCSBucket:
    """Read-only wrapper around a GCS bucket."""

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self.bucket_name = settings.require_bucket()
        self.prefix = settings.prefix
        if client is None:
            from google.cloud import storage

            client = storage.Client(project=settings.project)
        self._client = client
        self._bucket = client.bucket(self.bucket_name)

    def object_name(self, zone: str, key: str) -> str:
        parts = [part for part in (self.prefix, zone, key) if part]
        return "/".join(parts)

    def uri(self, name: str) -> str:
        return f"gs://{self.bucket_name}/{name}"

    def list_all(self) -> list[GCSObject]:
        prefix = f"{self.prefix}/" if self.prefix else None
        return [
            GCSObject(name=blob.name, size=int(blob.size or 0))
            for blob in self._client.list_blobs(self.bucket_name, prefix=prefix)
        ]

    def read_bytes(self, name: str) -> bytes:
        return self._bucket.blob(name).download_as_bytes()

    def read_json(self, name: str) -> Any:
        return json.loads(self.read_bytes(name))
