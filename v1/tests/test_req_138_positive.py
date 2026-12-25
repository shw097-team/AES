"""AC-AES-250 positive: binding/doctor read live installed cache and verify."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes import binding_v1, doctor
from intent_fidelity_fixtures import make_ledger


def test_req_138_positive_live_bindings_and_doctor():
    rec = binding_v1.check_live_bindings(ROOT, WORKSPACE)
    assert rec["ok"] is True, rec["errors"]
    matrix = rec["matrix"]
    assert matrix["kind"] == "AES_V1_VERSION_MATRIX"
    assert matrix["aes"]["version"] == matrix["aes"]["profile_version"]
    assert matrix["aes"]["commit"]
    assert len(matrix["plugins"]) == 3
    for pid, entry in matrix["plugins"].items():
        assert entry["declared_version"] == entry["dist_version"], pid
        assert entry["runtime_source"] and entry["runtime_files_verified"], pid
    doc = doctor.run_doctor(ROOT, intent_ledger=make_ledger())
    assert doc["ok"] is True
    assert doc["checks"]["intent_fidelity"]["status"] == "VALID"
    assert doc["claim_ceiling"] == "TEST_ENV_ONLY"
    assert doc["host_authenticity_verified"] is False


def test_req_138_positive():
    test_req_138_positive_live_bindings_and_doctor()
