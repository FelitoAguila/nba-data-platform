# Source Contract — nba_api (v1)

Status: **v1 decisions recorded; 2026-27 profiled; historical validation pending**

Last verified: **2026-12-08**

This document describes the `nba_api` sources that the first pipeline version will use.
It is intentionally written before the ingestion code.

A source contract describes what the source gives us: grain, keys, schema, semantics,
coverage, behavior, limitations, and open questions.

It is not the ingestion plan. The ingestion plan lives in
[`ingestion-spec.md`](ingestion-spec.md).

---

## 1. Source identity

```text
Source system: nba_api
Underlying data provider: NBA Stats
Access type: Python package; live HTTP requests to stats.nba.com
Package version: must be recorded at every ingestion run
Authentication: none configured
Official stability: not an official/guaranteed API contract
```

`nba_api` is a Python client for the NBA Stats website endpoints. It is useful and widely
used, but it is not an official, versioned data product with guarantees.

Consequences:

- endpoints may change;
- requests may be rate-limited or blocked;
- responses may be incomplete or temporarily unavailable;
- docs may lag behind actual behavior;
- the package version matters for the bundled static data;
- we must validate the real response before relying on assumptions.

---

## 2. Source inventory for the initial version

| Entity | Access | Grain | Network? | Current status |
|---|---|---|---|---|
| Teams | `nba_api.stats.static.teams` | team | No | Verified |
| Players | `nba_api.stats.static.players` | player | No | Verified |
| Player game logs | `LeagueGameFinder(player_or_team_abbreviation="P")` | player-game | Yes | Verified for one season sample |

The notebook `notebooks/source-discovery.ipynb` was used as the initial empirical source
discovery.

---

# 3. Static teams

## 3.1 Access

```python
from nba_api.stats.static import teams

teams.get_teams()
```

## 3.2 What one row represents

One row per team in the package's static team list.

## 3.3 Observed volume

```text
30 teams
```

for the tested `nba_api` package version.

## 3.4 Observed schema

| Field | Observed type | Nullable? | Meaning |
|---|---|---|---|
| `id` | integer | probably no | NBA team identifier |
| `full_name` | string | probably no | e.g. `Boston Celtics` |
| `abbreviation` | string | probably no | e.g. `BOS` |
| `nickname` | string | probably no | e.g. `Celtics` |
| `city` | string | probably no | e.g. `Boston` |
| `state` | string | likely yes | e.g. `Massachusetts`; may be null/empty for some teams |
| `year_founded` | integer | probably no | franchise founding year |

## 3.5 Provisional primary key

```text
id
```

## 3.6 Semantics and caveats

- This is a **current franchise reference list**, not a full historical team-name history.
- Historical game logs may contain names or abbreviations that differ from the current
  static team list.
- Teams may have relocated or changed names while retaining the same franchise ID.
- Do not assume static `full_name` equals the historical `TEAM_NAME` in game logs.
- `year_founded` is metadata about the franchise, not necessarily the first season in the
  dataset.
- This data ships with the package, so freshness is tied to the installed `nba_api`
  version.

## 3.7 Initial quality rules

- exactly 30 rows for the current NBA list;
- `id` is unique and non-null;
- `abbreviation` is non-empty;
- `full_name` is non-empty;
- `year_founded` is plausible;
- no duplicate `(id)` values.

## 3.8 Open questions

- Does the package include historical/defunct franchises? Observed list appears to be the
  current 30 teams.
- Are `state` values always present?
- How should historical team names be represented for old game logs?

The static team list is overwritten on each run in v1. See §9.

---

# 4. Static players

## 4.1 Access

```python
from nba_api.stats.static import players

players.get_players()
```

## 4.2 What one row represents

One row per player known to the static package data.

## 4.3 Observed volume

```text
5,198 players
```

for the tested package version.

## 4.4 Observed schema

| Field | Observed type | Nullable? | Meaning |
|---|---|---|---|
| `id` | integer | probably no | NBA player identifier |
| `full_name` | string | probably no | e.g. `Donovan Mitchell` |
| `first_name` | string | probably no | |
| `last_name` | string | probably no | |
| `is_active` | boolean | probably no | active status as of the package release |

## 4.5 Provisional primary key

```text
id
```

## 4.6 Semantics and caveats

- This is a static reference list, not a live roster.
- It includes retired/inactive players.
- `is_active` is a snapshot at package release time, not a live status.
- It does not contain team affiliation, positions, or biographical details.
- Player names may not be unique to a person in theory; IDs should be treated as the key.
- The current gamelogs data has about 3,590 distinct players, while the static list has
  about 5,198 players. This is expected because the static list covers a wider history
  and possibly players outside the loaded game-log seasons.

## 4.7 Initial quality rules

- `id` unique and non-null;
- `full_name` non-empty;
- `is_active` is boolean;
- no duplicate `(id)`;
- row count is plausible and recorded in the run manifest.

## 4.8 Open questions

- Is `is_active` updated in every package release?
- Are there duplicate IDs or name collisions?
- Should we use this list as the player dimension source, or derive the dimension from
  game logs?
- Do we need player bio data from another endpoint later?

---

# 5. Player game logs — LeagueGameFinder

## 5.1 Access used in source discovery

```python
from nba_api.stats.endpoints import leaguegamefinder

finder = leaguegamefinder.LeagueGameFinder(
    player_or_team_abbreviation="P",
    season_type_nullable="Regular Season",
    season_nullable="2026-27",
    timeout=60,
)

season_df = finder.league_game_finder_results.get_data_frame()
```

## 5.2 Important empirical finding

The documented `LeagueGameFinderResults` schema is usually described as team-level, but
the tested request with:

```python
player_or_team_abbreviation="P"
```

returned **player-game rows**, including `PLAYER_ID` and `PLAYER_NAME`.

This resolves the earlier ambiguity for the tested request:

```text
LeagueGameFinder with PlayerOrTeam=P returns player-game rows.
```

The empirical response must still be validated across historical seasons.

## 5.3 What one row represents

Provisional grain:

```text
one row per player per team per game
```

In most cases this should mean:

```text
one row per player per game
```

But the exact key must be validated with real historical data, especially for traded
players or unusual rows. It is unique for the tested `2026-27` season.

## 5.4 Observed volume

Profile run on **2026-11-24** using `nba_api==1.12.0`:

| Measure | Value |
|---|---|
| Player-game rows | 5,772 |
| Distinct games | 258 |
| Distinct players | 481 |
| Distinct teams | 30 |
| Date range | 2026-10-20 to 2026-11-23 |
| Rows per game | min 16, median 22, max 29 |
| Players per team-game | min 6, median 11, max 15 |

This is a partial season, not a full-season count. A later ingestion run on
**2026-12-08** returned 7,516 rows across 340 games and 492 players, confirming that
current-season volume grows as games are played. Record actual row counts in the
ingestion manifest.

## 5.5 Observed columns

The tested response had 30 columns:

```text
SEASON_ID
PLAYER_ID
PLAYER_NAME
TEAM_ID
TEAM_ABBREVIATION
TEAM_NAME
GAME_ID
GAME_DATE
MATCHUP
WL
MIN
PTS
FGM
FGA
FG_PCT
FG3M
FG3A
FG3_PCT
FTM
FTA
FT_PCT
OREB
DREB
REB
AST
STL
BLK
TOV
PF
PLUS_MINUS
```

## 5.6 Provisional schema and semantics

| Column | Observed/logical type | Nullable? | Meaning |
|---|---|---|---|
| `SEASON_ID` | string | probably no | 5-digit season code, e.g. `22026` |
| `PLAYER_ID` | integer-like | probably no | player identifier |
| `PLAYER_NAME` | string | probably no | display name |
| `TEAM_ID` | integer | probably no | team identifier |
| `TEAM_ABBREVIATION` | string | probably no | team abbreviation |
| `TEAM_NAME` | string | probably no | team display name at game time |
| `GAME_ID` | string | probably no | NBA game identifier |
| `GAME_DATE` | string | probably no | observed `YYYY-MM-DD` |
| `MATCHUP` | string | probably no | e.g. `UTA @ LAL` or `SAC vs. PHX` |
| `WL` | string | probably no | `W` or `L` for the player's team |
| `MIN` | integer | likely nullable/0 for DNP | minutes |
| `PTS` | integer-like | probably no | points |
| `FGM` | integer-like | probably no | field goals made |
| `FGA` | integer-like/float | probably no | field goals attempted |
| `FG_PCT` | float | likely nullable | field goal percentage |
| `FG3M` | integer-like/float | probably no | three-pointers made |
| `FG3A` | integer-like/float | probably no | three-pointers attempted |
| `FG3_PCT` | float | likely nullable | three-point percentage |
| `FTM` | integer-like | probably no | free throws made |
| `FTA` | integer-like/float | probably no | free throws attempted |
| `FT_PCT` | float | likely nullable | free throw percentage |
| `OREB` | integer-like/float | probably no | offensive rebounds |
| `DREB` | integer-like/float | probably no | defensive rebounds |
| `REB` | integer-like/float | probably no | total rebounds |
| `AST` | integer-like/float | probably no | assists |
| `STL` | integer-like/float | probably no | steals |
| `BLK` | integer-like/float | probably no | blocks |
| `TOV` | integer-like/float | probably no | turnovers |
| `PF` | integer-like/float | probably no | personal fouls |
| `PLUS_MINUS` | integer-like/float | probably no | plus/minus |

The current BigQuery gamelogs table stores `PLAYER_ID` as FLOAT, but the source may return
an integer-like value. Preserve the raw value and normalize types in the transformation
layer.

## 5.7 Provisional primary key

```text
(GAME_ID, PLAYER_ID)
```

Confirmed unique for the tested `2026-27` season: zero duplicates, zero duplicate full
rows.

If traded players produce multiple team rows for a game, a safer key may be:

```text
(GAME_ID, PLAYER_ID, TEAM_ID)
```

No same-game multi-team player appeared in `2026-27`, but this must still be validated
across history.

## 5.8 Season and date semantics

Observed:

```text
SEASON_ID = 22026
GAME_DATE = 2026-11-18
```

For `2026-27`, all 5,772 rows had `SEASON_ID = 22026`, all dates matched
`YYYY-MM-DD`, and all dates parsed successfully.

Likely meaning:

- leading `2` indicates regular season;
- remaining digits are the season start year (`2026` for 2026-27).

This must still be verified across older seasons before parsing season labels.

`GAME_DATE` appears as an ISO-like string and should be parsed with a strict date parser.

## 5.9 Matchup semantics

`MATCHUP` is relative to the player's team.

Examples:

```text
UTA @ LAL   # Utah away at Lakers
SAC vs. PHX # Sacramento home vs Phoenix
```

From this field we can derive:

- opponent abbreviation;
- home/away.

Do this in a transformation layer, not in raw ingestion.

## 5.10 Known or suspected quirks

- `FT_PCT` can be null when attempts are zero.
- Percentage fields are null exactly when the corresponding attempts are zero in the
  tested season.
- `MIN` may be null or zero for low-usage/DNP rows. In `2026-27`, two `MIN = 0` rows still
  had `FGA = 1`, so `MIN = 0` is not a reliable "did not play" flag.
- Historical seasons may use different date or season representations.
- `TEAM_NAME` is the name at game time, which may differ from the current static team
  list. In `2026-27`, static teams say `LA Clippers`, while game logs say
  `Los Angeles Clippers`; the abbreviation `LAC` matches.
- A player may appear multiple times if traded, depending on how the API represents it.
  In `2026-27`, two players appeared for multiple teams across different games, never for
  two teams in the same game.
- The static player list may lag the game logs. In `2026-27`, player `1643265`
  (Jonas Aidoo) appeared in a game log but was absent from `players.get_players()`.
- The endpoint may have a maximum response size and may truncate if not scoped by season.
  No truncation was observed for `2026-27`; the raw JSON row count matched the DataFrame.
- `game_id` filtering is documented as unreliable on LeagueGameFinder; use season/date
  scoping and filter client-side if needed.
- The NBA Stats endpoint can rate-limit or block aggressive clients. One `2026-27` request
  took about 1 second, but that does not establish the real rate limit.

## 5.11 Request behavior

- Use a generous timeout, e.g. 60 seconds initially.
- Retry transient failures with exponential backoff and jitter.
- Do not retry authentication/permission or schema errors blindly.
- Space requests between seasons.
- Record request count and failures in the run manifest.
- Do not assume one request can return all history reliably.

## 5.12 Initial quality rules

Critical checks:

- response has the expected 30 columns;
- response is non-empty;
- `GAME_ID` non-null;
- `PLAYER_ID` non-null;
- `TEAM_ID` non-null;
- 100% of `GAME_DATE` values parse as dates;
- `SEASON_ID` matches the requested season;
- `(GAME_ID, PLAYER_ID)` uniqueness is checked;
- row count and distinct games are plausible for the season.

Warning checks:

- unexpected extra columns are recorded in the manifest.

Planned warnings, not implemented in v1:

- unexpected null-rate changes;
- row-count drift from the previous run;
- `PLAYER_ID` or `TEAM_ID` missing from the static reference data.

Do not apply business rules such as stat non-negativity, score formulas, or
percentage-null rules during raw ingestion. Those belong to transformations.

## 5.13 Open questions

Answered for `2026-27`:

- `(GAME_ID, PLAYER_ID)` is unique.
- Traded players appear with different teams across different games.
- DNP-like rows are present with `MIN = 0`; `MIN = 0` does not always mean zero activity.
- `SEASON_ID` is consistently `22026`.
- `GAME_DATE` is consistently `YYYY-MM-DD`.
- Raw `PLAYER_ID` arrived as an integer, not a float.
- No truncation was observed.
- Percentage fields are null exactly when attempts are zero.
- `TEAM_NAME` can differ from the static team name (`LAC`).

Still open:

1. What is the exact row count for a full historical season?
2. Does the unique-key result hold for every historical season?
3. How are trades represented in historical seasons?
4. Does `SEASON_ID` always encode the season as `2` + start year?
5. Is `GAME_DATE` always `YYYY-MM-DD`?
6. Does `PLAYER_ID` ever arrive as a float in other seasons?
7. How does the endpoint behave for seasons before 1983?
8. Is a full season ever truncated?
9. How does the current season behave before it is complete?
10. Are `TEAM_NAME` and `TEAM_ABBREVIATION` historical or current?
11. What are the actual NBA Stats rate limits in practice?
12. Does `season_type_nullable` accept the exact value `"Regular Season"` consistently?
13. Does `LeagueGameFinder` P mode behave the same for old seasons?

## 5.14 Empirical profile — 2026-27

Profiled on **2026-11-24** with `nba_api==1.12.0`, `pandas==3.1.0`, requesting
`PlayerOrTeam=P`, `SeasonType=Regular Season`, `Season=2026-27`.

### Payload

- `get_dict()` and `get_json()` are both available.
- The JSON payload is valid and 1,124,194 bytes.
- Top-level keys: `resource`, `parameters`, `resultSets`.
- Result set: `LeagueGameFinderResults`, 30 headers, 5,772 rows.
- Raw JSON row count equals the DataFrame row count: no evidence of truncation.

### Shape and grain

- 5,772 player-game rows.
- 258 distinct games; every game has exactly two teams.
- 481 distinct players.
- 30 distinct teams; every static team appears in the logs.
- Dates: 2026-10-20 to 2026-11-23.
- Rows per game: min 16, median 22, max 29.
- Players per team-game: min 6, median 11, max 15.
- Duplicate `(GAME_ID, PLAYER_ID)`: 0.
- Duplicate `(GAME_ID, PLAYER_ID, TEAM_ID)`: 0.
- Duplicate full rows: 0.

### Formats and raw types

- `SEASON_ID`: all `22026`.
- `GAME_DATE`: all `YYYY-MM-DD`; zero parse failures.
- Raw JSON types: `SEASON_ID` string, `PLAYER_ID` integer, `TEAM_ID` integer,
  `GAME_ID` string, `GAME_DATE` string, `MIN` integer.

### Nulls

Only percentage columns have nulls:

| Column | Null count | Null rate |
|---|---:|---:|
| `FG_PCT` | 348 | 6.03% |
| `FG3_PCT` | 1,190 | 20.62% |
| `FT_PCT` | 2,524 | 43.73% |

Each null occurs exactly when the corresponding attempts are zero:

| Percentage | Zero-attempt rows | Null when zero attempts | Non-null when zero attempts |
|---|---:|---:|---:|
| `FG_PCT` | 348 | 348 | 0 |
| `FG3_PCT` | 1,190 | 1,190 | 0 |
| `FT_PCT` | 2,524 | 2,524 | 0 |

### DNP-like behavior

- `MIN` has zero nulls and 19 zeros.
- 19 rows have `MIN = 0`.
- Two of those rows have `FGA = 1`, so `MIN = 0` should not be treated as a definitive
  DNP flag.

### Traded players

Two players had multiple teams across the season:

| Player | Teams | Pattern |
|---|---|---|
| Nique Clifford (`1642363`) | SAC, OKC | 8 games with SAC, then 8 with OKC |
| Carson Cooper (`1643721`) | LAL, MEM | 2 games with LAL, 1 earlier game with MEM |

No player appeared for two teams in the same game.

### Static reference mismatches

- Game-log player `1643265` (Jonas Aidoo, UTA, 2026-11-23, `MIN = 1`) is absent from
  `players.get_players()`.
- `TEAM_NAME` for `1610612746` is `Los Angeles Clippers` in game logs but
  `LA Clippers` in the static team list. `TEAM_ABBREVIATION` matches (`LAC`).
- All game-log `TEAM_ID` values exist in the static team list.
- All static team IDs appear in the game logs.

### Implications for v1

- Use `(GAME_ID, PLAYER_ID)` as the working unique key for `2026-27`.
- Treat missing static players and team-name differences as warnings, not failures.
- Do not derive DNP status from `MIN = 0` alone.
- Preserve raw source types; normalize later in DuckDB.
- Keep percentage nulls as source nulls; do not impute in raw ingestion.

---

# 6. Cross-source relationships

## Teams

The static team list can be used as a current reference dimension.

The game logs also contain team fields per row:

```text
TEAM_ID
TEAM_ABBREVIATION
TEAM_NAME
```

Join on:

```text
TEAM_ID
```

But treat the static `TEAM_NAME` as current reference data, not historical truth.

## Players

The static player list can be used as a player reference dimension.

The game logs contain:

```text
PLAYER_ID
PLAYER_NAME
```

Join on:

```text
PLAYER_ID
```

Coverage differences are expected:

- static players: all players known to the package version;
- game logs: players present in the ingested seasons.

Do not assume every static player appears in game logs or vice versa.

---

# 7. Global source quirks

- `nba_api` is an unofficial client for an unofficial API surface.
- The package version affects static team/player data.
- Live endpoints can change or be blocked.
- Types may differ from the current BigQuery table.
- Dates and season IDs are strings in the raw response.
- Names are display values, not stable keys.
- Historical team names may differ from current static names.
- The endpoint may return nulls for zero-attempt percentages.
- The current season is mutable; historical seasons are mostly stable.
- Response row limits and rate limits must be measured, not assumed.

---

# 8. What this contract means for the raw layer

For v1, raw ingestion will preserve both:

- the exact source payload in a `landing/` zone;
- source-shaped Parquet in a `raw/` zone.

Raw ingestion should preserve:

- source values without business transformations;
- the exact source columns;
- ingestion metadata;
- source package version;
- enough information to replay parsing and transformations.

The raw layer should not:

- rename source columns;
- derive opponents/home-away;
- normalize percentages;
- join to dimensions;
- apply business rules.

Those belong to the transformation layer.

---

# 9. v1 decisions

These decisions are now fixed for the first implementation:

1. **Preserve the exact API response payload.**
   - Store the source response JSON in a landing zone.
   - Store source-shaped Parquet in the raw zone.

2. **Static teams/players use overwrite semantics.**
   - No per-ingestion-date snapshots in v1.
   - The latest static snapshot replaces the previous one.
   - Record package version and ingestion metadata.

3. **Game logs use one file per season.**
   - Raw path is partitioned by source, entity, and season.
   - No date-level partitioning in v1.

4. **Re-running a season overwrites the season partition.**
   - No snapshot history in v1.
   - Each landing and raw file is staged and replaced atomically.
   - The landing and raw commits are separate, so a crash between them can leave the
     pair temporarily out of sync; rerunning repairs it.

5. **Preserve source types in raw.**
   - Do not normalize `PLAYER_ID`, dates, or percentages during ingestion.
   - Type normalization belongs to DuckDB transformations.

6. **Ingest player game-log rows only in v1.**
   - Do not ingest `LeagueGameFinder` team rows yet.
   - Team aggregates can be derived later, with the documented caveat that summing player
     rows may not match official team rebounds/turnovers exactly.

7. **Initial season: 2026-27.**
   - The first live run used 2026-27.
   - Historical backfills are supported through explicit season lists or inclusive
     `--season-start`/`--season-end` ranges.

8. **Minimum quality gate.**
   - Critical checks:
     - non-empty response;
     - expected columns present;
     - required IDs non-null;
     - `GAME_DATE` parse rate is 100%;
     - returned season matches the requested season;
     - duplicate primary-key check;
     - plausible row count.
   - Implemented warning:
     - extra columns are recorded in the manifest.
   - Planned warnings, not implemented in v1:
     - unexpected null-rate changes;
     - row-count drift;
     - players/teams missing from static reference data.

---

# 10. Remaining validation questions

Answered by the `2026-27` profile in §5.14:

- `(GAME_ID, PLAYER_ID)` was unique.
- Traded players appeared with different teams across different games, not within one
  game.
- DNP-like rows existed with `MIN = 0`, but `MIN = 0` did not always mean zero activity.
- `SEASON_ID`, `GAME_DATE`, and raw `PLAYER_ID` types matched the provisional contract.
- No truncation was observed.
- Percentage nulls matched zero-attempt rows.

Still open:

1. What are the actual NBA Stats rate limits in practice?
2. Is a **full** season ever truncated?
3. Does the unique-key result hold for all historical seasons?
4. Does `SEASON_ID` always encode the season as `2` + start year historically?
5. Is `GAME_DATE` always `YYYY-MM-DD` historically?
6. How are historical trades represented?
7. How does the endpoint behave for seasons before 1983?
8. Does `LeagueGameFinder` P mode behave the same for old seasons?
9. How does the current season behave before it is complete?
10. Are static team-name mismatches stable over time, or do they vary by season?
