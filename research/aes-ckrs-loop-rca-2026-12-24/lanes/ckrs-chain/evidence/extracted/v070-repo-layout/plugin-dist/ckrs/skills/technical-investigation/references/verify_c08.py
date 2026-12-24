#!/usr/bin/env python3
"""C08 slice verifier."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[5]
CLI = PRODUCT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
FIX = PRODUCT / "tests" / "technical-investigation" / "fixtures"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(raw: Path, name: str, cmd, timeout=120):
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
            raise RuntimeError(f"C08_CHECK_FAILED:{name}:{detail}")

    p = run(raw, "pytest", [sys.executable, "-m", "pytest", "-q",
                            "tests/technical-investigation/test_c08.py"])
    ok("pytest", p.returncode == 0, p.stderr[-300:] or p.stdout[-300:])

    case = {
        "case_id": "c08-independent-verify",
        "project_name": "independent-project",
        "version": "v0.1.0",
        "project_path": str(FIX / "independent-project"),
        "repro": ["python", "repro.py"],
        "expected_failure_signature": "BUG_REPRODUCED",
        "hypotheses": [
            {"id": "H1", "statement": "negative limit not validated",
             "mutations": [{
                 "file": "src/parser.py",
                 "old": "    value = int(raw)\n    if value > max_limit:",
                 "new": "    value = int(raw)\n    if value <= 0:\n        raise ValueError(\"limit must be positive\")\n    if value > max_limit:",
             }]},
            {"id": "H2", "statement": "unrelated max clamp",
             "mutations": [{"file": "src/parser.py",
                            "old": "        return max_limit",
                            "new": "        return max_limit + 0"}]},
        ],
        "affected_tests": ["tests/test_boundary.py::test_negative_limit_is_rejected"],
    }
    case_path = art / "rca-case.json"
    case_path.write_text(json.dumps(case, indent=2), encoding="utf-8")
    p = run(raw, "rca", [sys.executable, str(CLI), "rca-investigate",
                         "--case", str(case_path), "--work-dir",
                         str(art / "rca-work"), "--out", str(art / "rca-out")])
    body = json.loads(p.stdout) if p.returncode == 0 else {}
    r = body.get("result") or {}
    ok("rca_confirmed",
       p.returncode == 0
       and r.get("root_cause_status") == "CONFIRMED_BY_DIFFERENTIAL_EXPERIMENT"
       and r.get("root_cause", {}).get("hypothesis_id") == "H1"
       and r.get("product_modified") is False,
       f"status={r.get('root_cause_status')}")
    ok("rca_oracle_regression",
       (r.get("regression") or {}).get("same_oracle") is True
       and (r.get("regression") or {}).get("fixed_exit") == 0,
       "same oracle regression handoff")

    p = run(raw, "rca_verify_fix", [
        sys.executable, str(CLI), "rca-verify-fix", "--case", str(case_path),
        "--hypothesis-id", "H1", "--work-dir", str(art / "rca-verify"),
        "--out", str(art / "rca-verify-out")])
    body = json.loads(p.stdout) if p.returncode == 0 else {}
    reg = body.get("result") or {}
    ok("rca_verify_isolated_fix",
       p.returncode == 0 and reg.get("same_oracle_regression_ok") is True
       and reg.get("original_unchanged") is True,
       f"oracle_exit={reg.get('oracle_exit')}")

    (art / "verification-summary.json").write_text(
        json.dumps({"schema_version": 1, "kind": "C08VerificationSummary",
                    "checks": checks}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    formal = Path(a.formal_root).resolve()
    artifacts = {}
    for pth in sorted(art.resolve().rglob("*")):
        if pth.is_file() and "__pycache__" not in pth.parts:
            artifacts[pth.relative_to(formal).as_posix()] = sha(pth)
    print(json.dumps({
        "ok": True, "task": "C08",
        "evidence": [
            {"kind": "pytest", "raw": f"{a.artifact_rel_dir}/raw/pytest.stdout.txt"},
            {"kind": "rca-confirmed",
             "raw": f"{a.artifact_rel_dir}/raw/rca.stdout.txt"},
            {"kind": "rca-fix-regression",
             "raw": f"{a.artifact_rel_dir}/raw/rca_verify_fix.stdout.txt"},
            {"kind": "summary",
             "raw": f"{a.artifact_rel_dir}/verification-summary.json"},
        ],
        "artifacts": artifacts, "checks_passed": len(checks),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
