#!/usr/bin/env python3
"""Self-contained AES plugin CLI wrapper (stdlib only)."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
for cand in (ROOT / "runtime" / "src", ROOT / "src"):
    if cand.is_dir():
        sys.path.insert(0, str(cand))
        break
from aes.cli import main  # noqa: E402
if __name__ == "__main__":
    raise SystemExit(main())
