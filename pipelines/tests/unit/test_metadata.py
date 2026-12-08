from __future__ import annotations

import pandas as pd
import pytest

from pipelines.errors import MetadataError
from pipelines.metadata import METADATA_COLUMNS, add_metadata


def test_add_metadata_appends_expected_columns() -> None:
    frame = pd.DataFrame([{"id": 1}])

    enriched = add_metadata(
        frame,
        entity="static_teams",
        endpoint="static.teams.get_teams",
        source_package_version="1.2.3",
        run_id="run-1",
        season=None,
        schema_version="1",
        ingested_at="2026-11-24T10:00:00Z",
    )

    assert list(frame.columns) == ["id"]
    assert set(METADATA_COLUMNS).issubset(enriched.columns)
    assert enriched.loc[0, "_source"] == "nba_api"
    assert enriched.loc[0, "_entity"] == "static_teams"
    assert enriched.loc[0, "_source_package_version"] == "1.2.3"
    assert enriched.loc[0, "_run_id"] == "run-1"
    assert enriched.loc[0, "_ingested_at"] == "2026-11-24T10:00:00Z"


def test_add_metadata_rejects_collisions() -> None:
    frame = pd.DataFrame([{"id": 1, "_source": "bad"}])

    with pytest.raises(MetadataError, match="_source"):
        add_metadata(
            frame,
            entity="static_teams",
            endpoint="static.teams.get_teams",
            source_package_version="1.2.3",
            run_id="run-1",
            season=None,
            schema_version="1",
        )
