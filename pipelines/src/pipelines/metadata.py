"""Raw metadata enrichment."""

from __future__ import annotations

from datetime import UTC, datetime

import pandas as pd

from pipelines.errors import MetadataError

METADATA_COLUMNS = (
    "_source",
    "_entity",
    "_endpoint",
    "_source_package_version",
    "_ingested_at",
    "_run_id",
    "_season_requested",
    "_schema_version",
)


def utc_now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def add_metadata(
    frame: pd.DataFrame,
    *,
    entity: str,
    endpoint: str,
    source_package_version: str,
    run_id: str,
    season: str | None,
    schema_version: str,
    ingested_at: str | None = None,
) -> pd.DataFrame:
    """Return a copy with ingestion metadata columns appended."""
    collisions = sorted(set(frame.columns) & set(METADATA_COLUMNS))
    if collisions:
        raise MetadataError(f"source frame already has metadata columns: {collisions}")

    metadata = {
        "_source": "nba_api",
        "_entity": entity,
        "_endpoint": endpoint,
        "_source_package_version": source_package_version,
        "_ingested_at": ingested_at or utc_now_iso(),
        "_run_id": run_id,
        "_season_requested": season,
        "_schema_version": schema_version,
    }

    enriched = frame.copy()
    for column, value in metadata.items():
        enriched[column] = value
    return enriched
