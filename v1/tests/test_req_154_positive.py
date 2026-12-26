"""AC-AES-298 positive: clean-HOME installed-only intent roundtrip E2E."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "v1/tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "v1/tests"))

import intent_fidelity_e2e_support as e2e


def test_req_154_positive_installed_only_roundtrip(tmp_path):
    rec = e2e.run_installed_e2e(tmp_path)
    assert rec["ok"] is True, rec
    installed = Path(rec["installed_root"]).resolve()
    for p in rec["loaded_paths"]:
        assert installed in Path(p).resolve().parents
    assert rec["claim_ceiling"] == "TEST_ENV_ONLY"
    assert rec["host_authenticity_verified"] is False
    assert rec["release_status"] == "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY"
    assert rec["intent_trace"]["ok"] is True
    assert len(rec["capsule_digest"]) == 64
    assert len(rec["intent_trace"]["nodes"]["ledger"]) == 64
    # The roundtrip receipt itself is recomputable.
    assert rec["intent_trace"]["trace_digest"] == \
        __import__("aes.intent_binding_v1", fromlist=["x"]).canonical_digest(
            {k: v for k, v in rec["intent_trace"].items() if k != "trace_digest"})


def test_req_154_positive(tmp_path):
    test_req_154_positive_installed_only_roundtrip(tmp_path)
