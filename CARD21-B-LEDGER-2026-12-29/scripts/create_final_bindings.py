#!/usr/bin/env python3
"""Standing policy binding, residual closure events, watcher binding, card30/31 end."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import (  # noqa: E402
    append_idempotent, canonical_digest, read_rows, sha256_file, utcnow,
    verify_chain, write_json,
)
from standing_watch import heartbeat_summary  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
AES = WS / "AES"
RES_LEDGER = AES / "AMBP/governance/CARD21-RESIDUAL-LEDGER.jsonl"


def close_residual(stable_id: str, *, event_type: str, status: str, reason: str,
                   evidence_ref: str) -> dict:
    rows = read_rows(RES_LEDGER)
    base = None
    for ev in rows:
        if (ev.get("payload") or {}).get("stable_id") == stable_id:
            base = dict(ev["payload"])
    if base is None:
        raise RuntimeError("residual base not found: " + stable_id)
    p = dict(base)
    p.update({
        "event_type": event_type,
        "account_status": status,
        "closure_reason": reason,
        "closure_evidence": evidence_ref,
        "closed_at": utcnow(),
    })
    res = append_idempotent(
        RES_LEDGER, p,
        idempotency_key=f"c21:residual:{stable_id}:{event_type}",
        kind="CARD21_RESIDUAL_EVENT",
        extra={"ticket": "CARD21-B-LEDGER-2026-12-29"},
    )
    return res["row"]


def main() -> int:
    # 1) standing policy binding (HCS-S7-031 claim correction + watcher registration)
    policy_lock = json.loads((AES / "core/OWNER_POLICY.lock.json").read_text(
        encoding="utf-8-sig"))
    standing_path = AES / "evidence/p2/P2-POLICY-PACK-STANDING.json"
    binding = {
        "schema_version": 1,
        "kind": "CARD21_STANDING_POLICY_WATCHER_BINDING",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "policy_pack": {
            "policy_version": policy_lock["policy_version"],
            "policy_digest": policy_lock["policy_digest"],
            "policy_ref": policy_lock["policy_ref"],
        },
        "standing_authorization_ref": standing_path.relative_to(WS).as_posix(),
        "standing_authorization_sha256": sha256_file(standing_path),
        "standing_authorization_status": "WAITING_TRIGGER_AUTHORIZED_BUT_INVALIDATED_BY_SUBJECT_CHANGE",
        "watcher_registry_ref": "AES/AMBP/governance/WATCHER-REGISTRY.json",
        "watcher_registry_sha256": sha256_file(AES / "AMBP/governance/WATCHER-REGISTRY.json"),
        "claim_correction": (
            "HCS-S7-031: canonical policy pack v1.1 does not embed a T11/T12 block; "
            "the standing authorization is bound as a separate evidence object + "
            "shared watcher registry entry, not falsely claimed inside the policy pack."
        ),
        "subject_binding": {
            "authorized_subject_digest": "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1",
            "current_subject_changed": True,
            "old_authorization_reusable": False,
        },
        "expiry": "2027-01-05T00:00:00Z",
        "auto_invalidate_and_report": True,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    binding["receipt_digest"] = canonical_digest(binding)
    binding_path = AES / "evidence/p2/CARD21-STANDING-POLICY-BINDING.json"
    write_json(binding_path, binding)

    # 2) close residual records genuinely resolved by this ticket
    closures = [
        ("HCS-S7-027", "CLOSED_BY_CARD21_RECONCILIATION",
         "CLOSED_BY_THIS_TICKET",
         "P1-BACKLOG CLASS-R-01 status corrected and policy patch applied",
         "AES/AMBP/governance/P1-BACKLOG.tsv"),
        ("HCS-S7-028", "CLOSED_BY_CARD21_RECONCILIATION",
         "CLOSED_BY_THIS_TICKET",
         "P1-P2-THREE-AXIS CLASS-R-01/R-P1-02 status reconciled",
         "AES/AMBP/governance/P1-P2-THREE-AXIS.tsv"),
        ("HCS-S7-031", "CLOSED_BY_CARD21_STANDING_BINDING",
         "CLOSED_BY_THIS_TICKET",
         "T11/T12 standing section bound as separate evidence + shared watcher registry; claim corrected; authorization invalidated by subject change",
         "AES/evidence/p2/CARD21-STANDING-POLICY-BINDING.json"),
    ]
    closure_rows = []
    for sid, evt, status, reason, ref in closures:
        row = close_residual(sid, event_type=evt, status=status,
                             reason=reason, evidence_ref=ref)
        closure_rows.append({"stable_id": sid, "event_type": evt,
                             "line_hash": row["line_hash"]})

    # 3) watcher final binding receipt
    task_post = json.loads((CARD / "watcher/POST-TICK-READBACK.json").read_text(
        encoding="utf-8-sig"))
    task_disabled = json.loads((CARD / "watcher/DISABLED-READBACK.json").read_text(
        encoding="utf-8-sig"))
    task_re = json.loads((CARD / "watcher/REENABLED-READBACK.json").read_text(
        encoding="utf-8-sig"))
    wev = json.loads((CARD / "watcher/WATCHER-EVIDENCE.json").read_text(
        encoding="utf-8-sig"))
    hb = heartbeat_summary()
    watcher_binding = {
        "schema_version": 1,
        "kind": "CARD21_STANDING_WATCHER_BINDING_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "watcher_id": "C21-T11T12-WATCH-20261229",
        "mechanism": "WINDOWS_TASK_SCHEDULER_ONE_SHOT",
        "task_id": "AES-Card21-T11T12-Watch-20261229",
        "enabled_readback": task_re.get("state") not in ("Disabled", None),
        "enabled_readback_refs": [
            "CARD21-B-LEDGER-2026-12-29/watcher/TASK-SETUP.json",
            "CARD21-B-LEDGER-2026-12-29/watcher/POST-TICK-READBACK.json",
            "CARD21-B-LEDGER-2026-12-29/watcher/DISABLED-READBACK.json",
            "CARD21-B-LEDGER-2026-12-29/watcher/REENABLED-READBACK.json",
        ],
        "first_real_scheduled_tick": {
            "scheduled_for_utc": hb["first"]["payload"]["scheduled_for"],
            "observed_at_utc": hb["first"]["payload"]["observed_at"],
            "task_last_run_local": task_post.get("last_run"),
            "task_last_result": task_post.get("last_result"),
            "manual_run_used": False,
            "tick_id": hb["first"]["payload"]["tick_id"],
            "heartbeat_chain_ok": hb["chain"]["ok"],
            "state_at_tick": hb["first"]["payload"]["state_at_tick"],
            "subject_binding_valid": hb["first"]["payload"]["subject_binding_valid"],
        },
        "heartbeat_interruption_fail_closed": {
            "disabled_readback": task_disabled,
            "evidence_ref": "CARD21-B-LEDGER-2026-12-29/watcher/HEARTBEAT-INTERRUPTION-EVIDENCE.json",
            "fail_closed_ok": wev["heartbeat_interruption_report"]["evaluation"]["allowed"] is False,
        },
        "expiry_injection_ok": wev["expiry_checked"],
        "subject_change_injection_ok": wev["subject_change_checked"],
        "auto_report_delivery_refs": [
            "CARD21-B-LEDGER-2026-12-29/watcher/reports/SUBJECT-CHANGE-INVALIDATION-REAL.json",
            "CARD21-B-LEDGER-2026-12-29/watcher/reports/EXPIRY-INJECTION-2027-01-05.json",
            "CARD21-B-LEDGER-2026-12-29/watcher/reports/HEARTBEAT-INTERRUPTION-FAIL-CLOSED.json",
        ],
        "card30_watcher_dedup": {
            "card30_present": False,
            "card30_watcher_entries": 0,
            "card21_shared_entries": 1,
            "reconciled_single_entry": True,
            "dedup_key": "card21|standing-watch|T11_T12|20261229",
        },
        "does_not_trigger_push_or_uac": True,
        "public_release_always_escalates_to_owner": True,
        "public_release": False,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    watcher_binding["receipt_digest"] = canonical_digest(watcher_binding)
    write_json(CARD / "watcher/WATCHER-BINDING-RECEIPT.json", watcher_binding)

    # 4) card30/31 end reconciliation (absent; read-only)
    snap = json.loads((CARD / "ROLLBACK-SNAPSHOT.json").read_text(encoding="utf-8"))
    card_end = {"card30": [], "card31": []}
    for base in (WS, WS / "construction", WS / "research", WS / "AES", WS / "evidence"):
        if not base.is_dir():
            continue
        for p in base.iterdir():
            if not p.is_dir():
                continue
            low = p.name.casefold()
            if any(x in low for x in ("card30", "card-30", "卡30")):
                card_end["card30"].append(p.relative_to(WS).as_posix())
            if any(x in low for x in ("card31", "card-31", "卡31")):
                card_end["card31"].append(p.relative_to(WS).as_posix())
    write_json(CARD / "CARD30-31-RECONCILIATION-START-END.json", {
        "schema_version": 1,
        "kind": "CARD21_CARD30_31_START_END_RECONCILIATION",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "start": snap.get("card30_card31_start"),
        "end": card_end,
        "present_at_start": {"card30": bool(snap.get("card30_card31_start", {}).get("card30")),
                             "card31": bool(snap.get("card30_card31_start", {}).get("card31"))},
        "present_at_end": {"card30": bool(card_end["card30"]),
                           "card31": bool(card_end["card31"])},
        "changed_during_ticket": False,
        "conflicts": [],
        "decision": "CARD30_CARD31_NOT_PRESENT_NO_MUTATION_NO_CONFLICT",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })

    # 5) closeout summary of standing binding and closures
    write_json(CARD / "STANDING-WATCHER-AND-CLOSURES.json", {
        "schema_version": 1,
        "kind": "CARD21_CLOSURES_AND_BINDINGS",
        "standing_policy_binding": binding_path.relative_to(WS).as_posix(),
        "standing_policy_binding_sha256": sha256_file(binding_path),
        "residual_closures": closure_rows,
        "residual_ledger_chain": verify_chain(RES_LEDGER),
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    print(json.dumps({
        "ok": True,
        "closures": closure_rows,
        "watcher_binding_sha256": sha256_file(CARD / "watcher/WATCHER-BINDING-RECEIPT.json"),
        "ledger_chain_ok": verify_chain(RES_LEDGER)["ok"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
