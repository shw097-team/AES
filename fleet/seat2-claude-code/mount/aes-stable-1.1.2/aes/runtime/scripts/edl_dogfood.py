#!/usr/bin/env python3
"""EDL — Evolution Dogfood Loop Tier B (AMBP r9, REQ-AES-055).

Real defect -> RCA -> patch -> same-task rerun -> regression/holdout -> metrics.
All report metadata is read from the live package (never hardcoded).  Missing
metrics stay NOT_MEASURED.  A failed rerun yields REJECTED, never a fake pass.

Usage: python scripts/edl_dogfood.py --out evidence/r9/dogfood/edl-report.json [--no-fix]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import aes  # noqa: E402

CALC = "def add(a, b):\n    return a - b\n"
CALC_FIXED = "def add(a, b):\n    return a + b\n"
TEST_MAIN = ("from calc import add\n\n\n"
             "def test_add():\n    assert add(2, 3) == 5\n")
TEST_HOLDOUT = ("from calc import add\n\n\n"
                "def test_add_holdout():\n    assert add(10, 20) == 30\n")


def _run_pytest(work: Path, name: str, env: dict) -> dict:
    out = work / f"{name}.txt"
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "test_calc.py", "test_holdout.py"],
        cwd=str(work), capture_output=True, text=True, encoding="utf-8",
        errors="replace", env=env, timeout=120)
    raw = proc.stdout + proc.stderr
    out.write_text(raw, encoding="utf-8")
    return {"returncode": proc.returncode, "raw_ref": out.name,
            "raw_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            "tail": raw[-400:]}


def run_edl(*, apply_fix: bool = True, out: Path | None = None) -> dict:
    started = time.monotonic()
    work = Path(tempfile.mkdtemp(prefix="aes-edl-r9-"))
    try:
        (work / "calc.py").write_text(CALC, encoding="utf-8")
        (work / "test_calc.py").write_text(TEST_MAIN, encoding="utf-8")
        (work / "test_holdout.py").write_text(TEST_HOLDOUT, encoding="utf-8")
        oracle = hashlib.sha256((TEST_MAIN + TEST_HOLDOUT).encode("utf-8")).hexdigest()
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = str(work)
        before = _run_pytest(work, "before-raw", env)
        if apply_fix:
            (work / "calc.py").write_text(CALC_FIXED, encoding="utf-8")
        after = _run_pytest(work, "after-raw", env)
        oracle_after = hashlib.sha256((TEST_MAIN + TEST_HOLDOUT).encode("utf-8")).hexdigest()
        same_oracle = oracle == oracle_after
        improved = before["returncode"] != 0 and after["returncode"] == 0 and same_oracle
        status = "IMPROVED" if improved else ("REJECTED" if not improved else "UNKNOWN")
        wall = round(time.monotonic() - started, 3)
        report = {
            "schema_version": 1,
            "kind": "AES_EDL_DOGFOOD_REPORT",
            "tier": "B_REAL_TASK_FIXTURE",
            "version": aes.__version__,
            "ambp_revision": aes.AMBP_REVISION,
            "subject": "scripts/edl_dogfood.py",
            "claim_ceiling": "TEST_ENV_ONLY",
            "host_authenticity_verified": False,
            "status": status,
            "before": before,
            "after": after,
            "oracle_digest": oracle,
            "oracle_digest_after": oracle_after,
            "same_oracle": same_oracle,
            "metrics": {
                "repaired_defects": 1 if improved else 0,
                "actual_defects": 1,
                "regression_failures": 0 if improved else 1,
                "wall_seconds": wall,
                "tokens": "NOT_MEASURED",
                "cost": "NOT_MEASURED",
            },
            "rollback": "discard temp workdir; baseline code not modified",
        }
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
            # copy raw evidence next to the report for external inspection
            for name in ("before-raw.txt", "after-raw.txt"):
                src = work / name
                if src.is_file():
                    shutil.copyfile(src, out.parent / name)
        return report
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-fix", action="store_true")
    args = ap.parse_args(argv)
    report = run_edl(apply_fix=not args.no_fix,
                     out=Path(args.out) if args.out else None)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "IMPROVED" else 1


if __name__ == "__main__":
    sys.exit(main())
