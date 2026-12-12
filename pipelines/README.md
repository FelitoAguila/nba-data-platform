# Pipelines

Raw data ingestion for the NBA Analytics platform.

The first implemented slice ingests:

- static NBA teams;
- static NBA players;
- player game logs for a requested season, via
  `LeagueGameFinder(player_or_team_abbreviation="P")`.

Each successful entity writes:

- the source payload as JSON in `landing/`;
- source-shaped Parquet with ingestion metadata in `raw/`;
- a run manifest in `manifests/`.

Storage can be local (default) or Google Cloud Storage. The logical layout is the same in
both modes.

DuckDB transformations and BigQuery gold-layer publishing are not implemented yet.

## Design documents

- [Source contract](docs/source-contract.md)
- [Ingestion specification](docs/ingestion-spec.md)

## Requirements

- Python >= 3.12
- [uv](https://docs.astral.sh/uv/)

## Usage

All commands run from the repository root.

```bash
# Static reference data
uv run --project pipelines pipelines ingest teams
uv run --project pipelines pipelines ingest players

# One season
uv run --project pipelines pipelines ingest game-logs --season 2026-27

# Current NBA season, computed from today's date
uv run --project pipelines pipelines ingest all --season current

# Several seasons
uv run --project pipelines pipelines ingest game-logs \
  --seasons 2025-26 2026-27

# Inclusive historical range
uv run --project pipelines pipelines ingest game-logs \
  --season-start 1983-84 --season-end 2025-26

# Everything for a season
uv run --project pipelines pipelines ingest all --season 2026-27

# Everything across an inclusive range
uv run --project pipelines pipelines ingest all \
  --season-start 2024-25 --season-end 2026-27
```

Use exactly one season selector: `--season`, `--seasons`, or
`--season-start`/`--season-end`. Range bounds are inclusive and must be used together.

The CLI exits with:

- `0` on success;
- `1` on ingestion failure;
- `2` on configuration or argument errors.

## Local data layout

Defaults:

```text
pipelines/data/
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
└── quarantine/
```

`pipelines/data/` is gitignored. Canonical files are overwritten on each successful run;
v1 does not keep historical snapshots. Failed landing payloads are preserved under
`quarantine/`.

## GCS storage

Set the storage backend and bucket:

```bash
export PIPELINES_STORAGE_BACKEND=gcs
export PIPELINES_GCS_BUCKET="your-data-bucket"
export PIPELINES_GCS_PROJECT="your-gcp-project-id"
export PIPELINES_GCS_PREFIX=""   # keep empty; Terraform lifecycle matches quarantine/
```

The same commands then write to:

```text
gs://<bucket>/<prefix>/
├── landing/nba_api/...
├── raw/nba_api/...
├── manifests/<run_id>.json
└── quarantine/<run_id>/...
```

Authentication uses Application Default Credentials. The recommended setup is a dedicated
service account with impersonated ADC; see
[`infra/terraform/README.md`](../infra/terraform/README.md).

Local and GCS modes share the same keys, manifests, validation, and overwrite semantics.

## Container image

The pipeline image is defined in [`Dockerfile`](Dockerfile).

Build locally:

```bash
docker build -t nba-pipelines:local pipelines
```

Default command:

```text
pipelines ingest all --season current
```

The image runs as a non-root user and installs only runtime dependencies from
`uv.lock`.

## Cloud Run runtime

Automated ingestion runs as a Cloud Run Job created by Terraform and invoked by Cloud
Scheduler at `11:00 UTC` daily.

GitHub Actions builds and pushes image updates; Terraform manages the jobs, scheduler,
IAM, and alerts. See
[`infra/terraform/README.md`](../infra/terraform/README.md) for deployment.

## Configuration

Environment variables:

| Variable | Default |
|---|---|
| `PIPELINES_RAW_ROOT` | `pipelines/data/raw` |
| `PIPELINES_LANDING_ROOT` | `pipelines/data/landing` |
| `PIPELINES_MANIFEST_ROOT` | `pipelines/data/manifests` |
| `PIPELINES_QUARANTINE_ROOT` | `pipelines/data/quarantine` |
| `PIPELINES_STORAGE_BACKEND` | `local` |
| `PIPELINES_GCS_BUCKET` | required when backend is `gcs` |
| `PIPELINES_GCS_PREFIX` | empty |
| `PIPELINES_GCS_PROJECT` | inferred from ADC |
| `NBA_API_TIMEOUT_SECONDS` | `60` |
| `NBA_API_MAX_RETRIES` | `3` |
| `NBA_API_RETRY_BACKOFF_SECONDS` | `2.0` |
| `NBA_API_REQUEST_SPACING_SECONDS` | `1.0` |
| `PIPELINES_LOG_LEVEL` | `INFO` |
| `PIPELINES_SCHEMA_VERSION` | `1` |

No credentials are required for the current sources.

## Quality checks

Critical checks block a run:

- expected columns;
- non-empty response;
- required IDs;
- strict `GAME_DATE` parsing;
- season consistency;
- duplicate game/player key;
- plausible row counts.

Extra columns are reported as warnings. Business rules such as score formulas belong in
transformations, not raw ingestion.

## Tests and lint

```bash
uv run --project pipelines pytest pipelines/tests
uv run --project pipelines ruff check pipelines
uv run --project pipelines ruff format --check pipelines
```

## Dataset audits

Dataset verification is handled by the separate [`audits`](../audits/README.md) project.
It reads the local or GCS output without importing pipeline code.

## Direction

```text
raw nba_api data
    ↓
DuckDB transformations
    ↓
BigQuery gold layer
    ↓
dash_app
```
