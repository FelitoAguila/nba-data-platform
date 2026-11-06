## Quickstart

```bash
uv sync
uv run dash-app       # or: uv run python -m dash_app
```

Then open <http://localhost:8050>.

Server environment variables (all optional):

| Variable | Default | Purpose |
| --- | --- | --- |
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8050` | Port |
| `DASH_DEBUG` | `false` | Enable Dash debug mode |

BigQuery configuration is required for the data layer. See the repository root
`.env.example` and `src/dash_app/settings.py` for variables such as `PROJECT_ID`,
`BQ_LOCATION`, dataset/table names, query limits, and cache TTL.

## Tests

```bash
# Unit tests only; no credentials or network required
uv run pytest tests/unit

# All tests; the BigQuery integration test is skipped by default
uv run pytest tests

# Opt-in real BigQuery integration test
RUN_BQ_INTEGRATION=1 uv run --env-file ../.env pytest tests/integration -q
```

The integration command assumes it is run from the `dash_app/` directory.

## Connection check

```bash
# From the repository root
uv run --project dash_app --env-file .env python -m dash_app.data.check

# Connectivity only; skip the home-summary query
uv run --project dash_app --env-file .env python -m dash_app.data.check --skip-summary
```

## Project layout

```
src/dash_app/
├── app.py            # create_app() factory + entry point
├── config.py         # UI branding, theme tokens, navigation
├── settings.py       # environment / BigQuery configuration
├── utils.py          # is_active() helper
├── components/       # shell, navbar, sidenav, page header, footer, search, cards, datasets, Bulma helpers
├── features/         # feature catalog and feature modules
├── pages/            # page layouts + registry
├── callbacks/        # navigation, sidenav, theme
├── data/
│   ├── client.py     # BigQuery client + query execution
│   ├── errors.py     # data-layer exception hierarchy
│   ├── models.py     # typed result contracts
│   ├── repository.py # high-level data API + caching
│   ├── provider.py   # default repository construction
│   ├── check.py      # BigQuery connection smoke test
│   └── queries/
│       ├── common.py    # shared SQL-building helpers
│       └── gamelogs.py  # gamelogs SQL builders (summary + stat leaders)
└── assets/           # theme.css + logo.svg

```

Tests live in `tests/` with unit tests and an opt-in BigQuery integration test.

## Adding a page

1. **Create the page module** in `src/dash_app/pages/`, exposing a `layout()`
   function that returns Dash components:

   ```python
   # src/dash_app/pages/reports.py
   from dash import html
   from ..components import bulma as b

   def layout():
       return b.section(b.container([b.title("Reports", size=2)]))
   ```

2. **Register it** in `src/dash_app/pages/registry.py`:

   ```python
   from . import reports

   STATIC_PAGES = {
       ...,
       "/reports": Page("Reports", "/reports", reports.layout),
   }
   ```

3. **Add a navigation entry** in `src/dash_app/config.py` (`NAV_LINKS`,
   `ABOUT_MENU`).

4. **Add callbacks** (optional) in `src/dash_app/callbacks/` and register them in
   `callbacks/__init__.py`.

## Adding a feature

Feature pages are catalog-driven:

1. Create a module in `src/dash_app/features/` exposing `layout()` and
   `register_callbacks(app)`.
2. Add a `Feature` entry to `src/dash_app/features/catalog.py` with its key, title,
   description, route, icon, layout, and callback registration function.
3. Add query-builder and repository support if the feature needs new data.
4. Add tests.

The catalog automatically drives the Features page, sidebar links, routes, and
callback registration.

### Dynamic routes

If a page needs a URL parameter, add a `DynamicRoute` in the registry. Its layout
receives the remaining path segment.

## Customising the look

- **Branding & nav**: `src/dash_app/config.py`.
- **Colors, spacing, dark theme**: `src/dash_app/assets/theme.css`
  (`--mp-*` CSS variables) plus the `PRIMARY_COLOR` tokens in `config.py`.
- **Logo**: replace `src/dash_app/assets/logo.svg`.

## Data

Environment configuration is read by `settings.py`. The BigQuery execution layer lives
in `data/client.py`, shared SQL helpers live in `data/queries/common.py`, and the gamelogs
query builders live in `data/queries/gamelogs.py`. Typed results live in
`data/models.py`, the repository API lives in `data/repository.py`, default wiring lives
in `data/provider.py`, and `data/check.py` provides a connection smoke test.

The home page reads the gamelogs dataset summary from BigQuery. Daily Historic Leaders
uses the same data layer for date-filtered stat leader queries. Additional datasets and
analyses are planned.
