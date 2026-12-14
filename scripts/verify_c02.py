#!/usr/bin/env python3
"""C02 slice verifier (run by plugin-dist/ckrs/scripts/ckrs_verify.py)."""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[1]
CLI = PRODUCT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
FIX = PRODUCT / "tests" / "knowledge-search" / "fixtures"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(raw, name, cmd, env_extra=None, timeout=90):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    env.update(env_extra or {})
    proc = subprocess.run(cmd, cwd=str(PRODUCT), env=env, capture_output=True,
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
    artifact_dir = Path(a.artifact_dir)
    raw = artifact_dir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"name": name, "ok": bool(cond), "detail": str(detail)})
        if not cond:
            raise RuntimeError(f"C02_CHECK_FAILED:{name}:{detail}")

    pytest_proc = run(raw, "pytest", [
        sys.executable, "-m", "pytest", "-q",
        "tests/knowledge-search/test_c02.py"])
    ok("pytest", pytest_proc.returncode == 0,
       pytest_proc.stderr[-300:] or pytest_proc.stdout[-300:])

    out = artifact_dir / "ledger"
    proc = run(raw, "search_roots9", [
        sys.executable, str(CLI), "search",
        "--registry", str(FIX / "roots-9.json"),
        "--query", "ORCHID-404", "--scope-id", "fixture-nine",
        "--out", str(out)])
    body = json.loads(proc.stdout) if proc.returncode == 0 else {}
    ledger = body.get("ledger") or {}
    families = {c["family"]: c for c in ledger.get("coverage", [])}
    ok("roots9_three_family",
       proc.returncode == 0 and len(ledger.get("roots", [])) == 9
       and all(families.get(f, {}).get("outcome") == "HIT"
               for f in ("knowledge", "memory", "web")),
       "9 roots and knowledge/memory/web HIT")
    ok("roots9_conflict_evidence",
       bool(ledger.get("conflicts"))
       and {"RED-17", "BLUE-29"} <= {
           v["value"] for v in ledger["conflicts"][0]["values"]}
       and len(ledger["conflicts"][0]["evidence_refs"]) >= 2,
       "explicit conflict values with locator refs")
    ok("roots9_no_unauthorized_leak",
       "FORBIDDEN-LEAK" not in proc.stdout
       and "WEB-LEAK" not in proc.stdout,
       "unauthorized root content absent")
    ok("query_ledger_raw",
       (out / "query-ledger.json").is_file()
       and (out / "roots-snapshot.json").is_file(),
       "raw ledgers persisted")

    att_out = artifact_dir / "attachment"
    proc = run(raw, "search_attachment", [
        sys.executable, str(CLI), "search",
        "--registry", str(FIX / "registry-attachments.json"),
        "--query", "SESSION-UNIQUE-843",
        "--attachment", str(FIX / "attachments" / "session_note.txt"),
        "--attachments-json", str(FIX / "attachments-manifest.json"),
        "--out", str(att_out)])
    body = json.loads(proc.stdout) if proc.returncode == 0 else {}
    atts = {x["id"]: x for x in body.get("ledger", {}).get("session_attachments", [])}
    ok("session_attachment",
       proc.returncode == 0
       and atts.get("session_note", {}).get("outcome") == "HIT"
       and atts.get("session_note", {}).get("locators", [{}])[0].get("line") == 2
       and atts.get("unmounted", {}).get("outcome") == "MISSING"
       and atts.get("missing", {}).get("outcome") == "MISSING"
       and atts.get("empty", {}).get("outcome") == "UNAVAILABLE",
       "HIT/MISSING/UNAVAILABLE distinct")

    scope_a = run(raw, "scope_alice", [
        sys.executable, str(CLI), "search",
        "--registry", str(FIX / "registry-alice.json"),
        "--query", "SCOPE-TOKEN-111", "--scope-id", "user-alice"])
    scope_b = run(raw, "scope_bob", [
        sys.executable, str(CLI), "search",
        "--registry", str(FIX / "registry-bob.json"),
        "--query", "SCOPE-TOKEN-111", "--scope-id", "user-bob"])
    ok("two_scope_isolation",
       scope_a.returncode == 0 and scope_b.returncode == 0
       and "ALICE-ANSWER" in scope_a.stdout
       and "BOB-ANSWER" not in scope_a.stdout
       and "BOB-ANSWER" in scope_b.stdout
       and "ALICE-ANSWER" not in scope_b.stdout,
       "two scoped runs isolated")

    (artifact_dir / "verification-summary.json").write_text(
        json.dumps({"schema_version": 1, "kind": "C02VerificationSummary",
                    "checks": checks}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    formal = Path(a.formal_root).resolve()
    artifacts = {}
    for p in sorted(artifact_dir.resolve().rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            artifacts[p.relative_to(formal).as_posix()] = sha(p)
    detail = {
        "ok": True, "task": "C02",
        "evidence": [
            {"kind": "pytest", "raw": f"{a.artifact_rel_dir}/raw/pytest.stdout.txt"},
            {"kind": "query-ledger",
             "raw": f"{a.artifact_rel_dir}/ledger/query-ledger.json"},
            {"kind": "attachment-proof",
             "raw": f"{a.artifact_rel_dir}/raw/search_attachment.stdout.txt"},
            {"kind": "scope-isolation",
             "raw": f"{a.artifact_rel_dir}/raw/scope_alice.stdout.txt"},
            {"kind": "summary",
             "raw": f"{a.artifact_rel_dir}/verification-summary.json"},
        ],
        "artifacts": artifacts,
        "checks_passed": len(checks),
    }
    print(json.dumps(detail, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
