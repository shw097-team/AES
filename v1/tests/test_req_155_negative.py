"""AC-AES-302 negative: silent upgrade / ignored flag / bad schema fail."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))

from pa_ases import intent_compatibility_v1 as compat, intent_migration_v1 as mig


def test_req_155_negative_legacy_never_silently_verified():
    old = {"schema_version": 1, "requirements": [{"id": "R1", "text": "x"}]}
    new_reader = compat.read_with_new_reader(old)
    assert new_reader["ok"] is False
    assert new_reader["status"] == "UNVERIFIED_LEGACY"
    assert new_reader["claim_ceiling"] == "UNVERIFIED_LEGACY"
    new_artifact = {"intent_ledger_digest": "a" * 64,
                    "intent_projection_id": "P1",
                    "turns": [{"role": "explicit", "speaker": "Owner"}]}
    old_reader = compat.read_with_old_reader(new_artifact)
    assert old_reader["intent_binding_ignored"] is True
    assert old_reader["claim_ceiling"] == "UNVERIFIED_LEGACY"
    assert old_reader["semantic_pass"] is False
    migrated = mig.migrate_artifact(old)
    assert migrated["receipt"]["status"] == "CANDIDATE_MIGRATED_NEEDS_OWNER"
    bad = compat.read_with_new_reader({"intent_ledger_digest": "bad"})
    assert bad["ok"] is False and bad["status"] == "FAIL_CLOSED"
    # Old reader must always flag newer schema/fields.
    assert compat.read_with_old_reader(migrated)["intent_binding_ignored"] is True


def test_req_155_negative():
    test_req_155_negative_legacy_never_silently_verified()
