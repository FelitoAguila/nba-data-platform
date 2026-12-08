"""Atomic local file staging and replacement."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd

from pipelines.errors import StorageError


def _temporary_path(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    return path.with_name(f".{path.name}.{uuid4().hex}.tmp")


def stage_json(path: Path, payload: Any) -> Path:
    """Write JSON to a temporary file next to the destination."""
    temp_path = _temporary_path(path)
    try:
        if isinstance(payload, str):
            temp_path.write_text(payload, encoding="utf-8")
        else:
            with temp_path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
    except (OSError, TypeError, ValueError) as exc:
        temp_path.unlink(missing_ok=True)
        raise StorageError(f"could not stage JSON for {path}") from exc
    return temp_path


def stage_parquet(path: Path, frame: pd.DataFrame) -> Path:
    """Write Parquet to a temporary file next to the destination."""
    temp_path = _temporary_path(path)
    try:
        frame.to_parquet(temp_path, index=False)
    except Exception as exc:
        temp_path.unlink(missing_ok=True)
        raise StorageError(f"could not stage Parquet for {path}") from exc
    return temp_path


def commit_staged(temp_path: Path, destination: Path) -> None:
    """Atomically replace ``destination`` with ``temp_path``."""
    try:
        os.replace(temp_path, destination)
    except OSError as exc:
        raise StorageError(f"could not replace {destination}") from exc


def discard(path: Path) -> None:
    path.unlink(missing_ok=True)


def atomic_write_json(path: Path, payload: Any) -> None:
    temp_path = stage_json(path, payload)
    commit_staged(temp_path, path)
