"""AC-AES-253 positive: clean HOME/non-workspace installed-only E2E."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "v1/tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "v1/tests"))

import intent_fidelity_e2e_support as e2e


def test_req_139_positive_installed_only_four_artifacts(tmp_path):
    rec = e2e.run_installed_e2e(tmp_path)
    assert rec["ok"] is True, rec
    installed = Path(rec["installed_root"]).resolve()
    assert all(installed in Path(p).resolve().parents for p in rec["loaded_paths"])
    assert rec["intent_trace"]["ok"] is True
    assert rec["claim_ceiling"] == "TEST_ENV_ONLY"
    assert rec["release_status"] == "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY"


def test_req_139_positive(tmp_path):
    test_req_139_positive_installed_only_four_artifacts(tmp_path)
