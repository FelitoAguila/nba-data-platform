"""Unit tests for the portfolio footer."""

from __future__ import annotations

from dash_app import config
from dash_app.components.footer import footer


def test_footer_contains_sections_and_attribution() -> None:
    payload = str(footer().to_plotly_json())

    for section in config.FOOTER_SECTIONS:
        assert section.title in payload
        for link in section.links:
            assert link.label in payload

    assert config.APP_AUTHOR in payload
    assert config.FOOTER_DISCLAIMER in payload
    assert config.FOOTER_POWERED_BY in payload
    assert "/features" in payload
    assert "/about" in payload
    assert "https://github.com/FelitoAguila" in payload
    assert config.GITHUB_REPO_URL in payload
    assert "https://www.linkedin.com/in/felix-aguila/" in payload
    assert "https://felitoaguila.github.io/" in payload
    assert "mailto:" not in payload
    assert "feloaguila@gmail.com" not in payload
    assert "Architecture" not in payload
    assert "Data notes" not in payload
    assert "Portfolio project" not in payload
