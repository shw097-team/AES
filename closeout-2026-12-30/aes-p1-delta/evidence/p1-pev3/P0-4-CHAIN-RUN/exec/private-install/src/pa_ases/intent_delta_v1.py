"""PA-owned semantic delta / REVISE guard (REQ-AES-149)."""
from __future__ import annotations

from .v1_common import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"


def _text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _id(row, *keys):
    for k in keys:
        if isinstance(row, dict) and _text(row.get(k)):
            return row[k]
    return None


def _map(rows, *keys) -> dict[str, dict]:
    return {_id(r, *keys): r for r in _list(rows) if _id(r, *keys)}


def _digest(obj) -> str:
    return canonical_digest(obj)


def _requirement_diff(base: dict, new: dict) -> dict:
    b = _map(base.get("requirements"), "id")
    n = _map(new.get("requirements"), "id")
    added = sorted(set(n) - set(b))
    removed = sorted(set(b) - set(n))
    changed = sorted(k for k in set(b) & set(n)
                     if str(b[k].get("text", "")) != str(n[k].get("text", "")))
    return {"added": added, "removed": removed, "changed": changed}


def _case_diff(base: dict, new: dict) -> dict:
    b = _map(base.get("acceptance_cases"), "id")
    n = _map(new.get("acceptance_cases"), "id")
    added = sorted(set(n) - set(b))
    removed = sorted(set(b) - set(n))
    changed = sorted(k for k in set(b) & set(n)
                     if str(b[k].get("expected", "")) != str(n[k].get("expected", "")))
    return {"added": added, "removed": removed, "changed": changed}


def _turn_diff(base: dict, new: dict) -> dict:
    b = _map(base.get("turns"), "id")
    n = _map(new.get("turns"), "id")
    changed = sorted(k for k in set(b) & set(n)
                     if any(str(b[k].get(f, "")) != str(n[k].get(f, ""))
                            for f in ("text", "role", "supersedes")))
    return {
        "added": sorted(set(n) - set(b)),
        "removed": sorted(set(b) - set(n)),
        "changed": changed,
    }


def _non_goal_diff(base: dict, new: dict) -> dict:
    b = {str(x) for x in _list(base.get("non_goals"))}
    n = {str(x) for x in _list(new.get("non_goals"))}
    return {"added": sorted(n - b), "removed": sorted(b - n)}


def _intent_diff(base: dict, new: dict) -> dict:
    b_atoms = _map(base.get("atoms") or base.get("intent_atoms"), "atom_id", "id")
    n_atoms = _map(new.get("atoms") or new.get("intent_atoms"), "atom_id", "id")
    b_proj = _map(base.get("projections") or base.get("intent_projections"),
                  "projection_id", "id")
    n_proj = _map(new.get("projections") or new.get("intent_projections"),
                  "projection_id", "id")
    return {
        "atoms_changed": sorted(k for k in set(b_atoms) & set(n_atoms)
                                if b_atoms[k] != n_atoms[k]),
        "atoms_added": sorted(set(n_atoms) - set(b_atoms)),
        "atoms_removed": sorted(set(b_atoms) - set(n_atoms)),
        "projections_changed": sorted(k for k in set(b_proj) & set(n_proj)
                                      if b_proj[k] != n_proj[k]),
        "projections_added": sorted(set(n_proj) - set(b_proj)),
        "projections_removed": sorted(set(b_proj) - set(n_proj)),
    }


def _task_case_maps(doc: dict) -> tuple[dict[str, set], dict[str, set]]:
    task_map = {k: set() for k in _map(doc.get("requirements"), "id")}
    case_map = {k: set() for k in _map(doc.get("requirements"), "id")}
    for row in _list(doc.get("requirement_traceability")):
        if not isinstance(row, dict):
            continue
        rid = row.get("requirement_id") or row.get("requirement")
        if not rid:
            continue
        tasks = row.get("tasks") or row.get("task_ids") or []
        if isinstance(tasks, str):
            tasks = [x.strip() for x in tasks.split(",") if x.strip()]
        cases = row.get("acceptance_cases") or row.get("cases") or []
        if isinstance(cases, str):
            cases = [x.strip() for x in cases.split(",") if x.strip()]
        task_map.setdefault(rid, set()).update(tasks)
        case_map.setdefault(rid, set()).update(cases)
    for task in _list(doc.get("dag")):
        if not isinstance(task, dict):
            continue
        tid = task.get("task_id") or task.get("id")
        for rid in task.get("requirement_refs") or task.get("requirement_ids") or []:
            task_map.setdefault(rid, set()).add(tid)
    for case in _list(doc.get("acceptance_cases")):
        if not isinstance(case, dict):
            continue
        rid = case.get("requirement")
        if rid and case.get("id"):
            case_map.setdefault(rid, set()).add(case["id"])
    return task_map, case_map


def semantic_delta(base: dict, new: dict, change: dict | None = None) -> dict:
    """Detect semantic changes without requiring caller-enumerated IDs."""
    if not isinstance(base, dict) or not isinstance(new, dict):
        raise ValueError("base/new 必須是 JSON 物件")
    req_diff = _requirement_diff(base, new)
    ac_diff = _case_diff(base, new)
    turn_diff = _turn_diff(base, new)
    ng_diff = _non_goal_diff(base, new)
    intent_diff = _intent_diff(base, new)
    changed_reqs = sorted(set(req_diff["added"]) | set(req_diff["removed"])
                          | set(req_diff["changed"]))
    changed_cases = sorted(set(ac_diff["added"]) | set(ac_diff["removed"])
                           | set(ac_diff["changed"]))
    task_map, case_map = _task_case_maps(new)
    errors: list[str] = []
    affected_tasks: set[str] = set()
    affected_cases: set[str] = set(changed_cases)
    for rid in changed_reqs:
        if not task_map.get(rid):
            errors.append(f"INTENT_DELTA_TASK_UNMAPPED:{rid}")
        affected_tasks.update(task_map.get(rid) or set())
        if not case_map.get(rid):
            errors.append(f"INTENT_DELTA_CASE_UNMAPPED:{rid}")
        affected_cases.update(case_map.get(rid) or set())
    # Changed AC expected must still map to a requirement; unknown => error.
    for cid in changed_cases:
        if not any(cid in cases for cases in case_map.values()):
            errors.append(f"INTENT_DELTA_CASE_UNMAPPED:{cid}")
    semantic_change = bool(
        changed_reqs or changed_cases or turn_diff["added"] or turn_diff["removed"]
        or turn_diff["changed"] or ng_diff["added"] or ng_diff["removed"]
        or intent_diff["atoms_changed"] or intent_diff["atoms_added"]
        or intent_diff["atoms_removed"] or intent_diff["projections_changed"]
        or intent_diff["projections_added"] or intent_diff["projections_removed"]
    )
    if semantic_change and not affected_cases:
        errors.append("INTENT_DELTA_CASE_SET_EMPTY")
    requires = bool(semantic_change or changed_reqs or changed_cases)
    # DAG downstream propagation over affected tasks.
    dag_rows = [t for t in _list(new.get("dag")) if isinstance(t, dict)]
    children: dict[str, set[str]] = {}
    for row in dag_rows:
        tid = row.get("task_id") or row.get("id")
        deps = row.get("depends_on") or []
        if isinstance(deps, str):
            deps = [x.strip() for x in deps.split(",") if x.strip()]
        for dep in deps:
            children.setdefault(dep, set()).add(tid)
    stack = list(affected_tasks)
    closure = set(affected_tasks)
    while stack:
        cur = stack.pop()
        for child in children.get(cur, ()):
            if child not in closure:
                closure.add(child)
                stack.append(child)
    affected_tasks = closure
    if semantic_change and not affected_tasks and changed_reqs:
        # already emitted unmapped task errors per requirement
        pass
    delta = {
        "schema_version": 1,
        "kind": "AES_INTENT_SEMANTIC_DELTA",
        "ok": not errors,
        "requires_recompile": requires,
        "changed_requirements": changed_reqs,
        "changed_acceptance_cases": changed_cases,
        "requirement_diff": req_diff,
        "acceptance_diff": ac_diff,
        "turn_diff": turn_diff,
        "non_goal_diff": ng_diff,
        "intent_diff": intent_diff,
        "affected_tasks": sorted(affected_tasks),
        "affected_cases": sorted(affected_cases),
        "errors": sorted(set(errors)),
        "base_digest": _digest({k: v for k, v in base.items()
                                if k not in ("digest", "ledger_digest", "created_at")}),
        "new_digest": _digest({k: v for k, v in new.items()
                               if k not in ("digest", "ledger_digest", "created_at")}),
        "change": change,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    delta["semantic_delta_digest"] = _digest(
        {k: v for k, v in delta.items() if k != "semantic_delta_digest"})
    return delta


def require_recompile(delta: dict) -> bool:
    return bool(isinstance(delta, dict) and delta.get("requires_recompile")
                and not delta.get("errors"))


def revise_recompile(base: dict, new: dict, change: dict | None = None) -> dict:
    delta = semantic_delta(base, new, change)
    if not delta["ok"]:
        return delta
    return {
        **delta,
        "compiled_bundle_digest": _digest({
            "base": delta["base_digest"], "new": delta["new_digest"],
            "affected_tasks": delta["affected_tasks"],
            "affected_cases": delta["affected_cases"],
        }),
        "recompile_required": delta["requires_recompile"],
    }
