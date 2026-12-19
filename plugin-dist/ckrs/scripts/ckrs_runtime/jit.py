"""Minimal executable Outcome-Driven JIT research DAG (O0-O8)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

from .core import (
    BudgetLedger, CliError, has_reparse_in_existing_path, read_file_checked,
    read_json, sha256_bytes, utc_now, write_json_atomic,
)


TERMINAL = {"DONE", "SKIPPED", "NOT_TRIGGERED"}
VALID_STATUS = {"READY", "DONE", "SKIPPED", "BLOCKED", "NOT_TRIGGERED", "PENDING"}
REQUIRED_BASE = {"O0", "O1", "O2", "O3", "O4", "O5", "O7", "O8"}
SHORT_FAST_REQUIRED_BASE = REQUIRED_BASE - {"O5"}


def state_integrity_sha256(state: dict) -> str:
    """Deterministic digest over the mutable JIT state that gates read.

    This is a local consistency digest, not a host signature: a caller that
    rewrites both the state and this digest can still forge it.
    """
    payload = {
        key: value for key, value in state.items()
        if key not in ("integrity_sha256", "updated_at")
    }
    raw = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _stamp_integrity(state: dict) -> None:
    state["integrity_sha256"] = state_integrity_sha256(state)


class JsonParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _node_specs() -> list[dict]:
    return [
        {"id": "O0", "depends_on": [], "purpose": "corpus map and prompt obligations",
         "trigger": "always", "budget_role": "orchestration"},
        {"id": "O1", "depends_on": ["O0"], "purpose": "parallel targeted retrieval",
         "trigger": "always", "budget_role": "core_reading"},
        {"id": "O2", "depends_on": ["O1"], "purpose": "coverage outline across requested dimensions",
         "trigger": "always", "budget_role": "core_reading"},
        {"id": "O3", "depends_on": ["O2"], "purpose": "deep read and cross-document synthesis",
         "trigger": "always", "budget_role": "core_reading"},
        {"id": "O4", "depends_on": ["O3"], "purpose": "coverage gap check",
         "trigger": "always", "budget_role": "orchestration"},
        {"id": "O5", "depends_on": ["O3"], "purpose": "material-claim provenance and evidence axes",
         "trigger": "when_material_claims", "budget_role": "evidence"},
        {"id": "O6", "depends_on": ["O4", "O5"],
         "purpose": "triggered challenge or independent check",
         "trigger": "contrary_or_high_risk_or_decision_flip",
         "budget_role": "triggered_verification", "optional": True},
        {"id": "O7", "depends_on": ["O4", "O5", "O6"],
         "purpose": "single canonical report finalization",
         "trigger": "always", "budget_role": "core_reading"},
        {"id": "O8", "depends_on": ["O7"],
         "purpose": "coverage, citations, manifest, budget and consistency check",
         "trigger": "always", "budget_role": "orchestration"},
    ]


def _gap_nodes() -> dict:
    return {
        "O1b": {
            "id": "O1b", "depends_on": ["O4"],
            "purpose": "JIT targeted re-read for reported coverage gaps",
            "trigger": "gap_detected", "budget_role": "core_reading",
            "optional": True, "status": "PENDING", "attempts": 0,
            "evidence_refs": [], "note": "",
        },
        "O3b": {
            "id": "O3b", "depends_on": ["O1b"],
            "purpose": "JIT deep read/synthesis for coverage gaps, then O4 recheck",
            "trigger": "gap_detected", "budget_role": "core_reading",
            "optional": True, "status": "PENDING", "attempts": 0,
            "evidence_refs": [], "note": "",
        },
    }


def _read_checked_json(path: Path, kind: str) -> dict:
    raw, _, _ = read_file_checked(path, max_bytes=8 * 1024 * 1024)
    try:
        obj = json.loads(raw.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CliError("JSON_INVALID", f"{kind} JSON 無效：{exc}", 2) from exc
    if not isinstance(obj, dict):
        raise CliError("JSON_INVALID", f"{kind} 必須是 object", 2)
    return obj


def _safe_relative_ref(value: str) -> str:
    text = str(value or "").replace("\\", "/").strip()
    p = Path(text)
    if (not text or text.startswith("/") or p.is_absolute() or ":" in text
            or ".." in p.parts or "." in p.parts):
        raise CliError("UNSAFE_ARTIFACT_PATH", f"artifact ref 必須是安全相對路徑：{value!r}", 3)
    return p.as_posix()


def _required_missing(state: dict) -> list[str]:
    nodes = state["nodes"]
    missing = []
    required = _required_base(state)
    for nid in required:
        if nid in nodes and nodes[nid].get("status") != "DONE":
            missing.append(nid)
    for nid in ("O1b", "O3b"):
        if nid in nodes and nodes[nid].get("status") != "DONE":
            missing.append(nid)
    if (state.get("triggered") is True and "O6" in nodes
            and nodes["O6"].get("status") != "DONE"):
        missing.append("O6")
    return sorted(set(missing))


def _required_base(state: dict) -> set[str]:
    if (state.get("research_profile") == "short_fast"
            and not state.get("o5_triggered")):
        return SHORT_FAST_REQUIRED_BASE
    return REQUIRED_BASE


def _budget_blocked(state: dict) -> bool:
    snap = state.get("budget_snapshot") or {}
    for val in (snap.get("categories") or {}).values():
        if val.get("state") in ("EXHAUSTED", "PAUSED_SOFT_LIMIT_REQUEST_EXTENSION"):
            return True
    return False


def _dep_satisfied(node_id: str, dep_id: str, nodes: dict,
                   state: dict | None = None) -> bool:
    status = nodes.get(dep_id, {}).get("status")
    if status in TERMINAL:
        return True
    if (state is not None
            and state.get("research_profile") == "short_fast"
            and not state.get("o5_triggered")
            and dep_id == "O5"
            and status in ("PENDING", "READY")):
        return True
    return (dep_id == "O4" and node_id == "O1b"
            and status == "WAITING_GAP_CLOSURE")


def _refresh(state: dict) -> None:
    nodes = state["nodes"]
    changed = True
    while changed:
        changed = False
        for node_id, node in nodes.items():
            if node_id == "O6":
                continue
            if node.get("status") != "PENDING":
                continue
            deps = node.get("depends_on") or []
            if all(_dep_satisfied(node_id, d, nodes, state) for d in deps):
                node["status"] = "READY"
                changed = True
    o5 = nodes.get("O5")
    if (state.get("research_profile") == "short_fast"
            and isinstance(o5, dict)):
        o3_done = nodes.get("O3", {}).get("status") in TERMINAL
        if state.get("o5_triggered"):
            if o5.get("status") in ("PENDING", "NOT_TRIGGERED", "SKIPPED") and o3_done:
                o5["status"] = "READY"
        elif o3_done and o5.get("status") in ("PENDING", "READY"):
            o5["status"] = "NOT_TRIGGERED"
    if "O6" in nodes:
        o6 = nodes["O6"]
        if state.get("triggered") is True and o6.get("status") in (
                "NOT_TRIGGERED", "SKIPPED"):
            o6["status"] = "PENDING"
        if o6.get("status") == "PENDING":
            deps_done = all(
                _dep_satisfied("O6", d, nodes, state)
                for d in o6.get("depends_on") or []
            )
            if deps_done:
                o6["status"] = (
                    "READY" if state.get("triggered") is True else "NOT_TRIGGERED"
                )
    blocked_budget = _budget_blocked(state)
    state["budget_blocked"] = blocked_budget
    if blocked_budget:
        state["status"] = "BLOCKED"
    elif "O8" in nodes and nodes["O8"].get("status") == "DONE":
        if not _required_missing(state):
            state["status"] = "COMPLETE"
        else:
            state["status"] = "IN_PROGRESS"
    elif any(n.get("status") == "BLOCKED" for n in nodes.values()):
        state["status"] = "BLOCKED"
    else:
        state["status"] = "IN_PROGRESS"
    state["next_actions"] = sorted(
        nid for nid, n in nodes.items() if n.get("status") == "READY"
    )
    state["required_missing"] = _required_missing(state)


def _budget_snapshot(state: dict, budget_file: Path | None) -> dict | None:
    if budget_file is None:
        return None
    snap = BudgetLedger(budget_file).readback()
    cats = {}
    for key, val in (snap.get("categories") or {}).items():
        cats[key] = {
            "limit": val.get("limit"),
            "used": val.get("used"),
            "unit": val.get("unit"),
            "state": val.get("state"),
            "soft_limit": val.get("soft_limit"),
            "hard_limit": val.get("hard_limit"),
        }
    return {
        "kind": "BudgetLedgerSnapshot",
        "budget_mode": snap.get("budget_mode"),
        "categories": cats,
        "paid_effects_allowed": snap.get("paid_effects_allowed"),
    }


def cmd_jit_init(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs jit-init", add_help=False)
    p.add_argument("--brief-file", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--budget-file", type=Path)
    p.add_argument("--budget-limits-json")
    ns = p.parse_args(args)
    brief = _read_checked_json(ns.brief_file, "brief")
    if brief.get("kind") != "ResearchBrief":
        raise CliError("BRIEF_INVALID", "jit-init 需要 ResearchBrief", 2)
    contract = brief.get("outcome_contract")
    if not isinstance(contract, dict):
        raise CliError("OUTCOME_CONTRACT_MISSING", "brief 缺 outcome_contract", 2)
    out = ns.out
    state_path = out / "jit-state.json"
    if state_path.exists():
        raise CliError("STATE_EXISTS", f"run 已存在：{state_path}", 2)
    out.mkdir(parents=True, exist_ok=True)
    if ns.budget_file:
        if ns.budget_limits_json:
            try:
                limits = json.loads(ns.budget_limits_json)
            except Exception as exc:  # noqa: BLE001
                raise CliError("BUDGET_INVALID", f"budget-limits-json 無效：{exc}", 2) from exc
            BudgetLedger(ns.budget_file).configure(limits)
        else:
            BudgetLedger(ns.budget_file).ensure()
    nodes = {}
    for spec in _node_specs():
        nodes[spec["id"]] = {
            **spec,
            "status": "READY" if spec["id"] == "O0" else "PENDING",
            "attempts": 0,
            "evidence_refs": [],
            "note": "",
        }
    state = {
        "schema_version": 1,
        "kind": "OutcomeJitDag",
        "created_at": utc_now(),
        "status": "IN_PROGRESS",
        "brief_sha256": sha256_bytes(ns.brief_file.read_bytes()),
        "brief_kind": brief.get("kind"),
        "research_mode": brief.get("research_mode"),
        "outcome_contract": contract,
        "research_profile": contract.get("research_profile") or "standard",
        "o5_triggered": (
            False if contract.get("research_profile") == "short_fast" else True),
        "max_gap_rounds": int(
            (contract.get("exec_plan") or {}).get("max_gap_rounds", 2)),
        "requested_dimensions": contract.get("requested_dimensions") or [],
        "canonical_report": contract.get("canonical_report") or "research-report.md",
        "lazy_artifacts": contract.get("lazy_artifacts") or [],
        "artifact_policy": contract.get("artifact_policy"),
        "budget_profile": contract.get("budget_profile") or {},
        "budget_file_ref": (
            ns.budget_file.name if ns.budget_file is not None else None
        ),
        "nodes": nodes,
        "triggered": False,
        "gaps": [],
        "gap_rounds": 0,
        "artifacts": [],
        "events": [],
        "updated_at": utc_now(),
    }
    state["budget_snapshot"] = _budget_snapshot(state, ns.budget_file)
    _refresh(state)
    _stamp_integrity(state)
    write_json_atomic(state_path, state)
    return {
        "ok": True,
        "state_ref": "jit-state.json",
        "state_sha256": sha256_bytes(state_path.read_bytes()),
        "status": state["status"],
        "next_actions": state["next_actions"],
        "canonical_report": state["canonical_report"],
        "requested_dimensions": state["requested_dimensions"],
        "dag_nodes": sorted(state["nodes"]),
    }


def cmd_jit_status(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs jit-status", add_help=False)
    p.add_argument("--state-file", type=Path, required=True)
    ns = p.parse_args(args)
    state = _read_checked_json(ns.state_file, "jit state")
    if state.get("kind") != "OutcomeJitDag":
        raise CliError("STATE_INVALID", "jit state kind 不符", 2)
    _refresh(state)
    return {
        "ok": True,
        "kind": state.get("kind"),
        "status": state.get("status"),
        "state_sha256": sha256_bytes(ns.state_file.read_bytes()),
        "canonical_report": state.get("canonical_report"),
        "requested_dimensions": state.get("requested_dimensions"),
        "next_actions": state.get("next_actions"),
        "required_missing": state.get("required_missing"),
        "triggered": bool(state.get("triggered")),
        "gaps": state.get("gaps") or [],
        "gap_rounds": state.get("gap_rounds", 0),
        "nodes": [
            {
                "id": nid,
                "status": n.get("status"),
                "depends_on": n.get("depends_on") or [],
                "purpose": n.get("purpose"),
                "optional": bool(n.get("optional")),
            }
            for nid, n in state["nodes"].items()
        ],
        "budget_profile": state.get("budget_profile"),
        "budget_snapshot": state.get("budget_snapshot"),
        "artifact_count": len(state.get("artifacts") or []),
    }


def cmd_jit_advance(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs jit-advance", add_help=False)
    p.add_argument("--state-file", type=Path, required=True)
    p.add_argument("--node", required=True)
    p.add_argument("--status", required=True, choices=[
        "READY", "DONE", "SKIPPED", "BLOCKED", "NOT_TRIGGERED"])
    p.add_argument("--evidence-ref", action="append", default=[])
    p.add_argument("--gap", action="append", default=[])
    p.add_argument("--triggered", choices=["true", "false"])
    p.add_argument("--material-claims", choices=["true", "false"])
    p.add_argument("--note", default="")
    p.add_argument("--artifact", action="append", default=[])
    p.add_argument("--budget-file", type=Path)
    p.add_argument("--charge-category")
    p.add_argument("--charge-amount", type=float)
    p.add_argument("--charge-reason", default="")
    ns = p.parse_args(args)
    state = _read_checked_json(ns.state_file, "jit state")
    if state.get("kind") != "OutcomeJitDag":
        raise CliError("STATE_INVALID", "jit state kind 不符", 2)
    if state.get("integrity_sha256") != state_integrity_sha256(state):
        raise CliError(
            "JIT_STATE_TAMPERED",
            "jit-state integrity_sha256 不符；拒絕在未重算的竄改狀態上推進", 3)
    nodes = state["nodes"]
    if ns.node not in nodes:
        raise CliError("NODE_UNKNOWN", f"未知 DAG 節點：{ns.node}", 2)
    if ns.triggered is not None:
        requested_trigger = ns.triggered == "true"
        if state.get("triggered") is True and not requested_trigger:
            raise CliError(
                "TRIGGERED_CANNOT_BE_CLEARED",
                "trigger 一旦為 true 不得在同一或後續命令清為 false", 3)
        state["triggered"] = requested_trigger
        if nodes.get("O6", {}).get("status") == "NOT_TRIGGERED" and state["triggered"]:
            nodes["O6"]["status"] = "PENDING"
    if ns.material_claims is not None:
        requested_claims = ns.material_claims == "true"
        if state.get("o5_triggered") is True and not requested_claims:
            raise CliError(
                "MATERIAL_CLAIMS_TRIGGER_CANNOT_BE_CLEARED",
                "material_claims 一旦為 true 不得在同一或後續命令清為 false", 3)
        state["o5_triggered"] = requested_claims
    if ns.node == "O5" and ns.status == "DONE":
        state["o5_triggered"] = True
    node = nodes[ns.node]
    required_for_profile = _required_base(state)
    if ns.node in required_for_profile and ns.status in ("SKIPPED", "NOT_TRIGGERED"):
        raise CliError(
            "REQUIRED_NODE_CANNOT_SKIP",
            f"{ns.node} 是必要節點，不得 SKIPPED/NOT_TRIGGERED", 3)
    if ns.node == "O6":
        if state.get("triggered") is True and ns.status in ("SKIPPED", "NOT_TRIGGERED"):
            raise CliError(
                "TRIGGERED_CHALLENGE_CANNOT_SKIP",
                "O6 已 triggered，不得 SKIPPED/NOT_TRIGGERED", 3)
        if ns.status == "DONE" and state.get("triggered") is not True:
            raise CliError(
                "CHALLENGE_NOT_TRIGGERED",
                "O6 無 trigger 不得執行或標 DONE；請使用 NOT_TRIGGERED", 3)
    if ns.node == "O4" and ns.status == "DONE" and state.get("pending_gap_closure"):
        raise CliError(
            "GAP_CLOSURE_IN_PROGRESS",
            "O4 尚有未關閉 gap；先完成 O1b/O3b 再 recheck O4", 3)
    if ns.status in TERMINAL:
        missing = [
            d for d in (node.get("depends_on") or [])
            if not _dep_satisfied(ns.node, d, nodes, state)
        ]
        if missing:
            raise CliError(
                "DEPENDENCY_NOT_DONE",
                f"{ns.node} 尚有前置節點未完成：{','.join(missing)}", 3)
    applied_status = ns.status
    if ns.node == "O4" and ns.status == "DONE":
        gaps = [g.strip() for g in ns.gap if g.strip()]
        if gaps and int(state.get("gap_rounds", 0)) >= int(
                state.get("max_gap_rounds", 2)):
            raise CliError(
                "GAP_ROUNDS_EXHAUSTED",
                f"gap_rounds 已達上限 {state.get('max_gap_rounds', 2)}；保留缺口並停止", 3)
        state["gaps"] = gaps
        if gaps:
            for nid, spec in _gap_nodes().items():
                nodes.setdefault(nid, spec)
            nodes["O1b"]["status"] = "READY"
            nodes["O3b"]["status"] = "PENDING"
            nodes["O4"]["status"] = "WAITING_GAP_CLOSURE"
            nodes["O4"]["note"] = "gap_closure_required"
            state["pending_gap_closure"] = True
            state["gap_rounds"] = int(state.get("gap_rounds", 0)) + 1
            applied_status = "WAITING_GAP_CLOSURE"
        else:
            state["pending_gap_closure"] = False
    if ns.node == "O3b" and ns.status == "DONE":
        if "O4" in nodes:
            nodes["O4"]["status"] = "READY"
            nodes["O4"]["note"] = "recheck_after_gap_closure"
            state["pending_gap_closure"] = False
    node["status"] = applied_status
    if ns.status == "DONE":
        node["attempts"] = int(node.get("attempts", 0)) + 1
    if ns.note:
        node["note"] = ns.note
    refs = list(node.get("evidence_refs") or [])
    refs.extend(ns.evidence_ref)
    node["evidence_refs"] = refs
    artifact_rows = list(state.get("artifacts") or [])
    base_dir = ns.state_file.parent.resolve()
    for raw_ref in ns.artifact:
        rel = _safe_relative_ref(raw_ref)
        raw_target = ns.state_file.parent / rel
        if has_reparse_in_existing_path(raw_target):
            raise CliError("ARTIFACT_REPARSE_UNSAFE", f"artifact 路徑含 reparse：{rel}", 3)
        target = raw_target.resolve()
        try:
            target.relative_to(base_dir)
        except ValueError as exc:
            raise CliError("UNSAFE_ARTIFACT_PATH", f"artifact 越界：{rel}", 3) from exc
        if not target.is_file():
            raise CliError("ARTIFACT_MISSING", f"artifact 不存在：{rel}", 3)
        artifact_rows.append({
            "path": rel,
            "sha256": sha256_bytes(target.read_bytes()),
            "bytes": target.stat().st_size,
            "node": ns.node,
            "at": utc_now(),
        })
    state["artifacts"] = artifact_rows
    effective_budget = ns.budget_file
    if effective_budget is None and state.get("budget_file_ref"):
        candidate = ns.state_file.parent / str(state["budget_file_ref"])
        if not candidate.is_file():
            raise CliError(
                "BUDGET_FILE_REQUIRED",
                "state 已配置 budget；請提供 --budget-file 或把 ledger 放在 run dir", 3)
        effective_budget = candidate
    charge_requested = any([
        ns.charge_category, ns.charge_amount is not None,
    ])
    if charge_requested or effective_budget is not None:
        if charge_requested and not (
                effective_budget and ns.charge_category and ns.charge_amount is not None):
            raise CliError(
                "BAD_ARGUMENTS",
                "budget 計費需同時提供 --budget-file --charge-category --charge-amount", 2)
        ledger = BudgetLedger(effective_budget)
        if charge_requested:
            ledger.charge(
                ns.charge_category, ns.charge_amount, ns.charge_reason)
        snap = ledger.readback()
        blocked = [
            k for k, v in (snap.get("categories") or {}).items()
            if v.get("state") in (
                "EXHAUSTED", "PAUSED_SOFT_LIMIT_REQUEST_EXTENSION")
        ]
        if blocked:
            raise CliError(
                "BUDGET_BLOCKED",
                f"budget categories 已停止推進：{','.join(sorted(blocked))}", 3,
                {"budget_snapshot": _budget_snapshot(state, effective_budget)})
        if (ns.node == "O8" and ns.status == "DONE"
                and not any((v.get("used") or 0) > 0
                            for v in (snap.get("categories") or {}).values())):
            raise CliError(
                "BUDGET_USAGE_NOT_RECORDED",
                "已配置 budget ledger 但無任何用量記錄，拒絕 COMPLETE", 3)
        state["budget_file_ref"] = effective_budget.name
        state["budget_snapshot"] = _budget_snapshot(state, effective_budget)
    events = list(state.get("events") or [])
    events.append({
        "at": utc_now(), "node": ns.node, "status": ns.status,
        "note": ns.note, "evidence_refs": ns.evidence_ref,
        "gaps": list(ns.gap), "triggered": state.get("triggered"),
    })
    state["events"] = events[-200:]
    state["updated_at"] = utc_now()
    _refresh(state)
    _stamp_integrity(state)
    write_json_atomic(ns.state_file, state)
    return {
        "ok": True,
        "node": ns.node,
        "status": state["status"],
        "node_status": node["status"],
        "next_actions": state["next_actions"],
        "state_sha256": sha256_bytes(ns.state_file.read_bytes()),
    }


def cmd_jit_advance_batch(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs jit-advance-batch", add_help=False)
    p.add_argument("--state-file", type=Path, required=True)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--updates-json")
    src.add_argument("--updates-file", type=Path)
    ns = p.parse_args(args)
    state_path = ns.state_file
    raw = state_path.read_bytes()
    if ns.updates_file is not None:
        updates_raw = ns.updates_file.read_text(encoding="utf-8-sig")
    else:
        updates_raw = ns.updates_json
    try:
        updates = json.loads(updates_raw)
    except Exception as exc:  # noqa: BLE001
        raise CliError("BATCH_INVALID", f"updates JSON 無效：{exc}", 2) from exc
    if (not isinstance(updates, list) or not updates
            or any(not isinstance(item, dict) or not item.get("node")
                   or not item.get("status") for item in updates)):
        raise CliError("BATCH_INVALID", "updates 必須是非空陣列，每項含 node/status", 2)
    base_obj = _read_checked_json(state_path, "jit state")
    if base_obj.get("kind") != "OutcomeJitDag":
        raise CliError("STATE_INVALID", "jit state kind 不符", 2)
    tmp_path: Path | None = None
    try:
        fd, tmp_name = tempfile.mkstemp(
            prefix=".jit-batch-", suffix=".json", dir=str(state_path.parent))
        os.close(fd)
        tmp_path = Path(tmp_name)
        tmp_path.write_bytes(raw)
        for item in updates:
            cmd_args = [
                "--state-file", str(tmp_path),
                "--node", str(item["node"]),
                "--status", str(item["status"]),
            ]
            if item.get("note"):
                cmd_args.extend(["--note", str(item["note"])])
            for ref in item.get("evidence_refs") or []:
                cmd_args.extend(["--evidence-ref", str(ref)])
            gaps = list(item.get("gaps") or [])
            if item.get("gap"):
                gaps.append(item["gap"])
            for gap in gaps:
                cmd_args.extend(["--gap", str(gap)])
            if "triggered" in item:
                cmd_args.extend([
                    "--triggered",
                    "true" if item.get("triggered") is True else "false",
                ])
            if "material_claims" in item:
                cmd_args.extend([
                    "--material-claims",
                    "true" if item.get("material_claims") is True else "false",
                ])
            for artifact in item.get("artifacts") or []:
                cmd_args.extend(["--artifact", str(artifact)])
            cmd_jit_advance(cmd_args, {})
        final_state = _read_checked_json(tmp_path, "jit batch state")
        write_json_atomic(state_path, final_state)
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
    final_state_sha = sha256_bytes(state_path.read_bytes())
    return {
        "ok": True,
        "kind": "OutcomeJitBatchReceipt",
        "applied_count": len(updates),
        "status": final_state.get("status"),
        "next_actions": final_state.get("next_actions") or [],
        "required_missing": final_state.get("required_missing") or [],
        "state_sha256": final_state_sha,
    }


def register(api) -> None:
    api.command("jit-init", cmd_jit_init,
                "由 OutcomeContract 建立可執行 O0-O8 動態研究 DAG")
    api.command("jit-status", cmd_jit_status,
                "讀回 Outcome-JIT DAG 狀態、缺口與下一步")
    api.command("jit-advance", cmd_jit_advance,
                "推進 O0-O8 節點；缺口時動態加入 O1b/O3b，無 trigger 跳過 O6")
    api.command("jit-advance-batch", cmd_jit_advance_batch,
                "以原子批次 JSON 推進多個 JIT 節點；任一更新失敗不變更 state")
