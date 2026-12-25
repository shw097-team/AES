"""AC-AES-251 negative: stale/tampered metadata cache cannot pass."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes import binding_v1, doctor
from intent_fidelity_fixtures import make_ledger


def test_req_138_negative_tampered_matrix_and_bad_ledger_fail(tmp_path):
    matrix = binding_v1.build_version_matrix(ROOT, WORKSPACE)
    assert binding_v1.verify_version_matrix(matrix) == []
    tampered = copy.deepcopy(matrix)
    tampered["plugins"]["ckrs"]["declared_version"] = "0.6.0"
    errs = binding_v1.verify_version_matrix(tampered)
    assert errs and any("VERSION" in e or "MATRIX_DIGEST" in e for e in errs)
    tampered2 = copy.deepcopy(matrix)
    tampered2["plugins"]["pa-ases-fde-stack"]["runtime_files_verified"] = False
    assert binding_v1.verify_version_matrix(tampered2)
    doc = doctor.run_doctor(ROOT, intent_ledger={"ledger_digest": "0" * 64})
    assert doc["ok"] is False
    assert doc["checks"]["intent_fidelity"]["status"] == "FAIL"
    legacy = doctor.run_doctor(ROOT)
    assert legacy["checks"]["intent_fidelity"]["status"] == "UNVERIFIED_LEGACY"
    assert binding_v1.classify_artifact(tmp_path / "unknown") == "MISSING"


def test_req_138_negative(tmp_path):
    test_req_138_negative_tampered_matrix_and_bad_ledger_fail(tmp_path)
