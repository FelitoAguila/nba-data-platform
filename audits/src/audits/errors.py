"""Exceptions raised by the audits project."""

from __future__ import annotations

__all__ = ["AuditError", "ConfigurationError"]


class AuditError(Exception):
    """Base class for expected audit failures."""


class ConfigurationError(AuditError):
    """Audit configuration is missing or invalid."""
