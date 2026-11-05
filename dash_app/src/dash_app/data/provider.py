"""Default wiring for the data layer.

The provider builds the application's default repository from validated settings
and caches it so one repository (and eventually one BigQuery client) is reused
per process.
"""

from __future__ import annotations

from functools import lru_cache

from ..settings import Settings, get_settings
from .repository import BigQueryRepository

__all__ = ["build_repository", "get_repository"]


def build_repository(settings: Settings) -> BigQueryRepository:
    """Build a repository from an explicit ``Settings`` instance.

    Useful for tests and for code that manages its own settings object.
    """
    return BigQueryRepository(settings)


@lru_cache(maxsize=1)
def get_repository() -> BigQueryRepository:
    """Return the default repository singleton for this process.

    Construction is lazy: importing this module does not read credentials or
    create a BigQuery client.
    """
    return build_repository(get_settings())
