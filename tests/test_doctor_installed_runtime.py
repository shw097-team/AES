"""AC-AES-250/252: doctor reads installed runtime and reports intent status."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes import doctor
from intent_fidelity_fixtures import make_ledger


def test_doctor_installed_runtime_profile_bundle_intent():
    doc = doctor.run_doctor(ROOT, intent_ledger=make_ledger())
    assert doc["ok"] is True, doc
    assert doc["checks"]["profile"]["ok"] is True
    assert doc["checks"]["ambp_bundle"]["ok"] is True
    assert doc["checks"]["intent_fidelity"]["status"] == "VALID"
    legacy = doctor.run_doctor(ROOT)
    assert legacy["checks"]["intent_fidelity"]["status"] == "UNVERIFIED_LEGACY"
    bad = doctor.run_doctor(ROOT, intent_ledger={"ledger_digest": "bad"})
    assert bad["ok"] is False and bad["checks"]["intent_fidelity"]["status"] == "FAIL"
