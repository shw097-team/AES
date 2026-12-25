"""AC-AES-269 negative: duplicate/unowned/child-copy/CEE gate fail closed."""
from __future__ import annotations

import copy
import json
from pathlib import Path

from aes import governance_v1

ROOT = Path(__file__).resolve().parents[2]


def _load():
    return json.loads((ROOT / "AMBP/governance/OWNERSHIP-BOUNDARY.json").read_text(encoding="utf-8"))


def test_req_144_negative_duplicate_unowned_child_import_and_cee_gate():
    m = _load()
    dup = copy.deepcopy(m)
    dup["capabilities"].append(copy.deepcopy(dup["capabilities"][0]))
    errs = governance_v1.validate_ownership_matrix(dup, root=ROOT)
    assert any("OWNERSHIP_DUPLICATE_CAPABILITY" in e for e in errs)
    child_import = copy.deepcopy(m)
    child_import["capabilities"][3]["import_boundary"]["child_may_import_aes"] = True
    assert any("OWNERSHIP_CHILD_IMPORT_BOUNDARY_INVALID" in e
               for e in governance_v1.validate_ownership_matrix(child_import, root=ROOT))
    no_owner = copy.deepcopy(m)
    no_owner["capabilities"][0].pop("owner")
    assert any("OWNERSHIP_OWNER_MISSING" in e
               for e in governance_v1.validate_ownership_matrix(no_owner, root=ROOT))
    cee = {"policy": {"cee_claim": "SUPERIORITY_GATE", "superiority_gate": True}}
    assert any("CEE_" in e for e in governance_v1.validate_cee_policy(cee))
    placement = json.loads((ROOT / "AMBP/governance/capability-placement.json").read_text(encoding="utf-8"))
    bad = copy.deepcopy(placement)
    bad["placements"][0]["claim_mode"] = "SUPERIORITY_GATE"
    assert any("CEE_MODE_INVALID" in e
               for e in governance_v1.validate_capability_placement(bad, root=ROOT))


def test_req_144_negative():
    test_req_144_negative_duplicate_unowned_child_import_and_cee_gate()
