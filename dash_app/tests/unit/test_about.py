"""Unit tests for the About page."""

from __future__ import annotations

from dash_app import config
from dash_app.pages import about


def test_about_page_renders_project_story_and_links() -> None:
    payload = str(about.layout().to_plotly_json())

    assert "mp-page-header" in payload
    assert "mp-page-icon" not in payload
    assert "A platform for exploring NBA data." in payload
    assert "What this project is" in payload
    assert "Philadelphia 76ers" in payload
    assert "Materials Project" in payload
    assert "What you can do" in payload
    assert "Game Logs — Regular Season" in payload
    assert "Since 1983" in payload
    assert "View live summary" in payload
    assert "1,013,087" not in payload
    assert "Daily Historic Leaders" in payload
    assert "How it works" in payload
    assert "data engineering and analytics" in payload
    assert "PORTFOLIO PROJECT" not in payload
    assert config.APP_AUTHOR in payload
    assert config.GITHUB_PROFILE_URL in payload
    assert config.LINKEDIN_URL in payload
    assert config.WEBSITE_URL in payload
    assert config.FOOTER_DISCLAIMER in payload
