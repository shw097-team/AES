from __future__ import annotations

import json
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
SCHEMAS = ROOT / "schemas"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def cli(*args: str):
    proc = subprocess.run([sys.executable, str(CLI), *args], cwd=str(ROOT),
                          env=ENV, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60,
                          check=False)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def write_case(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def source(sid, origin, locator, excerpt, digest, **kw):
    base = {
        "source_id": sid, "origin_key": origin, "independence_group": origin,
        "authority": "official", "freshness": "current",
        "locator": locator, "excerpt": excerpt, "digest": digest,
        "truncated": False, "retrieved_at": "2026-12-15T00:00:00Z",
    }
    base.update(kw)
    return base


def write_source(root: Path, name: str, text: str) -> str:
    root.mkdir(parents=True, exist_ok=True)
    p = root / name
    p.write_text(text, encoding="utf-8")
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_challenge_receipt(tmp_path: Path, name: str, query: str, sources: list[dict]):
    import hashlib
    matched = [s for s in sources
               if query.casefold() in str(s.get("excerpt") or "").casefold()]
    payload = {
        "schema_version": 1, "kind": "ChallengeQueryReceipt",
        "query": query, "query_sha256": hashlib.sha256(query.encode()).hexdigest(),
        "executed_at": "2026-12-15T00:00:00Z", "query_exit": 0,
        "execution_basis": "LOCAL_SOURCE_SCAN",
        "searched_source_hashes": sorted(
            hashlib.sha256(str(s.get("excerpt") or "").encode()).hexdigest()
            for s in sources),
        "matched_source_ids": [s["source_id"] for s in matched],
        "matched_locators": [s.get("locator") for s in matched],
        "counterexamples": [{"source_id": s["source_id"],
                             "locator": s.get("locator"),
                             "excerpt": s.get("excerpt")} for s in matched],
    }
    p = tmp_path / f"{name}.json"
    p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return p, hashlib.sha256(p.read_bytes()).hexdigest()


def coverage_all_hit(root: Path | None = None, query: str = "ALPHA-1"):
    if root is not None:
        ledger_text = json.dumps({
            "kind": "QueryLedger", "query": query,
            "coverage": [
                {"family": "knowledge", "outcome": "HIT"},
                {"family": "memory", "outcome": "HIT"},
                {"family": "web", "outcome": "HIT"},
            ],
        }) + "\n"
        fixtures = {
            "coverage-source.md": f"KNOB value={query}\n",
            "memory-note.md": f"MEMORY {query} current\n",
            "web-snapshot.html": "<html>\n" + f"WEB {query} snapshot\n" + "</html>\n",
            "coverage-k.json": ledger_text,
            "coverage-m.json": ledger_text,
            "coverage-w.json": ledger_text,
        }
        for name, text in fixtures.items():
            (root / name).write_text(text, encoding="utf-8")
        return [
            {"family": "knowledge", "attempted": True, "outcome": "HIT",
             "count": 1, "query": query,
             "locators": ["file:coverage-source.md:1"],
             "raw_ref": "file:coverage-k.json"},
            {"family": "memory", "attempted": True, "outcome": "HIT",
             "count": 1, "query": query, "locators": ["file:memory-note.md:1"],
             "raw_ref": "file:coverage-m.json"},
            {"family": "web", "attempted": True, "outcome": "HIT",
             "count": 1, "query": query, "locators": ["file:web-snapshot.html:2"],
             "raw_ref": "file:coverage-w.json"},
        ]
    return [
        {"family": "knowledge", "attempted": True, "outcome": "HIT", "count": 2,
         "locators": ["file:a#1"]},
        {"family": "memory", "attempted": True, "outcome": "HIT", "count": 1,
         "locators": ["mem://1"]},
        {"family": "web", "attempted": True, "outcome": "HIT", "count": 1,
         "locators": ["web://1"]},
    ]


def test_evidence_positive_mirror_collapse_two_origins_and_schemas(tmp_path):
    srcroot = tmp_path / "sources"
    a_digest = write_source(srcroot, "a.md", "A value=ALPHA-1\n")
    mirror_digest = write_source(srcroot, "mirror-a.md", "A value=ALPHA-1\n")
    b_digest = write_source(srcroot, "b.md", "A value=ALPHA-1\n")
    old_digest = write_source(srcroot, "old.md", "A value=OLD-0\n")
    case = {
        "scope_id": "c07-positive",
        "query": "ALPHA-1",
        "sources": [
            source("s1", "orig-a", "file:a.md:1", "A value=ALPHA-1", a_digest),
            source("s2", "orig-a", "file:mirror-a.md:1", "A value=ALPHA-1",
                   mirror_digest,
                   mirror_of="s1"),
            source("s3", "orig-b", "file:b.md:1", "A value=ALPHA-1", b_digest),
            source("s4", "orig-old", "file:old.md:1", "A value=OLD-0", old_digest,
                   freshness="stale", authority="secondary"),
        ],
        "claims": [{
            "claim_id": "c1", "text": "A is ALPHA-1", "material": True,
            "support_refs": ["s1", "s2", "s3"], "contrary_refs": ["s4"],
            "contrary_disposition": "RESOLVED_SUPERSEDED",
            "semantic_alignment": {
                "status": "ALIGNED", "aligned": True,
                "source_id": "s1", "quote": "A value=ALPHA-1",
            },
            "challenge": {"ran": True, "outcome": "RESISTED",
                          "query": "counter A"},
        }],
        "coverage": coverage_all_hit(srcroot),
        "findings": [{"id": "f1", "locator": "file:a#1"}],
    }
    rp, rsha = write_challenge_receipt(
        tmp_path, "positive-query-receipt", "counter A", case["sources"])
    case["claims"][0]["challenge"].update(
        {"receipt_path": str(rp), "receipt_sha256": rsha})
    inp = write_case(tmp_path / "case.json", case)
    out = tmp_path / "out"
    proc, body = cli("evidence-verify", "--input", str(inp), "--out", str(out),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0 and body["ok"] is True
    assert body["kind"] == "EvidenceVerifyReceipt"
    assert "result" not in body
    res = json.loads((out / "evidence-result.json").read_text(encoding="utf-8"))
    assert res["research_status"] == "COMPLETE"
    denom = res["source_denominator"]
    assert denom["source_records"] == 4
    assert denom["independent_origin_count"] == 3
    assert denom["merged_duplicate_count"] == 1
    claim = res["claims"][0]
    assert claim["status"] == "VERIFIED"
    assert claim["axes"]["provenance"]["basis"] == "PROVENANCE_ONLY_NOT_SEMANTIC_ALIGNMENT"
    assert claim["axes"]["semantic_alignment"]["status"] == "DECLARED_QUOTE_BOUND"
    assert claim["axes"]["challenge"]["status"] == "RESISTED"
    assert claim["axes"]["challenge"]["tested_candidates"] > 0
    assert claim["independent_support_count"] == 2
    assert claim["duplicate_support_records"] == 1
    assert claim["selected_value"] == "ALPHA-1"
    assert claim["support_refs"][0]["locator"] == "file:a.md:1"
    snapshots = {s["source_id"]: s for s in res["snapshot_ledger"]["snapshots"]}
    assert snapshots["s1"]["provenance_basis"] == "REAL_FILE_SHA256_AND_LINE"
    assert snapshots["s1"]["provenance_complete"] is True
    xr = res["cross_reference_ledger"][0]
    assert xr["agreement"]["independent_support_count"] == 2
    assert xr["disagreement"]["unresolved_contrary"] is False
    assert xr["overlap"]["mirror_collapsed"] == 1
    assert xr["evidence_refs"] and all(x["locator"] for x in xr["evidence_refs"])
    receipt = res["tri_source_coverage_receipt"]
    assert receipt["kind"] == "TriSourceCoverageReceipt"
    assert receipt["all_required_families_hit"] is True
    assert all(receipt["families"][f]["outcome"] == "HIT"
               for f in ("knowledge", "memory", "web"))
    for ledger in ("query_ledger", "snapshot_ledger", "disposition_ledger"):
        assert ledger in res
    assert res["legal_results_preserved"]
    jsonschema.validate(
        res, json.loads((SCHEMAS / "evidence.schema.json").read_text(encoding="utf-8")))
    jsonschema.validate(
        claim, json.loads((SCHEMAS / "claim.schema.json").read_text(encoding="utf-8")))
    jsonschema.validate(
        xr, json.loads((SCHEMAS / "cross-reference-ledger.schema.json").read_text(encoding="utf-8")))
    jsonschema.validate(
        receipt, json.loads((SCHEMAS / "tri-source-coverage-receipt.schema.json").read_text(encoding="utf-8")))
    assert (out / "evidence-result.json").is_file()


def test_evidence_negatives_never_verify_empty_same_origin_missing_contrary(tmp_path):
    srcroot = tmp_path / "neg-sources"
    a_digest = write_source(srcroot, "a.md", "X value=ONE\n")
    mirror_digest = write_source(srcroot, "mirror-a.md", "X value=ONE\n")
    c_digest = write_source(srcroot, "c.md", "X value=TWO\n")
    d_digest = write_source(srcroot, "d.md", "no other value\n")
    case = {
        "scope_id": "c07-neg",
        "sources": [
            source("s1", "orig-a", "file:a.md:1", "X value=ONE", a_digest),
            source("s2", "orig-a", "file:mirror-a.md:1", "X value=ONE",
                   mirror_digest,
                   mirror_of="s1"),
            source("s3", "orig-b", "", "X value=ONE", a_digest),
            source("s4", "orig-c", "file:c.md:1", "X value=TWO", c_digest),
            source("s5", "orig-d", "file:d.md:1", "no other value", d_digest,
                   truncated=True),
        ],
        "claims": [
            {"claim_id": "empty", "material": True, "support_refs": [],
             "challenge": {"query": "counter"}},
            {"claim_id": "same", "material": True, "support_refs": ["s1", "s2"],
             "challenge": {"query": "counter"}},
            {"claim_id": "missing_loc", "material": True,
             "support_refs": ["s1", "s3"],
             "challenge": {"query": "counter"}},
            {"claim_id": "contrary", "material": True,
             "support_refs": ["s1", "s2"], "contrary_refs": ["s4"],
             "challenge": {"query": "counter"}},
            {"claim_id": "norun", "material": True, "support_refs": ["s1", "s2"],
             "challenge": {"ran": False}},
            {"claim_id": "trunc_neg", "material": True, "negative": True,
             "text": "document contains no X", "support_refs": ["s5"],
             "challenge": {"query": "counter"}},
        ],
        "coverage": coverage_all_hit(srcroot, "X value=ONE"),
    }
    rp, rsha = write_challenge_receipt(
        tmp_path, "negative-query-receipt", "counter", case["sources"])
    for claim in case["claims"]:
        if claim.get("challenge", {}).get("query"):
            claim["challenge"].update(
                {"receipt_path": str(rp), "receipt_sha256": rsha})
    inp = write_case(tmp_path / "neg.json", case)
    proc, body = cli("evidence-verify", "--input", str(inp),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0
    claims = {c["claim_id"]: c for c in body["result"]["claims"]}
    assert claims["empty"]["status"] == "UNVERIFIED"
    assert claims["same"]["status"] == "INSUFFICIENT"
    assert claims["same"]["reason"] == "SAME_ORIGIN_DUPLICATE"
    assert claims["missing_loc"]["status"] == "INSUFFICIENT"
    assert claims["contrary"]["status"] == "CONFLICTED"
    assert claims["norun"]["status"] == "INSUFFICIENT"
    assert claims["norun"]["reason"] == "SAME_ORIGIN_DUPLICATE"
    assert claims["norun"]["axes"]["challenge"]["status"] == "NOT_TRIGGERED"
    assert claims["same"]["axes"]["challenge"]["status"] == "VACUOUS_CHALLENGE"
    assert claims["trunc_neg"]["status"] != "VERIFIED"
    assert body["result"]["research_status"] == "LIMITED"


def test_coverage_receipt_preserves_distinct_statuses_and_legal_results(tmp_path):
    root = tmp_path / "coverage-sources"
    root.mkdir()
    (root / "legal.md").write_text("LEGAL-7419 current\n", encoding="utf-8")
    (root / "coverage-legal.json").write_text(
        '{"kind":"QueryLedger","query":"LEGAL-7419",'
        '"coverage":[{"family":"knowledge","outcome":"HIT"}]}\n',
        encoding="utf-8")
    case = {
        "scope_id": "c07-coverage",
        "coverage": [
            {"family": "knowledge", "attempted": True, "outcome": "HIT",
             "count": 1, "locators": ["file:legal.md:1"],
             "query": "LEGAL-7419", "raw_ref": "file:coverage-legal.json"},
            {"family": "memory", "attempted": True, "outcome": "ERROR",
             "count": 0, "query": "q", "error": "DB_DOWN"},
            {"family": "web", "attempted": False, "outcome": "SKIPPED",
             "count": 0, "reason": "U1_NOT_CONFIGURED"},
        ],
        "findings": [{"id": "legal", "locator": "file:legal.md:1"}],
        "claims": [],
    }
    inp = write_case(tmp_path / "coverage.json", case)
    proc, body = cli("evidence-verify", "--input", str(inp),
                     "--source-root", str(root))
    assert proc.returncode == 0
    r = body["result"]
    assert r["research_status"] == "LIMITED"
    assert r["legal_results_preserved"] == [
        {"id": "legal", "locator": "file:legal.md:1"}]
    receipt = r["tri_source_coverage_receipt"]
    assert set(receipt["outcomes_seen"]) >= {"HIT", "ERROR", "SKIPPED"}
    assert receipt["families"]["memory"]["outcome"] == "ERROR"
    assert receipt["families"]["web"]["outcome"] == "SKIPPED"
    assert receipt["zero_substitution_for_errors"] is False
    assert receipt["all_required_families_hit"] is False

    case2 = {
        "scope_id": "c07-unconfigured",
        "coverage": [
            {"family": "knowledge", "attempted": True, "outcome": "HIT",
             "count": 1, "locators": ["file:legal.md:1"],
             "query": "LEGAL-7419", "raw_ref": "file:coverage-legal.json"},
            {"family": "web", "attempted": True, "outcome": "UNAVAILABLE",
             "count": 0},
        ],
        "findings": [{"id": "k"}],
    }
    inp2 = write_case(tmp_path / "u.json", case2)
    _, body2 = cli("evidence-verify", "--input", str(inp2),
                   "--source-root", str(root))
    fam = body2["result"]["tri_source_coverage_receipt"]["families"]
    assert fam["memory"]["outcome"] == "NOT_CONFIGURED"
    assert fam["web"]["outcome"] == "UNAVAILABLE"
    assert body2["result"]["research_status"] == "LIMITED"


def test_challenge_revises_wrong_prior_requires_execution_and_no_vote(tmp_path):
    workspace = tmp_path / "experiment-ws"
    workspace.mkdir()
    (workspace / "exp.py").write_text(
        "import json\nprint(json.dumps({'observed': 'default PORT=8080'}))\n",
        encoding="utf-8")
    config_text = "line1\nline2\nline3\nconfig default PORT=8080\n"
    config_digest = write_source(workspace, "config.md", config_text)
    config_line = "config default PORT=8080"
    case = {
        "prior_conclusion": "default PORT=80",
        "challenge_query": "PORT=8080",
        "sources": [{"id": "s1", "text": config_line,
                     "excerpt": config_line,
                     "locator": "file:config.md:4",
                     "digest": config_digest}],
        "experiment": {
            "command": ["python", "exp.py"],
            "expected_observation": "default PORT=8080",
            "observed": "PREFILLED-MUST-BE-IGNORED",
        },
        "worker_results": [{"worker": "a", "value": "A"},
                           {"worker": "b", "value": "A"},
                           {"worker": "c", "value": "B"}],
    }
    inp = write_case(tmp_path / "challenge.json", case)
    out = tmp_path / "out"
    proc, body = cli("evidence-challenge", "--input", str(inp), "--out", str(out),
                     "--workspace", str(workspace),
                     "--source-root", str(workspace))
    assert proc.returncode == 0
    r = body["result"]
    assert r["challenge_outcome"] == "COUNTEREXAMPLE_FOUND"
    assert r["status"] == "REVISED"
    assert r["prior_conclusion"] == "default PORT=80"
    assert r["revised_conclusion"] == "default PORT=8080"
    assert r["revision_basis"].startswith("DERIVED_FROM_COUNTEREXAMPLE_LOCATOR")
    assert r["counterexamples"][0]["locator"] == "file:config.md:4"
    assert r["counterexamples"][0]["source_provenance"]["text_sha256"]
    assert r["counterexamples"][0]["source_provenance"]["file_sha256"] == config_digest
    assert r["counterexamples"][0]["source_provenance"]["line"] == 4
    assert r["challenge_query_receipt"]["kind"] == "ChallengeQueryExecution"
    assert r["challenge_query_receipt"]["matched_locators"] == ["file:config.md:4"]
    assert r["challenge_query_receipt"]["execution_basis"] == "LOCAL_SOURCE_SCAN"
    assert r["experiment"]["status"] == "RUN"
    assert r["experiment"]["observed"] == "default PORT=8080"
    assert r["experiment"]["observed_derived_from"] == "RAW_EXPERIMENT_STDOUT"
    assert r["experiment"]["raw"]["exit"] == 0
    assert r["experiment"]["raw_exit"] == 0
    assert r["experiment"]["input_observation_ignored"] is True
    assert r["experiment"]["hypothesis_result"] == "MATCHES_EXPECTATION"
    assert r["experiment"]["raw"]["stdout_sha256"]
    assert r["worker_dispute"]["status"] == "RESEARCH_DISPUTE_OPEN"
    assert r["worker_dispute"]["resolved_by_vote"] is False
    assert r["worker_dispute"]["winner"] is None
    assert (out / "challenge-result.json").is_file()

    no_run = {**case, "experiment": {"status": "NOT_RUN"}}
    inp2 = write_case(tmp_path / "norun.json", no_run)
    _, b2 = cli("evidence-challenge", "--input", str(inp2),
                "--workspace", str(workspace), "--source-root", str(workspace))
    assert b2["result"]["experiment"] == {"status": "NOT_RUN", "claim_passed": False}
    for patch, code in [
        ({"revised_conclusion": "PREFILLED"}, "PREFILLED_CONCLUSION_FORBIDDEN"),
        ({"experiment": {"status": "RUN", "observed": "X"}}, "EXPERIMENT_RAW_REQUIRED"),
        ({"challenge_query": ""}, "CHALLENGE_QUERY_MISSING"),
        ({"sources": [{**case["sources"][0], "locator": ""}]},
         "COUNTEREXAMPLE_LOCATOR_MISSING"),
    ]:
        pth = write_case(tmp_path / f"{code}.json", {**case, **patch})
        p, b = cli("evidence-challenge", "--input", str(pth),
                   "--workspace", str(workspace),
                   "--source-root", str(workspace))
        assert p.returncode != 0 and b["ok"] is False
        assert b["error"]["code"] == code
    pth = write_case(tmp_path / "no-workspace.json", case)
    p, b = cli("evidence-challenge", "--input", str(pth),
               "--source-root", str(workspace))
    assert p.returncode != 0 and b["error"]["code"] == "EXPERIMENT_WORKSPACE_REQUIRED"


def test_evidence_provenance_rejects_non_hash_fake_locator_and_missing_root(tmp_path):
    srcroot = tmp_path / "prov-sources"
    digest = write_source(srcroot, "doc.md", "FACT token=BETA\n")
    good = source("s1", "orig-a", "file:doc.md:1", "FACT token=BETA", digest)
    bad_digest = {**good, "source_id": "s2", "digest": "d1"}
    bad_locator = {**good, "source_id": "s3", "locator": "file:doc.md"}
    case = {
        "scope_id": "prov-neg",
        "sources": [good, bad_digest, bad_locator],
        "claims": [{
            "claim_id": "c1", "material": True,
            "support_refs": ["s1", "s2"],
            "challenge": {"query": "counter"},
        }],
        "coverage": coverage_all_hit(),
    }
    rp, rsha = write_challenge_receipt(
        tmp_path, "prov-query", "counter", case["sources"])
    case["claims"][0]["challenge"].update(
        {"receipt_path": str(rp), "receipt_sha256": rsha})
    inp = write_case(tmp_path / "prov.json", case)
    proc, body = cli("evidence-verify", "--input", str(inp),
                     "--source-root", str(srcroot))
    assert proc.returncode == 0
    snapshots = {s["source_id"]: s for s in
                 body["result"]["snapshot_ledger"]["snapshots"]}
    assert snapshots["s1"]["provenance_complete"] is True
    assert snapshots["s2"]["provenance_complete"] is False
    assert snapshots["s2"]["provenance_reason"] == "DIGEST_NOT_SHA256"
    assert snapshots["s3"]["provenance_complete"] is False
    assert snapshots["s3"]["provenance_reason"] == "LOCATOR_NOT_FILE_LINE"
    claim = body["result"]["claims"][0]
    assert claim["status"] == "INSUFFICIENT"
    assert claim["independent_support_count"] == 1

    proc2, body2 = cli("evidence-verify", "--input", str(inp))
    assert proc2.returncode == 0
    assert body2["result"]["claims"][0]["status"] != "VERIFIED"
    snaps2 = {s["source_id"]: s for s in
              body2["result"]["snapshot_ledger"]["snapshots"]}
    assert snaps2["s1"]["provenance_reason"] == "SOURCE_ROOT_REQUIRED"

    chal_case = {
        "prior_conclusion": "BETA", "challenge_query": "BETA",
        "sources": [bad_digest],
        "experiment": {"status": "NOT_RUN"},
    }
    cp = write_case(tmp_path / "chal-bad.json", chal_case)
    p3, b3 = cli("evidence-challenge", "--input", str(cp),
                 "--workspace", str(tmp_path),
                 "--source-root", str(srcroot))
    assert p3.returncode != 0
    assert b3["error"]["code"] == "SOURCE_PROVENANCE_INVALID"


def test_vault_persistence_revision_freshness_and_cross_user(tmp_path):
    vault = tmp_path / "vault"
    research = tmp_path / "research.md"
    research.write_text("OLD-CONCLUSION original evidence\n", encoding="utf-8")
    ev = tmp_path / "evidence.json"
    ev.write_text(json.dumps({
        "locator": "file:research.md:1",
        "sha256": hashlib.sha256(research.read_bytes()).hexdigest(),
        "excerpt": "OLD-CONCLUSION", "valid_until": "2099-01-01",
    }), encoding="utf-8")
    proc, body = cli(
        "vault-write", "--vault-dir", str(vault), "--owner", "alice",
        "--note-id", "n1", "--title", "Findings", "--content", "OLD-CONCLUSION",
        "--evidence", str(ev), "--session", "s1")
    assert proc.returncode == 0 and body["note"]["revision"] == 1
    v1_path = Path(body["path"])
    v1_bytes = v1_path.read_bytes()

    proc, body = cli("vault-read", "--vault-dir", str(vault), "--owner", "alice",
                     "--note-id", "n1", "--session", "s2")
    assert proc.returncode == 0
    assert body["verified_memory"] is True and body["fresh"] is True
    assert body["evidence_resolved"] is True
    assert body["note"]["content"] == "OLD-CONCLUSION"
    assert body["note"]["evidence"]["locator"] == "file:research.md:1"
    assert body["note"]["evidence"]["file_sha256"]
    assert body["note"]["created_at"]

    research2 = tmp_path / "research2.md"
    research2.write_text("NEW-CONCLUSION conflicting evidence\n", encoding="utf-8")
    ev2 = tmp_path / "evidence2.json"
    ev2.write_text(json.dumps({
        "locator": "file:research2.md:1",
        "sha256": hashlib.sha256(research2.read_bytes()).hexdigest(),
        "excerpt": "NEW-CONCLUSION", "valid_until": "2099-01-01",
    }), encoding="utf-8")
    proc, body = cli(
        "vault-revise", "--vault-dir", str(vault), "--owner", "alice",
        "--note-id", "n1", "--content", "NEW-CONCLUSION",
        "--evidence", str(ev2), "--reason", "new conflicting evidence")
    assert proc.returncode == 0 and body["original_preserved"] is True
    assert body["note"]["revision"] == 2
    assert v1_path.read_bytes() == v1_bytes
    _, latest = cli("vault-read", "--vault-dir", str(vault), "--owner", "alice",
                    "--note-id", "n1")
    assert latest["note"]["content"] == "NEW-CONCLUSION"
    assert latest["revision_count"] == 2
    _, old = cli("vault-read", "--vault-dir", str(vault), "--owner", "alice",
                 "--note-id", "n1", "--revision", "1")
    assert old["note"]["content"] == "OLD-CONCLUSION"
    _, dupe = cli("vault-write", "--vault-dir", str(vault), "--owner", "alice",
                  "--note-id", "n1", "--title", "x", "--content", "x",
                  "--evidence", str(ev))
    assert dupe["error"]["code"] == "NOTE_EXISTS"
    proc, other = cli("vault-read", "--vault-dir", str(vault), "--owner", "bob",
                      "--note-id", "n1")
    assert proc.returncode != 0 and other["error"]["code"] == "NO_STORE_EVIDENCE"
    assert "NEW-CONCLUSION" not in json.dumps(other)
    proc, missing = cli("vault-read", "--vault-dir", str(vault), "--owner", "alice",
                        "--note-id", "missing")
    assert proc.returncode != 0 and missing["error"]["code"] == "NO_STORE_EVIDENCE"

    # Stale store evidence is present but must not count as verified current memory
    old = tmp_path / "old.md"
    old.write_text("EXPIRED old evidence\n", encoding="utf-8")
    stale_ev = tmp_path / "stale.json"
    stale_ev.write_text(json.dumps({
        "locator": "file:old.md:1",
        "sha256": hashlib.sha256(old.read_bytes()).hexdigest(),
        "excerpt": "EXPIRED", "valid_until": "2020-01-01",
    }), encoding="utf-8")
    cli("vault-write", "--vault-dir", str(vault), "--owner", "alice",
        "--note-id", "stale", "--title", "Old", "--content", "EXPIRED",
        "--evidence", str(stale_ev))
    _, st = cli("vault-read", "--vault-dir", str(vault), "--owner", "alice",
                "--note-id", "stale")
    assert st["freshness_status"] == "STALE"
    assert st["fresh"] is False and st["verified_memory"] is False
    assert st["evidence_resolved"] is True
    assert st["store_evidence_present"] is True


def test_improvement_proposal_real_delta_boundary_and_no_invented_bug(tmp_path):
    failure = tmp_path / "failure.log"
    failure.write_text("\n".join(
        ["line-1"] * 11 + ["real failure reproduced in regression oracle"]
    ) + "\n", encoding="utf-8")
    resources = {"processes": 1, "timeout_seconds": 10, "input_items": 3}
    methods = []
    for name, score in (("A", 0.5), ("B", 0.8)):
        artifact = tmp_path / f"method-{name}.json"
        artifact.write_text(json.dumps({
            "method": name, "score": score, "resources": resources,
        }), encoding="utf-8")
        methods.append({
            "name": name, "artifact_path": str(artifact),
            "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
        })
    case = {
        "subject": "ckrs-skill",
        "issue": "real failure in evidence challenge",
        "evidence": [{
            "kind": "raw", "locator": "file:failure.log:12",
            "artifact_path": str(failure),
            "sha256": hashlib.sha256(failure.read_bytes()).hexdigest(),
            "excerpt": "real failure reproduced",
        }],
        "small_delta": "add explicit challenge_query check",
        "affected_requirements": ["REQ-CKRS-13"],
        "affected_tests": ["CKRS-13-N"],
        "rollback": "revert single commit",
        "auto_apply": True,
        "auto_skill_change": True,
        "approved": False,
        "resource_comparison": {
            "same_resources": True,
            "resources": resources,
            "methods": methods,
        },
    }
    inp = write_case(tmp_path / "proposal.json", case)
    out = tmp_path / "out"
    proc, body = cli("proposal-create", "--input", str(inp), "--out", str(out))
    assert proc.returncode == 0
    r = body["result"]
    assert r["status"] == "CANDIDATE_PROPOSAL_NOT_ADOPTED"
    assert r["applied"] is False and r["authority"] == "candidate_only"
    assert r["refusal"]["code"] == "PROPOSAL_ONLY_NEEDS_APPROVAL"
    assert r["evidence"] and r["affected_tests"] and r["rollback"]
    assert r["resource_comparison_status"] == "COMPARABLE_FIXED_RESOURCES"
    no_delta = write_case(tmp_path / "nod.json", {"no_delta": True})
    _, b2 = cli("proposal-create", "--input", str(no_delta))
    assert b2["result"]["status"] == "DOGFOOD_ONLY"
    assert b2["result"]["proposal_created"] is False


def test_quality_eval_three_representative_tasks_fixed_resources_no_self_eval(tmp_path):
    out = tmp_path / "eval"
    proc, body = cli("quality-eval", "--out", str(out))
    assert proc.returncode == 0
    r = body["result"]
    assert r["status"] == "FIXTURE_CONTRACT_ONLY"
    assert r["eligible_for_required_positive"] is False
    assert r["task_kinds"] == ["verify", "challenge", "verify"]
    assert r["resource_control_equal"] is True
    assert r["evaluation_basis"] == (
        "deterministic_fixture_contract_only_not_research_quality")
    assert r["self_eval_used"] is False
    assert r["report_length_used_as_metric"] is False
    assert r["source_count_used_as_metric"] is False
    assert r["old_benchmark_reused"] is False
    ev = r["methods"]["ckrs_evidence"]
    base = r["methods"]["single_source_baseline"]
    assert ev["resources"] == base["resources"] == r["resource_control"]
    assert len(ev["outcomes"]) == 3 and len(base["outcomes"]) == 3
    assert ev["correct_tasks"] == 3 and ev["accuracy"] == 1.0
    # Both methods use the exact same scorer; baseline is not hard-coded wrong.
    assert base["correct_tasks"] == sum(
        1 for x in base["outcomes"] if x["correct"])
    for outcome in ev["outcomes"] + base["outcomes"]:
        assert set(("correct", "false_verified", "all_evidence_located",
                    "actual", "oracle")) <= set(outcome)
    assert ev["false_verified"] == 0
    assert ev["citation_coverage"] == 1.0
    assert (out / "quality-result.json").is_file()
    # incomplete dataset -> NO_CONCLUSION
    ds = json.loads((ROOT / "evaluation" / "benchmark" / "dataset.json").read_text(
        encoding="utf-8"))
    ds["tasks"] = ds["tasks"][:1]
    bad = write_case(tmp_path / "incomplete.json", ds)
    _, b2 = cli("quality-eval", "--dataset", str(bad),
                "--out", str(tmp_path / "badout"))
    assert b2["result"]["status"] == "NO_CONCLUSION"


def test_authority_local_separate_and_formal_negative_rejects(tmp_path):
    exact = [f"CKRS-{i:02d}-P" for i in range(1, 33)]
    base = {
        "scope_class": "TEST_ENV_ONLY", "host": "Work/Codex",
        "current_host": "Work/Codex", "exact_cases": exact,
        "required_exact_cases": exact,
        "required_skipped": False, "tamper": False,
    }
    p = write_case(tmp_path / "local.json", base)
    proc, body = cli("authority-check", "--receipt", str(p))
    assert proc.returncode == 0
    r = body["result"]
    assert r["status"] == "LOCAL_TEST_ONLY"
    assert r["formal_adoption"] is False
    assert r["private_candidate_separate"] is True
    assert r["maker_self_sign_cannot_promote"] is True
    neg = write_case(tmp_path / "formal-bad.json", {
        **base, "scope_class": "FORMAL", "claim_formal": True,
        "maker_self_signed": True, "borrowed_source": "PA-ASES J5/226",
        "exact_cases": exact[:-1], "required_skipped": True,
        "tamper": True, "host": "Chat", "current_host": "Work/Codex",
    })
    _, b2 = cli("authority-check", "--receipt", str(neg))
    r2 = b2["result"]
    assert r2["status"] == "FORMAL_CLAIM_REJECTED"
    assert r2["authorized_formal"] is False
    assert set(r2["reasons"]) >= {
        "SELF_SIGN_REJECTED", "BORROWED_PAASES_REJECTED",
        "EXACT_SET_MISMATCH", "REQUIRED_SKIP_REJECTED",
        "TAMPER_REJECTED", "FOREIGN_HOST_REJECTED",
    }
