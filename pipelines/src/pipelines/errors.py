"""Exceptions raised by the pipelines project."""

from __future__ import annotations

__all__ = [
    "ConfigurationError",
    "MetadataError",
    "PipelineError",
    "SourceError",
    "StorageError",
    "ValidationError",
]


class PipelineError(Exception):
    """Base class for expected pipeline failures."""


class ConfigurationError(PipelineError):
    """Environment configuration is missing or invalid."""


class SourceError(PipelineError):
    """A source call failed after retries."""


class ValidationError(PipelineError):
    """Source data does not satisfy the raw quality gate."""


class StorageError(PipelineError):
    """A local data file could not be written or replaced."""


class MetadataError(PipelineError):
    """Raw metadata columns would collide with source columns."""
