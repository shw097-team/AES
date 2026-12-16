#!/usr/bin/env python3
"""Launcher for the web-muse profile (works without installing a package)."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from web_muse.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
