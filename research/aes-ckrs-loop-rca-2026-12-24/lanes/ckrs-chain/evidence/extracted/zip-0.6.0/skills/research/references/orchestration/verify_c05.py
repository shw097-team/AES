#!/usr/bin/env python3
"""C05 slice verifier."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[6]
CLI = PRODUCT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
FIX = PRODUCT / "tests" / "research" / "orchestration" / "fixtures"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(raw: Path, name: str, cmd, timeout=180):
    proc = subprocess.run(cmd, cwd=str(PRODUCT), env=ENV, capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, check=False)
    (raw / f"{name}.stdout.txt").write_text(proc.stdout or "", encoding="utf-8")
    (raw / f"{name}.stderr.txt").write_text(proc.stderr or "", encoding="utf-8")
    (raw / f"{name}.exit.txt").write_text(f"{proc.returncode}\n", encoding="utf-8")
    return proc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--formal-root", required=True)
    ap.add_argument("--artifact-dir", required=True)
    ap.add_argument("--artifact-rel-dir", required=True)
    a = ap.parse_args()
    art = Path(a.artifact_dir)
    raw = art / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"name": name, "ok": bool(cond), "detail": str(detail)})
        if not cond:
            raise RuntimeError(f"C05_CHECK_FAILED:{name}:{detail}")

    p = run(raw, "pytest", [sys.executable, "-m", "pytest", "-q",
                            "tests/research/orchestration/test_c05.py"])
    ok("pytest", p.returncode == 0, p.stderr[-400:] or p.stdout[-400:])

    corpus = art / "rlm-corpus.jsonl"
    p = run(raw, "rlm_generate", [sys.executable,
                                  str(FIX / "rlm" / "generate_corpus.py"),
                                  "--out", str(corpus), "--count", "1000"])
    ok("rlm_corpus", p.returncode == 0 and corpus.is_file(),
       f"records={len(corpus.read_text(encoding='utf-8').splitlines()) if corpus.is_file() else 0}")
    oracle = json.loads((FIX / "rlm" / "oracle.json").read_text(encoding="utf-8"))
    # r5: deterministic recursive retrieval is an honest helper only; it must
    # not claim qualified RLM.  The RLM command must fail closed without a
    # receipt-bound native provider.
    p = run(raw, "rlm_recursive", [
        sys.executable, str(CLI), "recursive-retrieval",
        "--corpus", str(corpus), "--query", oracle["query"],
        "--out", str(art / "rlm-out"), "--token-cap", "100000",
        "--max-depth", "6", "--leaf-size", "16"])
    body = json.loads(p.stdout) if p.returncode == 0 else {}
    ok("rlm_oracle_trace",
       p.returncode == 0
       and body.get("kind") == "RecursiveRetrievalHelperResult"
       and body.get("status") == "HIT"
       and body.get("answer") is None
       and body.get("qualified") is False
       and body.get("rlm_qualified") is False
       and body.get("model_calls") == 0
       and body.get("trace_is_recursive") is True
       and body.get("max_depth_reached", 0) >= oracle.get("require_depth_at_least", 2)
       and body.get("sandbox", {}).get("os_command_allowed") is False,
       f"qualified={body.get('qualified')} depth={body.get('max_depth_reached')}")
    p2 = run(raw, "rlm_fail_closed", [
        sys.executable, str(CLI), "rlm", "--corpus", str(corpus),
        "--query", oracle["query"], "--out", str(art / "rlm-out-fail")])
    body2 = json.loads(p2.stdout) if p2.stdout else {}
    ok("rlm_fail_closed_without_receipt",
       p2.returncode != 0
       and (body2.get("error") or {}).get("code") == "RLM_PROVIDER_NOT_INSTALLED"
       and body2.get("rlm_qualified") is False,
       f"exit={p2.returncode} code={(body2.get('error') or {}).get('code')}")

    # separate fanout raw evidence
    budget = art / "fanout-budget.json"
    limits = {
        "wall": {"limit": 600, "unit": "seconds"},
        "token": {"limit": 100000, "unit": "tokens"},
        "cost": {"limit": 0, "unit": "usd"},
        "retry": {"limit": 2, "unit": "count"},
        "subagent": {"limit": 3, "unit": "count"},
        "experiment": {"limit": 2, "unit": "count"},
    }
    run(raw, "budget_init", [sys.executable, str(CLI), "budget",
                             "--file", str(budget), "--limits-json",
                             json.dumps(limits)])
    plan = art / "fanout-plan.json"
    plan.write_text(json.dumps({
        "shape": "SOURCE_FAMILY_SPLIT",
        "tasks": [
            {"lane_id": "k", "scope_id": "k",
             "payload": {"query": "C05", "delay_ms": 80,
                         "items": [{"id": "k1", "text": "C05 value=OK",
                                    "locator": "mem://k1"}]}},
            {"lane_id": "m", "scope_id": "m",
             "payload": {"query": "C05", "delay_ms": 80,
                         "items": [{"id": "m1", "text": "C05 value=OK",
                                    "locator": "mem://m1"}]}},
        ],
    }), encoding="utf-8")
    p = run(raw, "fanout", [
        sys.executable, str(CLI), "fanout", "--shape",
        "SOURCE_FAMILY_SPLIT", "--plan", str(plan), "--budget-file",
        str(budget), "--max-lanes", "2", "--out", str(art / "fanout-out")])
    fb = json.loads(p.stdout) if p.returncode == 0 else {}
    ok("fanout_parallel",
       p.returncode == 0 and fb.get("status") == "COMPLETE"
       and fb.get("max_active_workers", 0) >= 2
       and fb.get("canonical_parallel_writers") == 0,
       f"workers={fb.get('max_active_workers')}")

    (art / "verification-summary.json").write_text(
        json.dumps({"schema_version": 1, "kind": "C05VerificationSummary",
                    "checks": checks}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    formal = Path(a.formal_root).resolve()
    artifacts = {}
    for pth in sorted(art.resolve().rglob("*")):
        if pth.is_file() and "__pycache__" not in pth.parts:
            artifacts[pth.relative_to(formal).as_posix()] = sha(pth)
    print(json.dumps({
        "ok": True, "task": "C05",
        "evidence": [
            {"kind": "pytest", "raw": f"{a.artifact_rel_dir}/raw/pytest.stdout.txt"},
            {"kind": "rlm-recursive",
             "raw": f"{a.artifact_rel_dir}/raw/rlm_recursive.stdout.txt"},
            {"kind": "fanout-parallel",
             "raw": f"{a.artifact_rel_dir}/raw/fanout.stdout.txt"},
            {"kind": "summary",
             "raw": f"{a.artifact_rel_dir}/verification-summary.json"},
        ],
        "artifacts": artifacts, "checks_passed": len(checks),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
