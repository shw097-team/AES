"""Treatment-delivery gate for CKRS paired evaluation rollouts."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

RETRIEVAL_RE = re.compile(r"\b(?:search(?:-batch)?|engineering-research)\b", re.IGNORECASE)
ARM_MARKERS = (
    "ckrs", ".ckrs", "ckrs.py", "plugin-dist", "ckrs-local",
    "research-bootstrap", "host-receipt-verify", "research-closeout",
    "search-batch", "engineering-research", "[ckrs]", "[native]",
    "skills/research", "skills/knowledge-search",
    "skills/technical-investigation",
)


def _phase_matches(command: str, phase: str) -> bool:
    return re.search(
        r"--phase(?:\s+|=)" + re.escape(phase) + r"\b",
        command, re.IGNORECASE) is not None


def _events(data: dict) -> list[dict]:
    events = data.get("events")
    if not isinstance(events, list):
        raise ValueError("events must be a list")
    return [item for item in events if isinstance(item, dict)]


def _command(ev: dict) -> str:
    return str(ev.get("command") or "")


def _name(ev: dict) -> str:
    return str(ev.get("name") or "").casefold()


def _is_tool(ev: dict) -> bool:
    return ev.get("type") == "tool"


def _indices(events: list[dict], predicate) -> list[int]:
    return [i for i, ev in enumerate(events) if _is_tool(ev) and predicate(ev, i)]


def check_case(data: dict) -> dict:
    arm = data.get("arm")
    if arm not in ("ckrs", "native"):
        return {"ok": False, "kind": "TreatmentGate",
                "status": "INVALID_TREATMENT",
                "error_code": "INVALID_TREATMENT",
                "reasons": ["ARM_INVALID"]}
    events = _events(data)
    ckrs_activity = []
    for i, ev in enumerate(events):
        text = " ".join([
            _command(ev), str(ev.get("name") or ""),
            str(ev.get("raw") or ""), str(ev.get("path") or ""),
        ]).casefold()
        if any(marker in text for marker in ARM_MARKERS):
            ckrs_activity.append(i)
    if arm == "native":
        ok = not ckrs_activity
        return {
            "schema_version": 1, "kind": "TreatmentGate", "arm": arm,
            "ok": ok,
            "status": "VALID_TREATMENT" if ok else "INVALID_TREATMENT",
            "error_code": None if ok else "INVALID_TREATMENT",
            "reasons": [] if ok else ["NATIVE_ARM_CKRS_ACTIVITY"],
            "ckrs_activity_indices": ckrs_activity,
        }

    retrieval = _indices(events, lambda ev, _i: bool(RETRIEVAL_RE.search(_command(ev))))
    bootstrap = _indices(events, lambda ev, _i: "research-bootstrap" in _command(ev).casefold())
    activation = _indices(events, lambda ev, _i: (
        "host-receipt-verify" in _command(ev).casefold()
        and _phase_matches(_command(ev), "activation")))
    completion = _indices(events, lambda ev, _i: (
        "host-receipt-verify" in _command(ev).casefold()
        and _phase_matches(_command(ev), "completion")))
    closeout = _indices(events, lambda ev, _i: "research-closeout" in _command(ev).casefold())
    goal = _indices(events, lambda ev, _i: "goal" in _name(ev))
    plan = _indices(events, lambda ev, _i: "plan" in _name(ev))
    spawn = _indices(events, lambda ev, _i: "spawn" in _name(ev) and "agent" in _name(ev))
    wait = _indices(events, lambda ev, _i: "wait" in _name(ev) and "agent" in _name(ev))
    close = _indices(events, lambda ev, _i: "close" in _name(ev) and "agent" in _name(ev))

    def agents(indices: list[int]) -> set[str]:
        return {
            str(events[i].get("agent_id"))
            for i in indices if events[i].get("agent_id")
        }

    reasons: list[str] = []
    warnings: list[str] = []
    if not retrieval:
        reasons.append("NO_RESEARCH_RETRIEVAL")
    first_retrieval = min(retrieval) if retrieval else None
    if not bootstrap:
        reasons.append("MISSING_RESEARCH_BOOTSTRAP")
    if not activation:
        reasons.append("MISSING_ACTIVATION_VERIFY")
    if not completion:
        reasons.append("MISSING_COMPLETION_VERIFY")
    if not closeout:
        reasons.append("MISSING_RESEARCH_CLOSEOUT")
    if not goal:
        reasons.append("MISSING_NATIVE_GOAL_TOOL")
    if not plan:
        warnings.append("PORTABLE_EXECPLAN_FALLBACK")
    spawn_agents = agents(spawn)
    wait_agents = agents(wait)
    close_agents = agents(close)
    completed_agents = spawn_agents & wait_agents & close_agents
    if len(spawn_agents) < 2:
        reasons.append("LESS_THAN_TWO_SPAWNED_LANES")
    if len(completed_agents) < 2:
        reasons.append("LESS_THAN_TWO_COMPLETED_LANES")
    unknown_completed = (wait_agents | close_agents) - spawn_agents
    if unknown_completed:
        reasons.append("WAIT_OR_CLOSE_FOR_UNSPAWNED_AGENT")
    for agent_id in sorted(completed_agents):
        s_idx = [i for i in spawn if events[i].get("agent_id") == agent_id]
        w_idx = [i for i in wait if events[i].get("agent_id") == agent_id]
        c_idx = [i for i in close if events[i].get("agent_id") == agent_id]
        if not (s_idx and w_idx and c_idx
                and min(s_idx) < min(w_idx) and min(w_idx) < min(c_idx)):
            reasons.append(f"AGENT_EVENT_ORDER_INVALID:{agent_id}")
    if first_retrieval is not None:
        if bootstrap and min(bootstrap) > first_retrieval:
            reasons.append("BOOTSTRAP_AFTER_FIRST_RETRIEVAL")
        if activation and min(activation) > first_retrieval:
            reasons.append("ACTIVATION_AFTER_FIRST_RETRIEVAL")
        if activation and goal and max(goal) > min(activation):
            reasons.append("GOAL_AFTER_ACTIVATION")
        if activation and plan and max(plan) > min(activation):
            reasons.append("PLAN_AFTER_ACTIVATION")
        if activation and spawn and len({
                str(events[i].get("agent_id")) for i in spawn
                if i < min(activation) and events[i].get("agent_id")}) < 2:
            reasons.append("LESS_THAN_TWO_SPAWNED_LANES_BEFORE_ACTIVATION")
    if activation and bootstrap and max(bootstrap) > min(activation):
        reasons.append("BOOTSTRAP_AFTER_ACTIVATION")
    if completion and activation and min(completion) < min(activation):
        reasons.append("COMPLETION_BEFORE_ACTIVATION")
    if closeout and completion and min(closeout) < min(completion):
        reasons.append("CLOSEOUT_BEFORE_COMPLETION")
    if closeout and first_retrieval is not None and min(closeout) < first_retrieval:
        reasons.append("CLOSEOUT_BEFORE_RETRIEVAL")
    ok = not reasons
    return {
        "schema_version": 1, "kind": "TreatmentGate", "arm": arm,
        "ok": ok,
        "status": "VALID_TREATMENT" if ok else "INVALID_TREATMENT",
        "error_code": None if ok else "INVALID_TREATMENT",
        "reasons": sorted(set(reasons)),
        "warnings": sorted(set(warnings)),
        "checks": {
            "bootstrap_index": min(bootstrap) if bootstrap else None,
            "activation_index": min(activation) if activation else None,
            "first_retrieval_index": first_retrieval,
            "completion_index": min(completion) if completion else None,
            "closeout_index": min(closeout) if closeout else None,
            "goal_index": min(goal) if goal else None,
            "plan_index": min(plan) if plan else None,
            "spawned_agents": sorted(spawn_agents),
            "completed_agents": sorted(completed_agents),
        },
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="treatment_gate.py")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check")
    c.add_argument("--input", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    ns = p.parse_args(argv)
    try:
        data = json.loads(ns.input.read_text(encoding="utf-8-sig"))
        result = check_case(data)
    except Exception as exc:  # noqa: BLE001
        result = {"ok": False, "kind": "TreatmentGate",
                  "status": "INVALID_TREATMENT",
                  "error_code": "INVALID_TREATMENT",
                  "reasons": [f"INPUT_INVALID:{type(exc).__name__}"]}
    ns.out.parent.mkdir(parents=True, exist_ok=True)
    ns.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8", newline="\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
