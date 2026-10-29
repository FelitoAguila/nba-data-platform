## Quickstart

```bash
uv sync
uv run dash_app       # or: uv run python -m dash_template
```

Then open <http://localhost:8050>.

Environment variables (all optional):

| Variable | Default | Purpose |
| --- | --- | --- |
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8050` | Port |
| `DASH_DEBUG` | `true` | Enable Dash debug mode |

## Project layout

```
src/dash_app/
├── app.py            # create_app() factory + entry point
├── config.py         # branding, theme tokens, navigation
├── utils.py          # is_active() helper
├── components/       # shell, navbar, sidenav, page header, footer, search, cards, Bulma helpers
├── pages/            # page layouts + registry
├── callbacks/        # navigation, search, sidenav, theme
├── data/placeholder.py
└── assets/           # theme.css + logo.svg

```

## Adding a page

1. **Create the page module** in `src/dash_template/pages/`, exposing a `layout()`
   function that returns Dash components:

   ```python
   # src/dash_template/pages/reports.py
   from dash import html
   from ..components import bulma as b

   def layout():
       return b.section(b.container([b.title("Reports", size=2)]))
   ```

2. **Register it** in `src/dash_template/pages/registry.py`:

   ```python
   from . import reports

   STATIC_PAGES = {
       ...,
       "/reports": Page("Reports", "/reports", reports.layout),
   }
   ```

3. **Add a navigation entry** in `src/dash_template/config.py` (`NAV_LINKS`,
   `ABOUT_MENU`).

4. **Add callbacks** (optional) in `src/dash_template/callbacks/` and register them in
   `callbacks/__init__.py`.

### Dynamic routes

`/browse/<id>` is served by a `DynamicRoute` in the registry. Its layout receives the
remaining path segment:

```python
def layout(record_id: str):
    ...
```

## Customising the look

- **Branding & nav**: `src/dash_template/config.py`.
- **Colors, spacing, dark theme**: `src/dash_template/assets/theme.css`
  (`--mp-*` CSS variables) plus the `PRIMARY_COLOR` tokens in `config.py`.
- **Logo**: replace `src/dash_template/assets/logo.svg`.

## Data

All content is placeholder and lives in `src/dash_template/data/placeholder.py`
(a small pandas DataFrame). Replace it with your own data source; nothing else depends on
its specifics beyond the browse/detail pages.