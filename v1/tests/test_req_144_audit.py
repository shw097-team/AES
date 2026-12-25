"""AC-AES-270 audit: ownership matrix, import graph and placement consistent."""
from __future__ import annotations

import json
from pathlib import Path

from aes import governance_v1

ROOT = Path(__file__).resolve().parents[2]


def test_req_144_audit_single_owner_consistency():
    boundary = json.loads((ROOT / "AMBP/governance/OWNERSHIP-BOUNDARY.json").read_text(encoding="utf-8"))
    placement = json.loads((ROOT / "AMBP/governance/capability-placement.json").read_text(encoding="utf-8"))
    assert governance_v1.validate_ownership_matrix(boundary, root=ROOT) == []
    assert governance_v1.validate_capability_placement(placement, root=ROOT) == []
    owners = {}
    for entry in boundary["capabilities"]:
        cap = entry["capability"]
        assert cap not in owners
        owners[cap] = entry["owner_repo"]
    assert owners["cee_v1"] == "AES" and owners["jit_v1"] == "AES"
    assert owners["knowledge_v1"] == "AES-CKRS"
    # Children must not contain copies of shared control modules.
    for repo in ("AES-PA-ASES", "AES-CKRS"):
        for name in ("cee_v1.py", "jit_v1.py", "prefab_v1.py"):
            matches = list((ROOT.parent / repo).rglob(name))
            # Exclude historical archives/vendor zips; runtime copies forbidden.
            live = [p for p in matches if "plugin-dist" in p.parts or "src" in p.parts]
            assert live == [], (repo, name, live[:2])
