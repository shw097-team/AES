#!/usr/bin/env python3
"""Revert-patch mutation checks: each patch disabled => targeted tests must RED."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json  # noqa: E402

WS = Path(__file__).resolve().parents[2]
AES = WS / "AES"
CARD = WS / "CARD21-B-LEDGER-2026-12-29"


def mutate_source(path: Path, anchor_fn: str, anchor_line: str, injection: str) -> bytes:
    original = path.read_bytes()
    s = original.decode("utf-8")
    idx = s.index(anchor_fn)
    pos = s.index(anchor_line, idx)
    s = s[:pos] + injection + s[pos:]
    path.write_bytes(s.encode("utf-8"))
    return original


def run_test(test_file: str, log_name: str) -> int:
    py = sys.executable
    env = dict(os.environ)
    env["PYTHONPATH"] = str(AES / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    cp = subprocess.run(
        [py, "-B", "-m", "pytest", "-q", "-o", "addopts=", "-p", "no:cacheprovider",
         test_file],
        cwd=str(AES), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=600,
    )
    (CARD / "verification" / log_name).write_text(
        cp.stdout + "\n---STDERR---\n" + cp.stderr,
        encoding="utf-8", newline="\n")
    return cp.returncode


def main() -> int:
    cases = [
        {
            "case": "visibility_guard_disabled",
            "path": AES / "src/aes/r21/policy_engine.py",
            "anchor_fn": "def _remote_push_hold(",
            "anchor_line": '    cid = matched["class_id"]',
            "injection": "    return None  # CARD21 MUTATION\n",
            "test_file": "tests/test_c21_policy_visibility_matrix.py",
            "mut_log": "MUTATION-visibility-RED.log",
            "restore_log": "MUTATION-visibility-GREEN.log",
        },
        {
            "case": "guardian_verifier_disabled",
            "path": AES / "src/aes/r21/policy_runtime.py",
            "anchor_fn": "def _validate_guardian_review(",
            "anchor_line": "    if not isinstance(review, dict):",
            "injection": "    return True, \"PASS\"  # CARD21 MUTATION\n",
            "test_file": "tests/test_c21_guardian_forgery.py",
            "mut_log": "MUTATION-guardian-RED.log",
            "restore_log": "MUTATION-guardian-GREEN.log",
        },
        {
            "case": "r1a1_evidence_binding_disabled",
            "path": AES / "src/aes/p2/tuned.py",
            "anchor_fn": "def _bind_tuned_evidence(",
            "anchor_line": "    errors: list[str] = []",
            "injection": "    return []  # CARD21 MUTATION\n",
            "test_file": "tests/test_c21_r1a1_forgery.py",
            "mut_log": "MUTATION-r1a1-RED.log",
            "restore_log": "MUTATION-r1a1-GREEN.log",
        },
    ]
    results = []
    all_red = True
    all_green = True
    for c in cases:
        p = c["path"]
        before_sha = sha256_file(p)
        original = mutate_source(p, c["anchor_fn"], c["anchor_line"], c["injection"])
        try:
            red_rc = run_test(c["test_file"], c["mut_log"])
        finally:
            p.write_bytes(original)
        after_restore_sha = sha256_file(p)
        green_rc = run_test(c["test_file"], c["restore_log"])
        red_ok = red_rc != 0
        green_ok = green_rc == 0 and before_sha == after_restore_sha
        all_red = all_red and red_ok
        all_green = all_green and green_ok
        results.append({
            "case": c["case"],
            "path": p.relative_to(WS).as_posix(),
            "original_sha256": before_sha,
            "restored_sha256": after_restore_sha,
            "restore_ok": before_sha == after_restore_sha,
            "mutation_test_exit": red_rc,
            "mutation_red": red_ok,
            "mutation_log": "CARD21-B-LEDGER-2026-12-29/verification/" + c["mut_log"],
            "restore_test_exit": green_rc,
            "restore_green": green_rc == 0,
            "restore_log": "CARD21-B-LEDGER-2026-12-29/verification/" + c["restore_log"],
        })
    receipt = {
        "schema_version": 1,
        "kind": "CARD21_MUTATION_RED_RESTORE_GREEN_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "cases": results,
        "mutation_red": all_red,
        "restored_green": all_green,
        "ok": all_red and all_green,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    write_json(CARD / "PATCH-BASE-MUTATION-RECEIPT.json", receipt)
    print(json.dumps({
        "ok": receipt["ok"], "mutation_red": all_red,
        "restored_green": all_green,
        "cases": [{k: r[k] for k in ("case", "mutation_test_exit", "restore_test_exit")}
                  for r in results],
    }, ensure_ascii=False, indent=2))
    return 0 if receipt["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
