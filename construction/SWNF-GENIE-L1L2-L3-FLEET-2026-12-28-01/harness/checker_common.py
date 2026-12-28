#!/usr/bin/env python3
"""Shared validation/parsing helpers for L3 checker decisions."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

ALLOWED_VERDICTS = {"SUPPORTED", "REFUTED", "UNVERIFIED"}
ALLOWED_OVERALL = {"SUPPORTED", "FINDINGS_PRESENT", "UNVERIFIED"}
REQUIRED_DECISION_KEYS = {
    "schema",
    "ticket_id",
    "seat_id",
    "model",
    "model_mismatch",
    "standard_version",
    "standard_sha256",
    "subject_sha256",
    "prior_classification_present",
    "prior_classification_content_used",
    "same_model_bounded",
    "read_only",
    "claims",
    "overall_verdict",
    "notes",
}


def expected_binding(ticket_id: str, seat_id: str) -> dict[str, Any]:
    subj = C.read_json(C.CONTROL / "CHECKER-SUBJECT.json")
    return {
        "ticket_id": ticket_id,
        "seat_id": seat_id,
        "standard_version": C.STANDARD_VERSION,
        "standard_sha256": C.STANDARD_SHA256,
        "subject_id": subj["subject_id"],
        "subject_sha256": subj["subject_sha256"],
    }


def extract_single_json_object(text: str) -> tuple[Any | None, str | None]:
    if not isinstance(text, str):
        return None, "not_text"
    s = text.strip()
    # Strip a single Markdown fence if present.
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", s, re.S)
    if m:
        s = m.group(1).strip()
    try:
        return json.loads(s), None
    except Exception:
        pass
    start = s.find("{")
    end = s.rfind("}")
    if start >= 0 and end > start:
        try:
            return json.loads(s[start:end + 1]), None
        except Exception as exc:
            return None, f"json_parse_error:{exc}"
    return None, "no_json_object_found"


def parse_claude_cli_output(stdout_text: str) -> dict[str, Any]:
    """Parse Claude Code `--output-format json` output and the nested decision JSON."""
    outer = None
    parse_errors: list[str] = []
    try:
        outer = json.loads(stdout_text)
    except Exception:
        for line in reversed([ln for ln in stdout_text.splitlines() if ln.strip()]):
            try:
                outer = json.loads(line)
                break
            except Exception as exc:
                parse_errors.append(str(exc))
    if not isinstance(outer, dict):
        return {
            "outer_ok": False,
            "outer": None,
            "parse_errors": parse_errors or ["outer_not_json_object"],
            "result_text": None,
            "decision": None,
            "decision_error": "outer_not_json_object",
            "model_usage_keys": None,
        }
    result_text = outer.get("result")
    decision, derr = extract_single_json_object(result_text) if isinstance(result_text, str) else (None, "result_not_text")
    return {
        "outer_ok": True,
        "outer": outer,
        "parse_errors": parse_errors,
        "result_text": result_text,
        "decision": decision,
        "decision_error": derr,
        "model_usage_keys": sorted((outer.get("modelUsage") or {}).keys()) if isinstance(outer.get("modelUsage"), dict) else None,
    }


def parse_opencode_json_output(stdout_text: str) -> dict[str, Any]:
    """Parse OpenCode `run --format json` NDJSON events and extract the final JSON decision."""
    events: list[dict[str, Any]] = []
    parse_errors: list[str] = []
    for line in stdout_text.splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            ev = json.loads(s)
            if isinstance(ev, dict):
                events.append(ev)
        except Exception as exc:
            parse_errors.append(str(exc))
    text_parts: list[str] = []
    event_types: list[str] = []
    tokens_total = 0
    tokens_input = 0
    tokens_output = 0
    cost_total = 0.0
    session_ids: list[str] = []
    error_events: list[dict[str, Any]] = []
    for ev in events:
        et = ev.get("type")
        event_types.append(str(et))
        if isinstance(ev.get("sessionID"), str) and ev["sessionID"] not in session_ids:
            session_ids.append(ev["sessionID"])
        part = ev.get("part") if isinstance(ev.get("part"), dict) else {}
        if et == "text" and isinstance(part.get("text"), str):
            text_parts.append(part["text"])
        if et == "step_finish":
            tk = part.get("tokens") if isinstance(part.get("tokens"), dict) else {}
            tokens_total += int(tk.get("total") or 0)
            tokens_input += int(tk.get("input") or 0)
            tokens_output += int(tk.get("output") or 0)
            try:
                cost_total += float(part.get("cost") or 0.0)
            except Exception:
                pass
        if et == "error":
            error_events.append(ev)
    decision = None
    derr = None
    # Try each text part first, then joins (chunks may split a JSON object).
    candidates = list(reversed(text_parts))
    if text_parts:
        candidates.append("".join(text_parts))
        candidates.append("\n".join(text_parts))
    for cand in candidates:
        decision, derr = extract_single_json_object(cand)
        if isinstance(decision, dict):
            break
    if decision is None and not derr:
        derr = "no_text_event_with_decision"
    return {
        "events_ok": bool(events) and not parse_errors,
        "event_count": len(events),
        "event_types": event_types,
        "session_ids": session_ids,
        "text_parts": text_parts,
        "text": "".join(text_parts),
        "decision": decision,
        "decision_error": derr,
        "tokens": {"total": tokens_total, "input": tokens_input, "output": tokens_output},
        "cost": cost_total,
        "error_events": error_events,
    }


def parse_model_from_opencode_logs(stderr_text: str) -> dict[str, Any]:
    """Extract provider/model observations from OpenCode INFO logs."""
    pairs: list[tuple[str, str]] = []
    for line in stderr_text.splitlines():
        pm = re.search(r"llm\.provider=([^\s]+)", line)
        mm = re.search(r"llm\.model=([^\s]+)", line)
        if pm and mm:
            pairs.append((pm.group(1), mm.group(1)))
    models = sorted({m for _, m in pairs})
    providers = sorted({p for p, _ in pairs})
    ok = bool(pairs) and models == [C.MODEL_ID] and providers == ["opencode-go"]
    return {
        "ok": ok,
        "verified": bool(pairs),
        "providers": providers,
        "models": models,
        "pair_count": len(pairs),
        "model_usage_keys": models,
    }


def validate_decision(decision: Any, *, ticket_id: str, seat_id: str) -> tuple[bool, list[str], dict[str, Any] | None]:
    exp = expected_binding(ticket_id, seat_id)
    errors: list[str] = []
    if not isinstance(decision, dict):
        return False, ["decision_not_object"], None
    keys = set(decision.keys())
    missing = sorted(REQUIRED_DECISION_KEYS - keys)
    extra = sorted(keys - REQUIRED_DECISION_KEYS)
    if missing:
        errors.append("missing_keys:" + ",".join(missing))
    if extra:
        errors.append("extra_keys:" + ",".join(extra))
    if decision.get("schema") != "L3_CHECKER_DECISION_V1":
        errors.append("schema_mismatch")
    for key in ("ticket_id", "seat_id", "standard_version", "standard_sha256", "subject_sha256"):
        if decision.get(key) != exp[key]:
            errors.append(f"{key}_mismatch")
    if decision.get("model") != C.MODEL_ID:
        errors.append("model_field_mismatch")
    hard_bools = {
        "model_mismatch": False,
        "prior_classification_present": True,
        "prior_classification_content_used": False,
        "same_model_bounded": True,
        "read_only": True,
    }
    for key, expected in hard_bools.items():
        if decision.get(key) is not expected:
            errors.append(f"{key}_must_be_{str(expected).lower()}")
    claims = decision.get("claims")
    if not isinstance(claims, list) or len(claims) != 3:
        errors.append("claims_must_be_list_of_3")
        claims = []
    seen: dict[str, dict[str, Any]] = {}
    for cl in claims:
        if not isinstance(cl, dict):
            errors.append("claim_not_object")
            continue
        cid = cl.get("claim_id")
        if cid not in {"C1", "C2", "C3"} or cid in seen:
            errors.append(f"claim_id_invalid_or_duplicate:{cid}")
            continue
        if cl.get("verdict") not in ALLOWED_VERDICTS:
            errors.append(f"claim_verdict_invalid:{cid}")
        if not isinstance(cl.get("reason"), str) or not cl.get("reason", "").strip():
            errors.append(f"claim_reason_missing:{cid}")
        refs = cl.get("evidence_refs")
        if not isinstance(refs, list) or not refs or not all(isinstance(r, str) and r.strip() for r in refs):
            errors.append(f"claim_evidence_refs_missing:{cid}")
        seen[cid] = cl
    if set(seen) != {"C1", "C2", "C3"}:
        errors.append("claim_ids_must_be_C1_C2_C3")
    overall = decision.get("overall_verdict")
    if overall not in ALLOWED_OVERALL:
        errors.append("overall_verdict_invalid")
    if seen and all(cl.get("verdict") in ALLOWED_VERDICTS for cl in seen.values()):
        computed = "SUPPORTED" if all(cl.get("verdict") == "SUPPORTED" for cl in seen.values()) else "FINDINGS_PRESENT"
        if overall != computed:
            errors.append(f"overall_verdict_consistency:{overall}!={computed}")
    if not isinstance(decision.get("notes"), list):
        errors.append("notes_must_be_list")
    normalized = {"claims": {k: seen[k] for k in sorted(seen)}} if seen else None
    return not errors, errors, normalized


def build_envelope(
    *,
    ticket_id: str,
    seat_id: str,
    route: str,
    decision: Any,
    parse_result: dict[str, Any] | None,
    brief_sha256: str | None,
    model_usage_keys: list[str] | None,
    model_gate_pass: bool,
    read_only_evidence: dict[str, Any],
    raw_refs: dict[str, Any],
    extra_errors: list[str] | None = None,
) -> dict[str, Any]:
    ok, errors, _ = validate_decision(decision, ticket_id=ticket_id, seat_id=seat_id)
    all_errors = list(extra_errors or []) + ([] if ok else errors)
    if not model_gate_pass:
        all_errors.append("model_hard_gate_failed")
    exp = expected_binding(ticket_id, seat_id)
    status = "VALID" if not all_errors else "INVALID"
    env = {
        "schema": "SWNF_L3_CHECKER_DECISION_ENVELOPE_V1",
        "created_at_utc": C.utc_now(),
        "ticket_id": ticket_id,
        "seat_id": seat_id,
        "route": route,
        "status": status,
        "errors": all_errors,
        "decision": decision,
        "decision_digest": C.digest_obj(decision) if isinstance(decision, dict) else None,
        "binding": {
            "ticket_id": ticket_id,
            "seat_id": seat_id,
            "standard_version": exp["standard_version"],
            "standard_sha256": exp["standard_sha256"],
            "subject_id": exp["subject_id"],
            "subject_sha256": exp["subject_sha256"],
            "brief_sha256": brief_sha256,
            "model_expected": C.MODEL_ID,
            "model_canonical_expected": C.CANONICAL_MODEL_ID,
            "model_usage_keys": model_usage_keys,
            "model_gate_pass": bool(model_gate_pass),
            "same_model_bounded": True,
            "prior_classification_present": True,
            "prior_classification_content_used": False,
            "read_only_evidence": read_only_evidence,
        },
        "raw": raw_refs,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": C.HOST_AUTHENTICITY_VERIFIED,
    }
    return env


def parse_ok(parse_result: dict[str, Any]) -> tuple[bool, list[str]]:
    errs: list[str] = []
    if not parse_result.get("outer_ok"):
        errs.append("claude_outer_json_missing")
    outer = parse_result.get("outer") or {}
    if outer.get("is_error") is not False:
        errs.append("claude_is_error_not_false")
    if outer.get("subtype") not in (None, "success"):
        errs.append("claude_subtype_not_success")
    if not parse_result.get("decision") or parse_result.get("decision_error"):
        errs.append("decision_json_missing:" + str(parse_result.get("decision_error")))
    return not errs, errs


def claude_model_gate(parse_result: dict[str, Any]) -> tuple[bool, list[str]]:
    keys = parse_result.get("model_usage_keys")
    ok = isinstance(keys, list) and keys == [C.MODEL_ID]
    return ok, ([] if ok else [f"model_usage_keys_not_exact:{keys}"])
