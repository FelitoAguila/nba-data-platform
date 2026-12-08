"""Raw ingestion and transformation pipelines for NBA Analytics.

The first implemented slice ingests static teams, static players, and player
game logs from ``nba_api`` into local landing JSON and raw Parquet files.
"""

from __future__ import annotations

__all__ = ["__version__"]

__version__ = "0.1.0"
