#!/usr/bin/env python3
"""T06 pre-seal: P1 delta recheck, four-column residual list, and global residual ledger proposals."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

P1_ROOT = C.AES_ROOT / "construction" / "AES-P1-UPGRADE-2026-12-28-01"
AES_REPO = C.AES_ROOT / "AES"
P1_CLOSURE = AES_REPO / "evidence" / "p1-pev3" / "P1-CLOSURE.json"
P1_FREEZE = AES_REPO / "evidence" / "p1-pev3" / "P1-FREEZE-BEFORE-REVIEW.json"
P1_RECON = AES_REPO / "evidence" / "p1-pev3" / "FIVE-CONDITIONS-RECONCILIATION.json"
P1_EXT_REVIEW = AES_REPO / "evidence" / "p1-pev3" / "EXTERNAL-REVIEW-DELTA.json"


def sha256_file(p: Path) -> str:
    return C.sha256_file(p)


def aes_subject_snapshot() -> dict[str, Any]:
    base = AES_REPO.resolve()
    skip_prefix = ("evidence/", "release/", "plugin-dist/", "gpt-upgrade-")
    skip_exact = {
        "DELIVERY-MANIFEST.json", "AMBP/r11/FULL-SCOPE-ACCEPTANCE.json",
        "AMBP/r12/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r12/SELF-CHECK-REPORT.md",
        "AMBP/r14/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r14/SELF-CHECK-REPORT.md",
        "MANIFEST.json", "REVIEW-BRIEF.json", "snapshot-MANIFEST.json",
        "core/release-pin.json", "core/ledger-pin.json",
    }
    entries = []
    for p in base.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(base).as_posix()
        if ".git" in p.parts or "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        if rel.startswith(skip_prefix) or rel in skip_exact:
            continue
        entries.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    entries.sort(key=lambda e: e["path"])
    digest = hashlib.sha256(C.canonical_json(entries).encode("utf-8")).hexdigest()
    return {"subject_digest": digest, "file_count": len(entries), "computed_at_utc": C.utc_now()}


def snapshot_tree(root: Path, max_files: int = 200000) -> tuple[int, str | None]:
    if not root.is_dir():
        return 0, None
    mapping = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            mapping[p.relative_to(root).as_posix()] = sha256_file(p)
            if len(mapping) >= max_files:
                break
    digest = hashlib.sha256(C.canonical_json(mapping).encode("utf-8")).hexdigest()
    return len(mapping), digest


def p1_state() -> dict[str, Any]:
    closure = C.read_json(P1_CLOSURE) if P1_CLOSURE.is_file() else None
    recon = C.read_json(P1_RECON) if P1_RECON.is_file() else None
    ext_review = C.read_json(P1_EXT_REVIEW) if P1_EXT_REVIEW.is_file() else None
    handoff_candidates = [
        P1_ROOT / "HANDOFF.md",
        P1_ROOT / "CLOSEOUT-REPORT.md",
        AES_REPO / "HANDOFF.md",
        AES_REPO / "CLOSEOUT.md",
    ]
    p1_files = [p for p in P1_ROOT.rglob("*") if p.is_file()] if P1_ROOT.is_dir() else []
    latest = max(p1_files, key=lambda p: p.stat().st_mtime) if p1_files else None
    aes_now = aes_subject_snapshot()
    delta = None
    if isinstance(closure, dict):
        claimed = closure.get("subject_digest")
        delta = {
            "p1_closure_subject_digest": claimed,
            "p1_closure_file_count": closure.get("file_count"),
            "observed_aes_subject_digest": aes_now["subject_digest"],
            "observed_aes_file_count": aes_now["file_count"],
            "subject_equal": claimed == aes_now["subject_digest"],
            "file_count_equal": closure.get("file_count") == aes_now["file_count"],
            "delta_ok": claimed == aes_now["subject_digest"] and closure.get("file_count") == aes_now["file_count"],
        }
    closeout_text = (P1_ROOT / "CLOSEOUT-REPORT.md").read_text(encoding="utf-8", errors="ignore") \
        if (P1_ROOT / "CLOSEOUT-REPORT.md").is_file() else ""
    combined_status_text = "\n".join([
        closeout_text,
        C.canonical_json(closure or {}),
        C.canonical_json(recon or {}),
    ])
    hold_tokens = sorted(set(re.findall(r"\bHOLD_[A-Z0-9_]+\b", combined_status_text)))
    closeout_status = hold_tokens[0] if hold_tokens else None
    recon_overall_state = (recon or {}).get("overall_state")
    all_five = (recon or {}).get("all_five_conditions_fully_met")
    technical_pass = (recon or {}).get("technical_pass")
    owner_acceptance = (recon or {}).get("owner_acceptance")
    ambp = (recon or {}).get("ambp_r23_validation") or {}
    gate_a_pass = ambp.get("gate_a_pass")
    ext_info = (recon or {}).get("external_review") or {}
    ext_verdict = ext_info.get("final_verdict")
    open_holds = (recon or {}).get("open_holds") or []
    ext_clean = isinstance(ext_verdict, str) and ext_verdict.upper() in {"PASS", "ACCEPT", "ACCEPTED", "APPROVED"}
    recon_clean = (
        isinstance(recon, dict)
        and recon.get("all_five_conditions_fully_met") is True
        and recon.get("technical_pass") is True
        and gate_a_pass is True
        and ext_clean
        and not open_holds
        and not hold_tokens
        and str(recon.get("overall_state") or "").upper().find("HOLD") < 0
    )
    delta_ok = bool(delta and delta.get("delta_ok"))
    clean_handoff = bool(delta_ok and recon_clean)
    # Segment this ticket's checker decisions against the P1 seal attempt.
    decisions = []
    for label, p in (
        ("T02_direct_cli", C.EVIDENCE / "T02" / "seat2-cli" / "decision-envelope.json"),
        ("T02_orca_terminal", C.EVIDENCE / "T02" / "seat2-orca" / "decision-envelope.json"),
        ("T01_T6_takeover", C.EVIDENCE / "T01" / "t6-takeover" / "decision-envelope.json"),
    ):
        if p.is_file():
            d = C.read_json(p)
            decisions.append({
                "label": label,
                "created_at_utc": d.get("created_at_utc"),
                "status": d.get("status"),
                "decision_digest": d.get("decision_digest"),
                "segmentation": (
                    "POST_P1_CLOSURE_CONSISTENT_BASIS" if clean_handoff
                    else "PENDING_P1_CLEAN_HANDOFF_DELTA_RECONCILIATION"
                ),
            })
    return {
        "schema": "SWNF_P1_DELTA_RECHECK_V1",
        "checked_at_utc": C.utc_now(),
        "p1_root": str(P1_ROOT),
        "p1_root_file_count": len(p1_files),
        "p1_root_latest_file": str(latest) if latest else None,
        "p1_root_latest_mtime_utc": (
            datetime.fromtimestamp(latest.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if latest else None
        ),
        "p1_closure_exists": P1_CLOSURE.is_file(),
        "p1_freeze_exists": P1_FREEZE.is_file(),
        "p1_closure_sha256": sha256_file(P1_CLOSURE) if P1_CLOSURE.is_file() else None,
        "p1_freeze_sha256": sha256_file(P1_FREEZE) if P1_FREEZE.is_file() else None,
        "p1_closure": closure,
        "p1_handoff_like_files": [
            {"path": str(p), "exists": p.is_file(), "sha256": sha256_file(p) if p.is_file() else None}
            for p in handoff_candidates
        ],
        "p1_handoff_present": any(p.is_file() for p in handoff_candidates),
        "p1_closeout_report_exists": (P1_ROOT / "CLOSEOUT-REPORT.md").is_file(),
        "p1_closeout_status_token": closeout_status,
        "p1_machine_hold_tokens": hold_tokens,
        "p1_reconciliation_exists": P1_RECON.is_file(),
        "p1_external_review_exists": P1_EXT_REVIEW.is_file(),
        "p1_overall_state": recon_overall_state,
        "p1_all_five_conditions_fully_met": all_five,
        "p1_technical_pass": technical_pass,
        "p1_owner_acceptance": owner_acceptance,
        "p1_ambp_gate_a_pass": gate_a_pass,
        "p1_external_review_final_verdict": ext_verdict,
        "p1_open_holds_count": len(open_holds),
        "p1_reconciliation_clean": recon_clean,
        "p1_delta_ok": delta_ok,
        "p1_clean_delta_basis_confirmed": clean_handoff,
        "observed_aes_subject": aes_now,
        "delta_recheck": delta,
        "data_segmentation": {
            "note": "A clean post-P1 basis requires both subject match and no unresolved P1 HOLD/review/Gate-A/owner gates; otherwise checker decisions remain pending delta reconciliation.",
            "decisions": decisions,
        },
    }


def four_column_summary(rec: dict[str, Any]) -> dict[str, Any]:
    return {
        "residual_id": rec["residual_id"],
        "level": rec["level"],
        "impact": {
            "quantity": rec["impact_ceiling_quantity"],
            "unit": rec["impact_ceiling_unit"],
            "worst": rec["impact_ceiling_worst"],
        },
        "deadline_or_trigger": {
            "deadline_absolute": rec["deadline_absolute"],
            "trigger_condition": rec["trigger_condition"],
        },
        "owner_ticket": rec["owner_ticket"],
        "compensation": {
            "ref": rec["compensation_ref"],
            "verified": rec["compensation_verified"],
        },
    }


def build_proposals(p1: dict[str, Any]) -> list[dict[str, Any]]:
    subject = p1["observed_aes_subject"]["subject_digest"]
    closure_subject = (p1.get("delta_recheck") or {}).get("p1_closure_subject_digest")
    created = C.utc_now()
    common = {
        "scope": "scope:SWNF_GENIE_L1L2_L3_FLEET",
        "subject_digest": subject,
        "observed_subject_digest": subject,
        "p1_closure_subject_digest": closure_subject,
        "created_at": created,
        "source_event": "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28 T06 closeout",
        "proposer_principal": "codex-main",
        "proposer_key_id": "main-key",
    }
    res: list[dict[str, Any]] = []
    if not p1.get("p1_clean_delta_basis_confirmed"):
        res.append({
            **common,
            "residual_id": "R-FLEET-01",
            "level": "S",
            "residual_class": "post_p1_delta_unverified",
            "open_blocker": True,
            "global_ledger_admissible": False,
            "reason": (
                "P1 clean sealed handoff is not confirmed: P1 remains under hold/review/Gate-A/owner gates "
                "and the AES subject does not match the P1 closure at closeout; post-P1 delta recheck and "
                "data segmentation remain unverified for this ticket."
            ),
            "impact_ceiling_quantity": 1,
            "impact_ceiling_unit": "AES subject basis",
            "impact_ceiling_worst": "This ticket's TEST_ENV_ONLY evidence may be evaluated against a stale pre-P1 AES subject basis while P1 is still under HOLD.",
            "reversibility_window": "reversible by recomputing P1 delta and re-segmenting evidence",
            "trigger_condition": "P1 clean sealed handoff becomes available or the AES subject changes",
            "deadline_absolute": "2027-01-15T00:00:00Z",
            "owner_ticket": "AES-P1-UPGRADE-2026-12-28-01 / future AES ledger integration",
            "compensation_ref": "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T06/P1-DELTA.json",
            "compensation_verified": False,
            "compensation_artifact_present": True,
            "evidence_refs": ["construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T06/P1-DELTA.json"],
        })
    res.extend([
        {
            **common,
            "residual_id": "R-FLEET-02",
            "level": "M",
            "residual_class": "local_only_ledger_integration",
            "reason": "Decisions are returned to this ticket's AES-oriented shared-ledger segment and Seat 2, with AES vNext GoalBinding/PlanRevision state; production PAVE/AES central ledger ingestion is not claimed.",
            "impact_ceiling_quantity": 1,
            "impact_ceiling_unit": "ledger integration path",
            "impact_ceiling_worst": "A downstream consumer expecting a production PAVE ledger entry will not find it without reading the ticket segment/envelopes.",
            "reversibility_window": "reversible; add a PAVE ingestion adapter later",
            "trigger_condition": "before any cross-ticket or production ledger-authority claim",
            "deadline_absolute": "2027-01-31T00:00:00Z",
            "owner_ticket": "future AES PAVE ledger integration work order",
            "compensation_ref": "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/control/AES-IMPORT-NATIVE.json",
            "compensation_verified": False,
            "compensation_artifact_present": True,
            "evidence_refs": [
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/control/AES-IMPORT-NATIVE.json",
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T02/T02-TASK-RECEIPT.json",
            ],
        },
        {
            **common,
            "residual_id": "R-FLEET-03",
            "level": "M",
            "residual_class": "vendor_restore_dependency",
            "reason": "Third-party vendor node_modules/binaries for OpenCode 1.19.6 and OMP 19.8.15 are excluded from git/archive due size; restore drill covers source/config/evidence and pinned lockfiles, not offline reinstall of vendor binaries.",
            "impact_ceiling_quantity": 2,
            "impact_ceiling_unit": "vendor toolchains",
            "impact_ceiling_worst": "On an air-gapped machine, Seat 3 and OMP trial cannot run until pinned npm packages are re-fetched from the registry.",
            "reversibility_window": "reversible with network or a separately archived vendor cache",
            "trigger_condition": "before offline/air-gapped restore of Seat 3 or OMP, or if npm registry availability changes",
            "deadline_absolute": "2027-01-31T00:00:00Z",
            "owner_ticket": "future fleet offline-restore work order",
            "compensation_ref": "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/seal/CONTENT-SEAL.json#vendor_pins",
            "compensation_verified": False,
            "compensation_artifact_present": True,
            "evidence_refs": ["construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/seal/CONTENT-SEAL.json"],
        },
        {
            **common,
            "residual_id": "R-FLEET-04",
            "level": "M",
            "residual_class": "same_model_boundary",
            "reason": "Seat 2/Seat 3 checker decisions share the same DeepSeek V4.1 Flash 1214 model family and OMP trial uses a localhost mock; they are SAME_MODEL_BOUNDED, not cross-family independent review.",
            "impact_ceiling_quantity": 1,
            "impact_ceiling_unit": "checker independence axis",
            "impact_ceiling_worst": "Correlated model-family blind spots may pass both harnesses without detection.",
            "reversibility_window": "reversible by adding a cross-family checker",
            "trigger_condition": "before claiming cross-family independent verification or high-assurance acceptance",
            "deadline_absolute": "2027-01-31T00:00:00Z",
            "owner_ticket": "future cross-family checker work order",
            "compensation_ref": "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T02/DUAL-RUN-DIFF.json",
            "compensation_verified": False,
            "compensation_artifact_present": True,
            "evidence_refs": [
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T02/DUAL-RUN-DIFF.json",
                "fleet/l1l2-lite/L3-CHECKER-CONTRACT.md",
            ],
        },
        {
            **common,
            "residual_id": "R-FLEET-05",
            "level": "M",
            "residual_class": "controlled_fault_trial",
            "reason": "T6 Seat 3 takeover was triggered by a recorded controlled fault injection (missing Seat 2 isolated profile), not an organic outage.",
            "impact_ceiling_quantity": 1,
            "impact_ceiling_unit": "failover assurance case",
            "impact_ceiling_worst": "Organic Seat 2 failure behavior may differ from the injected failure path until a real failure is observed.",
            "reversibility_window": "reversible; observe a real failover in a later authorized window",
            "trigger_condition": "before relying on automatic Seat 3 failover for production work",
            "deadline_absolute": "2027-01-31T00:00:00Z",
            "owner_ticket": "future Seat 3 standby/failover validation work order",
            "compensation_ref": "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T01/t6-takeover/fault-injection/FAULT-INJECTION-RECEIPT.json",
            "compensation_verified": False,
            "compensation_artifact_present": True,
            "evidence_refs": [
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T01/t6-takeover/T6-TAKEOVER-RECEIPT.json",
                "fleet/seat3-opencode/STANDBY-RULES.md",
            ],
        },
        {
            **common,
            "residual_id": "R-FLEET-06",
            "level": "M",
            "residual_class": "trial_only_not_enabled",
            "reason": "OMP isolated trial passed wiring-only with a localhost mock provider; it is not enabled as an L2 scheduler and is not evidence of real-model OMP operation.",
            "impact_ceiling_quantity": 1,
            "impact_ceiling_unit": "L2 scheduler path",
            "impact_ceiling_worst": "OMP cannot yet be used for real L2 dispatch until a real provider/policy trial is separately authorized.",
            "reversibility_window": "reversible; enable only after separate Owner authorization and real-provider trial",
            "trigger_condition": "before using OMP to schedule or dispatch real work",
            "deadline_absolute": "2027-01-31T00:00:00Z",
            "owner_ticket": "future OMP L2 scheduler enablement work order",
            "compensation_ref": "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T05/OMP-ISOLATED-TRIAL-RECEIPT.json",
            "compensation_verified": False,
            "compensation_artifact_present": True,
            "evidence_refs": ["fleet/l1l2-lite/omp-isolated-trial/README.md"],
        },
    ])
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--append-global", action="store_true")
    args = ap.parse_args()
    p1 = p1_state()
    C.write_json(C.EVIDENCE / "T06" / "P1-DELTA.json", p1)
    proposals = build_proposals(p1)
    C.write_json(C.CONTROL / "RESIDUALS-PROPOSED.json", {
        "schema": "SWNF_FLEET_RESIDUALS_PROPOSED_V1",
        "created_at_utc": C.utc_now(),
        "four_columns": ["impact", "deadline_or_trigger", "owner_ticket", "compensation"],
        "residuals": proposals,
        "four_column_summary": [four_column_summary(r) for r in proposals],
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    })
    C.write_text(
        C.EVIDENCE / "T06" / "RESIDUALS.jsonl",
        "".join(C.canonical_json(r) + "\n" for r in proposals),
    )

    global_result: dict[str, Any] = {
        "schema": "SWNF_GLOBAL_RESIDUAL_APPEND_V1",
        "attempted": False,
        "status": "NOT_ATTEMPTED",
        "reason": None,
        "proposed": [],
        "accepted": [],
        "note": "Proposals only; acceptance requires an independent acceptor under V3-04. Construction does not self-accept.",
    }
    if args.append_global:
        if not p1.get("p1_clean_delta_basis_confirmed"):
            global_result.update({
                "attempted": False,
                "status": "BLOCKED_P1_SEAL_OR_DELTA_NOT_CONFIRMED",
                "reason": (
                    "P1 clean sealed handoff is not confirmed: closure/subject match alone is insufficient; "
                    "P1 must not carry HOLD tokens, unresolved external-review/Gate-A/owner gates, or a subject "
                    "mismatch. AES body write boundary forbids append before clean P1 handoff and delta reconciliation."
                ),
                "p1_delta_ok": bool(p1.get("p1_delta_ok")),
                "p1_reconciliation_clean": bool(p1.get("p1_reconciliation_clean")),
                "p1_machine_hold_tokens": p1.get("p1_machine_hold_tokens"),
            })
        else:
            global_result["attempted"] = True
            try:
                sys.path.insert(0, str(AES_REPO / "src"))
                from aes.r23 import residual_ledger as rl  # type: ignore
                ledger_path = rl.default_ledger_path()
                ledger = rl.ResidualLedger(ledger_path)
                state = ledger.state()
                for r in proposals:
                    rid = r["residual_id"]
                    if r.get("global_ledger_admissible") is False:
                        global_result["proposed"].append({
                            "residual_id": rid,
                            "status": "SKIPPED_OPEN_BLOCKER_NOT_ADMISSIBLE_AS_RESIDUAL",
                        })
                        continue
                    if rid in state:
                        global_result["proposed"].append({"residual_id": rid, "status": "ALREADY_IN_LEDGER"})
                        continue
                    rec = rl.make_record(
                        residual_id=rid,
                        scope=r["scope"],
                        subject_digest=r["subject_digest"],
                        source_event=r["source_event"],
                        created_at=r["created_at"],
                        level=r["level"],
                        residual_class=r["residual_class"],
                        reason=r["reason"],
                        impact_quantity=r["impact_ceiling_quantity"],
                        impact_unit=r["impact_ceiling_unit"],
                        impact_worst=r["impact_ceiling_worst"],
                        reversibility_window=r["reversibility_window"],
                        trigger_condition=r["trigger_condition"],
                        deadline_absolute=r["deadline_absolute"],
                        owner_ticket=r["owner_ticket"],
                        compensation_ref=r["compensation_ref"],
                        compensation_verified=r["compensation_verified"],
                        evidence_refs=r["evidence_refs"],
                        proposer_principal=r["proposer_principal"],
                        proposer_key_id=r["proposer_key_id"],
                    )
                    ev = rl.propose(ledger, rec, actor="codex-main")
                    global_result["proposed"].append({
                        "residual_id": rid,
                        "status": "PROPOSED",
                        "ledger_path": str(ledger_path),
                        "event_seq": ev.get("seq"),
                        "line_hash": ev.get("line_hash"),
                        "record_digest": ev.get("record_digest"),
                    })
                global_result["status"] = "PROPOSED_IN_GLOBAL_LEDGER_PENDING_INDEPENDENT_ACCEPTOR"
                global_result["ledger_path"] = str(ledger_path)
                global_result["ledger_chain"] = ledger.validate_chain()
            except Exception as exc:
                global_result["status"] = "FAILED"
                global_result["reason"] = f"{type(exc).__name__}: {exc}"
    C.write_json(C.EVIDENCE / "T06" / "GLOBAL-RESIDUAL-APPEND.json", global_result)
    C.write_text(
        C.EVIDENCE / "T06" / "RESIDUALS-FOUR-COLUMNS.md",
        "\n".join([
            "# T06 Residuals（四欄位）",
            "",
            "| ID | 等級 | 影響 | 到期／觸發 | 負責工單 | 補償 | 全域狀態 |",
            "|---|---|---|---|---|---|---|",
            *[
                f"| {r['residual_id']} | {r['level']} | {r['impact_ceiling_worst']} | "
                f"{r['deadline_absolute']} / {r['trigger_condition']} | {r['owner_ticket']} | "
                f"{r['compensation_ref']} | {global_result['status']} |"
                for r in proposals
            ],
            "",
            (
                f"**全域殘餘帳狀態**：`{global_result['status']}`；本次送入全域帳 **0 筆**（`attempted={str(global_result['attempted']).lower()}`）。"
                "R-FLEET-01 是 S 級 open blocker，不是已接受的普通殘餘；所有本地提案均未自批，未來接受仍需獨立 acceptor（V3-04）。"
                if global_result["status"].startswith("BLOCKED")
                else "全域提案狀態見 `GLOBAL-RESIDUAL-APPEND.json`；接受需獨立 acceptor（V3-04），施工方不自批。"
            ),
            "",
        ]),
    )
    print(json.dumps({
        "p1_sealed": bool(p1.get("p1_closure_exists") and p1.get("p1_handoff_present")),
        "p1_delta_ok": bool((p1.get("delta_recheck") or {}).get("delta_ok")),
        "p1_clean_delta_basis_confirmed": bool(p1.get("p1_clean_delta_basis_confirmed")),
        "p1_machine_hold_tokens": p1.get("p1_machine_hold_tokens"),
        "residual_count": len(proposals),
        "global_status": global_result["status"],
        "proposed": global_result["proposed"],
        "p1_delta_receipt": str(C.EVIDENCE / "T06" / "P1-DELTA.json"),
    }, ensure_ascii=False, indent=2))
    if global_result["status"] == "FAILED":
        return 1
    if args.append_global and global_result["status"] == "BLOCKED_P1_SEAL_OR_DELTA_NOT_CONFIRMED":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
