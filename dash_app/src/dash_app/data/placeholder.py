"""Fake in-memory data used by the template pages.

Purpose
-------
Keep the original Dash template runnable without BigQuery credentials or network
access. The browse/list/detail pages and the current home page use these records
while the real data layer is being built.

Important
---------
This is **not real NBA data**. Do not use these values for analytics, products,
or feature decisions.

Current users
-------------
- ``pages/home.py`` (until replaced with repository data)
- ``pages/list.py``
- ``pages/detail.py``
- ``callbacks/search.py``

Future role
-----------
Keep this module for UI-only development and component tests. Real-data pages
should call ``data.repository`` instead. If a global placeholder mode is added,
make it an explicit setting; never silently fall back to fake data in production.

Public API
----------
- ``records()``: cached pandas DataFrame of fake records.
- ``get_record(record_id)``: one fake record as a dict, or ``None``.
- ``categories()``: available fake categories.
- ``statuses()``: available fake statuses.

See ``README.md`` in this directory for the data-layer architecture.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

_CATEGORIES = ["Alpha", "Beta", "Gamma", "Delta"]
_STATUSES = ["Active", "Pending", "Archived"]
_NAMES = [
    "Aurora",
    "Basalt",
    "Cinder",
    "Delta",
    "Ember",
    "Fjord",
    "Granite",
    "Harbor",
    "Iris",
    "Juniper",
    "Kestrel",
    "Lumen",
    "Meadow",
    "Nimbus",
    "Onyx",
    "Prairie",
    "Quartz",
    "Ridge",
    "Summit",
    "Tundra",
    "Umbra",
    "Vertex",
    "Willow",
    "Zephyr",
]


@lru_cache(maxsize=1)
def records() -> pd.DataFrame:
    rows = []
    for index, name in enumerate(_NAMES, start=1):
        rows.append(
            {
                "id": f"record-{index:03d}",
                "name": name,
                "category": _CATEGORIES[index % len(_CATEGORIES)],
                "status": _STATUSES[index % len(_STATUSES)],
                "score": round(0.1 + (index * 3.7) % 9.9, 2),
                "updated": f"2026-{(index % 12) + 1:02d}-{(index % 27) + 1:02d}",
            }
        )
    return pd.DataFrame(rows)


def get_record(record_id: str) -> dict | None:
    frame = records()
    match = frame[frame["id"] == record_id]
    if match.empty:
        return None
    return match.iloc[0].to_dict()


def categories() -> list[str]:
    return list(_CATEGORIES)


def statuses() -> list[str]:
    return list(_STATUSES)
