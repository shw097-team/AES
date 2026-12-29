#!/usr/bin/env python3
"""Static proof that AES has one repair-admission checkpoint and one action harness."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"
OUT = ROOM / "evidence" / "ENFORCEMENT-POINT-PROOF.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def py_files(root: Path) -> list[Path]:
    return sorted(
        p for p in root.rglob("*.py")
        if "__pycache__" not in p.parts and ".pytest_cache" not in p.parts
    )


def hits(root: Path, pattern: str) -> list[dict]:
    rx = re.compile(pattern)
    out = []
    for path in py_files(root):
        for lineno, line in enumerate(
            path.read_text(encoding="utf-8", errors="replace").splitlines(), 1
        ):
            if rx.search(line):
                out.append(
                    {
                        "file": path.relative_to(WS).as_posix(),
                        "line": lineno,
                        "text": line.strip(),
                    }
                )
    return out


def main() -> int:
    src = AES / "src"
    scripts = AES / "scripts"
    admit_hits = hits(src, r"\badmit_repair\(") + hits(scripts, r"\badmit_repair\(")
    allowed_admit = {
        "AES/src/aes/p2/circuit_breaker.py",
        "AES/src/aes/p2/repair_harness.py",
        "AES/src/aes/p2/p2_cli.py",
    }
    bad_admit = [h for h in admit_hits if h["file"] not in allowed_admit]

    record_hits = hits(src, r"\brecord_review_round\(") + hits(
        scripts, r"\brecord_review_round\("
    )
    allowed_record = {
        "AES/src/aes/p2/circuit_breaker.py",
        "AES/src/aes/p2/p1_wiring.py",
        "AES/src/aes/p2/p2_cli.py",
        "AES/scripts/work_order_repair_harness.py",
    }
    bad_record = [h for h in record_hits if h["file"] not in allowed_record]

    repair_target_hits = hits(src, r"repair[-_]target") + hits(
        scripts, r"repair[-_]target"
    )
    allowed_repair_target = {"AES/scripts/work_order_repair_harness.py"}
    bad_repair_target = [
        h for h in repair_target_hits if h["file"] not in allowed_repair_target
    ]

    write_bytes_hits = (
        hits(src, r"target\.write_bytes\(")
        + hits(scripts, r"target\.write_bytes\(")
    )
    bad_write = [
        h for h in write_bytes_hits
        if "repair" in h["file"].lower()
        and h["file"] not in allowed_repair_target
    ]

    harness = (src / "aes" / "p2" / "repair_harness.py").read_text(
        encoding="utf-8"
    )
    i_call = harness.index("admitted = _admission_decision(")
    i_if = harness.index("if allowed and action is not None:")
    i_action = harness.index("action_result = action()")
    order_ok = i_call < i_if < i_action

    script_text = (
        scripts / "work_order_repair_harness.py"
    ).read_text(encoding="utf-8")
    script_uses_harness = "harness.run_harness_repair(" in script_text
    script_does_not_call_admit_directly = "cb.admit_repair(" not in script_text

    p2_cli_text = (src / "aes" / "p2" / "p2_cli.py").read_text(
        encoding="utf-8"
    )
    p2_cli_does_not_execute_repairs = (
        "action=None" in p2_cli_text
        and "--repair-target" not in p2_cli_text
        and "target.write_bytes" not in p2_cli_text
        and "apply_patch" not in p2_cli_text
    )

    checks = {
        "admit_repair_calls_confined_to_allowlist": not bad_admit,
        "record_review_round_calls_confined_to_allowlist": not bad_record,
        "repair_target_only_in_harness_cli": not bad_repair_target,
        "repair_target_write_only_in_harness_cli": not bad_write,
        "harness_action_is_after_admission_decision": order_ok,
        "harness_cli_calls_run_harness_repair": script_uses_harness,
        "harness_cli_does_not_call_admit_repair_directly": (
            script_does_not_call_admit_directly
        ),
        "p2_cli_has_no_repair_action_executor": p2_cli_does_not_execute_repairs,
    }
    out = {
        "schema_version": 1,
        "kind": "AES_CB01_ENFORCEMENT_POINT_PROOF",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ticket": "AES-CB01-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "checkpoint": "AES/src/aes/p2/circuit_breaker.py::admit_repair",
        "action_wrapper": "AES/src/aes/p2/repair_harness.py::run_harness_repair",
        "real_cli_entry": "AES/scripts/work_order_repair_harness.py admit-repair",
        "checks": checks,
        "admit_repair_hits": admit_hits,
        "record_review_round_hits": record_hits,
        "repair_target_hits": repair_target_hits,
        "write_bytes_hits": write_bytes_hits,
        "bad_admit_hits": bad_admit,
        "bad_record_hits": bad_record,
        "bad_repair_target_hits": bad_repair_target,
        "bad_write_hits": bad_write,
        "file_sha256": {
            "AES/src/aes/p2/circuit_breaker.py": sha(
                src / "aes" / "p2" / "circuit_breaker.py"
            ),
            "AES/src/aes/p2/repair_harness.py": sha(
                src / "aes" / "p2" / "repair_harness.py"
            ),
            "AES/scripts/work_order_repair_harness.py": sha(
                scripts / "work_order_repair_harness.py"
            ),
        },
        "limitation": (
            "This proves there is no second AES control-plane repair action executor. "
            "It does not claim OS-level prevention of raw filesystem writes by a "
            "principal with direct write permission; claim ceiling remains TEST_ENV_ONLY."
        ),
        "ok": all(checks.values()),
    }
    out["proof_digest"] = hashlib.sha256(
        json.dumps(
            out, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
