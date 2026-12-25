"""AC-AES-293 negative: missing/tampered quote, raw hash, duplicate source, import PA."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CKRS = ROOT.parent / "AES-CKRS"
if str(CKRS / "plugin-dist/ckrs/scripts") not in sys.path:
    sys.path.insert(0, str(CKRS / "plugin-dist/ckrs/scripts"))

from ckrs_runtime import knowledge_v1 as kv


def test_req_152_negative_fail_closed_cases(tmp_path):
    raw = tmp_path / "raw.txt"
    quote = "Owner MUST preserve exact intent."
    raw.write_text(quote + "\n", encoding="utf-8", newline="\n")
    sha = hashlib.sha256(raw.read_bytes()).hexdigest()
    base = {
        "anchors": [{"anchor_id": "O-1", "verbatim_text": quote,
                     "text_sha256": hashlib.sha256(quote.encode()).hexdigest(),
                     "evidence": [{"path": "raw.txt", "sha256": sha}]}],
        "atoms": [{"atom_id": "A1", "anchor_id": "O-1", "quote": quote,
                   "quote_sha256": hashlib.sha256(quote.encode()).hexdigest()}],
    }
    bad_quote = {**base, "atoms": [{**base["atoms"][0], "quote": "missing quote"}]}
    assert kv.validate_intent_ledger(bad_quote, raw_root=tmp_path)["ok"] is False
    bad_hash = {**base, "anchors": [{**base["anchors"][0],
                                     "evidence": [{"path": "raw.txt", "sha256": "0" * 64}]}]}
    assert kv.validate_intent_ledger(bad_hash, raw_root=tmp_path)["ok"] is False
    missing_raw = {**base, "anchors": [{**base["anchors"][0],
                                        "evidence": [{"path": "missing.txt", "sha256": sha}]}]}
    assert kv.validate_intent_ledger(missing_raw, raw_root=tmp_path)["ok"] is False
    claimed = {**base, "semantic_pass": True}
    rec = kv.validate_intent_ledger(claimed, raw_root=tmp_path)
    assert rec["ok"] is False and rec["semantic_pass"] is False
    # Claiming semantic_pass without an independent excerpt is rejected.
    rev = {**base, "semantic_review": {"status": "OK", "semantic_pass": True,
                                      "excerpt": "not in raw", "independent": True,
                                      "reviewer_id": "r", "basis": "b"}}
    rec2 = kv.validate_intent_ledger(rev, raw_root=tmp_path)
    assert rec2["ok"] is False
    src = (CKRS / "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py").read_text(encoding="utf-8")
    assert "import pa_ases" not in src


def test_req_152_negative(tmp_path):
    test_req_152_negative_fail_closed_cases(tmp_path)
