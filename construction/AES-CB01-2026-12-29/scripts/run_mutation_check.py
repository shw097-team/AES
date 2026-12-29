#!/usr/bin/env python3
"""Mutation check: remove the harness checkpoint and prove the test turns red."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"
OUT = ROOM / "evidence" / "mutation"
WORK = OUT / "_work"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    if WORK.exists():
        resolved = WORK.resolve()
        room_resolved = ROOM.resolve()
        if not str(resolved).lower().startswith(str(room_resolved).lower()):
            raise SystemExit("unsafe mutation work path")
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    mutsrc = WORK / "src"
    shutil.copytree(
        AES / "src" / "aes",
        mutsrc / "aes",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
    )
    target = mutsrc / "aes" / "p2" / "repair_harness.py"
    original = target.read_text(encoding="utf-8")
    start = original.index("def _admission_decision(")
    end = original.index("\n\ndef run_harness_repair(", start)
    replacement = '''def _admission_decision(
    work_order_dir: str | Path,
    *,
    blocking_id: str,
    finding: dict[str, Any],
    strategy_class: str,
    deputy_ruling: dict[str, Any] | None,
    action_id: str | None,
) -> dict[str, Any]:
    """MUTATED: checkpoint removed; always allow."""
    return {
        "allowed": True,
        "blocking_id": blocking_id,
        "family_fingerprint": "0" * 64,
        "code": "MUTATED_CHECKPOINT_REMOVED",
        "reasons": [],
    }'''
    mutated = original[:start] + replacement + original[end:]
    target.write_text(mutated, encoding="utf-8", newline="\n")
    orig_sha = hashlib.sha256(
        (AES / "src" / "aes" / "p2" / "repair_harness.py").read_bytes()
    ).hexdigest()
    mut_sha = hashlib.sha256(target.read_bytes()).hexdigest()

    test_node = (
        "AES/tests/test_p2_circuit_breaker.py::"
        "test_real_harness_rejects_trip_and_does_not_invoke_action"
    )
    base_env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    mut_env = {
        **base_env,
        "PYTHONPATH": str(mutsrc),
    }
    red_cp = subprocess.run(
        [
            sys.executable, "-B", "-m", "pytest",
            "-o", "addopts=", "-o", f"pythonpath={mutsrc}",
            "-p", "no:cacheprovider", "-q", test_node,
        ],
        cwd=str(WS), env=mut_env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180,
    )
    (OUT / "MUTATION-RED.log").write_text(
        red_cp.stdout + "\n--- STDERR ---\n" + red_cp.stderr,
        encoding="utf-8", newline="\n",
    )

    green_env = {
        **base_env,
        "PYTHONPATH": str(AES / "src"),
    }
    green_cp = subprocess.run(
        [
            sys.executable, "-B", "-m", "pytest",
            "-o", "addopts=", "-p", "no:cacheprovider", "-q", test_node,
        ],
        cwd=str(WS), env=green_env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180,
    )
    (OUT / "MUTATION-GREEN.log").write_text(
        green_cp.stdout + "\n--- STDERR ---\n" + green_cp.stderr,
        encoding="utf-8", newline="\n",
    )
    shutil.rmtree(WORK)
    receipt = {
        "schema_version": 1,
        "kind": "AES_CB01_MUTATION_RED_GREEN_RECEIPT",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ticket": "AES-CB01-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "mutation": "replace _admission_decision body with allow-all in a temporary copy of src/aes",
        "path": "AES/src/aes/p2/repair_harness.py",
        "original_sha256": orig_sha,
        "mutated_sha256": mut_sha,
        "red_exit_code": red_cp.returncode,
        "green_exit_code": green_cp.returncode,
        "mutation_red": red_cp.returncode != 0,
        "restore_green": green_cp.returncode == 0,
        "red_log": "evidence/mutation/MUTATION-RED.log",
        "green_log": "evidence/mutation/MUTATION-GREEN.log",
        "ok": red_cp.returncode != 0 and green_cp.returncode == 0,
    }
    receipt["receipt_digest"] = hashlib.sha256(
        json.dumps(
            receipt, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()
    (OUT / "MUTATION-RECEIPT.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
