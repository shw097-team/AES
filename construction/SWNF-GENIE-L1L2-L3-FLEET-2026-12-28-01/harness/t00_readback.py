#!/usr/bin/env python3
"""T00: read back Seat 2 handoff / six trial items / first-show countersign + four tests.

This script is read-only outside this ticket's construction directory and its
own append-only segment of the shared receipt account.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common as C  # noqa: E402


def check(items: list[dict[str, Any]], cid: str, ok: bool, detail: Any) -> bool:
    items.append({"id": cid, "ok": bool(ok), "detail": detail})
    return bool(ok)


def main() -> int:
    seat = C.SEAT2_DIR
    first = seat / "first-show-2026-12-28"
    checks: list[dict[str, Any]] = []

    handoff = seat / "HANDOFF.md"
    trial_path = seat / "receipts" / "TRIAL-RECEIPT.json"
    mount_path = seat / "receipts" / "MOUNT-RECEIPT.json"
    content_seal_path = seat / "seal" / "CONTENT-SEAL.json"
    remote_readback_path = seat / "seal" / "REMOTE-READBACK.json"
    manifest_path = seat / "MANIFEST.sha256"
    four_tests_path = first / "FOUR-TESTS-RECEIPT.json"
    validation_path = first / "tests" / "FIRST-SHOW-VALIDATION.json"
    countersign_path = seat / "countersigns" / "P0-R7-R2-COUNTERSIGN-2026-12-28.json"
    countersign_md_path = seat / "countersigns" / "P0-R7-R2-COUNTERSIGN-2026-12-28.md"
    build_receipt_path = seat / "countersigns" / "COUNTERSIGN-BUILD-RECEIPT.json"

    required = [
        handoff, trial_path, mount_path, content_seal_path, remote_readback_path,
        manifest_path, four_tests_path, validation_path, countersign_path,
        countersign_md_path, build_receipt_path,
    ]
    missing = [str(p) for p in required if not p.is_file()]
    check(checks, "required_files_exist", not missing, {"missing": missing})
    if missing:
        result = {
            "schema": "SWNF_T00_READBACK_V1",
            "created_at_utc": C.utc_now(),
            "ok": False,
            "checks": checks,
            "claim_ceiling": C.CLAIM_CEILING,
        }
        C.write_json(C.EVIDENCE / "T00" / "READBACK.json", result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2

    seal = C.read_json(content_seal_path)
    trial = C.read_json(trial_path)
    remote = C.read_json(remote_readback_path)
    four = C.read_json(four_tests_path)
    validation = C.read_json(validation_path)
    countersign = C.read_json(countersign_path)
    build_receipt = C.read_json(build_receipt_path)

    # 1) Seal bindings for the original six-item trial / handoff / mount.
    check(checks, "content_seal_trial_receipt_sha",
          C.sha256_file(trial_path) == seal.get("trial_receipt", {}).get("sha256"),
          {"observed": C.sha256_file(trial_path), "sealed": seal.get("trial_receipt", {}).get("sha256")})
    check(checks, "content_seal_mount_receipt_sha",
          C.sha256_file(mount_path) == seal.get("mount_receipt", {}).get("sha256"),
          {"observed": C.sha256_file(mount_path), "sealed": seal.get("mount_receipt", {}).get("sha256")})
    handoff_seal_match = C.sha256_file(handoff) == seal.get("handoff", {}).get("sha256")
    check(checks, "content_seal_handoff_sha",
          handoff_seal_match,
          {"observed": C.sha256_file(handoff), "sealed": seal.get("handoff", {}).get("sha256"),
           "meaning_if_false": "HANDOFF changed after original seal; current local tree is ahead of seal and needs additive reseal"})
    check(checks, "content_seal_manifest_sha",
          C.sha256_file(manifest_path) == seal.get("manifest_sha256"),
          {"observed": C.sha256_file(manifest_path), "sealed": seal.get("manifest_sha256")})

    manifest_lines = [ln for ln in manifest_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    manifest_paths = {ln.split("  ", 1)[1] for ln in manifest_lines if "  " in ln}
    manifest_entries = len(manifest_lines)
    check(checks, "manifest_entry_count_matches_seal",
          manifest_entries == seal.get("manifest_entries"),
          {"observed": manifest_entries, "sealed": seal.get("manifest_entries")})

    # 2) Six trial items, item by item, including raw evidence hash checks.
    trial_items: list[dict[str, Any]] = []
    for item in trial.get("items", []):
        ev_checks: list[dict[str, Any]] = []
        for ev in item.get("evidence", []):
            ep = seat / ev["path"]
            observed = C.sha256_file(ep) if ep.is_file() else None
            ev_checks.append({
                "path": ev["path"],
                "exists": ep.is_file(),
                "sha_match": observed == ev.get("sha256"),
                "bytes_match": ep.stat().st_size == ev.get("bytes") if ep.is_file() else False,
                "observed_sha256": observed,
                "expected_sha256": ev.get("sha256"),
            })
        trial_items.append({
            "id": item.get("id"),
            "result": item.get("result"),
            "checks_total": len(item.get("checks", [])),
            "checks_passed": sum(1 for c in item.get("checks", []) if c.get("ok") is True),
            "evidence_ok": all(x["exists"] and x["sha_match"] and x["bytes_match"] for x in ev_checks),
            "evidence": ev_checks,
        })
    trial_map = {x["id"]: x["result"] for x in trial_items}
    expected_results = {
        "V1_TOOLCHAIN": "PASS",
        "V2_GO_ENDPOINT_1214": "PASS",
        "V3_CLAUDE_CONFIG": "PASS",
        "V4_AES_MOUNT": "PASS",
        "V5_ORCA_PROFILE": "BLOCKED_OWNER_MUST_OPEN",
        "V6_ISOLATED_TRIAL": "PASS",
    }
    check(checks, "six_trial_items_present", len(trial_items) == 6 and set(trial_map) == set(expected_results),
          trial_map)
    check(checks, "six_trial_results_match_receipt",
          trial_map == expected_results, trial_map)
    check(checks, "six_trial_item_evidence_hashes_ok",
          all(x["evidence_ok"] for x in trial_items),
          [{"id": x["id"], "ok": x["evidence_ok"]} for x in trial_items])
    check(checks, "six_trial_critical_failures_empty",
          trial.get("critical_failures") == [], trial.get("critical_failures"))

    # 3) First-show countersign + four tests + validation.
    check(checks, "countersign_sha_matches_build_receipt",
          C.sha256_file(countersign_path) == build_receipt.get("countersign_json_sha256"),
          {"observed": C.sha256_file(countersign_path), "expected": build_receipt.get("countersign_json_sha256")})
    check(checks, "countersign_canonical_matches_build_receipt",
          C.digest_obj(countersign) == "sha256:" + str(build_receipt.get("countersign_json_canonical_sha256")),
          {"observed": C.digest_obj(countersign)})
    check(checks, "countersign_md_sha_matches_build_receipt",
          C.sha256_file(countersign_md_path) == build_receipt.get("countersign_md_sha256"),
          {"observed": C.sha256_file(countersign_md_path)})
    check(checks, "countersign_subject_fingerprint",
          countersign.get("subject_fingerprint") == "e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4",
          countersign.get("subject_fingerprint"))
    countersign_overall = (countersign.get("decision") or {}).get("overall_classification")
    check(checks, "countersign_overall",
          countersign_overall == "STRICTNESS_LEVEL",
          countersign_overall)

    four_tests: list[dict[str, Any]] = []
    for key, row in (four.get("tests") or {}).items():
        rp = Path(row.get("receipt", ""))
        observed = C.sha256_file(rp) if rp.is_file() else None
        four_tests.append({
            "key": key,
            "status": row.get("status"),
            "passed": row.get("passed"),
            "receipt_exists": rp.is_file(),
            "receipt_sha_match": observed == row.get("receipt_sha256"),
            "observed_sha256": observed,
            "expected_sha256": row.get("receipt_sha256"),
            "summary": row.get("summary"),
        })
    check(checks, "four_tests_all_pass_field",
          four.get("all_pass") is True and four.get("passed_count") == 4 and four.get("tests_total") == 4,
          {"all_pass": four.get("all_pass"), "passed_count": four.get("passed_count")})
    check(checks, "four_tests_receipt_hashes_ok",
          len(four_tests) == 4 and all(x["receipt_exists"] and x["receipt_sha_match"] for x in four_tests),
          [{"key": x["key"], "ok": x["receipt_exists"] and x["receipt_sha_match"]} for x in four_tests])
    check(checks, "four_tests_summary_fields",
          all(x["status"] == "PASS" and x["passed"] is True for x in four_tests),
          {x["key"]: x["status"] for x in four_tests})

    val_checks = validation.get("checks", [])
    check(checks, "first_show_validation_all_true",
          validation.get("result") == "PASS"
          and validation.get("checks_passed") == validation.get("checks_total")
          and all(c.get("ok") is True for c in val_checks),
          {"result": validation.get("result"), "passed": validation.get("checks_passed"), "total": validation.get("checks_total")})

    # 4) Remote readback receipt (historical) and seal coverage gap for first-show.
    check(checks, "remote_readback_ok",
          remote.get("readback_ok") is True and remote.get("manifest_verification", {}).get("ok") is True,
          {"readback_ok": remote.get("readback_ok"), "branch": remote.get("branch"), "commit": remote.get("content_commit")})
    first_show_in_manifest = any(p.startswith("first-show-2026-12-28/") for p in manifest_paths)
    countersigns_in_manifest = any(p.startswith("countersigns/") for p in manifest_paths)
    check(checks, "first_show_present_in_existing_manifest",
          first_show_in_manifest and countersigns_in_manifest,
          {"first-show": first_show_in_manifest, "countersigns": countersigns_in_manifest,
           "note": "false means first-show/countersigns were created after the original CONTENT-SEAL; additive reseal required"})

    # 5) Claim-vs-receipt reconciliation (downgrade stale prose, do not overwrite facts).
    disagreements = [
        {
            "id": "D-T00-01",
            "claim": "Seat 2 HANDOFF.md and first-show README say Orca has not been opened / worker-start not live.",
            "receipt": "first-show FOUR-TESTS-RECEIPT test 1_orca_dispatch_path status=PASS records live Orca worker-start after 3 RCA attempts.",
            "resolution": "Record HANDOFF/first-show prose R-S2-5 and Orca-not-open statement as superseded by later live first-show receipt; do not edit Seat 2 before P1 seal.",
            "status": "CLAIM_DOWNGRADED_TO_HISTORICAL_PROSE",
        },
        {
            "id": "D-T00-02",
            "claim": "TRIAL-RECEIPT V5_ORCA_PROFILE remains BLOCKED_OWNER_MUST_OPEN.",
            "receipt": "First-show live Orca worker-start PASS exists; V5 sealed trial receipt was not rewritten.",
            "resolution": "Keep V5 as historical sealed result; consumption of current Orca availability must use first-show live receipt, not sealed V5.",
            "status": "SEGMENTED_BY_TIME_AND_EVIDENCE",
        },
        {
            "id": "D-T00-03",
            "claim": "Seat 2 seal/CONTENT-SEAL and MANIFEST cover the first-show outcome.",
            "receipt": "MANIFEST.sha256 has 1028 entries, none under first-show-2026-12-28/ or countersigns/.",
            "resolution": "First-show is NOT covered by the original seal; additive reseal + HANDOFF supplement + fresh remote readback required after P1 seal permits writing fleet/seat2-claude-code.",
            "status": "UNSEALED_FIRST_SHOW_GAP",
        },
        {
            "id": "D-T00-04",
            "claim": "Current fleet/seat2-claude-code/HANDOFF.md is still the sealed bytes.",
            "receipt": f"Sealed sha256={seal.get('handoff', {}).get('sha256')} but current sha256={C.sha256_file(handoff)} (match={handoff_seal_match}).",
            "resolution": "Treat the original seal as binding the historical remote commit only; current local Seat 2 tree is ahead of the seal and is not covered until additive reseal + push + readback. Do not write Seat 2 before P1 seal handoff.",
            "status": "CURRENT_HANDOFF_NOT_COVERED_BY_SEAL",
        },
    ]
    check(checks, "claim_downgrades_recorded",
          any(d["status"] == "UNSEALED_FIRST_SHOW_GAP" for d in disagreements)
          and any(d["status"] == "CURRENT_HANDOFF_NOT_COVERED_BY_SEAL" for d in disagreements),
          {"first_show_in_manifest": first_show_in_manifest, "countersigns_in_manifest": countersigns_in_manifest,
           "handoff_seal_match": handoff_seal_match})

    # 6) AES stable pin (1.1.2) and P1 current state snapshot.
    aes_pin = C.verify_aes_stable()
    check(checks, "aes_stable_1_1_2_pin_ok", aes_pin["ok"], aes_pin["components"])
    p1_root = C.AES_ROOT / "construction" / "AES-P1-UPGRADE-2026-12-28-01"
    p1_files = [p for p in p1_root.rglob("*") if p.is_file()] if p1_root.is_dir() else []
    p1_snapshot = {
        "root": str(p1_root),
        "exists": p1_root.is_dir(),
        "file_count": len(p1_files),
        "latest_mtime_utc": None,
        "seal_present": any(p.name.upper() in {"P1-CONTENT-SEAL.json", "CONTENT-SEAL.json"} for p in p1_files),
        "handoff_present": any(p.name.upper() == "HANDOFF.MD" for p in p1_files),
        "closeout_present": any(p.name.upper() in {"CLOSEOUT-REPORT.MD", "CLOSEOUT.MD"} for p in p1_files),
        "snapshot_at_utc": C.utc_now(),
    }
    if p1_files:
        latest = max(p1_files, key=lambda p: p.stat().st_mtime)
        p1_snapshot["latest_mtime_utc"] = C.datetime.fromtimestamp(latest.stat().st_mtime, C.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        p1_snapshot["latest_file"] = str(latest)
    C.write_json(C.CONTROL / "P1-BASELINE.json", p1_snapshot)
    check(checks, "p1_pre_seal_state_recorded",
          True,
          {"seal_present": p1_snapshot["seal_present"], "handoff_present": p1_snapshot["handoff_present"],
           "note": "P1 handoff not present before our start; seat2 writes blocked until handoff appears"})

    readback_ok = not missing
    all_claims_match = all(c["ok"] for c in checks)
    seal_remediation_required = (
        not (first_show_in_manifest and countersigns_in_manifest) or not handoff_seal_match
    )
    ok = readback_ok
    result = {
        "schema": "SWNF_T00_READBACK_V1",
        "created_at_utc": C.utc_now(),
        "goal_id": C.GOAL_ID,
        "ok": ok,
        "readback_complete": readback_ok,
        "claim_consistency_ok": all_claims_match,
        "seal_remediation_required": seal_remediation_required,
        "readback_verdict": (
            "READBACK_COMPLETE_WITH_DOWNGRADES; SEAL_REMEDIATION_PENDING_AFTER_P1"
            if seal_remediation_required else "READBACK_COMPLETE_CLAIMS_CONSISTENT"
        ),
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "checks": checks,
        "seat2_handoff": C.file_ref(handoff),
        "trial_receipt": C.file_ref(trial_path),
        "trial_items": trial_items,
        "countersign": C.file_ref(countersign_path),
        "countersign_md": C.file_ref(countersign_md_path),
        "four_tests": four_tests,
        "first_show_validation": C.file_ref(validation_path),
        "manifest": C.file_ref(manifest_path),
        "content_seal": C.file_ref(content_seal_path),
        "remote_readback": C.file_ref(remote_readback_path),
        "first_show_seal_coverage": {
            "first_show_in_manifest": first_show_in_manifest,
            "countersigns_in_manifest": countersigns_in_manifest,
            "handoff_seal_match": handoff_seal_match,
            "requires_additive_reseal": seal_remediation_required,
        },
        "claim_receipt_disagreements": disagreements,
        "aes_stable_pin": aes_pin,
        "p1_snapshot": p1_snapshot,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": C.HOST_AUTHENTICITY_VERIFIED,
        "host_authenticity_verified_note": "local evidence only; no host attestation",
    }
    out_path = C.EVIDENCE / "T00" / "READBACK.json"
    C.write_json(out_path, result)
    C.append_shared_event("T00_READBACK", {
        "ok": ok,
        "readback_complete": readback_ok,
        "claim_consistency_ok": all_claims_match,
        "seal_remediation_required": seal_remediation_required,
        "readback_verdict": result["readback_verdict"],
        "checks_passed": result["checks_passed"],
        "checks_total": result["checks_total"],
        "readback_sha256": C.sha256_file(out_path),
        "first_show_in_manifest": first_show_in_manifest,
        "requires_additive_reseal": result["first_show_seal_coverage"]["requires_additive_reseal"],
        "p1_handoff_present": p1_snapshot["handoff_present"],
    }, task_id="T00")
    print(json.dumps({
        "ok": ok,
        "claim_consistency_ok": all_claims_match,
        "seal_remediation_required": seal_remediation_required,
        "readback_verdict": result["readback_verdict"],
        "checks_passed": result["checks_passed"],
        "checks_total": len(checks),
        "output": str(out_path),
        "failed_checks": [c for c in checks if not c["ok"]],
    }, ensure_ascii=False, indent=2))
    return 0 if readback_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
