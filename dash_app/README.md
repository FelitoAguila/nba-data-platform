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
| `DASH_DEBUG` | `true` | Enable Dash debug mode |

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
├── components/       # shell, navbar, sidenav, page header, footer, search, cards, Bulma helpers
├── pages/            # page layouts + registry
├── callbacks/        # navigation, search, sidenav, theme
├── data/
│   ├── client.py     # BigQuery client + query execution
│   ├── errors.py     # data-layer exception hierarchy
│   ├── models.py     # typed result contracts
│   ├── repository.py # high-level data API + caching
│   ├── provider.py   # default repository construction
│   ├── check.py      # BigQuery connection smoke test
│   ├── placeholder.py
│   └── queries/
│       ├── common.py    # shared SQL-building helpers
│       └── gamelogs.py  # gamelogs SQL builders (home summary)
└── assets/           # theme.css + logo.svg

```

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

### Dynamic routes

`/browse/<id>` is served by a `DynamicRoute` in the registry. Its layout receives the
remaining path segment:

```python
def layout(record_id: str):
    ...
```

## Customising the look

- **Branding & nav**: `src/dash_app/config.py`.
- **Colors, spacing, dark theme**: `src/dash_app/assets/theme.css`
  (`--mp-*` CSS variables) plus the `PRIMARY_COLOR` tokens in `config.py`.
- **Logo**: replace `src/dash_app/assets/logo.svg`.

## Data

Environment configuration is read by `settings.py`. The BigQuery execution layer lives
in `data/client.py`, shared SQL helpers live in `data/queries/common.py`, the first
gamelogs query builder lives in `data/queries/gamelogs.py`, typed results live in
`data/models.py`, the repository API lives in `data/repository.py`, default wiring lives
in `data/provider.py`, and `data/check.py` provides a connection smoke test. Remaining
query builders are planned. Existing home, browse, and detail pages still use fake data
from `data/placeholder.py`.
