"""PA-ASES Blueprint Compiler canonical OIRP v1.0 contract implementation."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .v1_common import canonical_digest

ROLES = ("explicit", "inferred", "missing", "conflict", "rejected", "delegation")
ROUTE_PATHS = ("NATIVE_DIRECT", "CONTRACT_PROJECTION", "DELTA_REVISION")
COMPILE_PATHS = ("CREATE", "COMPILE", "REVISE", "DELTA", "RCA_REBUILD")
CLAIM_CEILING = "TEST_ENV_ONLY"


class OirpError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _is_owner_speaker(speaker: str | None) -> bool:
    if not speaker:
        return False
    s = speaker.strip().lower()
    return s in {"owner", "user", "人類", "使用者"} or s.startswith("owner:")


def ingest_sources(sources: dict, *, source_root: str | Path | None = None,
                   evidence_root: str | Path | None = None,
                   trusted_evidence: dict | list | None = None,
                   required_locators: list[str] | None = None,
                   store_dir: str | Path | None = None) -> dict:
    """Build an append-only OIRP ledger.

    Model/assistant prose is never promoted to an Owner explicit turn.  Missing
    attachment bytes or hashes are retained as explicit missing items and make
    the ledger blocked instead of being silently filled.
    """
    if not isinstance(sources, dict):
        raise OirpError("OIRP_SOURCES_INVALID", "sources 必須是 JSON object")
    root = Path(source_root).resolve() if source_root else None
    turns = sources.get("turns") or []
    attachments = sources.get("attachments") or []
    if not turns:
        raise OirpError("MISSING_MEMBER", "沒有 Owner 對話來源")
    ledger_items: list[dict] = []
    normalized_turns: list[dict] = []
    errors: list[str] = []
    seen_ids: set[str] = set()
    for idx, turn in enumerate(turns, 1):
        if not isinstance(turn, dict):
            raise OirpError("OIRP_TURN_INVALID", f"turn #{idx} 必須是物件")
        tid = str(turn.get("id") or f"U{idx:02d}")
        if tid in seen_ids:
            raise OirpError("OIRP_TURN_DUPLICATE", f"重複 turn id: {tid}")
        seen_ids.add(tid)
        role = turn.get("role")
        if role not in ROLES:
            # Compatibility with existing sources: owner/assistant speaker
            # without an explicit role is inferred, never explicit.
            role = "explicit" if _is_owner_speaker(turn.get("speaker")) and turn.get("speaker_role") == "owner" else "inferred"
        speaker = str(turn.get("speaker") or "")
        text = str(turn.get("text") or "")
        if role == "explicit" and speaker and not _is_owner_speaker(speaker) and speaker.lower() not in {"", "human"}:
            # An assistant/model suggestion cannot be promoted to explicit.
            role = "inferred"
            errors.append(f"AI_SUGGESTION_NOT_OWNER_EXPLICIT:{tid}")
        # Legacy turns without any raw evidence are readable context only.
        # A turn that supplies a locator but no raw evidence/trusted fields is
        # routed to the strict anchor validator below and fails closed (never
        # counted as OWNER_EXPLICIT).
        has_raw_evidence = bool(
            turn.get("verbatim_text") or turn.get("trusted_evidence")
            or turn.get("evidence_sha256") or turn.get("raw_ref")
            or turn.get("evidence"))
        if role == "explicit" and not has_raw_evidence:
            if not (turn.get("locator") or turn.get("source_locator")):
                role = "inferred"
        if role == "explicit" and not text.strip():
            errors.append(f"OWNER_TURN_TEXT_EMPTY:{tid}")
        digest = turn.get("sha256") or _sha_text(text)
        if not isinstance(digest, str) or len(digest) != 64:
            errors.append(f"TURN_SHA256_INVALID:{tid}")
        locator = turn.get("locator") or turn.get("source_locator") or f"turn:{tid}"
        supersedes = turn.get("supersedes") or []
        if isinstance(supersedes, str):
            supersedes = [supersedes]
        if role == "conflict" and not supersedes:
            errors.append(f"CONFLICT_SUPERSEDES_MISSING:{tid}")
        ledger_items.append({
            "kind": "turn",
            "id": tid,
            "speaker": speaker,
            "role": role,
            "supersedes": list(supersedes),
            "sha256": digest,
            "locator": locator,
            "text": text,
        })
        normalized_turns.append({**turn, "role": role,
                                 "anchor_id": turn.get("anchor_id") or tid})
    ledger_attachments: list[dict] = []
    for idx, att in enumerate(attachments, 1):
        if not isinstance(att, dict):
            raise OirpError("OIRP_ATTACHMENT_INVALID", f"attachment #{idx} 必須是物件")
        aid = str(att.get("id") or f"ATT-{idx}")
        locator = att.get("locator") or att.get("path") or att.get("name")
        sha = att.get("sha256")
        nbytes = att.get("bytes")
        missing = not (isinstance(sha, str) and len(sha) == 64 and isinstance(nbytes, int) and nbytes >= 0)
        if not missing and root is not None and isinstance(locator, str):
            candidate = (root / locator).resolve()
            if candidate.is_file():
                actual = hashlib.sha256(candidate.read_bytes()).hexdigest()
                if actual != sha or candidate.stat().st_size != nbytes:
                    errors.append(f"ATTACHMENT_BYTES_MISMATCH:{aid}")
                    missing = True
        if missing:
            ledger_attachments.append({
                "kind": "attachment", "id": aid, "role": "missing",
                "sha256": None, "bytes": None, "locator": locator,
                "text": f"附件缺少 bytes/hash：{att.get('name') or att.get('path')}",
            })
            errors.append(f"MISSING_MEMBER:attachment:{aid}")
        else:
            ledger_attachments.append({
                "kind": "attachment", "id": aid, "role": "explicit",
                "sha256": sha, "bytes": nbytes, "locator": locator,
                "name": att.get("name"),
            })
    intent_markers = bool(
        sources.get("owner_intent_anchors") or sources.get("anchors")
        or sources.get("atoms") or sources.get("projections")
        or sources.get("intent_bindings") or trusted_evidence is not None
        or required_locators
        or any(isinstance(t, dict) and (
            t.get("role") == "explicit" or t.get("verbatim_text")
            or t.get("trusted_evidence") or t.get("evidence_sha256")
            or t.get("raw_ref"))
               for t in normalized_turns)
    )
    intent_fields: dict = {}
    if intent_markers:
        from . import intent_anchor_v1, intent_projection_v1
        pins = trusted_evidence if isinstance(trusted_evidence, dict) else None
        anchor_sources = dict(sources)
        if not (anchor_sources.get("owner_intent_anchors") or anchor_sources.get("anchors")):
            anchor_sources["owner_intent_anchors"] = [
                dict(t) for t in normalized_turns
                if isinstance(t, dict)
                and t.get("role") in ("explicit", "inferred")
                and (t.get("role") == "explicit" or t.get("verbatim_text")
                     or t.get("trusted_evidence") or t.get("evidence_sha256")
                     or t.get("raw_ref"))
            ]
        try:
            anchor_ledger = intent_anchor_v1.ingest_anchors(
                anchor_sources, trusted_pins=pins, evidence_root=evidence_root,
                required_locators=required_locators,
            )
        except Exception as exc:  # noqa: BLE001
            errors.append(getattr(exc, "code", "INTENT_SOURCE_UNVERIFIED"))
            anchor_ledger = {"owner_intent_anchors": [], "errors": [
                getattr(exc, "code", "INTENT_SOURCE_UNVERIFIED")]}
        intent_fields["owner_intent_anchors"] = anchor_ledger.get(
            "owner_intent_anchors") or []
        intent_fields["intent_anchor_errors"] = list(anchor_ledger.get("errors") or [])
        errors.extend(anchor_ledger.get("errors") or [])
        if sources.get("atoms") is not None:
            intent_fields["atoms"] = list(sources.get("atoms") or [])
        if sources.get("projections") is not None:
            intent_fields["projections"] = list(sources.get("projections") or [])
        if required_locators is not None:
            intent_fields["required_locators"] = list(required_locators)
        if intent_fields.get("atoms") is not None and intent_fields.get("projections") is not None:
            try:
                temp_ledger = {**intent_fields,
                               "required_locators": required_locators or []}
                temp_ledger["ledger_digest"] = canonical_digest(
                    {k: v for k, v in temp_ledger.items()
                     if k not in ("ledger_digest", "receipt_digest", "created_at")})
                intent_projection_v1.validate_intent_ledger(
                    temp_ledger, trusted_pins=pins, evidence_root=evidence_root)
            except Exception as exc:  # noqa: BLE001
                errors.append(getattr(exc, "code", "INTENT_PROJECTION_INVALID"))
        verified_ids = {
            a.get("anchor_id") or a.get("id")
            for a in intent_fields.get("owner_intent_anchors", [])
            if isinstance(a, dict) and a.get("verified_owner_explicit") is True
        }
        for item in ledger_items:
            if item.get("role") == "explicit" and item.get("id") not in verified_ids:
                item["role"] = "inferred"
    ledger = {
        "schema_version": 1,
        "kind": "AES_V1_OIRP_LEDGER",
        "mission_id": sources.get("mission_id"),
        "revision": sources.get("revision"),
        "turns": ledger_items,
        "attachments": ledger_attachments,
        "owner_explicit_count": sum(1 for x in ledger_items if x["role"] == "explicit"),
        "inferred_count": sum(1 for x in ledger_items if x["role"] == "inferred"),
        "missing_count": sum(1 for x in ledger_items + ledger_attachments if x["role"] == "missing"),
        "errors": sorted(set(errors)),
        "ok": not errors,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    if intent_fields:
        ledger.update(intent_fields)
        ledger["owner_explicit_count"] = sum(
            1 for a in intent_fields.get("owner_intent_anchors", [])
            if isinstance(a, dict) and a.get("role") == "explicit"
            and a.get("authority") == "OWNER_EXPLICIT"
            and a.get("verified_owner_explicit") is True
        )
        ledger["ok"] = not errors
        ledger["errors"] = sorted(set(errors))
        ledger["intent_ledger_schema"] = "intent-ledger-v1"
    ledger["ledger_digest"] = canonical_digest(ledger)
    if store_dir is not None:
        from . import intent_ledger_store_v1
        pers = intent_ledger_store_v1.append_ledger(store_dir, ledger)
        ledger["persistence"] = pers
        if not pers.get("ok"):
            errors.append("INTENT_LEDGER_PERSISTENCE_FAILED:" + str(pers.get("error")))
            ledger["errors"] = sorted(set(errors))
            ledger["ok"] = False
    return ledger


def route_request(route: str, compile_path: str) -> dict:
    if route not in ROUTE_PATHS:
        raise OirpError("OIRP_ROUTE_INVALID", f"未知增量路徑：{route}")
    if compile_path not in COMPILE_PATHS:
        raise OirpError("OIRP_COMPILE_PATH_INVALID", f"未知編譯邏輯路徑：{compile_path}")
    return {
        "schema_version": 1,
        "kind": "AES_V1_OIRP_ROUTE",
        "route": route,
        "compile_path": compile_path,
        "native_host_authority": True,
        "second_runtime": False,
        "claim_ceiling": CLAIM_CEILING,
    }


def _id_list(value) -> list[str]:
    """Normalize a string/list field of comma/semicolon/newline separated IDs."""
    if value is None:
        return []
    if isinstance(value, str):
        items = re.split(r"[;,\r\n]+", value)
    elif isinstance(value, (list, tuple, set)):
        items = []
        for item in value:
            if isinstance(item, str):
                items.extend(re.split(r"[;,\r\n]+", item))
    else:
        return []
    return [item.strip() for item in items if isinstance(item, str) and item.strip()]


def delta_impact(base: dict, change: dict) -> dict:
    """Compute affected requirements/tasks/cases for a Delta Revision."""
    if not isinstance(base, dict) or not isinstance(change, dict):
        raise OirpError("OIRP_DELTA_INVALID", "base/change 必須是物件")
    changed_ids = set(_id_list(change.get("requirement_ids")))
    added_ids = set(_id_list(change.get("added_requirements")))
    removed_ids = set(_id_list(change.get("removed_requirements")))
    changed_ids.update(added_ids)
    changed_ids.update(removed_ids)
    affected_reqs: set[str] = set()
    reqs = {r.get("id"): r for r in (base.get("requirements") or []) if isinstance(r, dict)}
    for rid in changed_ids:
        if isinstance(rid, str) and rid.strip():
            # Additive requirements do not exist in the base yet, but they are
            # still an affected requirement and MUST force recompilation.
            affected_reqs.add(rid)
    unmapped_added = sorted(rid for rid in added_ids if rid not in reqs)
    # reverse trace: tasks/ACs directly referencing changed requirements
    affected_tasks: set[str] = set()
    affected_cases: set[str] = set()
    trace = base.get("requirement_traceability") or []
    for row in trace:
        if not isinstance(row, dict):
            continue
        if row.get("requirement_id") in affected_reqs or row.get("requirement") in affected_reqs:
            affected_tasks.update(
                _id_list(row.get("tasks")) or _id_list(row.get("task_ids"))
            )
            affected_cases.update(
                _id_list(row.get("acceptance_cases")) or _id_list(row.get("cases"))
            )
    for task in base.get("dag") or []:
        if not isinstance(task, dict):
            continue
        if set(_id_list(task.get("requirement_ids"))) & affected_reqs:
            tid = task.get("task_id") or task.get("id")
            if isinstance(tid, str) and tid.strip():
                affected_tasks.add(tid.strip())
    # propagate dependencies in DAG
    children: dict[str, set[str]] = {}
    for task in base.get("dag") or []:
        if not isinstance(task, dict):
            continue
        tid = task.get("task_id") or task.get("id")
        if not isinstance(tid, str) or not tid.strip():
            continue
        for dep in _id_list(task.get("depends_on")):
            children.setdefault(dep, set()).add(tid.strip())
    stack = [t for t in affected_tasks if t]
    while stack:
        cur = stack.pop()
        for child in children.get(cur, set()):
            if child not in affected_tasks:
                affected_tasks.add(child)
                stack.append(child)
    return {
        "schema_version": 1,
        "kind": "AES_V1_DELTA_IMPACT",
        "changed_requirements": sorted(changed_ids),
        "unmapped_added_requirements": unmapped_added,
        "affected_requirements": sorted(affected_reqs),
        "affected_tasks": sorted(affected_tasks),
        "affected_cases": sorted(affected_cases),
        "unaffected_preserved": True,
        "requires_recompile": bool(affected_reqs or affected_tasks or affected_cases or added_ids or removed_ids),
        "claim_ceiling": CLAIM_CEILING,
    }
