from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def cli(*args: str):
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=str(ROOT), env=ENV, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=60, check=False)
    return proc, json.loads(proc.stdout)


def write_source(root: Path, name: str, text: str) -> str:
    root.mkdir(parents=True, exist_ok=True)
    p = root / name
    p.write_text(text, encoding="utf-8")
    return hashlib.sha256(p.read_bytes()).hexdigest()


def source(sid, origin, locator, excerpt, digest):
    return {
        "source_id": sid, "origin_key": origin,
        "independence_group": origin, "authority": "official",
        "freshness": "current", "locator": locator, "excerpt": excerpt,
        "digest": digest, "truncated": False,
        "retrieved_at": "2026-12-18T00:00:00Z",
    }


def receipt(tmp_path: Path, name: str, query: str, sources: list[dict]):
    matched = [s for s in sources
               if query.casefold() in str(s.get("excerpt") or "").casefold()]
    payload = {
        "schema_version": 1, "kind": "ChallengeQueryReceipt",
        "query": query,
        "query_sha256": hashlib.sha256(query.encode()).hexdigest(),
        "query_exit": 0, "execution_basis": "LOCAL_SOURCE_SCAN",
        "searched_source_hashes": sorted(
            hashlib.sha256(str(s.get("excerpt") or "").encode()).hexdigest()
            for s in sources),
        "matched_source_ids": [s["source_id"] for s in matched],
        "matched_locators": [s.get("locator") for s in matched],
        "counterexamples": [],
    }
    p = tmp_path / f"{name}.json"
    p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return p, hashlib.sha256(p.read_bytes()).hexdigest()


def base_sources(root: Path):
    a = write_source(root, "a.md", "A value=ALPHA-1\n")
    b = write_source(root, "b.md", "A value=ALPHA-1\n")
    return [
        source("s1", "orig-a", "file:a.md:1", "A value=ALPHA-1", a),
        source("s2", "orig-b", "file:b.md:1", "A value=ALPHA-1", b),
    ]


def semantic():
    return {"status": "ALIGNED", "aligned": True,
            "source_id": "s1", "quote": "A value=ALPHA-1"}


def test_t2_not_triggered_challenge_does_not_block_independent_claim(tmp_path):
    srcroot = tmp_path / "src"
    case = {
        "scope_id": "t2", "sources": base_sources(srcroot),
        "claims": [{
            "claim_id": "c1", "text": "A is ALPHA-1",
            "material": True, "support_refs": ["s1", "s2"],
            "semantic_alignment": semantic(),
        }],
    }
    inp = tmp_path / "case.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    proc, body = cli("evidence-verify", "--input", str(inp),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0, proc.stderr
    claim = body["result"]["claims"][0]
    assert claim["status"] == "VERIFIED"
    assert claim["axes"]["challenge"]["status"] == "NOT_TRIGGERED"
    assert claim["axes"]["challenge"]["required"] is False
    assert claim["axes"]["semantic_alignment"]["status"] == "DECLARED_QUOTE_BOUND"


def test_t3_material_claim_without_semantic_alignment_fails_closed(tmp_path):
    srcroot = tmp_path / "src"
    case = {
        "scope_id": "t3-semantic", "sources": base_sources(srcroot),
        "claims": [{
            "claim_id": "c1", "text": "A is ALPHA-1",
            "material": True, "support_refs": ["s1", "s2"],
        }],
    }
    inp = tmp_path / "case.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    proc, body = cli("evidence-verify", "--input", str(inp),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0
    claim = body["result"]["claims"][0]
    assert claim["status"] == "INSUFFICIENT"
    assert claim["reason"] == "SEMANTIC_ALIGNMENT_NOT_PERFORMED"
    assert claim["axes"]["semantic_alignment"]["status"] == "NOT_PERFORMED"
    assert "SEMANTIC_ALIGNMENT_NOT_PERFORMED" in claim["reasons"]

    # Conflicting aligned=false + status PASS must not pass.
    case["claims"][0]["semantic_alignment"] = {
        "status": "PASS", "aligned": False,
        "source_id": "s1", "quote": "A value=ALPHA-1",
    }
    inp2 = tmp_path / "case-conflict.json"
    inp2.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    _, body2 = cli("evidence-verify", "--input", str(inp2),
                   "--source-root", str(srcroot))
    claim2 = body2["result"]["claims"][0]
    assert claim2["status"] == "INSUFFICIENT"
    assert claim2["reason"] == "SEMANTIC_ALIGNMENT_INVALID"

    # A claim with no content tokens cannot pass quote binding.
    case["claims"][0]["text"] = "一"
    case["claims"][0]["semantic_alignment"] = {
        "status": "PASS", "aligned": True,
        "source_id": "s1", "quote": "A value=ALPHA-1",
    }
    inp3 = tmp_path / "case-empty-tokens.json"
    inp3.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    _, body3 = cli("evidence-verify", "--input", str(inp3),
                   "--source-root", str(srcroot))
    claim3 = body3["result"]["claims"][0]
    assert claim3["status"] == "INSUFFICIENT"
    assert claim3["axes"]["semantic_alignment"]["status"] == "INVALID_OR_UNBOUND"


def test_t3_sentinel_and_shared_queries_are_vacuous_never_resisted(tmp_path):
    srcroot = tmp_path / "src"
    sources = base_sources(srcroot)
    sentinel = "ZXQ-NO-SUCH-COUNTEREXAMPLE-20261218"
    rp, rsha = receipt(tmp_path, "sentinel", sentinel, sources)
    case = {
        "scope_id": "t3", "sources": sources,
        "claims": [{
            "claim_id": "c1", "text": "A is ALPHA-1",
            "material": True, "support_refs": ["s1", "s2"],
            "semantic_alignment": semantic(),
            "challenge": {"query": sentinel, "receipt_path": str(rp),
                          "receipt_sha256": rsha, "trigger": "REQUIRED"},
        }],
    }
    inp = tmp_path / "sentinel-case.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    proc, body = cli("evidence-verify", "--input", str(inp),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0
    claim = body["result"]["claims"][0]
    assert claim["axes"]["challenge"]["status"] == "VACUOUS_CHALLENGE"
    assert claim["axes"]["challenge"]["vacuous_reason"] == "SENTINEL_QUERY"
    assert claim["axes"]["challenge"]["tested_candidates"] == 0
    assert claim["challenge"]["outcome"] != "RESISTED"

    shared_q = "counter A"
    rp2, rsha2 = receipt(tmp_path, "shared", shared_q, sources)
    shared_case = {
        "scope_id": "t3-shared", "sources": sources,
        "claims": [
            {"claim_id": "c1", "text": "A is ALPHA-1", "material": True,
             "support_refs": ["s1", "s2"], "semantic_alignment": semantic(),
             "challenge": {"query": shared_q, "receipt_path": str(rp2),
                           "receipt_sha256": rsha2, "trigger": "REQUIRED"}},
            {"claim_id": "c2", "text": "A is ALPHA-1", "material": True,
             "support_refs": ["s1", "s2"], "semantic_alignment": semantic(),
             "challenge": {"query": "counter  A", "receipt_path": str(rp2),
                           "receipt_sha256": rsha2, "trigger": "REQUIRED"}},
        ],
    }
    inp2 = tmp_path / "shared-case.json"
    inp2.write_text(json.dumps(shared_case, ensure_ascii=False), encoding="utf-8")
    _, body2 = cli("evidence-verify", "--input", str(inp2),
                   "--source-root", str(srcroot))
    for claim in body2["result"]["claims"]:
        assert claim["axes"]["challenge"]["status"] == "VACUOUS_CHALLENGE"
        assert claim["axes"]["challenge"]["vacuous_reason"] == "SHARED_CHALLENGE_QUERY"
        assert claim["challenge"]["outcome"] != "RESISTED"

    challenge_case = {
        "challenge_query": sentinel,
        "prior_conclusion": "A is ALPHA-1",
        "claim_id": "c1",
        "sources": [{"id": "s1", "locator": "file:a.md:1",
                     "excerpt": "A value=ALPHA-1", "digest": sources[0]["digest"]}],
    }
    cp = tmp_path / "challenge.json"
    cp.write_text(json.dumps(challenge_case, ensure_ascii=False), encoding="utf-8")
    proc3, body3 = cli("evidence-challenge", "--input", str(cp),
                       "--source-root", str(srcroot))
    assert proc3.returncode == 0
    assert body3["result"]["challenge_outcome"] == "VACUOUS_CHALLENGE"
    assert body3["result"]["tested_candidates"] == 0

    challenge_case["challenge_query"] = "NO  SUCH COUNTEREXAMPLE"
    cp2 = tmp_path / "challenge-spaces.json"
    cp2.write_text(json.dumps(challenge_case, ensure_ascii=False), encoding="utf-8")
    proc4, body4 = cli("evidence-challenge", "--input", str(cp2),
                       "--source-root", str(srcroot))
    assert proc4.returncode == 0
    assert body4["result"]["challenge_outcome"] == "VACUOUS_CHALLENGE"


def test_t4_real_challenge_requires_tested_candidates_and_drives_revision(tmp_path):
    srcroot = tmp_path / "src"
    sources = base_sources(srcroot)
    q = "counter A"
    rp, rsha = receipt(tmp_path, "real", q, sources)
    case = {
        "scope_id": "t4", "sources": sources,
        "claims": [{
            "claim_id": "c1", "text": "A is ALPHA-1", "material": True,
            "support_refs": ["s1", "s2"], "semantic_alignment": semantic(),
            "challenge_trigger": True,
            "challenge": {"query": q, "receipt_path": str(rp),
                          "receipt_sha256": rsha},
        }],
    }
    inp = tmp_path / "case.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    proc, body = cli("evidence-verify", "--input", str(inp),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0
    claim = body["result"]["claims"][0]
    assert claim["axes"]["challenge"]["status"] == "RESISTED"
    assert claim["axes"]["challenge"]["tested_candidates"] == 2

    # Real counterexample found by an actual local challenge command.
    c = write_source(srcroot, "c.md", "A value=ALPHA-1\ncounter A value=BETA-2\n")
    challenge_case = {
        "challenge_query": "counter A",
        "prior_conclusion": "A is ALPHA-1",
        "claim_id": "c1",
        "sources": [
            {"id": "s1", "locator": "file:a.md:1",
             "excerpt": "A value=ALPHA-1", "digest": sources[0]["digest"]},
            {"id": "s3", "locator": "file:c.md:2",
             "excerpt": "counter A value=BETA-2", "digest": c},
        ],
    }
    cp = tmp_path / "challenge.json"
    cp.write_text(json.dumps(challenge_case, ensure_ascii=False), encoding="utf-8")
    proc2, body2 = cli("evidence-challenge", "--input", str(cp),
                       "--source-root", str(srcroot))
    assert proc2.returncode == 0
    result = body2["result"]
    assert result["challenge_outcome"] == "COUNTEREXAMPLE_FOUND"
    assert result["tested_candidates"] == 2
    assert result["revised_conclusion"]
    assert "counter A" in result["revised_conclusion"] or "BETA-2" in result["revised_conclusion"]


def test_t5_source_cardinality_splits_records_locators_files_and_origins(tmp_path):
    srcroot = tmp_path / "src"
    digests = {}
    locators = []
    for fi, count in enumerate((7, 7, 6), start=1):
        name = f"f{fi}.md"
        lines = [f"REC-{fi}-{li} value=V-{fi}-{li}" for li in range(1, count + 1)]
        digests[name] = write_source(srcroot, name, "\n".join(lines) + "\n")
        for li, line in enumerate(lines, start=1):
            locators.append((name, li, line))
    sources = [
        source(f"s{i:02d}", "org-1", f"file:{name}:{line}", text,
               digests[name])
        for i, (name, line, text) in enumerate(locators, start=1)
    ]
    case = {"scope_id": "t5", "sources": sources, "claims": []}
    inp = tmp_path / "case.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    proc, body = cli("evidence-verify", "--input", str(inp),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0
    d = body["result"]["source_denominator"]
    assert d["source_records"] == 20
    assert d["source_file_count"] == 3
    assert d["locator_count"] == 20
    assert d["independent_origin_count"] == 1
    assert d["same_origin_collapsed_record_count"] == 19
    assert d["merged_duplicate_count"] == 19
    assert "not duplicate-content count" in d["cardinality_note"]
    assert d["origins"][0]["record_count"] == 20
    assert d["origins"][0]["same_origin_collapsed_records"] == 19


def test_r2p8_fake_independence_same_origin_or_same_file_collapsed(tmp_path):
    srcroot = tmp_path / "src"
    a_digest = write_source(srcroot, "a.md", "X value=ALPHA-1\n")
    b_digest = write_source(srcroot, "b.md", "X value=ALPHA-1\n")
    s1 = source("s1", "orig-a", "file:a.md:1", "X value=ALPHA-1", a_digest)
    claimed = source("s2", "orig-a", "file:b.md:1", "X value=ALPHA-1",
                     b_digest)
    # Caller tries to fake independence by asserting a different group while
    # keeping the same origin_key.
    claimed["independence_group"] = "claimed-orig-b"
    same_file = source("s3", "orig-b", "file:a.md:1",
                       "X value=ALPHA-1", a_digest)
    for name, sources, refs in (
        ("same-origin", [s1, claimed], ["s1", "s2"]),
        ("same-file", [s1, same_file], ["s1", "s3"]),
    ):
        case = {
            "scope_id": f"r2p8-{name}", "sources": sources,
            "claims": [{
                "claim_id": "c1", "text": "X is ALPHA-1",
                "material": True, "support_refs": refs,
                "semantic_alignment": semantic(),
            }],
        }
        inp = tmp_path / f"{name}.json"
        inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
        proc, body = cli("evidence-verify", "--input", str(inp),
                         "--source-root", str(srcroot))
        assert proc.returncode == 0, proc.stderr
        claim = body["result"]["claims"][0]
        assert claim["status"] != "VERIFIED"
        assert claim["status"] == "INSUFFICIENT"
        assert claim["reason"] == "SAME_ORIGIN_DUPLICATE"
        assert claim["independent_support_count"] == 1


def test_r2p8_triggered_challenge_not_run_or_failed_is_unverified(tmp_path):
    srcroot = tmp_path / "src"
    sources = base_sources(srcroot)
    no_run = {
        "scope_id": "r2p8-no-run", "sources": sources,
        "claims": [{
            "claim_id": "c1", "text": "A is ALPHA-1", "material": True,
            "support_refs": ["s1", "s2"], "semantic_alignment": semantic(),
            "challenge_trigger": True,
        }],
    }
    p = tmp_path / "no-run.json"
    p.write_text(json.dumps(no_run, ensure_ascii=False), encoding="utf-8")
    proc, body = cli("evidence-verify", "--input", str(p),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0
    claim = body["result"]["claims"][0]
    assert claim["status"] == "UNVERIFIED"
    assert claim["reason"] == "CHALLENGE_NOT_RUN"
    assert claim["axes"]["challenge"]["required"] is True
    assert claim["axes"]["challenge"]["ran"] is False

    rp, rsha = receipt(tmp_path, "r2p8-failed", "counter A", sources)
    failed = {
        "scope_id": "r2p8-failed", "sources": sources,
        "claims": [{
            "claim_id": "c1", "text": "A is ALPHA-1", "material": True,
            "support_refs": ["s1", "s2"], "semantic_alignment": semantic(),
            "challenge": {
                "required": True, "query": "counter A",
                "receipt_path": str(rp), "receipt_sha256": rsha,
                "outcome": "FAILED",
            },
        }],
    }
    p2 = tmp_path / "failed.json"
    p2.write_text(json.dumps(failed, ensure_ascii=False), encoding="utf-8")
    _, body2 = cli("evidence-verify", "--input", str(p2),
                   "--source-root", str(srcroot))
    claim2 = body2["result"]["claims"][0]
    assert claim2["status"] == "UNVERIFIED"
    assert claim2["reason"] == "CHALLENGE_FAILED"
    assert claim2["axes"]["challenge"]["status"] == "FAILED"


def test_r2p8_material_verified_positive_requires_all_axes(tmp_path):
    srcroot = tmp_path / "src"
    sources = base_sources(srcroot)
    rp, rsha = receipt(tmp_path, "r2p8-positive", "counter A", sources)
    case = {
        "scope_id": "r2p8-positive", "sources": sources,
        "claims": [{
            "claim_id": "c1", "text": "A is ALPHA-1", "material": True,
            "support_refs": ["s1", "s2"], "semantic_alignment": semantic(),
            "challenge": {
                "required": True, "query": "counter A",
                "receipt_path": str(rp), "receipt_sha256": rsha,
            },
        }],
    }
    p = tmp_path / "positive.json"
    p.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    proc, body = cli("evidence-verify", "--input", str(p),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0
    claim = body["result"]["claims"][0]
    assert claim["status"] == "VERIFIED"
    assert claim["independent_support_count"] == 2
    assert claim["axes"]["provenance"]["status"] == (
        "VERIFIED_FILE_SHA256_AND_LOCATOR")
    assert claim["axes"]["independence"]["status"] == "TWO_OR_MORE_ORIGINS"
    assert claim["axes"]["semantic_alignment"]["status"] == (
        "DECLARED_QUOTE_BOUND")
    assert claim["axes"]["semantic_alignment"][
        "not_deterministic_entailment"] is True
    assert claim["axes"]["challenge"]["status"] == "RESISTED"
    assert claim["axes"]["challenge"]["ran"] is True
    assert claim["axes"]["challenge"]["tested_candidates"] == 2
