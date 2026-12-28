#!/usr/bin/env python3
"""Self-contained CLI bootstrap shipped inside each PA plugin (no PYTHONPATH)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pa_ases.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
