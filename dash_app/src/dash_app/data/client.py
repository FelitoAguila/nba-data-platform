"""BigQuery execution boundary for the data layer.

This module owns the mechanics of talking to BigQuery: creating the client,
configuring query jobs, enforcing cost and timeout limits, converting results
to pandas, logging operational metadata, and translating BigQuery failures into
the data-layer exception hierarchy.

It deliberately does not contain SQL or business logic. Query builders live in
``queries/`` and orchestration lives in ``repository.py``.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Sequence

import pandas as pd
from google.api_core.exceptions import GoogleAPICallError
from google.auth.exceptions import DefaultCredentialsError
from google.cloud import bigquery

from ..settings import Settings
from .errors import ConfigurationError, QueryExecutionError, QueryTimeoutError

__all__ = ["BigQueryRunner"]

logger = logging.getLogger(__name__)

QueryParameter = bigquery.ScalarQueryParameter | bigquery.ArrayQueryParameter


class BigQueryRunner:
    """Execute parameterized SQL against BigQuery.

    The runner is intentionally generic. It knows how to run a query safely,
    but it does not know what a "home summary" or a "stat leader" is.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: bigquery.Client | None = None
        self._client_lock = threading.Lock()

    @property
    def client(self) -> bigquery.Client:
        """Return the lazily created BigQuery client.

        The client is created once per runner/process and reused. A lock keeps
        concurrent first requests from creating multiple clients.
        """
        if self._client is None:
            with self._client_lock:
                if self._client is None:
                    self._client = bigquery.Client(
                        project=self._settings.project_id,
                        location=self._settings.bq_location,
                    )
        return self._client

    def query_df(
        self,
        sql: str,
        params: Sequence[QueryParameter] | None = None,
        *,
        query_name: str | None = None,
    ) -> pd.DataFrame:
        """Run ``sql`` and return the result as a pandas DataFrame.

        ``params`` must contain BigQuery query parameter objects, never raw
        strings interpolated into the SQL. ``query_name`` is an optional label
        used only for logging.
        """
        job_config = bigquery.QueryJobConfig(
            query_parameters=list(params or []),
            use_query_cache=True,
            maximum_bytes_billed=self._settings.max_bytes_billed,
        )

        label = query_name or "unnamed"
        started = time.perf_counter()
        job: bigquery.QueryJob | None = None

        try:
            job = self.client.query(sql, job_config=job_config)
            rows = job.result(timeout=self._settings.query_timeout_seconds)
            frame = rows.to_dataframe(create_bqstorage_client=False)
        except TimeoutError as exc:
            if job is not None:
                try:
                    job.cancel()
                except Exception:
                    logger.warning("bigquery_cancel_failed", extra={"query_name": label})
            logger.warning(
                "bigquery_query_timeout",
                extra={"query_name": label, "timeout_seconds": self._settings.query_timeout_seconds},
            )
            raise QueryTimeoutError(
                f"BigQuery query {label!r} exceeded the configured timeout."
            ) from exc
        except DefaultCredentialsError as exc:
            logger.exception("bigquery_credentials_missing")
            raise ConfigurationError(
                "BigQuery credentials are not configured."
            ) from exc
        except GoogleAPICallError as exc:
            logger.exception("bigquery_query_failed", extra={"query_name": label})
            raise QueryExecutionError(
                f"BigQuery query {label!r} failed."
            ) from exc

        duration_seconds = time.perf_counter() - started
        logger.info(
            "bigquery_query_completed",
            extra={
                "query_name": label,
                "duration_seconds": duration_seconds,
                "bytes_processed": job.total_bytes_processed,
                "cache_hit": job.cache_hit,
                "row_count": len(frame),
            },
        )
        return frame
