"""Unit tests for the BigQuery execution boundary."""

from __future__ import annotations

import pandas as pd
import pytest
from google.api_core.exceptions import GoogleAPICallError
from google.auth.exceptions import DefaultCredentialsError
from google.cloud import bigquery

from dash_app.data.client import BigQueryRunner
from dash_app.data.errors import (
    ConfigurationError,
    QueryExecutionError,
    QueryTimeoutError,
)
from dash_app.settings import Settings


class FakeRows:
    def __init__(self, frame: pd.DataFrame):
        self.frame = frame
        self.to_dataframe_kwargs: dict | None = None

    def to_dataframe(self, **kwargs) -> pd.DataFrame:
        self.to_dataframe_kwargs = kwargs
        return self.frame


class FakeJob:
    def __init__(self, rows: FakeRows | None = None, error: Exception | None = None):
        self.rows = rows
        self.error = error
        self.cancelled = False
        self.timeout: int | None = None
        self.total_bytes_processed = 123
        self.cache_hit = True

    def result(self, timeout=None):
        self.timeout = timeout
        if self.error is not None:
            raise self.error
        return self.rows

    def cancel(self) -> None:
        self.cancelled = True


class FakeClient:
    def __init__(self, job: FakeJob | None = None, error: Exception | None = None):
        self.job = job
        self.error = error
        self.query_args: tuple[str, bigquery.QueryJobConfig] | None = None

    def query(self, sql: str, job_config=None):
        if self.error is not None:
            raise self.error
        self.query_args = (sql, job_config)
        return self.job


def make_runner(
    monkeypatch: pytest.MonkeyPatch,
    client: FakeClient,
) -> BigQueryRunner:
    monkeypatch.setattr(
        "dash_app.data.client.bigquery.Client",
        lambda **kwargs: client,
    )
    return BigQueryRunner(
        Settings(
            project_id="my-project",
            max_bytes_billed=12_345,
            query_timeout_seconds=7,
        )
    )


def test_query_df_builds_config_and_returns_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    frame = pd.DataFrame([{"value": 1}])
    rows = FakeRows(frame)
    job = FakeJob(rows=rows)
    client = FakeClient(job=job)
    runner = make_runner(monkeypatch, client)
    params = [bigquery.ScalarQueryParameter("limit", "INT64", 10)]

    result = runner.query_df("SELECT 1", params, query_name="test_query")

    assert result is frame
    assert client.query_args is not None
    sql, job_config = client.query_args
    assert sql == "SELECT 1"
    assert job_config.query_parameters == params
    assert job_config.use_query_cache is True
    assert job_config.maximum_bytes_billed == 12_345
    assert job.timeout == 7
    assert rows.to_dataframe_kwargs == {"create_bqstorage_client": False}


def test_timeout_maps_to_query_timeout_and_cancels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    job = FakeJob(error=TimeoutError("too slow"))
    runner = make_runner(monkeypatch, FakeClient(job=job))

    with pytest.raises(QueryTimeoutError):
        runner.query_df("SELECT 1", query_name="slow_query")

    assert job.cancelled is True


def test_missing_credentials_maps_to_configuration_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def raise_credentials_error(**kwargs):
        raise DefaultCredentialsError("missing credentials")

    monkeypatch.setattr(
        "dash_app.data.client.bigquery.Client",
        raise_credentials_error,
    )
    runner = BigQueryRunner(Settings(project_id="my-project"))

    with pytest.raises(ConfigurationError, match="credentials"):
        runner.query_df("SELECT 1")


def test_bigquery_error_maps_to_query_execution_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeClient(error=GoogleAPICallError("boom"))
    runner = make_runner(monkeypatch, client)

    with pytest.raises(QueryExecutionError):
        runner.query_df("SELECT 1")
