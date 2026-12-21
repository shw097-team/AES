"""JIT capability routing governance (AMBP r9, REQ-AES-054).

Every capability is *considered* for every task; only triggered ones are
invoked.  Decisions must be explicit: INVOKED, NOT_TRIGGERED, BLOCKED or
SKIPPED_BY_POLICY.  A triggered+authorized capability that is not invoked is
a routing violation, and an INVOKED output without a real consumer is an
orphan and is not counted as value.
"""

from __future__ import annotations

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


def registry() -> dict:
    owners: dict[str, int] = {}
    for spec in CAPABILITIES.values():
        owners[spec["owner"]] = owners.get(spec["owner"], 0) + 1
    return {"schema_version": 1, "kind": "AES_CAPABILITY_REGISTRY",
            "capabilities": {k: dict(v) for k, v in CAPABILITIES.items()},
            "composition": owners, "total": len(CAPABILITIES),
            "status_values": list(STATUSES), "claim_ceiling": "TEST_ENV_ONLY"}


def evaluate_task_routing(task_decisions: dict) -> dict:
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
        r = evaluate_routing(decs, require_all=True)
        results[task_id] = r
        errors.extend(f"{task_id}:{e}" for e in r.get("errors", []))
    return {"ok": not errors, "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
            "errors": sorted(set(errors)), "results": results,
            "tasks": len(results), "claim_ceiling": "TEST_ENV_ONLY"}


def evaluate_routing(decisions: list[dict], *, require_all: bool = True) -> dict:
    """Validate per-task capability decisions; fail-closed on orphans/skips."""
    errors: list[str] = []
    if not isinstance(decisions, list):
        return {"ok": False, "status": "FAIL_CLOSED", "errors": ["DECISIONS_NOT_LIST"],
                "claim_ceiling": "TEST_ENV_ONLY"}
    seen: set[str] = set()
    counts = {s: 0 for s in STATUSES}
    consumed: list[str] = []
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
        "claim_ceiling": "TEST_ENV_ONLY",
    }
