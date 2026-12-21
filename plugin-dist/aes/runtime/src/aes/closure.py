"""RCC — Requirement-to-Capability Closure projection (AMBP r9).

Fail-closed structural projection over the canonical AMBP sources, acceptance
cases and DAG.  It never mutates specs and never claims semantic proof; the
output is STRUCTURAL_PASS_ONLY and stays TEST_ENV_ONLY.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

from .orchestration import AESError

NECESSITIES = ("REQUIRED", "OPTIONAL_OWNER", "DEFERRED_OWNER",
               "WITHDRAWN_OWNER", "CONDITIONAL_OWNER")
DISPOSITIONS = ("CARRIED_OPEN", "VERIFIED_SAME_OUTCOME", "SUPERSEDED_EQUIVALENT",
                "DEFERRED_OWNER", "BLOCKED_DEPENDENCY", "WITHDRAWN_OWNER")
CASE_STATUSES = ("PASS_TESTED", "DOC_CONTRACT_TESTED", "PLANNED", "HOLD", "TESTED", "PASS")
COMPLETED_CASE_STATUSES = ("PASS_TESTED", "DOC_CONTRACT_TESTED")
R9_COHORT_MIN = 49
METRIC_KEYS = ("valid_accepted", "needed", "active_tools", "required_tools",
               "eligible_invocations", "unjustified_misses", "consumed_outputs",
               "repaired_defects", "actual_defects", "regression_failures",
               "reopened_defects", "inappropriate_holds", "duplicate_owner_asks",
               "owner_interventions", "wall_seconds", "tokens", "cost")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_json(obj) -> str:
    text = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return _sha256_bytes(text.encode("utf-8"))


def _split_requirements(value) -> list[str]:
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [r.strip() for r in re.split(r"[,，]", str(value or "")) if r.strip()]


def read_sources(path: str | Path) -> tuple[dict, str]:
    p = Path(path)
    if not p.is_file():
        raise AESError("CLOSURE_SOURCE_MISSING", f"缺少 sources：{path}")
    data = p.read_bytes()
    try:
        return json.loads(data.decode("utf-8-sig")), _sha256_bytes(data)
    except Exception as exc:  # noqa: BLE001
        raise AESError("CLOSURE_SOURCE_INVALID", f"sources JSON 無效：{exc}") from exc


def read_cases(path: str | Path) -> tuple[list[dict], str]:
    p = Path(path)
    if not p.is_file():
        raise AESError("CLOSURE_CASES_MISSING", f"缺少 acceptance cases：{path}")
    data = p.read_bytes()
    lines = data.decode("utf-8-sig").splitlines()
    if not lines:
        raise AESError("CLOSURE_CASES_INVALID", "acceptance cases 為空")
    header = lines[0].split("\t")
    expected_header = ["case_id", "phase", "requirement", "expected", "verification", "status"]
    if header != expected_header:
        raise AESError("CLOSURE_CASES_INVALID", f"cases 欄位不符：{header}")
    rows = []
    for i, line in enumerate(lines[1:], start=2):
        fields = line.split("\t")
        if len(fields) != 6 or not all(f.strip() for f in fields):
            raise AESError("CLOSURE_CASES_INVALID", f"cases 第 {i} 列格式不符")
        rows.append(dict(zip(header, fields)))
    return rows, _sha256_bytes(data)


def project_universe(sources: dict, cases: list[dict], *, cohort_min: int = R9_COHORT_MIN) -> dict:
    """Project requirement universe U, DAG and exact case map from canonical sources.

    Requirements below ``cohort_min`` are the historical r8 baseline and are
    recorded as VERIFIED_SAME_OUTCOME (already verified under r8; r9 only
    regresses them).  Requirements at/above the cohort must be anchored to at
    least one DAG task and one acceptance case (no orphan, no silent optional).
    """
    errors: list[str] = []
    reqs = sources.get("requirements") or []
    dag = sources.get("dag") or []
    req_out: dict[str, dict] = {}
    tasks: dict[str, dict] = {}
    for row in dag:
        tid = str(row.get("task_id") or "")
        if not tid or tid in tasks:
            errors.append(f"DAG_TASK_INVALID:{tid}")
            continue
        dep = [d.strip() for d in re.split(r"[,;]", str(row.get("depends_on", "")))
               if d.strip() and d.strip() != "-"]
        tasks[tid] = {"depends_on": dep, "write_scope": row.get("write_scope", ""),
                      "expected": row.get("expected", "")}
    # cycle check (Kahn)
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(t: str) -> None:
        if t in visiting:
            errors.append(f"DAG_CYCLE:{t}")
            return
        if t in visited:
            return
        visiting.add(t)
        for d in tasks.get(t, {}).get("depends_on", []):
            if d not in tasks:
                errors.append(f"DAG_DEP_MISSING:{t}:{d}")
            else:
                visit(d)
        visiting.discard(t)
        visited.add(t)

    for t in tasks:
        visit(t)
    # task -> requirements referenced in expected text
    task_reqs: dict[str, list[str]] = {}
    for tid, spec in tasks.items():
        refs = set()
        for m in re.finditer(r"REQ(?:-AES)?[- ](\d{3})(?:/(\d{3}))?", str(spec["expected"])):
            refs.add(f"REQ-AES-{int(m.group(1)):03d}")
            if m.group(2):
                refs.add(f"REQ-AES-{int(m.group(2)):03d}")
        for rid in refs:
            task_reqs.setdefault(rid, []).append(tid)
    cases_by_req: dict[str, list[str]] = {}
    case_out: dict[str, dict] = {}
    for c in cases:
        cid = c["case_id"]
        if cid in case_out:
            errors.append(f"CASE_DUPLICATE:{cid}")
        rids = _split_requirements(c["requirement"])
        case_out[cid] = {"requirements": rids, "status": c["status"],
                         "verification": c["verification"], "expected": c["expected"]}
        if c["status"] not in CASE_STATUSES:
            errors.append(f"CASE_STATUS_INVALID:{cid}:{c['status']}")
        for rid in rids:
            cases_by_req.setdefault(rid, []).append(cid)
    for r in reqs:
        rid = str(r.get("id") or "")
        if not rid or rid in req_out:
            errors.append(f"REQ_INVALID:{rid}")
            continue
        try:
            num = int(rid.rsplit("-", 1)[1])
        except Exception:  # noqa: BLE001
            errors.append(f"REQ_ID_INVALID:{rid}")
            continue
        necessity = r.get("necessity", "REQUIRED")
        if necessity not in NECESSITIES:
            errors.append(f"REQ_NECESSITY_INVALID:{rid}")
        cohort = "r8-baseline" if num < cohort_min else "r9-fsc"
        entry = {
            "necessity": necessity,
            "cohort": cohort,
            "cases": sorted(cases_by_req.get(rid, [])),
            "tasks": sorted(task_reqs.get(rid, [])),
        }
        if cohort == "r8-baseline":
            entry["disposition"] = "VERIFIED_SAME_OUTCOME"
        else:
            entry["disposition"] = "CARRIED_OPEN"
            if not entry["tasks"]:
                errors.append(f"REQ_ORPHAN_TASK:{rid}")
            if not entry["cases"]:
                errors.append(f"REQ_ORPHAN_CASE:{rid}")
        req_out[rid] = entry
    for rid in cases_by_req:
        if rid not in req_out:
            errors.append(f"CASE_ORPHAN_REQ:{rid}")
    if not req_out:
        errors.append("EMPTY_REQUIREMENT_UNIVERSE")
    return {
        "schema_version": 1,
        "kind": "AES_RCC_CLOSURE_CONTRACT",
        "mission_id": sources.get("mission_id", "AES"),
        "revision": sources.get("revision", ""),
        "plan_revision": sources.get("revision", ""),
        "scope_state": sources.get("acceptance_ref", ""),
        "cohort_min": cohort_min,
        "requirements": req_out,
        "tasks": tasks,
        "cases": case_out,
        "errors": sorted(set(errors)),
        "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
        "claim_ceiling": "TEST_ENV_ONLY",
    }


def validate_contract(contract: dict) -> list[str]:
    """Independently re-check a projected contract (no trust in status field)."""
    errors: list[str] = []
    if not isinstance(contract, dict):
        return ["CONTRACT_NOT_OBJECT"]
    if contract.get("schema_version") != 1 or contract.get("kind") != "AES_RCC_CLOSURE_CONTRACT":
        errors.append("CONTRACT_SCHEMA_INVALID")
    if not contract.get("plan_revision"):
        errors.append("CONTRACT_PLAN_REVISION_MISSING")
    reqs = contract.get("requirements")
    tasks = contract.get("tasks")
    cases = contract.get("cases")
    if not isinstance(reqs, dict) or not reqs:
        errors.append("EMPTY_REQUIREMENT_UNIVERSE")
    if not isinstance(tasks, dict) or not tasks:
        errors.append("EMPTY_TASKS")
    if not isinstance(cases, dict) or not cases:
        errors.append("EMPTY_CASES")
    if errors:
        return errors
    visiting: set[str] = set()
    visited: set[str] = set()

    def _visit(t: str) -> None:
        if t in visiting:
            errors.append(f"DAG_CYCLE:{t}")
            return
        if t in visited or t not in tasks:
            return
        visiting.add(t)
        for d in tasks[t].get("depends_on", []):
            if d not in tasks:
                errors.append(f"DAG_DEP_MISSING:{t}:{d}")
            else:
                _visit(d)
        visiting.discard(t)
        visited.add(t)

    for t in tasks:
        _visit(t)
    referenced_tasks = {t for r in reqs.values() for t in (r.get("tasks") or [])}
    for tid in tasks:
        num_text = tid[1:] if tid[:1] == "T" else ""
        if num_text.isdigit() and int(num_text) > 51 and tid not in referenced_tasks:
            errors.append(f"TASK_ORPHAN:{tid}")
    for tid, spec in tasks.items():
        if not isinstance(spec, dict) or not isinstance(spec.get("depends_on"), list):
            errors.append(f"TASK_INVALID:{tid}")
            continue
        for d in spec["depends_on"]:
            if d not in tasks:
                errors.append(f"DAG_DEP_MISSING:{tid}:{d}")
    for rid, r in reqs.items():
        if not isinstance(r, dict):
            errors.append(f"REQ_INVALID:{rid}")
            continue
        if r.get("necessity") not in NECESSITIES:
            errors.append(f"REQ_NECESSITY_INVALID:{rid}")
        num_text = rid.rsplit("-", 1)[-1]
        if num_text.isdigit() and int(num_text) >= 49:
            if r.get("necessity") != "REQUIRED":
                errors.append(f"COHORT_OPTIONALIZATION_FORBIDDEN:{rid}")
            if r.get("disposition") != "CARRIED_OPEN":
                errors.append(f"COHORT_OPTIONALIZATION_FORBIDDEN:{rid}")
        if r.get("disposition") not in DISPOSITIONS:
            errors.append(f"REQ_DISPOSITION_INVALID:{rid}")
        if r.get("disposition") == "DEFERRED_OWNER":
            errors.append(f"REMAINING_REQUIRED_OUTCOME:{rid}")
        if r.get("necessity") == "REQUIRED" and r.get("disposition") != "VERIFIED_SAME_OUTCOME":
            if not r.get("tasks"):
                errors.append(f"REQ_ORPHAN_TASK:{rid}")
            if not r.get("cases"):
                errors.append(f"REQ_ORPHAN_CASE:{rid}")
            for t in r.get("tasks", []):
                if t not in tasks:
                    errors.append(f"REQ_TASK_MISSING:{rid}:{t}")
            for c in r.get("cases", []):
                if c not in cases:
                    errors.append(f"REQ_CASE_MISSING:{rid}:{c}")
                elif rid not in cases[c].get("requirements", []):
                    errors.append(f"CASE_REQ_MISMATCH:{rid}:{c}")
        if r.get("necessity") in ("OPTIONAL_OWNER", "DEFERRED_OWNER", "WITHDRAWN_OWNER"):
            if not r.get("owner_decision_ref"):
                errors.append(f"OWNER_DECISION_REQUIRED:{rid}")
    for cid, c in cases.items():
        if not isinstance(c, dict):
            errors.append(f"CASE_INVALID:{cid}")
            continue
        if c.get("status") not in CASE_STATUSES:
            errors.append(f"CASE_STATUS_INVALID:{cid}")
        elif c.get("status") not in COMPLETED_CASE_STATUSES:
            errors.append(f"CASE_STATUS_NOT_COMPLETED:{cid}:{c.get('status')}")
        for rid in c.get("requirements", []):
            if rid not in reqs:
                errors.append(f"CASE_ORPHAN_REQ:{rid}")
    return sorted(set(errors))


def evaluate_ledger(contract: dict, ledger: dict) -> dict:
    """Evaluate an execution ledger against a closure contract (fail-closed)."""
    errors = validate_contract(contract)
    if not isinstance(ledger, dict):
        return {"ok": False, "status": "FAIL_CLOSED", "errors": errors + ["LEDGER_NOT_OBJECT"]}
    for key in ("mission_id", "plan_revision", "subject_sha256", "oracle_sha256",
                "authorization_ref", "environment_digest"):
        val = ledger.get(key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"LEDGER_IDENTITY_MISSING:{key}")
        elif key in ("mission_id", "authorization_ref") and val != contract.get(key, val):
            errors.append(f"LEDGER_IDENTITY_MISMATCH:{key}")
    if (isinstance(contract, dict) and contract.get("plan_revision")
            and ledger.get("plan_revision") != contract.get("plan_revision")):
        errors.append("LEDGER_PLAN_REVISION_MISMATCH")
    if ledger.get("contract_digest") != contract_digest(contract):
        errors.append("LEDGER_CONTRACT_DIGEST_MISMATCH")
    accept = ledger.get("acceptance") or {}
    done = ledger.get("tasks") or {}
    if contract.get("source_digest") and ledger.get("source_digest") != contract.get("source_digest"):
        errors.append("LEDGER_SOURCE_DIGEST_MISMATCH")
    if contract.get("cases_digest") and ledger.get("cases_digest") != contract.get("cases_digest"):
        errors.append("LEDGER_CASES_DIGEST_MISMATCH")
    for t in done:
        if t not in (contract.get("tasks") or {}):
            errors.append(f"EXTRA_TASK_IN_LEDGER:{t}")
    for tid, spec in (contract.get("tasks") or {}).items():
        st = (done.get(tid) or {}).get("status")
        if st == "ACCEPTED":
            for d in spec.get("depends_on", []):
                if (done.get(d) or {}).get("status") != "ACCEPTED":
                    errors.append(f"UNMET_DEPENDENCY:{tid}:{d}")
    for rid, r in (contract.get("requirements") or {}).items():
        if r.get("necessity") != "REQUIRED":
            continue
        for t in r.get("tasks", []):
            if (done.get(t) or {}).get("status") != "ACCEPTED":
                errors.append(f"REQUIRED_TASK_NOT_ACCEPTED:{rid}:{t}")
        for c in r.get("cases", []):
            x = accept.get(c) or {}
            if x.get("verdict") != "PASS":
                errors.append(f"REQUIRED_CASE_NOT_PASS:{rid}:{c}")
                continue
            if not x.get("raw_ref") or not x.get("review_ref"):
                errors.append(f"CASE_EVIDENCE_MISSING:{c}")
            if x.get("subject_sha256") != ledger.get("subject_sha256"):
                errors.append(f"CASE_STALE_SUBJECT:{c}")
            if x.get("oracle_sha256") != ledger.get("oracle_sha256"):
                errors.append(f"CASE_ORACLE_MISMATCH:{c}")
    for cid, x in accept.items():
        if cid not in (contract.get("cases") or {}):
            errors.append(f"UNEXPECTED_CASE:{cid}")
    return {"ok": not errors, "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
            "errors": sorted(set(errors)), "claim_ceiling": "TEST_ENV_ONLY"}


def contract_digest(contract: dict) -> str:
    """Stable digest of a closure contract; excludes the digest field itself."""
    if not isinstance(contract, dict):
        raise AESError("CONTRACT_NOT_OBJECT", "closure contract 必須是物件")
    return _sha256_json({k: v for k, v in contract.items() if k != "contract_digest"})


def owner_summary(metrics: dict) -> dict:
    """Human-facing Owner report; missing numbers are NEVER coerced to zero."""
    m = metrics if isinstance(metrics, dict) else {}
    values = {}
    missing = []
    for key in METRIC_KEYS:
        v = m.get(key)
        if (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0
                or (isinstance(v, float) and not math.isfinite(v))):
            values[key] = "NOT_MEASURED"
            missing.append(key)
        else:
            values[key] = v

    def ratio(num_key: str, den_key: str):
        if values[num_key] == "NOT_MEASURED" or values[den_key] == "NOT_MEASURED":
            return None
        den = values[den_key]
        return round(values[num_key] / den, 4) if den else None

    return {
        "schema_version": 1,
        "kind": "AES_OWNER_SUMMARY",
        "purpose": m.get("purpose", "PERSONAL_PRIVATE_COMMUNITY"),
        "metrics": values,
        "missing": missing,
        "derived": {
            "verified_capability_rate": ratio("valid_accepted", "needed"),
            "tool_realization_rate": ratio("active_tools", "required_tools"),
            "unjustified_miss_rate": ratio("unjustified_misses", "eligible_invocations"),
            "repair_rate": ratio("repaired_defects", "actual_defects"),
        },
        "owner_decision_required": _owner_decisions(m.get("scope_change_items")),
        "claim_ceiling": "TEST_ENV_ONLY",
        "telemetry_policy": "missing values remain NOT_MEASURED; no fabrication",
    }


def _owner_decisions(items) -> list:
    if not isinstance(items, list):
        return []
    out = []
    for item in items:
        if not isinstance(item, dict):
            continue
        from . import purpose as _purpose
        route = _purpose.governance_route(item)
        if route.get("disposition") == "OWNER_DECISION_IF_SCOPE_CHANGES":
            out.append({"kind": item.get("kind"), "reason": route.get("reason"),
                        "affected_scope": route.get("blocks", [])})
    return out
