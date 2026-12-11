from __future__ import annotations

import pytest

from audits.config import Settings, normalize_bucket, normalize_prefix
from audits.errors import ConfigurationError


def test_from_env_reads_audit_variables() -> None:
    settings = Settings.from_env(
        {
            "AUDITS_GCS_BUCKET": "gs://my-bucket/",
            "AUDITS_GCS_PREFIX": "/dev/",
            "AUDITS_GCS_PROJECT": "my-project",
            "AUDITS_LOG_LEVEL": "debug",
        }
    )

    assert settings.bucket == "my-bucket"
    assert settings.prefix == "dev"
    assert settings.project == "my-project"
    assert settings.log_level == "DEBUG"


def test_from_env_does_not_use_pipeline_variables() -> None:
    settings = Settings.from_env(
        {
            "PIPELINES_GCS_BUCKET": "pipeline-bucket",
            "PIPELINES_GCS_PREFIX": "pipeline-prefix",
        }
    )

    assert settings.bucket is None
    assert settings.prefix == ""


def test_require_bucket_raises() -> None:
    with pytest.raises(ConfigurationError, match="AUDITS_GCS_BUCKET"):
        Settings().require_bucket()


def test_invalid_bucket_path_raises() -> None:
    with pytest.raises(ConfigurationError, match="bucket name"):
        normalize_bucket("bucket/prefix")


def test_invalid_log_level_raises() -> None:
    with pytest.raises(ConfigurationError, match="AUDITS_LOG_LEVEL"):
        Settings.from_env({"AUDITS_LOG_LEVEL": "verbose"})


def test_normalize_prefix() -> None:
    assert normalize_prefix(" /dev/ ") == "dev"
    assert normalize_prefix(None) == ""
