"""AC-AES-268 positive: shared owner ADR/matrix/boundary/placement executable."""
from __future__ import annotations

import json
from pathlib import Path

from aes import governance_v1

ROOT = Path(__file__).resolve().parents[2]


def test_req_144_positive_single_owner_and_capability_placement():
    boundary = json.loads((ROOT / "AMBP/governance/OWNERSHIP-BOUNDARY.json").read_text(encoding="utf-8"))
    placement = json.loads((ROOT / "AMBP/governance/capability-placement.json").read_text(encoding="utf-8"))
    adr = (ROOT / "AMBP/governance/ADR-R16-SHARED-OWNER.md").read_text(encoding="utf-8")
    assert governance_v1.validate_ownership_matrix(boundary, root=ROOT) == []
    assert governance_v1.validate_capability_placement(placement, root=ROOT) == []
    assert "CEE" in adr and "DESCRIPTIVE_ONLY" in adr
    assert "single owner" in adr.lower() or "single owner" in adr.lower()
    caps = {e["capability"]: e for e in boundary["capabilities"]}
    for cap in ("cee_v1", "jit_v1", "prefab_v1"):
        assert caps[cap]["owner"] == "AES"
        assert caps[cap]["import_boundary"]["child_may_copy_aes"] is False
    for cap in ("oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "assure_v1", "delivery_v1"):
        assert caps[cap]["owner_repo"] == "AES-PA-ASES"
    assert caps["knowledge_v1"]["owner_repo"] == "AES-CKRS"
    assert governance_v1.CEE_FIXED_MODE == "DESCRIPTIVE_ONLY"


def test_req_144_positive():
    test_req_144_positive_single_owner_and_capability_placement()
