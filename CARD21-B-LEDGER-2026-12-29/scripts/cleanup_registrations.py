#!/usr/bin/env python3
"""Z21-17: clean old registrations (R-P1-02, MODEL-CHAIN, P1 superseded marker)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import sha256_file, utcnow, write_json  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
AES = WS / "AES"


def main() -> int:
    evidence = []
    # 1) R-P1-02 final Owner no-do registration
    orca = {
        "schema_version": 1,
        "kind": "CARD21_ORCA_R_P1_02_DISPOSITION",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "legacy_id": "R-P1-02",
        "status": "OWNER_NO_DO_FINAL_ORCA_V5_NOT_OPENED",
        "owner_decision_ref": "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json",
        "basis": (
            "Owner 2026-12-29 P2 closeout: Orca V5 is not done; direct read-only "
            "Claude Code/OpenCode Go harness is formally registered. R-P1-02 is "
            "not an open residual and is not resurrected as one."
        ),
        "residual_created": False,
        "ledger_entries_added_to_signed_p1_ledger": 0,
        "reopen_condition": "Owner explicitly opens Orca/live dispatch in a future authorized ticket",
        "active_routing_changed": False,
        "public_release": False,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    orca_path = AES / "evidence/p2/CARD21-ORCA-R-P1-02-DISPOSITION.json"
    write_json(orca_path, orca)
    evidence.append(orca_path)

    # 2) MODEL-CHAIN-DECISION acceptance writeback (routing still NOT changed)
    mc_path = AES / "evidence/p2/MODEL-CHAIN-DECISION.json"
    mc = json.loads(mc_path.read_text(encoding="utf-8-sig"))
    before_sha = sha256_file(mc_path)
    mc.update({
        "owner_acceptance": "ACCEPTED",
        "owner_acceptance_date": "2026-12-29",
        "owner_acceptance_ref": "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json",
        "owner_acceptance_scope": (
            "Owner 2026-12-29 accepted the P2 private baseline/closeout; "
            "candidate package is accepted as baseline input. Active routing "
            "activation is a separate Owner true gate and is NOT enabled."
        ),
        "status": "OWNER_ACCEPTED_BASELINE_ACTIVE_ROUTING_NOT_CHANGED",
        "active_routing_changed": False,
        "authority_changed": False,
        "card21_writeback": True,
        "card21_ticket": "CARD21-B-LEDGER-2026-12-29",
        "active_routing_true_gate_ref": "CARD21-B-LEDGER-2026-12-29/queues/OWNER-TRUE-GATE-QUEUE.tsv",
    })
    write_json(mc_path, mc)
    mc_receipt = {
        "schema_version": 1,
        "kind": "CARD21_MODEL_CHAIN_WRITEBACK_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "ref": mc_path.relative_to(WS).as_posix(),
        "sha256_before": before_sha,
        "sha256_after": sha256_file(mc_path),
        "owner_acceptance": "ACCEPTED",
        "active_routing_changed": False,
        "authority_changed": False,
        "true_gate_remaining": "active routing activation remains Owner true gate; not enabled",
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(CARD / "MODEL-CHAIN-WRITEBACK-RECEIPT.json", mc_receipt)
    evidence.append(mc_path)

    # 3) P1 backlog / three-axis updates
    back_tsv = AES / "AMBP/governance/P1-BACKLOG.tsv"
    rows = list(csv.DictReader(back_tsv.open(encoding="utf-8-sig", newline=""),
                               delimiter="\t"))
    cols = list(rows[0].keys())
    changed_back = []
    for r in rows:
        if r["id"] == "CLASS-R-01":
            r["status"] = "PATCHED_BASELINE_CARD21"
            r["residual_status"] = "BASELINE_PATCH_APPLIED"
            r["evidence_ref"] = (r.get("evidence_ref", "") +
                                 ";CARD21-B-LEDGER-2026-12-29/policy-patch/POLICY-PATCH-RECEIPT.json").strip(";")
            r["trigger_condition"] = "next subject change or baseline patch review"
            r["deadline_absolute"] = r.get("deadline_absolute") or "2027-01-15"
            changed_back.append("CLASS-R-01")
        if r["id"] == "R-P1-02":
            r["status"] = "OWNER_NO_DO_FINAL_ORCA_V5_NOT_OPENED"
            r["residual_status"] = "NOT_RESIDUAL_OWNER_DECISION"
            r["evidence_ref"] = (r.get("evidence_ref", "") +
                                 ";AES/evidence/p2/CARD21-ORCA-R-P1-02-DISPOSITION.json").strip(";")
            r["ledger_entry"] = "NO_LEDGER_ENTRY_OWNER_NO_DO"
            r["trigger_condition"] = "reopen only if Owner explicitly authorizes opening Orca"
            r["deadline_absolute"] = "2027-01-15"
            changed_back.append("R-P1-02")
    def write_tsv_rows(path: Path, cols: list[str], rows: list[dict]) -> None:
        with path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write("\t".join(cols) + "\n")
            for r in rows:
                fh.write("\t".join(str(r.get(c) or "").replace("\t", " ").replace("\n", " ")
                                   for c in cols) + "\n")
    write_tsv_rows(back_tsv, cols, rows)
    back_json_path = AES / "AMBP/governance/P1-BACKLOG.json"
    if back_json_path.is_file():
        bj = json.loads(back_json_path.read_text(encoding="utf-8-sig"))
        entries = bj.get("entries") if isinstance(bj, dict) else bj
        if isinstance(entries, list):
            for e in entries:
                if e.get("id") in ("CLASS-R-01", "R-P1-02"):
                    src = next(x for x in rows if x["id"] == e["id"])
                    e.update({k: src.get(k) for k in (
                        "status", "residual_status", "evidence_ref",
                        "ledger_entry", "trigger_condition", "deadline_absolute")})
            write_json(back_json_path, bj)
    three_tsv = AES / "AMBP/governance/P1-P2-THREE-AXIS.tsv"
    trows = list(csv.DictReader(three_tsv.open(encoding="utf-8-sig", newline=""),
                                delimiter="\t"))
    tcols = list(trows[0].keys())
    for r in trows:
        if r["item_id"] == "CLASS-R-01":
            r["residual_status"] = "BASELINE_PATCHED_AND_LEDGER_RECONCILED"
        if r["item_id"] == "R-P1-02":
            r["residual_status"] = "OWNER_NO_DO_NOT_RESIDUAL"
    write_tsv_rows(three_tsv, tcols, trows)
    evidence.extend([back_tsv, three_tsv])

    # 4) P1 evidence old snapshot superseded pointer (additive, old bytes preserved)
    p1_marker = AES / "evidence/p1-pev3/CARD21-P1-SUPERSEDED-BY-P2.json"
    p1_marker_doc = {
        "schema_version": 1,
        "kind": "CARD21_P1_OLD_SNAPSHOT_SUPERSEDED_POINTER",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "old_p1_snapshot": "AES/evidence/p1-pev3/P1-CLOSURE.json",
        "old_p1_snapshot_sha256": sha256_file(AES / "evidence/p1-pev3/P1-CLOSURE.json"),
        "old_p1_closure_digest": json.loads(
            (AES / "evidence/p1-pev3/P1-CLOSURE.json").read_text(
                encoding="utf-8-sig")).get("closure_digest"),
        "superseded_by_p2_current_truth": [
            "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json",
            "AES/evidence/p2/P2-CLOSURE.json",
            "CARD21-B-LEDGER-2026-12-29/211-ROW-MAP.tsv",
        ],
        "p2_subject_digest": "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1",
        "old_bytes_modified": False,
        "note": "Additive superseded pointer placed beside the old P1 snapshot; historical P1 bytes are preserved unchanged.",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(p1_marker, p1_marker_doc)
    evidence.append(p1_marker)
    write_json(CARD / "CLEANUP-REGISTRATIONS-RECEIPT.json", {
        "schema_version": 1,
        "kind": "CARD21_CLEANUP_REGISTRATIONS_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "changed": [
            {"ref": p.relative_to(WS).as_posix(), "sha256": sha256_file(p)}
            for p in evidence
        ],
        "p1_backlog_rows_changed": changed_back,
        "p1_old_snapshot_bytes_untouched": True,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    print(json.dumps({
        "ok": True,
        "changed_files": [p.relative_to(WS).as_posix() for p in evidence],
        "p1_backlog_rows_changed": changed_back,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
