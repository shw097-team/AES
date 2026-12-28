#!/usr/bin/env python3
"""Execute the residual append packet only after a clean P1 handoff.

Without --execute this is a read-only preflight wrapper. With --execute it
requires a pinned event-signing private key supplied out-of-band via env
AES_RESIDUAL_EVENT_PRIVATE_KEY_FILE or --signer-key-file. It appends only
PROPOSE events through AES's own residual_ledger API; it never accepts,
closes, or writes any other AES/P1 file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1_gate as G  # noqa: E402
import preflight as PF  # noqa: E402
import shared_event as SE  # noqa: E402

CLAIM_CEILING = "TEST_ENV_ONLY"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def signer_file_from_args(args: argparse.Namespace) -> str | None:
    return args.signer_key_file or os.environ.get("AES_RESIDUAL_EVENT_PRIVATE_KEY_FILE")


def write_receipt(receipt_dir: Path | None, prefix: str, payload: dict[str, Any]) -> str | None:
    if receipt_dir is None:
        return None
    receipt_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = receipt_dir / f"{prefix}-{stamp}.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return str(out)


def segmentation_receipt(
    *,
    observed_subject: str,
    closure_digest: str | None,
    closure_sha256: str | None,
    freeze_sha256: str | None,
    packet: dict[str, Any],
) -> dict[str, Any]:
    ctx = Path(__file__).resolve().parents[4] / "construction" / "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01"
    decisions: list[dict[str, Any]] = []
    for label, rel in (
        ("T01_T6_takeover", "evidence/T01/t6-takeover/decision-envelope.json"),
        ("T02_direct_cli", "evidence/T02/seat2-cli/decision-envelope.json"),
        ("T02_orca_terminal", "evidence/T02/seat2-orca/decision-envelope.json"),
    ):
        p = ctx / rel
        if p.is_file():
            try:
                d = json.loads(p.read_text(encoding="utf-8-sig"))
            except Exception:
                d = {}
            decisions.append({
                "label": label,
                "envelope_path": rel,
                "original_status": d.get("status"),
                "original_decision_digest": d.get("decision_digest"),
                "re_segmented_as": f"POST-P1-{(closure_digest or '')[:12]}",
                "original_bytes_modified": False,
            })
    return {
        "schema": "SWNF_T08_DATA_SEGMENTATION_V1",
        "created_at_utc": utc_now(),
        "data_segmentation_applied": True,
        "basis_segment_id": f"POST-P1-{(closure_digest or '')[:12]}",
        "prior_segment": "PRE-P1-PENDING-DELTA-RECONCILIATION",
        "aes_subject_digest": observed_subject,
        "p1_closure_digest": closure_digest,
        "p1_closure_sha256": closure_sha256,
        "p1_freeze_sha256": freeze_sha256,
        "packet_id": packet.get("packet_id"),
        "prior_decisions": decisions,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--workspace-root", default=None)
    ap.add_argument("--aes-root", default=None)
    ap.add_argument("--p1-root", default=None)
    ap.add_argument("--packet", default=None)
    ap.add_argument("--packet-pin", default=None)
    ap.add_argument("--shared-ledger", default=None)
    ap.add_argument("--signer-key-file", default=None)
    ap.add_argument("--receipt-dir", default=None)
    ap.add_argument("--append-shared-event", action="store_true")
    ap.add_argument("--rebuild-projection", action="store_true")
    args = ap.parse_args()
    pkg = Path(__file__).resolve().parents[1]
    workspace = Path(args.workspace_root).resolve() if args.workspace_root else Path(__file__).resolve().parents[4]
    aes_root = Path(args.aes_root).resolve() if args.aes_root else workspace / "AES"
    p1_root = Path(args.p1_root).resolve() if args.p1_root else workspace / "construction" / "AES-P1-UPGRADE-2026-12-28-01"
    packet_path = Path(args.packet).resolve() if args.packet else pkg / "PACKET.json"
    packet_pin = Path(args.packet_pin).resolve() if args.packet_pin else pkg / "PACKET.sha256"
    shared_ledger = Path(args.shared_ledger).resolve() if args.shared_ledger else Path(
        os.environ.get(
            "SWNF_SHARED_LEDGER",
            str(workspace.parent / "E12 & SUNF-VNMCE_Workspace" / "SWNF_Workspace" / "SHARED-RECEIPT-ACCOUNT.jsonl"),
        )
    )
    receipt_dir = Path(args.receipt_dir).resolve() if args.receipt_dir else None
    signer_path = signer_file_from_args(args)
    pf = PF.run_preflight(
        workspace_root=workspace,
        aes_root=aes_root,
        p1_root=p1_root,
        packet_path=packet_path,
        packet_pin_path=packet_pin,
        shared_ledger_path=shared_ledger,
        signer_file=signer_path,
        append_shared_event=bool(args.append_shared_event and not args.execute),
    )
    if not args.execute:
        pf_path = write_receipt(receipt_dir, "PREFLIGHT", pf)
        if pf_path:
            pf["receipt_path"] = pf_path
        print(json.dumps(pf, ensure_ascii=False, indent=2))
        return int(pf["exit_code"])
    if pf["exit_code"] != 0:
        pf_path = write_receipt(receipt_dir, "EXECUTE-BLOCKED", pf)
        if pf_path:
            pf["receipt_path"] = pf_path
        print(json.dumps(pf, ensure_ascii=False, indent=2))
        return int(pf["exit_code"])
    if not signer_path or not Path(signer_path).is_file():
        print(json.dumps({"status": "BLOCKED_SIGNER_UNAVAILABLE", "exit_code": 3}, indent=2))
        return 3
    pem = Path(signer_path).read_text(encoding="utf-8")
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    preauth_path = aes_root / "AMBP" / "governance" / "RESIDUAL-PREAUTH.json"
    ledger_path = aes_root / "AMBP" / "governance" / "RESIDUAL-LEDGER.jsonl"
    loaded = PF.load_preauth_ledger_state(aes_root, preauth_path, ledger_path)
    rl = loaded["rl"]
    preauth = loaded["preauth"]
    # T2 recheck after signer load, immediately before any write.
    gate2 = G.evaluate(aes_root, p1_root, double_read=False)
    gate1 = pf.get("p1_gate") or {}
    if (
        not gate2.get("clean")
        or gate2.get("closure_sha256") != gate1.get("closure_sha256")
        or (gate2.get("observed") or {}).get("subject_digest") != (gate1.get("observed") or {}).get("subject_digest")
    ):
        blocked = {
            "schema": "SWNF_T08_EXECUTION_RECEIPT_V1",
            "created_at_utc": utc_now(),
            "status": "TOCTOU_P1_STATE_CHANGED_OR_NOT_CLEAN",
            "exit_code": 2,
            "writes_performed": 0,
            "claim_ceiling": CLAIM_CEILING,
        }
        p = write_receipt(receipt_dir, "EXECUTE-TOCTOU", blocked)
        if p:
            blocked["receipt_path"] = p
        print(json.dumps(blocked, ensure_ascii=False, indent=2))
        return 2
    ledger = rl.ResidualLedger(ledger_path, preauth=preauth, event_private_key_pem=pem)
    observed_subject = gate2["observed"]["subject_digest"]
    now_s = utc_now()
    results: list[dict[str, Any]] = []
    for rec in packet["records"]:
        rid = rec["residual_id"]
        current_state = ledger.state()
        if rid in current_state:
            results.append({
                "residual_id": rid,
                "outcome": "ALREADY_IN_LEDGER",
                "status": current_state[rid].get("status"),
            })
            continue
        if rec.get("p1_clean_action") != "PROPOSE":
            results.append({
                "residual_id": rid,
                "outcome": rec.get("p1_clean_action"),
                "note": "S-level open blocker resolved by clean P1 handoff; not proposed as residual.",
            })
            continue
        new_rec = rl.make_record(
            residual_id=rid,
            scope="scope:SWNF_GENIE_L1L2_L3_FLEET",
            subject_digest=observed_subject,
            source_event="SWNF-GENIE-L1L2-L3-FLEET-2026-12-29 T08 post-P1 residual append",
            created_at=now_s,
            level=rec["level"],
            residual_class=rec["residual_class"],
            reason=rec["reason"],
            impact_quantity=rec["impact_ceiling_quantity"],
            impact_unit=rec["impact_ceiling_unit"],
            impact_worst=rec["impact_ceiling_worst"],
            reversibility_window=rec["reversibility_window"],
            trigger_condition=rec["trigger_condition"],
            deadline_absolute=rec["deadline_absolute"],
            owner_ticket=rec["owner_ticket"],
            compensation_ref=rec["compensation_ref"],
            compensation_verified=False,
            evidence_refs=rec["evidence_refs"],
            proposer_principal=packet.get("proposer_principal", "codex-main"),
            proposer_key_id=packet.get("proposer_key_id", "main-key"),
        )
        errs = rl.validate_record_schema(new_rec)
        if errs:
            results.append({"residual_id": rid, "outcome": "SCHEMA_ERROR", "errors": errs})
            continue
        ev = rl.propose(ledger, new_rec, actor=packet.get("actor", "codex-main"), now=now_s)
        results.append({
            "residual_id": rid,
            "outcome": "PROPOSED",
            "event_seq": ev.get("seq"),
            "line_hash": ev.get("line_hash"),
            "record_digest": ev.get("record_digest"),
            "subject_digest": observed_subject,
            "created_at": now_s,
            "deadline_absolute": rec["deadline_absolute"],
            "acceptance": "PENDING_INDEPENDENT_ACCEPTOR",
        })
    chain_after = ledger.validate_chain()
    exec_receipt = {
        "schema": "SWNF_T08_EXECUTION_RECEIPT_V1",
        "created_at_utc": utc_now(),
        "status": "EXECUTED_PENDING_INDEPENDENT_ACCEPTOR" if chain_after.get("ok") else "LEDGER_CHAIN_INVALID_AFTER_EXECUTE",
        "exit_code": 0 if chain_after.get("ok") else 1,
        "packet_id": packet.get("packet_id"),
        "packet_sha256": PF.sha256_file(packet_path),
        "p1_basis_segment": f"POST-P1-{(gate2.get('closure_digest') or '')[:12]}",
        "observed_subject": observed_subject,
        "self_accepted": False,
        "acceptance": "PENDING_INDEPENDENT_ACCEPTOR",
        "results": results,
        "ledger_chain_after": chain_after,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    if args.append_shared_event:
        key = hashlib.sha256(
            f"T08_EXEC|{packet.get('packet_id')}|{observed_subject}|{gate2.get('closure_sha256')}".encode()
        ).hexdigest()
        sev = SE.append_event(
            shared_ledger,
            "T08_RESIDUAL_APPEND_EXECUTED",
            {
                "idempotency_key": key,
                "packet_id": packet.get("packet_id"),
                "observed_subject": observed_subject,
                "proposed": [r for r in results if r.get("outcome") == "PROPOSED"],
                "already_present": [r for r in results if r.get("outcome") == "ALREADY_IN_LEDGER"],
                "resolved_not_proposed": [r for r in results if r.get("outcome") == "SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF"],
                "self_accepted": False,
                "acceptance": "PENDING_INDEPENDENT_ACCEPTOR",
                "ledger_chain_ok": chain_after.get("ok"),
            },
            task_id="T08",
            idempotency_key=key,
        )
        exec_receipt["shared_ledger_event"] = {
            "appended": sev.get("appended"),
            "reason": sev.get("reason"),
            "event_digest": (sev.get("event") or {}).get("event_digest"),
        }
        seg = segmentation_receipt(
            observed_subject=observed_subject,
            closure_digest=gate2.get("closure_digest"),
            closure_sha256=gate2.get("closure_sha256"),
            freeze_sha256=gate2.get("freeze_sha256"),
            packet=packet,
        )
        seg_path = write_receipt(receipt_dir, "SEGMENTATION", seg)
        exec_receipt["segmentation_receipt"] = seg_path
    if args.rebuild_projection:
        l1 = workspace / "fleet" / "l1l2-lite" / "l1l2.py"
        if l1.is_file():
            pr = subprocess.run(
                [sys.executable, "-B", str(l1), "project", "--ledger", str(shared_ledger)],
                cwd=str(workspace), capture_output=True, text=True, timeout=120,
            )
            vr = subprocess.run(
                [sys.executable, "-B", str(l1), "verify-projection", "--ledger", str(shared_ledger)],
                cwd=str(workspace), capture_output=True, text=True, timeout=120,
            )
            exec_receipt["projection_rebuild"] = {
                "project_exit": pr.returncode,
                "verify_exit": vr.returncode,
                "verify_ok": '"ok": true' in vr.stdout,
            }
    out = write_receipt(receipt_dir, "EXECUTE", exec_receipt)
    if out:
        exec_receipt["receipt_path"] = out
    print(json.dumps(exec_receipt, ensure_ascii=False, indent=2))
    return int(exec_receipt["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
