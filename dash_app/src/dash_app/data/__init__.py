"""Data access layer for the NBA Analytics Dash app.

This package isolates the Dash UI from the systems that provide data. Pages and
callbacks should call high-level repository functions instead of importing Google
Cloud libraries or writing SQL.

Current modules:
    errors:     data-layer exception hierarchy.
    client:     BigQuery client creation and query execution.
    models:     typed result objects such as ``HomeSummary``.
    repository: high-level data API and caching.
    provider:   default repository construction.
    check:      connection smoke test.
    queries:    shared SQL helpers in ``queries/common.py`` and gamelogs builders in
                ``queries/gamelogs.py``.
    placeholder: fake in-memory data used by the template pages.

Planned modules:
    queries/leagueleaders: league-leaders SQL builders.

Configuration:
    dash_app.settings holds the typed environment configuration. It lives at the
    package root because it is application-wide, not specific to the data package.

Design rules:
    - Do not import Dash or Plotly from this package.
    - Do not read environment variables outside ``dash_app.settings``.
    - Do not put SQL outside ``queries/``.
    - Do not create clients or make network calls at import time.
    - Never read, scan, copy, or print ``secrets/service-account.json``.

See ``README.md`` in this directory for the full architecture and file-by-file
reference.
"""
