#!/usr/bin/env python3
"""C09 slice verifier."""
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
OTHER = PRODUCT / "tests" / "integration" / "fixtures" / "other-plugin"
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
            raise RuntimeError(f"C09_CHECK_FAILED:{name}:{detail}")

    p = run(raw, "pytest", [sys.executable, "-m", "pytest", "-q",
                            "tests/integration/test_c09.py"])
    ok("pytest", p.returncode == 0, p.stderr[-300:] or p.stdout[-300:])

    p = run(raw, "coexistence", [
        sys.executable, str(CLI), "coexistence-check",
        "--ckrs-root", str(PRODUCT), "--plugin-root", str(OTHER),
        "--out", str(art / "coexist")])
    b = json.loads(p.stdout) if p.returncode == 0 else {}
    r = b.get("result") or {}
    ok("coexist_clean",
       p.returncode == 0
       and r.get("status") == "FIXTURE_CONCORDANCE_ONLY_NOT_HOST_VERIFIED"
       and r.get("host_session_verified") is False
       and r.get("fixture_standalone_smoke_ok") is True
       and r.get("active_primary_workflows") == 0
       and r.get("plugin_files_unchanged") is True,
       f"status={r.get('status')}")

    p = run(raw, "independence", [
        sys.executable, str(CLI), "independence-check",
        "--out", str(art / "independence")])
    b = json.loads(p.stdout) if p.returncode == 0 else {}
    r = b.get("result") or {}
    ok("independence",
        p.returncode == 0 and r.get("status") == "INDEPENDENCE_VERIFIED_SMOKE_LIMITED"
        and r.get("full_workflow_verified") is False
       and r.get("pa_ases_runtime_required") is False
       and r.get("isolated_workflow_ok") is True,
       f"status={r.get('status')}")

    formal = Path(a.formal_root)
    p = run(raw, "dogfood_formal", [
        sys.executable, str(CLI), "dogfood-report", "--formal-root",
        str(formal), "--out", str(art / "dogfood")])
    b = json.loads(p.stdout) if p.returncode == 0 else {}
    r = b.get("result") or {}
    ok("dogfood_actual_formal",
       p.returncode == 0
       and r.get("dogfood_decision") == "DOGFOOD_ONLY_NO_PA_ASES_DIFF"
       and len(r.get("completed_task_checkpoints", [])) >= 8
       and r.get("pa_ases_upgraded") is False,
       f"tasks={len(r.get('completed_task_checkpoints', []))}")

    (art / "verification-summary.json").write_text(
        json.dumps({"schema_version": 1, "kind": "C09VerificationSummary",
                    "checks": checks}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    formal_res = Path(a.formal_root).resolve()
    artifacts = {}
    for pth in sorted(art.resolve().rglob("*")):
        if pth.is_file() and "__pycache__" not in pth.parts:
            artifacts[pth.relative_to(formal_res).as_posix()] = sha(pth)
    print(json.dumps({
        "ok": True, "task": "C09",
        "evidence": [
            {"kind": "pytest", "raw": f"{a.artifact_rel_dir}/raw/pytest.stdout.txt"},
            {"kind": "coexistence",
             "raw": f"{a.artifact_rel_dir}/raw/coexistence.stdout.txt"},
            {"kind": "independence",
             "raw": f"{a.artifact_rel_dir}/raw/independence.stdout.txt"},
            {"kind": "dogfood-formal",
             "raw": f"{a.artifact_rel_dir}/raw/dogfood_formal.stdout.txt"},
            {"kind": "summary",
             "raw": f"{a.artifact_rel_dir}/verification-summary.json"},
        ],
        "artifacts": artifacts, "checks_passed": len(checks),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
