"""AC-AES-248 negative: mirror mismatch / missing pair / tampered pin rejected."""
from __future__ import annotations

import copy
import json
from pathlib import Path

from aes import intent_audit_v1

ROOT = Path(__file__).resolve().parents[2]


def test_req_137_negative_mirror_mutations_rejected():
    mirror = json.loads((ROOT / "AMBP/MIRROR-SYNC.json").read_text(encoding="utf-8"))
    bad = copy.deepcopy(mirror)
    bad["pairs"][0]["equal"] = False
    assert intent_audit_v1.validate_mirror_sync(ROOT, bad)["ok"] is False
    bad2 = copy.deepcopy(mirror)
    bad2["r14_tree_digest"] = "0" * 64
    assert any("MIRROR_IMMUTABLE_DIGEST_MISMATCH" in e or
               "IMMUTABLE_TREE_PIN_MISMATCH" in e
               for e in intent_audit_v1.validate_mirror_sync(ROOT, bad2)["errors"])
    bad4 = copy.deepcopy(mirror)
    bad4["r18_tree_digest"] = "0" * 64
    assert any("MIRROR_IMMUTABLE_DIGEST_MISMATCH:r18" in e
               for e in intent_audit_v1.validate_mirror_sync(ROOT, bad4)["errors"])
    bad3 = copy.deepcopy(mirror)
    bad3["pairs"][0]["mirror_path"] = "AMBP/r14/DOES_NOT_EXIST"
    assert any("MIRROR_PAIR_FILE_MISSING" in e
               for e in intent_audit_v1.validate_mirror_sync(ROOT, bad3)["errors"])


def test_req_137_negative():
    test_req_137_negative_mirror_mutations_rejected()
