from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from pipelines.storage import atomic_write_json, commit_staged, stage_json, stage_parquet


def test_stage_json_commit_replaces_destination(tmp_path: Path) -> None:
    destination = tmp_path / "nested" / "teams.json"

    temp_path = stage_json(destination, {"ok": True})
    assert temp_path.exists()
    assert not destination.exists()

    commit_staged(temp_path, destination)

    assert not temp_path.exists()
    assert json.loads(destination.read_text()) == {"ok": True}


def test_stage_json_accepts_raw_string(tmp_path: Path) -> None:
    destination = tmp_path / "response.json"
    raw = '{"rows": 1}'

    commit_staged(stage_json(destination, raw), destination)

    assert destination.read_text() == raw


def test_stage_parquet_commit(tmp_path: Path) -> None:
    destination = tmp_path / "teams.parquet"
    frame = pd.DataFrame([{"id": 1, "name": "Team"}])

    commit_staged(stage_parquet(destination, frame), destination)

    assert pd.read_parquet(destination).to_dict(orient="records") == [{"id": 1, "name": "Team"}]


def test_atomic_write_json(tmp_path: Path) -> None:
    destination = tmp_path / "manifest.json"

    atomic_write_json(destination, {"run_id": "abc"})

    assert json.loads(destination.read_text()) == {"run_id": "abc"}
