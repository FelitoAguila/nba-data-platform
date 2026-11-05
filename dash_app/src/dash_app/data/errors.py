"""Exceptions raised by the data layer.

The Dash UI should not depend on ``google.cloud`` or ``google.api_core`` exception
types. This module defines a small, stable hierarchy that pages and callbacks can
catch without knowing how data is retrieved.

Usage::

    try:
        summary = repository.home_summary()
    except DataError:
        return friendly_error_notification()

Technical details should be preserved with exception chaining::

    try:
        job = client.query(sql, job_config=config)
        return job.result(timeout=settings.query_timeout_seconds)
    except TimeoutError as exc:
        raise QueryTimeoutError("BigQuery query timed out") from exc
"""

from __future__ import annotations

__all__ = [
    "ConfigurationError",
    "DataError",
    "QueryExecutionError",
    "QueryTimeoutError",
]


class DataError(Exception):
    """Base class for expected failures in the data layer."""


class ConfigurationError(DataError):
    """Application settings are missing, malformed, or invalid."""


class QueryExecutionError(DataError):
    """A query was valid but could not be executed successfully."""


class QueryTimeoutError(QueryExecutionError):
    """A query exceeded the configured execution timeout."""
