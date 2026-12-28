#!/usr/bin/env python3
"""T04: L1 thin coordination projection delete/rebuild consistency test."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

L1L2 = C.L1L2_DIR
PROJECTION = L1L2 / "projection"
PY = sys.executable


def run_l1(args: list[str]) -> dict[str, Any]:
    t0 = time.perf_counter()
    p = subprocess.run([PY, "-B", str(L1L2 / "l1l2.py")] + args, cwd=str(C.AES_ROOT),
                       capture_output=True, text=True, timeout=120)
    dur = round(time.perf_counter() - t0, 3)
    try:
        doc = json.loads(p.stdout)
    except Exception:
        doc = None
    return {"args": args, "exit_code": p.returncode, "duration_s": dur, "parsed": doc,
            "stdout_sha256": C.sha256_text(p.stdout), "stderr_sha256": C.sha256_text(p.stderr)}


def projection_files() -> dict[str, str]:
    if not PROJECTION.is_dir():
        return {}
    return {
        p.name: C.sha256_file(p)
        for p in sorted(PROJECTION.iterdir())
        if p.is_file() and p.name in {"PROJECTION.jsonl", "CURRENT.json", "COORDINATION.md", "PROJECTION.digest.json"}
    }


def truth_probe() -> dict[str, Any]:
    events = C.own_segment_events()
    return {
        "shared_ledger_path": str(C.SHARED_LEDGER),
        "shared_ledger_sha256": C.sha256_file(C.SHARED_LEDGER) if C.SHARED_LEDGER.is_file() else None,
        "own_segment_event_count": len(events),
        "own_segment_head_digest": events[-1].get("event_digest") if events else None,
        "segment_verify_ok": C.verify_shared_segment(C.SHARED_LEDGER).get("ok"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.parse_args()
    ledger = str(C.SHARED_LEDGER)
    checks: list[dict[str, Any]] = []

    def chk(cid: str, ok: bool, detail: Any) -> bool:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})
        return bool(ok)

    build_before = run_l1(["project", "--ledger", ledger])
    verify_before = run_l1(["verify-projection", "--ledger", ledger])
    chk("projection_built_from_ledger", build_before["exit_code"] == 0 and build_before["parsed"].get("ok") is True,
        build_before["parsed"])
    chk("projection_verifies_before_delete", verify_before["exit_code"] == 0 and verify_before["parsed"].get("ok") is True,
        verify_before["parsed"])
    before_files = projection_files()
    before_digest = (verify_before["parsed"] or {}).get("expected_core_digest")
    before_truth = truth_probe()

    # Safe delete of our own projection layer only.
    target = PROJECTION.resolve()
    root = C.AES_ROOT.resolve()
    safe = str(target).lower().startswith(str(root).lower() + "\\fleet\\l1l2-lite\\")
    if not safe or target.name != "projection":
        raise SystemExit(f"unsafe projection path: {target}")
    if target.exists():
        shutil.rmtree(target)
    deleted = not target.exists()
    verify_after_delete = run_l1(["verify-projection", "--ledger", ledger])
    chk("projection_deleted", deleted, str(target))
    chk("verify_fails_when_projection_deleted",
        verify_after_delete["exit_code"] == 1 and (verify_after_delete["parsed"] or {}).get("ok") is False,
        verify_after_delete["parsed"])

    rebuild = run_l1(["project", "--ledger", ledger])
    verify_rebuilt = run_l1(["verify-projection", "--ledger", ledger])
    after_files = projection_files()
    after_digest = (verify_rebuilt["parsed"] or {}).get("expected_core_digest")
    after_truth = truth_probe()
    chk("projection_rebuilt", rebuild["exit_code"] == 0 and (rebuild["parsed"] or {}).get("ok") is True,
        rebuild["parsed"])
    chk("rebuilt_projection_verifies", verify_rebuilt["exit_code"] == 0 and (verify_rebuilt["parsed"] or {}).get("ok") is True,
        verify_rebuilt["parsed"])
    chk("core_digest_identical_after_delete_rebuild", before_digest == after_digest,
        {"before": before_digest, "after": after_digest})
    chk("projection_files_byte_identical", before_files == after_files,
        {"before": before_files, "after": after_files})
    chk("canonical_ledger_unchanged_by_projection_ops",
        before_truth["shared_ledger_sha256"] == after_truth["shared_ledger_sha256"]
        and before_truth["own_segment_event_count"] == after_truth["own_segment_event_count"]
        and before_truth["own_segment_head_digest"] == after_truth["own_segment_head_digest"],
        {"before": before_truth, "after": after_truth})
    chk("zero_truth_loss_probe", before_truth["own_segment_event_count"] >= 1 and before_truth["segment_verify_ok"] is True,
        before_truth)

    # Record the event after the delete/rebuild test, then keep current projection in sync.
    C.append_shared_event("T04_L1_REBUILD_VERIFIED", {
        "core_digest_before": before_digest,
        "core_digest_after": after_digest,
        "byte_identical": before_files == after_files,
        "canonical_ledger_unchanged": before_truth["shared_ledger_sha256"] == after_truth["shared_ledger_sha256"],
        "event_count_at_test": before_truth["own_segment_event_count"],
    }, task_id="T04")
    final_project = run_l1(["project", "--ledger", ledger])
    final_verify = run_l1(["verify-projection", "--ledger", ledger])
    final_digest = (final_verify["parsed"] or {}).get("expected_core_digest")
    chk("projection_resynced_after_t04_event",
        final_project["exit_code"] == 0 and final_verify["exit_code"] == 0,
        {"final_core_digest": final_digest})

    ok = all(c["ok"] for c in checks)
    receipt = {
        "schema": "SWNF_L1_REBUILD_TEST_RECEIPT_V1",
        "task_id": "T04",
        "created_at_utc": C.utc_now(),
        "status": "PASS_DELETE_REBUILD_ZERO_TRUTH_LOSS" if ok else "FAIL_OR_UNVERIFIED",
        "ok": ok,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "checks": checks,
        "projection_dir": str(PROJECTION),
        "core_digest_before_delete": before_digest,
        "core_digest_after_rebuild": after_digest,
        "final_core_digest_after_t04_event": final_digest,
        "projection_files_before": before_files,
        "projection_files_after": after_files,
        "truth_probe_before": before_truth,
        "truth_probe_after": after_truth,
        "test_runs": {
            "build_before": build_before,
            "verify_before": verify_before,
            "verify_after_delete": verify_after_delete,
            "rebuild": rebuild,
            "verify_rebuilt": verify_rebuilt,
            "final_project": final_project,
            "final_verify": final_verify,
        },
        "projection_is_truth": False,
        "ledger_wins_on_conflict": True,
        "deleting_projection_loses_zero_truth": True if ok else False,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out = C.EVIDENCE / "T04" / "L1-REBUILD-TEST.json"
    C.write_json(out, receipt)
    C.write_json(C.EVIDENCE / "T04" / "T04-TASK-RECEIPT.json", receipt)
    C.append_shared_event("T04_TASK_RECEIPT", {
        "status": receipt["status"],
        "ok": ok,
        "receipt_sha256": C.sha256_file(out),
        "core_digest": final_digest,
    }, task_id="T04")
    run_l1(["project", "--ledger", ledger])
    run_l1(["verify-projection", "--ledger", ledger])
    print(json.dumps({
        "ok": ok,
        "status": receipt["status"],
        "checks_passed": receipt["checks_passed"],
        "checks_total": receipt["checks_total"],
        "failed": [c for c in checks if not c["ok"]],
        "core_digest_before": before_digest,
        "core_digest_after": after_digest,
        "final_core_digest": final_digest,
        "receipt": str(out),
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
