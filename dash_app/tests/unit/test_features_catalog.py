"""Unit tests for the feature catalog and sidebar sections."""

from __future__ import annotations

from dash_app.features import catalog
from dash_app.pages import features as features_page
from dash_app.pages import registry


def test_daily_historic_leaders_is_registered() -> None:
    features = catalog.feature_pages()

    assert "/features/daily-historic-leaders" in features
    assert registry.STATIC_PAGES["/features/daily-historic-leaders"].title == (
        "Daily Historic Leaders"
    )


def test_sidebar_contains_feature_section() -> None:
    sections = catalog.sidebar_sections()

    assert sections[0].label is None
    assert sections[0].items[0].label == "Features Overview"
    assert sections[0].items[0].active is True

    assert sections[1].label == "Game Logs — Regular Season"
    assert sections[1].items[0].label == "Daily Historic Leaders"
    assert sections[1].items[0].href == "/features/daily-historic-leaders"


def test_active_feature_is_marked_in_sidebar() -> None:
    sections = catalog.sidebar_sections("daily-historic-leaders")

    assert sections[0].items[0].active is False
    assert sections[1].items[0].active is True


def test_features_page_renders_catalog_and_links() -> None:
    payload = str(features_page.layout().to_plotly_json())

    assert "Game Logs — Regular Season" in payload
    assert "Daily Historic Leaders" in payload
    assert "/features/daily-historic-leaders" in payload
    assert "Documentation" not in payload
