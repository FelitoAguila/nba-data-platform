"""Configuration for GCS audits."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

from audits.errors import ConfigurationError

LOG_LEVELS = {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}


def normalize_bucket(value: str | None) -> str | None:
    if value is None:
        return None
    bucket = value.strip().removeprefix("gs://").strip("/")
    if not bucket:
        return None
    if "/" in bucket:
        raise ConfigurationError(f"AUDITS_GCS_BUCKET must be a bucket name, got {value!r}")
    return bucket


def normalize_prefix(value: str | None) -> str:
    if value is None:
        return ""
    return value.strip().strip("/")


@dataclass(frozen=True)
class Settings:
    bucket: str | None = None
    prefix: str = ""
    project: str | None = None
    log_level: str = "INFO"

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if environ is None else environ
        log_level = env.get("AUDITS_LOG_LEVEL", "INFO").upper()
        if log_level not in LOG_LEVELS:
            raise ConfigurationError(
                f"AUDITS_LOG_LEVEL must be one of {sorted(LOG_LEVELS)}, got {log_level!r}"
            )

        return cls(
            bucket=normalize_bucket(env.get("AUDITS_GCS_BUCKET")),
            prefix=normalize_prefix(env.get("AUDITS_GCS_PREFIX")),
            project=env.get("AUDITS_GCS_PROJECT", "").strip() or None,
            log_level=log_level,
        )

    def require_bucket(self) -> str:
        if not self.bucket:
            raise ConfigurationError("AUDITS_GCS_BUCKET is required")
        return self.bucket
