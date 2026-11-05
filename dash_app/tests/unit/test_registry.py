"""Unit tests for page routing after placeholder-page removal."""

from __future__ import annotations

from dash_app.pages import registry


def test_static_pages_still_resolve() -> None:
    assert registry.resolve("/about").found
    assert registry.resolve("/features").found


def test_browse_routes_are_removed() -> None:
    assert not registry.resolve("/browse").found
    assert not registry.resolve("/browse/record-001").found
