# GCS Audit Details

The `audits` project performs read-only checks against the pipeline data bucket.

It never writes to GCS. It only lists objects and downloads manifests, landing JSON, and
raw Parquet for inspection.

## Expected layout

```text
gs://<bucket>/<optional-prefix>/
├── landing/
│   └── nba_api/
│       ├── static_teams/teams.json
│       ├── static_players/players.json
│       └── player_game_logs/season=<season>/response.json
├── raw/
│   └── nba_api/
│       ├── static_teams/teams.parquet
│       ├── static_players/players.parquet
│       └── player_game_logs/season=<season>/player_game_logs.parquet
├── manifests/
│   └── <run_id>.json
└── quarantine/
    └── <run_id>/...
```

## Container and scheduled runtime

The audit image is built from [`../Dockerfile`](../Dockerfile) and defaults to:

```text
audits gcs
```

Terraform creates:

- Cloud Run Job `nba-audits-quick`;
- Cloud Scheduler job at `12:00 UTC`;
- read-only runtime identity `nba-audits-reader`.

The scheduled job runs quick mode. Deep audits remain manual until a separate deep
schedule is approved. See [`infra/terraform/README.md`](../../infra/terraform/README.md).

## Quick mode

Quick mode does not download Parquet files. It checks:

- object counts and bytes by zone;
- expected static landing and raw objects;
- expected season landing and raw objects;
- unexpected objects in known zones;
- quarantine objects;
- selected manifest JSON;
- manifest `status`, `storage_backend`, entity fields, and URI existence;
- manifest quality warnings.

## Deep mode

Deep mode adds full data inspection.

### Static datasets

- landing JSON row count equals raw Parquet row count;
- static teams have 30 rows and unique IDs;
- static players are non-empty and have unique IDs.

### Game-log seasons

For each season:

- landing JSON row count equals raw Parquet row count;
- required columns exist;
- raw data is non-empty;
- required IDs are non-null;
- `(GAME_ID, PLAYER_ID)` is unique within the season;
- `(GAME_ID, PLAYER_ID)` is unique globally;
- `SEASON_ID` equals `2` + season start year;
- `GAME_DATE` parses as `YYYY-MM-DD`;
- dates fall inside the expected season window;
- metadata columns exist;
- `_season_requested` matches the season partition;
- schemas are consistent across seasons.

### Reference checks

- team IDs absent from the current static team list are reported as warnings;
- player IDs absent from the static player list are reported as warnings;
- team-name differences between game logs and current static teams are reported as
  warnings.

Historical team IDs are expected because the static team list contains only current
franchises. These are warnings, not failures.

## Known expected warnings

- Historical or defunct team IDs absent from the static team list.
- Player IDs missing from the static player list.
- Team display-name differences such as `LA Clippers` versus `Los Angeles Clippers`.
- Quarantine objects left from failed runs.
- Shortened or partially complete seasons may have lower row counts.

## Manifest selection

`--manifest latest` is the default. It checks only the newest manifest by object name.

`--manifest all` checks every manifest. Non-success historical manifests are warnings in
this mode, because old failures may be intentionally retained.

A specific run ID can be passed to inspect one run.

## Report interpretation

The report status is:

- `pass`: no errors or warnings;
- `warn`: warnings only;
- `fail`: at least one error.

Warnings do not produce exit code `1` unless `--fail-on-warnings` is used.
