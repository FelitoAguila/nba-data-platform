"""Collapsible dashboard sidebar.

A narrow, sticky icon sidebar that expands on hover or focus to reveal labels and
section names. Items with ``href`` navigate; other items remain presentational
buttons.
"""

from __future__ import annotations

from collections.abc import Sequence

from dash import dcc, html

from .. import config


def _item(item: config.SidebarItem) -> dcc.Link | html.Button:
    classes = "mp-sidenav-item is-selected" if item.active else "mp-sidenav-item"
    aria: dict[str, str] = {"aria-label": item.label}
    if item.active:
        aria["aria-current"] = "true"

    children = [
        html.Span(html.I(className=item.icon), className="icon mp-sidenav-icon"),
        html.Span(item.label, className="mp-sidenav-label"),
    ]

    if item.href:
        return dcc.Link(
            children,
            href=item.href,
            className=classes,
            title=item.label,
        )

    return html.Button(
        children,
        className=classes,
        type="button",
        title=item.label,
        **aria,
    )


def _section(section: config.SidebarSection) -> html.Div:
    children: list[object] = []
    if section.label:
        children.append(html.P(section.label, className="mp-sidenav-section-label"))
    children.append(
        html.Div([_item(item) for item in section.items], className="mp-sidenav-group")
    )
    return html.Div(children, className="mp-sidenav-section")


def sidenav(sections: Sequence[config.SidebarSection]) -> html.Div:
    nav_children: list[object] = []
    for index, section in enumerate(sections):
        if index:
            nav_children.append(html.Hr(className="mp-sidenav-sep"))
        nav_children.append(_section(section))

    toggle = html.Button(
        html.Span(html.I(className="fa-solid fa-angles-right"), className="icon"),
        className="mp-sidenav-toggle",
        id="mp-sidenav-toggle",
        type="button",
        title="Toggle navigation",
        **{
            "aria-label": "Toggle navigation",
            "aria-expanded": "false",
            "aria-controls": "mp-sidenav",
        },
    )

    return html.Div(
        className="mp-sidenav-slot",
        children=html.Aside(
            [toggle, html.Nav(nav_children, className="mp-sidenav-nav")],
            id="mp-sidenav",
            className="mp-sidenav",
            **{"aria-label": "Section navigation"},
        ),
    )
