"""AC-AES-247 positive: MIRROR-SYNC pins r14 and matches root/mirror bytes."""
from __future__ import annotations

import json
from pathlib import Path

from aes import intent_audit_v1

ROOT = Path(__file__).resolve().parents[2]


def test_req_137_positive_mirror_sync_and_r14_immutable():
    mirror = json.loads((ROOT / "AMBP/MIRROR-SYNC.json").read_text(encoding="utf-8"))
    rec = intent_audit_v1.validate_mirror_sync(ROOT, mirror)
    assert rec["ok"] is True, rec["errors"]
    assert mirror["pairs"]
    assert all(p["equal"] is True for p in mirror["pairs"])
    assert mirror["r14_tree_digest"] == rec["actual"]["r14_tree_digest"]
    assert mirror["r16_tree_digest"] == rec["actual"]["r16_tree_digest"]
    assert mirror["r17_tree_digest"] == rec["actual"]["r17_tree_digest"]
    assert mirror["r18_tree_digest"] == rec["actual"]["r18_tree_digest"]
    r18 = json.loads((ROOT / "AMBP/r18/MIRROR-SYNC.json").read_text(encoding="utf-8"))
    assert r18["r14_tree_digest"] == mirror["r14_tree_digest"]
    assert "r18_tree_digest" not in r18
    assert r18["r18_tree_digest_ref"] == "AMBP/MIRROR-SYNC.json"


def test_req_137_positive():
    test_req_137_positive_mirror_sync_and_r14_immutable()
