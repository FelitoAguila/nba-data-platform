# Audits

Read-only data audits for the NBA Analytics platform.

This is a separate uv project from `pipelines`. It reads pipeline output from Google Cloud
Storage and verifies the data contract without importing pipeline code or writing to GCS.

## What it checks

Quick mode, the default:

- GCS object inventory by zone;
- expected static datasets;
- expected game-log seasons in landing and raw;
- missing or unexpected objects;
- quarantine contents;
- latest or selected run manifests;
- manifest status, backend, entity URIs, and warnings.

Deep mode with `--deep`:

- everything from quick mode;
- landing JSON row counts versus raw Parquet row counts;
- Parquet schema consistency across seasons;
- duplicate `(GAME_ID, PLAYER_ID)` keys;
- `SEASON_ID` and `GAME_DATE` validity;
- season date ranges;
- metadata columns and `_season_requested`;
- static dataset row counts and duplicate IDs;
- static reference checks for team and player IDs;
- known expected warnings such as historical team IDs.

See [GCS audit details](docs/gcs-audit.md).

## Requirements

- Python >= 3.12
- [uv](https://docs.astral.sh/uv/)
- GCS read access through Application Default Credentials
- The Terraform-created audit service account

## Installation

```bash
uv sync --project audits
```

## Authentication

Terraform creates a read-only audit service account, `nba-audits-reader` by default.

From `infra/terraform`, read the output while ADC is your user account:

```bash
cd infra/terraform
AUDIT_SA_EMAIL="$(terraform output -raw audit_service_account_email)"
cd ../..
```

Then impersonate it:

```bash
gcloud auth application-default login \
  --impersonate-service-account="$AUDIT_SA_EMAIL"
```

The audit service account has `roles/storage.objectViewer` on the data bucket only. It
cannot write data and cannot read Terraform state.

## Configuration

The audits project uses its own environment variables. It deliberately does **not** fall
back to `PIPELINES_*` variables.

```bash
export AUDITS_GCS_BUCKET="your-data-bucket"
export AUDITS_GCS_PROJECT="your-gcp-project-id"
export AUDITS_GCS_PREFIX=""   # optional
```

Optional:

```bash
export AUDITS_LOG_LEVEL=INFO
```

You can override bucket, prefix, and project per command:

```bash
audits gcs --bucket my-bucket --prefix dev --project my-project
```

## Usage

```bash
# Quick audit, latest manifest
uv run --project audits audits gcs

# Deep data audit
uv run --project audits audits gcs --deep

# Audit all manifests
uv run --project audits audits gcs --manifest all

# Specific run
uv run --project audits audits gcs --manifest 20261210T224808Z-fdddea83

# Custom season range
uv run --project audits audits gcs \
  --season-start 2024-25 --season-end 2026-27

# JSON report
uv run --project audits audits gcs --deep --format json --output /tmp/gcs-audit.json

# Warnings become failures
uv run --project audits audits gcs --fail-on-warnings
```

Default season range:

```text
1983-84 through the current NBA season
```

## Container image

The audit image is defined in [`Dockerfile`](Dockerfile).

Build locally:

```bash
docker build -t nba-audits:local audits
```

Default command:

```text
audits gcs
```

The image runs as a non-root user and installs only runtime dependencies from
`uv.lock`.

## Scheduled runtime

Terraform creates a Cloud Run Job named `nba-audits-quick` using the read-only audit
service account. Cloud Scheduler invokes it daily at `12:00 UTC` after ingestion.

The scheduled job runs quick mode. Deep audits can be run manually or added as a
separate schedule later.

See [`infra/terraform/README.md`](../infra/terraform/README.md) for deployment and
identity setup.

## Exit codes

- `0`: pass; warnings are allowed by default
- `1`: errors found, or warnings with `--fail-on-warnings`
- `2`: configuration or connection error

## Tests and lint

```bash
uv run --project audits pytest audits/tests
uv run --project audits ruff check audits
uv run --project audits ruff format --check audits
```
