"""Raw ingestion orchestration."""

from __future__ import annotations

import logging
import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import nba_api
import pandas as pd

from pipelines import paths
from pipelines.config import Settings
from pipelines.errors import SourceError
from pipelines.metadata import add_metadata, utc_now_iso
from pipelines.sources import game_logs, players, teams
from pipelines.storage import (
    atomic_write_json,
    commit_staged,
    discard,
    stage_json,
    stage_parquet,
)
from pipelines.validation import (
    QualityReport,
    validate_player_game_logs,
    validate_static_players,
    validate_static_teams,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EntityResult:
    entity: str
    season: str | None
    rows: int
    games: int | None
    files_written: int
    bytes_written: int
    quality_checks: str
    warnings: list[str]
    landing_path: Path
    raw_path: Path

    def to_dict(self) -> dict[str, Any]:
        return {
            "entity": self.entity,
            "season": self.season,
            "rows": self.rows,
            "games": self.games,
            "files_written": self.files_written,
            "bytes_written": self.bytes_written,
            "quality_checks": self.quality_checks,
            "warnings": self.warnings,
            "landing_path": str(self.landing_path),
            "raw_path": str(self.raw_path),
        }


@dataclass
class RunContext:
    run_id: str
    started_at: str
    mode: str
    source_package_version: str
    entities: list[EntityResult] = field(default_factory=list)
    error: str | None = None

    @classmethod
    def create(cls, mode: str = "manual") -> RunContext:
        now = datetime.now(UTC)
        return cls(
            run_id=f"{now.strftime('%Y%m%dT%H%M%SZ')}-{uuid4().hex[:8]}",
            started_at=now.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            mode=mode,
            source_package_version=getattr(nba_api, "__version__", "unknown"),
        )

    def add(self, result: EntityResult) -> None:
        self.entities.append(result)


def _call_with_retries[T](
    fetch: Callable[[], T],
    settings: Settings,
    description: str,
) -> T:
    max_attempts = settings.max_retries + 1
    for attempt in range(1, max_attempts + 1):
        try:
            return fetch()
        except Exception as exc:
            if attempt >= max_attempts:
                raise SourceError(f"{description} failed after {attempt} attempts") from exc
            delay = settings.retry_backoff_seconds * (2 ** (attempt - 1))
            logger.warning(
                "%s failed on attempt %s/%s; retrying in %.1fs",
                description,
                attempt,
                max_attempts,
                delay,
            )
            if delay:
                time.sleep(delay)
    raise AssertionError("unreachable")


def _quarantine(
    settings: Settings,
    context: RunContext,
    entity: str,
    season: str | None,
    temp_path: Path,
) -> None:
    destination = (
        settings.quarantine_root
        / context.run_id
        / entity
        / (f"season={season}" if season else "_")
        / temp_path.name
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    os.replace(temp_path, destination)
    logger.warning("preserved failed landing payload at %s", destination)


def _ingest_entity(
    *,
    settings: Settings,
    context: RunContext,
    entity: str,
    endpoint: str,
    season: str | None,
    raw_payload: Any,
    frame: pd.DataFrame,
    validator: Callable[[pd.DataFrame], QualityReport],
    landing_path: Path,
    raw_path: Path,
) -> EntityResult:
    landing_temp: Path | None = None
    raw_temp: Path | None = None
    landing_committed = False
    raw_committed = False

    try:
        landing_temp = stage_json(landing_path, raw_payload)
        quality = validator(frame)
        enriched = add_metadata(
            frame,
            entity=entity,
            endpoint=endpoint,
            source_package_version=context.source_package_version,
            run_id=context.run_id,
            season=season,
            schema_version=settings.schema_version,
        )
        raw_temp = stage_parquet(raw_path, enriched)

        commit_staged(landing_temp, landing_path)
        landing_committed = True
        commit_staged(raw_temp, raw_path)
        raw_committed = True
    except Exception:
        if landing_temp is not None and not landing_committed:
            _quarantine(settings, context, entity, season, landing_temp)
        if raw_temp is not None and not raw_committed:
            discard(raw_temp)
        raise

    games = int(frame["GAME_ID"].nunique()) if "GAME_ID" in frame.columns else None
    result = EntityResult(
        entity=entity,
        season=season,
        rows=len(frame),
        games=games,
        files_written=2,
        bytes_written=landing_path.stat().st_size + raw_path.stat().st_size,
        quality_checks=quality.status,
        warnings=list(quality.warnings),
        landing_path=landing_path,
        raw_path=raw_path,
    )
    logger.info(
        "wrote %s rows to %s and %s",
        result.rows,
        landing_path,
        raw_path,
    )
    if result.warnings:
        logger.warning("quality warnings for %s: %s", entity, "; ".join(result.warnings))
    return result


def ingest_static_teams(settings: Settings, context: RunContext) -> EntityResult:
    payload = _call_with_retries(teams.fetch_teams, settings, "static teams fetch")
    frame = pd.DataFrame(payload)
    result = _ingest_entity(
        settings=settings,
        context=context,
        entity="static_teams",
        endpoint="static.teams.get_teams",
        season=None,
        raw_payload=payload,
        frame=frame,
        validator=validate_static_teams,
        landing_path=paths.static_teams_landing(settings),
        raw_path=paths.static_teams_raw(settings),
    )
    context.add(result)
    return result


def ingest_static_players(settings: Settings, context: RunContext) -> EntityResult:
    payload = _call_with_retries(players.fetch_players, settings, "static players fetch")
    frame = pd.DataFrame(payload)
    result = _ingest_entity(
        settings=settings,
        context=context,
        entity="static_players",
        endpoint="static.players.get_players",
        season=None,
        raw_payload=payload,
        frame=frame,
        validator=validate_static_players,
        landing_path=paths.static_players_landing(settings),
        raw_path=paths.static_players_raw(settings),
    )
    context.add(result)
    return result


def ingest_player_game_logs(
    settings: Settings,
    context: RunContext,
    season: str,
) -> EntityResult:
    raw_json, frame = _call_with_retries(
        lambda: game_logs.fetch_player_game_logs(season, settings.timeout_seconds),
        settings,
        f"player game logs fetch for {season}",
    )
    result = _ingest_entity(
        settings=settings,
        context=context,
        entity="player_game_logs",
        endpoint="LeagueGameFinder",
        season=season,
        raw_payload=raw_json,
        frame=frame,
        validator=lambda data: validate_player_game_logs(data, season),
        landing_path=paths.player_game_logs_landing(settings, season),
        raw_path=paths.player_game_logs_raw(settings, season),
    )
    context.add(result)
    return result


def write_manifest(settings: Settings, context: RunContext, status: str) -> Path:
    manifest_path = settings.manifest_root / f"{context.run_id}.json"
    payload = {
        "run_id": context.run_id,
        "source": "nba_api",
        "source_package_version": context.source_package_version,
        "mode": context.mode,
        "started_at": context.started_at,
        "finished_at": utc_now_iso(),
        "status": status,
        "error": context.error,
        "entities": [result.to_dict() for result in context.entities],
    }
    atomic_write_json(manifest_path, payload)
    logger.info("wrote run manifest to %s", manifest_path)
    return manifest_path
