"""Reusable dashboard card component."""

from __future__ import annotations

from dash import dcc, html


def dashboard_card(
    title: str,
    description: str,
    *,
    icon: str | None = None,
    href: str | None = None,
) -> html.Div | dcc.Link:
    icon_el = (
        html.Span(html.I(className=icon), className="icon mp-dash-icon")
        if icon
        else None
    )
    children = [
        icon_el,
        html.P(title, className="mp-dash-title"),
        html.P(description, className="mp-dash-desc"),
    ]
    if href:
        return dcc.Link(children, href=href, className="mp-dash-card")
    return html.Div(children, className="mp-dash-card")
