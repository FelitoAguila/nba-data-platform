"""Reusable dataset showcase components for the home page."""

from __future__ import annotations

from dataclasses import dataclass

from dash import html

__all__ = ["DatasetMetric", "DatasetView", "dataset_card"]


@dataclass(frozen=True)
class DatasetMetric:
    """One headline metric shown inside a dataset card."""

    label: str
    value: str


@dataclass(frozen=True)
class DatasetView:
    """Presentation data for one dataset showcase card."""

    key: str
    title: str
    description: str
    granularity: str
    coverage: str
    metrics: tuple[DatasetMetric, ...]
    icon: str | None = None


def _metric(metric: DatasetMetric) -> html.Div:
    return html.Div(
        [
            html.P(metric.value, className="mp-dataset-metric-value"),
            html.P(metric.label, className="mp-dataset-metric-label"),
        ],
        className="mp-dataset-metric",
    )


def _badge(text: str) -> html.Span:
    return html.Span(text, className="mp-dataset-badge")


def dataset_card(view: DatasetView) -> html.Article:
    """Render one full-width dataset showcase card."""
    title_children: list[object] = []
    if view.icon:
        title_children.append(
            html.Span(html.I(className=view.icon), className="icon mp-dataset-icon")
        )
    title_children.append(html.H2(view.title, className="mp-dataset-title"))

    return html.Article(
        id=f"dataset-{view.key}",
        className="mp-dataset-card",
        children=[
            html.Div(
                className="mp-dataset-header",
                children=[
                    html.Div(
                        className="mp-dataset-heading",
                        children=[
                            html.P("DATASET", className="mp-dataset-eyebrow"),
                            html.Div(title_children, className="mp-dataset-title-row"),
                            html.P(view.description, className="mp-dataset-description"),
                        ],
                    ),
                    html.Div(
                        className="mp-dataset-badges",
                        children=[_badge(view.granularity), _badge(view.coverage)],
                    ),
                ],
            ),
            html.Div(
                className="mp-dataset-metrics",
                children=[_metric(metric) for metric in view.metrics],
            ),
        ],
    )
