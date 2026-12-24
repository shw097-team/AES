"""Canonical CKRS v1 knowledge/evidence store tests (no PA-ASES dependency)."""
from __future__ import annotations

import sys
from pathlib import Path


PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / "scripts"))

from ckrs_runtime import knowledge_v1 as kv  # noqa: E402


def test_raw_structure_semantics_across_acl_and_receipts():
    store = kv.KnowledgeStore("ckrs-test")
    raw = store.add_raw(
        "S-1", "alpha beta gamma\nsecond line", locator="vol-01:1-2",
        version="v1", acl=["group:research"], consumer="ckrs.research",
    )
    assert raw["decision"] == "ALLOW" and raw["semantic_pass"] is False
    assert kv.receipt_digest_valid(raw)
    denied = store.add_raw(
        "S-2", "must not replace raw", locator="vol-01:3", version="v1",
        acl=["group:research"], consumer="ckrs.research", source_kind="wiki",
    )
    assert denied["decision"] == "DENY"
    assert denied["error_code"] == "RAW_REPLACEMENT_FORBIDDEN"
    span = kv.make_span("alpha beta gamma", "vol-01:1-1", 1, 1)
    assert store.add_structure("S-1", [span])["decision"] == "ALLOW"
    sem = store.add_semantic(
        "S-1", content="derived only", evidence_spans=[span],
        consumer="ckrs.research", derived_kind="summary",
    )
    assert sem["decision"] == "ALLOW" and sem["semantic_pass"] is False
    assert sem["raw_replaced"] is False
    assert store.retrieve("alpha", principal="researcher", groups=["research"])["decision"] == "ALLOW"
    hidden = store.retrieve("alpha", principal="outsider", groups=["other"])
    assert hidden["decision"] == "DENY" and hidden["error_code"] == "ACCESS_DENIED"


def test_raw_change_invalidates_derived_and_clears_cache():
    store = kv.KnowledgeStore("ckrs-invalidation")
    assert store.add_raw(
        "S-1", "alpha one", locator="vol-01:1", version="v1",
        acl=["*"], consumer="ckrs.research",
    )["decision"] == "ALLOW"
    span = kv.make_span("alpha one", "vol-01:1", 1, 1)
    assert store.add_semantic(
        "S-1", content="derived view", evidence_spans=[span],
        consumer="ckrs.research",
    )["decision"] == "ALLOW"
    assert store.retrieve("alpha", principal="user")["decision"] == "ALLOW"
    changed = store.add_raw(
        "S-1", "alpha two", locator="vol-01:1", version="v2",
        acl=["*"], consumer="ckrs.research",
    )
    assert changed["decision"] == "ALLOW"
    assert changed["invalidation"]["semantics_invalidated_count"] == 1
    assert changed["invalidation"]["cache_entries_invalidated"] >= 1
