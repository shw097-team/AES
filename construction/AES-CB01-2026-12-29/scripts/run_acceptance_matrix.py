#!/usr/bin/env python3
"""Run and package the circuit-breaker acceptance matrix (a)-(g)."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"
OUT = ROOM / "evidence" / "acceptance"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(argv: list[str], log: Path, *, env_extra: dict | None = None,
        cwd: Path = WS) -> subprocess.CompletedProcess:
    env = {
        **os.environ,
        "PYTHONPATH": str(AES / "src"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    if env_extra:
        env.update(env_extra)
    cp = subprocess.run(
        argv, cwd=str(cwd), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=600,
    )
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(
        "$ " + " ".join(argv) + "\n--- STDOUT ---\n" + cp.stdout
        + "\n--- STDERR ---\n" + cp.stderr
        + f"\n--- EXIT {cp.returncode} ---\n",
        encoding="utf-8", newline="\n",
    )
    return cp


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    test_file = str(AES / "tests" / "test_p2_circuit_breaker.py")
    items = {
        "a": {
            "title": "synthetic same-family failure sequence trips with reason",
            "pytest_expr": (
                "test_a_synthetic_same_family_sequence_trips_with_reason_and_event"
                " or test_mechanism_named_then_same_family_repeat_trips_on_first_recurrence"
            ),
        },
        "b": {
            "title": "card20 attempt05-10 rewording replay caught",
            "pytest_expr": "test_b_card20_attempt05_to_10_rewording_replay_is_caught",
        },
        "c": {
            "title": "healthy + card20 first four structural repairs do not false-trip",
            "pytest_expr": (
                "test_c_card20_first_four_structural_repairs_and_healthy_sequence_do_not_trip"
            ),
        },
        "d": {
            "title": "evaluator/state/lock fault fail-closed",
            "pytest_expr": "test_d_fail_closed_on_corrupt_missing_timeout_empty_and_lock",
        },
        "e": {
            "title": "persistent across sessions and readable from another room",
            "pytest_expr": "test_e_persistent_across_processes_and_cross_room_read",
        },
    }
    results = {}
    for key, spec in items.items():
        log = OUT / f"{key.upper()}-{spec['pytest_expr'][:0]}pytest.log"
        cp = run(
            [
                sys.executable, "-B", "-m", "pytest",
                "-o", "addopts=", "-p", "no:cacheprovider",
                "-q", "-vv", test_file, "-k", spec["pytest_expr"],
            ],
            log,
        )
        results[key] = {
            "title": spec["title"],
            "kind": "PYTEST_FAULT_INJECTION",
            "exit_code": cp.returncode,
            "log": str(log.relative_to(ROOM).as_posix()),
            "log_sha256": sha(log),
            "ok": cp.returncode == 0,
        }

    support_log = OUT / "SUPPORTING-pytest.log"
    cp = run(
        [
            sys.executable, "-B", "-m", "pytest",
            "-o", "addopts=", "-p", "no:cacheprovider", "-q",
            test_file,
        ],
        support_log,
    )
    supporting = {
        "title": "full circuit-breaker test file (including unlock/half-open/timeout)",
        "exit_code": cp.returncode,
        "log": str(support_log.relative_to(ROOM).as_posix()),
        "log_sha256": sha(support_log),
        "ok": cp.returncode == 0,
    }

    cli_log = OUT / "P1-GATE-p2-cli.log"
    cp = run(
        [sys.executable, "-B", "-m", "aes", "p2", "p1-gate",
         "--check", "all", "--root", "AES"],
        cli_log,
    )
    p1_gate = {
        "title": "P2 CLI self-check invokes the persistent breaker path",
        "exit_code": cp.returncode,
        "log": str(cli_log.relative_to(ROOM).as_posix()),
        "log_sha256": sha(cli_log),
        "ok": cp.returncode == 0,
    }

    mut_log = OUT / "MUTATION-runner.log"
    cp = run(
        [sys.executable, "-B",
         str(ROOM / "scripts" / "run_mutation_check.py")],
        mut_log,
    )
    mutation = {
        "title": "mutation: remove admission checkpoint -> test turns red",
        "exit_code": cp.returncode,
        "runner_log": str(mut_log.relative_to(ROOM).as_posix()),
        "runner_log_sha256": sha(mut_log),
        "receipt": "evidence/mutation/MUTATION-RECEIPT.json",
        "ok": cp.returncode == 0,
    }

    real_log = OUT / "REAL-WORK-ORDER-runner.log"
    cp = run(
        [sys.executable, "-B",
         str(ROOM / "scripts" / "run_real_work_order.py")],
        real_log,
    )
    real_work_order = {
        "title": "real work order via production repair harness emits trip event",
        "exit_code": cp.returncode,
        "runner_log": str(real_log.relative_to(ROOM).as_posix()),
        "runner_log_sha256": sha(real_log),
        "evidence": "evidence/real-work-order/REAL-WORK-ORDER-EVIDENCE.json",
        "ok": cp.returncode == 0,
    }
    results["f"] = mutation
    results["g"] = real_work_order

    matrix = {
        "schema_version": 1,
        "kind": "AES_CB01_ACCEPTANCE_MATRIX",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ticket": "AES-CB01-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "items": results,
        "supporting": supporting,
        "p2_cli_selfcheck": p1_gate,
        "all_ok": all(
            [results[k]["ok"] for k in "abcdefg"]
            + [supporting["ok"], p1_gate["ok"]]
        ),
        "note": ("(g) is the production work-order harness path, not the in-test selftest; "
                 "selftest green alone is never treated as wired evidence."),
    }
    matrix["matrix_digest"] = hashlib.sha256(
        json.dumps(
            matrix, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()
    (OUT / "ACCEPTANCE-MATRIX.json").write_text(
        json.dumps(matrix, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps(matrix, ensure_ascii=False, indent=2))
    return 0 if matrix["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
