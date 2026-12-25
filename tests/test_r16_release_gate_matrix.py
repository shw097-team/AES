"""T221 release gate matrix: HOLD positive and blocking negative variants."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes.release_gate_r16 import evaluate_release_gate
from r16_contract_helpers import make_release_workspace


def test_release_gate_matrix():
    fx = make_release_workspace(ROOT / "tmp" / "gate-matrix")
    assert evaluate_release_gate(fx["aes"], fx["workspace"])["decision"] == "HOLD_NO_RELEASE"
    # AES-only (missing CKRS plugin) blocks.
    import shutil
    shutil.rmtree(fx["ckrs"] / "plugin-dist/ckrs")
    rec = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=False)
    assert rec["ok"] is False
    assert any("MISSING_COMPONENT" in e or "RUNTIME_DISTRIBUTION" in e for e in rec["errors"])
