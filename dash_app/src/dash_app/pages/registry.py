"""Page registry: maps URL paths to page layouts."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from ..features.catalog import feature_pages
from . import about, features, home, not_found


@dataclass(frozen=True)
class Page:
    title: str
    layout: Callable[..., Any]


_FEATURE_PAGES = {
    feature.route: Page(feature.title, feature.layout) for feature in feature_pages().values()
}

STATIC_PAGES: dict[str, Page] = {
    "/": Page("Dashboard", home.layout),
    "/about": Page("About", about.layout),
    "/features": Page("Features", features.layout),
    **_FEATURE_PAGES,
}


@dataclass(frozen=True)
class Resolved:
    title: str
    layout: Any
    found: bool


def normalize(pathname: str | None) -> str:
    pathname = (pathname or "/").split("?")[0]
    if len(pathname) > 1 and pathname.endswith("/"):
        pathname = pathname.rstrip("/")
    return pathname or "/"


def resolve(pathname: str | None) -> Resolved:
    path = normalize(pathname)

    if path in STATIC_PAGES:
        page = STATIC_PAGES[path]
        return Resolved(page.title, page.layout(), True)

    return Resolved("Not found", not_found.layout(), False)
