"""JIT capability routing governance (AMBP r9, REQ-AES-054).

Every capability is *considered* for every task; only triggered ones are
invoked.  Decisions must be explicit: INVOKED, NOT_TRIGGERED, BLOCKED or
SKIPPED_BY_POLICY.  A triggered+authorized capability that is not invoked is
a routing violation, and an INVOKED output without a real consumer is an
orphan and is not counted as value.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

STATUSES = ("INVOKED", "NOT_TRIGGERED", "BLOCKED", "SKIPPED_BY_POLICY")

CAPABILITIES: dict[str, dict] = {
    "ckrs_knowledge_search": {"owner": "AES-CKRS", "trigger": "corpus/repo locators needed",
                              "producer": "locator/hash", "consumer": "ckrs_research/pa_oirp"},
    "ckrs_research": {"owner": "AES-CKRS", "trigger": "multi-source selection/architecture",
                      "producer": "evidence/counterevidence", "consumer": "pa_sbb/pa_compiler"},
    "ckrs_aikd": {"owner": "AES-CKRS", "trigger": "large heterogeneous knowledge distillation",
                  "producer": "body/trace/coverage", "consumer": "pa_oirp/pa_compiler"},
    "ckrs_technical_investigation": {"owner": "AES-CKRS", "trigger": "version/engineering fault",
                                     "producer": "facts/hypotheses", "consumer": "pa_rca_specialist"},
    "ckrs_evidence_verification": {"owner": "AES-CKRS", "trigger": "substantive claim/conflict/high risk",
                                   "producer": "four-axis verdict", "consumer": "main/fde_assure"},
    "ckrs_rca_research": {"owner": "AES-CKRS", "trigger": "unknown root cause",
                          "producer": "discriminating experiments", "consumer": "pa_rca_specialist"},
    "pa_oirp": {"owner": "AES-PA-ASES", "trigger": "multi-turn/noisy/conflicting intent",
                "producer": "source atoms/authority", "consumer": "pa_compiler"},
    "pa_sbb": {"owner": "AES-PA-ASES", "trigger": "new build/replacement/dependency",
               "producer": "reuse-adapt-build + TRC", "consumer": "fde_execute"},
    "aes_cee": {"owner": "AES", "trigger": "feature/version/routing change diagnostic",
                "producer": "diagnostic metrics", "consumer": "main"},
    "pa_compiler": {"owner": "AES-PA-ASES", "trigger": "formal spec/root-cause revision",
                    "producer": "4 PACK/OpenSpec/DAG/AC", "consumer": "plan/assure"},
    "pa_rca_specialist": {"owner": "AES-PA-ASES", "trigger": "real failure",
                          "producer": "cause route/repair", "consumer": "fde_execute/revise"},
    "fde_execute": {"owner": "AES-PA-ASES", "trigger": "ready task with valid grant",
                    "producer": "code/install/effect raw", "consumer": "fde_assure"},
    "fde_assure": {"owner": "AES-PA-ASES", "trigger": "behavior change/repair",
                   "producer": "exact-case/fresh review", "consumer": "main"},
    "fde_deliver": {"owner": "AES-PA-ASES", "trigger": "accepted/blocked disposition",
                    "producer": "manifest/package/install/LKG", "consumer": "owner"},
}

FEATURE_TRIGGERS: dict[str, set[str]] = {
    "new_capability": {"ckrs_research", "pa_oirp", "pa_sbb", "pa_compiler",
                       "fde_execute", "fde_assure"},
    "architecture_change": {"ckrs_research", "pa_sbb", "pa_compiler"},
    "external_dependency": {"ckrs_research", "pa_sbb"},
    "tool_replacement": {"ckrs_research", "pa_sbb"},
    "large_corpus": {"ckrs_knowledge_search", "ckrs_aikd"},
    "locator_needed": {"ckrs_knowledge_search"},
    "engineering_fault": {"ckrs_technical_investigation", "pa_rca_specialist",
                          "ckrs_rca_research"},
    "substantive_claim": {"ckrs_evidence_verification"},
    "intent_conflict": {"pa_oirp", "pa_compiler"},
    "feature_change": {"aes_cee", "fde_execute", "fde_assure"},
    "delivery": {"fde_deliver"},
}


def derive_trigger_basis(task_features) -> dict[str, list[str]]:
    """Derive capability triggers from structured task features, not caller booleans."""
    out: dict[str, list[str]] = {}
    if not isinstance(task_features, (list, tuple, set)):
        task_features = []
    for feature in task_features:
        for cap in FEATURE_TRIGGERS.get(str(feature), set()):
            out.setdefault(cap, []).append(str(feature))
    return {k: sorted(set(v)) for k, v in out.items()}


def registry() -> dict:
    owners: dict[str, int] = {}
    for spec in CAPABILITIES.values():
        owners[spec["owner"]] = owners.get(spec["owner"], 0) + 1
    return {"schema_version": 1, "kind": "AES_CAPABILITY_REGISTRY",
            "capabilities": {k: dict(v) for k, v in CAPABILITIES.items()},
            "composition": owners, "total": len(CAPABILITIES),
            "status_values": list(STATUSES), "claim_ceiling": "TEST_ENV_ONLY"}


def evaluate_task_routing(task_decisions: dict, *, base_dir: str | Path | None = None,
                          strict: bool = False,
                          task_features_by_task: dict | None = None) -> dict:
    """Per-task exact-set validation: every task must consider all 14 capabilities."""
    errors: list[str] = []
    results: dict[str, dict] = {}
    if not isinstance(task_decisions, dict) or not task_decisions:
        return {"ok": False, "status": "FAIL_CLOSED", "errors": ["TASK_DECISIONS_EMPTY"],
                "results": {}, "claim_ceiling": "TEST_ENV_ONLY"}
    for task_id, decs in task_decisions.items():
        if not isinstance(task_id, str) or not task_id.strip():
            errors.append("TASK_ID_INVALID")
            continue
        features = (task_features_by_task or {}).get(task_id)
        r = evaluate_routing(decs, require_all=True, base_dir=base_dir,
                             strict=strict, task_id=task_id,
                             task_features=features)
        results[task_id] = r
        errors.extend(f"{task_id}:{e}" for e in r.get("errors", []))
    return {"ok": not errors, "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
            "errors": sorted(set(errors)), "results": results,
            "tasks": len(results), "claim_ceiling": "TEST_ENV_ONLY"}


def _read_ref(base_dir: Path, ref) -> tuple[dict | None, str | None]:
    if not isinstance(ref, str) or not ref.strip():
        return None, "missing"
    p = Path(ref)
    if p.is_absolute() or ".." in p.parts:
        return None, "unsafe"
    target = (base_dir / p).resolve()
    try:
        target.relative_to(base_dir.resolve())
    except ValueError:
        return None, "unsafe"
    if not target.is_file():
        return None, "missing"
    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None, "invalid_json"
    if not isinstance(data, dict):
        return None, "not_object"
    return data, None


def evaluate_routing(decisions: list[dict], *, require_all: bool = True,
                     base_dir: str | Path | None = None, strict: bool = False,
                     task_id: str | None = None, task_features=None) -> dict:
    """Validate per-task capability decisions; fail-closed on orphans/skips."""
    errors: list[str] = []
    if not isinstance(decisions, list):
        return {"ok": False, "status": "FAIL_CLOSED", "errors": ["DECISIONS_NOT_LIST"],
                "claim_ceiling": "TEST_ENV_ONLY"}
    seen: set[str] = set()
    counts = {s: 0 for s in STATUSES}
    consumed: list[str] = []
    derived = derive_trigger_basis(task_features)
    root = Path(base_dir).resolve() if base_dir is not None else None
    for d in decisions:
        if not isinstance(d, dict):
            errors.append("DECISION_NOT_OBJECT")
            continue
        cap = d.get("capability")
        if cap not in CAPABILITIES:
            errors.append(f"UNKNOWN_CAPABILITY:{cap}")
            continue
        if cap in seen:
            errors.append(f"DUPLICATE_DECISION:{cap}")
            continue
        seen.add(cap)
        status = d.get("status")
        if status not in STATUSES:
            errors.append(f"STATUS_INVALID:{cap}:{status}")
            continue
        counts[status] += 1
        trigger = d.get("trigger") is True
        authorized = d.get("authorized") is True
        reason = str(d.get("reason") or "").strip()
        if status in ("NOT_TRIGGERED", "SKIPPED_BY_POLICY", "BLOCKED") and not reason:
            errors.append(f"REASON_REQUIRED:{cap}:{status}")
        if trigger and authorized and status != "INVOKED":
            errors.append(f"ROUTING_VIOLATION:{cap}:{status}")
        if status == "SKIPPED_BY_POLICY" and not trigger:
            errors.append(f"SKIP_NOT_TRIGGERED:{cap}")
        if status == "INVOKED":
            if not trigger:
                errors.append(f"INVOKED_WITHOUT_TRIGGER:{cap}")
            if not d.get("raw_ref") or not d.get("producer"):
                errors.append(f"INVOCATION_EVIDENCE_MISSING:{cap}")
            consumer = d.get("consumer")
            cons_ref = str(d.get("consumption_ref") or "").strip()
            if not consumer or not cons_ref:
                errors.append(f"ORPHAN_OUTPUT:{cap}")
            else:
                consumed.append(cap)
        if strict:
            baseline = str(d.get("trigger_basis") or "").strip()
            if not baseline:
                errors.append(f"TRIGGER_BASIS_REQUIRED:{cap}")
            required_basis = derived.get(cap) or []
            if bool(trigger) != bool(required_basis):
                errors.append(f"TRIGGER_MISMATCH:{cap}")
            elif required_basis and baseline != ",".join(sorted(required_basis)):
                errors.append(f"TRIGGER_BASIS_MISMATCH:{cap}")
            if required_basis and (not trigger or status == "NOT_TRIGGERED"
                                   or (authorized and status != "INVOKED")):
                errors.append(f"TRIGGER_MISMATCH:{cap}")
            if status == "INVOKED" and root is not None:
                raw, raw_err = _read_ref(root, d.get("raw_ref"))
                cons, cons_err = _read_ref(root, d.get("consumption_ref"))
                if raw_err == "missing":
                    errors.append(f"EVIDENCE_REF_MISSING:{cap}:raw_ref")
                elif raw_err:
                    errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:raw_ref:{raw_err}")
                if cons_err == "missing":
                    errors.append(f"EVIDENCE_REF_MISSING:{cap}:consumption_ref")
                elif cons_err:
                    errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:consumption_ref:{cons_err}")
                if isinstance(raw, dict):
                    if raw.get("kind") != "AES_CAPABILITY_INVOCATION_RECEIPT" \
                            or raw.get("capability") != cap or raw.get("producer") != d.get("producer"):
                        errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:raw_receipt")
                    elif not re.fullmatch(r"[0-9a-f]{64}", str(raw.get("output_digest") or "")):
                        errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:output_digest")
                    raw_task = raw.get("task_id")
                    if not isinstance(raw_task, str) or not raw_task.strip():
                        errors.append(f"EVIDENCE_TASK_MISSING:{cap}")
                    elif task_id and raw_task != task_id:
                        errors.append(f"EVIDENCE_TASK_MISMATCH:{cap}")
                    art_ref = raw.get("output_artifact_ref")
                    if not isinstance(art_ref, str) or not art_ref.strip():
                        errors.append(f"EVIDENCE_ARTIFACT_REF_MISSING:{cap}")
                    elif root is not None:
                        ap = (root / art_ref).resolve()
                        try:
                            ap.relative_to(root)
                            if not ap.is_file():
                                errors.append(f"EVIDENCE_REF_MISSING:{cap}:output_artifact_ref")
                            elif hashlib.sha256(ap.read_bytes()).hexdigest() != raw.get("output_digest"):
                                errors.append(f"EVIDENCE_REF_MISMATCH:{cap}:output_digest")
                        except ValueError:
                            errors.append(f"EVIDENCE_REF_MISSING:{cap}:output_artifact_ref")
                elif raw is not None:
                    errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:raw_receipt")
                if isinstance(cons, dict) and isinstance(raw, dict):
                    if cons.get("kind") != "AES_CAPABILITY_CONSUMPTION_RECEIPT" \
                            or cons.get("capability") != cap or cons.get("consumer") != d.get("consumer"):
                        errors.append(f"CONSUMPTION_MISMATCH:{cap}:identity")
                    if cons.get("input_digest") != raw.get("output_digest"):
                        errors.append(f"CONSUMPTION_MISMATCH:{cap}:digest")
                    if not str(cons.get("effect") or "").strip():
                        errors.append(f"CONSUMPTION_MISMATCH:{cap}:effect")
                    cons_task = cons.get("task_id")
                    if not isinstance(cons_task, str) or not cons_task.strip():
                        errors.append(f"EVIDENCE_TASK_MISSING:{cap}:consumer")
                    elif task_id and cons_task != task_id:
                        errors.append(f"EVIDENCE_TASK_MISMATCH:{cap}:consumer")
                elif cons is not None:
                    errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:consumption_receipt")
    if require_all:
        for cap in CAPABILITIES:
            if cap not in seen:
                errors.append(f"UNCONSIDERED_CAPABILITY:{cap}")
    invoked = counts["INVOKED"]
    return {
        "ok": not errors,
        "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
        "errors": sorted(set(errors)),
        "counts": counts,
        "considered": len(seen),
        "invoked": invoked,
        "consumed": len(consumed),
        "strict": bool(strict),
        "claim_ceiling": "TEST_ENV_ONLY",
    }
