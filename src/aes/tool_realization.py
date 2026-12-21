"""TRC — Tool Realization Contract projection (AMBP r9, REQ-AES-052/053).

SBB stays side-effect free: it only selects.  TRC turns each Selected /
required tool into a named obligation that the existing DAG must satisfy
before its consumers can be accepted.  This module performs pure structural
projection/validation; installation itself belongs to FDE Execute under an
ExecutionGrant.
"""

from __future__ import annotations

import re

from .orchestration import AESError

POLICIES = ("REQUIRED_BOOTSTRAP", "BEFORE_USE", "CONDITIONAL_JIT",
            "OPTIONAL", "NATIVE_PROVIDED", "METHOD_ONLY", "EXTERNAL_HOLD")
STATES = ("RESOLVED", "INSTALLED", "WIRED", "QUALIFIED", "ACTIVE")
OBLIGATION_FIELDS = (
    "tool_id", "source_requirement", "selected_version", "selection",
    "realization_policy", "target_environment", "install_provider",
    "install_task_id", "required_before", "consumer_tasks",
    "qualification_command", "capability_probe", "authorization_ref",
    "fallback_policy", "rollback_ref",
)
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


def normalize_obligation(spec: dict) -> dict:
    if not isinstance(spec, dict):
        raise AESError("TOOL_OBLIGATION_INVALID", "tool spec 必須是物件")
    out = {k: spec.get(k) for k in OBLIGATION_FIELDS}
    out["selection"] = out.get("selection") or "CANDIDATE"
    out["realization_policy"] = out.get("realization_policy") or "BEFORE_USE"
    out["required_before"] = list(out.get("required_before") or [])
    out["consumer_tasks"] = list(out.get("consumer_tasks") or [])
    out["qualification_command"] = list(out.get("qualification_command") or [])
    out["capability_probe"] = list(out.get("capability_probe") or [])
    return out


def validate_obligation(ob: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(ob, dict):
        return ["TOOL_OBLIGATION_NOT_OBJECT"]
    for key in OBLIGATION_FIELDS:
        if key not in ob:
            errors.append(f"TOOL_FIELD_MISSING:{key}")
    for key in ("tool_id", "source_requirement", "target_environment", "install_provider"):
        if not isinstance(ob.get(key), str) or not str(ob.get(key)).strip():
            errors.append(f"TOOL_FIELD_EMPTY:{key}")
    if ob.get("realization_policy") not in POLICIES:
        errors.append("TOOL_POLICY_INVALID")
    if not ob.get("consumer_tasks") or not isinstance(ob.get("consumer_tasks"), list):
        errors.append("TOOL_ORPHAN_NO_CONSUMER")
    for key in ("required_before", "consumer_tasks"):
        val = ob.get(key)
        if not isinstance(val, list) or any(not isinstance(v, str) or not v.strip() for v in val):
            errors.append(f"TOOL_TASK_LIST_INVALID:{key}")
    ver = ob.get("selected_version")
    if ob.get("realization_policy") in ("REQUIRED_BOOTSTRAP", "BEFORE_USE", "CONDITIONAL_JIT") \
            and ob.get("selection") not in ("Selected", "SELECTED", "Candidate", "CANDIDATE"):
        errors.append("TOOL_SELECTION_INVALID")
    if ver not in (None, "UNRESOLVED") and not (isinstance(ver, str) and SEMVER_RE.match(ver)):
        errors.append("TOOL_VERSION_INVALID")
    return sorted(set(errors))


def project_obligations(specs: list[dict], tasks: dict[str, dict]) -> dict:
    """Project tool obligations and check each consumer task's hard deadline."""
    errors: list[str] = []
    obligations: dict[str, dict] = {}
    if not isinstance(specs, list):
        return {"ok": False, "status": "FAIL_CLOSED", "errors": ["TOOL_SPECS_NOT_LIST"],
                "obligations": {}}
    for raw in specs:
        try:
            ob = normalize_obligation(raw)
        except AESError as exc:
            errors.append(f"TOOL_SPEC_INVALID:{exc.message}")
            continue
        tid = str(ob.get("tool_id") or "")
        if not tid or tid in obligations:
            errors.append(f"TOOL_ID_INVALID:{tid}")
            continue
        errors.extend(f"{tid}:{e}" for e in validate_obligation(ob))
        for c in ob.get("consumer_tasks", []):
            if c not in tasks:
                errors.append(f"TOOL_CONSUMER_MISSING:{tid}:{c}")
                continue
            deps = list((tasks.get(c) or {}).get("depends_on", []))
            if ob.get("install_task_id") and ob["install_task_id"] not in deps:
                errors.append(f"TOOL_DEADLINE_NOT_EDGE:{tid}:{c}")
        obligations[tid] = ob
    return {"ok": not errors, "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
            "errors": sorted(set(errors)), "obligations": obligations,
            "claim_ceiling": "TEST_ENV_ONLY"}


def evaluate_realization(obligation: dict, receipt: dict, accepted_tasks: list[str] | None = None) -> dict:
    """Check Resolved != Installed != Wired != Qualified != Active, fail-closed."""
    errors = validate_obligation(obligation)
    if not isinstance(receipt, dict):
        return {"ok": False, "status": "FAIL_CLOSED", "errors": errors + ["RECEIPT_NOT_OBJECT"]}
    policy = obligation.get("realization_policy")
    if policy in ("OPTIONAL", "METHOD_ONLY", "EXTERNAL_HOLD"):
        return {"ok": True, "status": "NOT_REQUIRED_BY_POLICY", "errors": errors}
    state = receipt.get("state")
    if state not in STATES:
        errors.append("TOOL_STATE_INVALID")
    pin = receipt.get("pin")
    want = obligation.get("selected_version")
    if not isinstance(pin, str) or not pin or pin in ("latest", "UNRESOLVED") or not SEMVER_RE.match(pin):
        errors.append("TOOL_PIN_UNRESOLVED")
    elif isinstance(want, str) and want != "UNRESOLVED" and want != pin:
        errors.append("TOOL_PIN_MISMATCH")
    if state not in ("QUALIFIED", "ACTIVE"):
        errors.append("TOOL_NOT_QUALIFIED")
    for key in ("probe_ref", "authorization_ref", "readback_ref"):
        if not isinstance(receipt.get(key), str) or not str(receipt.get(key)).strip():
            errors.append(f"TOOL_{key.upper()}_MISSING")
    if policy != "NATIVE_PROVIDED":
        if not isinstance(receipt.get("install_ref"), str) or not str(receipt.get("install_ref")).strip():
            errors.append("TOOL_INSTALL_REF_MISSING")
    if state != "ACTIVE":
        errors.append("TOOL_NOT_ACTIVE")
    consumed = receipt.get("consumed_by") or []
    if not isinstance(consumed, list):
        consumed = []
    for c in obligation.get("consumer_tasks", []):
        if accepted_tasks is None or c in accepted_tasks:
            if c not in consumed:
                errors.append(f"TOOL_CONSUMER_NOT_CONSUMED:{c}")
    return {"ok": not errors, "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
            "errors": sorted(set(errors)), "claim_ceiling": "TEST_ENV_ONLY"}
