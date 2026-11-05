"""Connection smoke test for the data layer.

Run with:

    uv run --project dash_app --env-file .env python -m dash_app.data.check

The check prints non-secret configuration, runs ``SELECT 1``, and optionally
executes the home-summary query. It never prints credentials or key-file
contents.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from ..settings import Settings, get_settings
from .client import BigQueryRunner
from .errors import ConfigurationError, DataError
from .models import HomeSummary
from .queries.common import gamelogs_table_id
from .repository import BigQueryRepository

__all__ = ["main"]

CONNECTION_QUERY = "SELECT 1 AS ok"


def _print_settings(settings: Settings) -> None:
    print("Configuration:")
    print(f"  project: {settings.project_id}")
    print(f"  location: {settings.bq_location}")
    print(f"  gamelogs: {gamelogs_table_id(settings)}")


def _print_summary(summary: HomeSummary) -> None:
    print("Home summary:")
    print(f"  player_game_rows: {summary.player_game_rows}")
    print(f"  games: {summary.games}")
    print(f"  players: {summary.players}")
    print(f"  teams: {summary.teams}")
    print(f"  seasons: {summary.seasons}")
    print(f"  first_game_date: {summary.first_game_date}")
    print(f"  last_game_date: {summary.last_game_date}")


def _run_check(
    settings: Settings,
    runner: BigQueryRunner,
    *,
    include_summary: bool,
) -> int:
    _print_settings(settings)

    runner.query_df(CONNECTION_QUERY, query_name="connection_check")
    print("Connection query: OK")

    if include_summary:
        repository = BigQueryRepository(settings, runner=runner)
        _print_summary(repository.home_summary(force=True))

    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check BigQuery connectivity and the home-summary query.",
    )
    parser.add_argument(
        "--skip-summary",
        action="store_true",
        help="Run SELECT 1 only and skip the home-summary query.",
    )
    args = parser.parse_args(argv)

    try:
        settings = get_settings()
        runner = BigQueryRunner(settings)
        return _run_check(
            settings,
            runner,
            include_summary=not args.skip_summary,
        )
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except DataError as exc:
        print(f"Data-layer check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
