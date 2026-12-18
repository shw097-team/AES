"""Minimal executable Outcome-Driven JIT research DAG (O0-O8)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .core import (
    BudgetLedger, CliError, read_file_checked, read_json, sha256_bytes,
    utc_now, write_json_atomic,
)


TERMINAL = {"DONE", "SKIPPED", "NOT_TRIGGERED"}
VALID_STATUS = {"READY", "DONE", "SKIPPED", "BLOCKED", "NOT_TRIGGERED", "PENDING"}


class JsonParser(argparse.ArgumentParser):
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
    if (not text or p.is_absolute() or ":" in text
            or ".." in p.parts):
        raise CliError("UNSAFE_ARTIFACT_PATH", f"artifact ref 必須是安全相對路徑：{value!r}", 3)
    return p.as_posix()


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
            if all(nodes.get(d, {}).get("status") in TERMINAL for d in deps):
                node["status"] = "READY"
                changed = True
    if "O6" in nodes and nodes["O6"].get("status") == "PENDING":
        deps_done = all(
            nodes.get(d, {}).get("status") in TERMINAL
            for d in nodes["O6"].get("depends_on") or []
        )
        if deps_done:
            nodes["O6"]["status"] = (
                "READY" if state.get("triggered") is True else "NOT_TRIGGERED"
            )
    if "O8" in nodes and nodes["O8"].get("status") == "DONE":
        required = [
            n for n in nodes.values()
            if not n.get("optional") and n["id"] not in ("O1b", "O3b")
        ]
        if all(n.get("status") in TERMINAL for n in required):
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
    state["required_missing"] = sorted(
        nid for nid, n in nodes.items()
        if not n.get("optional") and n["id"] not in ("O1b", "O3b")
        and n.get("status") not in TERMINAL
    )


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
    if ns.budget_file and ns.budget_limits_json:
        try:
            limits = json.loads(ns.budget_limits_json)
        except Exception as exc:  # noqa: BLE001
            raise CliError("BUDGET_INVALID", f"budget-limits-json 無效：{exc}", 2) from exc
        BudgetLedger(ns.budget_file).configure(limits)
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
    nodes = state["nodes"]
    if ns.node not in nodes:
        raise CliError("NODE_UNKNOWN", f"未知 DAG 節點：{ns.node}", 2)
    node = nodes[ns.node]
    if ns.status in TERMINAL:
        missing = [
            d for d in (node.get("depends_on") or [])
            if nodes.get(d, {}).get("status") not in TERMINAL
        ]
        if missing:
            raise CliError(
                "DEPENDENCY_NOT_DONE",
                f"{ns.node} 尚有前置節點未完成：{','.join(missing)}", 3)
    if ns.node == "O6" and ns.status == "DONE" and state.get("triggered") is not True:
        raise CliError(
            "CHALLENGE_NOT_TRIGGERED",
            "O6 無 trigger 不得執行或標 DONE；請使用 NOT_TRIGGERED", 3)
    if ns.triggered is not None:
        state["triggered"] = ns.triggered == "true"
        if nodes.get("O6", {}).get("status") == "NOT_TRIGGERED" and state["triggered"]:
            nodes["O6"]["status"] = "PENDING"
    if ns.node == "O4" and ns.status == "DONE":
        gaps = [g.strip() for g in ns.gap if g.strip()]
        state["gaps"] = gaps
        if gaps:
            for nid, spec in _gap_nodes().items():
                nodes.setdefault(nid, spec)
            nodes["O1b"]["status"] = "READY"
            nodes["O3b"]["status"] = "PENDING"
            state["gap_rounds"] = int(state.get("gap_rounds", 0)) + 1
    if ns.node == "O3b" and ns.status == "DONE":
        if "O4" in nodes:
            nodes["O4"]["status"] = "READY"
            nodes["O4"]["note"] = "recheck_after_gap_closure"
    node["status"] = ns.status
    if ns.status == "DONE":
        node["attempts"] = int(node.get("attempts", 0)) + 1
    if ns.note:
        node["note"] = ns.note
    refs = list(node.get("evidence_refs") or [])
    refs.extend(ns.evidence_ref)
    node["evidence_refs"] = refs
    artifact_rows = list(state.get("artifacts") or [])
    for raw_ref in ns.artifact:
        rel = _safe_relative_ref(raw_ref)
        target = ns.state_file.parent / rel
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
    if any([ns.budget_file, ns.charge_category, ns.charge_amount is not None]):
        if not (ns.budget_file and ns.charge_category and ns.charge_amount is not None):
            raise CliError(
                "BAD_ARGUMENTS",
                "budget 計費需同時提供 --budget-file --charge-category --charge-amount", 2)
        BudgetLedger(ns.budget_file).charge(
            ns.charge_category, ns.charge_amount, ns.charge_reason)
        state["budget_file_ref"] = ns.budget_file.name
        state["budget_snapshot"] = _budget_snapshot(state, ns.budget_file)
    events = list(state.get("events") or [])
    events.append({
        "at": utc_now(), "node": ns.node, "status": ns.status,
        "note": ns.note, "evidence_refs": ns.evidence_ref,
        "gaps": list(ns.gap), "triggered": state.get("triggered"),
    })
    state["events"] = events[-200:]
    state["updated_at"] = utc_now()
    _refresh(state)
    write_json_atomic(ns.state_file, state)
    return {
        "ok": True,
        "node": ns.node,
        "status": state["status"],
        "node_status": node["status"],
        "next_actions": state["next_actions"],
        "state_sha256": sha256_bytes(ns.state_file.read_bytes()),
    }


def register(api) -> None:
    api.command("jit-init", cmd_jit_init,
                "由 OutcomeContract 建立可執行 O0-O8 動態研究 DAG")
    api.command("jit-status", cmd_jit_status,
                "讀回 Outcome-JIT DAG 狀態、缺口與下一步")
    api.command("jit-advance", cmd_jit_advance,
                "推進 O0-O8 節點；缺口時動態加入 O1b/O3b，無 trigger 跳過 O6")
