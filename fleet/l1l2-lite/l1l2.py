#!/usr/bin/env python3
"""Thin, one-shot L1/L2 helpers for SWNF GENIE fleet.

Not a runtime, daemon, scheduler, or second ledger. The shared receipt account
is the canonical append-only coordination record for this ticket; the L1
projection is a deterministic, deletable view of this ticket's own segment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
SEGMENT_ID = "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28"
TRACK_ID = "fleet-l1l2-l3"
COMMISSION_ID = "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01"
CLAIM_CEILING = "TEST_ENV_ONLY"
DEFAULT_LEDGER = Path(
    os.environ.get(
        "SWNF_SHARED_LEDGER",
        r"C:\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace\SWNF_Workspace\SHARED-RECEIPT-ACCOUNT.jsonl",
    )
)
DEFAULT_PROJECTION_DIR = HERE / "projection"
STATE_DIR = HERE / "state"
DISPATCH_DIR = HERE / "dispatches"

ALLOWED_SEATS = {
    "codex-main",
    "seat2-claude-code",
    "seat3-opencode",
    "muse",
    "owner",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def canon(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def digest_obj(obj: Any) -> str:
    return "sha256:" + sha256_text(canon(obj))


def sha256_file(path: Path | str) -> str:
    p = Path(path)
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path | str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex[:8])
    tmp.write_bytes(data)
    os.replace(tmp, path)


def write_json(path: Path, obj: Any) -> None:
    write_bytes_atomic(path, (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def append_jsonl(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = (canon(obj) + "\n").encode("utf-8")
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o666)
    try:
        os.write(fd, line)
    finally:
        os.close(fd)


def _true_if_present(obj: Any, keys: set[str]) -> list[str]:
    hits: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in keys and v is True:
                hits.append(k)
            hits.extend(_true_if_present(v, keys))
    elif isinstance(obj, list):
        for v in obj:
            hits.extend(_true_if_present(v, keys))
    return hits


def validate_label(label: dict[str, Any]) -> tuple[bool, list[str], str | None]:
    errors: list[str] = []
    if not isinstance(label, dict):
        return False, ["label must be a JSON object"], None
    if label.get("schema") != "SWNF_L2_DISPATCH_LABEL_V1":
        errors.append("schema must be SWNF_L2_DISPATCH_LABEL_V1")

    ticket_id = label.get("ticket_id")
    if not isinstance(ticket_id, str) or not ticket_id.strip():
        errors.append("ticket_id missing/empty")
    tk = label.get("ticket_kind")
    if tk not in {"AES", "NON_AES"}:
        errors.append("ticket_kind must be AES or NON_AES")
    sce = label.get("single_clear_ticket")
    if not isinstance(sce, bool):
        errors.append("single_clear_ticket must be boolean")

    who = label.get("who")
    if not isinstance(who, dict):
        errors.append("who must be object with executor_seat and reviewer_seat")
    else:
        for k in ("executor_seat", "reviewer_seat"):
            v = who.get(k)
            if not isinstance(v, str) or not v.strip():
                errors.append(f"who.{k} missing/empty")
            elif v not in ALLOWED_SEATS:
                errors.append(f"who.{k} unknown seat: {v}")

    track = label.get("track")
    if not isinstance(track, str) or not track.strip():
        errors.append("track missing/empty")

    ticket = label.get("ticket")
    if not isinstance(ticket, dict):
        errors.append("ticket must be object")
    else:
        if not isinstance(ticket.get("summary"), str) or not ticket.get("summary", "").strip():
            errors.append("ticket.summary missing/empty")
        if not isinstance(ticket.get("work_order_path"), str) or not ticket.get("work_order_path", "").strip():
            errors.append("ticket.work_order_path missing/empty")

    dr = label.get("decision_return")
    if not isinstance(dr, dict):
        errors.append("decision_return must be object")
    else:
        auth = dr.get("authority")
        if auth != "AES_LEDGER_PLUS_SEAT2":
            errors.append("decision_return.authority must be AES_LEDGER_PLUS_SEAT2 (no new Owner gate/UAC)")
        if not isinstance(dr.get("ledger_ref"), str) or not dr.get("ledger_ref", "").strip():
            errors.append("decision_return.ledger_ref missing/empty")
        if not isinstance(dr.get("checker_seat"), str) or not dr.get("checker_seat", "").strip():
            errors.append("decision_return.checker_seat missing/empty")
        elif dr.get("checker_seat") not in ALLOWED_SEATS:
            errors.append(f"decision_return.checker_seat unknown seat: {dr.get('checker_seat')}")

    if label.get("l2_authority") != "DISPATCH_ONLY":
        errors.append("l2_authority must be DISPATCH_ONLY")
    if label.get("l2_judges_completion") is not False:
        errors.append("l2_judges_completion must be false")

    forbidden_true = _true_if_present(label, {
        "new_owner_acceptance_gate",
        "requires_owner_uac",
        "owner_uac_required",
        "l2_judges_completion",
    })
    if forbidden_true:
        errors.append("forbidden authority flags true: " + ",".join(sorted(set(forbidden_true))))

    route: str | None = None
    if tk == "AES":
        route = "L2_GM_DISPATCH"
        if label.get("route") not in (None, "L2_GM_DISPATCH"):
            errors.append("AES tickets cannot bypass L2; route must be L2_GM_DISPATCH")
    elif tk == "NON_AES":
        if sce is True:
            route = "DIRECT_L3_NON_AES"
            if label.get("route") not in (None, "DIRECT_L3_NON_AES"):
                errors.append("route must be DIRECT_L3_NON_AES for non-AES single clear ticket")
        else:
            route = "L2_GM_DISPATCH"
            if label.get("route") not in (None, "L2_GM_DISPATCH"):
                errors.append("route must be L2_GM_DISPATCH")
    return not errors, errors, route


def _load_own_segment(ledger_path: Path) -> list[dict[str, Any]]:
    if not ledger_path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in ledger_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("segment_id") == SEGMENT_ID:
            rows.append(ev)
    return rows


def _verify_own_chain(rows: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    prev = "sha256:" + "0" * 64
    for i, ev in enumerate(rows, start=1):
        if ev.get("segment_seq") != i:
            errors.append(f"seq mismatch at {i}: {ev.get('segment_seq')}")
        if ev.get("segment_prev_digest") != prev:
            errors.append(f"prev digest mismatch at {i}")
        body = {k: v for k, v in ev.items() if k != "event_digest"}
        if digest_obj(body) != ev.get("event_digest"):
            errors.append(f"event digest mismatch at {i}")
        prev = ev.get("event_digest")
    return errors


def append_shared_event(ledger_path: Path, event_type: str, payload: dict[str, Any], *, task_id: str | None = None) -> dict[str, Any]:
    rows = _load_own_segment(ledger_path)
    seq = len(rows) + 1
    prev = rows[-1].get("event_digest") if rows else "sha256:" + "0" * 64
    body = {
        "schema": "SWNF_SHARED_RECEIPT_EVENT_V1",
        "ts_utc": utc_now(),
        "ts_local": local_now(),
        "track_id": TRACK_ID,
        "segment_id": SEGMENT_ID,
        "ticket_id": COMMISSION_ID,
        "task_id": task_id,
        "actor": "codex-main",
        "event_type": event_type,
        "segment_seq": seq,
        "segment_prev_digest": prev,
        "payload": payload,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    ev = dict(body)
    ev["event_digest"] = digest_obj(body)
    line = (canon(ev) + "\n").encode("utf-8")
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(ledger_path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o666)
    try:
        os.write(fd, line)
    finally:
        os.close(fd)
    return ev


def cmd_validate_label(args: argparse.Namespace) -> int:
    label = read_json(args.label)
    ok, errors, route = validate_label(label)
    out = {
        "schema": "SWNF_L2_LABEL_VALIDATION_V1",
        "validated_at_utc": utc_now(),
        "label_path": str(Path(args.label)),
        "ok": ok,
        "routing_decision": route,
        "errors": errors,
        "l2_judges_completion": False,
        "claim_ceiling": CLAIM_CEILING,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def cmd_dispatch(args: argparse.Namespace) -> int:
    label_path = Path(args.label)
    wo_path = Path(args.work_order)
    label = read_json(label_path)
    ok, errors, route = validate_label(label)
    wo = read_json(wo_path)
    wo_errors: list[str] = []
    if wo.get("schema") != "SWNF_WORK_ORDER_V1":
        wo_errors.append("work order schema must be SWNF_WORK_ORDER_V1")
    if wo.get("work_order_id") != label.get("ticket_id"):
        wo_errors.append("work_order_id must equal label.ticket_id")
    if wo.get("ticket_kind") != label.get("ticket_kind"):
        wo_errors.append("work order ticket_kind must equal label.ticket_kind")
    if not isinstance(wo.get("acceptance"), list) or not wo.get("acceptance"):
        wo_errors.append("work order acceptance must be a non-empty list")
    if not isinstance(wo.get("subject_ref"), str) or not wo.get("subject_ref", "").strip():
        wo_errors.append("work order subject_ref missing/empty")

    if not ok or wo_errors:
        print(json.dumps({
            "schema": "SWNF_L2_DISPATCH_RESULT_V1",
            "ok": False,
            "errors": errors + wo_errors,
            "routing_decision": route,
        }, ensure_ascii=False, indent=2))
        return 1

    if route == "DIRECT_L3_NON_AES":
        print(json.dumps({
            "schema": "SWNF_L2_DISPATCH_RESULT_V1",
            "ok": True,
            "dispatched_by_l2": False,
            "routing_decision": route,
            "note": "NON_AES single clear ticket bypasses L2; no L2 dispatch record or event was written.",
        }, ensure_ascii=False, indent=2))
        return 0

    ledger_path = Path(args.ledger) if args.ledger else DEFAULT_LEDGER
    label_digest = sha256_file(label_path)
    wo_digest = sha256_file(wo_path)
    dispatch_id = "L2-" + sha256_text(canon({
        "ticket_id": label["ticket_id"],
        "label_sha256": label_digest,
        "work_order_sha256": wo_digest,
    }))[:16]
    record = {
        "schema": "SWNF_L2_DISPATCH_RECORD_V1",
        "dispatch_id": dispatch_id,
        "created_at_utc": utc_now(),
        "ticket_id": label["ticket_id"],
        "ticket_kind": label["ticket_kind"],
        "routing_decision": route,
        "label": label,
        "label_sha256": label_digest,
        "work_order_path": str(wo_path),
        "work_order_sha256": wo_digest,
        "l2_authority": "DISPATCH_ONLY",
        "l2_judges_completion": False,
        "decision_return": label["decision_return"],
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out_dir = Path(args.out_root) if args.out_root else HERE
    rec_path = out_dir / "dispatches" / f"{label['ticket_id']}.json"
    if rec_path.is_file():
        prior = read_json(rec_path)
        # created_at_utc is telemetry, not dispatch identity; a retry of the
        # same immutable label+work-order pair is idempotent.
        # created_at_utc and the textual work_order_path spelling are telemetry;
        # the label digest already binds the absolute work_order_path string.
        stable_keys = [k for k in record if k not in {"created_at_utc", "work_order_path"}]
        if prior.get("dispatch_id") == dispatch_id and all(prior.get(k) == record.get(k) for k in stable_keys):
            print(json.dumps({
                "schema": "SWNF_L2_DISPATCH_RESULT_V1",
                "ok": True,
                "idempotent": True,
                "dispatch_id": dispatch_id,
                "ticket_id": label["ticket_id"],
                "routing_decision": route,
                "dispatch_record_path": str(rec_path),
            }, ensure_ascii=False, indent=2))
            return 0
        print(json.dumps({
            "schema": "SWNF_L2_DISPATCH_RESULT_V1",
            "ok": False,
            "errors": ["DISPATCH_ID_CONFLICT: existing dispatch record differs; use a new ticket_id/revision"],
            "dispatch_record_path": str(rec_path),
        }, ensure_ascii=False, indent=2))
        return 1

    write_json(rec_path, record)
    append_jsonl(out_dir / "state" / "dispatch-log.jsonl", {
        "schema": "SWNF_L2_DISPATCH_LOG_EVENT_V1",
        "ts_utc": utc_now(),
        "dispatch_id": dispatch_id,
        "ticket_id": label["ticket_id"],
        "ticket_kind": label["ticket_kind"],
        "routing_decision": route,
        "label_sha256": label_digest,
        "work_order_sha256": wo_digest,
        "l2_judges_completion": False,
    })
    payload = {
        "dispatch_id": dispatch_id,
        "ticket_id": label["ticket_id"],
        "ticket_kind": label["ticket_kind"],
        "routing_decision": route,
        "track": label["track"],
        "executor_seat": label["who"]["executor_seat"],
        "reviewer_seat": label["who"]["reviewer_seat"],
        "decision_return": label["decision_return"],
        "label_sha256": label_digest,
        "work_order_sha256": wo_digest,
        "l2_judges_completion": False,
        "l2_authority": "DISPATCH_ONLY",
    }
    ev = append_shared_event(ledger_path, "L2_DISPATCH", payload, task_id="T03")
    print(json.dumps({
        "schema": "SWNF_L2_DISPATCH_RESULT_V1",
        "ok": True,
        "idempotent": False,
        "dispatch_id": dispatch_id,
        "ticket_id": label["ticket_id"],
        "routing_decision": route,
        "dispatch_record_path": str(rec_path),
        "shared_ledger_event_digest": ev["event_digest"],
        "shared_ledger_seq": ev["segment_seq"],
        "l2_judges_completion": False,
    }, ensure_ascii=False, indent=2))
    return 0


def _projection_entries(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for ev in rows:
        payload = ev.get("payload") or {}
        entries.append({
            "schema": "SWNF_L1_COORDINATION_PROJECTION_ENTRY_V1",
            "projected_seq": ev.get("segment_seq"),
            "source_seq": ev.get("segment_seq"),
            "source_event_digest": ev.get("event_digest"),
            "ts_utc": ev.get("ts_utc"),
            "task_id": ev.get("task_id"),
            "event_type": ev.get("event_type"),
            "payload_digest": digest_obj(payload),
            "ok": payload.get("ok"),
            "ticket_id": payload.get("ticket_id") if isinstance(payload.get("ticket_id"), str) else None,
            "routing_decision": payload.get("routing_decision"),
        })
    return entries


def _projection_target(ledger_path: Path) -> dict[str, Any]:
    rows = _load_own_segment(ledger_path)
    chain_errors = _verify_own_chain(rows)
    entries = _projection_entries(rows)
    jsonl_bytes = "".join(canon(e) + "\n" for e in entries).encode("utf-8")
    current = {
        "schema": "SWNF_L1_COORDINATION_CURRENT_V1",
        "ticket_id": COMMISSION_ID,
        "segment_id": SEGMENT_ID,
        "generated_from_ledger_only": True,
        "projection_is_truth": False,
        "ledger_path": str(ledger_path),
        "ledger_event_count": len(rows),
        "ledger_head_digest": rows[-1].get("event_digest") if rows else None,
        "ledger_chain_errors": chain_errors,
        "projection_entries_digest": sha256_bytes(jsonl_bytes),
        "projection_entry_count": len(entries),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    current_bytes = (json.dumps(current, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    md_lines = [
        "# L1 Thin Coordination Projection",
        "",
        "> Derived view only; canonical record is the shared receipt account own segment.",
        "> If this file conflicts with the ledger, the ledger wins and this projection is rebuilt.",
        "",
        f"- segment_id: `{SEGMENT_ID}`",
        f"- canonical_ledger: `{ledger_path}`",
        f"- ledger_event_count: `{len(rows)}`",
        f"- ledger_head_digest: `{current['ledger_head_digest']}`",
        f"- projection_is_truth: `false`",
        f"- chain_errors: `{len(chain_errors)}`",
        "",
        "| seq | task | event | ok | routing | event_digest |",
        "|---:|---|---|---|---|---|",
    ]
    for e in entries:
        md_lines.append(
            f"| {e['projected_seq']} | {e.get('task_id')} | {e.get('event_type')} | "
            f"{e.get('ok')} | {e.get('routing_decision')} | `{str(e['source_event_digest'])[:18]}…` |"
        )
    md_bytes = ("\n".join(md_lines) + "\n").encode("utf-8")
    hashes = {
        "PROJECTION.jsonl": sha256_bytes(jsonl_bytes),
        "CURRENT.json": sha256_bytes(current_bytes),
        "COORDINATION.md": sha256_bytes(md_bytes),
    }
    core_digest = sha256_bytes(canon(hashes).encode("utf-8"))
    return {
        "rows": rows,
        "entries": entries,
        "chain_errors": chain_errors,
        "files": {
            "PROJECTION.jsonl": jsonl_bytes,
            "CURRENT.json": current_bytes,
            "COORDINATION.md": md_bytes,
        },
        "core_hashes": hashes,
        "core_digest": core_digest,
        "digest_doc": {
            "schema": "SWNF_L1_PROJECTION_DIGEST_V1",
            "segment_id": SEGMENT_ID,
            "ledger_event_count": len(rows),
            "ledger_head_digest": current["ledger_head_digest"],
            "core_hashes": hashes,
            "core_digest": core_digest,
            "projection_is_truth": False,
            "claim_ceiling": CLAIM_CEILING,
        },
    }


def _check_existing_projection(pdir: Path, target: dict[str, Any]) -> dict[str, Any]:
    if not pdir.is_dir():
        return {"exists": False, "matches": False, "reason": "PROJECTION_DIR_MISSING", "mismatches": []}
    digest_path = pdir / "PROJECTION.digest.json"
    mismatches: list[str] = []
    for name, expected_bytes in target["files"].items():
        p = pdir / name
        if not p.is_file():
            mismatches.append(f"missing:{name}")
        elif p.read_bytes() != expected_bytes:
            mismatches.append(f"content_differs:{name}")
    if not digest_path.is_file():
        mismatches.append("missing:PROJECTION.digest.json")
    else:
        try:
            doc = read_json(digest_path)
            if doc.get("core_digest") != target["core_digest"]:
                mismatches.append("core_digest_differs")
        except Exception:
            mismatches.append("digest_unreadable")
    return {
        "exists": True,
        "matches": not mismatches,
        "reason": "MATCH" if not mismatches else "PROJECTION_CONFLICT_CANONICAL_LEDGER_WINS",
        "mismatches": mismatches,
    }


def cmd_project(args: argparse.Namespace) -> int:
    ledger_path = Path(args.ledger) if args.ledger else DEFAULT_LEDGER
    pdir = Path(args.dir) if args.dir else DEFAULT_PROJECTION_DIR
    target = _projection_target(ledger_path)
    if target["chain_errors"]:
        print(json.dumps({
            "schema": "SWNF_L1_PROJECTION_BUILD_V1",
            "ok": False,
            "error": "CANONICAL_LEDGER_CHAIN_INVALID",
            "chain_errors": target["chain_errors"],
        }, ensure_ascii=False, indent=2))
        return 2
    before = _check_existing_projection(pdir, target)
    conflict = before["exists"] and not before["matches"]
    pdir.mkdir(parents=True, exist_ok=True)
    # Append-only for the projection JSONL on normal updates; canonical wins if divergent.
    projection_path = pdir / "PROJECTION.jsonl"
    new_bytes = target["files"]["PROJECTION.jsonl"]
    if projection_path.is_file() and not conflict:
        old_bytes = projection_path.read_bytes()
        if new_bytes.startswith(old_bytes):
            if len(new_bytes) > len(old_bytes):
                with projection_path.open("ab") as fh:
                    fh.write(new_bytes[len(old_bytes):])
        else:
            write_bytes_atomic(projection_path, new_bytes)
    else:
        write_bytes_atomic(projection_path, new_bytes)
    for name in ("CURRENT.json", "COORDINATION.md"):
        write_bytes_atomic(pdir / name, target["files"][name])
    write_json(pdir / "PROJECTION.digest.json", target["digest_doc"])
    if conflict:
        append_jsonl(pdir / "CONFLICTS.jsonl", {
            "schema": "SWNF_L1_PROJECTION_CONFLICT_V1",
            "at_utc": utc_now(),
            "resolution": "CANONICAL_LEDGER_WINS",
            "mismatches": before["mismatches"],
            "new_core_digest": target["core_digest"],
            "ledger_head_digest": target["digest_doc"]["ledger_head_digest"],
        })
    print(json.dumps({
        "schema": "SWNF_L1_PROJECTION_BUILD_V1",
        "ok": True,
        "projection_dir": str(pdir),
        "event_count": len(target["rows"]),
        "core_digest": target["core_digest"],
        "conflict_resolved": conflict,
        "conflict_detail": before if conflict else None,
        "projection_is_truth": False,
        "claim_ceiling": CLAIM_CEILING,
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_verify_projection(args: argparse.Namespace) -> int:
    ledger_path = Path(args.ledger) if args.ledger else DEFAULT_LEDGER
    pdir = Path(args.dir) if args.dir else DEFAULT_PROJECTION_DIR
    target = _projection_target(ledger_path)
    existing = _check_existing_projection(pdir, target)
    ok = existing["exists"] and existing["matches"] and not target["chain_errors"]
    print(json.dumps({
        "schema": "SWNF_L1_PROJECTION_VERIFY_V1",
        "ok": ok,
        "projection_dir": str(pdir),
        "ledger_path": str(ledger_path),
        "existing": existing,
        "chain_errors": target["chain_errors"],
        "expected_core_digest": target["core_digest"],
        "canonical_ledger_event_count": len(target["rows"]),
        "projection_is_truth": False,
        "claim_ceiling": CLAIM_CEILING,
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(prog="l1l2")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate-label")
    v.add_argument("--label", required=True)
    d = sub.add_parser("dispatch")
    d.add_argument("--label", required=True)
    d.add_argument("--work-order", required=True)
    d.add_argument("--ledger")
    d.add_argument("--out-root")
    p = sub.add_parser("project")
    p.add_argument("--ledger")
    p.add_argument("--dir")
    vp = sub.add_parser("verify-projection")
    vp.add_argument("--ledger")
    vp.add_argument("--dir")
    args = ap.parse_args()
    return {
        "validate-label": cmd_validate_label,
        "dispatch": cmd_dispatch,
        "project": cmd_project,
        "verify-projection": cmd_verify_projection,
    }[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
