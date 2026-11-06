"""Bulma primitives used by the Dash application."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

from dash import dcc, html

BulmaColor = Literal[
    "white",
    "black",
    "light",
    "dark",
    "primary",
    "link",
    "info",
    "success",
    "warning",
    "danger",
]

ColorArg = BulmaColor | None


def _merge_class(kwargs: dict[str, Any], class_name: str, condition: bool = True) -> None:
    if not condition:
        return
    existing = kwargs.get("className")
    kwargs["className"] = f"{existing} {class_name}" if existing else class_name


def container(children: Any = None, fluid: bool = False, **kwargs) -> html.Div:
    _merge_class(kwargs, "container")
    _merge_class(kwargs, "is-fluid", fluid)
    return html.Div(children, **kwargs)


def box(children: Any = None, **kwargs) -> html.Div:
    _merge_class(kwargs, "box")
    return html.Div(children, **kwargs)


def section(children: Any = None, **kwargs) -> html.Section:
    _merge_class(kwargs, "section")
    return html.Section(children, **kwargs)


def columns(
    children: Any = None,
    *,
    centered: bool = False,
    gapless: bool = False,
    multiline: bool = False,
    **kwargs,
) -> html.Div:
    _merge_class(kwargs, "columns")
    _merge_class(kwargs, "is-centered", centered)
    _merge_class(kwargs, "is-gapless", gapless)
    _merge_class(kwargs, "is-multiline", multiline)
    return html.Div(children, **kwargs)


def column(children: Any = None, *, size: str | int | None = None, **kwargs) -> html.Div:
    _merge_class(kwargs, "column")
    if size is not None:
        size_class = size if isinstance(size, str) and size.startswith("is-") else f"is-{size}"
        _merge_class(kwargs, size_class)
    return html.Div(children, **kwargs)


def title(
    text: Any,
    *,
    size: int = 1,
    spaced: bool = False,
    subtitle: bool = False,
    **kwargs,
) -> html.H1:
    _merge_class(kwargs, "title" if not subtitle else "subtitle")
    _merge_class(kwargs, f"is-{size}")
    _merge_class(kwargs, "is-spaced", spaced)
    return html.H1(text, **kwargs)


def card(children: Any = None, **kwargs) -> html.Div:
    _merge_class(kwargs, "card")
    return html.Div(children, **kwargs)


def card_header(children: Any = None, **kwargs) -> html.Header:
    _merge_class(kwargs, "card-header")
    return html.Header(children, **kwargs)


def card_header_title(text: Any, **kwargs) -> html.P:
    _merge_class(kwargs, "card-header-title")
    return html.P(text, **kwargs)


def card_content(children: Any = None, **kwargs) -> html.Div:
    _merge_class(kwargs, "card-content")
    return html.Div(children, **kwargs)


def notification(
    children: Any = None,
    *,
    color: ColorArg = None,
    light: bool = False,
    **kwargs,
) -> html.Div:
    _merge_class(kwargs, "notification")
    _merge_class(kwargs, f"is-{color}", color is not None)
    _merge_class(kwargs, "is-light", light)
    return html.Div(children, **kwargs)


def tag(
    text: Any,
    *,
    color: ColorArg = "primary",
    rounded: bool = False,
    light: bool = False,
    **kwargs,
) -> html.Span:
    _merge_class(kwargs, "tag")
    _merge_class(kwargs, f"is-{color}", color is not None)
    _merge_class(kwargs, "is-rounded", rounded)
    _merge_class(kwargs, "is-light", light)
    return html.Span(text, **kwargs)


def tags(children: Sequence[Any], **kwargs) -> html.Div:
    _merge_class(kwargs, "tags")
    return html.Div(list(children), **kwargs)


def button(
    children: Any = None,
    *,
    color: ColorArg = "primary",
    light: bool = False,
    rounded: bool = False,
    outlined: bool = False,
    href: str | None = None,
    **kwargs,
) -> Any:
    _merge_class(kwargs, "button")
    _merge_class(kwargs, f"is-{color}", color is not None)
    _merge_class(kwargs, "is-light", light)
    _merge_class(kwargs, "is-rounded", rounded)
    _merge_class(kwargs, "is-outlined", outlined)
    if href is not None:
        return dcc.Link(children, href=href, **kwargs)
    return html.Button(children, **kwargs)


def breadcrumb(parts: Sequence[tuple[str, str]], **kwargs) -> html.Nav:
    _merge_class(kwargs, "breadcrumb")
    items = [
        html.Li(
            dcc.Link(name, href=href),
            className="is-active" if index == len(parts) - 1 else None,
        )
        for index, (name, href) in enumerate(parts)
    ]
    return html.Nav(html.Ul(items), **kwargs)
