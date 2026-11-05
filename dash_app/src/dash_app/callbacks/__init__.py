"""Callback registration entry point."""

from __future__ import annotations

from . import navigation, sidenav, theme
from ..features.catalog import DATASET_FEATURE_GROUPS


def register_callbacks(app) -> None:
    navigation.register(app)
    theme.register(app)
    sidenav.register(app)

    for group in DATASET_FEATURE_GROUPS:
        for feature in group.features:
            feature.register_callbacks(app)
