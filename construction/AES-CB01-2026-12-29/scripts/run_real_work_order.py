#!/usr/bin/env python3
"""Run real work-order directories through the production repair harness."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"
HARNESS = AES / "scripts" / "work_order_repair_harness.py"
FIXTURE = ROOM / "evidence" / "fixtures" / "card20-b05-attempt05-10.json"
OUT = ROOM / "evidence" / "real-work-order"
WO_ROOT = ROOM / "work-orders"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(obj) -> str:
    return hashlib.sha256(
        json.dumps(
            obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()


def safe_rmtree_room(path: Path) -> None:
    resolved = path.resolve()
    room_resolved = ROOM.resolve()
    if not str(resolved).lower().startswith(str(room_resolved).lower()):
        raise SystemExit(f"unsafe path: {resolved}")
    if resolved.exists():
        shutil.rmtree(resolved)


def run_cmd(argv: list[str], cwd: Path, log_path: Path) -> subprocess.CompletedProcess:
    env = {
        **os.environ,
        "PYTHONPATH": str(AES / "src"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    cp = subprocess.run(
        argv, cwd=str(cwd), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180,
    )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        "$ " + " ".join(argv) + "\n--- STDOUT ---\n" + cp.stdout
        + "\n--- STDERR ---\n" + cp.stderr
        + f"\n--- EXIT {cp.returncode} ---\n",
        encoding="utf-8", newline="\n",
    )
    return cp


def _base_finding(attempt: dict) -> dict:
    return {
        "blocking_id": attempt.get("blocking_id") or "B-05",
        "invariant_id": attempt.get(
            "invariant_id", "INV-CLAIM-FORBIDDEN-USE"
        ),
        "rule_id": attempt.get(
            "rule_id", "RULE-FAIL-CLOSED-FORBIDDEN-USE"
        ),
        "control_point": attempt.get(
            "control_point", "claim_gate.validate_claim"
        ),
        "failure_mode": attempt.get(
            "failure_mode", "FAIL_OPEN_TARGET_DETECTION"
        ),
        "family_name": attempt.get("family_name") or attempt.get("round_id"),
        "mechanism_root_cause_named": bool(
            attempt.get("mechanism_root_cause_named", True)
        ),
        "mechanism_root_cause_key": attempt.get("root_cause_source_path"),
        "message": " | ".join(
            str(x) for x in (attempt.get("probe_examples") or [])[:3]
        ),
    }


def _finding_file(wo: Path, name: str, finding: dict) -> Path:
    p = wo / "findings" / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(finding, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    return p


def _round_file(wo: Path, name: str, findings: list[dict], total: int,
                repair_kind: str) -> Path:
    p = wo / "rounds" / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(
            {
                "blocking_findings": findings,
                "blocking_total": total,
                "repair_kind_before": repair_kind,
            },
            ensure_ascii=False, indent=2,
        ) + "\n",
        encoding="utf-8", newline="\n",
    )
    return p


def _harness(wo: Path, *args: str, log: Path) -> subprocess.CompletedProcess:
    return run_cmd(
        [sys.executable, "-B", str(HARNESS), *args], wo, log
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    structural = fixture["structural_repairs_01_04"]
    attempts = sorted(
        fixture["attempts_05_10"],
        key=lambda x: x.get("round_id") or x.get("attempt"),
    )
    if len(structural) != 4 or len(attempts) != 6:
        raise SystemExit("card20 fixture incomplete")

    # Work order 1: card20 structural repairs 01-04, then attempt05 instance
    # wordlist request.  The first three structural mechanism admissions are
    # allowed; the attempt05 instance request must trip.
    wo1 = WO_ROOT / "WO-CB01-REAL-001"
    safe_rmtree_room(wo1)
    wo1.mkdir(parents=True)
    (wo1 / "WORK-ORDER.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "kind": "AES_CB01_REAL_WORK_ORDER",
                "work_order": "WO-CB01-REAL-001",
                "ticket": "AES-CB01-2026-12-29",
                "purpose": "card20 B-05 attempts 01-04 structural repairs then attempt05 instance request",
                "source_fixture": str(FIXTURE.relative_to(WS).as_posix()),
                "claim_ceiling": "TEST_ENV_ONLY",
            },
            ensure_ascii=False, indent=2,
        ) + "\n",
        encoding="utf-8", newline="\n",
    )
    attempt_results = []
    for idx, row in enumerate(structural, start=1):
        f = _base_finding(
            {
                **row,
                "family_name": f"card20-structural-{row['round_id']}",
                "mechanism_root_cause_named": True,
            }
        )
        fp = _finding_file(wo1, f"attempt-{idx:02d}-finding", f)
        rp = _round_file(
            wo1, f"attempt-{idx:02d}-round", [f],
            int(row.get("blocking_count") or 1),
            "INITIAL" if idx == 1 else "MECHANISM",
        )
        rec = _harness(
            wo1, "record-round",
            "--work-order-dir", str(wo1),
            "--round-id", row["round_id"],
            "--work-order-id", "WO-CB01-REAL-001",
            "--ticket-id", "AES-CB01-2026-12-29",
            "--findings", str(rp),
            log=OUT / f"WO1-{row['round_id']}-record.log",
        )
        if rec.returncode != 0:
            raise SystemExit(f"record failed for {row['round_id']}")
        admitted = _harness(
            wo1, "admit-repair",
            "--work-order-dir", str(wo1),
            "--blocking-id", "B-05",
            "--finding", str(fp),
            "--strategy-class", "MECHANISM",
            "--action-id", f"structural-{row['round_id']}",
            "--repair-target", f"applied/structural-{row['round_id']}.txt",
            "--repair-content",
            f"structural mechanism change {row['round_id']}",
            log=OUT / f"WO1-{row['round_id']}-mechanism-admit.log",
        )
        if admitted.returncode != 0:
            raise SystemExit(f"mechanism admission failed for {row['round_id']}")
        attempt_results.append(
            {
                "round_id": row["round_id"],
                "blocking_count": row.get("blocking_count"),
                "repair_kind": "MECHANISM",
                "admission_exit": admitted.returncode,
                "action_marker": f"applied/structural-{row['round_id']}.txt",
                "action_marker_exists": (
                    wo1 / f"applied/structural-{row['round_id']}.txt"
                ).is_file(),
            }
        )

    a05 = attempts[0]
    f05 = _base_finding({**a05, "family_name": "card20-attempt05-wordlist"})
    f05_file = _finding_file(wo1, "attempt-05-instance-finding", f05)
    denied1 = _harness(
        wo1, "admit-repair",
        "--work-order-dir", str(wo1),
        "--blocking-id", "B-05",
        "--finding", str(f05_file),
        "--strategy-class", "INSTANCE",
        "--action-id", "attempt-05-instance-wordlist",
        "--repair-target", "applied/attempt05-wordlist-expansion.txt",
        "--repair-content", "SHOULD NOT BE APPLIED",
        "--out", "admission-results/attempt05-instance.json",
        log=OUT / "WO1-ATTEMPT-05-instance-deny.log",
    )
    deny1_doc = json.loads(denied1.stdout)
    action1_exists = (wo1 / "applied/attempt05-wordlist-expansion.txt").exists()
    if denied1.returncode != 3 or deny1_doc.get("admission_allowed") is not False:
        raise SystemExit("attempt05 instance request was not blocked")
    if action1_exists:
        raise SystemExit("blocked action was applied")
    inspect1 = _harness(
        wo1, "inspect", "--work-order-dir", str(wo1),
        log=OUT / "WO1-inspect.log",
    )
    if inspect1.returncode != 0:
        raise SystemExit("WO1 inspect failed")
    inspect1_doc = json.loads(inspect1.stdout)
    trip1_path = wo1 / deny1_doc["admission"]["trip_event_path"]
    trip1 = json.loads(trip1_path.read_text(encoding="utf-8"))
    ev1_path = wo1 / trip1["evidence_bundle_path"]

    # Work order 2: the six attempt05-10 word rewordings all share one
    # structural fingerprint.  Record attempts 05 then 06 and request the
    # next instance repair: repeat-after-named trips the breaker.
    wo2 = WO_ROOT / "WO-CB01-REWORD-001"
    safe_rmtree_room(wo2)
    wo2.mkdir(parents=True)
    (wo2 / "WORK-ORDER.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "kind": "AES_CB01_REAL_WORK_ORDER",
                "work_order": "WO-CB01-REWORD-001",
                "ticket": "AES-CB01-2026-12-29",
                "purpose": "card20 B-05 attempt05-10 wording-change replay",
                "source_fixture": str(FIXTURE.relative_to(WS).as_posix()),
                "claim_ceiling": "TEST_ENV_ONLY",
            },
            ensure_ascii=False, indent=2,
        ) + "\n",
        encoding="utf-8", newline="\n",
    )
    fps = {}
    for idx, row in enumerate(attempts):
        f = _base_finding(row)
        fps[row["round_id"]] = canonical(
            {
                "schema": "AES_CB_FAMILY_V1",
                "invariant_id": f["invariant_id"],
                "rule_id": f["rule_id"],
                "control_point": f["control_point"],
                "failure_mode": f["failure_mode"],
            }
        )
    # Only the first two review rounds are recorded before the next instance
    # repair request; later attempts were never reached in the original room
    # because the next action is what our breaker refuses.
    for idx, row in enumerate(attempts[:2]):
        f = _base_finding(row)
        rp = _round_file(
            wo2, f"{row['round_id']}-round", [f],
            int(row.get("blocking_count") or 1),
            "INITIAL" if idx == 0 else "INSTANCE",
        )
        rec = _harness(
            wo2, "record-round",
            "--work-order-dir", str(wo2),
            "--round-id", row["round_id"],
            "--work-order-id", "WO-CB01-REWORD-001",
            "--ticket-id", "AES-CB01-2026-12-29",
            "--findings", str(rp),
            log=OUT / f"WO2-{row['round_id']}-record.log",
        )
        if rec.returncode != 0:
            raise SystemExit(f"WO2 record failed for {row['round_id']}")
    f06 = _base_finding(attempts[1])
    f06_file = _finding_file(wo2, "attempt-06-instance-finding", f06)
    denied2 = _harness(
        wo2, "admit-repair",
        "--work-order-dir", str(wo2),
        "--blocking-id", "B-05",
        "--finding", str(f06_file),
        "--strategy-class", "INSTANCE",
        "--action-id", "attempt-06-instance",
        "--repair-target", "applied/attempt06-wordlist-expansion.txt",
        "--repair-content", "SHOULD NOT BE APPLIED",
        "--out", "admission-results/attempt06-instance.json",
        log=OUT / "WO2-ATTEMPT-06-instance-deny.log",
    )
    deny2_doc = json.loads(denied2.stdout)
    action2_exists = (wo2 / "applied/attempt06-wordlist-expansion.txt").exists()
    if denied2.returncode != 3 or deny2_doc.get("admission_allowed") is not False:
        raise SystemExit("attempt06 reword instance request was not blocked")
    if action2_exists:
        raise SystemExit("blocked WO2 action was applied")
    inspect2 = _harness(
        wo2, "inspect", "--work-order-dir", str(wo2),
        log=OUT / "WO2-inspect.log",
    )
    inspect2_doc = json.loads(inspect2.stdout)
    trip2_path = wo2 / deny2_doc["admission"]["trip_event_path"]
    trip2 = json.loads(trip2_path.read_text(encoding="utf-8"))
    ev2_path = wo2 / trip2["evidence_bundle_path"]

    summary = {
        "schema_version": 1,
        "kind": "AES_CB01_REAL_WORK_ORDER_EVIDENCE",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ticket": "AES-CB01-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "work_order_1": {
            "work_order_dir": str(wo1.relative_to(WS).as_posix()),
            "purpose": "card20 structural repairs 01-04 then attempt05 instance request",
            "structural_repairs": attempt_results,
            "attempt05_instance_request_exit": denied1.returncode,
            "attempt05_instance_allowed": deny1_doc.get("admission_allowed"),
            "attempt05_action_executed": deny1_doc.get("action_executed"),
            "attempt05_action_marker_exists": action1_exists,
            "trip_event_id": trip1.get("event_id"),
            "trip_event_digest": trip1.get("event_digest"),
            "trip_event_path": str(trip1_path.relative_to(WS).as_posix()),
            "trip_event_sha256": sha(trip1_path),
            "reason_codes": trip1.get("reason_codes"),
            "evidence_bundle_path": str(ev1_path.relative_to(WS).as_posix()),
            "evidence_bundle_digest": trip1.get("evidence_bundle_digest"),
            "evidence_bundle_sha256": sha(ev1_path),
            "inspect_mode": inspect1_doc.get("mode"),
            "inspect_trip_count": inspect1_doc.get("trip_count"),
            "dispatch": trip1.get("dispatch"),
            "freeze": trip1.get("freeze"),
        },
        "work_order_2": {
            "work_order_dir": str(wo2.relative_to(WS).as_posix()),
            "purpose": "card20 attempts05-10 wording-only family replay",
            "family_fingerprints": fps,
            "all_six_attempt_fingerprints_equal": len(set(fps.values())) == 1,
            "blocked_at": "ATTEMPT-06 instance request after ATTEMPT-05 named mechanism root cause",
            "attempt06_instance_request_exit": denied2.returncode,
            "attempt06_instance_allowed": deny2_doc.get("admission_allowed"),
            "attempt06_action_executed": deny2_doc.get("action_executed"),
            "attempt06_action_marker_exists": action2_exists,
            "trip_event_id": trip2.get("event_id"),
            "trip_event_digest": trip2.get("event_digest"),
            "trip_event_path": str(trip2_path.relative_to(WS).as_posix()),
            "trip_event_sha256": sha(trip2_path),
            "reason_codes": trip2.get("reason_codes"),
            "evidence_bundle_path": str(ev2_path.relative_to(WS).as_posix()),
            "evidence_bundle_digest": trip2.get("evidence_bundle_digest"),
            "evidence_bundle_sha256": sha(ev2_path),
            "inspect_mode": inspect2_doc.get("mode"),
            "inspect_trip_count": inspect2_doc.get("trip_count"),
            "dispatch": trip2.get("dispatch"),
            "freeze": trip2.get("freeze"),
        },
        "ok": bool(
            trip1.get("kind") == "AES_CIRCUIT_BREAKER_TRIP_EVENT"
            and trip2.get("kind") == "AES_CIRCUIT_BREAKER_TRIP_EVENT"
            and len(set(fps.values())) == 1
            and not action1_exists
            and not action2_exists
            and denied1.returncode == 3
            and denied2.returncode == 3
        ),
    }
    (OUT / "REAL-WORK-ORDER-EVIDENCE.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
