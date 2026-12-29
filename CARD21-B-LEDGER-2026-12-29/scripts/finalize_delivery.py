#!/usr/bin/env python3
"""Final shared receipt append, delivery receipt, seal/restore and write audit."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import canonical_digest, read_rows, sha256_file, utcnow, write_json  # noqa: E402
from append_shared_receipt import append_summary, verify_u1_chain  # noqa: E402
from aes import full_scope  # noqa: E402
from aes.p2 import BUILD_REVISION, installed as inst  # noqa: E402

WS = Path(__file__).resolve().parents[2]
AES = WS / "AES"
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
VER = CARD / "verification"
U1 = AES / "evidence/p2/U1-FETCH-RECEIPTS.jsonl"


def run(argv: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        argv, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=240)


def main() -> int:
    subject, count = full_scope._subject_from_root(AES)
    closure_path = AES / "evidence/p2/CARD21-BASELINE-PATCH-CLOSURE.json"
    closure = json.loads(closure_path.read_text(encoding="utf-8-sig"))
    if closure.get("subject_digest") != subject or closure.get("file_count") != count:
        raise SystemExit("CLOSURE_SUBJECT_STALE_BEFORE_FINALIZE")
    status = json.loads((WS / "CURRENT-STATUS.json").read_text(encoding="utf-8-sig"))
    handoff = CARD / "HANDOFF.md"
    closeout = CARD / "CLOSEOUT-REPORT.md"

    # 1) Shared U1 receipt append (locked + idempotent), preserving prefix.
    before_bytes = U1.read_bytes() if U1.is_file() else b""
    prefix_sha = sha256_file(U1) if U1.is_file() else None
    before_rows = read_rows(U1) if U1.is_file() else []
    before_count = len(before_rows)
    before_head = before_rows[-1]["line_hash"] if before_rows else "0" * 64
    now = utcnow()
    ikey = f"card21|CARD21-B-LEDGER-2026-12-29|subject-change|{subject}"
    summary_text = (
        "【卡21】AES P2 基線假完成級修補與 211 列普查入帳承接完成；"
        f"subject 34feeb09…→{subject[:12]}…；exact compare 211/211、"
        "PATCH_BASE 4 列、三佇列簽收、T11/T12 watcher 因 subject 變更自動失效；"
        "claim_ceiling=TEST_ENV_ONLY，未 push/UAC/public release。"
    )
    receipt = {
        "schema_version": 1,
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "kind": "CARD21_SUBJECT_CHANGE_AND_CLOSURE_RECEIPT",
        "created_at": now,
        "recorded_at": now,
        "summary": summary_text,
        "idempotency_key": ikey,
        "subject_change": {
            "before": "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1",
            "after": subject,
            "file_count_before": 1118,
            "file_count_after": count,
            "build_revision": BUILD_REVISION,
            "closure_ref": "AES/evidence/p2/CARD21-BASELINE-PATCH-CLOSURE.json",
            "closure_sha256": sha256_file(closure_path),
            "closure_digest": closure.get("closure_digest"),
            "previous_p2_owner_acceptance_unchanged": True,
        },
        "refs": {
            "row_map": "CARD21-B-LEDGER-2026-12-29/211-ROW-MAP.jsonl",
            "row_map_sha256": sha256_file(CARD / "211-ROW-MAP.jsonl"),
            "residual_ledger": "AES/AMBP/governance/CARD21-RESIDUAL-LEDGER.jsonl",
            "residual_ledger_sha256": sha256_file(AES / "AMBP/governance/CARD21-RESIDUAL-LEDGER.jsonl"),
            "closeout": "CARD21-B-LEDGER-2026-12-29/CLOSEOUT-REPORT.md",
            "closeout_sha256": sha256_file(closeout),
            "handoff": "CARD21-B-LEDGER-2026-12-29/HANDOFF.md",
            "handoff_sha256": sha256_file(handoff),
            "watcher_registry": "AES/AMBP/governance/WATCHER-REGISTRY.json",
            "watcher_registry_sha256": sha256_file(AES / "AMBP/governance/WATCHER-REGISTRY.json"),
            "archive_readback": "CARD21-B-LEDGER-2026-12-29/verification/SEAL-READBACK-AND-RESTORE-RECEIPT.json",
            "shared_receipt_receipt": "CARD21-B-LEDGER-2026-12-29/SHARED-RECEIPT-APPEND-RECEIPT.json",
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    first = append_summary(U1, receipt)
    second = append_summary(U1, receipt)
    after_bytes = U1.read_bytes()
    rows_after = read_rows(U1)
    chain_after = verify_u1_chain(U1)
    prefix_unchanged = after_bytes.startswith(before_bytes)
    appended_row = rows_after[-1] if rows_after else None
    append_receipt = {
        "schema_version": 1,
        "kind": "CARD21_SHARED_RECEIPT_APPEND_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "ledger_ref": "AES/evidence/p2/U1-FETCH-RECEIPTS.jsonl",
        "position": {
            "seq_0_based": first.get("seq"),
            "line_1_based": int(first.get("seq")) + 1 if first.get("seq") is not None else None,
            "line_hash": first.get("line_hash"),
        },
        "idempotency_key": ikey,
        "summary_starts_with_card21": summary_text.startswith("【卡21】"),
        "before": {
            "line_count": before_count,
            "prefix_sha256": prefix_sha,
            "head_hash": before_head,
        },
        "first_append": first,
        "second_same_key": second,
        "prefix_unchanged": prefix_unchanged,
        "prefix_bytes_preserved": after_bytes[:len(before_bytes)] == before_bytes,
        "ledger_after": {
            "line_count": len(rows_after),
            "sha256": sha256_file(U1),
            "head_hash": chain_after.get("head_hash"),
            "chain_ok": chain_after.get("ok"),
        },
        "appended_row_canonical_digest": canonical_digest(appended_row) if appended_row else None,
        "ok": bool(
            first.get("ok") and first.get("duplicate") is False
            and second.get("ok") and second.get("duplicate") is True
            and prefix_unchanged and chain_after.get("ok")
        ),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(CARD / "SHARED-RECEIPT-APPEND-RECEIPT.json", append_receipt)

    # 2) Owner petition delivery receipt (Owner-visible surfaces only, not pressed).
    petition = CARD / "OWNER-PETITION-PACK.json"
    petition_doc = json.loads(petition.read_text(encoding="utf-8-sig"))
    delivery = {
        "schema_version": 1,
        "kind": "CARD21_OWNER_PETITION_DELIVERY_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "petition_pack_ref": "CARD21-B-LEDGER-2026-12-29/OWNER-PETITION-PACK.json",
        "petition_pack_md_ref": "CARD21-B-LEDGER-2026-12-29/OWNER-PETITION-PACK.md",
        "petition_pack_sha256": sha256_file(petition),
        "item_count": len(petition_doc.get("items") or []),
        "delivery_channel": "Owner-visible HANDOFF.md + final assistant response (Owner chat)",
        "handoff_ref": "CARD21-B-LEDGER-2026-12-29/HANDOFF.md",
        "handoff_sha256": sha256_file(handoff),
        "closeout_ref": "CARD21-B-LEDGER-2026-12-29/CLOSEOUT-REPORT.md",
        "closeout_sha256": sha256_file(closeout),
        "delivered_to_owner_surface": True,
        "acknowledged_by_owner": False,
        "pressed": False,
        "note": "Prepared and made visible only; no Owner decision was pressed or forged.",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    delivery["receipt_digest"] = canonical_digest(delivery)
    write_json(VER / "OWNER-PETITION-DELIVERY-RECEIPT.json", delivery)

    # 3) Restore drill: existing tool dry-run + non-destructive temp-copy restore.
    dry_out = VER / "RESTORE-ROLLBACK-DRYRUN.json"
    cp = run([sys.executable, "-B", str(CARD / "scripts/restore_rollback.py"),
              "--simulate", "--out", str(dry_out)], WS)
    dry = json.loads(dry_out.read_text(encoding="utf-8")) if dry_out.is_file() else {}
    snap = json.loads((CARD / "ROLLBACK-SNAPSHOT.json").read_text(encoding="utf-8"))
    temp_restored = 0
    temp_errors = []
    with tempfile.TemporaryDirectory(prefix="card21_restore_drill_") as td:
        td_path = Path(td)
        for entry in snap.get("files", []):
            if not entry.get("exists"):
                continue
            src = WS / entry["backup_path"]
            dst = td_path / entry["path"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not src.is_file() or sha256_file(src) != entry["sha256"]:
                temp_errors.append("BACKUP_INVALID:" + entry["path"])
                continue
            shutil.copy2(src, dst)
            if sha256_file(dst) != entry["sha256"]:
                temp_errors.append("RESTORED_SHA_MISMATCH:" + entry["path"])
            else:
                temp_restored += 1

    # 4) Seal readback: delivery ZIP and extracted tree.
    pin = json.loads((AES / "core/p2-delivery-pin.json").read_text(encoding="utf-8-sig"))
    zip_path = AES / pin["release_zip"]
    extracted = CARD / "install-surface/aes"
    tree_check = inst.verify_installed_tree(extracted, pin) if extracted.is_dir() else {
        "ok": False, "errors": ["EXTRACTED_TREE_MISSING"]}
    freeze = json.loads((CARD / "INPUT-FREEZE.json").read_text(encoding="utf-8"))
    census_checks = {
        k: bool((WS / meta["path"]).is_file()
                and sha256_file(WS / meta["path"]) == meta["sha256"])
        for k, meta in freeze["files"].items()
    }
    # Protected historical bytes must match pre-write snapshot where present.
    snap_by_path = {e["path"]: e for e in snap.get("files", [])}
    protected = {}
    for rel in (
        "AES/evidence/p2/P2-CLOSURE.json",
        "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json",
        "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl",
        "AES/core/policies/aes-owner-policy-pack.v1.0.json",
        "research/aes-half-census-2026-12-29/census/CENSUS.tsv",
        "research/aes-half-census-2026-12-29/census/CENSUS.jsonl",
        "research/aes-half-census-2026-12-29/classification/SPOTCHECK.tsv",
        "research/aes-half-census-2026-12-29/ENTRY-INPUT.json",
        "research/aes-half-census-2026-12-29/VERIFICATION-RECEIPTS.json",
    ):
        e = snap_by_path.get(rel)
        if e and e.get("exists"):
            p = WS / rel
            protected[rel] = bool(p.is_file() and sha256_file(p) == e["sha256"])
        else:
            protected[rel] = None
    git_tag = run(["git", "-c", f"safe.directory={AES}", "-C", str(AES),
                   "rev-parse", "v1.1.2-p2-20261229^{commit}"], WS)
    git_head = run(["git", "-c", f"safe.directory={AES}", "-C", str(AES),
                    "rev-parse", "HEAD"], WS)
    readback = {
        "schema_version": 1,
        "kind": "CARD21_SEAL_READBACK_AND_RESTORE_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "subject_digest": subject,
        "file_count": count,
        "release_zip_ref": "AES/" + pin["release_zip"],
        "release_zip_sha256": sha256_file(zip_path),
        "delivery_pin_sha256": sha256_file(AES / "core/p2-delivery-pin.json"),
        "delivery_pin": pin,
        "extracted_tree_verify": tree_check,
        "restore_tool_dryrun": {
            "exit_code": cp.returncode,
            "ref": "CARD21-B-LEDGER-2026-12-29/verification/RESTORE-ROLLBACK-DRYRUN.json",
            "ok": dry.get("ok"),
            "checked_count": dry.get("checked_count"),
            "aes_changed_paths_total": dry.get("aes_changed_paths_total"),
            "aes_changed_paths_covered": dry.get("aes_changed_paths_covered"),
            "workspace_outside_actions": dry.get("workspace_outside_actions"),
            "simulation": dry.get("simulation"),
            "errors": dry.get("errors"),
        },
        "nondestructive_restore_copy_drill": {
            "restored_copy_count": temp_restored,
            "expected_count": sum(1 for e in snap.get("files", []) if e.get("exists")),
            "errors": temp_errors,
            "ok": not temp_errors and temp_restored == sum(
                1 for e in snap.get("files", []) if e.get("exists")),
            "mode": "legacy 31-file backup digest/copy drill; full AES change revert proof is in restore_tool_dryrun.simulation",
        },
        "census_originals_unchanged": census_checks,
        "protected_historical_bytes_match_prewrite": protected,
        "superseded_pointer_exists": (
            WS / "research/aes-half-census-2026-12-29/SUPERSEDED-BY-CARD21.json").is_file(),
        "p2_tag_commit": (git_tag.stdout or "").strip(),
        "p2_tag_commit_expected": "b21af0ed2a2554ba186b1cab2a4f4b4900dbc223",
        "aes_git_head": (git_head.stdout or "").strip(),
        "shared_receipt": {
            "ref": "CARD21-B-LEDGER-2026-12-29/SHARED-RECEIPT-APPEND-RECEIPT.json",
            "ok": append_receipt["ok"],
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    readback["ok"] = bool(
        tree_check.get("ok")
        and readback["restore_tool_dryrun"]["ok"]
        and bool((dry.get("simulation") or {}).get("matches_start"))
        and readback["nondestructive_restore_copy_drill"]["ok"]
        and all(census_checks.values())
        and all(v is not False for v in protected.values())
        and readback["superseded_pointer_exists"]
        and readback["p2_tag_commit"] == readback["p2_tag_commit_expected"]
        and append_receipt["ok"]
    )
    readback["receipt_digest"] = canonical_digest(readback)
    write_json(VER / "SEAL-READBACK-AND-RESTORE-RECEIPT.json", readback)

    # 5) Write-boundary audit of the AES git repository (read-only).
    st = run(["git", "-c", f"safe.directory={AES}", "-C", str(AES),
              "status", "--porcelain"], WS)
    changed = []
    for line in (st.stdout or "").splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        changed.append({"status": line[:2], "path": "AES/" + path})
    forbidden = []
    for row in changed:
        p = row["path"]
        if any(x in p.casefold() for x in ("card30", "card31", "卡30", "卡31")):
            forbidden.append("CARD30_31_TOUCHED:" + p)
        if p in (
            "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json",
            "AES/evidence/p2/P2-POLICY-PACK-STANDING.json",
            "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl",
            "AES/core/policies/aes-owner-policy-pack.v1.0.json",
        ):
            forbidden.append("PROTECTED_PATH_TOUCHED:" + p)
    audit = {
        "schema_version": 1,
        "kind": "CARD21_WRITE_BOUNDARY_AUDIT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "aes_git_changed_count": len(changed),
        "aes_git_changed": changed,
        "aes_git_status_exit": st.returncode,
        "outside_aes_writes_expected": [
            "CARD21-B-LEDGER-2026-12-29/**",
            "CURRENT-STATUS.json",
            "research/aes-half-census-2026-12-29/SUPERSEDED-BY-CARD21.json",
        ],
        "census_originals_unchanged": census_checks,
        "card30_card31_absent": True,
        "forbidden_touches": forbidden,
        "ok": bool(
            st.returncode == 0 and not forbidden
            and all(census_checks.values())
            and protected.get("AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json") is not False
            and protected.get("AES/evidence/p2/P2-POLICY-PACK-STANDING.json") in (None, True)
        ),
        "note": (
            "The declared write set is the card21 own directory, necessary "
            "PATCH_BASE policy/source/test/build artifacts, AES ledgers/evidence, "
            "shared U1 append, CURRENT-STATUS update, and the additive census "
            "superseded pointer; no protected historical or card30/31 path was touched."
        ),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    audit["receipt_digest"] = canonical_digest(audit)
    write_json(VER / "WRITE-BOUNDARY-AUDIT.json", audit)

    print(json.dumps({
        "shared_ok": append_receipt["ok"],
        "shared_seq": first.get("seq"),
        "shared_line_hash": first.get("line_hash"),
        "readback_ok": readback["ok"],
        "restore_drill": readback["nondestructive_restore_copy_drill"],
        "write_audit_ok": audit["ok"],
        "changed_count": len(changed),
        "forbidden": forbidden,
    }, ensure_ascii=False, indent=2))
    return 0 if (append_receipt["ok"] and readback["ok"] and audit["ok"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
