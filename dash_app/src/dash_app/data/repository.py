"""High-level data API used by the Dash layer.

The repository combines configuration, SQL builders, query execution, result
mapping, and caching. Pages and callbacks should call repository methods instead
of importing the BigQuery client or writing SQL.
"""

from __future__ import annotations

import threading
from datetime import date, datetime

import pandas as pd
from cachetools import TTLCache

from ..settings import Settings
from .client import BigQueryRunner
from .errors import DataError
from .models import HomeSummary
from .queries.common import gamelogs_table_id
from .queries.gamelogs import home_summary_sql

__all__ = ["BigQueryRepository"]


class BigQueryRepository:
    """Application data API backed by BigQuery.

    Currently only the home summary is implemented. The season chart and other
    features will add methods as their query builders are written.
    """

    def __init__(
        self,
        settings: Settings,
        runner: BigQueryRunner | None = None,
    ) -> None:
        self._settings = settings
        self._runner = runner or BigQueryRunner(settings)
        self._table_id = gamelogs_table_id(settings)
        self._home_cache_key = f"home_summary:{self._table_id}"
        self._cache: TTLCache[str, HomeSummary] = TTLCache(
            maxsize=16,
            ttl=settings.cache_ttl_seconds,
        )
        self._cache_lock = threading.Lock()

    def home_summary(self, *, force: bool = False) -> HomeSummary:
        """Return aggregate home-page statistics.

        Results are cached for ``settings.cache_ttl_seconds``. Pass
        ``force=True`` to bypass the cache.
        """
        if not force:
            with self._cache_lock:
                cached = self._cache.get(self._home_cache_key)
            if cached is not None:
                return cached

        sql = home_summary_sql(self._table_id)
        frame = self._runner.query_df(sql, query_name="home_summary")
        summary = _to_home_summary(frame)

        with self._cache_lock:
            self._cache[self._home_cache_key] = summary

        return summary

    def clear_cache(self) -> None:
        """Remove all cached results."""
        with self._cache_lock:
            self._cache.clear()


def _to_home_summary(frame: pd.DataFrame) -> HomeSummary:
    try:
        row = frame.iloc[0]
        return HomeSummary(
            player_game_rows=int(row["player_game_rows"]),
            games=int(row["games"]),
            players=int(row["players"]),
            teams=int(row["teams"]),
            seasons=int(row["seasons"]),
            first_game_date=_to_date(row["first_game_date"]),
            last_game_date=_to_date(row["last_game_date"]),
        )
    except (IndexError, KeyError, TypeError, ValueError) as exc:
        raise DataError("Unexpected home summary query result.") from exc


def _to_date(value: object) -> date | None:
    if value is None or pd.isna(value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return pd.Timestamp(value).date()
