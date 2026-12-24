"""Deterministic AIKD runtime (R2-P8 / REQ-AES-040 / AC-62).

This is a bounded structural contract runtime, not a model, not a trainer and
not an independent semantic qualification.  It consumes an explicitly
supplied corpus JSON and optionally an externally supplied NRTV verdict and
signature attachment.  It never invents model scores or term definitions;
missing content is reported as missing/``來源中未提及`` and replaces nothing.

Statuses:
  PARTIAL_PREVIEW  - default; replacement claim is not allowed
  PASS_REPLACEMENT - all structural gates met (signed external NRTV binding
                     + threshold + coverage + DOC-00 + EEE + consent)
  FAIL_REPLACEMENT - hard boundary violation (consent/EEE/DOC-00 conflicts)
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

from .core import (
    CliError, SCHEMA_VERSION, canonical_bytes, is_reparse_point,
    read_file_checked, sha256_bytes, write_json_atomic,
)


AIKD_RUNTIME_VERSION = "r2p8-aikd-1"
ROUTES = ("DESIGN", "IMPORT", "SEARCH_ONLY", "EVAL", "DRIFT_PROBE")
SLOTS = (
    "source_scope", "concepts", "motivation", "mechanism", "module", "sop",
    "technology", "cases", "counter_cases", "risks", "interfaces",
    "ai_summary",
)
CAPSULE_FIELDS = (
    "definition", "mechanism", "workflow", "example", "risk", "route_out",
    "interface", "evolution",
)
DOC00_FIELDS = (
    "original_design_motivation", "source_semantic_axis",
    "engineering_projection", "anti_flattening_rule", "non_definition",
    "locator", "version", "owner_adjudication",
)
EEE_COMPONENTS = ("definition", "mechanism", "workflow", "example", "risk")
MISSING_SLOT_TEXT = "來源中未提及"
REPLACEMENT_THRESHOLD = 0.9
MAX_SOURCES = 256
MAX_TERMS = 256
MAX_EEE = 128
MAX_CLUSTERS = 256
MAX_ARTIFACT_ITEMS = 64
TEXT_LIMIT = 2000


class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _fail_json_constant(token):
    raise ValueError(f"NONFINITE_JSON:{token}")


def _strict_json(raw: bytes, label: str):
    def pairs(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise ValueError(f"DUPLICATE_JSON_KEY:{key}")
            obj[key] = value
        return obj

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CliError("AIKD_INPUT_INVALID",
                       f"{label} UTF-8 無效：{exc}", 2) from exc
    try:
        return json.loads(text, object_pairs_hook=pairs,
                          parse_constant=_fail_json_constant)
    except ValueError as exc:
        raise CliError("AIKD_INPUT_INVALID",
                       f"{label} JSON 無效：{exc}", 2) from exc


def _load_json_path(path: Path, label: str):
    raw, _, truncated = read_file_checked(path, max_bytes=4 * 1024 * 1024)
    if truncated:
        raise CliError("AIKD_INPUT_TOO_LARGE",
                       f"{label} 超過 4 MiB 上限", 2)
    return _strict_json(raw, label)


def _nonempty_str(value):
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


def _bounded(value, limit: int = TEXT_LIMIT):
    text = _nonempty_str(value)
    if text is None:
        return None
    if len(text) <= limit:
        return text
    return text[:limit]


def _finite_rate(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number) or number < 0.0 or number > 1.0:
        return None
    return number


def _ratio(numerator: int, denominator: int) -> dict:
    return {
        "numerator": int(numerator),
        "denominator": int(denominator),
        "ratio": (round(numerator / denominator, 4)
                  if denominator else 0.0),
        "denominator_zero": denominator == 0,
        "complete": denominator > 0 and numerator == denominator,
    }


def _normalize_sources(raw) -> tuple[list[dict], dict[str, str], list[str]]:
    issues: list[str] = []
    sources: list[dict] = []
    bodies: dict[str, str] = {}
    if raw is None:
        raw = []
    if not isinstance(raw, list):
        issues.append("SOURCES_NOT_LIST")
        return sources, bodies, issues
    if len(raw) > MAX_SOURCES:
        issues.append("SOURCE_LIMIT_EXCEEDED")
    seen: set[str] = set()
    for idx, item in enumerate(raw[:MAX_SOURCES]):
        if not isinstance(item, dict):
            issues.append(f"SOURCE_ROW_INVALID:{idx}")
            continue
        sid = _nonempty_str(item.get("source_id") or item.get("id"))
        if not sid:
            issues.append(f"SOURCE_ID_MISSING:{idx}")
            continue
        if sid in seen:
            issues.append(f"DUPLICATE_SOURCE_ID:{sid}")
            continue
        seen.add(sid)
        text = item.get("text") if isinstance(item.get("text"), str) else None
        excerpt = (item.get("excerpt")
                   if isinstance(item.get("excerpt"), str) else None)
        body = text if text and text.strip() else excerpt
        parse_status = str(
            item.get("parse_status") or item.get("read_status")
            or "COMPLETE").strip().upper()
        incomplete_reasons: list[str] = []
        if not body or not body.strip():
            incomplete_reasons.append("TEXT_MISSING")
            body = None
        if parse_status not in ("COMPLETE", "PARSED", "COMPLETE_OK"):
            incomplete_reasons.append("PARSE_" + parse_status)
        if item.get("authorized") is False:
            incomplete_reasons.append("UNAUTHORIZED")
        if item.get("rights_ok") is False:
            incomplete_reasons.append("RIGHTS_NOT_OK")
        if item.get("parse_status") is not None and not isinstance(
                item.get("parse_status"), str):
            incomplete_reasons.append("PARSE_STATUS_INVALID")
        complete = not incomplete_reasons
        if body is not None:
            bodies[sid] = body
        locator = _nonempty_str(item.get("locator") or item.get("raw_ref"))
        row = {
            "source_id": sid,
            "title": _bounded(item.get("title"), 200),
            "locator": _bounded(locator, 400),
            "parse_status": parse_status,
            "complete": complete,
            "incomplete_reasons": sorted(set(incomplete_reasons)),
            "text_present": body is not None,
            "text_sha256": (sha256_bytes(body.encode("utf-8"))
                            if body is not None else None),
            "text_preview": _bounded(body, 200) if body is not None else None,
        }
        for reason in sorted(set(incomplete_reasons)):
            issues.append(f"SOURCE_INCOMPLETE:{sid}:{reason}")
        sources.append(row)
    return sources, bodies, issues


def _normalize_doc00(raw) -> dict:
    issues: list[str] = []
    terms: list[dict] = []
    conflicts: list[dict] = []
    rename_map: dict[str, str] = {}
    if raw is None:
        raw = []
    if not isinstance(raw, list):
        issues.append("DOC00_NOT_LIST")
        raw = []
    if len(raw) > MAX_TERMS:
        issues.append("DOC00_TERM_LIMIT_EXCEEDED")
    seen_terms: dict[str, dict] = {}
    seen_aliases: dict[str, str] = {}
    for idx, item in enumerate(raw[:MAX_TERMS]):
        if not isinstance(item, dict):
            issues.append(f"DOC00_TERM_INVALID:{idx}")
            continue
        term = _nonempty_str(item.get("term") or item.get("name"))
        if not term:
            issues.append(f"DOC00_TERM_NAME_MISSING:{idx}")
            continue
        missing: list[str] = []
        values: dict = {"term": term}
        for field in DOC00_FIELDS:
            val = _nonempty_str(item.get(field))
            if val is None:
                missing.append(field)
                values[field] = None
            else:
                values[field] = _bounded(val)
        aliases_raw = item.get("aliases") or []
        aliases: list[str] = []
        if isinstance(aliases_raw, list):
            aliases = sorted({
                str(a).strip() for a in aliases_raw
                if isinstance(a, str) and str(a).strip()
            })
        elif aliases_raw not in (None, []):
            issues.append(f"DOC00_ALIASES_INVALID:{term}")
        renamed_raw = item.get("renamed_from") or []
        if isinstance(renamed_raw, str):
            renamed_raw = [renamed_raw]
        renamed = sorted({
            str(a).strip() for a in renamed_raw
            if isinstance(a, str) and str(a).strip()
        }) if isinstance(renamed_raw, list) else []
        adjudication = values.get("owner_adjudication")
        adjudicated = bool(
            adjudication and adjudication.strip().upper() not in {
                "DRAFT", "PENDING", "UNRESOLVED", "NONE"})
        for field in missing:
            issues.append(f"DOC00_FIELD_MISSING:{term}:{field}")
        if not missing and not adjudicated:
            issues.append(f"DOC00_NOT_ADJUDICATED:{term}")
        key = term.casefold()
        fingerprint = (
            values.get("source_semantic_axis"),
            values.get("version"),
            values.get("engineering_projection"),
        )
        if key in seen_terms:
            prev = seen_terms[key]
            if prev["fingerprint"] != fingerprint:
                conflicts.append({
                    "term": term,
                    "reason": "TERM_NAME_DIFFERENT_SEMANTICS",
                    "versions": [prev["version"], values.get("version")],
                })
                issues.append(f"DOC00_TERM_COLLISION:{term}")
        else:
            seen_terms[key] = {"fingerprint": fingerprint,
                               "version": values.get("version")}
        for alias in aliases:
            akey = alias.casefold()
            if akey == key:
                continue
            if akey in seen_aliases and seen_aliases[akey] != key:
                conflicts.append({
                    "alias": alias,
                    "terms": sorted({seen_aliases[akey], key}),
                    "reason": "ALIAS_COLLISION",
                })
                issues.append(f"DOC00_ALIAS_COLLISION:{alias}")
            else:
                seen_aliases[akey] = key
                rename_map[alias] = term
            if akey in seen_terms and akey != key:
                conflicts.append({
                    "alias": alias,
                    "terms": [akey, key],
                    "reason": "ALIAS_IS_ANOTHER_TERM",
                })
                issues.append(f"DOC00_ALIAS_IS_ANOTHER_TERM:{alias}")
        for old in renamed:
            okey = old.casefold()
            if okey == key:
                continue
            if okey in seen_aliases and seen_aliases[okey] != key:
                conflicts.append({
                    "alias": old,
                    "terms": sorted({seen_aliases[okey], key}),
                    "reason": "RENAME_MAP_COLLISION",
                })
                issues.append(f"DOC00_RENAME_COLLISION:{old}")
            else:
                seen_aliases[okey] = key
                rename_map[old] = term
        entry_status = (
            "COMPLETE" if not missing and adjudicated
            else "DRAFT" if not missing else "INCOMPLETE")
        terms.append({
            **values,
            "aliases": aliases[:32],
            "renamed_from": renamed[:32],
            "adjudicated": adjudicated,
            "missing_fields": missing[:16],
            "status": entry_status,
        })
    complete_count = sum(1 for t in terms if t["status"] == "COMPLETE")
    adjudicated_count = sum(1 for t in terms if t["adjudicated"])
    if not terms:
        status = "EMPTY"
    elif conflicts:
        status = "CONFLICT"
    elif complete_count == len(terms) and not issues:
        status = "COMPLETE"
    else:
        status = "INCOMPLETE"
    return {
        "status": status,
        "terms_count": len(terms),
        "complete_count": complete_count,
        "adjudicated_count": adjudicated_count,
        "conflicts": conflicts[:32],
        "rename_map": dict(sorted(rename_map.items())),
        "terms": terms,
        "issues": sorted(set(issues)),
    }


def _normalize_eee(raw_eee, raw_sections) -> dict:
    issues: list[str] = []
    items = []
    if raw_eee is not None and not isinstance(raw_eee, list):
        issues.append("EEE_NOT_LIST")
    elif isinstance(raw_eee, list):
        items.extend(raw_eee)
    if isinstance(raw_sections, list):
        for section in raw_sections:
            if isinstance(section, dict) and (
                    section.get("eee") is True
                    or str(section.get("level") or "").upper()
                    in ("EEE", "L1_EEE")):
                items.append(section)
    if len(items) > MAX_EEE:
        issues.append("EEE_LIMIT_EXCEEDED")
    entries = []
    violations: list[str] = []
    for idx, item in enumerate(items[:MAX_EEE]):
        if not isinstance(item, dict):
            issues.append(f"EEE_ENTRY_INVALID:{idx}")
            continue
        eid = _nonempty_str(
            item.get("id") or item.get("section_id") or item.get("name"))
        if not eid:
            eid = f"EEE-INDEX-{idx}"
            issues.append(f"EEE_ID_MISSING:{idx}")
        item_violations: list[str] = []
        if item.get("flattened") is True:
            item_violations.append("EEE_FLATTENED")
        if item.get("demoted") is True:
            item_violations.append("EEE_DEMOTED")
        if item.get("merged_into") or item.get("flattened_into"):
            item_violations.append("EEE_MERGED_OR_MOVED")
        if item.get("protected") is False:
            item_violations.append("EEE_PROTECTION_DISABLED")
        level = str(item.get("level") or "EEE").strip().upper()
        if level not in ("EEE", "L1_EEE", "PROTECTED_EEE"):
            item_violations.append(f"EEE_LEVEL_DEMOTED:{level}")
        nested = item.get("body") or item.get("prose") or item.get("slots")
        components: dict[str, str | None] = {}
        missing_components: list[str] = []
        for comp in EEE_COMPONENTS:
            value = _nonempty_str(item.get(comp))
            if value is None and isinstance(nested, dict):
                value = _nonempty_str(nested.get(comp))
            components[comp] = _bounded(value) if value else None
            if value is None:
                missing_components.append(comp)
                item_violations.append(f"EEE_COMPONENT_MISSING:{comp}")
        locator = _nonempty_str(
            item.get("locator") or item.get("body_ref"))
        if locator is None:
            item_violations.append("EEE_LOCATOR_MISSING")
        item_violations = sorted(set(item_violations))
        for v in item_violations:
            violations.append(f"{v}:{eid}")
        issues.extend(item_violations)
        entries.append({
            "id": eid,
            "title": _bounded(item.get("title"), 200),
            "level": level,
            "protected": item.get("protected") is not False
            and "EEE_PROTECTION_DISABLED" not in item_violations,
            "locator": _bounded(locator, 400),
            "components": components,
            "missing_components": missing_components,
            "violations": item_violations,
            "status": "VIOLATED" if item_violations else "PROTECTED",
        })
    violations = sorted(set(violations))
    if not entries:
        status = "NOT_DECLARED"
    elif violations:
        status = "VIOLATED"
    else:
        status = "PROTECTED"
    return {
        "status": status,
        "count": len(entries),
        "protected_count": sum(
            1 for e in entries if e["status"] == "PROTECTED"),
        "violations": violations[:64],
        "entries": entries,
        "issues": sorted(set(issues)),
    }


def _normalize_capsule(raw) -> tuple[dict, list[str]]:
    capsule = raw if isinstance(raw, dict) else {}
    out = {}
    missing = []
    for field in CAPSULE_FIELDS:
        val = _nonempty_str(capsule.get(field))
        out[field] = _bounded(val) if val else None
        if val is None:
            missing.append(field)
    return out, missing


def _normalize_prose(raw, item: dict):
    slot_map: dict[str, str] = {}
    issues: list[str] = []
    if isinstance(raw, dict):
        for key, value in raw.items():
            if key not in SLOTS:
                issues.append(f"UNKNOWN_SLOT:{key}")
                continue
            if isinstance(value, str) and value.strip():
                slot_map[key] = value
    elif isinstance(raw, list):
        for entry in raw:
            if not isinstance(entry, dict):
                issues.append("PROSE_ROW_INVALID")
                continue
            key = entry.get("slot") or entry.get("name") or entry.get("id")
            value = entry.get("text") or entry.get("content") or entry.get("value")
            if key not in SLOTS:
                issues.append(f"UNKNOWN_SLOT:{key}")
                continue
            if isinstance(value, str) and value.strip():
                slot_map[key] = value
    elif raw is not None:
        issues.append("PROSE_INVALID")
    notes = item.get("slot_missing_reasons")
    if not isinstance(notes, dict):
        notes = {}
    slots = []
    missing = []
    present_count = 0
    for slot in SLOTS:
        text = slot_map.get(slot)
        if text is not None and text.strip():
            present_count += 1
            slots.append({
                "slot": slot, "status": "PRESENT",
                "text": _bounded(text), "missing_reason": None,
            })
        else:
            missing.append(slot)
            reason = notes.get(slot)
            reason = (_bounded(reason, 120)
                      if isinstance(reason, str) and reason.strip()
                      else "NOT_IN_INPUT")
            slots.append({
                "slot": slot, "status": "MISSING",
                "text": MISSING_SLOT_TEXT, "missing_reason": reason,
            })
    return slots, present_count, missing, issues


def _normalize_clusters(raw, bodies: dict[str, str],
                        source_ids: set[str]):
    issues: list[str] = []
    clusters: list[dict] = []
    if raw is None:
        raw = []
    if not isinstance(raw, list):
        issues.append("CLUSTERS_NOT_LIST")
        return clusters, issues
    if len(raw) > MAX_CLUSTERS:
        issues.append("CLUSTER_LIMIT_EXCEEDED")
    seen: set[str] = set()
    for idx, item in enumerate(raw[:MAX_CLUSTERS]):
        if not isinstance(item, dict):
            issues.append(f"CLUSTER_INVALID:{idx}")
            continue
        cid = _nonempty_str(
            item.get("cluster_id") or item.get("id") or item.get("obligation_id"))
        if not cid:
            cid = f"CLUSTER-INDEX-{idx}"
            issues.append(f"CLUSTER_ID_MISSING:{idx}")
        if cid in seen:
            issues.append(f"DUPLICATE_CLUSTER_ID:{cid}")
            continue
        seen.add(cid)
        route = str(item.get("route") or "").strip().upper()
        route_ok = route in ROUTES
        if not route_ok:
            issues.append(f"ROUTE_INVALID:{cid}:{route or 'MISSING'}")
        capsule, capsule_missing = _normalize_capsule(item.get("capsule"))
        capsule_complete = not capsule_missing
        if capsule_missing:
            issues.append(
                f"CAPSULE_INCOMPLETE:{cid}:{','.join(capsule_missing)}")
        raw_prose = item.get("prose")
        if raw_prose is None:
            raw_prose = item.get("slots")
        if raw_prose is None:
            raw_prose = item.get("body_slots")
        slots, slots_present, missing_slots, prose_issues = _normalize_prose(
            raw_prose, item)
        issues.extend(prose_issues)
        if missing_slots:
            issues.append(f"PROSE_SLOTS_MISSING:{cid}:{len(missing_slots)}")
        raw_evidence = item.get("evidence")
        evidence_out = []
        evidence_errors = []
        if not isinstance(raw_evidence, list) or not raw_evidence:
            evidence_errors.append("EVIDENCE_MISSING")
        else:
            for ei, ev in enumerate(raw_evidence[:32]):
                if not isinstance(ev, dict):
                    evidence_errors.append(f"EVIDENCE_ROW_INVALID:{ei}")
                    continue
                sid = _nonempty_str(ev.get("source_id"))
                locator = _nonempty_str(ev.get("locator"))
                quote = _nonempty_str(ev.get("quote"))
                row_errors = []
                if not sid or sid not in source_ids:
                    row_errors.append("SOURCE_ID_UNKNOWN")
                if not locator:
                    row_errors.append("LOCATOR_MISSING")
                if not quote:
                    row_errors.append("QUOTE_MISSING")
                if sid in bodies and quote is not None:
                    body = bodies[sid]
                    if quote.casefold() not in body.casefold():
                        row_errors.append("QUOTE_NOT_FOUND_IN_SOURCE")
                confidence = ev.get("confidence")
                if confidence is not None:
                    confidence = _finite_rate(confidence)
                    if confidence is None:
                        row_errors.append("CONFIDENCE_INVALID")
                evidence_out.append({
                    "source_id": sid,
                    "locator": _bounded(locator, 400),
                    "quote": _bounded(quote, 600),
                    "quote_sha256": (sha256_bytes(quote.encode("utf-8"))
                                     if quote else None),
                    "confidence": confidence,
                    "status": "VALID" if not row_errors else "INVALID",
                    "errors": sorted(set(row_errors)),
                })
                evidence_errors.extend(row_errors)
        evidence_errors = sorted(set(evidence_errors))
        if evidence_errors:
            issues.append(
                f"EVIDENCE_INVALID:{cid}:{','.join(evidence_errors[:4])}")
        evidence_ok = bool(evidence_out) and not evidence_errors
        adopted = item.get("adopted") is not False
        complete = (route_ok and capsule_complete and not missing_slots
                    and evidence_ok)
        clusters.append({
            "cluster_id": cid,
            "route": route or None,
            "route_ok": route_ok,
            "adopted": adopted,
            "capsule": capsule,
            "capsule_missing_fields": capsule_missing,
            "capsule_complete": capsule_complete,
            "prose_slots": slots,
            "slots_present": slots_present,
            "slots_missing_count": len(missing_slots),
            "slots_missing": missing_slots,
            "evidence": evidence_out,
            "evidence_errors": evidence_errors,
            "evidence_ok": evidence_ok,
            "status": ("COMPLETE" if complete and adopted
                       else "NOT_ADOPTED" if not adopted
                       else "INCOMPLETE"),
            "complete": complete,
        })
    return clusters, sorted(set(issues))


def _normalize_model_persona(data: dict) -> dict:
    mp: dict = {}
    for key in ("model_persona", "model_distillation", "persona_distillation"):
        value = data.get(key)
        if isinstance(value, dict):
            mp.update(value)
    uses_model = bool(
        data.get("uses_model_distillation") is True
        or mp.get("uses_model_distillation") is True
        or mp.get("model_distillation") is True
        or mp.get("uses_model") is True)
    uses_persona = bool(
        data.get("uses_persona_distillation") is True
        or mp.get("uses_persona_distillation") is True
        or mp.get("persona_distillation") is True
        or mp.get("uses_persona") is True)
    consent = mp.get("consent")
    if not isinstance(consent, dict):
        consent = data.get("consent")
    if not isinstance(consent, dict):
        consent = {}
    violations: list[str] = []
    if uses_model or uses_persona:
        status_value = str(
            consent.get("consent_status") or "").strip().upper()
        granted = consent.get("granted") is True or status_value == "GRANTED"
        if not granted:
            violations.append("CONSENT_NOT_GRANTED")
        for field in ("consent_ref", "subject", "scope", "revocation_ref",
                      "sharing_boundary"):
            if _nonempty_str(consent.get(field)) is None:
                violations.append(f"CONSENT_FIELD_MISSING:{field}")
        if consent.get("revoked") is True:
            violations.append("CONSENT_REVOKED")
        if consent.get("no_mimicry") is not True:
            violations.append("NO_MIMICRY_NOT_ACKNOWLEDGED")
        if consent.get("owner_authorized") is False:
            violations.append("OWNER_AUTHORIZATION_REQUIRED")
        if (mp.get("execute_training") is True
                or data.get("execute_training") is True
                or mp.get("perform_training") is True):
            violations.append("RUNTIME_TRAINING_NOT_PERFORMED_OR_AUTHORIZED")
        status = "CONSENT_VALID" if not violations else "CONSENT_INVALID"
        consent_out = {
            "granted": granted,
            "consent_ref": _bounded(consent.get("consent_ref"), 200),
            "subject": _bounded(consent.get("subject"), 200),
            "scope": _bounded(consent.get("scope"), 200),
            "revocation_ref": _bounded(consent.get("revocation_ref"), 200),
            "sharing_boundary": _bounded(consent.get("sharing_boundary"), 200),
            "no_mimicry": consent.get("no_mimicry") is True,
            "owner_authorized": consent.get("owner_authorized") is not False,
            "revoked": consent.get("revoked") is True,
        }
    else:
        status = "NOT_APPLICABLE"
        consent_out = None
    return {
        "uses_model_distillation": uses_model,
        "uses_persona_distillation": uses_persona,
        "status": status,
        "consent": consent_out,
        "violations": sorted(set(violations)),
        "training_performed": False,
        "model_training_performed": False,
        "persona_mimicry_performed": False,
        "historical_boundary": (
            "Model/persona distillation remains a historical first-class "
            "concern retained as a boundary; runtime performs no training or "
            "mimicry and requires explicit consent fields if declared."),
    }


def _normalize_nrtv(verdict, signature) -> dict:
    issues: list[str] = []
    if verdict is None:
        return {
            "status": "NOT_RUN",
            "verdict_present": False,
            "signature_present": False,
            "signature_status": "ABSENT_LOCAL_UNVERIFIED",
            "local_unverified": True,
            "cryptographic_verification": "NOT_PERFORMED_LOCAL_NO_TRUST_ROOT",
            "verdict_digest": None,
            "signature_subject_sha256": None,
            "signature_binding_ok": False,
            "closed_book_correct_rate": None,
            "score_basis": None,
            "critical_omissions": None,
            "blinded": False,
            "closed_book": False,
            "frozen_target": False,
            "evaluator": None,
            "threshold": REPLACEMENT_THRESHOLD,
            "gate_pass": False,
            "gate_reasons": ["NRTV_VERDICT_NOT_RUN"],
            "blocks_runtime": False,
            "issues": [],
        }
    if not isinstance(verdict, dict):
        return {
            "status": "INVALID",
            "verdict_present": True,
            "signature_present": False,
            "signature_status": "ABSENT_LOCAL_UNVERIFIED",
            "local_unverified": True,
            "cryptographic_verification": "NOT_PERFORMED_LOCAL_NO_TRUST_ROOT",
            "verdict_digest": None,
            "signature_subject_sha256": None,
            "signature_binding_ok": False,
            "closed_book_correct_rate": None,
            "score_basis": None,
            "critical_omissions": None,
            "blinded": False,
            "closed_book": False,
            "frozen_target": False,
            "evaluator": None,
            "threshold": REPLACEMENT_THRESHOLD,
            "gate_pass": False,
            "gate_reasons": ["NRTV_VERDICT_INVALID"],
            "blocks_runtime": False,
            "issues": ["NRTV_VERDICT_NOT_OBJECT"],
        }
    verdict_core = {
        k: v for k, v in verdict.items()
        if k not in ("signature", "signature_status")
    }
    verdict_digest = sha256_bytes(canonical_bytes(verdict_core))
    score = None
    score_basis = None
    raw_rate = verdict.get("closed_book_correct_rate",
                           verdict.get("score",
                                       verdict.get("closed_book_score")))
    if raw_rate is not None:
        score = _finite_rate(raw_rate)
        if score is None:
            issues.append("NRTV_SCORE_INVALID")
        else:
            score_basis = "DECLARED_RATE"
    questions = verdict.get("questions")
    correct = verdict.get("correct")
    if score is None and raw_rate is None:
        if (type(questions) is int and questions > 0
                and type(correct) is int and 0 <= correct <= questions):
            score = round(correct / questions, 4)
            score_basis = "COMPUTED_FROM_DECLARED_COUNTS"
        else:
            issues.append("NRTV_SCORE_MISSING")
    critical = verdict.get("critical_omissions")
    if critical is not None and (type(critical) is not int or critical < 0):
        issues.append("NRTV_CRITICAL_OMISSIONS_INVALID")
        critical = None
    evaluator = _nonempty_str(verdict.get("evaluator"))
    blinded = verdict.get("blinded") is True
    closed_book = verdict.get("closed_book") is True
    frozen_target = verdict.get("frozen_target") is True

    sig = signature
    if sig is None and isinstance(verdict.get("signature"), dict):
        sig = verdict.get("signature")
    signature_present = isinstance(sig, dict) and bool(sig)
    signature_binding_ok = False
    signature_subject = None
    if signature_present:
        signer = _nonempty_str(sig.get("signer"))
        signature_value = _nonempty_str(sig.get("signature"))
        signature_subject = _nonempty_str(sig.get("subject_sha256"))
        if signature_subject:
            signature_subject = signature_subject.lower()
        signature_binding_ok = bool(
            signer and signature_value
            and signature_subject == verdict_digest)
        signature_status = (
            "EXTERNAL_SIGNATURE_BOUND_UNVERIFIED_LOCALLY"
            if signature_binding_ok
            else "EXTERNAL_SIGNATURE_BINDING_INVALID")
        local_unverified = not signature_binding_ok
    else:
        signature_status = "ABSENT_LOCAL_UNVERIFIED"
        local_unverified = True

    gate_reasons: list[str] = []
    if not closed_book:
        gate_reasons.append("NRTV_NOT_CLOSED_BOOK")
    if not blinded:
        gate_reasons.append("NRTV_NOT_BLINDED")
    if not frozen_target:
        gate_reasons.append("NRTV_NOT_FROZEN_TARGET")
    if evaluator is None:
        gate_reasons.append("NRTV_EVALUATOR_MISSING")
    if score is None:
        gate_reasons.append("NRTV_SCORE_MISSING_OR_INVALID")
    elif score < REPLACEMENT_THRESHOLD:
        gate_reasons.append("NRTV_THRESHOLD_NOT_MET")
    if critical is None:
        gate_reasons.append("NRTV_CRITICAL_OMISSIONS_MISSING")
    elif critical != 0:
        gate_reasons.append("NRTV_CRITICAL_OMISSIONS_NONZERO")
    if not signature_present:
        gate_reasons.append("NRTV_SIGNATURE_ABSENT_LOCAL_UNVERIFIED")
    elif not signature_binding_ok:
        gate_reasons.append("NRTV_SIGNATURE_BINDING_INVALID")
    gate_pass = not gate_reasons
    gate_reasons = sorted(set(gate_reasons))
    return {
        "status": ("EXTERNAL_VERDICT_BOUND_THRESHOLD_MET" if gate_pass
                   else "EXTERNAL_VERDICT_PRESENT_NOT_QUALIFYING"),
        "verdict_present": True,
        "signature_present": signature_present,
        "signature_status": signature_status,
        "local_unverified": local_unverified,
        "cryptographic_verification": "NOT_PERFORMED_LOCAL_NO_TRUST_ROOT",
        "verdict_digest": verdict_digest,
        "signature_subject_sha256": signature_subject,
        "signature_binding_ok": signature_binding_ok,
        "closed_book_correct_rate": score,
        "score_basis": score_basis,
        "critical_omissions": critical,
        "blinded": blinded,
        "closed_book": closed_book,
        "frozen_target": frozen_target,
        "evaluator": _bounded(evaluator, 200) if evaluator else None,
        "threshold": REPLACEMENT_THRESHOLD,
        "gate_pass": gate_pass,
        "gate_reasons": gate_reasons,
        "blocks_runtime": False,
        "issues": sorted(set(issues)),
    }


def evaluate_corpus(data: dict, *, nrtv_verdict=None,
                    nrtv_signature=None, command: str = "preview") -> dict:
    if not isinstance(data, dict):
        raise CliError("AIKD_INPUT_INVALID", "corpus 必須是 JSON object", 2)
    issues: list[str] = []
    sources, bodies, source_issues = _normalize_sources(
        data.get("sources"))
    issues.extend(source_issues)
    source_ids = {s["source_id"] for s in sources}
    doc00 = _normalize_doc00(
        data.get("terminology")
        if data.get("terminology") is not None else data.get("doc00"))
    issues.extend(doc00.pop("issues", []))
    eee = _normalize_eee(data.get("eee"), data.get("sections"))
    issues.extend(eee.pop("issues", []))
    clusters, cluster_issues = _normalize_clusters(
        data.get("clusters") if data.get("clusters") is not None
        else data.get("obligations") if data.get("obligations") is not None
        else data.get("semantic_units"),
        bodies, source_ids)
    issues.extend(cluster_issues)
    adopted = [c for c in clusters if c["adopted"]]
    routes = []
    for route in ROUTES:
        ids = [c["cluster_id"] for c in clusters if c["route"] == route]
        routes.append({
            "route": route,
            "count": len(ids),
            "cluster_ids": ids[:MAX_ARTIFACT_ITEMS],
            "purpose": {
                "DESIGN": "terminology/DOC-00 and master blueprint",
                "IMPORT": "source batch import/sanitization",
                "SEARCH_ONLY": "query/readback only, no rewrite",
                "EVAL": "independent evaluation only",
                "DRIFT_PROBE": "cross-generation semantic drift probe",
            }[route],
        })
    source_cov = _ratio(
        sum(1 for s in sources if s["complete"]), len(sources))
    source_cov["incomplete_source_ids"] = [
        s["source_id"] for s in sources if not s["complete"]][:64]
    semantic_cov = _ratio(
        sum(1 for c in adopted
            if c["capsule_complete"] and c["evidence_ok"]),
        len(adopted))
    semantic_cov["missing_cluster_ids"] = [
        c["cluster_id"] for c in adopted
        if not (c["capsule_complete"] and c["evidence_ok"])][:64]
    body_numerator = sum(c["slots_present"] for c in adopted)
    body_denominator = len(adopted) * len(SLOTS)
    body_cov = _ratio(body_numerator, body_denominator)
    body_cov["missing_slots_sample"] = [
        f"{c['cluster_id']}:{slot}"
        for c in adopted for slot in c["slots_missing"]
    ][:64]
    coverage = {
        "source": source_cov,
        "semantic": semantic_cov,
        "body": body_cov,
        "denominator_notes": {
            "source": "one row per declared source record",
            "semantic": "one row per adopted cluster capsule+evidence pair",
            "body": "12 slots per adopted cluster",
            "separate_denominators": True,
        },
    }
    model_persona = _normalize_model_persona(data)
    issues.extend(f"MODEL_PERSONA:{v}"
                      for v in model_persona["violations"])
    nrtv = _normalize_nrtv(nrtv_verdict, nrtv_signature)
    issues.extend(nrtv.pop("issues", []))
    gates = {
        "sources_complete": coverage["source"]["complete"],
        "semantic_coverage_complete": coverage["semantic"]["complete"],
        "body_coverage_complete": coverage["body"]["complete"],
        "doc00_complete": doc00["status"] == "COMPLETE",
        "eee_boundary_protected": eee["status"] == "PROTECTED",
        "routes_valid": bool(adopted) and all(
            c["route_ok"] for c in adopted),
        "capsules_and_prose_complete": bool(adopted) and all(
            c["capsule_complete"] and c["slots_missing_count"] == 0
            for c in adopted),
        "evidence_bound": bool(adopted) and all(
            c["evidence_ok"] for c in adopted),
        "model_persona_boundary_ok": not model_persona["violations"],
        "nrtv_signed_threshold_met": nrtv["gate_pass"],
    }
    gate_reason_map = {
        "sources_complete": "SOURCE_COVERAGE_INCOMPLETE",
        "semantic_coverage_complete": "SEMANTIC_COVERAGE_INCOMPLETE",
        "body_coverage_complete": "BODY_COVERAGE_INCOMPLETE",
        "doc00_complete": "DOC00_INCOMPLETE",
        "eee_boundary_protected": "EEE_BOUNDARY_NOT_PROTECTED",
        "routes_valid": "ROUTES_OR_ADOPTED_CLUSTERS_INVALID",
        "capsules_and_prose_complete": "CAPSULE_OR_PROSE_INCOMPLETE",
        "evidence_bound": "EVIDENCE_BINDING_INCOMPLETE",
        "model_persona_boundary_ok": "MODEL_PERSONA_CONSENT_BOUNDARY_INVALID",
        "nrtv_signed_threshold_met": "NRTV_SIGNED_THRESHOLD_GATE_NOT_MET",
    }
    hard_violations = sorted(set(
        list(model_persona["violations"]) + list(eee["violations"])))
    failed_gates = [name for name, ok in gates.items() if not ok]
    blocking_reasons = sorted(set(
        [gate_reason_map[name] for name in failed_gates]
        + list(nrtv["gate_reasons"])
        + hard_violations))
    if hard_violations:
        status = "FAIL_REPLACEMENT"
    elif not failed_gates:
        status = "PASS_REPLACEMENT"
    else:
        status = "PARTIAL_PREVIEW"
    replacement = {
        "status": status,
        "decision": {"PASS_REPLACEMENT": "PASS_REPLACEMENT",
                     "PARTIAL_PREVIEW": "PARTIAL_PREVIEW",
                     "FAIL_REPLACEMENT": "REFUSED_FAIL_REPLACEMENT"}[status],
        "allowed": status == "PASS_REPLACEMENT",
        "threshold": REPLACEMENT_THRESHOLD,
        "threshold_basis": (
            "HISTORICAL_CANDIDATE_NOT_OWNER_APPROVED_FOR_NEW_SCOPE"),
        "gates": gates,
        "failed_gates": failed_gates,
        "blocking_reasons": blocking_reasons[:128],
        "hard_violations": hard_violations[:64],
        "claim_ceiling": (
            "LOCAL_CONTRACT_ONLY_NOT_FORMAL_RELEASE_QUALIFICATION"),
        "independent_evaluator_required": True,
    }
    issues_sorted = sorted(set(issues))
    input_digest = sha256_bytes(canonical_bytes({
        "corpus": data,
        "nrtv_verdict": nrtv_verdict,
        "nrtv_signature": nrtv_signature,
    }))
    result = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AIKDRuntimeResult",
        "command": command,
        "runtime_version": AIKD_RUNTIME_VERSION,
        "deterministic": True,
        "input_digest": input_digest,
        "domain": _bounded(data.get("domain"), 120) or "UNSPECIFIED",
        "status": status,
        "partial_preview": status == "PARTIAL_PREVIEW",
        "replacement_claim_allowed": status == "PASS_REPLACEMENT",
        "replacement": replacement,
        "doc00": doc00,
        "eee_boundary": eee,
        "routes": routes,
        "clusters": clusters,
        "capsules_and_prose": [
            {
                "cluster_id": c["cluster_id"],
                "route": c["route"],
                "adopted": c["adopted"],
                "capsule": c["capsule"],
                "capsule_complete": c["capsule_complete"],
                "prose_slots": c["prose_slots"],
                "slots_missing_count": c["slots_missing_count"],
                "evidence": c["evidence"],
                "evidence_ok": c["evidence_ok"],
                "status": c["status"],
            }
            for c in clusters
        ],
        "coverage": coverage,
        "model_persona_boundary": model_persona,
        "nrtv": nrtv,
        "issues": issues_sorted[:200],
        "issues_truncated": len(issues_sorted) > 200,
        "limitations": [
            "Deterministic structural contract runtime; not external semantic truth or formal qualification.",
            "NRTV verdict/score is caller-supplied only; runtime never fabricates model scores and cannot cryptographically verify external signatures without a configured trust root.",
            "Unsigned NRTV is explicitly local-unverified and is never sufficient for replacement.",
            "Historical model/persona distillation boundary retained; runtime performs no model training or persona mimicry.",
            "Replacement threshold 0.9 is a historical candidate; formal scope approval remains with independent/Owner process.",
            "Non-AIKD corpora are supported without injecting AIKD-specific vocabulary.",
        ],
    }
    return result


def _write_artifacts(out_dir: Path, result: dict) -> list[dict]:
    out = Path(out_dir)
    if out.exists() and is_reparse_point(out):
        raise CliError("OUTPUT_UNSAFE", f"拒絕 symlink/reparse 輸出目錄：{out}", 2)
    out.mkdir(parents=True, exist_ok=True)
    artifacts = []
    result_path = out / "AIKD-RESULT.json"
    write_json_atomic(result_path, result)
    artifacts.append({"name": result_path.name,
                      "sha256": sha256_bytes(result_path.read_bytes())})
    coverage_doc = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AIKD-Coverage",
        "status": result["status"],
        "coverage": result["coverage"],
        "replacement": {
            "allowed": result["replacement"]["allowed"],
            "threshold": result["replacement"]["threshold"],
            "threshold_basis": result["replacement"]["threshold_basis"],
            "failed_gates": result["replacement"]["failed_gates"],
            "blocking_reasons": result["replacement"]["blocking_reasons"],
        },
    }
    coverage_path = out / "AIKD-COVERAGE.json"
    write_json_atomic(coverage_path, coverage_doc)
    artifacts.append({"name": coverage_path.name,
                      "sha256": sha256_bytes(coverage_path.read_bytes())})
    open_lines = [
        "# AIKD-OPEN",
        "",
        f"- status: {result['status']}",
        f"- replacement_claim_allowed: "
        f"{str(result['replacement_claim_allowed']).lower()}",
        f"- runtime_version: {result['runtime_version']}",
        "",
        "## Blocking reasons",
        "",
    ]
    reasons = result["replacement"]["blocking_reasons"] or ["NONE"]
    open_lines.extend(f"- {reason}" for reason in reasons)
    open_lines.extend(["", "## Issues (bounded sample)", ""])
    open_issues = result["issues"][:50] or ["NONE"]
    open_lines.extend(f"- {issue}" for issue in open_issues)
    open_path = out / "AIKD-OPEN.md"
    open_path.write_text("\n".join(open_lines) + "\n", encoding="utf-8")
    artifacts.append({"name": open_path.name,
                      "sha256": sha256_bytes(open_path.read_bytes())})
    return artifacts


def _parse_common(args: list[str], prog: str):
    parser = JsonParser(prog=prog, add_help=False)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--nrtv-verdict", type=Path)
    parser.add_argument("--nrtv-signature", type=Path)
    parser.add_argument("--out", type=Path)
    return parser.parse_args(args)


def _run_command(args: list[str], command: str):
    ns = _parse_common(args, f"ckrs {command}")
    corpus = _load_json_path(ns.input, "input")
    verdict = (_load_json_path(ns.nrtv_verdict, "nrtv-verdict")
               if ns.nrtv_verdict else None)
    signature = (_load_json_path(ns.nrtv_signature, "nrtv-signature")
                 if ns.nrtv_signature else None)
    result = evaluate_corpus(
        corpus, nrtv_verdict=verdict, nrtv_signature=signature,
        command=command)
    artifacts = _write_artifacts(ns.out, result) if ns.out else []
    return result, artifacts


def cmd_aikd_preview(args: list[str], ctx: dict) -> dict:
    del ctx
    result, artifacts = _run_command(args, "aikd-preview")
    return {
        "ok": True,
        "kind": "AIKDPreviewReceipt",
        "result": result,
        "artifacts": artifacts,
    }


def cmd_aikd_evaluate(args: list[str], ctx: dict) -> dict:
    del ctx
    result, artifacts = _run_command(args, "aikd-evaluate")
    return {
        "ok": True,
        "kind": "AIKDEvaluateReceipt",
        "result": result,
        "artifacts": artifacts,
    }


def cmd_aikd_replacement_check(args: list[str], ctx: dict) -> dict:
    del ctx
    result, artifacts = _run_command(args, "aikd-replacement-check")
    allowed = result["replacement"]["allowed"]
    body = {
        "ok": allowed,
        "kind": "AIKDReplacementCheckReceipt",
        "status": result["status"],
        "allowed": allowed,
        "blocking_reasons": result["replacement"]["blocking_reasons"],
        "result": result,
        "artifacts": artifacts,
    }
    return body, (0 if allowed else 1)


def register(api) -> None:
    api.command("aikd-preview", cmd_aikd_preview,
                "AIKD 文件蒸餾候選 runtime：DOC-00/EEE/五 route/12 slot/三分母覆蓋 partial preview")
    api.command("aikd-evaluate", cmd_aikd_evaluate,
                "AIKD 候選 runtime：套用外部 NRTV verdict/signature（不簽章即 local unverified）")
    api.command("aikd-replacement-check", cmd_aikd_replacement_check,
                "AIKD replacement 門檻檢查：未達門檻僅 partial、缺 consent/EEE 邊界拒絕")
