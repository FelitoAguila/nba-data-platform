"""Command-line interface for raw ingestion."""

from __future__ import annotations

import argparse
import logging
import sys
import time

from pipelines.backends import get_storage
from pipelines.config import Settings, current_season, season_range, validate_season
from pipelines.errors import ConfigurationError, PipelineError
from pipelines.run import (
    RunContext,
    ingest_player_game_logs,
    ingest_static_players,
    ingest_static_teams,
    write_manifest,
)

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pipelines")
    ingest = parser.add_subparsers(dest="command", required=True).add_parser(
        "ingest", help="ingest raw nba_api data"
    )
    entities = ingest.add_subparsers(dest="entity", required=True)

    entities.add_parser("teams", help="ingest static teams")
    entities.add_parser("players", help="ingest static players")

    game_logs = entities.add_parser("game-logs", help="ingest player game logs")
    _add_season_arguments(game_logs)

    all_entities = entities.add_parser("all", help="ingest teams, players, and game logs")
    _add_season_arguments(all_entities)

    return parser


def _add_season_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--season",
        help="single season, e.g. 2026-27, or current",
    )
    parser.add_argument(
        "--seasons",
        nargs="+",
        help="explicit list of seasons, e.g. --seasons 2025-26 2026-27",
    )
    parser.add_argument("--season-start", help="first season in an inclusive range")
    parser.add_argument("--season-end", help="last season in an inclusive range")


def _requested_seasons(parser: argparse.ArgumentParser, args: argparse.Namespace) -> list[str]:
    single = args.season is not None
    listed = args.seasons is not None
    ranged = args.season_start is not None or args.season_end is not None

    if sum((single, listed, ranged)) != 1:
        parser.error("use exactly one of --season, --seasons, or --season-start/--season-end")

    try:
        if args.season is not None:
            if args.season.strip().lower() == "current":
                return [current_season()]
            return [validate_season(args.season)]
        if args.seasons is not None:
            return [validate_season(season) for season in args.seasons]
        if args.season_start is None or args.season_end is None:
            parser.error("--season-start and --season-end must be used together")
        return season_range(args.season_start, args.season_end)
    except ConfigurationError as exc:
        parser.error(str(exc))
        raise AssertionError("unreachable")


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def _sleep_between_seasons(settings: Settings, seasons: list[str], index: int) -> None:
    if index >= len(seasons) - 1:
        return
    if settings.request_spacing_seconds:
        time.sleep(settings.request_spacing_seconds)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        settings = Settings.from_env()
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    _configure_logging(settings.log_level)
    context = RunContext.create(storage=get_storage(settings))

    try:
        if args.entity == "teams":
            ingest_static_teams(settings, context)
        elif args.entity == "players":
            ingest_static_players(settings, context)
        elif args.entity == "game-logs":
            seasons = _requested_seasons(parser, args)
            for index, season in enumerate(seasons):
                ingest_player_game_logs(settings, context, season)
                _sleep_between_seasons(settings, seasons, index)
        elif args.entity == "all":
            seasons = _requested_seasons(parser, args)
            ingest_static_teams(settings, context)
            ingest_static_players(settings, context)
            for index, season in enumerate(seasons):
                ingest_player_game_logs(settings, context, season)
                _sleep_between_seasons(settings, seasons, index)
        else:
            parser.error(f"unknown entity: {args.entity}")
    except Exception as exc:
        context.error = str(exc)
        write_manifest(context, "failed")
        if isinstance(exc, PipelineError):
            print(f"Ingestion error: {exc}", file=sys.stderr)
        logger.exception("ingestion failed")
        return 1

    write_manifest(context, "success")
    return 0
