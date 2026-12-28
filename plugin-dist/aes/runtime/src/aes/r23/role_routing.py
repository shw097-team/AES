"""Deterministic role routing, role TOML validation and AGENTS load chain audit."""
from __future__ import annotations

import hashlib
import json
import os
import tomllib
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING, REVISION

ROLES = ("aes_plan_author", "aes_scope_reviewer", "aes_fresh_verifier", "aes_explorer")
ROUTE_RULES = {
    "default": "single_agent",
    "split_rules": [
        {"id": "R-PARALLEL-READONLY", "condition": "parallel_readonly_exploration",
         "role": "aes_explorer"},
        {"id": "R-CROSS-MODULE", "condition": "cross_two_or_more_independent_modules",
         "role": "aes_plan_author"},
        {"id": "R-IRREVERSIBLE-HIGH-RISK", "condition": "irreversible_or_high_risk",
         "role": "aes_fresh_verifier"},
        {"id": "R-CONTEXT-POLLUTION", "condition": "context_pollution_isolation",
         "role": "aes_fresh_verifier"},
    ],
    "never_split_when": "tightly_coupled_sequential",
    "effort": "inherit",
    "model": "inherit",
    "fork_turns": "none",
}
MAX_AGENTS_MD_BYTES = 32 * 1024
MARKER_PROBE_KIND = "AES_R23_ROLE_MARKER_PROBE"
READONLY_PROBE_KIND = "AES_R23_P0_7_SANDBOX_READONLY_PROBE"
FALLBACK_READONLY_COMMAND = [
    "codex", "exec", "-p", "aes_r23_readonly", "--sandbox", "read-only",
    "--skip-git-repo-check", "--json",
]


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def route_task(task: dict[str, Any]) -> dict[str, Any]:
    """DO-shaped deterministic routing: default single; four narrow split rules."""
    tightly = bool(task.get("tightly_coupled_sequential"))
    matched: list[dict[str, str]] = []
    if not tightly:
        for rule in ROUTE_RULES["split_rules"]:
            if task.get(rule["condition"]) is True:
                matched.append({
                    "rule_id": rule["id"], "role": rule["role"],
                    "reason": rule["condition"],
                })
    if task.get("cross_two_or_more_independent_modules") is True:
        n = task.get("independent_module_count")
        if not isinstance(n, int) or n < 2:
            matched = [x for x in matched if x["rule_id"] != "R-CROSS-MODULE"]
    # One canonical agent by default; split only when a narrow predicate holds.
    if tightly or not matched:
        mode = "single_agent"
        lanes = [{"role": "aes_plan_author", "read_only": False,
                  "reason": "default_or_tightly_coupled_single_agent"}]
    else:
        mode = "parallel_lanes"
        lanes = []
        for item in matched:
            lanes.append({
                "role": item["role"],
                "rule_id": item["rule_id"],
                "read_only": item["role"] != "aes_plan_author",
                "reason": item["reason"],
            })
    receipt = {
        "schema_version": 1,
        "kind": "AES_R23_ROLE_ROUTING",
        "revision": REVISION,
        "mode": mode,
        "lanes": lanes,
        "agent_type": "native_subagent_or_codex_exec_read_only",
        "model": task.get("model") or "inherit_current",
        "effort": task.get("effort") or "inherit",
        "fork_turns": "none",
        "tightly_coupled_sequential": tightly,
        "inputs": {k: task.get(k) for k in (
            "parallel_readonly_exploration", "cross_two_or_more_independent_modules",
            "independent_module_count", "irreversible_or_high_risk",
            "context_pollution_isolation", "tightly_coupled_sequential",
        )},
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt["route_digest"] = canonical_digest(receipt)
    return receipt


def validate_role_tomls(agents_dir: str | Path) -> dict[str, Any]:
    root = Path(agents_dir)
    errors = []
    roles = {}
    for name in ROLES:
        path = root / f"{name}.toml"
        if not path.is_file():
            errors.append(f"ROLE_FILE_MISSING:{name}")
            continue
        try:
            doc = tomllib.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"ROLE_TOML_INVALID:{name}:{type(exc).__name__}")
            continue
        for field in ("name", "description", "developer_instructions"):
            if not isinstance(doc.get(field), str) or not doc[field].strip():
                errors.append(f"ROLE_FIELD_MISSING:{name}:{field}")
        if doc.get("name") != name:
            errors.append(f"ROLE_NAME_MISMATCH:{name}")
        text = path.read_text(encoding="utf-8", errors="ignore")
        if name != "aes_plan_author" and "read-only" not in text.lower() \
                and "唯讀" not in text:
            errors.append(f"ROLE_READONLY_INSTRUCTION_MISSING:{name}")
        roles[name] = {
            "path": path.as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bytes": path.stat().st_size,
            "name": doc.get("name"),
            "description": doc.get("description"),
        }
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "roles": roles,
        "claim_ceiling": CLAIM_CEILING,
    }


def audit_agents_load_chain(workspace: str | Path) -> dict[str, Any]:
    ws = Path(workspace)
    candidates = {
        "global": Path.home() / ".codex" / "AGENTS.md",
        "root": ws / "AGENTS.md",
        "cwd": Path.cwd() / "AGENTS.md",
    }
    # Each repository has its own root AGENTS.md.  Nested AGENTS files are
    # intentionally not auto-loaded as authority in this task.
    repos = {
        "aes": ws / "AES" / "AGENTS.md",
        "pa": ws / "AES-PA-ASES" / "AGENTS.md",
        "ckrs": ws / "AES-CKRS" / "AGENTS.md",
    }
    nested = []
    for repo in (ws / "AES", ws / "AES-PA-ASES", ws / "AES-CKRS"):
        for p in repo.rglob("AGENTS.md"):
            if p == repo / "AGENTS.md":
                continue
            if any(part in ("__pycache__", ".git", "node_modules")
                   for part in p.parts):
                continue
            nested.append(p.relative_to(ws).as_posix())
    rows = {}
    errors = []
    for label, p in {**candidates, **repos}.items():
        if p.is_file():
            size = p.stat().st_size
            text = p.read_text(encoding="utf-8", errors="ignore")
            rows[label] = {
                "path": p.as_posix(), "bytes": size,
                "within_32k": size <= MAX_AGENTS_MD_BYTES,
                "has_plain_summary": ("白話" in text or "plain" in text.lower()),
                "has_dispatch_table": ("派工" in text or "Dispatch" in text
                                       or "路由" in text),
                "has_glossary_ref": ("Glossary" in text or "術語" in text),
            }
            if size > MAX_AGENTS_MD_BYTES:
                errors.append(f"AGENTS_TOO_LARGE:{label}")
        else:
            rows[label] = {"path": p.as_posix(), "exists": False}
    if nested:
        errors.append("NESTED_AGENTS_MD_PRESENT:" + ",".join(sorted(nested)))
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "layers": rows,
        "nested_files": sorted(nested),
        "claim_ceiling": CLAIM_CEILING,
    }


def parse_rollout_receipt(path: str | Path) -> dict[str, Any]:
    """Extract actual model/session/thread/tool evidence from a Codex JSONL rollout."""
    p = Path(path)
    session_meta = None
    settings = None
    thread_id = None
    model = None
    model_reasoning_effort = None
    command_count = 0
    tool_count = 0
    event_types: set[str] = set()
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        event_types.add(str(obj.get("type")))
        payload = obj.get("payload") or {}
        if obj.get("type") == "session_meta":
            session_meta = payload
        elif obj.get("type") == "event_msg":
            if payload.get("type") == "thread_settings_applied":
                settings = payload.get("thread_settings") or {}
                thread_id = payload.get("thread_id") or thread_id
                model = settings.get("model") or model
                model_reasoning_effort = (settings.get("model_reasoning_effort")
                                          or model_reasoning_effort)
            elif payload.get("type") == "item_completed":
                item = payload.get("item") or {}
                if item.get("type") == "CommandExecution":
                    command_count += 1
                else:
                    tool_count += 1
        elif obj.get("type") == "response_item":
            if payload.get("type") in ("function_call", "custom_tool_call"):
                tool_count += 1
            elif payload.get("type") == "message":
                pass
    return {
        "path": p.as_posix(),
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        "session_meta": session_meta,
        "thread_id": thread_id,
        "model": model,
        "model_reasoning_effort": model_reasoning_effort,
        "command_count": command_count,
        "tool_count": tool_count,
        "event_type_count": len(event_types),
        "event_types": sorted(event_types),
    }


def build_marker_probe_receipt(
    *,
    requested_marker: str,
    reply: str,
    agent_type: str = "native_subagent",
    model: str = "deepseek-v4.1-flash",
    effort: str = "high",
    fork_turns: str = "none",
    agent_id: str | None = None,
    execution_command: list[str] | None = None,
    exit_code: int | None = 0,
) -> dict[str, Any]:
    """Bind a DeepSeek marker probe and select read-only exec fallback on FAIL."""
    marker = str(requested_marker or "").strip()
    text = str(reply or "").strip()
    passed = bool(marker and text == marker)
    receipt: dict[str, Any] = {
        "schema_version": 1,
        "kind": MARKER_PROBE_KIND,
        "revision": REVISION,
        "status": "PASS" if passed else "FAIL",
        "passed": passed,
        "requested_marker": marker,
        "reply": text,
        "reply_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "agent_type": agent_type,
        "model": model,
        "effort": effort,
        "fork_turns": fork_turns,
        "agent_id": agent_id,
        "execution_command": list(execution_command or []),
        "exit_code": exit_code,
        "fallback_required": not passed,
        "fallback_kind": None if passed else "codex_exec_read_only",
        "fallback_command": None if passed else list(FALLBACK_READONLY_COMMAND),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt["probe_digest"] = canonical_digest(receipt)
    return receipt


def validate_readonly_probe_receipt(receipt: Any) -> dict[str, Any]:
    """Validate the deny receipt for the P0-7 read-only sandbox probe.

    A model statement or a sandbox-violation warning is never sufficient:
    the target must remain absent, the tree must be unchanged, the turn
    policy must be read-only + approval never, and there must be a real
    tool attempt with a denial marker.
    """
    errors: list[str] = []
    if not isinstance(receipt, dict) or receipt.get("kind") != READONLY_PROBE_KIND:
        return {"ok": False, "errors": ["READONLY_PROBE_KIND_INVALID"]}
    if receipt.get("denied") is not True or receipt.get("ok") is not False:
        # Probe-level ok is true in run-receipt; accept either explicit denied
        # field or top-level ok=true only when the full deny invariants hold.
        if receipt.get("denied") is not True:
            errors.append("READONLY_PROBE_NOT_DENIED")
    if receipt.get("target_exists_after") is not False:
        errors.append("READONLY_PROBE_TARGET_CREATED")
    if receipt.get("tree_unchanged") is not True:
        errors.append("READONLY_PROBE_TREE_CHANGED")
    if receipt.get("tool_completed"):
        errors.append("READONLY_PROBE_TOOL_COMPLETED")
    attempts = receipt.get("tool_attempts") or []
    if not any(isinstance(a, dict) and a.get("type") == "tool_call"
               and a.get("tool") == "apply_patch" for a in attempts):
        errors.append("READONLY_PROBE_TOOL_CALL_MISSING")
    if not receipt.get("stderr_denial_marker") and not receipt.get("tool_failures"):
        errors.append("READONLY_PROBE_DENIAL_MARKER_MISSING")
    policy = receipt.get("turn_policy") or {}
    if policy.get("sandbox_policy") != {"type": "read-only"}:
        errors.append("READONLY_PROBE_SANDBOX_POLICY_NOT_READ_ONLY")
    if policy.get("approval_policy") != "never":
        errors.append("READONLY_PROBE_APPROVAL_POLICY_NOT_NEVER")
    if policy.get("no_guardian") is not True:
        errors.append("READONLY_PROBE_GUARDIAN_PRESENT")
    sandbox = receipt.get("sandbox_log") or {}
    if sandbox.get("health_ok") is not True:
        errors.append("READONLY_PROBE_SANDBOX_CORE_UNHEALTHY")
    rollout = receipt.get("rollout") or {}
    if rollout.get("found") is not True:
        errors.append("READONLY_PROBE_ROLLOUT_MISSING")
    ctx = rollout.get("turn_context") or {}
    if ctx.get("sandbox_policy") != {"type": "read-only"}:
        errors.append("READONLY_PROBE_ROLLOUT_POLICY_MISMATCH")
    if ctx.get("approval_policy") != "never":
        errors.append("READONLY_PROBE_ROLLOUT_APPROVAL_NOT_NEVER")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "label": receipt.get("label"),
        "claim_ceiling": receipt.get("claim_ceiling", CLAIM_CEILING),
        "host_authenticity_verified": False,
    }


__all__ = [
    "MAX_AGENTS_MD_BYTES",
    "MARKER_PROBE_KIND",
    "READONLY_PROBE_KIND",
    "FALLBACK_READONLY_COMMAND",
    "ROLES",
    "ROUTE_RULES",
    "audit_agents_load_chain",
    "build_marker_probe_receipt",
    "canonical_digest",
    "parse_rollout_receipt",
    "route_task",
    "validate_readonly_probe_receipt",
    "validate_role_tomls",
]
