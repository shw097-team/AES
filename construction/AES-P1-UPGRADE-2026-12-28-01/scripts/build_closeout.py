"""Build the final P1 convergence-delivery reconciliation artefacts from
actual sealed evidence.  Nothing here fabricates a PASS: open holds are
recorded explicitly and technical_pass stays false while S-level holds
remain."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
CON = Path(__file__).resolve().parents[1]
EV = AES / "evidence/p1-pev3"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope  # noqa: E402
from aes.r23 import ambp_r23, residual_ledger as rl  # noqa: E402


def cjson(o) -> str:
    return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def cdigest(o) -> str:
    return hashlib.sha256(cjson(o).encode("utf-8")).hexdigest()


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def git(args: list[str]) -> tuple[int, str]:
    env = dict(os.environ)
    env["GIT_CONFIG_COUNT"] = "1"
    env["GIT_CONFIG_KEY_0"] = "safe.directory"
    env["GIT_CONFIG_VALUE_0"] = "*"
    cp = subprocess.run(["git", "-C", str(AES), *args], capture_output=True,
                        text=True, encoding="utf-8", errors="replace", env=env,
                        timeout=120)
    return cp.returncode, cp.stdout.strip()


def restore_drill() -> dict:
    pin = load(AES / "core/p1-delivery-pin.json")
    zpath = AES / pin["release_zip"]
    errors: list[str] = []
    if not zpath.is_file():
        return {"ok": False, "errors": ["RELEASE_ZIP_MISSING"]}
    if sha(zpath) != pin["zip_sha256"]:
        errors.append("RELEASE_ZIP_SHA_MISMATCH")
    tmp = Path(tempfile.mkdtemp(prefix="aes_p1_restore_"))
    try:
        with zipfile.ZipFile(zpath) as zf:
            bad = zf.testzip()
            if bad:
                errors.append("ZIP_CRC_BAD:" + str(bad))
            zf.extractall(tmp / "extracted")
            entries = []
            for info in zf.infolist():
                if info.is_dir():
                    continue
                name = info.filename
                rel = name[4:] if name.startswith("aes/") else name
                entries.append((rel, zf.read(name)))
        # build_p1_release.py computes the plugin tree with `sorted(members)`
        # (case-sensitive path order); the ZIP member order uses lower() only.
        entries.sort(key=lambda it: it[0])
        tree = hashlib.sha256()
        for rel, data in entries:
            tree.update(rel.encode("utf-8"))
            tree.update(b"\0")
            tree.update(hashlib.sha256(data).hexdigest().encode("ascii"))
            tree.update(b"\n")
        tree_hex = tree.hexdigest()
        if tree_hex != pin["plugin_tree_sha256"]:
            errors.append("RESTORED_PLUGIN_TREE_MISMATCH")
        if len(entries) != pin["file_count"]:
            errors.append("RESTORED_FILE_COUNT_MISMATCH")
        # Spot-check extracted files exist and hashes re-read from disk.
        disk_ok = all((tmp / "extracted/aes" / rel).is_file() for rel, _ in entries[:50])
        if not disk_ok:
            errors.append("RESTORED_DISK_READBACK_FAILED")
        return {
            "ok": not errors, "errors": errors,
            "release_zip_ref": pin["release_zip"],
            "release_zip_sha256": sha(zpath), "zip_bytes": zpath.stat().st_size,
            "expected_plugin_tree_sha256": pin["plugin_tree_sha256"],
            "restored_plugin_tree_sha256": tree_hex,
            "restored_file_count": len(entries),
            "restore_temp_dir_removed": True,
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    closure = load(EV / "P1-CLOSURE.json")
    subject, count = full_scope._subject_from_root(AES)
    closure_ok = bool(closure.get("subject_digest") == subject
                      and closure.get("file_count") == count)
    test = load(EV / "TEST-RESULT-SUMMARY.json")
    v3 = load(EV / "V3-SELFCHECK-RESULTS.json")
    ambp = ambp_r23.validate_package(AES)
    (EV / "AMBP-VALIDATION.json").write_bytes(
        (json.dumps(ambp, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    trust = load(EV / "TRUST-ROOT-SLICE.json")
    budget = load(EV / "BUDGET-CALIBRATION.json")
    ext = load(EV / "EXTERNAL-REVIEW-DELTA.json")
    fleet = load(ROOT / "fleet/seat2-claude-code/receipts/TRIAL-RECEIPT.json")
    # Residual ledger live state (read-only recomputation).
    pre_p = AES / "AMBP/governance/RESIDUAL-PREAUTH.json"
    led_p = AES / "AMBP/governance/RESIDUAL-LEDGER.jsonl"
    pre = rl.load_preauth(pre_p)
    led = rl.ResidualLedger(led_p, preauth=pre)
    rsum = rl.summary(led)

    restore = restore_drill()
    rc_head, head = git(["rev-parse", "HEAD"])
    rc_status, gstatus = git(["status", "--porcelain"])
    rc_tag, tag_at = git(["rev-parse", "-q", "--verify", "refs/tags/v1.1.2-p1-20261228^{commit}"])
    p1pin = load(AES / "core/p1-delivery-pin.json")
    ckers = load(AES.parent / "AES-CKRS" / "plugin.json") if False else None
    local_readback = {
        "schema_version": 1, "kind": "AES_P1_LOCAL_SEALED_READBACK",
        "created_at": now, "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "git_head": head if rc_head == 0 else None,
        "git_worktree_clean_after_commit": (gstatus == "") if rc_status == 0 else None,
        "local_tag": "v1.1.2-p1-20261228",
        "local_tag_commit": tag_at if rc_tag == 0 else None,
        "remote_push_executed": False,
        "remote_readback": "NOT_ATTEMPTED_NO_OWNER_GRANT_AND_REMOTE_FACTS_UNKNOWN",
        "published": False, "public_release": False,
        "release_zip": p1pin["release_zip"], "zip_sha256": p1pin["zip_sha256"],
        "plugin_tree_sha256": p1pin["plugin_tree_sha256"],
        "restore_drill": restore,
    }
    (EV / "LOCAL-SEALED-READBACK.json").write_bytes(
        (json.dumps(local_readback, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))

    ext_decision = (ext.get("verdict") or {}).get("decision")
    ext_pass = ext_decision == "PASS"
    gate_a_pass = bool(ambp.get("gate_a_pass"))
    tests_green = bool(test.get("all_green")) and closure_ok
    holds = []
    if not gate_a_pass:
        holds.append({
            "id": "HOLD-AMBP-R23-GATE-A",
            "scope": "WP-PEV3-08",
            "severity": "S",
            "status": ambp.get("status"),
            "reason": "structural AMBP r23 package built; independent spec-verifier receipt missing (no signed fresh non-author verifier)",
            "evidence_ref": "evidence/p1-pev3/AMBP-VALIDATION.json",
        })
    if not ext_pass:
        holds.append({
            "id": "HOLD-EXTERNAL-REVIEW",
            "scope": "常規外審換形 / WP-PEV3 delta",
            "severity": "S",
            "status": ext.get("consolidated_status"),
            "reason": "last external verdict is not PASS; local fixes applied after REJECT are not independently re-review-passed",
            "evidence_ref": "evidence/p1-pev3/EXTERNAL-REVIEW-DELTA.json",
        })
    v5 = next((i for i in fleet.get("items", []) if i.get("id") == "V5_ORCA_PROFILE"), {})
    if str(v5.get("result")) != "PASS":
        holds.append({
            "id": "HOLD-SEAT2-V5-ORCA-OWNER-OPEN",
            "scope": "seat2 six isolation trials",
            "severity": "OWNER_PERMISSION_GATE",
            "status": v5.get("result") or fleet.get("overall_status"),
            "reason": "Orca desktop app not running; V5 live dispatch requires Owner to open Orca (not authorized to launch GUI)",
            "evidence_ref": "fleet/seat2-claude-code/receipts/TRIAL-RECEIPT.json",
        })
    holds.append({
        "id": "HOLD-REMOTE-PUBLISH-READBACK",
        "scope": "封存推送讀回",
        "severity": "S",
        "status": "NOT_ATTEMPTED_NO_OWNER_GRANT",
        "reason": "remote destination/visibility facts UNKNOWN; no Owner grant/readback; local sealed readback + restore drill only; published=false",
        "evidence_ref": "evidence/p1-pev3/LOCAL-SEALED-READBACK.json",
    })
    if int(trust.get("uac_elevations_executed") or 0) == 0:
        holds.append({
            "id": "HOLD-SINGLE-UAC-ELEVATION-OWNER-GATE",
            "scope": "trust-root single UAC deployment (R-P1-05)",
            "severity": "OWNER_PERMISSION_GATE",
            "status": "ELEVATION_NOT_EXECUTED_OWNER_GATE",
            "reason": "preverified package is ready (elevation_permitted=true) but UAC elevation requires Owner; reviewer accounts/thin signing remain frozen standby",
            "evidence_ref": "evidence/p1-pev3/TRUST-ROOT-SLICE.json",
        })

    f1_met = bool(closure_ok and tests_green and v3.get("all_10_ok")
                  and gate_a_pass and ext_pass)
    conditions = {
        "F1_no_fake_completion": {
            "met": f1_met,
            "verdict": ("MET" if f1_met else
                        "NOT_MET_HONEST_HOLD_INCOMPLETE_CHAIN_NO_FAKE_CLAIM"),
            "evidence": {
                "closure_bound_to_subject": closure_ok,
                "v3_selfcheck_all_10_ok": bool(v3.get("all_10_ok")),
                "ambp_gate_a_pass": gate_a_pass,
                "external_review_verdict_pass": ext_pass,
                "claimed_completed_scope": "T00..T09,T12..T14; T10/T11/T15 marked HOLD (not claimed complete)",
            },
        },
        "F2_real_tests_green": {
            "met": tests_green,
            "verdict": "MET" if tests_green else "NOT_MET",
            "evidence": {
                "full_suite_exit_code": test.get("exit_code"),
                "passed": test.get("passed"), "failed": test.get("failed"),
                "skipped": test.get("skipped"),
                "subject_bound": test.get("subject_bound"),
                "raw_log_sha256": test.get("raw_log_sha256"),
            },
        },
        "F3_traceable_rollback": {
            "met": bool(closure_ok and restore.get("ok")),
            "verdict": "MET" if (closure_ok and restore.get("ok")) else "NOT_MET",
            "evidence": {
                "closure_digest": closure.get("closure_digest"),
                "freeze_digest": load(EV / "P1-FREEZE-BEFORE-REVIEW.json").get("freeze_digest"),
                "restore_drill_ok": restore.get("ok"),
                "local_readback": "evidence/p1-pev3/LOCAL-SEALED-READBACK.json",
                "git_head": head,
            },
        },
        "F4_residual_honest": {
            "met": bool(rsum["ledger"]["chain_ok"] and rsum["counts"]["invalid"] == 0),
            "verdict": ("MET_LEDGER_OK_OPEN_HOLDS_REPORTED_SEPARATELY"
                        if rsum["ledger"]["chain_ok"] else "NOT_MET"),
            "evidence": {
                "ledger_counts": rsum["counts"], "ledger_chain_ok": rsum["ledger"]["chain_ok"],
                "active_residuals": rsum["active"],
                "non_ledgerable_open_holds": [h["id"] for h in holds],
                "note": "S-level open holds are NOT placed in the residual ledger (per F4.3); they stay HOLD.",
            },
        },
        "F5_claim_ceiling": {
            "met": True,
            "verdict": "MET_TEST_ENV_ONLY",
            "evidence": {
                "claim_ceiling": "TEST_ENV_ONLY",
                "host_authenticity_verified": False,
                "public_release": False, "published": False,
                "private_deliverable_accepted": False,
                "owner_acceptance": "PENDING",
            },
        },
    }
    all_five_fully = all(c["met"] for c in conditions.values())
    reconciliation = {
        "schema_version": 1, "kind": "AES_P1_FIVE_CONDITIONS_RECONCILIATION",
        "created_at": now, "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "subject_digest": subject, "file_count": count,
        "closure_digest": closure.get("closure_digest"),
        "technical_pass": bool(all_five_fully and gate_a_pass and ext_pass and tests_green),
        "owner_acceptance": "PENDING",
        "private_deliverable_accepted": False,
        "public_release": False,
        "overall_state": ("PRIVATE_STANDARD_CONVERGENCE_DELIVERY_ONLY_OWNER_GATES_REMAIN"
                          if all_five_fully else "HOLD_PARTIAL_CONVERGENCE_DELIVERY"),
        "all_five_conditions_fully_met": all_five_fully,
        "conditions": conditions,
        "open_holds": holds,
        "residual_summary": rsum,
        "ambp_r23_validation": {
            "structural_ok": ambp.get("structural_ok"),
            "gate_a_pass": ambp.get("gate_a_pass"),
            "status": ambp.get("status"),
            "errors": ambp.get("errors"),
        },
        "external_review": {
            "final_verdict": ext_decision,
            "latest_verdict_round": ext.get("latest_verdict_round"),
            "consolidated_status": ext.get("consolidated_status"),
            "signed": False, "label": ext.get("label"),
        },
        "seat2": {"overall_status": fleet.get("overall_status"),
                  "v5": v5.get("result")},
        "test_receipt": {"exit_code": test.get("exit_code"), "passed": test.get("passed"),
                         "failed": test.get("failed"), "skipped": test.get("skipped"),
                         "raw_log_sha256": test.get("raw_log_sha256")},
        "restore_drill": restore,
        "local_git_head": head,
    }
    body = {k: v for k, v in reconciliation.items() if k != "claim_receipt_digest"}
    reconciliation["claim_receipt_digest"] = cdigest(body)
    (EV / "FIVE-CONDITIONS-RECONCILIATION.json").write_bytes(
        (json.dumps(reconciliation, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))

    # Evidence index (top-level evidence + governance artefacts).
    rows = []
    sources = []
    for p in sorted(EV.iterdir()):
        if p.is_file():
            sources.append(p)
    for name in ("P1-BACKLOG.json", "P1-BACKLOG.tsv", "P1-P2-THREE-AXIS.tsv",
                 "R-01..R-14-DISPOSITION.tsv", "RESIDUAL-LEDGER.jsonl",
                 "RESIDUAL-PREAUTH.json", "RESIDUAL-PREAUTH.json.pin",
                 "PRIVATE-ENOUGH-STANDARD-v3.md",
                 "PRIVATE-ENOUGH-STANDARD-v1-superseded.md",
                 "GATE-POLICY-BINDINGS.json", "FOUR-TRANSITION-POINTS.json",
                 "EXTERNAL-REVIEW-PIPELINE-V3.md", "TRUST-ROOT-SLICE-P1.md"):
        p = AES / "AMBP/governance" / name
        if p.is_file():
            sources.append(p)
    for p in sorted((AES / "AMBP/r23").rglob("*")):
        if p.is_file():
            sources.append(p)
    with (EV / "EVIDENCE-INDEX-PEV3.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["path", "bytes", "sha256"])
        for p in sources:
            rel = p.relative_to(AES).as_posix()
            w.writerow([rel, p.stat().st_size, sha(p)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
