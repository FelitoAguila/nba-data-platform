"""Features page: catalog grouped by dataset."""

from __future__ import annotations

from dash import html

from ..components.cards import dashboard_card
from ..components.page_header import page_header
from ..components.sidenav import sidenav
from ..features.catalog import (
    DATASET_FEATURE_GROUPS,
    DatasetFeatureGroup,
    sidebar_sections,
)


def _dataset_section(group: DatasetFeatureGroup) -> html.Div:
    return html.Div(
        className="mp-feature-dataset",
        children=[
            html.H3(group.title, className="mp-feature-dataset-title"),
            html.P(group.description, className="mp-feature-dataset-desc"),
            html.Div(
                [
                    dashboard_card(
                        feature.title,
                        feature.description,
                        icon=feature.icon,
                        href=feature.route,
                    )
                    for feature in group.features
                ],
                className="mp-feature-grid",
            ),
        ],
    )


def layout() -> html.Div:
    return html.Div(
        className="mp-dashboard",
        children=[
            sidenav(sidebar_sections()),
            html.Div(
                className="mp-dashboard-main",
                children=[
                    page_header(
                        "Features",
                        [("Home", "/"), ("Features", "/features")],
                    ),
                    html.Div(
                        className="mp-dashboard-body",
                        children=[
                            html.H2("Explore Features", className="mp-section-title"),
                            *[
                                _dataset_section(group)
                                for group in DATASET_FEATURE_GROUPS
                            ],
                        ],
                    ),
                ],
            ),
        ],
    )
