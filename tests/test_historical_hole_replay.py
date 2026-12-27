import copy

import pytest

from aes.r21 import replay as R


REQUIRED_CATEGORIES = {
    "FALSE_COMPLETION", "FORGED_DIGEST", "FORGED_QUOTE", "MISSING_FINDING",
    "SEVERITY_ALLOWLIST", "UNKNOWN_DEPENDENCY", "CRLF_BOM", "CACHE_TAMPER",
    "DOCS_ONLY_CHORE",
}


def test_wp_wp_01e1(tmp_path):
    corpus = R.FROZEN_CORPUS
    assert R.verify_frozen_corpus(corpus) == []
    cases = corpus["cases"]
    assert 20 <= len(cases) <= 50
    cats = {c["category"] for c in cases}
    assert REQUIRED_CATEGORIES.issubset(cats)
    # every case has immutable source hash + expected verdict
    for c in cases:
        assert isinstance(c["source_hash"], str) and len(c["source_hash"]) == 64
        assert c["expected_verdict"] in ("ACCEPT", "FAIL", "REJECT", "HOLD", "BLOCKING", "PROPOSED")
        assert c["input"]
        assert R.evaluate_replay_case(c)[0] == c["expected_verdict"], c["id"]
    # fail-expected cases are included (not only successes)
    failing = [c for c in cases if c["expected_verdict"] != "ACCEPT"]
    assert len(failing) >= 20
    assert {c["expected_verdict"] for c in failing} >= {"FAIL", "REJECT", "HOLD", "BLOCKING"}
    # pass^k and false-completion defined BEFORE shadow / before replay
    assert "pass_pow_k" in corpus["metric_definitions"]
    assert "false_completion" in corpus["metric_definitions"]
    assert corpus["frozen"] is True
    rec = R.replay_corpus(corpus)
    assert rec["ok"] is True
    assert rec["replay_cases_frozen"] == len(cases)
    assert rec["replay_recall_by_severity"]["high"] == 1.0
    assert all(v == 1.0 for v in rec["replay_recall_by_severity"].values())
    assert rec["high_severity_recall"] == 1.0
    assert rec["replay_false_accept"] == 0.0
    assert rec["false_accepts"] == []
    assert rec["pass_pow_k"] == 1.0
    assert rec["false_completion"] == 0.0
    assert rec["misses"] == []
    # frozen file round-trip and tamper rejection
    path = tmp_path / "corpus.json"
    R.write_frozen_corpus(path, corpus)
    loaded = R.load_frozen_corpus(path)
    assert loaded["corpus_digest"] == corpus["corpus_digest"]
    tampered = copy.deepcopy(corpus)
    tampered["cases"][0]["expected_verdict"] = "ACCEPT"
    errs = R.verify_frozen_corpus(tampered)
    assert any("CASE_SOURCE_HASH_MISMATCH" in e or "CORPUS_DIGEST_MISMATCH" in e for e in errs)
    # no cherry-picking: a broken oracle publishes misses and false accepts
    bad = R.replay_corpus(corpus, oracle=lambda c: "ACCEPT")
    assert bad["ok"] is False
    assert bad["replay_false_accept"] > 0
    assert bad["high_severity_recall"] < 1.0
    assert len(bad["misses"]) > 0
    assert bad["false_completion"] == bad["replay_false_accept"]


def test_ac_aes_396(tmp_path):
    corpus = R.FROZEN_CORPUS
    rec = R.replay_corpus(corpus)
    # 100% high-severity recall and 0 false accept on frozen corpus
    assert rec["ok"] is True
    assert rec["high_severity_recall"] == 1.0
    assert rec["replay_false_accept"] == 0.0
    assert rec["false_accepts"] == []
    # each case immutable source hash + expected verdict
    for c in corpus["cases"]:
        assert len(c["source_hash"]) == 64
        assert "expected_verdict" in c and "expected_code" in c
    assert corpus["frozen"] is True and R.verify_frozen_corpus(corpus) == []
    # pass^k and false-completion fields defined before shadow
    defs = corpus["metric_definitions"]
    assert defs["pass_pow_k"].startswith("fraction of frozen cases")
    assert "false accepts" in defs["false_completion"]
    assert rec["pass_pow_k"] == 1.0
    assert rec["false_completion"] == 0.0
    assert "misses" in rec and rec["misses"] == []
    # replay includes tests that should still FAIL
    assert any(c["expected_verdict"] == "FAIL" for c in corpus["cases"])
    # frozen corpus on disk is immutable + immutable source hash check
    path = tmp_path / "frozen.json"
    R.write_frozen_corpus(path, corpus)
    assert R.load_frozen_corpus(path)["corpus_digest"] == corpus["corpus_digest"]
    tampered = copy.deepcopy(corpus)
    tampered["cases"][1]["source_hash"] = "0" * 64
    assert R.verify_frozen_corpus(tampered) != []
