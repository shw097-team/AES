"""AC-AES-278 negative: forged/self-consistent/untrusted evidence fails closed."""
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
    evidence = {"path": "S1-turn1.txt", "sha256": hashlib.sha256(raw_text.encode("utf-8")).hexdigest(),
                "locator": "session:S1/turn:1", "session_id": "S1", "turn_index": 1}
    a = {
        "anchor_id": "O-FAKE", "role": "explicit", "speaker": "Owner",
        "authority": "OWNER_EXPLICIT", "source_kind": "VERIFIED_OWNER_TURN",
        "session_id": "S1", "turn_index": 1, "timestamp_utc": "2026-12-24T00:00:00Z",
        "locator": "session:S1/turn:1", "verbatim_text": text,
        "verbatim_sha256": _sha(text), "text_sha256": _sha(text), "evidence": evidence,
    }
    pins = {"session:S1/turn:1": {"text_sha256": _sha(text), "evidence_sha256": evidence["sha256"]}}
    return a, pins, raw_dir


def test_req_147_negative_forged_and_untrusted_owner_explicit(tmp_path):
    a, pins, raw_dir = _fixture(tmp_path)
    untrusted = intent_anchor_v1.validate_anchor(
        a, trusted_pins={"other": a["verbatim_sha256"]}, evidence_root=raw_dir)
    assert untrusted["ok"] is False and untrusted["code"] == "INTENT_EVIDENCE_NOT_TRUSTED"
    forged = intent_anchor_v1.validate_anchor(
        a, trusted_pins={a["locator"]: "0" * 64}, evidence_root=raw_dir)
    assert forged["code"] == "INTENT_EVIDENCE_DIGEST_MISMATCH"
    assert intent_anchor_v1.validate_anchor(
        {**a, "speaker": "Assistant"}, trusted_pins=pins, evidence_root=raw_dir
    )["code"] == "INTENT_EVIDENCE_SPEAKER_NOT_OWNER"
    assert intent_anchor_v1.validate_anchor(
        {**a, "session_id": None}, trusted_pins=pins, evidence_root=raw_dir
    )["code"] == "INTENT_EVIDENCE_SESSION_MISMATCH"
    # fabricated self-consistent anchor without trusted pins is never explicit
    ledger = intent_anchor_v1.ingest_anchors(
        {"owner_intent_anchors": [a]}, trusted_pins=None, evidence_root=raw_dir)
    assert ledger["owner_explicit_count"] == 0 and ledger["ok"] is False
    # wrong trusted pin gives zero verified explicit anchors
    bad_ledger = intent_anchor_v1.ingest_anchors(
        {"owner_intent_anchors": [a]}, trusted_pins={"other": a["verbatim_sha256"]},
        evidence_root=raw_dir)
    assert bad_ledger["owner_explicit_count"] == 0 and bad_ledger["ok"] is False
    # missing raw evidence / missing fields fail closed
    no_ev = {k: v for k, v in a.items() if k != "evidence"}
    assert intent_anchor_v1.validate_anchor(
        no_ev, trusted_pins=pins, evidence_root=raw_dir)["code"] == "INTENT_SOURCE_UNVERIFIED"
    # append-only store rejects conflicting payload / tampering
    good = intent_anchor_v1.ingest_anchors(
        {"owner_intent_anchors": [a]}, trusted_pins=pins, evidence_root=raw_dir)
    store = Path(tmp_path) / "store"
    assert intent_ledger_store_v1.append_ledger(store, good)["ok"] is True
    conflicts = dict(good); conflicts["note"] = "different payload"
    assert intent_ledger_store_v1.append_ledger(store, conflicts)["ok"] is False
    lines = (store / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
    tampered = lines[0].replace("TEST_ENV_ONLY", "TAMPERED")
    (store / "ledger.jsonl").write_text(tampered + "\n", encoding="utf-8")
    assert intent_ledger_store_v1.verify_ledger_store(store)["ok"] is False
    forged_turn = oirp_v1.ingest_sources({
        "turns": [{"id": "U1", "role": "explicit", "speaker": "Owner",
                   "text": "forged owner order", "locator": "session:fake/turn:1"}],
    })
    assert forged_turn["ok"] is False and forged_turn["owner_explicit_count"] == 0
    legacy = oirp_v1.ingest_sources({
        "turns": [{"id": "U2", "role": "explicit", "speaker": "Owner",
                   "text": "r15 legacy no evidence"}],
    })
    assert legacy["owner_explicit_count"] == 0


def test_req_147_negative(tmp_path):
    test_req_147_negative_forged_and_untrusted_owner_explicit(tmp_path)
