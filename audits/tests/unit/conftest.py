from __future__ import annotations

import pytest

from audits.config import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(bucket="test-bucket", prefix="", project="test-project")
