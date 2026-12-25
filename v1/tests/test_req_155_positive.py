"""AC-AES-301 positive: four-cell schema compatibility + migration rollback."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))

from pa_ases import intent_compatibility_v1 as compat, intent_migration_v1 as mig


def test_req_155_positive_matrix_and_migration_receipt():
    matrix = compat.compatibility_matrix()
    assert matrix["ok"] is True
    assert len(matrix["cells"]) == 4
    assert compat.read_with_old_reader(
        {"intent_ledger_digest": "a" * 64})["intent_binding_ignored"] is True
    legacy = {"schema_version": 1,
              "turns": [{"id": "U1", "role": "explicit", "speaker": "Owner",
                         "text": "legacy"}]}
    migrated = mig.migrate_artifact(legacy)
    assert migrated["receipt"]["status"] == "CANDIDATE_MIGRATED_NEEDS_OWNER"
    assert migrated["turns"][0]["role"] == "inferred"
    assert migrated["turns"][0]["authority"] == "UNVERIFIED_LEGACY"
    assert mig.migration_rollback_verify(legacy, migrated)["ok"] is True


def test_req_155_positive():
    test_req_155_positive_matrix_and_migration_receipt()
