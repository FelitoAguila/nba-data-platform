from __future__ import annotations

from pathlib import Path

import pytest

from pipelines.config import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        raw_root=tmp_path / "raw",
        landing_root=tmp_path / "landing",
        manifest_root=tmp_path / "manifests",
        quarantine_root=tmp_path / "quarantine",
        timeout_seconds=5,
        max_retries=3,
        retry_backoff_seconds=0.0,
        request_spacing_seconds=0.0,
        log_level="INFO",
        schema_version="1",
    )
