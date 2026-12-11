from __future__ import annotations

import pytest

from audits import cli
from audits.config import Settings
from audits.errors import ConfigurationError
from audits.models import AuditReport


@pytest.fixture
def report() -> AuditReport:
    return AuditReport(bucket="test-bucket", prefix="", deep=False)


def test_main_returns_0_for_pass(
    report: AuditReport,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: Settings(bucket="b")))
    monkeypatch.setattr(cli, "GCSBucket", lambda settings: object())
    monkeypatch.setattr(cli, "run_audit", lambda bucket, **kwargs: report)

    assert cli.main(["gcs", "--season-start", "2025-26", "--season-end", "2025-26"]) == 0


def test_main_returns_1_for_errors(
    report: AuditReport,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report.add("error", "test", "failed")
    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: Settings(bucket="b")))
    monkeypatch.setattr(cli, "GCSBucket", lambda settings: object())
    monkeypatch.setattr(cli, "run_audit", lambda bucket, **kwargs: report)

    assert cli.main(["gcs", "--season-start", "2025-26", "--season-end", "2025-26"]) == 1


def test_main_warnings_fail_only_with_flag(
    report: AuditReport,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report.add("warning", "test", "warning")
    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: Settings(bucket="b")))
    monkeypatch.setattr(cli, "GCSBucket", lambda settings: object())
    monkeypatch.setattr(cli, "run_audit", lambda bucket, **kwargs: report)

    assert cli.main(["gcs", "--season-start", "2025-26", "--season-end", "2025-26"]) == 0
    assert (
        cli.main(
            [
                "gcs",
                "--season-start",
                "2025-26",
                "--season-end",
                "2025-26",
                "--fail-on-warnings",
            ]
        )
        == 1
    )


def test_main_configuration_error_returns_2(monkeypatch: pytest.MonkeyPatch) -> None:
    def raise_error(cls: type[Settings]) -> Settings:
        raise ConfigurationError("bad config")

    monkeypatch.setattr(cli.Settings, "from_env", classmethod(raise_error))

    assert cli.main(["gcs"]) == 2


def test_main_writes_output_file(
    report: AuditReport,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    monkeypatch.setattr(cli.Settings, "from_env", classmethod(lambda cls: Settings(bucket="b")))
    monkeypatch.setattr(cli, "GCSBucket", lambda settings: object())
    monkeypatch.setattr(cli, "run_audit", lambda bucket, **kwargs: report)
    output = tmp_path / "audit.json"

    assert (
        cli.main(
            [
                "gcs",
                "--season-start",
                "2025-26",
                "--season-end",
                "2025-26",
                "--format",
                "json",
                "--output",
                str(output),
            ]
        )
        == 0
    )
    assert '"status": "pass"' in output.read_text()
