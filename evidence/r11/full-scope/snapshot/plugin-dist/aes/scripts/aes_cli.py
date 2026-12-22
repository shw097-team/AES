#!/usr/bin/env python3
"""Self-contained AES plugin CLI wrapper (stdlib only)."""
from __future__ import annotations

import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT / "runtime" / "src"))

from aes.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
