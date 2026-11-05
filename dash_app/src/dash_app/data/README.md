# Data Layer

This document explains the `dash_app` data layer: what it is, why it exists, which
problems it solves, how its components fit together, and how to extend it safely.

It documents both the **current** state and the **planned** BigQuery implementation so
that future contributors can understand the design before writing code.

---

## 1. Current status

### Implemented today

```text
dash_app/src/dash_app/
├── settings.py          # typed environment configuration
└── data/
    ├── README.md        # this document
    ├── __init__.py      # package marker
    ├── errors.py        # data-layer exception hierarchy
    ├── client.py        # BigQuery client + query execution
    ├── models.py        # typed result contracts
    ├── repository.py    # high-level data API + caching
    ├── provider.py      # default repository construction
    ├── check.py         # connection smoke test
    ├── placeholder.py   # fake in-memory data for the template pages
    └── queries/
        ├── __init__.py  # query-builder package marker
        ├── common.py    # shared SQL-building helpers
        └── gamelogs.py  # gamelogs SQL builders (home summary)
```

`settings.py`, `errors.py`, `client.py`, `models.py`, `repository.py`, `provider.py`,
`check.py`, the shared query helpers, and the first gamelogs query builder are
implemented. The Dash app still uses `placeholder.py` for the home, browse, and detail
pages; the remaining query builders and app wiring are not implemented yet.

### Planned next

```text
dash_app/src/dash_app/
└── data/
    └── queries/
        └── leagueleaders.py
```

The first real feature will be the home page reading aggregate statistics from BigQuery;
the season chart comes next. Later features include the Stat Finder and the Data
Explorer/SQL.

---

## 2. What is the data layer?

The data layer is the part of `dash_app` that knows **where data comes from** and **how
to retrieve it**.

It sits between the Dash UI and external data systems:

```text
Dash pages / callbacks / components
                │
                ▼
        data/repository.py
                │
                ▼
        data/queries/*.py
                │
                ▼
         data/client.py
                │
                ▼
          BigQuery
```

The data layer should answer questions like:

- What is the total number of games in the gamelogs table?
- How many points were scored per season?
- What were the highest-scoring player games last season?
- Which tables and columns are available?

The Dash layer should never care whether those answers come from BigQuery, a local
Parquet file, DuckDB, a cache, or a future API.

---

## 3. Why is the data layer needed?

Without a data layer, the app becomes tightly coupled to its data source. Typical
problems:

- SQL strings spread across pages and callbacks.
- Google Cloud configuration spread across many files.
- Hardcoded table names and project IDs.
- Credentials or client objects created in multiple places.
- Pages become impossible to test without a real database.
- Changing from raw BigQuery tables to curated gold-layer marts requires rewriting UI
  code.
- A failed query crashes the whole page instead of showing a useful error.
- Repeated identical queries increase latency and BigQuery cost.

A dedicated data layer solves these problems by giving the app one stable internal API.

### Problems solved

#### 3.1 Separation of concerns

Dash pages focus on layout and user interaction. The data layer focuses on retrieving
and shaping data. Neither needs to know the other's implementation details.

#### 3.2 Testability

Query builders can be tested as pure functions. Repositories can be tested with a fake
query runner. Normal tests require no network and no credentials.

#### 3.3 Source independence

Today the source is raw BigQuery tables. Later it may be:

- curated BigQuery gold-layer views/marts;
- a different project or dataset;
- a DuckDB-backed service;
- an API.

The repository boundary means the UI can stay the same.

#### 3.4 Configuration safety

Environment variables are read and validated in one place (`dash_app/src/dash_app/settings.py`). Missing or
invalid configuration fails with a clear error instead of producing confusing failures
deep inside a callback.

#### 3.5 Security

User input is passed to BigQuery as query parameters, not interpolated into SQL strings.
Table identifiers are validated. Future SQL Explorer queries will be dry-run, allowlisted,
and byte-limited. The app uses read-only credentials.

#### 3.6 Cost and latency control

Every query gets a byte limit and timeout. Small dashboard results are cached. Repeated
home-page visits do not hit BigQuery every time.

#### 3.7 Consistent error handling

BigQuery exceptions are translated into a small data-layer exception hierarchy. Pages can
show friendly notifications while technical details are logged server-side.

#### 3.8 Clear ownership

Each file has one job. This makes code review, debugging, and onboarding easier, and it
makes the project look production-shaped in a portfolio.

---

## 4. Boundaries and dependency rules

### Allowed dependency direction

```text
pages / callbacks / components  →  data/repository.py  →  data/queries/*  →  data/client.py
                                                                              ↓
                                                                          BigQuery
```

### Strict rules

- `data/` must **not** import `dash`, `plotly`, `pages`, `callbacks`, or `components`.
- Only `data/client.py` should import `google.cloud.bigquery`.
- Only `data/queries/` should contain SQL.
- Pages and callbacks call repository functions; they never call the BigQuery client.
- Table names come from validated settings, never from UI code.
- User-supplied values must be query parameters, never string concatenation.
- The repository returns typed models or pandas DataFrames, not raw BigQuery rows.
- `dash_app/src/dash_app/settings.py` may be imported by both the Dash layer and the data layer, but it must
  remain framework-agnostic.

### What does not belong in the data layer

- Dash components (`html.Div`, `dcc.Graph`, `dash_table.DataTable`).
- Plotly figure construction.
- Callback registration.
- Page routing or navigation.
- CSS or UI text.
- Business rules about how a chart looks.

Chart construction belongs in the page or callback layer. The data layer should return
the numbers, not the visualization.

---

## 5. Request flow: home page example

Planned flow:

```text
1. User opens "/"
2. Dash navigation callback calls registry.resolve("/")
3. home.layout() calls get_repository().home_summary()
4. Repository checks its TTL cache
5. On a cache miss:
   a. Repository asks queries/gamelogs.py for SQL
   b. client.py runs the query with parameters, byte limit, and timeout
   c. Repository converts the row into a HomeSummary model
   d. Repository stores the model in its cache
6. home.layout() builds stat cards from the HomeSummary
7. The page is rendered
```

For the season chart, the same flow returns a pandas DataFrame, which the page converts
into a Plotly figure.

### Why this flow

- The UI remains simple: it asks for a named result, not SQL.
- The data layer owns caching and BigQuery concerns.
- If the query fails, the page can show a notification without leaking internals.
- Tests can replace the repository or query runner without touching the page.

---

## 6. File-by-file reference

This section documents every current and planned file. Files marked **planned** do not
exist yet; their contracts are defined here so implementation is consistent.

---

### `README.md`

**Purpose:** Explain the data layer, its boundaries, components, and conventions.

**Why it exists:** The layer has multiple small files with specific responsibilities.
Without an overview, contributors are likely to put SQL in pages or BigQuery calls in
callbacks.

**Contains:**

- architecture and dependency rules;
- file-by-file responsibilities;
- data source notes;
- security, caching, and error-handling conventions;
- testing and extension instructions.

**Does not contain:** executable code or secrets.

---

### `__init__.py` (current)

**Purpose:** Marks `dash_app.data` as a Python package.

**Why it exists:** Python needs a package marker for imports such as
`from dash_app.data import provider`.

**Current state:** Contains only a package docstring.

**Recommended future state:** Keep it lightweight. Do not create the BigQuery client or
load environment variables at import time. Optionally re-export a stable public API
later, but avoid side effects.

**Why avoid import side effects:** Importing a module should not require credentials or
make network calls. Otherwise tests and tooling break in environments where BigQuery is
not configured.

---

### `settings.py` (current, at `dash_app/src/dash_app/settings.py`)

**Purpose:** Read, validate, and expose application configuration.

**Why it exists:** Configuration should not be scattered across pages, callbacks, and
data modules. One typed settings object makes the app easier to configure and test.

**Current fields:**

```python
@dataclass(frozen=True)
class Settings:
    project_id: str
    bq_location: str
    gamelogs_dataset: str
    gamelogs_table: str
    leagueleaders_dataset: str
    max_bytes_billed: int
    query_timeout_seconds: int
    cache_ttl_seconds: int
```

**Environment variables:**

| Variable | Purpose | Example |
|---|---|---|
| `PROJECT_ID` | BigQuery project | `your-gcp-project` |
| `BQ_LOCATION` | Query job location | `us-central1` |
| `BQ_GAMELOGS_DATASET` | Gamelogs dataset | `gamelogs_regular_season` |
| `BQ_GAMELOGS_TABLE` | Gamelogs table | `gamelogs` |
| `BQ_LEAGUELEADERS_DATASET` | League leaders dataset | `leagueleaders` |
| `BQ_MAX_BYTES_BILLED` | Per-query cost ceiling in bytes | `200000000` |
| `BQ_QUERY_TIMEOUT_SECONDS` | Query timeout | `30` |
| `CACHE_TTL_SECONDS` | Dashboard cache lifetime | `300` |

**Design decisions:**

- Use a frozen dataclass instead of a dict so fields are discoverable and immutable.
- Validate required values and integer parsing at startup.
- Validate dataset/table identifiers with an allowlist regex.
- Do not call `load_dotenv()` here. The app entry point is responsible for loading
  `.env`; the data layer reads the process environment.
- Do not expose credentials. `GOOGLE_APPLICATION_CREDENTIALS` is handled by Google
  libraries through ADC.

**What it must not do:** Run queries, create clients, import Dash, or contain secrets.

**Testing:** Missing `PROJECT_ID` raises a clear error; defaults work; invalid integers
fail; invalid table identifiers fail.

---

### `errors.py` (current)

**Purpose:** Define a small exception hierarchy for data-layer failures.

**Why it exists:** The UI should not need to catch raw `google.api_core` exceptions or
inspect BigQuery error strings. A stable hierarchy makes error handling explicit.

**Current hierarchy:**

```text
DataError
├── ConfigurationError
└── QueryExecutionError
    └── QueryTimeoutError
```

`QueryRejectedError` / `QueryTooExpensiveError` can be added when the SQL Explorer is
implemented.

**Responsibilities:**

- provide user-safe error categories;
- optionally hold a technical cause for server-side logging;
- avoid leaking credentials or full internal details to the UI.

**What it must not do:** Format Dash components or decide UI text.

**Testing:** Repository/client tests assert that low-level failures become the expected
data-layer exception.

---

### `client.py` (current)

**Purpose:** Own the BigQuery client and execute SQL.

**Why it exists:** BigQuery-specific details should live in exactly one place: client
creation, job configuration, byte limits, timeouts, conversion to pandas, and logging.

**Current interface:**

```python
class BigQueryRunner:
    def __init__(self, settings: Settings): ...
    def query_df(
        self,
        sql: str,
        params: Sequence[QueryParameter] | None = None,
        *,
        query_name: str | None = None,
    ) -> pd.DataFrame: ...
```

**Responsibilities:**

- lazily create and reuse one `bigquery.Client` per process, guarded by a lock;
- build a `QueryJobConfig` for every query;
- set `use_query_cache=True`;
- set `maximum_bytes_billed=settings.max_bytes_billed`;
- pass user values as query parameters;
- wait with `job.result(timeout=settings.query_timeout_seconds)`;
- convert rows with `to_dataframe(create_bqstorage_client=False)`;
- log duration, bytes processed, cache-hit status, and row count;
- map `TimeoutError` to `QueryTimeoutError` and attempt to cancel the job;
- map `DefaultCredentialsError` to `ConfigurationError`;
- map `GoogleAPICallError` to `QueryExecutionError`.

The runtime dependencies for this module are `google-cloud-bigquery`, `db-dtypes`, and
`pyarrow`. They are declared in `dash_app/pyproject.toml`.

**Why a lazy client:**

- Importing modules should not require credentials.
- The app can start in environments where BigQuery is not used.
- One client is reused efficiently across requests.

**Why `create_bqstorage_client=False` initially:**

- The Storage API adds setup complexity.
- Dashboard results are small.
- It avoids confusing local credential/network issues.

**Why byte limits and timeouts:**

- Protect against accidental large scans.
- Protect the web request from hanging indefinitely.
- Prepare the same runner for the future SQL Explorer.

**What it must not do:** Build SQL, know about home-page metrics, or return Dash
components.

**Testing:** Unit tests should use a fake runner, not the real client. A separate
integration test can exercise the real connection when explicitly enabled.

---

### `models.py` (current)

**Purpose:** Define typed results returned by the repository.

**Why it exists:** Returning dictionaries everywhere makes field names easy to mistype
and hides the contract. Typed models document what the UI can rely on.

**Current model:**

```python
@dataclass(frozen=True, slots=True)
class HomeSummary:
    player_game_rows: int
    games: int
    players: int
    teams: int
    seasons: int
    first_game_date: date | None
    last_game_date: date | None
```

The field names match the aliases returned by `home_summary_sql`. The repository will
convert the query result into this model.

**Future models:**

- `PlayerGameLeader` / `StatLeader`
- `TeamGameLeader`
- `SeasonSummary`
- `TableInfo` / `ColumnInfo` for the Data Explorer catalog

**Design decisions:**

- Use frozen dataclasses for small immutable results.
- Use pandas DataFrames for tabular result sets.
- Keep models free of Dash/Plotly and BigQuery types.
- Convert BigQuery nullable values deliberately in the repository (e.g. `None`, Python
  `int`, `date`).

**What it must not do:** Contain SQL, client code, or UI formatting.

**Testing:** Repository tests assert that query results map to the correct model fields.

---

### `repository.py` (current)

**Purpose:** Provide the application’s high-level data API.

**Why it exists:** Pages should ask for domain concepts (`home_summary`), not construct
SQL or know table names. The repository is the seam between the Dash layer and the data
source.

**Current API:**

```python
class BigQueryRepository:
    def home_summary(self, *, force: bool = False) -> HomeSummary: ...
    def clear_cache(self) -> None: ...
```

`season_points()` will be added when its query builder exists.

**Responsibilities:**

- choose the correct query builder;
- pass the validated table identifier from `queries.common`;
- execute through `BigQueryRunner`;
- map the result DataFrame into `HomeSummary`;
- cache small results with a TTL;
- expose `force=True` to bypass the cache;
- expose `clear_cache()` for tests and manual refresh.

**Caching design:**

- Use `cachetools.TTLCache`.
- Protect it with a `threading.Lock` because Dash/Flask may serve requests from multiple
  threads.
- Include the table identity in the cache key so changing configuration does not return
  stale data from a different table.
- Do not cache large SQL Explorer result sets indefinitely.

**Why cache in the repository rather than in the client:**

- The repository knows which results are small and safe to cache.
- The client should remain a generic query executor.
- Future endpoints can decide their own cache behavior.

**What it must not do:** Build Dash components, create Plotly figures, or read
environment variables directly.

**Testing:** Use a fake runner returning small DataFrames; assert mapping, cache hits,
cache bypass, and error translation.

---

### `provider.py` (current)

**Purpose:** Build the default repository from settings.

**Why it exists:** Pages need a simple way to get a repository without duplicating client
construction. A provider centralizes that wiring and makes it easy to replace in tests.

**Current API:**

```python
def build_repository(settings: Settings) -> BigQueryRepository: ...
def get_repository() -> BigQueryRepository: ...
```

- `build_repository(settings)` constructs a repository from an explicit `Settings`
  instance, which is useful in tests.
- `get_repository()` uses `get_settings()` and caches the resulting repository with
  `functools.lru_cache`.

**Design decisions:**

- Cache the repository so one instance/client is reused per process.
- Keep construction lazy.
- Avoid module-level network calls or credential reads.
- In tests, call `get_repository.cache_clear()` or inject a fake repository.

**Alternative:** `create_app()` can accept an optional repository for dependency
injection. Either approach is acceptable; do not create clients inside page modules.

**What it must not do:** Contain SQL or page-specific logic.

---

### `check.py` (current)

**Purpose:** Provide a small connection smoke test.

**Why it exists:** When local credentials or environment settings are wrong, a focused
check is faster than starting Dash and inspecting a page.

**Current behavior:**

```bash
uv run --project dash_app --env-file .env python -m dash_app.data.check
```

- validates settings;
- creates the BigQuery runner;
- runs `SELECT 1`;
- runs the home-summary query (by default);
- prints the project, location, gamelogs table, and summary counts;
- supports `--skip-summary` for a fast connectivity-only check.

Exit codes:

- `0` — success;
- `1` — data/query failure;
- `2` — configuration error.

**Rules:** Never print credentials, key contents, or full environment dumps.

**What it must not do:** Become a second repository or duplicate production queries
unnecessarily.

---

### `placeholder.py` (current)

**Purpose:** Provide fake in-memory data so the template UI runs without a database.

**Why it exists:**

- The original template needed to run out of the box.
- UI development should not require BigQuery credentials.
- Some pages (`/browse`, `/browse/<id>`) still depend on it.

**Current API:**

| Function | Purpose |
|---|---|
| `records()` | Return a cached pandas DataFrame of fake records |
| `get_record(record_id)` | Return one fake record or `None` |
| `categories()` | Return available fake categories |
| `statuses()` | Return available fake statuses |

**Current users:**

- `pages/home.py` (until replaced with real data)
- `pages/list.py`
- `pages/detail.py`
- `callbacks/search.py`

**Important:** None of this is real NBA data. Do not use these values for analytics or
feature decisions.

**Future role:** Keep it for UI-only development and component tests. Real-data pages
should call the repository instead. If a global placeholder mode is added, make it an
explicit setting; never silently fall back to fake data in production.

**What it must not do:** Pretend to be the real data source or leak into real-data
queries.

---

### `queries/__init__.py` (current)

**Purpose:** Marks the query-builder subpackage.

**Why it exists:** SQL builders are grouped together and kept separate from execution
and UI concerns.

**Current state:** Contains only a package docstring. Keep it side-effect free.

---

### `queries/common.py` (current)

**Purpose:** Hold shared SQL helpers, allowlists, and data-quirk expressions.

**Why it exists:** Multiple query builders need the same table qualification,
identifier validation, stat-column validation, and date/player handling. Duplicating
those rules causes drift and makes SQL injection mistakes more likely.

**Current responsibilities:**

- build and validate fully qualified table identifiers
  (`qualified_table`, `gamelogs_table_id`, `leagueleaders_dataset_id`,
  `leagueleaders_table_id`);
- validate project/dataset/table/alias identifiers;
- define the allowed gamelogs stats (`GAMELOGS_STAT_COLUMNS`) and validate stat names
  with `stat_column`;
- provide `team_stat_expression` for correct team-level aggregation, including
  recomputing percentages from makes and attempts;
- map highest/lowest to SQL sort directions with `sort_direction`;
- encode known data quirks:
  - `parsed_game_date` uses `SAFE_CAST(GAME_DATE AS DATE)`;
  - `player_id_expression` casts `PLAYER_ID` from FLOAT to INT64;
  - `minutes_played_filter` excludes DNP rows with `MIN > 0`;
- validate SQL aliases before using them as column prefixes.

**Important data facts:**

- `gamelogs.GAME_DATE` is a string.
- `gamelogs.SEASON_ID` is a string.
- `gamelogs.PLAYER_ID` is a float and should be cast when comparing to integer IDs.
- `leagueleaders` table names use `season_YYYY-YY`.
- There is no team game-log table; team stats must be aggregated from player rows.

**What it must not do:** Execute SQL, import the BigQuery client, or import Dash.

---

### `queries/gamelogs.py` (current)

**Purpose:** Build SQL for the `gamelogs_regular_season` dataset.

**Why it exists:** Home-page metrics, the future Stat Finder, and other features all
query the same table. Keeping their SQL together makes patterns and performance
considerations visible.

**Current builders:**

```python
def home_summary_sql(table_id: str) -> str: ...
```

`home_summary_sql` returns one aggregate query for the home-page cards:

- count player-game rows;
- count distinct games, players, teams, and seasons;
- find first/last game dates.

It uses `queries/common.py` for the parsed date expression and the `PLAYER_ID` cast.

**Planned builders:**

```python
def season_points_sql(table_id: str) -> str: ...
```

Later builders will add player-game stat extremes, team-game aggregates, date/season
filters, and percentage stats with minimum attempts.

**Rules:**

- Pure functions returning SQL.
- `table_id` must come from a validated source such as
  `common.gamelogs_table_id(settings)`.
- No user input interpolated into SQL text.
- Validate stat names and directions via allowlists.
- Keep `MIN > 0` and minimum-attempt rules explicit.
- Label team aggregates as sums of player box-score rows.

**Testing:** Assert the generated SQL contains the expected table, columns, filters, and
parameters; test every allowlisted stat/direction combination.

---

### `queries/leagueleaders.py` (planned, future)

**Purpose:** Build SQL for the `leagueleaders` season tables.

**Why it exists:** Season leaderboards are a separate data shape from game logs and
deserve their own builder.

**Planned responsibilities:**

- select a single season table safely;
- optionally union multiple seasons;
- inject a `season` column from the table name;
- handle the `PLAYER` / `TEAM` column names;
- support ranking and leaderboard queries.

**Preferred long-term approach:** Use a curated gold view/table with a real `season`
column instead of many `UNION ALL` branches in the app.

**What it must not do:** Leak season-table naming logic into pages.

---

## 7. Core design concepts

### 7.1 Configuration is validated once

All environment reads live in `dash_app/src/dash_app/settings.py`. If a required value is missing, the app
fails with a clear `ConfigurationError` instead of a confusing BigQuery authentication
error later.

### 7.2 Credentials use ADC

The app uses Application Default Credentials. Locally, `.env` points
`GOOGLE_APPLICATION_CREDENTIALS` at `secrets/service-account.json`. That file must never
be opened, scanned, copied, printed, or committed. Production should use an attached
service account instead of a key file.

### 7.3 The client is generic; the repository is specific

`client.py` knows how to run any SQL safely. It does not know what “home summary” means.
`repository.py` knows the app’s data concepts and chooses which query to run.

### 7.4 SQL builders are pure

Given the same table identifier and parameters, a query builder always returns the same
SQL. This makes it trivial to unit test without BigQuery.

### 7.5 Results are typed

Small results become dataclasses. Tabular results become DataFrames. Raw BigQuery rows
do not escape the data layer.

### 7.6 Failures are translated

No `google.cloud.exceptions` or `api_core` exception should reach a Dash callback. The
client translates them into `DataError` subclasses; the UI decides how to present them.

### 7.7 Caching is deliberate

Only small, frequently requested dashboard results are cached. Caching is not a blanket
wrapper around every query. Large or user-specific SQL Explorer results need a different
policy.

---

## 8. BigQuery connection design

### Local authentication

```env
PROJECT_ID=your-gcp-project
GOOGLE_APPLICATION_CREDENTIALS=secrets/service-account.json
BQ_LOCATION=us-central1
```

The service account should have:

- `roles/bigquery.jobUser` at project level;
- `roles/bigquery.dataViewer` on the relevant datasets.

Never grant editor/owner/admin roles to the application.

### Production authentication

Attach a dedicated read-only service account to Cloud Run. Do not bundle or download a
key file in production.

### Query job configuration

Every query should use:

```python
QueryJobConfig(
    use_query_cache=True,
    maximum_bytes_billed=settings.max_bytes_billed,
    query_parameters=params,
)
```

and wait with a timeout. This applies to dashboard queries now and to the SQL Explorer
later.

### Why BigQuery is a gold layer, not the whole pipeline

The long-term plan is:

```text
raw data in open table formats
        ↓
DuckDB transformations
        ↓
BigQuery gold tables/views
        ↓
dash_app data layer
```

The data layer should read gold-layer tables through configurable names. It should not
assume that BigQuery is where raw ingestion or transformation happens.

---

## 9. SQL and security rules

### Non-negotiable rules

1. Never interpolate user input into SQL text.
2. Use `ScalarQueryParameter` / `ArrayQueryParameter` for values.
3. Validate table identifiers from configuration.
4. Use allowlists for stat names, directions, sort keys, and table names.
5. Set `maximum_bytes_billed` and a timeout on every query.
6. Use read-only credentials.
7. Treat arbitrary SQL execution as a high-risk feature.

### Future SQL Explorer

The Data Explorer will add guardrails on top of these rules:

- dry-run first;
- accept only read-only statements;
- validate referenced tables against an allowlist;
- reject queries estimated above the byte limit;
- cap returned rows;
- require authentication or a feature flag before exposing arbitrary SQL publicly;
- consider rate limiting if internet-facing.

Do not rely on string replacement alone to “sanitize” SQL.

---

## 10. Data sources and query targets

### `gamelogs_regular_season.gamelogs`

- Player-game grain.
- Approximately 1,013,087 rows.
- `GAME_DATE` and `SEASON_ID` are strings.
- `PLAYER_ID` is `FLOAT`; cast it when comparing to integer IDs.
- No team-level game-log table.
- Team stats must be aggregated from player rows, which is approximate for team
  rebounds/turnovers.

### `leagueleaders.season_YYYY-YY`

- One table per season, from `season_2000-01` through `season_2025-26`.
- No season column; the season is encoded in the table name.
- `PLAYER` / `TEAM` are display names, unlike `gamelogs`.
- Prefer a future unified gold view with a real `season` column.

### Formats to validate before finalizing queries

- exact `GAME_DATE` format;
- exact `SEASON_ID` convention;
- DNP representation (`MIN = 0`, `NULL`, or absent);
- traded-player rows per game;
- null/zero team IDs;
- whether team sums match official team totals.

---

## 11. Caching

### What is cached

- Home summary (`HomeSummary`).
- Season chart data (small DataFrame).
- Future small metadata/options results (players, teams, seasons).

### What is not cached initially

- Large arbitrary SQL results.
- User-specific results that may contain sensitive or rapidly changing data.
- Anything whose memory footprint is not bounded.

### Cache properties

- TTL from `CACHE_TTL_SECONDS`, default 300 seconds.
- Per-process, in-memory.
- Protected by a lock for thread safety.
- Key should include the dataset/table identity and query parameters.
- `force=True` bypasses the cache for tests or manual refresh.

### Limitations

- Multiple Cloud Run instances each have their own cache.
- BigQuery’s own result cache already helps identical queries.
- If shared caching becomes necessary, replace the in-memory cache with Redis or a
  similar shared store behind the same repository API.

---

## 12. Error handling

### Rules

- Log technical details server-side.
- Show users a short, friendly message.
- Never expose credentials, full SQL, stack traces, or internal project details.
- Distinguish configuration errors from transient query errors.
- Use `DataError` subclasses so callers do not depend on BigQuery internals.

### Example user message

> Data is temporarily unavailable. Please try again later.

### Example server log metadata

- query name (not necessarily full SQL);
- duration;
- bytes processed;
- cache hit;
- error type.

---

## 13. Testing strategy

### Unit tests (no network)

Implemented in `dash_app/tests/unit/`.

- `settings`: required values, defaults, invalid integers, invalid identifiers.
- `queries`: exact SQL/parameter output for each mode.
- `repository`: row-to-model mapping, caching, `force=True`, error translation.
- `client`: job configuration and exception wrapping, using mocks.
- `common`: table qualification, stat allowlist, date/season helpers.

### Integration test (opt-in)

Implemented in `dash_app/tests/integration/`. It is skipped unless explicitly enabled.

Run all tests normally:

```bash
uv run --project dash_app pytest dash_app/tests
```

Run the real BigQuery check:

```bash
RUN_BQ_INTEGRATION=1 uv run --project dash_app --env-file .env \
    pytest dash_app/tests/integration -q
```

The test should:

- build the real repository from settings;
- run `home_summary(force=True)`;
- assert positive counts;
- avoid printing credentials or full environment dumps.

### What must remain true

- Normal `pytest` runs require no credentials and no network.
- Tests never read `secrets/service-account.json` directly.
- Tests never depend on BigQuery being available.

---

## 14. How to add a new data feature

1. Define what the UI needs as a typed result or DataFrame.
2. Add or extend a query builder in `queries/`.
3. Add a repository method that:
   - validates inputs;
   - calls the builder;
   - executes through the runner;
   - maps the result;
   - decides whether to cache.
4. Add unit tests for the SQL builder and repository mapping.
5. Wire the page/callback to the repository method.
6. Add an integration test if the query is important or complex.
7. Update this README if the new file or pattern changes the architecture.

### Example: Stat Finder

- `queries/gamelogs.py`: build player/team/date stat queries.
- `repository.py`: `top_player_games(...)`, `top_team_games(...)`.
- `pages/stats.py`: filters and results layout.
- `callbacks/stats.py`: read filters and call the repository.
- Tests: every allowlisted stat/direction, lowest-percentage attempts rule, parameter
  binding.

### Example: Data Explorer

- `queries/common.py`: table allowlist/validation.
- New catalog functions in `repository.py` or a dedicated catalog module.
- `client.py`: dry-run support for SQL validation.
- `pages/explorer.py` and `callbacks/explorer.py`.
- Tests for rejected statements and byte limits.

---

## 15. Migrating to the gold layer

When `pipelines` starts publishing curated BigQuery tables/views:

1. Add their names to settings, e.g. `BQ_GAMELOGS_DATASET=marts` and
   `BQ_GAMELOGS_TABLE=player_game`.
2. Update query builders only if column names change.
3. Keep the repository/page APIs stable.
4. Prefer stable views with typed dates and a real `season` column.
5. Document the data contract, grain, and update cadence.

The goal is that switching from raw to gold data is a configuration/schema change, not a
UI rewrite.

---

## 16. Anti-patterns

Avoid these:

- `import google.cloud.bigquery` in a page or callback.
- SQL strings in `pages/` or `callbacks/`.
- `os.getenv()` scattered across modules.
- Hardcoded project/dataset/table names.
- Creating a new BigQuery client per request.
- Interpolating user input into SQL text.
- Returning raw BigQuery `Row` objects to the UI.
- Rendering Plotly figures inside the data layer.
- Caching huge result sets without bounds.
- Silently falling back to fake data in production.
- Logging credentials or full environment dumps.
- Reading or scanning `secrets/service-account.json`.
- Putting placeholder data into real analytical queries.

---

## 17. Glossary

| Term | Meaning |
|---|---|
| ADC | Application Default Credentials; Google’s standard credential discovery |
| BigQuery Runner | The data-layer component that executes SQL through the BigQuery client |
| Query builder | Pure function that returns SQL and parameters |
| Repository | High-level data API used by pages/callbacks |
| Model | Typed dataclass representing a domain result |
| Gold layer | Curated, trusted BigQuery tables/views intended for consumption |
| Mart | A curated table/view for a specific analytical purpose |
| TTL cache | Cache whose entries expire after a fixed time |
| Parameterized query | SQL where values are passed separately, not concatenated |
| Dry run | BigQuery validation/estimate without executing or billing the query |

---

## 18. Open questions and TODOs

- Confirm exact `GAME_DATE` and `SEASON_ID` formats with read-only queries.
- Confirm whether team leaderboards may use “sum of player box score” until a team-game
  mart exists.
- Decide whether to keep a `DATA_SOURCE=placeholder` fallback for UI development.
- Decide when to introduce gold-layer table names in configuration.
- Add tests for the remaining planned modules.
- Run the live BigQuery integration test when credentials are available.
- Replace placeholder home stats/chart with real repository data.
