"""NBA Analytics Dash application package."""

from __future__ import annotations

__all__ = ["main"]


def main() -> None:
    from .app import main as _main

    _main()
