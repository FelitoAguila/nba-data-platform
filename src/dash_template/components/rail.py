"""Icon rail with hover fly-out option panels (used on the Features page)."""

from __future__ import annotations

from dash import dcc, html

from .. import config


def _option(item: config.NavItem) -> html.Li:
    children: list[object] = []
    if item.icon:
        children.append(html.Span(html.I(className=item.icon), className="icon"))
    children.append(html.Span(item.label))
    if item.external:
        link = html.A(children, href=item.href, target="_blank")
    else:
        link = dcc.Link(children, href=item.href)
    return html.Li(link)


def _item(section: config.NavSection) -> html.Div:
    return html.Div(
        className="mp-rail-item",
        children=[
            html.Span(
                html.I(className=section.icon or "fa-solid fa-circle"),
                className="icon mp-rail-icon",
            ),
            html.Span(section.label, className="mp-rail-label"),
            html.Div(
                className="mp-rail-flyout",
                children=[
                    html.P(section.label, className="mp-rail-flyout-title"),
                    html.Ul(
                        [_option(item) for item in section.items],
                        className="mp-rail-options",
                    ),
                ],
            ),
        ],
    )


def feature_rail(sections: list[config.NavSection]) -> html.Aside:
    return html.Aside(
        className="mp-rail",
        children=[_item(section) for section in sections],
    )
