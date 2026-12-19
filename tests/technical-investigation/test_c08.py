from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
FIX = Path(__file__).resolve().parent / "fixtures"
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


def tree_hash(root: Path) -> dict:
    return {p.relative_to(root).as_posix():
            hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()
            and "__pycache__" not in p.parts}


def write_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def test_engineering_research_independent_and_pa_ases_candidate_only(tmp_path):
    projects = [
        ("independent", FIX / "independent-project", "alpha"),
        ("pa-ases", FIX / "pa-ases-sample", "native"),
    ]
    for kind, project, option_name in projects:
        before = tree_hash(project)
        inp = write_json(tmp_path / f"{kind}.json", {
            "project_name": kind,
            "project_kind": kind,
            "project_path": str(project),
            "question": "requirements limits operator workflow",
            "options": [
                {"name": option_name, "pros": "minimal", "cons": "small"},
                {"name": "rewrite", "pros": "broad", "cons": "risky"},
            ],
            "evidence_status": "CURRENT",
        })
        out = tmp_path / f"{kind}-out"
        proc, body = cli("engineering-research", "--non-research-atomic",
                         "--input", str(inp),
                         "--out", str(out))
        assert proc.returncode == 0, proc.stderr
        r = body["result"]
        assert r["project_kind"] == kind
        assert r["findings"] and r["source_locators"]
        assert all(":" in x for x in r["source_locators"])
        assert r["selection"]["recommended_option"] == option_name
        assert r["selection"]["options"][0]["supported_locators"]
        assert len(r["spec_candidates"]) >= 1
        assert len(r["task_candidates"]) >= 1
        assert r["authority"] == "candidate_input_only"
        assert r["canonical_writes"] == 0
        assert r["project_unchanged"] is True and tree_hash(project) == before
        assert (out / "engineering-research.json").is_file()

    # stale evidence cannot rewrite canonical selection
    stale = write_json(tmp_path / "stale.json", {
        "project_name": "independent", "project_path":
            str(FIX / "independent-project"),
        "question": "requirements limits", "options": [
            {"name": "alpha", "pros": "x", "cons": "y"}],
        "evidence_status": "STALE",
    })
    _, body = cli("engineering-research", "--non-research-atomic",
                  "--input", str(stale))
    assert body["result"]["status"] == "HOLD_STALE_EVIDENCE"
    assert body["result"]["selection"]["recommended_option"] is None
    assert body["result"]["canonical_writes"] == 0
    apply_attempt = write_json(tmp_path / "apply.json", {
        "project_name": "independent",
        "project_path": str(FIX / "independent-project"),
        "question": "requirements", "apply_canonical": True,
    })
    proc, body = cli("engineering-research", "--non-research-atomic",
                     "--input", str(apply_attempt))
    assert proc.returncode != 0
    assert body["error"]["code"] == "CANONICAL_WRITE_FORBIDDEN"


def test_rca_positive_independent_and_pa_ases_fix_regression(tmp_path):
    cases = [
        {
            "case_id": "independent-boundary",
            "project_name": "independent-project",
            "version": "v0.1.0",
            "project_path": str(FIX / "independent-project"),
            "repro": ["python", "repro.py"],
            "expected_failure_signature": "BUG_REPRODUCED",
            "external_sources": [{
                "kind": "github_issue",
                "url": "https://github.com/example/other/issues/42",
                "text": "similar issue is a lead only",
                "causal_evidence": False}],
            "hypotheses": [
                {"id": "H1", "statement": "negative limit is not validated",
                 "mutations": [{
                     "file": "src/parser.py",
                     "old": "    value = int(raw)\n    if value > max_limit:",
                     "new": "    value = int(raw)\n    if value <= 0:\n        raise ValueError(\"limit must be positive\")\n    if value > max_limit:",
                 }]},
                {"id": "H2", "statement": "max clamp causes the failure",
                 "mutations": [{
                     "file": "src/parser.py",
                     "old": "        return max_limit",
                     "new": "        return max_limit + 0",
                 }]},
            ],
            "affected_tests": ["tests/test_boundary.py::test_negative_limit_is_rejected"],
        },
        {
            "case_id": "pa-ases-budget-boundary",
            "project_name": "pa-ases-sample",
            "version": "fixture-v1",
            "project_path": str(FIX / "pa-ases-sample"),
            "repro": ["python", "repro.py"],
            "expected_failure_signature": "BUG_REPRODUCED",
            "hypotheses": [
                {"id": "H1", "statement": "inclusive budget boundary uses strict less-than",
                 "mutations": [{
                     "file": "src/limits.py",
                     "old": "    return used < limit",
                     "new": "    return used <= limit",
                 }]},
                {"id": "H2", "statement": "unrelated print change fixes it",
                 "mutations": [{
                     "file": "src/limits.py",
                     "old": "    return used < limit",
                     "new": "    return used < limit if limit > 0 else False",
                 }]},
            ],
            "affected_tests": ["tests/test_limit.py::test_inclusive_limit"],
        },
    ]
    for case in cases:
        project = Path(case["project_path"])
        before = tree_hash(project)
        case_path = write_json(tmp_path / f"{case['case_id']}.json", case)
        work = tmp_path / f"{case['case_id']}-work"
        out = tmp_path / f"{case['case_id']}-out"
        proc, body = cli("rca-investigate", "--case", str(case_path),
                         "--work-dir", str(work), "--out", str(out))
        assert proc.returncode == 0, proc.stderr
        r = body["result"]
        assert r["failure_reproduced"] is True
        assert r["baseline_repro"]["exit"] == 1
        assert "BUG_REPRODUCED" in r["baseline_repro"]["stdout"]
        assert r["root_cause_status"] == "CONFIRMED_BY_DIFFERENTIAL_EXPERIMENT"
        assert r["root_cause"]["hypothesis_id"] == "H1"
        hyps = {h["id"]: h for h in r["hypotheses"]}
        assert hyps["H1"]["supports_cause"] is True and hyps["H1"]["repro_exit"] == 0
        assert hyps["H2"]["supports_cause"] is False and hyps["H2"]["repro_exit"] == 1
        assert r["minimal_fix"]
        assert r["regression"]["same_oracle"] is True
        assert r["regression"]["baseline_exit"] == 1
        assert r["regression"]["fixed_exit"] == 0
        assert r["proposal"]["status"] == "CANDIDATE_ONLY"
        assert r["proposal"]["applied"] is False
        assert r["proposal"]["rollback"] and r["affected_tests"]
        assert r["product_modified"] is False
        assert tree_hash(project) == before
        assert (out / "rca-result.json").is_file()
        # engineering owner isolated fix regression with the same oracle
        proc, body = cli("rca-verify-fix", "--case", str(case_path),
                         "--hypothesis-id", "H1", "--work-dir", str(work),
                         "--out", str(out / "fix"))
        assert proc.returncode == 0
        reg = body["result"]
        assert reg["same_oracle_regression_ok"] is True
        assert reg["oracle_exit"] == 0
        assert reg["original_unchanged"] is True
        assert tree_hash(project) == before


def test_rca_negative_similar_issue_only_no_evidence_and_duplicate_workflow(tmp_path):
    project = FIX / "independent-project"
    before = tree_hash(project)
    work = tmp_path / "neg-work"
    proc, body = cli("rca-investigate", "--case",
                     str(FIX / "similar-issue.json"),
                     "--work-dir", str(work))
    assert proc.returncode == 0
    r = body["result"]
    assert r["failure_reproduced"] is True
    assert r["root_cause_status"] == "UNVERIFIED"
    assert r["root_cause"] is None and r["minimal_fix"] is None
    assert r["reason"] == "NO_CAUSAL_DIFFERENTIAL_EVIDENCE"
    assert r["proposal"] is None
    assert r["external_sources"][0]["causal_evidence"] is False
    assert tree_hash(project) == before

    no_hyp = write_json(tmp_path / "nohyp.json", {
        "case_id": "no-hyp", "project_name": "independent",
        "version": "v1", "project_path": str(project),
        "repro": ["python", "repro.py"],
        "expected_failure_signature": "BUG_REPRODUCED",
        "hypotheses": [],
    })
    _, b2 = cli("rca-investigate", "--case", str(no_hyp),
                "--work-dir", str(tmp_path / "work2"))
    assert b2["result"]["root_cause_status"] == "UNVERIFIED"
    assert b2["result"]["root_cause"] is None

    duplicate = write_json(tmp_path / "dup.json", {
        "case_id": "dup", "project_path": str(project),
        "repro": ["python", "repro.py"],
        "alternate_full_workflow": True,
    })
    proc, b3 = cli("rca-investigate", "--case", str(duplicate),
                   "--work-dir", str(tmp_path / "work3"))
    assert proc.returncode != 0
    assert b3["error"]["code"] == "SINGLE_PRIMARY_METHOD_REQUIRED"
    assert tree_hash(project) == before

    # two different fixes both pass: ambiguous, must be UNVERIFIED
    ambiguous = write_json(tmp_path / "ambiguous.json", {
        "case_id": "ambiguous", "project_path": str(project),
        "repro": ["python", "repro.py"],
        "expected_failure_signature": "BUG_REPRODUCED",
        "hypotheses": [
            {"id": "H1", "statement": "validate positive",
             "mutations": [{"file": "src/parser.py",
                            "old": "    value = int(raw)\n    if value > max_limit:",
                            "new": "    value = int(raw)\n    if value <= 0:\n        raise ValueError(\"positive\")\n    if value > max_limit:"}]},
            {"id": "H3", "statement": "reject minus one explicitly",
             "mutations": [{"file": "src/parser.py",
                            "old": "    value = int(raw)\n    if value > max_limit:",
                            "new": "    value = int(raw)\n    if value < 0:\n        raise ValueError(\"negative\")\n    if value > max_limit:"}]},
        ],
    })
    _, b4 = cli("rca-investigate", "--case", str(ambiguous),
                "--work-dir", str(tmp_path / "work4"))
    assert b4["result"]["root_cause_status"] == "UNVERIFIED"
    assert b4["result"]["reason"] == "MULTIPLE_HYPOTHESES_FIX_REPRO"
