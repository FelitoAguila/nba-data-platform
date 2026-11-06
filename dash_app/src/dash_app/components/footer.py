"""Multi-section portfolio footer."""

from __future__ import annotations

from datetime import date

from dash import dcc, html

from .. import config


def _footer_link(link: config.FooterLink) -> html.A | dcc.Link:
    children: list[object] = []
    if link.icon:
        children.append(
            html.Span(html.I(className=link.icon), className="icon")
        )
    children.append(html.Span(link.label))

    is_external = link.external and link.href != "#"
    props: dict[str, str] = {"className": "mp-footer-link", "href": link.href}
    if is_external:
        props.update({"target": "_blank", "rel": "noopener"})

    if link.href.startswith("/") and not is_external:
        return dcc.Link(children, **props)
    return html.A(children, **props)


def _footer_section(section: config.FooterSection) -> html.Div:
    return html.Div(
        className="mp-footer-section",
        children=[
            html.P(section.title, className="mp-footer-heading"),
            html.Div(
                [_footer_link(link) for link in section.links],
                className="mp-footer-links",
            ),
        ],
    )


def _brand() -> html.Div:
    return html.Div(
        className="mp-footer-brand",
        children=[
            html.P("Portfolio project", className="mp-footer-eyebrow"),
            html.Div(
                [
                    html.Img(
                        src="/assets/logo.svg",
                        className="mp-footer-logo",
                        alt=config.APP_NAME,
                    ),
                    html.Span(config.APP_NAME, className="mp-footer-brand-name"),
                ],
                className="mp-footer-brand-row",
            ),
            html.P(config.APP_DESCRIPTION, className="mp-footer-tagline"),
        ],
    )


def _bottom() -> html.Div:
    year = date.today().year

    return html.Div(
        className="mp-footer-bottom",
        children=[
            html.Div(
                className="mp-footer-meta",
                children=[
                    html.P(
                        [
                            f"© {year} ",
                            html.Strong(config.APP_AUTHOR),
                            " · ",
                            html.A(
                                config.APP_LICENSE,
                                href="https://opensource.org/licenses/MIT",
                                target="_blank",
                                rel="noopener",
                            ),
                            " License",
                        ]
                    ),
                ],
            ),
            html.Div(
                className="mp-footer-meta mp-footer-attribution",
                children=[
                    html.P(config.FOOTER_DISCLAIMER),
                    html.P(config.FOOTER_POWERED_BY),
                ],
            ),
        ],
    )


def footer() -> html.Footer:
    return html.Footer(
        className="footer mp-footer",
        children=[
            html.Div(
                className="mp-footer-main",
                children=[
                    _brand(),
                    html.Div(
                        [
                            _footer_section(section)
                            for section in config.FOOTER_SECTIONS
                        ],
                        className="mp-footer-sections",
                    ),
                ],
            ),
            _bottom(),
        ],
    )
