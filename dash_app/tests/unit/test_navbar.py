"""Unit tests for the navbar About dropdown."""

from __future__ import annotations

from dash_app import config
from dash_app.components.navbar import navbar


def test_about_menu_content_and_links() -> None:
    items = [item for item in config.ABOUT_MENU if isinstance(item, config.NavItem)]
    labels = [item.label for item in items]

    assert labels == ["About", "Source code", "GitHub", "LinkedIn", "Website"]
    assert isinstance(config.ABOUT_MENU[2], config.NavDivider)

    links = {item.label: item.href for item in items}
    assert links["About"] == "/about"
    assert links["Source code"] == config.GITHUB_REPO_URL
    assert links["GitHub"] == config.GITHUB_PROFILE_URL
    assert links["LinkedIn"] == config.LINKEDIN_URL
    assert links["Website"] == config.WEBSITE_URL

    assert "Authors" not in labels
    assert "Documentation" not in labels
    assert "Contact" not in labels


def test_navbar_renders_about_divider() -> None:
    payload = str(navbar().to_plotly_json())

    assert "navbar-divider" in payload
    for label in ("About", "Source code", "GitHub", "LinkedIn", "Website"):
        assert label in payload
