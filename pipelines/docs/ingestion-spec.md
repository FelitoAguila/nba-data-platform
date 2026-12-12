# Ingestion Specification — nba_api (v1)

Status: **v1 implemented for static teams, static players, and player game-log backfills, with local or GCS storage**

This document defines how the first `pipelines` version will ingest the `nba_api` sources.

The source behavior is documented in
[`source-contract.md`](source-contract.md).

This specification describes **our ingestion behavior**:

- what we extract;
- how we extract it;
- where we store it;
- how we make runs idempotent;
- what we validate;
- how we handle failures;
- what we observe and log.

It does not yet define DuckDB transformations or BigQuery publishing.

---

## 1. Scope

### In scope for v1

- Static NBA teams.
- Static NBA players.
- Player game logs for a requested season or inclusive season range, using
  `LeagueGameFinder(player_or_team_abbreviation="P")`.
- Exact source payloads in a `landing/` zone.
- Source-shaped Parquet in a `raw/` zone.

The first verified season was **2026-27**. Historical backfills are supported through
`--season-start`/`--season-end` or an explicit `--seasons` list.

### Out of scope for v1

- League leaders.
- Team game logs via `LeagueGameFinder(T)`.
- Playoffs, play-in, pre-season, or all-star data.
- DuckDB transformations.
- BigQuery gold tables.
- Automated orchestration.
- Streaming.

Those are planned for later phases.

---

## 2. Design principles

1. Preserve raw source values.
2. Do not apply business transformations during ingestion.
3. Make each entity/season logically idempotent and re-runnable.
4. Record enough metadata to debug and replay.
5. Fail loudly on critical data quality problems.
6. Keep the first implementation simple.
7. Prefer explicit batch ingestion over premature orchestration.
8. Treat `nba_api` as an unreliable external dependency.
9. Store raw data in an open, queryable format.
10. Make adding future sources a small, repeated pattern rather than a new architecture.

---

## 3. Entities and run modes

| Entity | Mode | Network | Extraction unit |
|---|---|---|---|
| Static teams | full snapshot | no | one snapshot |
| Static players | full snapshot | no | one snapshot |
| Player game logs | per-season extraction | yes | one season |

### Run modes

- **Manual**: developer runs a CLI command.
- **Backfill**: process a range of seasons.
- **Incremental/current season**: re-run the current season.
- **Scheduled**: future phase, not v1.

---

## 4. Raw storage layout

Storage is selected with:

```text
PIPELINES_STORAGE_BACKEND=local   # default
PIPELINES_STORAGE_BACKEND=gcs
```

The same logical layout is used for both backends.

### Local layout

Use configurable roots for local development:

```text
PIPELINES_RAW_ROOT=./pipelines/data/raw
PIPELINES_LANDING_ROOT=./pipelines/data/landing
```

Defaults resolve to the `pipelines/data/` directory in this repository.

### GCS layout

When `PIPELINES_STORAGE_BACKEND=gcs`, the same zones are written under a bucket and
optional prefix:

```text
gs://<bucket>/<optional-prefix>/
├── landing/
├── raw/
├── manifests/
└── quarantine/
```

The full GCS layout is:

```text
gs://<bucket>/<optional-prefix>/
├── landing/
│   └── nba_api/
│       ├── static_teams/teams.json
│       ├── static_players/players.json
│       └── player_game_logs/season=2026-27/response.json
├── raw/
│   └── nba_api/
│       ├── static_teams/teams.parquet
│       ├── static_players/players.parquet
│       └── player_game_logs/season=2026-27/player_game_logs.parquet
├── manifests/
│   └── <run_id>.json
└── quarantine/
    └── <run_id>/
        └── <entity>/
            └── season=<season>/
                └── <failed-payload>
```

### Landing zone: exact source payloads

```text
landing/
└── nba_api/
    ├── static_teams/
    │   └── teams.json
    ├── static_players/
    │   └── players.json
    └── player_game_logs/
        └── season=2026-27/
            └── response.json
```

### Raw zone: source-shaped Parquet

```text
raw/
└── nba_api/
    ├── static_teams/
    │   └── teams.parquet
    ├── static_players/
    │   └── players.parquet
    └── player_game_logs/
        └── season=2026-27/
            └── player_game_logs.parquet
```

### Why this layout

- `source` and `entity` make the origin obvious.
- `season` matches the primary extraction unit for game logs.
- One file per season avoids the small-files problem.
- The landing JSON preserves source fidelity for audit and parser replay.
- The parsed raw Parquet is easy to inspect with DuckDB.
- Overwriting the canonical latest files keeps v1 simple.
- No per-ingestion-date snapshots are kept in v1.

### Raw vs landing

- **Landing**: exact source payload, minimal or no parsing.
- **Raw**: parsed columnar data with source columns and ingestion metadata.

Keep transformations (renaming, casting, joining, derived fields) out of both.

### Write semantics

Local mode writes each canonical file atomically:

```text
write landing payload to temporary path
parse and enrich
validate
write raw Parquet to temporary path
replace landing, then replace raw
```

GCS mode stages the JSON and Parquet locally, validates, then uploads each completed file
to its final GCS object. GCS object uploads are atomic at the object level.

In both modes, landing and raw are separate commits, not one transaction. A crash between
commits can leave a new landing object with an older raw object; rerunning the entity
repairs the pair.

On fetch failure, leave the previous canonical objects untouched. On validation or
metadata-enrichment failure, also preserve the failed landing payload under a quarantine
path for debugging.

### Storage environment

Local storage is the default. GCS storage uses Application Default Credentials and the
Terraform-managed data bucket. See [`infra/terraform/README.md`](../../infra/terraform/README.md).

---

## 5. Raw metadata

Every parsed raw dataset should include metadata columns.

Recommended columns:

| Column | Purpose |
|---|---|
| `_source` | e.g. `nba_api` |
| `_entity` | e.g. `player_game_logs` |
| `_endpoint` | e.g. `LeagueGameFinder` |
| `_source_package_version` | installed `nba_api` version |
| `_ingested_at` | UTC timestamp |
| `_run_id` | unique run identifier |
| `_season_requested` | season parameter used for the request |
| `_schema_version` | raw schema version |

Why:

- debugging;
- lineage;
- reproducibility;
- deduplication;
- backfills;
- auditing source changes.

Do not overwrite source columns with metadata.

---

## 6. Configuration

Environment variables:

```text
PIPELINES_STORAGE_BACKEND=local
PIPELINES_RAW_ROOT=./pipelines/data/raw
PIPELINES_LANDING_ROOT=./pipelines/data/landing
PIPELINES_MANIFEST_ROOT=./pipelines/data/manifests
PIPELINES_QUARANTINE_ROOT=./pipelines/data/quarantine
PIPELINES_GCS_BUCKET=
PIPELINES_GCS_PREFIX=
PIPELINES_GCS_PROJECT=
NBA_API_TIMEOUT_SECONDS=60
NBA_API_MAX_RETRIES=3
NBA_API_RETRY_BACKOFF_SECONDS=2
NBA_API_REQUEST_SPACING_SECONDS=1
PIPELINES_LOG_LEVEL=INFO
PIPELINES_SCHEMA_VERSION=1
```

Configuration is validated at startup. Missing or invalid values fail with a clear
message. `PIPELINES_GCS_BUCKET` is required when the backend is `gcs`.

Do not put credentials in the repository. `nba_api` currently requires no API key for
these endpoints. GCS authentication uses Application Default Credentials.

---

## 7. Extraction algorithms

## 7.1 Static teams

Pseudo-flow:

```text
1. Import nba_api static teams.
2. Call teams.get_teams().
3. Write landing JSON to a temporary path.
4. Build a DataFrame.
5. Add raw metadata columns.
6. Validate the contract.
7. Write raw Parquet to a temporary path.
8. Atomically replace the canonical landing and raw files.
9. Write a run manifest.
```

Validation:

- exactly 30 rows;
- unique `id`;
- required fields present;
- no empty names/abbreviations.

## 7.2 Static players

Pseudo-flow:

```text
1. Import nba_api static players.
2. Call players.get_players().
3. Write landing JSON to a temporary path.
4. Build a DataFrame.
5. Add raw metadata columns.
6. Validate the contract.
7. Write raw Parquet to a temporary path.
8. Atomically replace the canonical landing and raw files.
9. Write a run manifest.
```

Validation:

- row count > 0;
- unique `id`;
- required fields present;
- `is_active` is boolean.

Do not enforce an exact row count: package versions can add players.

## 7.3 Player game logs

Pseudo-flow:

```text
For each requested season:
  1. Build the LeagueGameFinder request.
  2. Call the endpoint with player_or_team_abbreviation="P",
     season_type_nullable="Regular Season",
     season_nullable=<season>,
     timeout=<configured timeout>.
  3. Write the response payload as JSON to a temporary landing path.
  4. Get the LeagueGameFinderResults DataFrame.
  5. Add raw metadata columns.
  6. Validate the response.
  7. Write a temporary season-partitioned Parquet file.
  8. Atomically replace the canonical landing and raw files.
  9. Sleep/spacing before the next season.
  10. Record per-season results in the run manifest.
```

Important:

- Extract one season at a time.
- Do not request all history in one call.
- Treat the current season as mutable.
- Validate each season separately.
- Do not silently accept an empty response as success.

---

## 8. Idempotency and backfills

### Static teams/players

v1 behavior:

- overwrite the canonical landing JSON and raw Parquet on every successful run;
- keep no per-ingestion-date snapshots;
- record the source package version and run metadata so changes are traceable in logs and
  manifests.

### Player game logs

v1 behavior:

- canonical raw path: `season=<season>/player_game_logs.parquet`;
- canonical landing path: `season=<season>/response.json`;
- re-running a season overwrites that season's canonical landing and raw files;
- keep no per-ingestion-date snapshots.

Why:

- historical seasons are mostly stable;
- the current season is mutable and must be re-runnable;
- the season is the natural rebuild unit;
- preserving the landing JSON still provides source fidelity and parser replay.

### Backfill

Backfill is a normal run with a list or range of seasons.

Requirements:

- process seasons sequentially;
- respect request spacing;
- record completed entities and the overall error in the manifest;
- rerun failed seasons individually;
- mark the whole backfill failed if a season fails.

---

## 9. Validation gates

A run is not successful just because the API returned HTTP 200.

### Static teams

- 30 rows;
- unique `id`;
- required fields present;
- valid abbreviations;
- plausible `year_founded`.

### Static players

- non-empty;
- unique `id`;
- required fields present;
- boolean `is_active`;
- plausible row count (record it, do not hardcode 5,198).

### Player game logs

- expected 30 columns;
- non-empty response;
- `GAME_ID` non-null;
- `PLAYER_ID` non-null;
- `TEAM_ID` non-null;
- 100% of `GAME_DATE` values parse as dates;
- `SEASON_ID` is non-null and consistent with the requested season;
- `(GAME_ID, PLAYER_ID)` uniqueness check;
- if duplicate key found, investigate and consider
  `(GAME_ID, PLAYER_ID, TEAM_ID)`;
- row count and distinct game count are plausible for the season;
- empty responses fail the run.

### Warning checks

The current implementation records one non-blocking warning:

- unexpected extra columns.

Planned but not implemented in v1:

- unexpected null-rate changes;
- row-count drift compared with the previous run;
- `PLAYER_ID` or `TEAM_ID` values missing from the static reference data;
- missing expected pair of home/away rows for a game.

Do not apply business rules such as score formulas, stat non-negativity, or
percentage-null rules during raw ingestion. Those belong to transformations.

### Schema checks

- expected columns exist;
- unexpected missing columns fail the run;
- unexpected extra columns are logged and recorded in the manifest.

Do not perform business transformations in the raw validation step. Validate source shape
and obvious source integrity only.

---

## 10. Failure handling

### Retryable

- network timeout;
- connection reset;
- temporary DNS failure;
- HTTP 429 / rate limit;
- HTTP 5xx;
- temporary NBA Stats failure.

Use exponential backoff with jitter.

### Non-retryable

- authentication/permission failure;
- invalid parameter;
- unexpected schema change;
- malformed response;
- data quality gate failure.

### Partial failure

- successful entities may remain written;
- the run manifest records the entities that completed;
- the overall run status is `failed`;
- rerun the failed season or entity individually.

### Empty response

An empty response is a failure unless the season is explicitly known to have no data.

### Quarantine

The current implementation quarantines the failed landing payload for the whole entity:

- the payload is stored under `quarantine/<run_id>/<entity>/<season>/`;
- the previous canonical landing and raw files are left untouched;
- record-level quarantine is not implemented in v1.

---

## 11. Observability

Each run writes a manifest, for example:

```json
{
  "run_id": "20261122T140000Z-abc123",
  "source": "nba_api",
  "source_package_version": "x.y.z",
  "storage_backend": "gcs",
  "mode": "manual",
  "started_at": "2026-11-22T14:00:00Z",
  "finished_at": "2026-11-22T14:01:12Z",
  "status": "success",
  "entities": [
    {
      "entity": "player_game_logs",
      "season": "2026-27",
      "rows": 12345,
      "games": 678,
      "files_written": 2,
      "bytes_written": 1234567,
      "quality_checks": "passed",
      "warnings": [],
      "landing_uri": "gs://bucket/landing/nba_api/player_game_logs/season=2026-27/response.json",
      "raw_uri": "gs://bucket/raw/nba_api/player_game_logs/season=2026-27/player_game_logs.parquet"
    }
  ]
}
```

Also log:

- retry attempts and retryable failures;
- row counts;
- validation failures;
- output paths.

No credentials or secret values are logged.

---

## 12. CLI interface

Implemented commands:

```bash
# Static reference data
uv run --project pipelines pipelines ingest teams
uv run --project pipelines pipelines ingest players

# One season
uv run --project pipelines pipelines ingest game-logs --season 2026-27

# Current NBA season
uv run --project pipelines pipelines ingest all --season current

# Several seasons
uv run --project pipelines pipelines ingest game-logs \
  --seasons 2024-25 2025-26 2026-27

# Backfill range
uv run --project pipelines pipelines ingest game-logs \
  --season-start 1983-84 --season-end 2025-26

# Everything for a season
uv run --project pipelines pipelines ingest all --season 2026-27
```

Use exactly one season selector per run. Range bounds are inclusive and must be used
together. `--season current` computes the most recent NBA season label.

Automated runtime is a Cloud Run Job invoked by Cloud Scheduler and updated by GitHub
Actions CD. See [`infra/terraform/README.md`](../../infra/terraform/README.md).

---

## 13. Scheduling

### v1

Manual CLI only.

### Later

Options:

- GitHub Actions scheduled workflow;
- Cloud Run Job + Cloud Scheduler.

Recommended future schedule:

```text
Daily during the NBA season, after games are expected to be final.
Weekly or manual during the off-season.
```

Do not schedule before manual ingestion and validation are reliable.

---

## 14. Testing

### Unit tests

- path construction;
- season validation;
- metadata enrichment;
- retry logic with mocked failures;
- validation rules;
- duplicate-key detection.

### Contract tests

Planned, not implemented in v1. Future fixtures should include:

- a sample teams list;
- a sample players list;
- a sample game-log response.

Assert:

- expected columns;
- expected grain;
- validation failures for malformed data.

### Integration tests

Planned, not implemented in v1:

- call one small source;
- write to a temporary raw directory;
- run validation;
- inspect output.

Do not run live `nba_api` calls in normal CI.

### Idempotency tests

Planned, not implemented in v1:

- run static ingestion twice;
- run one season twice;
- assert no duplicate effect;
- assert deterministic paths and row counts.

---

## 15. Retention and security

- Raw data is not secret, but respect the source's terms and attribution.
- `nba_api` requires no API key for these endpoints.
- GCS access uses a dedicated service account with Application Default Credentials
  impersonation; no service-account keys are committed.
- The Terraform-managed data bucket is private, uses uniform bucket-level access, blocks
  public access, and has no data-object versioning.
- Keep the latest canonical landing and raw objects; v1 does not retain historical
  snapshots.
- Retain failed-payload quarantine objects until the failure is investigated. Terraform
  configures quarantine cleanup after 30 days by default.
- Pin the `nba_api` version in `pyproject.toml`.
- Record the installed version in raw metadata.
- Do not commit raw data, landing payloads, generated manifests, or quarantine files to
  the repository.

`pipelines/data/` is ignored in the repository `.gitignore`.

---

## 16. Implemented first slice

The first vertical slice is implemented and was verified with a live run:

- local data roots are ignored in `.gitignore`;
- raw configuration and logging are implemented;
- static teams ingestion writes landing JSON and raw Parquet;
- static players ingestion writes landing JSON and raw Parquet;
- player game-log ingestion writes landing JSON and raw Parquet;
- validation, atomic writes, retries, quarantine, and run manifests are implemented;
- `2026-27` was ingested locally and inspected successfully;
- historical backfills are supported through explicit season lists or inclusive ranges;
- local and GCS storage backends share the same keys and semantics;
- Terraform creates the private GCS data bucket, service account, IAM, APIs, and remote
  state bucket.

The next phase is DuckDB transformations and additional sources, not more raw ingestion
plumbing.

---

## 17. Resolved v1 decisions

1. Preserve exact source payloads as JSON in a `landing/` zone in addition to raw Parquet.
2. Overwrite canonical files; do not keep per-ingestion-date snapshots.
3. Store game logs as one file per season.
4. Ingest only player game-log rows in v1.
5. Initial season: `2026-27`; historical backfills are supported through explicit lists
   or inclusive ranges.
6. Storage backend is configurable between local and GCS; both use the same logical
   layout.
7. Apply the critical checks in §9 as the minimum quality gate.
8. No scheduling in v1.

---

## 18. Remaining validation questions

Answered by the `2026-27` profile (see source contract §5.14):

- `(GAME_ID, PLAYER_ID)` is unique for the tested season.
- `SEASON_ID` is consistently `22026`; `GAME_DATE` is consistently `YYYY-MM-DD`.
- Two players appeared for multiple teams across different games.
- DNP-like rows exist with `MIN = 0`; `MIN = 0` is not a definitive DNP flag.
- No truncation was observed.
- Percentage nulls occur exactly when attempts are zero.

Still open:

1. Does the unique-key result hold for historical seasons?
2. Does `SEASON_ID` always encode the season as `2` + start year historically?
3. How are historical trades represented?
4. Is a full season ever truncated?
5. What are the actual NBA Stats rate limits in practice?
6. What is the first scheduled cadence once manual runs are stable?
