"""GCS dataset audit checks."""

from __future__ import annotations

from io import BytesIO
from typing import Any

import pandas as pd

from audits import layout
from audits.gcs import GCSBucket, GCSObject
from audits.models import AuditReport, SeasonSummary

REQUIRED_GAME_LOG_COLUMNS = {
    "SEASON_ID",
    "PLAYER_ID",
    "TEAM_ID",
    "GAME_ID",
    "GAME_DATE",
    "MATCHUP",
}
METADATA_COLUMNS = {
    "_source",
    "_entity",
    "_endpoint",
    "_source_package_version",
    "_ingested_at",
    "_run_id",
    "_season_requested",
    "_schema_version",
}


def _zone_of(name: str, prefix: str) -> str | None:
    if prefix:
        expected = f"{prefix}/"
        if not name.startswith(expected):
            return None
        name = name[len(expected) :]
    first = name.split("/", 1)[0] if "/" in name else name
    return first if first in layout.ZONES else None


def _relative_name(name: str, prefix: str) -> str:
    if prefix and name.startswith(f"{prefix}/"):
        return name[len(prefix) + 1 :]
    return name


def _landing_row_count(payload: Any) -> int:
    if isinstance(payload, list):
        return len(payload)
    if isinstance(payload, dict):
        result_sets = payload.get("resultSets", [])
        return sum(len(result_set.get("rowSet", [])) for result_set in result_sets)
    return 0


def _read_manifest(bucket: GCSBucket, name: str) -> dict[str, Any]:
    payload = bucket.read_json(name)
    return payload if isinstance(payload, dict) else {}


def _select_manifests(
    manifest_names: list[str],
    selection: str,
) -> list[str]:
    names = sorted(manifest_names)
    if selection == "all":
        return names
    if selection == "latest":
        return names[-1:] if names else []
    matches = [
        name
        for name in names
        if name == selection or name.endswith(f"/{selection}.json") or name == f"{selection}.json"
    ]
    return matches


def _uri_to_object_name(uri: str, bucket_name: str) -> str | None:
    prefix = f"gs://{bucket_name}/"
    if uri.startswith(prefix):
        return uri[len(prefix) :]
    return None


def _audit_manifests(
    bucket: GCSBucket,
    report: AuditReport,
    manifest_names: list[str],
    object_names: set[str],
    selection: str,
) -> None:
    selected = _select_manifests(manifest_names, selection)
    if not selected:
        report.add("error", "manifest_missing", f"no manifest matched {selection!r}")
        return

    for name in selected:
        try:
            manifest = _read_manifest(bucket, name)
        except Exception as exc:
            report.add("error", "manifest_unreadable", f"{name}: {exc}")
            continue

        if not manifest:
            report.add("error", "manifest_invalid", f"{name} is not a JSON object")
            continue

        status = manifest.get("status")
        if status != "success":
            severity = "warning" if selection == "all" else "error"
            report.add(severity, "manifest_status", f"{name} has status {status!r}")

        if manifest.get("storage_backend") != "gcs":
            report.add(
                "error",
                "manifest_backend",
                f"{name} has storage_backend {manifest.get('storage_backend')!r}",
            )

        entities = manifest.get("entities")
        if not isinstance(entities, list) or not entities:
            report.add("error", "manifest_entities", f"{name} has no entities")
            continue

        for entity in entities:
            if not isinstance(entity, dict):
                report.add("error", "manifest_entity_invalid", f"{name} has an invalid entity")
                continue
            label = f"{entity.get('entity')}:{entity.get('season') or '-'}"
            for field in ("landing_uri", "raw_uri"):
                uri = entity.get(field)
                if not isinstance(uri, str):
                    report.add("error", "manifest_uri", f"{label} is missing {field}")
                    continue
                object_name = _uri_to_object_name(uri, bucket.bucket_name)
                if object_name is None:
                    report.add("error", "manifest_uri", f"{label} has invalid {field}: {uri}")
                elif object_name not in object_names:
                    report.add("error", "manifest_uri_missing", f"{label} {field} does not exist")
            warnings = entity.get("warnings")
            if warnings:
                report.add("warning", "data_warning", f"{label} has quality warnings: {warnings}")


def _audit_inventory(
    bucket: GCSBucket,
    report: AuditReport,
    objects: list[GCSObject],
    seasons: list[str],
) -> set[str]:
    names = {obj.name for obj in objects}
    inventory = {zone: set() for zone in layout.ZONES}
    for obj in objects:
        zone = _zone_of(obj.name, bucket.prefix)
        if zone is None:
            report.add(
                "warning",
                "unexpected_object",
                f"unexpected object outside known zones: {obj.name}",
            )
            continue
        inventory[zone].add(obj.name)
        report.object_counts[zone] = report.object_counts.get(zone, 0) + 1
        report.object_bytes[zone] = report.object_bytes.get(zone, 0) + obj.size

    expected = {
        layout.LANDING: {
            bucket.object_name(layout.LANDING, layout.static_teams_landing_key()),
            bucket.object_name(layout.LANDING, layout.static_players_landing_key()),
            *(
                bucket.object_name(layout.LANDING, layout.game_logs_landing_key(season))
                for season in seasons
            ),
        },
        layout.RAW: {
            bucket.object_name(layout.RAW, layout.static_teams_raw_key()),
            bucket.object_name(layout.RAW, layout.static_players_raw_key()),
            *(
                bucket.object_name(layout.RAW, layout.game_logs_raw_key(season))
                for season in seasons
            ),
        },
    }

    for zone, expected_names in expected.items():
        missing = sorted(expected_names - inventory[zone])
        for name in missing:
            report.add("error", "object_missing", f"missing {name}")
        unexpected = sorted(inventory[zone] - expected_names)
        for name in unexpected:
            report.add("warning", "unexpected_object", f"unexpected object in {zone}: {name}")

    quarantine = inventory[layout.QUARANTINE]
    if quarantine:
        report.add(
            "warning",
            "quarantine_objects",
            f"{len(quarantine)} object(s) found in quarantine",
        )

    report.manifest_count = len(inventory[layout.MANIFESTS])
    return names


def _read_static(
    bucket: GCSBucket,
    report: AuditReport,
    landing_key: str,
    raw_key: str,
    label: str,
) -> tuple[pd.DataFrame | None, set[int]]:
    landing_name = bucket.object_name(layout.LANDING, landing_key)
    raw_name = bucket.object_name(layout.RAW, raw_key)
    try:
        payload = bucket.read_json(landing_name)
        landing_rows = _landing_row_count(payload)
    except Exception as exc:
        report.add("error", "static_unreadable", f"{label} landing JSON: {exc}")
        return None, set()

    try:
        frame = pd.read_parquet(BytesIO(bucket.read_bytes(raw_name)))
    except Exception as exc:
        report.add("error", "static_unreadable", f"{label} raw Parquet: {exc}")
        return None, set()

    raw_rows = len(frame)
    report.static_rows[label] = {"landing_rows": landing_rows, "raw_rows": raw_rows}
    if landing_rows != raw_rows:
        report.add(
            "error",
            "static_row_mismatch",
            f"{label} landing rows {landing_rows} != raw rows {raw_rows}",
        )
    if raw_rows == 0:
        report.add("error", "static_empty", f"{label} is empty")
    if "id" not in frame.columns:
        report.add("error", "static_columns", f"{label} is missing the id column")
        return frame, set()
    if frame["id"].duplicated().any():
        report.add("error", "static_duplicate_ids", f"{label} has duplicate ids")

    ids = {int(value) for value in frame["id"].dropna().tolist()}
    return frame, ids


def _audit_season(
    bucket: GCSBucket,
    report: AuditReport,
    season: str,
    global_keys: set[tuple[str, int]],
    game_team_ids: set[int],
    game_player_ids: set[int],
    team_names: dict[int, set[str]],
    first_schema: tuple[str, ...] | None,
) -> tuple[str, ...] | None:
    landing_name = bucket.object_name(layout.LANDING, layout.game_logs_landing_key(season))
    raw_name = bucket.object_name(layout.RAW, layout.game_logs_raw_key(season))

    try:
        landing_rows = _landing_row_count(bucket.read_json(landing_name))
    except Exception as exc:
        report.add("error", "season_unreadable", f"{season} landing JSON: {exc}")
        return first_schema

    try:
        frame = pd.read_parquet(BytesIO(bucket.read_bytes(raw_name)))
    except Exception as exc:
        report.add("error", "season_unreadable", f"{season} raw Parquet: {exc}")
        return first_schema

    raw_rows = len(frame)
    if raw_rows == 0:
        report.add("error", "season_empty", f"{season} raw Parquet is empty")

    missing_columns = sorted(REQUIRED_GAME_LOG_COLUMNS - set(frame.columns))
    if missing_columns:
        report.add(
            "error",
            "season_columns",
            f"{season} is missing required columns: {missing_columns}",
        )
        return first_schema

    schema = tuple(frame.columns)
    schema_ok = first_schema is None or schema == first_schema
    if not schema_ok:
        report.add("warning", "schema_drift", f"{season} schema differs from the first season")

    if landing_rows != raw_rows:
        report.add(
            "error",
            "season_row_mismatch",
            f"{season} landing rows {landing_rows} != raw rows {raw_rows}",
        )

    for column in ("GAME_ID", "PLAYER_ID", "TEAM_ID"):
        nulls = int(frame[column].isna().sum())
        if nulls:
            report.add("error", "season_nulls", f"{season} has {nulls} null values in {column}")

    duplicate_keys = int(frame.duplicated(subset=["GAME_ID", "PLAYER_ID"]).sum())
    if duplicate_keys:
        report.add(
            "error",
            "season_duplicate_keys",
            f"{season} has {duplicate_keys} duplicate (GAME_ID, PLAYER_ID) rows",
        )

    expected_season_id = "2" + season[:4]
    season_mismatches = int((~frame["SEASON_ID"].astype("string").eq(expected_season_id)).sum())
    if season_mismatches:
        report.add(
            "error",
            "season_id_mismatch",
            f"{season} has {season_mismatches} rows with SEASON_ID != {expected_season_id}",
        )

    parsed_dates = pd.to_datetime(frame["GAME_DATE"], format="%Y-%m-%d", errors="coerce")
    date_failures = int(parsed_dates.isna().sum())
    if date_failures:
        report.add(
            "error",
            "date_parse",
            f"{season} has {date_failures} unparseable GAME_DATE values",
        )
    elif not parsed_dates.empty:
        start_year = int(season[:4])
        expected_start = pd.Timestamp(f"{start_year}-09-01")
        expected_end = pd.Timestamp(f"{start_year + 1}-08-31")
        out_of_range = int(((parsed_dates < expected_start) | (parsed_dates > expected_end)).sum())
        if out_of_range:
            report.add(
                "warning",
                "date_range",
                f"{season} has {out_of_range} dates outside "
                f"{expected_start.date()}..{expected_end.date()}",
            )

    if "_season_requested" in frame.columns:
        metadata_mismatch = int((~frame["_season_requested"].astype("string").eq(season)).sum())
        if metadata_mismatch:
            report.add(
                "error",
                "metadata_season",
                f"{season} has {metadata_mismatch} rows with mismatched _season_requested",
            )

    missing_metadata = sorted(METADATA_COLUMNS - set(frame.columns))
    if missing_metadata:
        report.add(
            "warning",
            "metadata_columns",
            f"{season} is missing metadata columns: {missing_metadata}",
        )

    for game_id, player_id in frame[["GAME_ID", "PLAYER_ID"]].itertuples(index=False):
        key = (str(game_id), int(player_id))
        if key in global_keys:
            report.add(
                "error",
                "global_duplicate",
                f"{season} repeats (GAME_ID, PLAYER_ID) {key}",
            )
            break
        global_keys.add(key)

    game_team_ids.update(int(value) for value in frame["TEAM_ID"].dropna().unique())
    game_player_ids.update(int(value) for value in frame["PLAYER_ID"].dropna().unique())
    for row in frame[["TEAM_ID", "TEAM_NAME"]].dropna().drop_duplicates().itertuples(index=False):
        team_names.setdefault(int(row.TEAM_ID), set()).add(str(row.TEAM_NAME))

    date_min = "" if parsed_dates.isna().all() else str(parsed_dates.min().date())
    date_max = "" if parsed_dates.isna().all() else str(parsed_dates.max().date())
    summary = SeasonSummary(
        season=season,
        landing_rows=landing_rows,
        raw_rows=raw_rows,
        games=int(frame["GAME_ID"].nunique()),
        players=int(frame["PLAYER_ID"].nunique()),
        teams=int(frame["TEAM_ID"].nunique()),
        date_min=date_min,
        date_max=date_max,
        duplicate_keys=duplicate_keys,
        schema_ok=schema_ok,
    )
    report.seasons.append(summary)
    return schema if first_schema is None else first_schema


def _audit_references(
    report: AuditReport,
    static_team_ids: set[int],
    static_player_ids: set[int],
    game_team_ids: set[int],
    game_player_ids: set[int],
    team_names: dict[int, set[str]],
    static_teams: pd.DataFrame | None,
) -> None:
    missing_teams = sorted(game_team_ids - static_team_ids)
    if missing_teams:
        report.add(
            "warning",
            "historical_team_ids",
            f"{len(missing_teams)} team IDs are absent from the current static team list",
        )
    missing_players = sorted(game_player_ids - static_player_ids)
    if missing_players:
        report.add(
            "warning",
            "missing_static_players",
            f"{len(missing_players)} player IDs are absent from the static player list",
        )

    if static_teams is None or "id" not in static_teams.columns:
        return
    static_names = {
        int(row.id): str(row.full_name)
        for row in static_teams[["id", "full_name"]].dropna().itertuples(index=False)
    }
    mismatches = []
    for team_id, names in team_names.items():
        expected = static_names.get(team_id)
        if expected and any(name != expected for name in names):
            mismatches.append((team_id, expected, sorted(names)))
    if mismatches:
        report.add(
            "warning",
            "team_name_mismatch",
            f"{len(mismatches)} team name mismatches between game logs and static teams",
        )


def run_audit(
    bucket: GCSBucket,
    *,
    deep: bool,
    seasons: list[str],
    manifest: str = "latest",
) -> AuditReport:
    report = AuditReport(bucket=bucket.bucket_name, prefix=bucket.prefix, deep=deep)
    objects = bucket.list_all()
    object_names = _audit_inventory(bucket, report, objects, seasons)

    manifest_names = sorted(
        name
        for name in (obj.name for obj in objects)
        if _zone_of(name, bucket.prefix) == layout.MANIFESTS
    )
    _audit_manifests(bucket, report, manifest_names, object_names, manifest)

    if not deep:
        return report

    static_teams, static_team_ids = _read_static(
        bucket,
        report,
        layout.static_teams_landing_key(),
        layout.static_teams_raw_key(),
        "static_teams",
    )
    _, static_player_ids = _read_static(
        bucket,
        report,
        layout.static_players_landing_key(),
        layout.static_players_raw_key(),
        "static_players",
    )

    global_keys: set[tuple[str, int]] = set()
    game_team_ids: set[int] = set()
    game_player_ids: set[int] = set()
    team_names: dict[int, set[str]] = {}
    first_schema: tuple[str, ...] | None = None
    for season in seasons:
        first_schema = _audit_season(
            bucket,
            report,
            season,
            global_keys,
            game_team_ids,
            game_player_ids,
            team_names,
            first_schema,
        )

    _audit_references(
        report,
        static_team_ids,
        static_player_ids,
        game_team_ids,
        game_player_ids,
        team_names,
        static_teams,
    )
    return report
