"""Audit result models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"severity": self.severity, "code": self.code, "message": self.message}


@dataclass
class SeasonSummary:
    season: str
    landing_rows: int
    raw_rows: int
    games: int
    players: int
    teams: int
    date_min: str
    date_max: str
    duplicate_keys: int
    schema_ok: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "season": self.season,
            "landing_rows": self.landing_rows,
            "raw_rows": self.raw_rows,
            "games": self.games,
            "players": self.players,
            "teams": self.teams,
            "date_min": self.date_min,
            "date_max": self.date_max,
            "duplicate_keys": self.duplicate_keys,
            "schema_ok": self.schema_ok,
        }


@dataclass
class AuditReport:
    bucket: str
    prefix: str
    deep: bool
    object_counts: dict[str, int] = field(default_factory=dict)
    object_bytes: dict[str, int] = field(default_factory=dict)
    manifest_count: int = 0
    static_rows: dict[str, dict[str, int]] = field(default_factory=dict)
    seasons: list[SeasonSummary] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)

    def add(self, severity: str, code: str, message: str) -> None:
        self.issues.append(Issue(severity, code, message))

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def status(self) -> str:
        if self.errors:
            return "fail"
        if self.warnings:
            return "warn"
        return "pass"

    def to_dict(self) -> dict[str, Any]:
        return {
            "bucket": self.bucket,
            "prefix": self.prefix,
            "deep": self.deep,
            "status": self.status,
            "object_counts": self.object_counts,
            "object_bytes": self.object_bytes,
            "manifest_count": self.manifest_count,
            "static_rows": self.static_rows,
            "seasons": [season.to_dict() for season in self.seasons],
            "issues": [issue.to_dict() for issue in self.issues],
        }
