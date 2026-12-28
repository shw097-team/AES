#!/usr/bin/env python3
"""Run pytest and emit a real per-node execution receipt with raw log hash."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "src",):
    if p.is_dir() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from aes.r23.validator import (INHERITED_COVERAGE, canonical_digest,
                               parse_pytest_log, sha256_file)
from aes import full_scope


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--out", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--counts-json", default=None)
    ap.add_argument("tests", nargs="+")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    out = Path(args.out).resolve()
    log_path = Path(args.log).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    basetemp = Path(tempfile.mkdtemp(prefix="aes_r23_pytest_"))
    cmd = [
        sys.executable, "-B", "-m", "pytest", "-o", "addopts=",
        "--durations=0", "-p", "no:cacheprovider",
        "--basetemp", str(basetemp), "-vv", *args.tests,
    ]
    env = os.environ.copy()
    env.update({
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "PYTHONPATH": os.pathsep.join(
            [str(root / "src"), str(root)] +
            ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else [])),
    })
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    proc = subprocess.run(
        cmd, cwd=str(root), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    raw = proc.stdout + proc.stderr
    log_path.write_text(raw, encoding="utf-8", newline="\n")
    parsed = parse_pytest_log(raw)
    results = []
    for nodeid, outcome in sorted(parsed["outcomes"].items()):
        elapsed = parsed["durations"].get(nodeid)
        results.append({
            "nodeid": nodeid,
            "outcome": outcome,
            "elapsed_seconds": elapsed,
            "elapsed_source": ("pytest_durations_realtime"
                               if elapsed is not None else "NOT_MEASURED"),
        })
    r23_added_nodeids = {
        r["nodeid"] for r in results
        if r["nodeid"].startswith(("tests/test_r23_", "v1/tests/test_r23_"))
    }
    test_files: dict[str, dict] = {}
    for rel in sorted({r["nodeid"].split("::", 1)[0] for r in results}):
        p = root / rel
        if p.is_file():
            data = p.read_bytes()
            test_files[rel] = {
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
            }
        else:
            test_files[rel] = {"sha256": None, "bytes": None, "missing": True}
    base_counts = {
        "r22_wp_nodes": 43,
        "r22_new_ac_nodes": 126,
        "r22_unique_test_nodes": 234,
        "inherited_ac_total": 315,
        "inherited_coverage": INHERITED_COVERAGE,
        "overlap_counted_as_independent": False,
        "r23_added_test_nodes": len(r23_added_nodeids),
        "r23_unique_test_nodes": len(results),
    }
    if args.counts_json:
        base_counts.update(json.loads(Path(args.counts_json).read_text(encoding="utf-8")))
    subject_digest, subject_file_count = full_scope._subject_from_root(root)
    try:
        raw_ref = log_path.relative_to(root).as_posix()
    except ValueError:
        raw_ref = log_path.as_posix()
    receipt = {
        "schema_version": 1,
        "kind": "AES_R23_PYTEST_EXECUTION_RECEIPT",
        "timestamp": started,
        "command": cmd,
        "cwd": str(root),
        "env": {
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUTF8": "1",
            "PYTHONPATH": env["PYTHONPATH"],
        },
        "raw_log_ref": raw_ref,
        "log_sha256": sha256_file(log_path),
        "exit_code": proc.returncode,
        "candidate_subject_digest": subject_digest,
        "candidate_subject_file_count": subject_file_count,
        "runner": {
            "kind": "AES_R23_PYTEST_PROBE",
            "script_sha256": sha256_file(Path(__file__).resolve()),
            "python_executable": sys.executable,
            "python_version": platform.python_version(),
        },
        "runner_session_id": uuid.uuid4().hex,
        "results": results,
        "test_files": test_files,
        "result_count": len(results),
        "counts": base_counts,
        "summary": parsed["summary"],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    shutil.rmtree(basetemp, ignore_errors=True)
    print(json.dumps({
        "ok": proc.returncode == 0,
        "result_count": len(results),
        "summary": parsed["summary"],
        "receipt_digest": receipt["receipt_digest"],
        "out": out.as_posix(),
    }, ensure_ascii=False, indent=2))
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
