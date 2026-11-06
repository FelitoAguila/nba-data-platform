"""Application configuration.

This module holds branding, theme tokens, navigation, and shared project links
for the NBA Analytics Dash app. Page modules are registered in
``pages/registry.py``; feature pages are declared in ``features/catalog.py``.
"""

from __future__ import annotations

from dataclasses import dataclass

APP_NAME = "NBA Analytics"
APP_SHORT_NAME = "NBA"
APP_DESCRIPTION = (
    "A platform to explore several analytical tools and visualizations "
    "powered by NBA data."
)
APP_AUTHOR = "Felix Manuel Aguila Alonso"
APP_COPYRIGHT = "NBA Analytics"
APP_LICENSE = "MIT"

GITHUB_PROFILE_URL = "https://github.com/FelitoAguila"
GITHUB_REPO_URL = "https://github.com/FelitoAguila/nba-data-platform"
LINKEDIN_URL = "https://www.linkedin.com/in/felix-aguila/"
WEBSITE_URL = "https://felitoaguila.github.io/"

PRIMARY_COLOR = "hsl(171, 100%, 41%)"
PRIMARY_COLOR_HEX = "#00d1b2"

BULMA_CSS = "https://cdnjs.cloudflare.com/ajax/libs/bulma/0.9.4/css/bulma.min.css"
FONT_AWESOME_CSS = (
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.2/css/all.min.css"
)
EXTERNAL_STYLESHEETS = [BULMA_CSS, FONT_AWESOME_CSS]

DEFAULT_THEME = "light"


@dataclass(frozen=True)
class NavItem:
    label: str
    href: str
    icon: str | None = None
    external: bool = False


@dataclass(frozen=True)
class NavDivider:
    pass


NAV_LINKS: list[NavItem] = [
    NavItem("Features", "/features"),
]

ABOUT_MENU: list[NavItem | NavDivider] = [
    NavItem("About", "/about", "fa-solid fa-circle-info"),
    NavItem("Source code", GITHUB_REPO_URL, "fa-solid fa-code", external=True),
    NavDivider(),
    NavItem("GitHub", GITHUB_PROFILE_URL, "fa-brands fa-github", external=True),
    NavItem("LinkedIn", LINKEDIN_URL, "fa-brands fa-linkedin", external=True),
    NavItem("Website", WEBSITE_URL, "fa-solid fa-globe", external=True),
]


@dataclass(frozen=True)
class SidebarItem:
    label: str
    icon: str
    href: str | None = None
    active: bool = False


@dataclass(frozen=True)
class SidebarSection:
    label: str | None
    items: tuple[SidebarItem, ...]


SIDEBAR_ITEMS: tuple[SidebarItem, ...] = (
    SidebarItem("Features Overview", "fa-solid fa-table-cells", href="/features"),
)

@dataclass(frozen=True)
class FooterLink:
    label: str
    href: str
    icon: str | None = None
    external: bool = False


@dataclass(frozen=True)
class FooterSection:
    title: str
    links: tuple[FooterLink, ...]


FOOTER_SECTIONS: tuple[FooterSection, ...] = (
    FooterSection(
        "Explore",
        (
            FooterLink("Overview", "/"),
            FooterLink("Features", "/features"),
            FooterLink("About", "/about"),
        ),
    ),
    FooterSection(
        "Project",
        (
            FooterLink(
                "Source code",
                GITHUB_REPO_URL,
                "fa-brands fa-github",
                external=True,
            ),
        ),
    ),
    FooterSection(
        "Connect",
        (
            FooterLink(
                "GitHub",
                GITHUB_PROFILE_URL,
                "fa-brands fa-github",
                external=True,
            ),
            FooterLink(
                "LinkedIn",
                LINKEDIN_URL,
                "fa-brands fa-linkedin",
                external=True,
            ),
            FooterLink(
                "Website",
                WEBSITE_URL,
                "fa-solid fa-globe",
                external=True,
            ),
        ),
    ),
)

FOOTER_DISCLAIMER = (
    "Data via NBA Stats / nba_api. Not affiliated with the NBA."
)
FOOTER_POWERED_BY = "Built with Dash and BigQuery."
