"""SBB: Search Before Build — per-tool admission state machine (REQ-AES-042).

Named != installed; installed != qualified; qualified != authorized to use.
Every transition is explicit, every tool is evaluated for one concrete need,
and this runtime never downloads or installs a tool as a side effect.
"""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

from .util import (PaAsesError, atomic_write_text, canonical_json, now_iso,
                   sha256_bytes, write_json)

STATES = ("Named", "Selected", "Qualified", "Active")
PHASES = ("DISCOVER", "ADMIT", "REASSESS")
REASSESS_OUTCOMES = ("ELIMINATED", "RETAINED")

SIDE_EFFECT_KEYS = {
    "auto_install", "auto_download", "download", "install",
    "post_install", "run_install", "fetch_latest",
}

REJECTED_LICENSE_STATUSES = {
    "", "unknown", "unverified", "missing", "none", "denied", "blocked",
    "prohibited", "incompatible", "rejected",
}


def new_ledger() -> dict:
    return {
        "schema_version": 1,
        "kind": "SBB_LEDGER",
        "tools": {},
        "events": [],
        "used_grants": {},
    }


def _check_side_effects(value, path: str = "") -> None:
    """Refuse any payload that asks the runtime to download or install."""
    if isinstance(value, dict):
        for key, item in value.items():
            key_l = str(key).strip().lower()
            if key_l in SIDE_EFFECT_KEYS and item:
                raise PaAsesError(
                    "SBB_INSTALL_FORBIDDEN",
                    f"不得自動安裝或下載（{path + '.' if path else ''}{key}）："
                    "side effect not performed",
                )
            _check_side_effects(item, f"{path}.{key}" if path else str(key))
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _check_side_effects(item, f"{path}[{index}]")


def ensure_no_install(payload) -> dict:
    """Validate that a payload carries no auto-install/download request."""
    _check_side_effects(payload)
    return {"ok": True, "performed": False, "side_effects": "not_performed"}


def install_not_performed(tool_id: str, action: str = "install") -> dict:
    """The only allowed answer to an autonomous install request."""
    return {
        "tool_id": tool_id,
        "action": action,
        "performed": False,
        "status": "not_performed",
        "reason": "SBB never downloads or installs tools automatically",
    }


def _validate_ledger(ledger: dict) -> None:
    if not isinstance(ledger, dict) or ledger.get("kind") != "SBB_LEDGER":
        raise PaAsesError("SBB_LEDGER_INVALID", "SBB ledger 格式不符")
    if not isinstance(ledger.get("tools"), dict):
        raise PaAsesError("SBB_LEDGER_INVALID", "SBB tools 必須是物件")
    if not isinstance(ledger.get("events"), list):
        raise PaAsesError("SBB_LEDGER_INVALID", "SBB events 必須是陣列")
    if not isinstance(ledger.get("used_grants"), dict):
        raise PaAsesError("SBB_LEDGER_INVALID", "SBB used_grants 必須是物件")


def _require_tool(ledger: dict, tool_id: str) -> dict:
    _validate_ledger(ledger)
    tool = ledger["tools"].get(tool_id)
    if tool is None:
        raise PaAsesError("SBB_TOOL_NOT_FOUND", f"未 Named 的工具：{tool_id}")
    return tool


def _record(ledger: dict, tool: dict, *, phase: str, action: str,
            detail=None) -> None:
    if phase not in PHASES:
        raise PaAsesError("SBB_PHASE_INVALID", f"未知 SBB phase：{phase}")
    event = {
        "seq": len(ledger["events"]) + 1,
        "at": now_iso(),
        "tool_id": tool["tool_id"],
        "need_id": tool.get("need_id"),
        "phase": phase,
        "action": action,
        "state": tool.get("state"),
        "detail": detail,
    }
    ledger["events"].append(event)
    tool.setdefault("history", []).append({
        "phase": phase,
        "action": action,
        "state": tool.get("state"),
        "at": event["at"],
        "detail": detail,
    })


def _require_nonempty(value, code: str, message: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PaAsesError(code, message)
    return value.strip()


def discover(ledger: dict, tool: dict) -> dict:
    """DISCOVER: register a tool as Named for one concrete need."""
    _validate_ledger(ledger)
    if not isinstance(tool, dict):
        raise PaAsesError("SBB_TOOL_INVALID", "tool 必須是物件")
    ensure_no_install(tool)
    tool_id = tool.get("tool_id") or tool.get("id")
    tool_id = _require_nonempty(tool_id, "SBB_TOOL_ID_REQUIRED",
                                "tool 需要非空 tool_id")
    if tool_id in ledger["tools"]:
        raise PaAsesError("SBB_TOOL_EXISTS", f"tool 已存在：{tool_id}")
    need_id = _require_nonempty(tool.get("need_id"), "SBB_NEED_REQUIRED",
                                f"tool {tool_id} 需要 need_id")
    record = {
        "tool_id": tool_id,
        "name": str(tool.get("name") or tool_id),
        "need_id": need_id,
        "state": "Named",
        "version_pin": str(tool.get("version") or tool.get("pin") or ""),
        "license_status": str(tool.get("license_status") or ""),
        "smoke": None,
        "exit": None,
        "fallback": "",
        "rollback": "",
        "selection_reason": "",
        "qualified": None,
        "active_grant": None,
        "installed": False,
        "side_effects": "not_performed",
        "history": [],
        "discovered_at": now_iso(),
    }
    ledger["tools"][tool_id] = record
    _record(ledger, record, phase="DISCOVER", action="named",
            detail={"need_id": need_id, "name": record["name"]})
    return record


def select(ledger: dict, tool_id: str, *, reason: str,
           need_id: str | None = None) -> dict:
    """Named → Selected: requires a real selection reason, never a skip."""
    tool = _require_tool(ledger, tool_id)
    if tool["state"] != "Named":
        raise PaAsesError(
            "SBB_TRANSITION_INVALID",
            f"{tool_id} 只能由 Named 選為 Selected；目前 {tool['state']}",
        )
    reason = _require_nonempty(reason, "SBB_SELECTION_REASON_REQUIRED",
                               "Selected 需要 named selection reason")
    if need_id is not None and str(need_id) != tool["need_id"]:
        raise PaAsesError("SBB_NEED_MISMATCH",
                          f"選擇 need_id {need_id} 與工具 need {tool['need_id']} 不符")
    tool["selection_reason"] = reason
    tool["state"] = "Selected"
    _record(ledger, tool, phase="ADMIT", action="select",
            detail={"reason": reason})
    return tool


def qualify(ledger: dict, tool_id: str, *, pin: str,
            license_status: str, smoke, exit_code=None, fallback: str,
            rollback: str, evidence=None) -> dict:
    """Selected → Qualified: hard per-tool evidence gates."""
    tool = _require_tool(ledger, tool_id)
    if tool["state"] != "Selected":
        raise PaAsesError(
            "SBB_TRANSITION_INVALID",
            f"{tool_id} 只能由 Selected 准入 Qualified；目前 {tool['state']}",
        )
    if isinstance(evidence, dict):
        ensure_no_install(evidence)
    pin = _require_nonempty(pin, "SBB_PIN_REQUIRED",
                            f"{tool_id} Qualified 需要版本 pin")
    if not isinstance(license_status, str) or not license_status.strip():
        raise PaAsesError("SBB_LICENSE_REQUIRED",
                          f"{tool_id} Qualified 需要 license 狀態")
    license_status = license_status.strip()
    if license_status.lower() in REJECTED_LICENSE_STATUSES:
        raise PaAsesError(
            "SBB_LICENSE_NOT_ACCEPTED",
            f"{tool_id} license 狀態未通過：{license_status}",
        )
    if smoke is None or smoke is False or smoke == "" or smoke == {}:
        raise PaAsesError("SBB_SMOKE_REQUIRED",
                          f"{tool_id} Qualified 需要 smoke 證據")
    if isinstance(smoke, dict) and smoke.get("ok") is False:
        raise PaAsesError("SBB_SMOKE_FAILED", f"{tool_id} smoke 未通過")
    if exit_code is None and isinstance(smoke, dict):
        if "exit" in smoke:
            exit_code = smoke.get("exit")
        elif "exit_code" in smoke:
            exit_code = smoke.get("exit_code")
    if exit_code is None:
        raise PaAsesError("SBB_EXIT_REQUIRED",
                          f"{tool_id} Qualified 需要 smoke exit code")
    if isinstance(exit_code, bool) or not isinstance(exit_code, int):
        raise PaAsesError("SBB_EXIT_INVALID",
                          f"{tool_id} exit code 必須是整數")
    if exit_code != 0:
        raise PaAsesError(
            "SBB_EXIT_NONZERO",
            f"{tool_id} smoke exit={exit_code}，非零不得 Qualified",
        )
    fallback = _require_nonempty(
        fallback, "SBB_FALLBACK_REQUIRED",
        f"{tool_id} Qualified 需要 fallback",
    )
    rollback = _require_nonempty(
        rollback, "SBB_ROLLBACK_REQUIRED",
        f"{tool_id} Qualified 需要 rollback",
    )
    qualified = {
        "pin": pin,
        "license_status": license_status,
        "smoke": deepcopy(smoke),
        "exit": 0,
        "fallback": fallback,
        "rollback": rollback,
        "evidence": deepcopy(evidence),
        "recorded_at": now_iso(),
    }
    qualified["evidence_digest"] = sha256_bytes(
        canonical_json(qualified).encode("utf-8")
    )
    tool["version_pin"] = pin
    tool["license_status"] = license_status
    tool["smoke"] = deepcopy(smoke)
    tool["exit"] = 0
    tool["fallback"] = fallback
    tool["rollback"] = rollback
    tool["qualified"] = qualified
    tool["state"] = "Qualified"
    _record(ledger, tool, phase="ADMIT", action="qualify",
            detail={"pin": pin, "license_status": license_status,
                    "exit": 0, "evidence_digest": qualified["evidence_digest"]})
    return tool


def _is_owner_explicit(grant: dict) -> bool:
    saw_approver = False
    for key in ("approved_by", "granted_by", "authority"):
        value = grant.get(key)
        if value is None:
            continue
        saw_approver = True
        if not isinstance(value, str) or value.strip().lower() not in {
            "owner", "owner-explicit", "owner_explicit",
        }:
            # A contradictory non-Owner approver is never laundered by an
            # owner_explicit flag elsewhere in the same grant.
            return False
    return grant.get("owner_explicit") is True or saw_approver


def activate(ledger: dict, tool_id: str, *, grant: dict) -> dict:
    """Qualified → Active: requires an explicit Owner per-need grant."""
    tool = _require_tool(ledger, tool_id)
    if tool["state"] != "Qualified":
        raise PaAsesError(
            "SBB_TRANSITION_INVALID",
            f"{tool_id} 只能由 Qualified 啟用 Active；目前 {tool['state']}",
        )
    if not isinstance(grant, dict):
        raise PaAsesError("SBB_GRANT_REQUIRED",
                          f"{tool_id} Active 需要 per-need grant")
    ensure_no_install(grant)
    if not tool.get("qualified") or not tool["qualified"].get("evidence_digest"):
        raise PaAsesError("SBB_QUALIFIED_EVIDENCE_REQUIRED",
                          f"{tool_id} 缺少 qualified 證據")
    grant_id = _require_nonempty(
        grant.get("grant_id"), "SBB_GRANT_ID_REQUIRED",
        f"{tool_id} grant 需要 grant_id",
    )
    need_id = _require_nonempty(
        grant.get("need_id"), "SBB_GRANT_NEED_REQUIRED",
        f"{tool_id} grant 需要 per-need need_id",
    )
    if need_id != tool["need_id"]:
        raise PaAsesError(
            "SBB_GRANT_NEED_MISMATCH",
            f"{tool_id} grant need {need_id} 與工具 need {tool['need_id']} 不符",
        )
    if not _is_owner_explicit(grant):
        raise PaAsesError(
            "SBB_GRANT_OWNER_REQUIRED",
            f"{tool_id} Active 需要 Owner 明示 grant",
        )
    if grant_id in ledger["used_grants"]:
        raise PaAsesError(
            "SBB_GRANT_REUSED",
            f"grant {grant_id} 已用於其他 per-need 准入",
        )
    ledger["used_grants"][grant_id] = {
        "tool_id": tool_id,
        "need_id": need_id,
        "activated_at": now_iso(),
    }
    tool["active_grant"] = deepcopy(grant)
    tool["state"] = "Active"
    _record(ledger, tool, phase="ADMIT", action="activate",
            detail={"grant_id": grant_id, "need_id": need_id})
    return tool


def reassess(ledger: dict, tool_id: str, *, reason: str,
             outcome: str = "ELIMINATED",
             replacement: str | None = None) -> dict:
    """REASSESS: retain or eliminate a tool; elimination revokes the grant."""
    tool = _require_tool(ledger, tool_id)
    reason = _require_nonempty(reason, "SBB_REASSESS_REASON_REQUIRED",
                               "REASSESS 需要理由")
    outcome = str(outcome).upper()
    if outcome not in REASSESS_OUTCOMES:
        raise PaAsesError("SBB_REASSESS_OUTCOME_INVALID",
                          f"未知 reassess outcome：{outcome}")
    if outcome == "ELIMINATED":
        tool["state"] = "Eliminated"
        tool["active_grant"] = None
        tool["eliminated_reason"] = reason
        tool["replacement"] = replacement
    _record(ledger, tool, phase="REASSESS", action=outcome.lower(),
            detail={"reason": reason, "outcome": outcome,
                    "replacement": replacement})
    return tool


# Naming compatibility for callers that use "reevaluate".
reevaluate = reassess


def rollback(ledger: dict, tool_id: str, *, reason: str,
             target: str = "Named") -> dict:
    """Explicit rollback/elimination path (records REASSESS evidence)."""
    tool = _require_tool(ledger, tool_id)
    reason = _require_nonempty(reason, "SBB_ROLLBACK_REASON_REQUIRED",
                               "rollback 需要理由")
    rank = {"Eliminated": 0, "Named": 1, "Selected": 2, "Qualified": 3, "Active": 4}
    if target not in rank:
        raise PaAsesError("SBB_ROLLBACK_TARGET_INVALID",
                          f"未知 rollback target：{target}")
    if rank.get(target, 0) >= rank.get(tool["state"], 0):
        raise PaAsesError(
            "SBB_TRANSITION_INVALID",
            f"rollback 只能退回到較早狀態；{tool['state']} → {target}",
        )
    old = tool["state"]
    tool["state"] = target
    if target != "Active":
        tool["active_grant"] = None
    if target in ("Named", "Selected", "Eliminated"):
        tool["qualified"] = None
    if target == "Eliminated":
        tool["eliminated_reason"] = reason
    _record(ledger, tool, phase="REASSESS", action="rollback",
            detail={"from": old, "to": target, "reason": reason})
    return tool


def decision_rows(ledger: dict) -> list[dict]:
    _validate_ledger(ledger)
    rows = []
    for tool_id, tool in ledger["tools"].items():
        smoke = tool.get("smoke")
        if isinstance(smoke, (dict, list)):
            smoke_text = canonical_json(smoke)
        elif smoke is None:
            smoke_text = ""
        else:
            smoke_text = str(smoke)
        rows.append({
            "tool_id": tool_id,
            "name": tool.get("name", tool_id),
            "need_id": tool.get("need_id", ""),
            "state": tool.get("state", ""),
            "version_pin": tool.get("version_pin", ""),
            "license_status": tool.get("license_status", ""),
            "smoke": smoke_text,
            "exit": "" if tool.get("exit") is None else tool.get("exit"),
            "fallback": tool.get("fallback", ""),
            "rollback": tool.get("rollback", ""),
            "decision": tool.get("state", "").upper(),
            "grant_id": (tool.get("active_grant") or {}).get("grant_id", ""),
            "installed": bool(tool.get("installed", False)),
            "side_effects": tool.get("side_effects", "not_performed"),
        })
    return rows


def write_decisions(ledger: dict, out_dir: Path) -> dict:
    """Write SBB-DECISIONS.tsv and SBB-DECISIONS.json."""
    rows = decision_rows(ledger)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    columns = [
        "tool_id", "name", "need_id", "state", "version_pin",
        "license_status", "smoke", "exit", "fallback", "rollback",
        "decision", "grant_id", "installed", "side_effects",
    ]
    def clean(value) -> str:
        return str(value).replace("\t", " ").replace("\r", " ").replace("\n", " ")
    lines = ["\t".join(columns)]
    for row in rows:
        lines.append("\t".join(clean(row.get(col, "")) for col in columns))
    tsv_path = out_dir / "SBB-DECISIONS.tsv"
    json_path = out_dir / "SBB-DECISIONS.json"
    atomic_write_text(tsv_path, "\n".join(lines) + "\n")
    write_json(json_path, {
        "schema_version": 1,
        "kind": "SBB_DECISIONS",
        "generated_at": now_iso(),
        "tools": rows,
        "events": ledger["events"],
        "used_grants": ledger["used_grants"],
        "auto_install_performed": False,
    })
    return {"tsv_path": str(tsv_path), "json_path": str(json_path),
            "rows": rows}

