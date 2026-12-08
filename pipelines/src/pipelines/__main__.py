"""Allow ``python -m pipelines``."""

from __future__ import annotations

from pipelines.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
