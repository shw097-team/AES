"""AC-AES-292 positive: CKRS consumes PA ledger JSON against raw bytes."""
from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CKRS = ROOT.parent / "AES-CKRS"
if str(CKRS / "plugin-dist/ckrs/scripts") not in sys.path:
    sys.path.insert(0, str(CKRS / "plugin-dist/ckrs/scripts"))

from ckrs_runtime import knowledge_v1 as kv


def _fixture(tmp_path):
    raw = tmp_path / "raw.txt"
    raw_text = "Owner MUST preserve exact intent.\nSecond line.\n"
    raw.write_text(raw_text, encoding="utf-8", newline="\n")
    sha = hashlib.sha256(raw.read_bytes()).hexdigest()
    quote = "Owner MUST preserve exact intent."
    ledger = {
        "schema_version": 1,
        "kind": "AES_V1_OIRP_LEDGER",
        "anchors": [{
            "anchor_id": "O-1", "verbatim_text": quote,
            "text_sha256": hashlib.sha256(quote.encode()).hexdigest(),
            "evidence": [{"path": "raw.txt", "sha256": sha}],
        }],
        "atoms": [{
            "atom_id": "A1", "anchor_id": "O-1", "quote": quote,
            "quote_sha256": hashlib.sha256(quote.encode()).hexdigest(),
        }],
        "projections": [{
            "projection_id": "P1", "text": quote,
            "source_atom_ids": ["A1"], "disposition": "PRESERVED",
        }],
    }
    return ledger


def test_req_152_positive_raw_verified_receipt_and_semantic_boundary(tmp_path):
    ledger = _fixture(tmp_path)
    rec = kv.validate_intent_ledger(ledger, raw_root=tmp_path)
    assert rec["ok"] is True, rec
    assert rec["verified_anchor_count"] >= 1
    assert rec["verified_atom_count"] >= 1
    assert rec["semantic_pass"] is False and rec["semantic_truth"] is False
    assert rec["semantic_review"]["status"] in ("NOT_PERFORMED", "INSUFFICIENT")
    assert rec["claim_ceiling"] == "TEST_ENV_ONLY"
    raw_span = {"source_id": "raw.txt",
        "sha256": hashlib.sha256(
            "Owner MUST preserve exact intent.".encode()).hexdigest(),
        "raw_sha256": hashlib.sha256(
            (tmp_path / "raw.txt").read_bytes()).hexdigest(),
        "quote": "Owner MUST preserve exact intent.",
        "quote_sha256": hashlib.sha256(
            "Owner MUST preserve exact intent.".encode()).hexdigest(),
        "locator": "vol-01:1-1", "start_line": 1, "end_line": 1}
    span_rec = kv.verify_evidence_span((tmp_path / "raw.txt").read_bytes(), raw_span)
    assert span_rec["ok"] is True
    assert span_rec["semantic_pass"] is False


def test_req_152_positive_no_pa_import_and_make_receipt_semantic_false():
    src = (CKRS / "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py").read_text(encoding="utf-8")
    assert "import pa_ases" not in src and "from pa_ases" not in src
    rec = kv.make_receipt("op", "ALLOW", claim_ceiling="TEST_ENV_ONLY",
                          semantic_pass=True, ok=True)
    assert rec["semantic_pass"] is False


def test_req_152_positive(tmp_path):
    test_req_152_positive_raw_verified_receipt_and_semantic_boundary(tmp_path)
