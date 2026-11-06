"""About page: project story, data, architecture, and author."""

from __future__ import annotations

from dash import html

from .. import config
from ..components import bulma as b
from ..components.page_header import page_header


def _section(title: str, children: list[object]) -> html.Div:
    return html.Div(
        className="mp-about-section",
        children=[
            html.H2(title, className="mp-about-section-title"),
            *children,
        ],
    )


def _feature_item(icon: str, title: str, description: str) -> html.Div:
    return html.Div(
        className="mp-about-feature",
        children=[
            html.Span(html.I(className=icon), className="icon mp-about-feature-icon"),
            html.Div(
                [
                    html.P(title, className="mp-about-feature-title"),
                    html.P(description, className="mp-about-feature-desc"),
                ]
            ),
        ],
    )


def _architecture_item(title: str, description: str) -> html.Div:
    return html.Div(
        className="mp-about-arch-item",
        children=[
            html.P(title, className="mp-about-arch-title"),
            html.P(description, className="mp-about-arch-desc"),
        ],
    )


def _profile_link(label: str, href: str, icon: str) -> html.A:
    return html.A(
        [
            html.Span(html.I(className=icon), className="icon"),
            html.Span(label),
        ],
        href=href,
        target="_blank",
        rel="noopener",
        className="mp-about-link",
    )


def _intro() -> html.Div:
    return html.Div(
        className="mp-about-intro",
        children=[
            html.P(
                "A platform for exploring NBA data.",
                className="subtitle is-5 has-text-grey",
            ),
            b.button(
                "Explore Features",
                href="/features",
                color="primary",
                rounded=True,
            ),
        ],
    )


def _main_content() -> list[object]:
    return [
        _section(
            "What this project is",
            [
                html.Div(
                    [
                        html.P(
                            "Sports in general are one of my biggest interests. In "
                            "particular, I'm a huge Philadelphia 76ers fan and I've been" 
                            " following the NBA for years. This platform is my attempt to "
                            "build my own analytical tools to explore the NBA data I care about."
                        ),
                        html.P(
                            "The interface takes inspiration from the Materials "
                            "Project: clear navigation, dataset-first presentation, "
                            "and reusable analytical views. The long-term plan is to "
                            "grow the platform with more datasets, tools, "
                            "visualizations, and eventually written analysis."
                        ),
                    ],
                    className="mp-about-prose",
                ),
            ],
        ),
        _section(
            "What you can do",
            [
                html.Div(
                    [
                        _feature_item(
                            "fa-solid fa-database",
                            "Browse the datasets",
                            "See the available NBA data, its coverage, and headline "
                            "statistics.",
                        ),
                        _feature_item(
                            "fa-solid fa-calendar-day",
                            "Daily Historic Leaders",
                            "Pick a year, month, and day — or search across all "
                            "dates — to compare the best single-game performances.",
                        ),
                        _feature_item(
                            "fa-solid fa-wand-magic-sparkles",
                            "More tools ahead",
                            "Future datasets and feature apps will be added through "
                            "the feature catalog.",
                        ),
                    ],
                    className="mp-about-feature-list",
                ),
            ],
        ),
        _section(
            "Data",
            [
                b.box(
                    [
                        html.Div(
                            [
                                html.Span(
                                    html.I(className="fa-solid fa-basketball"),
                                    className="icon mp-about-data-icon",
                                ),
                                html.Div(
                                    [
                                        html.P(
                                            "Game Logs — Regular Season",
                                            className="mp-about-data-title",
                                        ),
                                        html.P(
                                            "Player-level box scores for every "
                                            "regular-season game, including scoring, "
                                            "rebounding, assists, steals, blocks, and "
                                            "shooting splits.",
                                            className="mp-about-data-desc",
                                        ),
                                    ]
                                ),
                            ],
                            className="mp-about-data-header",
                        ),
                        b.tags(
                            [
                                b.tag("Since 1983", color="primary", rounded=True, light=True),
                                b.tag("Player-game grain", color="info", rounded=True, light=True),
                                b.tag("Regular season", color="info", rounded=True, light=True),
                                b.tag("Box scores", color="info", rounded=True, light=True),
                            ],
                            className="mp-about-tags",
                        ),
                        html.P(
                            "Live coverage and summary statistics are shown on the home page.",
                            className="mp-about-disclaimer",
                        ),
                        b.button(
                            "View live summary",
                            href="/",
                            color="light",
                            rounded=True,
                        ),
                        html.P(
                            config.FOOTER_DISCLAIMER,
                            className="mp-about-disclaimer",
                        ),
                    ],
                    className="mp-about-data-card",
                ),
            ],
        ),
        _section(
            "How it works",
            [
                html.Div(
                    [
                        _architecture_item(
                            "Dash frontend",
                            "Plotly Dash and Bulma components with a responsive, "
                            "theme-aware interface.",
                        ),
                        _architecture_item(
                            "Typed data layer",
                            "Settings, query builders, repository, provider, and "
                            "models keep the UI independent from BigQuery.",
                        ),
                        _architecture_item(
                            "BigQuery gold layer",
                            "Analytical queries run against curated BigQuery tables "
                            "with byte limits and timeouts.",
                        ),
                        _architecture_item(
                            "Future pipeline",
                            "Raw open table formats will be transformed with DuckDB "
                            "and loaded into BigQuery.",
                        ),
                    ],
                    className="mp-about-arch-grid",
                ),
            ],
        ),
    ]


def _author_card() -> html.Div:
    return b.card(
        [
            b.card_header([b.card_header_title("About the author")]),
            b.card_content(
                [
                    html.P(config.APP_AUTHOR, className="mp-about-author-name"),
                    html.P(
                        "I'm passionate about learning and understanding sports "
                        "through data. I'm currently focused on data engineering "
                        "and analytics, and this project is where I put those "
                        "interests into practice.",
                        className="mp-about-author-bio",
                    ),
                    html.Div(
                        [
                            _profile_link(
                                "GitHub",
                                config.GITHUB_PROFILE_URL,
                                "fa-brands fa-github",
                            ),
                            _profile_link(
                                "LinkedIn",
                                config.LINKEDIN_URL,
                                "fa-brands fa-linkedin",
                            ),
                            _profile_link(
                                "Website",
                                config.WEBSITE_URL,
                                "fa-solid fa-globe",
                            ),
                        ],
                        className="mp-about-links",
                    ),
                ]
            ),
        ],
        className="mp-about-sidebar-card",
    )


def layout() -> html.Div:
    return html.Div(
        className="mp-dashboard",
        children=[
            html.Div(
                className="mp-dashboard-main",
                children=[
                    page_header(
                        "About",
                        [("Home", "/"), ("About", "/about")],
                        icon=None,
                    ),
                    html.Div(
                        className="mp-dashboard-body",
                        children=b.container(
                            [
                                _intro(),
                                b.columns(
                                    [
                                        b.column(_main_content(), size=8),
                                        b.column(
                                            [_author_card()],
                                            size=4,
                                        ),
                                    ],
                                    multiline=True,
                                ),
                            ],
                            **{"style": {"maxWidth": "1200px"}},
                        ),
                    ),
                ],
            ),
        ],
    )
