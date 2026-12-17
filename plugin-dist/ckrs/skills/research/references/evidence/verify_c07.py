#!/usr/bin/env python3
"""C07 slice verifier."""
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
            raise RuntimeError(f"C07_CHECK_FAILED:{name}:{detail}")

    p = run(raw, "pytest", [sys.executable, "-m", "pytest", "-q",
                            "tests/evidence/test_c07.py"])
    ok("pytest", p.returncode == 0, p.stderr[-400:] or p.stdout[-400:])

    out = art / "quality"
    p = run(raw, "quality_eval", [sys.executable, str(CLI), "quality-eval",
                                  "--out", str(out)])
    body = json.loads(p.stdout) if p.returncode == 0 else {}
    r = body.get("result") or {}
    ev = (r.get("methods") or {}).get("ckrs_evidence") or {}
    ok("quality_benchmark",
       p.returncode == 0
       and r.get("status") == "FIXTURE_CONTRACT_ONLY"
       and r.get("eligible_for_required_positive") is False
       and r.get("evaluation_basis") ==
           "deterministic_fixture_contract_only_not_research_quality"
       and ev.get("correct_tasks") == 3 and ev.get("accuracy") == 1.0
       and r.get("resource_control_equal") is True
       and r.get("self_eval_used") is False,
       f"ev_accuracy={ev.get('accuracy')}")
    ok("quality_raw", (out / "quality-result.json").is_file(),
       "quality-result.json")
    js = PRODUCT / "schemas" / "evidence.schema.json"
    ok("schemas_present", js.is_file(), "evidence schema")

    (art / "verification-summary.json").write_text(
        json.dumps({"schema_version": 1, "kind": "C07VerificationSummary",
                    "checks": checks}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    formal = Path(a.formal_root).resolve()
    artifacts = {}
    for pth in sorted(art.resolve().rglob("*")):
        if pth.is_file() and "__pycache__" not in pth.parts:
            artifacts[pth.relative_to(formal).as_posix()] = sha(pth)
    print(json.dumps({
        "ok": True, "task": "C07",
        "evidence": [
            {"kind": "pytest", "raw": f"{a.artifact_rel_dir}/raw/pytest.stdout.txt"},
            {"kind": "quality-benchmark",
             "raw": f"{a.artifact_rel_dir}/raw/quality_eval.stdout.txt"},
            {"kind": "summary",
             "raw": f"{a.artifact_rel_dir}/verification-summary.json"},
        ],
        "artifacts": artifacts, "checks_passed": len(checks),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
