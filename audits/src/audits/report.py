"""Human-readable and JSON audit reports."""

from __future__ import annotations

import json

from audits.models import AuditReport


def _human_bytes(value: int) -> str:
    size = float(value)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if size < 1024 or unit == "GiB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{value} B"


def format_table(report: AuditReport) -> str:
    lines = [
        f"Bucket: {report.bucket}",
        f"Prefix: {report.prefix or '(none)'}",
        f"Mode: {'deep' if report.deep else 'quick'}",
        f"Status: {report.status.upper()}",
        f"Manifests: {report.manifest_count}",
        f"Issues: {len(report.errors)} error(s), {len(report.warnings)} warning(s)",
        "",
    ]

    if report.object_counts:
        lines.append("Objects:")
        for zone, count in sorted(report.object_counts.items()):
            size = _human_bytes(report.object_bytes.get(zone, 0))
            lines.append(f"  {zone:<12} {count:>5}  {size:>10}")
        lines.append("")

    if report.static_rows:
        lines.append("Static datasets:")
        for name, rows in sorted(report.static_rows.items()):
            lines.append(
                f"  {name:<16} landing={rows['landing_rows']:>6} raw={rows['raw_rows']:>6}"
            )
        lines.append("")

    if report.seasons:
        lines.append("Seasons:")
        lines.append(
            "  season    rows  games  players  teams  dates                     dup  schema"
        )
        for season in report.seasons:
            lines.append(
                f"  {season.season:<8} {season.raw_rows:>6} {season.games:>6} "
                f"{season.players:>8} {season.teams:>6}  "
                f"{season.date_min}..{season.date_max} {season.duplicate_keys:>5}  "
                f"{'ok' if season.schema_ok else 'drift'}"
            )
        lines.append("")

    if report.issues:
        lines.append("Issues:")
        for issue in report.issues:
            lines.append(f"  [{issue.severity}] {issue.code}: {issue.message}")
    else:
        lines.append("No issues found.")

    return "\n".join(lines)


def format_json(report: AuditReport) -> str:
    return json.dumps(report.to_dict(), indent=2)
