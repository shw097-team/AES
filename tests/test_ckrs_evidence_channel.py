"""WP-04C CKRS evidence bridge, U1 single-channel decision and body dedupe."""
import hashlib
import json
from pathlib import Path

import pytest

from aes.r21 import evaluation as ev
from aes.r21.common import R21Error, sha256_bytes, sha256_file, verify_seal, write_json

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
CKRS_ROOT = WORKSPACE / "AES-CKRS"

QUOTE = "OWNER MUST preserve exact quote 42"
RAW_TEXT = "line 1 alpha\n" + QUOTE + "\nline 3 beta\n"


def _sealed_manifest_digest():
    """Digest of all existing r14-r20 sealed evidence/AMBP trees (read-only)."""
    entries = []
    roots = []
    for base in (ROOT / "evidence", ROOT / "AMBP"):
        for n in range(14, 21):
            for cand in (base / f"r{n}",):
                if cand.is_dir():
                    roots.append(cand)
    for root in sorted(set(roots)):
        for path in sorted(root.rglob("*")):
            if path.is_file():
                entries.append((str(path.relative_to(WORKSPACE)).replace("\\", "/"),
                                sha256_file(path)))
    return hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest(), len(entries)


def _write_sample_ledger(tmp_path):
    raw_root = tmp_path / "raw-root"
    raw_root.mkdir(parents=True, exist_ok=True)
    raw_path = raw_root / "vol-01.txt"
    raw_path.write_text(RAW_TEXT, encoding="utf-8")
    raw_sha = sha256_bytes(raw_path.read_bytes())
    quote_sha = sha256_bytes(QUOTE.encode("utf-8"))
    ledger = {
        "schema_version": 1,
        "kind": "IntentFidelityLedger",
        "ledger_id": "L-R21-AC407",
        "anchors": [{
            "anchor_id": "A1",
            "source_kind": "VERIFIED_OWNER_TURN",
            "authority": "OWNER_EXPLICIT",
            "verbatim_text": QUOTE,
            "text_sha256": quote_sha,
            "locator": "turn:1",
            "evidence": {
                "path": "vol-01.txt", "sha256": raw_sha,
                "locator": "vol-01:1-3", "session_id": "s1", "turn_index": 1,
            },
        }],
        "atoms": [{
            "atom_id": "AT1", "anchor_id": "A1",
            "quote": "MUST preserve exact quote 42",
            "obligation_type": "CONSTRAINT", "modality": "MUST",
            "priority": "owner_p0", "authority": "OWNER_EXPLICIT",
            "status": "ACTIVE",
        }],
        "projections": [{
            "projection_id": "P1", "downstream_kind": "AMBP_REQUIREMENT",
            "downstream_id": "REQ-X", "source_atom_ids": ["AT1"],
            "disposition": "PRESERVED", "text": "MUST preserve exact quote 42",
        }],
        "evidence_spans": [{
            "span_id": "ES1", "atom_id": "AT1", "projection_id": "P1",
            "source_path": "vol-01.txt", "locator": "vol-01:2-2",
            "start_line": 2, "end_line": 2,
            "quote": QUOTE, "sha256": quote_sha, "raw_sha256": raw_sha,
        }],
        "semantic_review": {
            "status": "OK", "reviewer_id": "independent-reviewer-01",
            "basis": "Independent review compared atom/projection quote to raw line 2",
            "excerpt": QUOTE,
        },
    }
    ledger_path = tmp_path / "ledger.json"
    write_json(ledger_path, ledger)
    return raw_root, raw_path, ledger_path, quote_sha


def test_wp_wp_04c(tmp_path, monkeypatch):
    before_digest, before_count = _sealed_manifest_digest()
    monkeypatch.delenv(ev.CKRS_ROOT_ENV, raising=False)
    assert CKRS_ROOT.is_dir(), "CKRS root must be present for the bridge test"
    channel = ev.decide_u1_channel(CKRS_ROOT)
    assert channel["channel"] == "CKRS_U1"
    assert channel["owner"] == "CKRS_U1"
    assert channel["status"] == "CONFIGURED"

    # Actual CKRS validate-ledger + evidence-span consumption through the AES bridge
    raw_root, raw_path, ledger_path, quote_sha = _write_sample_ledger(tmp_path)
    receipt = ev.validate_ledger_via_ckrs(
        ledger_path, raw_root=raw_root, ckrs_root=CKRS_ROOT)
    assert receipt["kind"] == "AES_R21_CKRS_BRIDGE_RECEIPT"
    assert receipt["ok"] is True, receipt
    assert receipt["exit_code"] == 0
    assert receipt["decision"] == "ALLOW"
    assert receipt["semantic_pass"] is False
    assert receipt["host_authenticity_verified"] is False
    assert receipt["channel_status"] == "CONFIGURED"
    assert receipt["untrusted_content"] is True
    assert receipt["runtime_module_version"]
    verify_seal(receipt)

    span = ev.evidence_span_via_ckrs(
        raw_path, QUOTE, sha256=quote_sha, ckrs_root=CKRS_ROOT)
    assert span["ok"] is True, span
    assert span["exit_code"] == 0

    # tampered ledger fails through the same bridge
    bad_ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    bad_ledger["evidence_spans"][0]["quote"] = "not in raw source"
    bad_path = tmp_path / "tampered-ledger.json"
    write_json(bad_path, bad_ledger)
    bad = ev.validate_ledger_via_ckrs(bad_path, raw_root=raw_root, ckrs_root=CKRS_ROOT)
    assert bad["ok"] is False
    assert bad["semantic_pass"] is False

    # unconfigured U1 is NOT_CONFIGURED/PARTIAL and never fabricates NO_MATCH
    missing = ev.decide_u1_channel(tmp_path / "no-such-ckrs")
    assert missing["status"] == "NOT_CONFIGURED"
    assert missing["partial"] is True
    assert missing["fabricated_no_match"] is False
    unconf_bridge = ev.validate_ledger_via_ckrs(
        ledger_path, raw_root=raw_root, ckrs_root=tmp_path / "no-such-ckrs")
    assert unconf_bridge["ok"] is False
    assert unconf_bridge["channel_status"] == "NOT_CONFIGURED"
    assert unconf_bridge["fabricated_no_match"] is False

    # New duplicate evidence body is stored once and dropped while refs resolve.
    store = ev.EvidenceStore(tmp_path / "store")
    body = ("NEW-EVIDENCE-" * 40).encode("utf-8")
    rec1 = store.store_new(body, ref_id="new-1", operator_fed=False)
    rec2 = store.store_new(body, ref_id="new-2", operator_fed=True)
    assert rec1["dropped_duplicate"] is False
    assert rec2["dropped_duplicate"] is True
    assert rec2["stored_bytes"] == 0
    assert store.resolve("new-1")["resolved"] is True
    assert store.resolve("new-2")["resolved"] is True
    new_files = list((tmp_path / "store" / "new").glob("*.bin"))
    assert len(new_files) == 1
    # Report embeds only a short excerpt, never the full body
    excerpt = store.embed_excerpt("new-1", max_chars=40)
    assert len(excerpt["excerpt"]) == 40
    assert excerpt["truncated"] is True
    assert excerpt["full_body_embedded"] is False
    assert body.decode() not in json.dumps(excerpt)

    metrics = store.metrics()
    assert metrics["evidence_duplication_ratio"] == 0.0
    assert metrics["operator_fed_ratio"] is not None
    assert 0.0 <= metrics["operator_fed_ratio"] <= 1.0
    assert metrics["refs_unresolved"] == 0
    report = store.channel_report(ckrs_root=CKRS_ROOT)
    assert report["channel"]["status"] == "CONFIGURED"
    assert report["metrics"]["refs_unresolved"] == 0
    assert report["untrusted_retrieved_content"] is True
    verify_seal(report)

    # Historical/pinned bodies are never deleted or deduplicated.
    hist_body = ("HISTORICAL-R14-R20-BODY-" * 20).encode("utf-8")
    h1 = store.store_new(hist_body, ref_id="hist-1", historical=True, pinned=True,
                         operator_fed=False)
    h2 = store.store_new(hist_body, ref_id="hist-2", historical=True, pinned=True,
                         operator_fed=False)
    assert h1["dropped_duplicate"] is False and h2["dropped_duplicate"] is False
    hist_path = tmp_path / "store" / h1["path"]
    assert hist_path.is_file() and hist_path.read_bytes() == hist_body
    assert store.records["hist-2"]["path"] == h1["path"]
    # Both historical refs resolve to intact bytes.
    assert store.resolve("hist-1")["resolved"] is True
    assert store.resolve("hist-2")["resolved"] is True

    # Tampering a body causes refs_unresolved to be measured, not hidden.
    (tmp_path / "store" / "new" / f"{sha256_bytes(body)}.bin").unlink()
    broken = store.metrics()
    assert broken["refs_unresolved"] == 2

    # Sealed r14-r20 trees remain byte-identical after the whole operation.
    after_digest, after_count = _sealed_manifest_digest()
    assert before_count == after_count
    assert after_digest == before_digest
    write_json(tmp_path / "channel-report.json", report)


def test_ac_aes_407(tmp_path):
    # sample intent ledger passes CKRS validate-ledger through AES entry
    raw_root, raw_path, ledger_path, _quote_sha = _write_sample_ledger(tmp_path)
    before_digest, _ = _sealed_manifest_digest()
    receipt = ev.validate_ledger_via_ckrs(
        ledger_path, raw_root=raw_root, ckrs_root=CKRS_ROOT)
    assert receipt["ok"] is True
    assert receipt["decision"] == "ALLOW"
    assert receipt["claim_ceiling"] == "TEST_ENV_ONLY"
    assert receipt["untrusted_content"] is True

    # duplicate body bytes drop only for new, non-historical, non-pinned evidence
    # while refs resolve
    store = ev.EvidenceStore(tmp_path / "store")
    body = b"new-copy-body-" * 50
    a = store.store_new(body, ref_id="new-a", operator_fed=False)
    b = store.store_new(body, ref_id="new-b", operator_fed=False)
    assert a["dropped_duplicate"] is False and b["dropped_duplicate"] is True
    assert store.resolve("new-a")["resolved"] and store.resolve("new-b")["resolved"]
    # historical copy is preserved even with identical bytes
    h = store.store_new(body, ref_id="hist-a", historical=True, pinned=True)
    assert h["dropped_duplicate"] is False
    assert (tmp_path / "store" / h["path"]).read_bytes() == body
    assert store.records["new-a"]["path"] != h["path"]

    # channel status + operator-fed ratio shown, refs_unresolved measured
    report = store.channel_report(ckrs_root=CKRS_ROOT)
    assert report["channel"]["status"] == "CONFIGURED"
    assert report["metrics"]["operator_fed_ratio"] is not None
    assert report["metrics"]["refs_unresolved"] == 0
    assert report["metrics"]["evidence_duplication_ratio"] is not None

    # r14-r20 sealed tree hashes unchanged
    after_digest, _ = _sealed_manifest_digest()
    assert after_digest == before_digest

    # receipt tamper fails
    tampered = dict(report)
    tampered["metrics"] = {"refs_unresolved": 0}
    with pytest.raises(R21Error):
        verify_seal(tampered)
