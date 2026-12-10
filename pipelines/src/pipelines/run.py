"""Raw ingestion orchestration."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Any
from uuid import uuid4

import nba_api
import pandas as pd

from pipelines import paths
from pipelines.backends import LANDING, RAW, StorageBackend, StoredObject
from pipelines.config import Settings
from pipelines.errors import SourceError
from pipelines.metadata import add_metadata, utc_now_iso
from pipelines.sources import game_logs, players, teams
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
    landing_uri: str
    raw_uri: str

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
            "landing_uri": self.landing_uri,
            "raw_uri": self.raw_uri,
        }


@dataclass
class RunContext:
    run_id: str
    started_at: str
    mode: str
    source_package_version: str
    storage: StorageBackend
    entities: list[EntityResult] = field(default_factory=list)
    error: str | None = None

    @classmethod
    def create(cls, storage: StorageBackend, mode: str = "manual") -> RunContext:
        now = datetime.now(UTC)
        return cls(
            run_id=f"{now.strftime('%Y%m%dT%H%M%SZ')}-{uuid4().hex[:8]}",
            started_at=now.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            mode=mode,
            source_package_version=getattr(nba_api, "__version__", "unknown"),
            storage=storage,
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


def _quarantine_payload(
    *,
    context: RunContext,
    entity: str,
    season: str | None,
    landing_key: str,
    payload: Any,
) -> None:
    try:
        stored = context.storage.write_quarantine(
            context.run_id,
            entity,
            season,
            PurePosixPath(landing_key).name,
            payload,
        )
    except Exception:
        logger.exception("could not preserve failed landing payload for %s", entity)
        return
    logger.warning("preserved failed landing payload at %s", stored.uri)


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
    landing_key: str,
    raw_key: str,
) -> EntityResult:
    try:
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
    except Exception:
        _quarantine_payload(
            context=context,
            entity=entity,
            season=season,
            landing_key=landing_key,
            payload=raw_payload,
        )
        raise

    landing = context.storage.write_json(LANDING, landing_key, raw_payload)
    raw = context.storage.write_parquet(RAW, raw_key, enriched)

    games = int(frame["GAME_ID"].nunique()) if "GAME_ID" in frame.columns else None
    result = EntityResult(
        entity=entity,
        season=season,
        rows=len(frame),
        games=games,
        files_written=2,
        bytes_written=landing.bytes_written + raw.bytes_written,
        quality_checks=quality.status,
        warnings=list(quality.warnings),
        landing_uri=landing.uri,
        raw_uri=raw.uri,
    )
    logger.info("wrote %s rows to %s and %s", result.rows, landing.uri, raw.uri)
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
        landing_key=paths.static_teams_landing_key(),
        raw_key=paths.static_teams_raw_key(),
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
        landing_key=paths.static_players_landing_key(),
        raw_key=paths.static_players_raw_key(),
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
        landing_key=paths.player_game_logs_landing_key(season),
        raw_key=paths.player_game_logs_raw_key(season),
    )
    context.add(result)
    return result


def write_manifest(context: RunContext, status: str) -> StoredObject:
    payload = {
        "run_id": context.run_id,
        "source": "nba_api",
        "source_package_version": context.source_package_version,
        "storage_backend": context.storage.backend_name,
        "mode": context.mode,
        "started_at": context.started_at,
        "finished_at": utc_now_iso(),
        "status": status,
        "error": context.error,
        "entities": [result.to_dict() for result in context.entities],
    }
    stored = context.storage.write_manifest(context.run_id, payload)
    logger.info("wrote run manifest to %s", stored.uri)
    return stored
