"""Command-line interface for GCS audits."""

from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import replace
from pathlib import Path

from audits.audit import run_audit
from audits.config import Settings, normalize_bucket, normalize_prefix
from audits.errors import ConfigurationError
from audits.gcs import GCSBucket
from audits.layout import DEFAULT_START_SEASON, current_season, season_range
from audits.report import format_json, format_table

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="audits")
    commands = parser.add_subparsers(dest="command", required=True)
    gcs = commands.add_parser("gcs", help="audit the pipeline GCS dataset")
    gcs.add_argument("--bucket", help="override AUDITS_GCS_BUCKET")
    gcs.add_argument("--prefix", help="override AUDITS_GCS_PREFIX")
    gcs.add_argument("--project", help="override AUDITS_GCS_PROJECT")
    gcs.add_argument("--season-start", default=DEFAULT_START_SEASON)
    gcs.add_argument("--season-end", default=current_season())
    gcs.add_argument(
        "--manifest",
        default="latest",
        help="latest, all, or a specific run_id",
    )
    gcs.add_argument(
        "--deep",
        action="store_true",
        help="download and inspect landing JSON and raw Parquet",
    )
    gcs.add_argument("--format", choices=("table", "json"), default="table")
    gcs.add_argument("--output", type=Path, help="write the report to a local file")
    gcs.add_argument(
        "--fail-on-warnings",
        action="store_true",
        help="return exit code 1 when warnings are present",
    )
    return parser


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def _settings_from_args(args: argparse.Namespace) -> Settings:
    settings = Settings.from_env()
    updates = {}
    if args.bucket is not None:
        updates["bucket"] = normalize_bucket(args.bucket)
    if args.prefix is not None:
        updates["prefix"] = normalize_prefix(args.prefix)
    if args.project is not None:
        updates["project"] = args.project.strip() or None
    return replace(settings, **updates)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        settings = _settings_from_args(args)
        settings.require_bucket()
        _configure_logging(settings.log_level)
        seasons = season_range(args.season_start, args.season_end)
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    try:
        report = run_audit(
            GCSBucket(settings),
            deep=args.deep,
            seasons=seasons,
            manifest=args.manifest,
        )
    except Exception as exc:
        logger.exception("audit failed")
        print(f"Audit error: {exc}", file=sys.stderr)
        return 2

    text = format_json(report) if args.format == "json" else format_table(report)
    print(text)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")

    failed = bool(report.errors) or (args.fail_on_warnings and bool(report.warnings))
    return 1 if failed else 0
