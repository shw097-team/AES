#!/usr/bin/env python3
"""Read-only preflight for the six-record residual append packet.

Exit codes: 0 READY_TO_EXECUTE, 2 BLOCKED_P1_NOT_CLEAN (loop input),
3 BLOCKED_SIGNER_UNAVAILABLE, 4 PACKET_OR_PREFLIGHT_SCHEMA_ERROR.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1_gate as G  # noqa: E402
import shared_event as SE  # noqa: E402

CLAIM_CEILING = "TEST_ENV_ONLY"
PACKET_ID = "SWNF-FLEET-RESIDUALS-2026-12-29-V1"
EXPECTED_IDS = [f"R-FLEET-0{i}" for i in range(1, 7)]
REQUIRED_RECORD_FIELDS = [
    "residual_id", "level", "residual_class", "reason",
    "impact_ceiling_quantity", "impact_ceiling_unit", "impact_ceiling_worst",
    "reversibility_window", "trigger_condition", "deadline_absolute",
    "owner_ticket", "compensation_ref", "compensation_verified",
    "evidence_refs", "four_columns", "p1_clean_action",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_workspace_ref_exists(workspace_root: Path, ref: str) -> tuple[bool, str | None]:
    raw = str(ref).split("#", 1)[0].strip()
    if not raw:
        return False, "empty_ref"
    if raw.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", raw):
        return False, "absolute_path_forbidden"
    parts = Path(raw).parts
    if ".." in parts:
        return False, "parent_traversal_forbidden"
    p = (workspace_root / raw).resolve()
    try:
        p.relative_to(workspace_root.resolve())
    except ValueError:
        return False, "outside_workspace"
    return p.is_file(), None if p.is_file() else "missing"


def validate_packet(
    packet: Any,
    *,
    workspace_root: Path,
    pin_sha256: str | None,
    packet_path: Path,
) -> dict[str, Any]:
    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    def ok(cid: str, passed: bool, detail: Any = None) -> None:
        checks.append({"id": cid, "ok": bool(passed), "detail": detail})
        if not passed:
            errors.append(cid)

    ok("packet_sha_pin_matches", bool(pin_sha256) and sha256_file(packet_path) == pin_sha256)
    if not isinstance(packet, dict):
        ok("packet_is_object", False)
        return {"ok": False, "errors": errors, "checks": checks, "records": []}
    ok("packet_schema", packet.get("schema") == "SWNF_RESIDUAL_APPEND_PACKET_V1")
    ok("packet_id", packet.get("packet_id") == PACKET_ID)
    ok("packet_claim_ceiling", packet.get("claim_ceiling") == CLAIM_CEILING)
    ok("packet_standard_version", packet.get("standard_version") == "PRIVATE-ENOUGH-STANDARD-v3")
    ok("packet_standard_sha256", packet.get("standard_sha256") == "3f1abb48267978863c60d8bc82511255822b2cd17b4cc55744a7969e9941d05e")
    records = packet.get("records")
    if not isinstance(records, list):
        ok("records_is_list", False)
        records = []
    ok("six_records", len(records) == 6)
    ids = [r.get("residual_id") for r in records if isinstance(r, dict)]
    ok("record_ids_exact_six_unique", ids == EXPECTED_IDS and len(set(ids)) == 6, ids)

    ref_errors: list[dict[str, Any]] = []
    record_errors: list[dict[str, Any]] = []
    for rec in records:
        if not isinstance(rec, dict):
            record_errors.append({"residual_id": None, "errors": ["record_not_object"]})
            continue
        rid = rec.get("residual_id")
        rerrs: list[str] = []
        for field in REQUIRED_RECORD_FIELDS:
            if field not in rec:
                rerrs.append(f"missing:{field}")
        if rec.get("level") not in {"L", "M", "S"}:
            rerrs.append("level_invalid")
        if not isinstance(rec.get("compensation_verified"), bool):
            rerrs.append("compensation_verified_not_bool")
        if not isinstance(rec.get("evidence_refs"), list) or not rec.get("evidence_refs"):
            rerrs.append("evidence_refs_empty")
        else:
            for ref in rec["evidence_refs"]:
                exists, err = safe_workspace_ref_exists(workspace_root, ref)
                if not exists:
                    rerrs.append(f"evidence_ref_invalid:{ref}:{err}")
                    ref_errors.append({"residual_id": rid, "ref": ref, "error": err})
        comp = rec.get("compensation_ref")
        exists, err = safe_workspace_ref_exists(workspace_root, comp or "")
        if not exists:
            rerrs.append(f"compensation_ref_invalid:{comp}:{err}")
            ref_errors.append({"residual_id": rid, "ref": comp, "error": err})
        fc = rec.get("four_columns")
        if not isinstance(fc, dict) or set(fc.keys()) != {"impact", "deadline_or_trigger", "owner_ticket", "compensation"}:
            rerrs.append("four_columns_invalid")
        else:
            if fc["owner_ticket"] != rec.get("owner_ticket") or fc["compensation"] != rec.get("compensation_ref"):
                rerrs.append("four_columns_mismatch")
        if rec.get("p1_clean_action") not in {"PROPOSE", "SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF"}:
            rerrs.append("p1_clean_action_invalid")
        if rid == "R-FLEET-01":
            if rec.get("level") != "S" or rec.get("open_blocker") is not True or rec.get("p1_clean_action") != "SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF":
                rerrs.append("r_fleet_01_must_be_s_open_blocker_not_proposed")
        elif rec.get("p1_clean_action") != "PROPOSE":
            rerrs.append("non_blocker_must_propose_when_p1_clean")
        if rerrs:
            record_errors.append({"residual_id": rid, "errors": rerrs})
    ok("record_field_and_ref_validation", not record_errors and not ref_errors, {"record_errors": record_errors, "ref_errors": ref_errors})
    return {
        "ok": not errors,
        "errors": errors,
        "checks": checks,
        "records": records,
        "record_errors": record_errors,
        "ref_errors": ref_errors,
    }


def validate_against_preauth_and_deadlines(
    records: list[dict[str, Any]],
    *,
    preauth: dict[str, Any],
    now_s: str,
    subject_digest: str,
) -> dict[str, Any]:
    errors: list[str] = []
    checks: list[dict[str, Any]] = []
    now = parse_ts(now_s)
    caps = preauth.get("max_days_by_level") or {}
    max_impact = preauth.get("max_impact_quantity_by_level") or {}
    forbidden = set(preauth.get("forbidden_classes") or [])
    for rec in records:
        rid = rec.get("residual_id")
        level = rec.get("level")
        action = rec.get("p1_clean_action")
        if action != "PROPOSE":
            checks.append({"id": f"{rid}_skipped_by_policy", "ok": True, "detail": action})
            continue
        cls = rec.get("residual_class")
        if cls in forbidden:
            errors.append(f"{rid}_forbidden_class:{cls}")
        if rec.get("impact_ceiling_quantity", 0) > float(max_impact.get(level, 0)):
            errors.append(f"{rid}_impact_exceeds_preauth")
        if level == "S":
            errors.append(f"{rid}_s_level_inadmissible_for_propose")
        deadline = parse_ts(rec.get("deadline_absolute"))
        cap_days = caps.get(level)
        if deadline is None or now is None:
            errors.append(f"{rid}_deadline_parse_error")
        else:
            if deadline <= now:
                errors.append(f"{rid}_deadline_already_passed")
            if cap_days is not None and deadline > now + timedelta(days=int(cap_days)):
                errors.append(f"{rid}_deadline_exceeds_level_cap")
        if not str(rec.get("reason") or "").strip():
            errors.append(f"{rid}_reason_empty")
        checks.append({"id": f"{rid}_preauth_deadline", "ok": True, "detail": {"level": level, "deadline": rec.get("deadline_absolute")}})
    return {"ok": not errors, "errors": errors, "checks": checks}


def signer_status(aes_root: Path, preauth: dict[str, Any], signer_file: str | None) -> dict[str, Any]:
    path_s = signer_file or os.environ.get("AES_RESIDUAL_EVENT_PRIVATE_KEY_FILE")
    result = {
        "required_for_execute": True,
        "available": False,
        "matches_pinned_public_key": False,
        "material_logged": False,
        "source": "env_or_cli_pointer_only",
    }
    if not path_s:
        return result
    p = Path(path_s)
    if not p.is_file():
        return result
    try:
        pem = p.read_text(encoding="utf-8")
        src = str(aes_root / "src")
        if src not in sys.path:
            sys.path.insert(0, src)
        from aes.r23 import signing as S  # type: ignore
        probe = S.sign_object({"probe": "SWNF_T08_SIGNER_CHECK"}, private_key_pem=pem, key_id="t08-check")
        matched = any(
            S.verify_object_signature(probe, public_key_pem=pub)
            for pub in (preauth.get("ledger_event_public_keys") or [])
            if isinstance(pub, str)
        )
        result.update({"available": True, "matches_pinned_public_key": bool(matched)})
    except Exception as exc:  # noqa: BLE001
        result["error_type"] = type(exc).__name__
        result["error_code"] = getattr(exc, "code", None)
    return result


def plan_actions(state: dict[str, Any], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for rec in records:
        rid = rec["residual_id"]
        if rid in state:
            st = (state[rid] or {}).get("status")
            out.append({"residual_id": rid, "action": "SKIP_ALREADY_IN_LEDGER", "status": st})
        elif rec.get("p1_clean_action") == "SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF":
            out.append({"residual_id": rid, "action": "RESOLVED_BY_P1_CLEAN_HANDOFF_NOT_PROPOSED"})
        else:
            out.append({"residual_id": rid, "action": "PROPOSE"})
    return out


def load_preauth_ledger_state(
    aes_root: Path,
    preauth_path: Path,
    ledger_path: Path,
) -> dict[str, Any]:
    src = str(aes_root / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from aes.r23 import residual_ledger as rl  # type: ignore
    preauth = rl.load_preauth(preauth_path)
    ledger = rl.ResidualLedger(ledger_path, preauth=preauth)
    chain = ledger.validate_chain()
    state = ledger.state() if chain.get("ok") else {}
    return {"rl": rl, "preauth": preauth, "ledger": ledger, "chain": chain, "state": state}


def run_preflight(
    *,
    workspace_root: Path,
    aes_root: Path,
    p1_root: Path,
    packet_path: Path,
    packet_pin_path: Path,
    shared_ledger_path: Path,
    signer_file: str | None = None,
    append_shared_event: bool = False,
    require_chain: bool = True,
) -> dict[str, Any]:
    t0 = time.time()
    pin = packet_pin_path.read_text(encoding="ascii").strip() if packet_pin_path.is_file() else None
    packet = json.loads(packet_path.read_text(encoding="utf-8")) if packet_path.is_file() else None
    packet_check = validate_packet(
        packet, workspace_root=workspace_root, pin_sha256=pin, packet_path=packet_path,
    )
    now_s = utc_now()
    shared_verify = SE.verify_segment(shared_ledger_path)
    preauth_path = aes_root / "AMBP" / "governance" / "RESIDUAL-PREAUTH.json"
    ledger_path = aes_root / "AMBP" / "governance" / "RESIDUAL-LEDGER.jsonl"
    aes_mod_error: str | None = None
    preauth: dict[str, Any] = {}
    chain: dict[str, Any] = {}
    state: dict[str, Any] = {}
    rl = None
    try:
        loaded = load_preauth_ledger_state(aes_root, preauth_path, ledger_path)
        rl = loaded["rl"]
        preauth = loaded["preauth"]
        chain = loaded["chain"]
        state = loaded["state"]
    except Exception as exc:  # noqa: BLE001
        aes_mod_error = f"{type(exc).__name__}:{getattr(exc, 'code', '')}"
    gate = G.evaluate(aes_root, p1_root, double_read=True)
    records = packet_check.get("records") or []
    preauth_check = validate_against_preauth_and_deadlines(
        records,
        preauth=preauth,
        now_s=now_s,
        subject_digest=(gate.get("observed") or {}).get("subject_digest") or "",
    ) if preauth else {"ok": False, "errors": ["PREAUTH_UNAVAILABLE"], "checks": []}
    signer = signer_status(aes_root, preauth, signer_file) if preauth else {
        "required_for_execute": True, "available": False, "matches_pinned_public_key": False,
        "material_logged": False, "source": "env_or_cli_pointer_only",
    }
    plan = plan_actions(state, records) if records else []
    ledger_chain_ok = bool(chain.get("ok")) if chain else False
    packet_ok = bool(packet_check.get("ok") and preauth_check.get("ok") and shared_verify.get("ok"))
    if not packet_ok or (require_chain and not ledger_chain_ok):
        status = "PREFLIGHT_FAIL_PACKET_OR_SCHEMA"
        exit_code = 4
    elif not gate.get("clean"):
        status = "BLOCKED_P1_NOT_CLEAN"
        exit_code = 2
    elif not (signer.get("available") and signer.get("matches_pinned_public_key")):
        status = "BLOCKED_SIGNER_UNAVAILABLE"
        exit_code = 3
    else:
        status = "READY_TO_EXECUTE"
        exit_code = 0
    receipt = {
        "schema": "SWNF_T08_PREFLIGHT_RECEIPT_V1",
        "created_at_utc": now_s,
        "packet_id": (packet or {}).get("packet_id") if isinstance(packet, dict) else None,
        "packet_path": "fleet/l1l2-lite/residual-append/PACKET.json",
        "packet_sha256": sha256_file(packet_path) if packet_path.is_file() else None,
        "packet_pin_sha256": pin,
        "packet_check": packet_check,
        "preauth_check": preauth_check,
        "preauth_policy_digest": preauth.get("preauth_policy_digest"),
        "ledger_path": "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl",
        "ledger_chain": chain,
        "ledger_chain_ok": ledger_chain_ok,
        "aes_module_error": aes_mod_error,
        "p1_gate": gate,
        "signer": signer,
        "planned_actions": plan,
        "shared_segment_verify": shared_verify,
        "status": status,
        "exit_code": exit_code,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "duration_s": round(time.time() - t0, 3),
    }
    if append_shared_event:
        key = hashlib.sha256(
            f"T08_PREFLIGHT|{status}|{gate.get('closure_sha256')}|{(gate.get('observed') or {}).get('subject_digest')}|"
            f"{signer.get('available')}|{signer.get('matches_pinned_public_key')}".encode("utf-8")
        ).hexdigest()
        ev = SE.append_event(
            shared_ledger_path,
            "T08_RESIDUAL_APPEND_PREFLIGHT",
            {
                "idempotency_key": key,
                "status": status,
                "exit_code": exit_code,
                "p1_gate_clean": bool(gate.get("clean")),
                "closure_sha256": gate.get("closure_sha256"),
                "observed_subject": (gate.get("observed") or {}).get("subject_digest"),
                "signer_available": bool(signer.get("available") and signer.get("matches_pinned_public_key")),
                "packet_sha256": receipt["packet_sha256"],
                "receipt_sha256": None,
            },
            task_id="T08",
            idempotency_key=key,
        )
        receipt["shared_ledger_event"] = {
            "appended": ev.get("appended"),
            "reason": ev.get("reason"),
            "event_digest": (ev.get("event") or {}).get("event_digest"),
        }
    return receipt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace-root", default=None)
    ap.add_argument("--aes-root", default=None)
    ap.add_argument("--p1-root", default=None)
    ap.add_argument("--packet", default=None)
    ap.add_argument("--packet-pin", default=None)
    ap.add_argument("--shared-ledger", default=None)
    ap.add_argument("--receipt-dir", default=None)
    ap.add_argument("--signer-key-file", default=None)
    ap.add_argument("--append-shared-event", action="store_true")
    args = ap.parse_args()
    pkg_root = Path(__file__).resolve().parents[1]
    workspace = Path(args.workspace_root).resolve() if args.workspace_root else Path(__file__).resolve().parents[4]
    aes_root = Path(args.aes_root).resolve() if args.aes_root else workspace / "AES"
    p1_root = Path(args.p1_root).resolve() if args.p1_root else workspace / "construction" / "AES-P1-UPGRADE-2026-12-28-01"
    packet_path = Path(args.packet).resolve() if args.packet else pkg_root / "PACKET.json"
    packet_pin = Path(args.packet_pin).resolve() if args.packet_pin else pkg_root / "PACKET.sha256"
    shared_ledger = Path(args.shared_ledger).resolve() if args.shared_ledger else Path(
        os.environ.get(
            "SWNF_SHARED_LEDGER",
            str(workspace.parent / "E12 & SUNF-VNMCE_Workspace" / "SWNF_Workspace" / "SHARED-RECEIPT-ACCOUNT.jsonl")
            if (workspace.parent / "E12 & SUNF-VNMCE_Workspace").is_dir()
            else workspace / "SHARED-RECEIPT-ACCOUNT.jsonl",
        )
    )
    receipt_dir = Path(args.receipt_dir).resolve() if args.receipt_dir else None
    receipt = run_preflight(
        workspace_root=workspace,
        aes_root=aes_root,
        p1_root=p1_root,
        packet_path=packet_path,
        packet_pin_path=packet_pin,
        shared_ledger_path=shared_ledger,
        signer_file=args.signer_key_file,
        append_shared_event=args.append_shared_event,
    )
    if receipt_dir is not None:
        receipt_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        full = dict(receipt)
        out = receipt_dir / f"PREFLIGHT-{stamp}.json"
        out.write_text(json.dumps(full, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (receipt_dir / "PREFLIGHT-LATEST.json").write_text(
            json.dumps(full, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        receipt["receipt_path"] = str(out)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return int(receipt["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
