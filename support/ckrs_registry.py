#!/usr/bin/env python3
"""Historical CKRS AMBP r2 TaskRef registry template (read-only history).

C01-C10 were completed in the earlier construction mission. This helper is
retained only so historical AMBP evidence remains inspectable; it is not the
current product entry and never creates new effects. Current product entry is
``STATUS.md`` and ``plugin-dist/ckrs/`` (v0.2.1 candidate).
"""

from __future__ import annotations

import os
from pathlib import Path


def _product_root() -> Path:
    raw = os.environ.get("CKRS_PRODUCT_ROOT", "")
    if not raw:
        raise RuntimeError("CKRS_PRODUCT_ROOT_NOT_SET")
    root = Path(raw).resolve()
    if not (root / ".git").exists():
        raise RuntimeError(f"CKRS_PRODUCT_ROOT_NOT_A_CHECKOUT: {root}")
    return root


def _historical_only(task: str):
    def run(row):
        raise RuntimeError(
            f"HISTORICAL_ONLY:{task}: AMBP r2 C01-C10 were already APPLIED; "
            "use the current product entry (STATUS.md / plugin-dist/ckrs) instead")
    return run


def registry(tc):
    root = _product_root()
    tc.product_root = root
    return {f"C{i:02d}": _historical_only(f"C{i:02d}") for i in range(1, 11)}
