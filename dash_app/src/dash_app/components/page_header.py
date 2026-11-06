"""Dashboard page header: breadcrumb row plus an icon/title/action row."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from dash import html

from . import bulma as b


def page_header(
    title: str,
    breadcrumb: Sequence[tuple[str, str]],
    *,
    icon: str | None = "fa-solid fa-table-cells",
    action: Any = None,
) -> html.Div:
    heading_children: list[object] = []
    if icon:
        heading_children.append(html.Span(html.I(className=icon), className="icon mp-page-icon"))
    heading_children.append(html.H1(title, className="mp-page-title"))

    return html.Div(
        className="mp-page-header",
        children=[
            b.breadcrumb(breadcrumb),
            html.Div(
                className="mp-page-title-row",
                children=[
                    html.Div(
                        className="mp-page-heading",
                        children=heading_children,
                    ),
                    action,
                ],
            ),
        ],
    )
