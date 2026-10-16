"""Callback registration entry point."""

from __future__ import annotations

from . import navigation, search, theme


def register_callbacks(app) -> None:
    navigation.register(app)
    theme.register(app)
    search.register(app)
