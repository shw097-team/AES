"""AC-AES-277 positive: PA trusted-pin anchor ingest + append-only ledger store."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))

from pa_ases import intent_anchor_v1, intent_ledger_store_v1, oirp_v1


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _fixture(tmp_path):
    raw_dir = Path(tmp_path) / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    text = "Owner MUST preserve exact intent."
    raw_text = "S1 Owner turn 1: " + text + "\n"
    (raw_dir / "S1-turn1.txt").write_text(raw_text, encoding="utf-8", newline="\n")
    evidence = {
        "path": "S1-turn1.txt", "sha256": hashlib.sha256(raw_text.encode("utf-8")).hexdigest(),
        "locator": "session:S1/turn:1", "session_id": "S1", "turn_index": 1,
    }
    a = {
        "anchor_id": "O-CUR-01", "role": "explicit", "speaker": "Owner",
        "authority": "OWNER_EXPLICIT", "source_kind": "VERIFIED_OWNER_TURN",
        "session_id": "S1", "turn_index": 1, "timestamp_utc": "2026-12-24T00:00:00Z",
        "locator": "session:S1/turn:1", "verbatim_text": text,
        "verbatim_sha256": _sha(text), "text_sha256": _sha(text), "evidence": evidence,
    }
    pins = {"session:S1/turn:1": {"text_sha256": _sha(text),
                                  "evidence_sha256": evidence["sha256"],
                                  "session_id": "S1", "turn_index": 1}}
    return a, pins, raw_dir


def test_req_147_positive_verified_anchor_and_stable_digest(tmp_path):
    a, pins, raw_dir = _fixture(tmp_path)
    rec = intent_anchor_v1.validate_anchor(a, trusted_pins=pins, evidence_root=raw_dir)
    assert rec["ok"] is True and rec["verified_owner_explicit"] is True
    ledger = intent_anchor_v1.ingest_anchors(
        {"owner_intent_anchors": [a]}, trusted_pins=pins, evidence_root=raw_dir,
        required_locators=[a["locator"]])
    assert ledger["ok"] is True and ledger["owner_explicit_count"] == 1
    again = intent_anchor_v1.ingest_anchors(
        {"owner_intent_anchors": [a]}, trusted_pins=pins, evidence_root=raw_dir,
        required_locators=[a["locator"]])
    assert ledger["ledger_digest"] == again["ledger_digest"]
    # append-only ledger persistence is idempotent on replay and survives verify
    store = Path(tmp_path) / "store"
    r1 = intent_ledger_store_v1.append_ledger(store, ledger)
    r2 = intent_ledger_store_v1.append_ledger(store, ledger)
    assert r1["ok"] and r1["appended"] is True
    assert r2["ok"] and r2["appended"] is False and r2["reused"] is True
    assert intent_ledger_store_v1.verify_ledger_store(store)["ok"] is True
    legacy = oirp_v1.ingest_sources({
        "turns": [{"id": "U1", "role": "explicit", "speaker": "Owner", "text": "legacy"}],
    })
    assert legacy["owner_explicit_count"] == 0
    assert legacy["ok"] is True


def test_req_147_positive(tmp_path):
    test_req_147_positive_verified_anchor_and_stable_digest(tmp_path)
