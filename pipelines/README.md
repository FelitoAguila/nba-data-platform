# Pipelines

> Work in progress.

This project will own ingestion and transformation for the NBA Analytics platform.

Planned responsibilities:

- ingest raw NBA data;
- store raw data in open table formats;
- transform data with DuckDB;
- publish curated gold-layer tables and views to BigQuery.

The `dash_app` does not depend on this project yet. It currently reads the existing
BigQuery datasets directly through its own data layer.

Planned direction:

```text
raw NBA data
    ↓
open table formats
    ↓
DuckDB transformations
    ↓
BigQuery gold layer
    ↓
dash_app
```
