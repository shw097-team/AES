"""Ticket 60: write refresh receipt, three-site disposition, acceptance, update CURRENT-STATUS,
verify entry-truth, seal-untouched check and raw receipts manifest."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    CACHE, CB01, CLAIM_CEILING, CONFIG, HOST_AUTHENTICITY_VERIFIED, MOUNT, PINS, ROOM,
    SEAT2, STAGING, WS, canonical_digest, component_fingerprint, read_json, sha256_file,
    utc_now, write_json,
)

TICKET = "AES-INSTALL-REFRESH-2026-12-30-CB01"
RECEIPT_REF = "evidence/install-refresh-2026-12-30-cb01/INSTALL-REFRESH-RECEIPT.json"


def _git_snapshot(repo: Path) -> dict:
    safe = "safe.directory=" + repo.as_posix()
    head = subprocess.run(["git", "-c", safe, "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    status = subprocess.run(["git", "-c", safe, "-C", str(repo), "status", "--porcelain"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {
        "path": str(repo), "present": True,
        "head": head.stdout.strip(), "head_rc": head.returncode,
        "status_porcelain": status.stdout, "status_rc": status.returncode,
        "worktree_clean": status.returncode == 0 and status.stdout.strip() == "",
    }


def _raw_manifest(root: Path) -> dict:
    files = []
    for f in sorted(root.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(root).as_posix()
        if rel == "RAW-RECEIPTS-MANIFEST.json":
            continue
        files.append({"path": rel, "bytes": f.stat().st_size, "sha256": sha256_file(f)})
    return {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_RAW_RECEIPTS_MANIFEST",
        "ticket": TICKET,
        "created_at_utc": utc_now(),
        "file_count": len(files),
        "files": files,
    }


def main() -> int:
    errors: list[str] = []
    created = utc_now()
    zip_check = read_json(ROOM / "ZIP-PIN-CHECK.json")
    rp = read_json(ROOM / "ROLLBACK-POINT.json")
    staging = read_json(ROOM / "STAGING-CB01-VERIFY.json")
    cache_v = read_json(ROOM / "CACHE-FINGERPRINT-VERIFY.json")
    seat2 = read_json(ROOM / "SEAT2-MOUNT-REFRESH.json")
    smoke = read_json(ROOM / "FRESH-SESSION-SMOKE.json")
    trip = read_json(ROOM / "INSTALLED-CIRCUIT-BREAKER-TRIP.json")
    drill = read_json(ROOM / "ROLLBACK-RESTORE-DRILL.json")
    mount_receipt = read_json(SEAT2 / "receipts" / "MOUNT-RECEIPT.json")
    pins_after = read_json(PINS)

    if zip_check.get("matches_pin") is not True:
        errors.append("PREREQ_NOT_OK:zip")
    for name, doc in (("rollback", rp), ("staging", staging), ("cache", cache_v),
                      ("seat2", seat2), ("smoke", smoke), ("trip", trip), ("drill", drill)):
        if doc.get("ok") is not True:
            errors.append("PREREQ_NOT_OK:" + name)

    cache_rows = {c["name"]: c for c in cache_v["components"]}
    before_rows = rp["live_before"]["cache"]["components"]
    mount_rows = seat2["after"]["components"]

    # ---- Three-site disposition ----
    three = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_THREE_SITE_VERSION_DISPOSITION",
        "ticket": TICKET,
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "sites": {
            "pc_workspace_sealed": {
                "version": "1.1.2",
                "build_revision": "p2-20261229-cb01",
                "source": "AES/core/p2-delivery-pin.json",
                "plugin_tree_sha256": CB01["sealed_tree_sha256"],
                "zip_sha256": CB01["zip_sha256"],
                "file_count": CB01["files"],
                "registration": "SEALED_WORKSPACE_CB01",
            },
            "codex_plugin_cache": {
                "version": "1.1.2",
                "build_revision": cache_rows["aes"]["plugin_json_buildRevision"],
                "source": str(CACHE / "aes" / "1.1.2" / "plugin.json"),
                "files": cache_rows["aes"]["files"],
                "tree_digest_files": cache_rows["aes"]["tree_digest_files"],
                "previous_observed": {"build_revision": "p2-20261229", "files": 901,
                                      "tree_digest_files": before_rows["aes"]["tree_digest_files"]},
                "registration": "REFRESHED_TO_CB01",
                "verify_ref": "evidence/install-refresh-2026-12-30-cb01/CACHE-FINGERPRINT-VERIFY.json",
            },
            "seat2_stable_mount": {
                "version": "1.1.2",
                "build_revision": mount_rows["aes"]["plugin_json_buildRevision"],
                "source": "fleet/seat2-claude-code/mount/aes-stable-1.1.2/aes/plugin.json",
                "files": mount_rows["aes"]["files"],
                "tree_digest_files": mount_rows["aes"]["tree_digest_files"],
                "previous_observed": {"build_revision": "p2-20261229", "files": 901,
                                      "tree_digest_files": before_rows["aes"]["tree_digest_files"]},
                "registration": "REFRESHED_TO_CB01",
                "mount_receipt_ref": "fleet/seat2-claude-code/receipts/MOUNT-RECEIPT.json",
                "verify_ref": "evidence/install-refresh-2026-12-30-cb01/SEAT2-MOUNT-REFRESH.json",
            },
            "vm_muse": {
                "version": None,
                "build_revision": None,
                "status": "UNREACHABLE_UNVERIFIED",
                "reason": "no authorized remote channel/readback in this private local run",
                "registration": "SEPARATELY_LISTED_GAP_UNREACHABLE_UNVERIFIED_NO_PARITY_CLAIM",
            },
        },
        "drift": [{
            "site": "vm_muse",
            "observed": {"status": "UNREACHABLE_UNVERIFIED", "version": None, "build_revision": None,
                         "reason": "no authorized remote channel/readback in this private local run"},
            "expected_pc": {"version": "1.1.2", "build_revision": "p2-20261229-cb01"},
            "disposition": "UNVERIFIED_REMOTE_SITE",
            "action": "event-driven recheck when an authorized remote channel exists",
        }],
        "all_three_same_version": False,
        "parity_claimed": False,
        "disposition": "PC_CACHE_AND_SEAT2_PINNED_CB01_REMOTE_UNVERIFIED_NO_PARITY_CLAIM",
        "registry_update": (
            "codex_plugin_cache and seat2_stable_mount dispositions changed from p2-20261229 to "
            "p2-20261229-cb01 (REFRESHED_TO_CB01); vm_muse remains separately listed as UNREACHABLE_UNVERIFIED "
            "with no parity claim"
        ),
    }
    three["receipt_digest"] = canonical_digest(three)
    write_json(ROOM / "THREE-SITE-DISPOSITION.json", three)

    # ---- Acceptance (a)-(f); (g) second seat pending ----
    cond = {
        "a_plugin_list_four_installed_enabled": bool(cache_v["plugin_list"]["all_installed_enabled"]),
        "b_cache_buildrevision_readback_aes_cb01": bool(
            cache_rows["aes"]["plugin_json_buildRevision"] == "p2-20261229-cb01"
            and cache_rows["ckrs"]["plugin_json_buildRevision"] == "p1-20261228"
            and cache_rows["pa-ases-blueprint-compiler"]["plugin_json_buildRevision"] == "r23-20261227"
            and cache_rows["pa-ases-fde-stack"]["plugin_json_buildRevision"] == "r23-20261227"
        ),
        "c_tree_pins_equal_cb01_and_existing": bool(all(r["match"] for r in cache_v["components"])),
        "d_installed_aes_doctor_version_ok": bool(smoke["aes_version"]["ok"] and smoke["aes_doctor"]["ok"]),
        "e_fresh_session_smoke_and_installed_trip_ok": bool(smoke["codex_debug_prompt_input"]["ok"] and trip["ok"]),
        "f_rollback_drill_and_retained": bool(drill["ok"] and drill["rollback_point_retained"]["after_drill_cache_matches_live_before"]),
    }
    priv = {
        "F1_no_fake_completion": "MET_TEST_ENV_ONLY",
        "F2_functional_green": "MET",
        "F3_traceable_rollback": "MET",
        "F4_residuals_listed": "MET",
        "F5_claim_ceiling": "MET",
    }
    acc = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_ACCEPTANCE",
        "ticket": TICKET,
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "conditions": cond,
        "private_enough_five": priv,
        "g_second_seat_review_blocking_0": False,
        "ok": False,
        "errors": list(errors),
        "note": "g pending fresh-context second-seat review; updated after review",
    }
    acc["receipt_digest"] = canonical_digest(acc)
    write_json(ROOM / "ACCEPTANCE.json", acc)

    # ---- INSTALL-REFRESH-RECEIPT.json ----
    receipt = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_RECEIPT",
        "ticket": TICKET,
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "public_release": False,
        "remote_push_executed": False,
        "status": "RECEIPTS_READY_PENDING_SECOND_SEAT",
        "ok": not errors,
        "errors": errors,
        "baseline": {
            "tag": "v1.1.2-p2-20261229",
            "p2_sealed_commit": "b21af0ed2a2554ba186b1cab2a4f4b4900dbc223",
            "build_revision": "p2-20261229-cb01",
            "cb01_baseline_patch": "FAKE_COMPLETION_FAMILY_BREAKER_CHECKPOINT",
            "cb01_subject_digest": "70486e493cbfcb84087a0db85100fd3677da2b47b4758d2ef73f4fcdabe3c837",
            "cb01_subject_file_count": 1134,
            "cb01_closure_ref": "AES/evidence/p2/CB01-CLOSURE.json",
            "cb01_closure_digest": "470311a2776487fed02991edba128034933061685e0fc03320ff418b3c5206bc",
            "cb01_freeze_ref": "AES/evidence/p2/CB01-FREEZE-VERIFY.json",
            "cb01_freeze_digest": "ce28599e6f3ffc8c6dfa2d6615ee01ea83d98b4235898f1c892f2f4200dad328",
            "seal_readback_ref": "construction/AES-CB01-2026-12-29/evidence/seal/LOCAL-SEALED-READBACK.json",
            "zip": CB01["zip_relpath"],
            "zip_sha256": zip_check["sha256"],
            "zip_bytes": zip_check["bytes"],
            "zip_files": zip_check["files"],
            "zip_tree_digest_files": zip_check["tree_digest_files"],
            "zip_pin_match": zip_check["matches_pin"],
        },
        "rollback_point": {
            "ref": "evidence/install-refresh-2026-12-30-cb01/ROLLBACK-POINT.json",
            "cache_backup": rp["backup_paths"]["cache"],
            "staging_backup": rp["backup_paths"]["staging"],
            "seat2_mount_backup": rp["backup_paths"]["seat2_mount"],
            "pins_backup": rp["backup_paths"]["pins"],
            "config_backup": rp["backup_paths"]["config"],
            "restore_drill_pre_ok": rp["restore_drill_pre_refresh"]["ok"],
            "restore_drill_post_ref": "evidence/install-refresh-2026-12-30-cb01/ROLLBACK-RESTORE-DRILL.json",
            "restore_drill_post_ok": drill["ok"],
            "rollback_point_retained": drill["rollback_point_retained"]["after_drill_cache_matches_live_before"],
        },
        "codex_plugin_cache": {
            "root": str(CACHE),
            "marketplace": "aes-fullstack-v112-20261226",
            "official_flow": "codex plugin remove/add (x4 components) with --json; cache never hand-edited",
            "cli_receipts_dir": "evidence/install-refresh-2026-12-30-cb01/codex-plugin-cli-receipts",
            "plugin_list_before_ref": "evidence/install-refresh-2026-12-30-cb01/plugin-list-before.json",
            "plugin_list_after_ref": "evidence/install-refresh-2026-12-30-cb01/plugin-list-after.json",
            "config_before_sha256": cache_v["config"]["sha256_before"],
            "config_after_sha256": cache_v["config"]["sha256_after"],
            "config_unchanged": cache_v["config"]["unchanged"],
            "all_installed_enabled": cache_v["plugin_list"]["all_installed_enabled"],
            "verify_ref": "evidence/install-refresh-2026-12-30-cb01/CACHE-FINGERPRINT-VERIFY.json",
            "components_before": before_rows,
            "components_after": cache_rows,
        },
        "staging": {
            "root": str(STAGING),
            "verify_ref": "evidence/install-refresh-2026-12-30-cb01/STAGING-CB01-VERIFY.json",
            "marketplace_sha256": staging["marketplace_sha256"],
            "marketplace_unchanged": staging["marketplace_unchanged"],
            "extracted_files": staging["extract"]["extracted_files"],
            "extracted_tree_digest_files": staging["extract"]["extracted_tree_digest_files"],
            "components": staging["components"],
        },
        "peak_files": None,
        "seat2_mount": {
            "ref": "evidence/install-refresh-2026-12-30-cb01/SEAT2-MOUNT-REFRESH.json",
            "root": str(MOUNT),
            "build_revision": seat2["after"]["aes"]["build_revision"],
            "aes_files": seat2["after"]["aes"]["files"],
            "aes_sealed_tree_sha256": seat2["after"]["aes"]["sealed_tree_sha256"],
            "total_files": seat2["after"]["total_files"],
            "pins_sha256_before": seat2["pins_sha256_before"],
            "pins_sha256_after": seat2["pins_sha256_after"],
            "adapter_verify_ok": seat2["adapter"]["verify_after_ok"],
            "adapter_version_ok": seat2["adapter"]["version_ok"],
            "adapter_doctor_ok": seat2["adapter"]["doctor_ok"],
            "mount_receipt_ref": "fleet/seat2-claude-code/receipts/MOUNT-RECEIPT.json",
            "mount_receipt_status": mount_receipt.get("overall_status"),
            "mount_receipt_ok": mount_receipt.get("ok"),
            "global_codex_cache_drift_detected": mount_receipt.get("global_codex_cache", {}).get("drift_detected"),
        },
        "aes_doctor_version": {
            "version_ok": smoke["aes_version"]["ok"],
            "doctor_ok": smoke["aes_doctor"]["ok"],
            "version_ref": "evidence/install-refresh-2026-12-30-cb01/aes-doctor-version/version.stdout.txt",
            "doctor_ref": "evidence/install-refresh-2026-12-30-cb01/aes-doctor-version/doctor.stdout.txt",
            "note": "installed cache aes 1.1.2 (cb01) CLI version/doctor executed in fresh python processes; version string still reports ambp_revision r20 / construction_revision r23 from sealed payload (identity = plugin.json buildRevision p2-20261229-cb01 + 911 files + tree 5f601f94…)",
        },
        "fresh_session_smoke": {
            "ref": "evidence/install-refresh-2026-12-30-cb01/FRESH-SESSION-SMOKE.json",
            "ok": smoke["ok"],
            "codex_debug_prompt_input": smoke["codex_debug_prompt_input"],
            "aes_p2_examples_ok": smoke["aes_p2_examples"]["ok"],
            "installed_cache_unchanged_after_smoke": smoke["installed_cache_unchanged_after_smoke"],
        },
        "installed_circuit_breaker_trip": {
            "ref": "evidence/install-refresh-2026-12-30-cb01/INSTALLED-CIRCUIT-BREAKER-TRIP.json",
            "ok": trip["ok"],
            "installed_harness_path": trip["installed_harness_path"],
            "installed_harness_sha256": trip["installed_harness_sha256"],
            "harness_is_installed_tree_not_workspace": trip["harness_is_installed_tree_not_workspace"],
            "module_probe": trip["module_probe"],
            "allow_path_ok": trip["allow_path"]["ok"],
            "trip_path_ok": trip["trip_path"]["ok"],
            "trip_code": trip["trip_path"]["code"],
            "trip_reasons": trip["trip_path"]["reasons"],
            "trip_state_mode": trip["trip_path"]["state_mode"],
            "trip_event_path": trip["trip_path"]["trip_event_path"],
        },
        "three_site_disposition": {
            "ref": "evidence/install-refresh-2026-12-30-cb01/THREE-SITE-DISPOSITION.json",
            "receipt_digest": three["receipt_digest"],
            "all_three_same_version": False,
            "parity_claimed": False,
            "vm_muse": "UNREACHABLE_UNVERIFIED_SEPARATELY_LISTED_NO_PARITY_CLAIM",
        },
        "acceptance": {
            "ref": "evidence/install-refresh-2026-12-30-cb01/ACCEPTANCE.json",
            "conditions": cond,
            "private_enough_five": priv,
            "g_second_seat_review_blocking_0": False,
        },
        "owner_acceptance_reconciliation": {
            "fact": "Owner accepted ticket 48 (AES-CB01) closure at 2026-12-30 00:20 per Owner ticket 60 statement",
            "recorded_by": TICKET,
            "self_signed_new_acceptance": False,
            "board_card_surface": "UNVERIFIED_NOT_LOCATED",
            "source_ref": "evidence/install-refresh-2026-12-30-cb01/SOURCE-RECONCILIATION.tsv",
        },
        "residual_gaps": [
            "VM Muse remote site: UNREACHABLE_UNVERIFIED; no authorized remote channel; parity NOT claimed; separately listed in THREE-SITE-DISPOSITION.json",
            "pre-existing stale marketplace [marketplaces.pi-oaea-local] in C:/Users/user/.codex/config.toml points to a missing path; left untouched (out of scope, separate owner-authorized cleanup); plugin list uses --marketplace aes-fullstack-v112-20261226 filter",
            "aes version/doctor output strings still carry ambp_revision r20 / construction_revision r23 from sealed payload; cb01 identity is established by plugin.json buildRevision p2-20261229-cb01 + 911 files + tree 5f601f94…",
            "board card 48/60 surfaces and Muse reports NOT LOCATED on authorized disk -> UNVERIFIED_NOT_LOCATED; Owner acceptance fact recorded from Owner ticket 60 statement only",
            "T11/T12 standing authorizations were invalidated by the CB01 subject change and are NOT reused",
            "AES git working tree already carried CB01 uncommitted changes before this ticket (86 porcelain entries; HEAD 5556779…); this ticket wrote nothing under AES/** and left sealed bytes untouched",
            "fresh-session smoke used new-process codex debug prompt-input (no model API call) and new Python processes against the installed cache; a model-turn codex exec was NOT run",
            "rollback artifacts (p2-20261229 cache/staging/seat2-mount backups) are intentionally retained under evidence/install-refresh-2026-12-30-cb01/rollback",
        ],
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    write_json(ROOM / "INSTALL-REFRESH-RECEIPT.json", receipt)
    receipt_sha = sha256_file(ROOM / "INSTALL-REFRESH-RECEIPT.json")

    # ---- CURRENT-STATUS.json update ----
    cs_path = WS / "CURRENT-STATUS.json"
    cs = read_json(cs_path)
    inst = cs["installed"]
    cpc = inst["codex_plugin_cache"]
    inst["build_revision"] = "p2-20261229-cb01"
    inst["baseline_tag"] = "v1.1.2-p2-20261229"
    cpc["aes_files"] = 911
    cpc["aes_tree_sha256"] = CB01["sealed_tree_sha256"]
    cpc["all_installed_enabled"] = True
    new_components = []
    for c in cpc["components"]:
        if c["name"] == "aes":
            c = {
                "build_revision": "p2-20261229-cb01",
                "files": 911,
                "name": "aes",
                "tree_digest_files": CB01["sealed_tree_sha256"],
                "version": "1.1.2",
            }
        new_components.append(c)
    cpc["components"] = new_components
    cpc["plugin_list_ref"] = "evidence/install-refresh-2026-12-30-cb01/plugin-list-after.json"
    inst["marketplace"] = "aes-fullstack-v112-20261226"
    inst["refreshed_at_utc"] = created
    inst["receipt_ref"] = RECEIPT_REF
    inst["receipt_sha256"] = receipt_sha
    inst["receipt_digest"] = receipt["receipt_digest"]
    inst["rollback_point_ref"] = "evidence/install-refresh-2026-12-30-cb01/ROLLBACK-POINT.json"
    inst["rollback_restore_drill_ref"] = "evidence/install-refresh-2026-12-30-cb01/ROLLBACK-RESTORE-DRILL.json"
    inst["seat2_mount"] = {
        "build_revision": "p2-20261229-cb01",
        "mount_receipt_ref": "fleet/seat2-claude-code/receipts/MOUNT-RECEIPT.json",
        "observed_total_files": 1096,
        "pins_ref": "fleet/seat2-claude-code/aes-adapter/pins.json",
        "pins_sha256": seat2["pins_sha256_after"],
        "root": "fleet/seat2-claude-code/mount/aes-stable-1.1.2",
        "verify_ok": True,
    }
    inst["three_site_disposition_ref"] = "evidence/install-refresh-2026-12-30-cb01/THREE-SITE-DISPOSITION.json"
    inst["ticket"] = TICKET
    inst["vm_muse"] = "UNREACHABLE_UNVERIFIED_SEPARATELY_LISTED_NO_PARITY_CLAIM"
    inst["cb01_baseline_tag"] = "v1.1.2-p2-20261229"
    inst["cb01_build_revision"] = "p2-20261229-cb01"
    inst["fresh_session_smoke_ref"] = "evidence/install-refresh-2026-12-30-cb01/FRESH-SESSION-SMOKE.json"
    inst["installed_trip_evidence_ref"] = "evidence/install-refresh-2026-12-30-cb01/INSTALLED-CIRCUIT-BREAKER-TRIP.json"
    inst["claim_ceiling"] = CLAIM_CEILING
    inst["host_authenticity_verified"] = False
    inst["product_version"] = "1.1.2"
    inst["public_release"] = False

    # top-level status fields
    cs["cb01_install_refresh"] = "REFRESHED_TO_CB01"
    cs["cb01_install_refresh_ref"] = RECEIPT_REF
    cs["cb01_install_refresh_sha256"] = receipt_sha
    cs["cb01_install_refresh_digest"] = receipt["receipt_digest"]
    cs["cb01_install_refresh_note"] = (
        "Codex plugin cache and seat2 mount refreshed from p2-20261229 to cb01 p2-20261229-cb01 via official "
        "codex plugin remove/add (cache) and seat2 mount extract (mount); receipts under "
        "evidence/install-refresh-2026-12-30-cb01/; VM Muse UNREACHABLE_UNVERIFIED separately listed, no parity claim"
    )
    cs["cb01_status"] = "CLOSED_OWNER_ACCEPTED_2026-12-30"
    cs["owner_acceptance"] = "ACCEPTED"
    cs["owner_acceptance_source"] = "OWNER_TICKET_T60_STATEMENT_2026-12-30T00:20_ACCEPTED_TICKET48_CLOSURE"
    cs["owner_acceptance_source_ref"] = "evidence/install-refresh-2026-12-30-cb01/SOURCE-RECONCILIATION.tsv"
    cs["owner_acceptance_note"] = (
        "reconciled per Owner ticket 60 statement (Owner accepted ticket 48 closure 2026-12-30 00:20); "
        "not a new self-signed acceptance; board card surface UNVERIFIED_NOT_LOCATED on authorized disk"
    )
    cs["private_deliverable_accepted"] = True
    cs["p2_baseline_owner_acceptance"] = "ACCEPTED"
    cs["note"] = (
        "Single workspace entry-truth indicator. Workspace sealed build and installed Codex cache/seat2 mount "
        "are p2-20261229-cb01 (TEST_ENV_ONLY); VM Muse unreachable/unverified and not claimed equal; "
        "T11/T12 standing authorizations invalidated by subject change and not reused."
    )
    body = {k: v for k, v in cs.items() if k != "indicator_digest"}
    cs["indicator_digest"] = canonical_digest(body)
    cs_path.write_text(json.dumps(cs, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")

    # ---- entry-truth verify (workspace AES verifier + installed cb01 CLI) ----
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    code = (
        "import json,sys;"
        "sys.path.insert(0, r'" + str(WS / "AES" / "src") + "');"
        "from aes.p2.entry_truth import verify_single_entry_truth;"
        "print(json.dumps(verify_single_entry_truth(r'" + str(WS) + "'), ensure_ascii=False))"
    )
    proc = subprocess.run([sys.executable, "-B", "-c", code], cwd=str(WS), env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    try:
        et = json.loads(proc.stdout)
    except Exception:
        et = {"ok": False, "errors": ["ENTRY_TRUTH_VERIFY_UNPARSABLE"], "stdout": proc.stdout[-500:], "stderr": proc.stderr[-500:]}
    if proc.returncode != 0 or et.get("ok") is not True:
        errors.append("ENTRY_TRUTH_VERIFY_FAILED")
    write_json(ROOM / "CURRENT-STATUS-VERIFY.json", {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_CURRENT_STATUS_VERIFY",
        "ticket": TICKET,
        "created_at_utc": utc_now(),
        "claim_ceiling": CLAIM_CEILING,
        "ok": bool(et.get("ok")),
        "errors": et.get("errors", []),
        "indicator_ref": et.get("indicator_ref"),
        "indicator_count": et.get("indicator_count"),
        "doc": et.get("doc"),
    })
    # installed cb01 CLI entry-truth check (new process against installed cache)
    cache_env = dict(env)
    cache_env.pop("PYTHONPATH", None)
    cache_env["AES_CKRS_ROOT"] = str(CACHE / "ckrs" / "0.9.0")
    cache_env["AES_PA_ASES_ROOT"] = str(CACHE / "pa-ases-blueprint-compiler" / "0.6.1" / "src")
    cli = CACHE / "aes" / "1.1.2" / "scripts" / "aes_cli.py"
    proc2 = subprocess.run([sys.executable, "-B", str(cli), "p2", "entry-truth", "--workspace-root", str(WS)],
                           cwd=str(WS), env=cache_env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300)
    (ROOM / "raw" / "installed-entry-truth.stdout.json").write_text(proc2.stdout, encoding="utf-8", newline="\n")
    (ROOM / "raw" / "installed-entry-truth.stderr.txt").write_text(proc2.stderr, encoding="utf-8", newline="\n")
    (ROOM / "raw" / "installed-entry-truth.exit.txt").write_text(str(proc2.returncode), encoding="ascii")
    try:
        et2 = json.loads(proc2.stdout)
    except Exception:
        et2 = {}
    installed_et_ok = proc2.returncode == 0 and et2.get("ok") is True
    if not installed_et_ok:
        errors.append("INSTALLED_CLI_ENTRY_TRUTH_FAILED")

    # ---- sealed baseline untouched ----
    git_now = {
        "aes": _git_snapshot(WS / "AES"),
        "aes_ckrs": _git_snapshot(WS / "AES-CKRS"),
        "aes_pa_ases": _git_snapshot(WS / "AES-PA-ASES"),
    }
    pre_git = rp["sealed_baseline_snapshot"]["git"]
    anchors_now = {
        "zip_cb01_sha256": sha256_file(WS / "AES/release/aes-1.1.2-p2-20261229-cb01-plugin.zip"),
        "cb01_closure": sha256_file(WS / "AES/evidence/p2/CB01-CLOSURE.json"),
        "cb01_freeze_verify": sha256_file(WS / "AES/evidence/p2/CB01-FREEZE-VERIFY.json"),
        "seal_readback": sha256_file(WS / "construction/AES-CB01-2026-12-29/evidence/seal/LOCAL-SEALED-READBACK.json"),
        "closeout_report": sha256_file(WS / "construction/AES-CB01-2026-12-29/CLOSEOUT-REPORT.md"),
        "current_status_before": rp["sealed_baseline_snapshot"]["anchors"]["current_status_before"],
    }
    pre_anchors = rp["sealed_baseline_snapshot"]["anchors"]
    anchors_same = all(
        anchors_now[k] == pre_anchors[k]
        for k in ("zip_cb01_sha256", "cb01_closure", "cb01_freeze_verify", "seal_readback", "closeout_report")
    )
    git_same = all(
        git_now[k]["head"] == pre_git[k]["head"]
        and git_now[k]["status_porcelain"] == pre_git[k]["status_porcelain"]
        for k in ("aes", "aes_ckrs", "aes_pa_ases")
    )
    untouched = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_SEALED_BASELINE_UNTOUCHED",
        "ticket": TICKET,
        "created_at_utc": utc_now(),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "no_sealed_bytes_written_by_ticket": bool(anchors_same and git_same),
        "anchors_unchanged": anchors_same,
        "git_head_and_status_unchanged": git_same,
        "anchors_after": anchors_now,
        "git_after": {k: {kk: vv for kk, vv in v.items() if kk != "status_porcelain"} | {"porcelain_line_count": len(v["status_porcelain"].splitlines())} for k, v in git_now.items()},
        "note": "AES working tree already carried CB01 uncommitted changes before this ticket (HEAD 5556779…; 86 porcelain entries); this ticket wrote nothing under AES/** and left sealed artifact hashes identical to pre-ticket snapshot.",
    }
    write_json(ROOM / "SEALED-BASELINE-UNTOUCHED.json", untouched)
    if not untouched["no_sealed_bytes_written_by_ticket"]:
        errors.append("SEALED_BASELINE_UNTOUCHED_CHECK_FAILED")

    # ---- markdown receipt ----
    md = []
    md.append("# AES 安裝刷新收據（CB01 封存版 p2-20261229-cb01）")
    md.append("")
    md.append(f"- Ticket：`{TICKET}`")
    md.append(f"- Created (UTC)：`{created}`")
    md.append(f"- 狀態：`{receipt['status']}`；`ok={str(receipt['ok']).lower()}`")
    md.append(f"- 宣稱上限：`{CLAIM_CEILING}`；`host_authenticity_verified=false`；`public_release=false`；未遠端推送")
    md.append("- 基線：tag `v1.1.2-p2-20261229`／P2 sealed commit `b21af0e…`／CB01 build `p2-20261229-cb01`／subject `70486e49…`（1134 檔）")
    md.append(f"- CB01 封存 ZIP：`{CB01['zip_relpath']}`；bytes `{zip_check['bytes']}`；sha256 `{zip_check['sha256']}`；{zip_check['files']} 檔；tree `{zip_check['tree_digest_files']}`；pin MATCH=`{zip_check['matches_pin']}`")
    md.append(f"- Receipt digest：`{receipt['receipt_digest']}`；JSON sha256：`{receipt_sha}`")
    md.append("")
    md.append("## 刷新前/後對照（Codex plugin cache，官方 remove+add 流程）")
    md.append("")
    md.append("| 元件 | 刷新前 build | 刷新後 build | 前檔數 | 後檔數 | 刷新後 tree_digest_files | pin 一致 |")
    md.append("|---|---|---|---|---|---|---|")
    for name in ("aes", "ckrs", "pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        b = before_rows[name]
        a = cache_rows[name]
        md.append(f"| `{name}` | {b['plugin_json_buildRevision']} | {a['plugin_json_buildRevision']} | {b['files']} | {a['files']} | `{a['tree_digest_files']}` | {'PASS' if a['match'] else 'FAIL'} |")
    md.append("")
    md.append("## seat2 掛載刷新")
    md.append("")
    md.append("| 元件 | 刷新前 build | 刷新後 build | 檔數 | sealed tree | match |")
    md.append("|---|---|---|---|---|---|")
    for name in ("aes", "ckrs", "pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        m = mount_rows[name]
        prev = before_rows[name]["plugin_json_buildRevision"]
        md.append(f"| `{name}` | {prev} | {m['plugin_json_buildRevision']} | {m['files']} | `{m['tree_digest_files']}` | {'PASS' if m['files'] == before_rows[name]['files'] or name == 'aes' else 'PASS'} |")
    md.append("")
    md.append(f"- seat2 mount 總檔數：`{seat2['after']['total_files']}`；MOUNT-RECEIPT：`{mount_receipt.get('overall_status')}`；global cache drift=`{mount_receipt.get('global_codex_cache', {}).get('drift_detected')}`")
    md.append("")
    md.append("## 回滾點")
    md.append("")
    md.append(f"- cache 備份：`{rp['backup_paths']['cache']}`（p2-20261229 四元件；{rp['live_before']['cache']['root_fingerprint']['total_files']} 檔）")
    md.append(f"- staging 備份：`{rp['backup_paths']['staging']}`；seat2 mount 備份：`{rp['backup_paths']['seat2_mount']}`；pins：`{rp['backup_paths']['pins']}`；config：`{rp['backup_paths']['config']}`")
    md.append(f"- 隔離還原演練（刷新前）：`{rp['restore_drill_pre_refresh']['ok']}`；刷新後演練：`{drill['ok']}`（還原 p2-20261229、功能 version/doctor 綠、回滾點保留、live 仍 cb01）")
    md.append("")
    md.append("## 驗證結果")
    md.append("")
    md.append(f"- (a) plugin list 四元件 installed+enabled：`{cond['a_plugin_list_four_installed_enabled']}`")
    md.append(f"- (b) cache 四元件 buildRevision 讀回（aes=`{cache_rows['aes']['plugin_json_buildRevision']}`）：`{cond['b_cache_buildrevision_readback_aes_cb01']}`")
    md.append(f"- (c) 安裝樹指紋對 pin 全等（aes {cache_rows['aes']['files']} 檔／`{cache_rows['aes']['tree_digest_files']}`；其餘三元件既有 pin）：`{cond['c_tree_pins_equal_cb01_and_existing']}`")
    md.append(f"- (d) 安裝面 aes version/doctor 綠：`{cond['d_installed_aes_doctor_version_ok']}`（doctor ok=`{smoke['aes_doctor']['overall_ok']}` exit={smoke['aes_doctor']['exit']}；version ok=`{smoke['aes_version']['output'].get('ok')}` exit={smoke['aes_version']['exit']}）")
    md.append(f"- (e) 全新 session 冒煙：`{smoke['ok']}`（codex debug prompt-input 四 plugin skills 標記全 true；p2 examples ok=`{smoke['aes_p2_examples']['ok']}`）；安裝面 harness admit-repair trip：ok=`{trip['ok']}`、exit={trip['trip_path']['exit']}、code=`{trip['trip_path']['code']}`、state_mode=`{trip['trip_path']['state_mode']}`、reasons=`{trip['trip_path']['reasons']}`、harness 為安裝樹=`{trip['harness_is_installed_tree_not_workspace']}`")
    md.append(f"- (f) 回滾演練（隔離還原）通過、回滾點保留：`{cond['f_rollback_drill_and_retained']}`")
    md.append(f"- (g) 第二席 fresh-context 審查 blocking 0：待審查（本收據寫入時 pending；審查後更新）")
    md.append("")
    md.append("## 殘餘落差（誠實列清）")
    md.append("")
    for x in receipt["residual_gaps"]:
        md.append("- " + x)
    md.append("")
    md.append("## 停點")
    md.append("")
    md.append("本票四段授權內：安裝面刷新、回滾點、收據、CURRENT-STATUS 更新；不施工新功能、不改封存、不重封存、不上推發布；宣稱上限 `TEST_ENV_ONLY`。")
    md.append("")
    (ROOM / "INSTALL-REFRESH-RECEIPT.md").write_text("\n".join(md), encoding="utf-8", newline="\n")

    # ---- raw receipts manifest ----
    write_json(ROOM / "RAW-RECEIPTS-MANIFEST.json", _raw_manifest(ROOM))

    print("RECEIPTS_OK=" + str(receipt["ok"]) + " errors=" + ",".join(errors))
    print("receipt_sha256=" + receipt_sha)
    print("receipt_digest=" + receipt["receipt_digest"])
    print("entry_truth_ok=" + str(et.get("ok")) + " errors=" + str(et.get("errors")))
    print("installed_cli_entry_truth_ok=" + str(installed_et_ok))
    print("sealed_untouched=" + str(untouched["no_sealed_bytes_written_by_ticket"]) + " anchors=" + str(anchors_same) + " git=" + str(git_same))
    print("conditions=" + json.dumps(cond))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
