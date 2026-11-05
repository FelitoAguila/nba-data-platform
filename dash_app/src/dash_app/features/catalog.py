"""Feature catalog and navigation helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from .. import config
from . import daily_historic_leaders


@dataclass(frozen=True)
class Feature:
    key: str
    title: str
    description: str
    route: str
    icon: str
    layout: Callable[[], Any]
    register_callbacks: Callable[[Any], None]


@dataclass(frozen=True)
class DatasetFeatureGroup:
    key: str
    title: str
    description: str
    features: tuple[Feature, ...]


DATASET_FEATURE_GROUPS: tuple[DatasetFeatureGroup, ...] = (
    DatasetFeatureGroup(
        key="gamelogs_regular_season",
        title="Game Logs — Regular Season",
        description="Player-level box scores for every regular-season game.",
        features=(
            Feature(
                key=daily_historic_leaders.FEATURE_KEY,
                title=daily_historic_leaders.FEATURE_TITLE,
                description="Pick a date and see the top performances from that day.",
                route=daily_historic_leaders.FEATURE_ROUTE,
                icon="fa-solid fa-calendar-day",
                layout=daily_historic_leaders.layout,
                register_callbacks=daily_historic_leaders.register_callbacks,
            ),
        ),
    ),
)


def feature_pages() -> dict[str, Feature]:
    """Return feature pages keyed by route."""
    return {
        feature.route: feature
        for group in DATASET_FEATURE_GROUPS
        for feature in group.features
    }


def sidebar_sections(active_feature: str | None = None) -> list[config.SidebarSection]:
    """Build the sidebar sections from static links and the feature catalog."""
    static_items = tuple(
        config.SidebarItem(
            item.label,
            item.icon,
            href=item.href,
            active=item.href == "/features" and active_feature is None,
        )
        for item in config.SIDEBAR_ITEMS
    )

    sections = [config.SidebarSection(None, static_items)]
    for group in DATASET_FEATURE_GROUPS:
        items = tuple(
            config.SidebarItem(
                feature.title,
                feature.icon,
                href=feature.route,
                active=feature.key == active_feature,
            )
            for feature in group.features
        )
        sections.append(config.SidebarSection(group.title, items))
    return sections
