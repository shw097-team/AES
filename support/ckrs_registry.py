#!/usr/bin/env python3
"""CKRS project TaskRef registry template.

Native ``pa_ases execute`` sets ``TaskContext.product_root`` to the PA-ASES
source tree (a known defect for this host). This registry binds the real CKRS
product checkout from ``CKRS_PRODUCT_ROOT`` instead.

The C01–C10 callables are fail-closed placeholders. The product Mission must
implement them in the product checkout; until then a task returns FAILED and
must never be reported as APPLIED.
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


def _not_implemented(task: str):
    def run(row):
        raise RuntimeError(
            f"{task}_NOT_IMPLEMENTED_IN_REPAIR_MISSION: "
            "implement in the product checkout before executing")
    return run


def registry(tc):
    root = _product_root()
    tc.product_root = root
    return {f"C{i:02d}": _not_implemented(f"C{i:02d}") for i in range(1, 11)}
