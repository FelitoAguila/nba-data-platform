"""Features page: generic capability overview with an icon rail."""

from __future__ import annotations

from dash import html

from .. import config
from ..components import bulma as b
from ..components.cards import feature_card
from ..components.rail import feature_rail

_CARDS = [
    (
        "Data tables",
        "Filter, sort and search a generic dataset with a reusable table layout.",
        "/browse",
        "fa-solid fa-table-list",
    ),
    (
        "Detail views",
        "Dynamic routes render a detail page for any record id in the URL path.",
        "/browse/record-001",
        "fa-solid fa-file-lines",
    ),
    (
        "Navigation shell",
        "Dark navbar, About dropdown, icon rail and a footer.",
        "/about",
        "fa-solid fa-compass",
    ),
    (
        "Theming",
        "Light/dark toggle persisted to localStorage and driven by CSS variables.",
        "/features",
        "fa-solid fa-palette",
    ),
    (
        "Reusable components",
        "Bulma helpers for cards, levels, tags, messages and breadcrumbs.",
        "/features",
        "fa-solid fa-cubes",
    ),
    (
        "Config-driven",
        "Add nav entries and pages from config.py and pages/registry.py only.",
        "/about",
        "fa-solid fa-sliders",
    ),
]


def _cards() -> html.Div:
    return b.columns(
        [
            b.column(
                feature_card(title, description, href=href, icon=icon)
            )
            for title, description, href, icon in _CARDS
        ],
        multiline=True,
    )


def layout() -> html.Div:
    return html.Div(
        className="mp-features",
        children=[
            feature_rail(config.FEATURES),
            html.Div(
                className="mp-features-content",
                children=b.section(
                    b.container(
                        [
                            b.title("Features", size=2),
                            b.subtitle(
                                "Hover an icon in the rail to reveal its options.",
                                size=5,
                            ),
                            _cards(),
                        ]
                    )
                ),
            ),
        ],
    )
