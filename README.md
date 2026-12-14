# NBA Analytics Platform

[![CI](https://github.com/FelitoAguila/nba-data-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/FelitoAguila/nba-data-platform/actions/workflows/ci.yml)

NBA Analytics is an evolving platform for exploring NBA data through a Dash web
application backed by BigQuery. It is designed as a collection of focused analytical
tools, with more datasets, visualizations, and written analysis planned over time.

> Data via NBA Stats / nba_api. This project is not affiliated with or endorsed by
> the NBA.

## Features

Current:

- Dataset overview with coverage and summary statistics.
- **Daily Historic Leaders**: choose optional year, month, and day filters — or search
  across all dates — and compare the best single-game performances for points,
  rebounds, assists, steals, blocks, three-pointers, and free throws.

Planned:

- Additional NBA datasets, including League Leaders.
- More analytical tools and interactive visualizations.
- Written analysis and articles.

## Architecture

```text
Dash pages / features / callbacks
                ↓
        data/repository.py
                ↓
        data/queries/*.py
                ↓
         data/client.py
                ↓
           BigQuery
```

The Dash app is separated from the data layer. Pages and callbacks call typed repository
methods; query builders construct parameterized SQL; the client applies timeouts, query
cache use, and byte limits. BigQuery is currently the analytical source of truth. The
`pipelines` project now handles raw `nba_api` ingestion to local storage or Google Cloud
Storage; future phases will add DuckDB transformations and curated BigQuery gold-layer
tables. Terraform manages the GCS bucket, pipeline and audit service accounts, IAM, APIs,
and remote state. Dataset audits live in a separate `audits` project.

Data platform flow:

```text
nba_api
    ↓
pipelines (Cloud Run Job)
    ↓
GCS landing/raw/manifests
    ↓
audits (read-only Cloud Run Job)
```

Deployment flow:

```text
GitHub Actions CD
    ↓
Artifact Registry
    ↓
Cloud Run Jobs
    ↑
Cloud Scheduler
```

## Requirements

- Python >= 3.12
- [uv](https://docs.astral.sh/uv/)
- A Google Cloud project with BigQuery access
- Terraform >= 1.9 and the Google Cloud SDK for GCS infrastructure (optional for local
  pipeline development)
- Docker for building/running pipeline and audit images (optional for local pipeline
  development)

## Quickstart

```bash
# Install the Dash app environment
uv sync --project dash_app

# Create your local environment file
cp .env.example .env

# Set PROJECT_ID and GOOGLE_APPLICATION_CREDENTIALS in .env
# Then run the app
make dash-app
```

Open <http://localhost:8050>.

### BigQuery access

The app uses Application Default Credentials. For local development, `.env.example`
points to `secrets/service-account.json`:

```env
PROJECT_ID=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=secrets/service-account.json
```

The service account needs:

- `roles/bigquery.jobUser` at the project level
- `roles/bigquery.dataViewer` on the relevant datasets

Never commit `.env`, credentials, or service-account JSON files.

## Data pipeline deployment

The raw ingestion and audit workloads run as Terraform-managed Cloud Run Jobs:

- ingestion daily at `11:00 UTC`;
- quick audit daily at `12:00 UTC`;
- GitHub Actions builds images, pushes them to Artifact Registry, and updates the jobs;
- Cloud Scheduler invokes the jobs through the Cloud Run Jobs Admin API.

After Terraform apply, sync the GitHub Actions variables from Terraform outputs with:

```bash
make sync-github-vars
```

Full setup, bootstrap order, GitHub variables, alerts, and troubleshooting are documented
in [`infra/terraform/README.md`](infra/terraform/README.md).

## Tests

```bash
# Unit tests; no credentials or network required
uv run --project dash_app pytest dash_app/tests/unit

# All tests; the BigQuery integration test is skipped by default
uv run --project dash_app pytest dash_app/tests

# Opt-in real BigQuery integration test
RUN_BQ_INTEGRATION=1 uv run --project dash_app --env-file .env \
    pytest dash_app/tests/integration -q
```

## Quality checks

```bash
# Run all tests
make test

# Run unit tests only
make test-unit

# Run Ruff lint and formatting checks
make lint

# Run pipeline tests and checks
make test-pipelines
make lint-pipelines

# Run audit tests and checks
make test-audits
make lint-audits

# Run dataset audits
make audit-gcs
make audit-gcs-deep

# Check Terraform formatting and validation
make terraform-check

# Apply Ruff formatting
make format
```

## Connection check

```bash
uv run --project dash_app --env-file .env python -m dash_app.data.check
```

Use `--skip-summary` to run only the `SELECT 1` connectivity check.

## Project layout

```text
nba-platform/
├── .github/      # CI and CD workflows
├── dash_app/     # Dash web app and typed data layer
├── pipelines/    # Raw nba_api ingestion and future transformations
├── audits/       # Read-only dataset audits
├── infra/        # Terraform-managed GCP infrastructure
├── notebooks/    # Local exploration (gitignored)
├── sample-data/  # Local schema/data samples (gitignored)
└── secrets/      # Local credentials (gitignored)
```

## Links

- GitHub: <https://github.com/FelitoAguila>
- LinkedIn: <https://www.linkedin.com/in/felix-aguila/>
- Website: <https://felitoaguila.github.io/>

## License

MIT
