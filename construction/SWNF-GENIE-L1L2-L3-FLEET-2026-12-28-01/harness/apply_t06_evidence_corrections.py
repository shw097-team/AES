#!/usr/bin/env python3
"""Apply additive evidence corrections discovered by independent review.

Original receipt bytes are preserved under revisions/*.v1.json; only the current
receipt is rewritten with an explicit revision marker, then a revision event is
appended to this ticket's own shared-ledger segment."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def append_revision_once(
    task_id: str,
    receipt_path: Path,
    archive_path: Path,
    old_sha: str,
    new_ref: dict[str, Any],
    reason: str,
) -> dict[str, Any]:
    event_type = f"{task_id}_TASK_RECEIPT_REVISION"
    existing = [ev for ev in C.own_segment_events() if ev.get("event_type") == event_type]
    payload = {
        "task_id": task_id,
        "supersedes_receipt_sha256": old_sha,
        "receipt_sha256": new_ref["sha256"],
        "receipt_bytes": new_ref["bytes"],
        "archived_original": {
            "path": str(archive_path),
            "sha256": C.sha256_file(archive_path),
        },
        "reason": reason,
        "revision": "R1",
        "claim_ceiling": C.CLAIM_CEILING,
    }
    if existing:
        return {"appended": False, "event": existing[-1], "payload": payload}
    ev = C.append_shared_event(event_type, payload, task_id=task_id)
    return {"appended": True, "event": ev, "payload": payload}


def main() -> int:
    results: dict[str, Any] = {}
    notes: dict[str, Any] = {
        "schema": "SWNF_T06_EVIDENCE_RIGOR_NOTES_V1",
        "created_at_utc": C.utc_now(),
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "disclosures": [],
    }

    # T00: correct the transient gap flag; the original v1 bytes stay archived.
    t00_path = C.EVIDENCE / "T00" / "T00-TASK-RECEIPT.json"
    t00_archive_dir = C.EVIDENCE / "T00" / "revisions"
    t00_archive = t00_archive_dir / "T00-TASK-RECEIPT.v1.json"
    t00 = C.read_json(t00_path)
    if not t00.get("revision"):
        t00_archive_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(t00_path, t00_archive)
        old_sha = C.sha256_file(t00_archive)
        t00["revision"] = "R1"
        t00["revised_at_utc"] = C.utc_now()
        t00["supersedes_receipt_sha256"] = old_sha
        t00["revision_reason"] = (
            "Correct transient_unsealed_gap_observed from false to true and record the "
            "21/24 -> 24/24 history; final readback remains 24/24 and first-show coverage is true."
        )
        t00["transient_unsealed_gap_observed"] = True
        t00["transient_gap_resolution"] = (
            "Observed at first readback (segment seq 1, 21/24; first-show and countersigns "
            "were not yet in the Seat 2 manifest); resolved by the concurrent Seat 2 additive "
            "reseal and fresh remote readback at segment seq 2 (24/24; first_show_in_manifest=true)."
        )
        C.write_json(t00_path, t00)
    t00_new = C.file_ref(t00_path)
    t00_old = t00.get("supersedes_receipt_sha256") or C.sha256_file(t00_archive)
    t00_ev = append_revision_once(
        "T00", t00_path, t00_archive, t00_old, t00_new,
        "Correct T00 receipt transient-gap semantics against ledger seq 1/2 history.",
    )
    results["T00"] = {"new": t00_new, "event": t00_ev}
    notes["disclosures"].append({
        "task_id": "T00",
        "issue": "T00 v1 receipt said transient_unsealed_gap_observed=false although shared-ledger seq 1 recorded 21/24 and first_show_in_manifest=false.",
        "resolution": "Additive R1 receipt correction plus archived v1; final readback remains 24/24. Historical disagreement entries in READBACK.json are superseded by top-level final fields and seq 2.",
    })

    # T01: rebind config validation artifact after revalidation on unchanged config.
    t01_path = C.EVIDENCE / "T01" / "T01-TASK-RECEIPT.json"
    t01_archive_dir = C.EVIDENCE / "T01" / "revisions"
    t01_archive = t01_archive_dir / "T01-TASK-RECEIPT.v1.json"
    validation_path = C.EVIDENCE / "T01" / "SEAT3-CONFIG-VALIDATION.json"
    validation = C.read_json(validation_path)
    val_ref = C.file_ref(validation_path)
    t01 = C.read_json(t01_path)
    if not t01.get("revision"):
        t01_archive_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(t01_path, t01_archive)
        old_sha = C.sha256_file(t01_archive)
        t01["revision"] = "R1"
        t01["revised_at_utc"] = C.utc_now()
        t01["supersedes_receipt_sha256"] = old_sha
        t01["revision_reason"] = (
            "Rebind config_validation artifact to the post-T01 revalidation run; "
            "Seat 3 config hash is unchanged and validation remains 27/27."
        )
        t01.setdefault("evidence", {})["config_validation"] = val_ref
        t01["config_validation_recheck"] = {
            "validated_at_utc": validation.get("validated_at_utc"),
            "checks_passed": validation.get("checks_passed"),
            "checks_total": validation.get("checks_total"),
            "config_sha256": validation.get("config_sha256"),
            "artifact_sha256": val_ref["sha256"],
            "post_t01_revalidation": True,
        }
        C.write_json(t01_path, t01)
    t01_new = C.file_ref(t01_path)
    t01_old = t01.get("supersedes_receipt_sha256") or C.sha256_file(t01_archive)
    t01_ev = append_revision_once(
        "T01", t01_path, t01_archive, t01_old, t01_new,
        "Rebind T01 receipt to post-T01 27/27 config validation artifact without changing the config.",
    )
    results["T01"] = {"new": t01_new, "event": t01_ev}
    notes["disclosures"].append({
        "task_id": "T01",
        "issue": "SEAT3-CONFIG-VALIDATION.json was revalidated after T01 receipt completion, drifting its hash from the v1 receipt binding.",
        "resolution": "Rebound hash in R1 receipt to current 27/27 validation artifact; archived v1; config hash unchanged. T6 C2 remained UNVERIFIED because the external MANIFEST path was outside the permitted read surface; overall verdict was FINDINGS_PRESENT (C1/C3 SUPPORTED).",
        "t6_c2_verdict": "UNVERIFIED",
        "t6_overall_verdict": "FINDINGS_PRESENT",
    })

    notes["disclosures"].extend([
        {
            "task_id": "T02",
            "issue": "Orca comparison first attempt returned error_max_turns with max_turns=8.",
            "resolution": "Invalid attempt preserved under evidence/T02/seat2-orca-attempt1-invalid with RCA; rerun at max_turns=20 was VALID and is the final receipt binding.",
        },
        {
            "task_id": "T03",
            "issue": "Earlier dogfood ledger attempts seq 14 and 16 were UNVERIFIED_OR_FAILED before final seq 18; L2 unittest output is on stderr while l2-tests.out.txt is empty.",
            "resolution": "Final state is DOGFOOD_FLOW_COMPLETED; T06 regression re-ran 14/14 L1/L2 tests green. Historical retries remain in the append-only ledger.",
        },
        {
            "task_id": "T04",
            "issue": "Legacy local predicate token PASS_DELETE_REBUILD_ZERO_TRUTH_LOSS contains the literal PASS_ prefix.",
            "resolution": "Treat as a local test label only; it is not a ticket-level PASS/CLOSED claim. T06 closeout remains UNVERIFIED.",
        },
        {
            "task_id": "T05",
            "issue": "Local predicate token PASS_WIRING_ONLY and an earlier runtime trial at 151925Z exist; the receipt binds the 160029Z trial.",
            "resolution": "Wiring-only trial remains not enabled (formal_l2_use_enabled=false); earlier trial is not evidence of enablement. PASS_WIRING_ONLY is a local predicate, not ticket-level PASS/CLOSED.",
        },
        {
            "task_id": "T06",
            "issue": "P1 clean handoff is still absent (latest P1-DELTA may have delta_ok=true, but P1 retains HOLD_PARTIAL_CONVERGENCE_DELIVERY, R5 REJECT and Gate A fail) and AES global residual append is boundary-blocked.",
            "resolution": "T06 remains UNVERIFIED; R-FLEET-01 is an S-level open blocker. No AES body or Seat 2 writes were performed.",
        },
        {
            "task_id": "T06",
            "issue": "Seal --push attempts hit four non-destructive failures before remote push: (1) Windows MAX_PATH copying deep evidence/T01/_mocktest locks into seal/git-stage; (2) leftover git-stage contained read-only Git pack files; (3) clone commit lacked Git author identity; (4) GitHub push auth was absent in the sandbox (`unable to get password from user`). No remote branch or main change occurred in any failed attempt.",
            "resolution": "RCA/fixes: excluded ephemeral _mocktest and claude-config* runtime profiles (longest staged path 230 chars); added onexc chmod-then-retry cleanup; added per-command commit identity codex-main <codex-main@local.invalid> without changing global Git config. The auth block was reported as an Owner gate; after Owner authorization, the supplied token file is read only into child env SWNF_GIT_TOKEN and injected via an inline Git credential helper, never printed or written into repo/evidence. Re-ran local seal and restore drill before retrying non-force push.",
        },
    ])
    notes_path = C.EVIDENCE / "T06" / "EVIDENCE-RIGOR-NOTES.json"
    C.write_json(notes_path, notes)
    print(json.dumps({
        "schema": "SWNF_T06_CORRECTIONS_RESULT_V1",
        "results": results,
        "notes_path": str(notes_path),
        "notes_sha256": C.sha256_file(notes_path),
        "appended_events": [k for k, v in results.items() if v["event"]["appended"]],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
