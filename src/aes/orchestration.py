"""AES orchestration contracts: host probe, GoalCard, ExecPlan/DAG and lanes."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from . import PROFILE_NAME


class AESError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


REQUIRED_HOST_GROUPS = ("goal", "spawn", "send", "wait", "close")
ALLOWED_GOAL_SOURCES = ("HOST_NATIVE_GOAL", "PORTABLE_GOAL")
ALLOWED_PLAN_STATUSES = ("DRAFT", "ACTIVE", "SUPERSEDED")
ALLOWED_LANE_ROLES = ("researcher", "implementer", "reviewer", "verifier_readonly")
SHA64 = re.compile(r"^[0-9a-f]{64}$")


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def _req_str(obj: dict, key: str, code: str, where: str = "object") -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise AESError(code, f"{where}.{key} 必須是非空字串")
    return value.strip()


def _tool_names(value) -> list[str]:
    if isinstance(value, dict):
        value = value.get("tools", value.get("tool_names", value.get("available")))
    if not isinstance(value, list):
        raise AESError("BAD_TOOLS", "tools 必須是工具名稱陣列或 {tools:[...]}")
    names = []
    for item in value:
        if isinstance(item, str) and item.strip():
            names.append(item.strip())
        elif isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"].strip():
            names.append(item["name"].strip())
    return sorted(set(names))


def probe_host(tools) -> dict:
    """Observe the caller-supplied tool surface; not a cryptographic host attestation."""
    names = _tool_names(tools)
    low = [n.casefold() for n in names]
    flags = {
        "goal": any("goal" in n for n in low),
        "plan": any("plan" in n for n in low),
        "spawn": any("spawn" in n and "agent" in n for n in low),
        "send": any("send" in n and ("agent" in n or "multi_agent" in n) for n in low),
        "wait": any("wait" in n and ("agent" in n or "multi_agent" in n) for n in low),
        "close": any("close" in n and ("agent" in n or "multi_agent" in n) for n in low),
    }
    missing = [g for g in REQUIRED_HOST_GROUPS if not flags[g]]
    ok = not missing
    plan_mode = "native_plan" if flags["plan"] else "portable_execplan_fallback"
    return {
        "schema_version": 1,
        "kind": "AES_HOST_CAPABILITY_RECEIPT",
        "created_at": utcnow(),
        "ok": ok,
        "status": "AVAILABLE" if ok else "BLOCKED_HOST_CAPABILITY",
        "tools": names,
        "goal_available": flags["goal"],
        "plan_available": flags["plan"],
        "plan_mode": plan_mode,
        "spawn_available": flags["spawn"],
        "send_available": flags["send"],
        "wait_available": flags["wait"],
        "close_available": flags["close"],
        "required_tool_groups": list(REQUIRED_HOST_GROUPS),
        "missing": missing,
        "portable_plan_fallback": (
            "PORTABLE_EXECPLAN_FALLBACK_REQUIRED" if not flags["plan"] else "NOT_NEEDED"),
        "strict_native_plan_claim": "BLOCKED_LIMITED_PORTABLE_FALLBACK" if not flags["plan"] else "ELIGIBLE",
        "host_authenticity_verified": False,
        "limitations": [
            "Observed caller-supplied tool surface only; not a host authenticity proof.",
            "Missing native plan => portable ExecPlan fallback is LIMITED; never claim native plan E2E.",
        ],
    }


def load_profile(root: str | Path) -> dict:
    path = Path(root) / "core" / "profiles" / "aes-joint.json"
    if not path.is_file():
        raise AESError("PROFILE_MISSING", f"缺少 profile：{path}")
    try:
        profile = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("PROFILE_INVALID", f"profile JSON 無效：{exc}") from exc
    if profile.get("kind") != "AES_JOINT_PROFILE" or profile.get("profile") != PROFILE_NAME:
        raise AESError("PROFILE_INVALID", "profile kind/name 不符")
    if profile.get("max_delivery_rounds") != 3 or profile.get("reset_rounds_on_resume") is not False:
        raise AESError("PROFILE_INVALID", "三輪上限或 resume 不重置契約不符")
    lanes = profile.get("lanes") or {}
    if lane_cfg_int(lanes, "shared_max_active_children") != 3:
        raise AESError("PROFILE_INVALID", "shared_max_active_children 必須為 3")
    if lane_cfg_int(lanes, "ckrs_full_min_readonly_lanes") != 2 or lane_cfg_int(lanes, "ckrs_full_max_readonly_lanes") != 4:
        raise AESError("PROFILE_INVALID", "CKRS lanes 必須為 2..4")
    modes = profile.get("modes") or {}
    for mode in ("M0", "M1", "M2", "M3", "M4"):
        if mode not in modes:
            raise AESError("PROFILE_INVALID", f"缺少 mode {mode}")
    return profile


def lane_cfg_int(lanes: dict, key: str) -> int:
    value = lanes.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise AESError("PROFILE_INVALID", f"lanes.{key} 必須是整數")
    return value


def validate_goal_card(card: dict) -> dict:
    if not isinstance(card, dict):
        raise AESError("GOAL_CARD_INVALID", "GoalCard 必須是物件")
    for key in ("goal_id", "mission_id", "objective", "acceptance_ref", "scope_ref"):
        _req_str(card, key, "GOAL_CARD_INVALID", "goal_card")
    for key in ("constraints", "verification", "stop_conditions"):
        value = card.get(key)
        if not isinstance(value, list) or not value or not all(isinstance(v, str) and v.strip() for v in value):
            raise AESError("GOAL_CARD_INVALID", f"goal_card.{key} 必須是非空字串陣列")
    if card.get("source") not in ALLOWED_GOAL_SOURCES:
        raise AESError("GOAL_CARD_INVALID", "goal_card.source 必須是 HOST_NATIVE_GOAL 或 PORTABLE_GOAL")
    out = dict(card)
    out["canonical_digest"] = canonical_digest({k: v for k, v in card.items() if k != "canonical_digest"})
    return out


def _scopes(task: dict) -> list[str]:
    raw = task.get("write_scope", task.get("write_scopes"))
    if raw is None:
        return []
    if isinstance(raw, str):
        parts = [p.strip() for p in raw.split(",")]
    elif isinstance(raw, list):
        parts = []
        for p in raw:
            if not isinstance(p, str):
                raise AESError("PLAN_INVALID", "write_scope 成員必須是字串")
            parts.extend(x.strip() for x in p.split(","))
    else:
        raise AESError("PLAN_INVALID", "write_scope 必須是字串或字串陣列")
    return [p.replace("\\", "/").strip().lower() for p in parts if p.strip()]


def _normalize_scope(scope: str) -> str:
    s = scope.strip().lower().replace("\\", "/")
    while s.startswith("./"):
        s = s[2:]
    return s.rstrip("/") if s not in ("*", "/") else s


def _scope_overlap(a: str, b: str) -> bool:
    a, b = _normalize_scope(a), _normalize_scope(b)
    if a == "*" or b == "*" or a == b:
        return True
    # directory prefix overlap: "core/x" overlaps "core/x/y" (but not "core/xy")
    return a.startswith(b + "/") or b.startswith(a + "/")


def validate_plan(plan: dict, goal_card: dict | None = None, profile: dict | None = None,
                  strict: bool = True) -> dict:
    if not isinstance(plan, dict):
        raise AESError("PLAN_INVALID", "ExecPlan 必須是物件")
    for key in ("plan_id", "goal_id", "change_reason"):
        _req_str(plan, key, "PLAN_INVALID", "plan")
    if not isinstance(plan.get("plan_version"), int) or isinstance(plan.get("plan_version"), bool) or plan["plan_version"] < 1:
        raise AESError("PLAN_INVALID", "plan_version 必須是 >=1 整數")
    if plan.get("status") not in ALLOWED_PLAN_STATUSES:
        raise AESError("PLAN_INVALID", "status 必須是 DRAFT/ACTIVE/SUPERSEDED")
    if goal_card is not None:
        gc = validate_goal_card(goal_card)
        if gc["goal_id"] != plan["goal_id"]:
            raise AESError("GOAL_PLAN_MISMATCH", "plan.goal_id 與 goal_card.goal_id 不符")
    tasks = plan.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise AESError("PLAN_INVALID", "tasks 必須是非空陣列")
    order: list[str] = []
    index: dict[str, int] = {}
    deps: dict[str, list[str]] = {}
    lanes: dict[str, str] = {}
    scopes: dict[str, list[str]] = {}
    warnings: list[str] = []
    for pos, task in enumerate(tasks):
        if not isinstance(task, dict):
            raise AESError("PLAN_INVALID", "每個 task 必須是物件")
        tid = _req_str(task, "id", "PLAN_INVALID", "task")
        if tid in index:
            raise AESError("PLAN_DUPLICATE_TASK", f"task id 重複：{tid}")
        index[tid] = pos
        order.append(tid)
        dep_list = task.get("depends_on") or []
        if not isinstance(dep_list, list) or any(not isinstance(d, str) or not d.strip() for d in dep_list):
            raise AESError("PLAN_INVALID", f"{tid}.depends_on 必須是字串陣列")
        deps[tid] = [d.strip() for d in dep_list]
        lane = task.get("lane")
        if lane is None or (isinstance(lane, str) and not lane.strip()):
            if strict:
                raise AESError("PLAN_LANE_MISSING", f"{tid} 缺少 lane")
            lane = "main"
            warnings.append(f"{tid}: lane missing -> main")
        if not isinstance(lane, str):
            raise AESError("PLAN_INVALID", f"{tid}.lane 必須是字串")
        lanes[tid] = lane.strip()
        scope = _scopes(task)
        if not scope:
            if strict:
                raise AESError("PLAN_SCOPE_MISSING", f"{tid} 缺少 write_scope")
            warnings.append(f"{tid}: write_scope empty")
        scopes[tid] = scope
        expected = task.get("expected")
        if strict and not (isinstance(expected, str) and expected.strip()):
            raise AESError("PLAN_INVALID", f"{tid} 缺少 expected")
    for tid, dlist in deps.items():
        for dep in dlist:
            if dep not in index:
                raise AESError("PLAN_UNKNOWN_DEP", f"{tid} 依賴未知 task {dep}")
            if dep == tid:
                raise AESError("PLAN_CYCLE", f"{tid} 自我依賴")
    # cycle check / topological order (deterministic Kahn by input order)
    indeg = {t: len([d for d in deps[t] if d != t]) for t in order}
    children: dict[str, list[str]] = {t: [] for t in order}
    for t in order:
        for d in deps[t]:
            children[d].append(t)
    ready = sorted([t for t in order if indeg[t] == 0], key=lambda t: index[t])
    topo: list[str] = []
    while ready:
        cur = ready.pop(0)
        topo.append(cur)
        for ch in children[cur]:
            indeg[ch] -= 1
            if indeg[ch] == 0:
                ready.append(ch)
                ready.sort(key=lambda t: index[t])
    if len(topo) != len(order):
        raise AESError("PLAN_CYCLE", "ExecPlan DAG 有環")
    # reachability for allowed sequential overlap on the same scope
    reach: dict[str, set[str]] = {t: set() for t in order}
    for t in reversed(topo):
        for ch in children[t]:
            reach[t].add(ch)
            reach[t] |= reach[ch]

    def lane_kind(lane: str) -> str:
        return "main" if lane.casefold() == "main" else "lane"

    ids = order
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = ids[i], ids[j]
            if not scopes[a] or not scopes[b]:
                continue
            overlap = any(_scope_overlap(sa, sb) for sa in scopes[a] for sb in scopes[b])
            if not overlap:
                continue
            if lanes[a] == lanes[b]:
                continue
            if b in reach[a] or a in reach[b]:
                continue  # sequential dependency, shared contract serialised
            raise AESError(
                "WRITE_SCOPE_OVERLAP",
                f"{a}({lanes[a]}) 與 {b}({lanes[b]}) 的 write_scope 重疊且無依賴順序",
            )
    lane_list = sorted(set(lanes.values()) - {"main"})
    independent = [t for t in order if not deps[t] and not any(t in deps[x] for x in order)]
    return {
        "ok": True,
        "plan_id": plan["plan_id"],
        "plan_version": plan["plan_version"],
        "goal_id": plan["goal_id"],
        "topological_order": topo,
        "task_count": len(order),
        "lane_count": len(lane_list),
        "lanes": lane_list,
        "independent_slices": len([t for t in order if not deps[t]]),
        "leaf_slices": independent,
        "warnings": warnings,
    }


def validate_lanes(lanes, profile: dict | None = None, ckrs_full: bool = False) -> dict:
    if not isinstance(lanes, list) or not lanes:
        raise AESError("LANES_INVALID", "lane matrix 必須是非空陣列")
    p = profile or {}
    lcfg = p.get("lanes") or {}
    max_lanes = int(lcfg.get("ckrs_full_max_readonly_lanes", 4))
    min_lanes = int(lcfg.get("ckrs_full_min_readonly_lanes", 2))
    max_active = int(lcfg.get("shared_max_active_children", 3))
    allowed_roles = lcfg.get("allowed_roles") or list(ALLOWED_LANE_ROLES)
    if ckrs_full and not (min_lanes <= len(lanes) <= max_lanes):
        raise AESError("LANE_COUNT", f"CKRS full 需要 {min_lanes}..{max_lanes} read-only lanes，實得 {len(lanes)}")
    if len(lanes) > max_lanes:
        raise AESError("LANE_COUNT", f"lanes 超過上限 {max_lanes}")
    seen_ids: set[str] = set()
    scopes: list[tuple[str, list[str]]] = []
    for lane in lanes:
        if not isinstance(lane, dict):
            raise AESError("LANES_INVALID", "lane 必須是物件")
        lid = _req_str(lane, "lane_id", "LANES_INVALID", "lane")
        if lid in seen_ids:
            raise AESError("LANES_DUPLICATE", f"lane_id 重複：{lid}")
        seen_ids.add(lid)
        if lane.get("role") not in allowed_roles:
            raise AESError("LANES_ROLE", f"{lid}.role 不合法")
        if ckrs_full and lane.get("read_only") is not True:
            raise AESError("LANES_READ_ONLY", f"{lid} 在 CKRS full 必須 read_only=true")
        if lane.get("canonical_writer") is True:
            raise AESError("LANES_CANONICAL_WRITER", f"{lid} 不得是 canonical writer")
        sc = _scopes({"write_scope": lane.get("write_scope")})
        if not sc:
            raise AESError("LANES_SCOPE", f"{lid} 缺少 write_scope")
        scopes.append((lid, sc))
    for i in range(len(scopes)):
        for j in range(i + 1, len(scopes)):
            a, sa = scopes[i]
            b, sb = scopes[j]
            if any(_scope_overlap(x, y) for x in sa for y in sb):
                raise AESError("LANE_SCOPE_OVERLAP", f"lane {a} 與 {b} 的 write_scope 重疊")
    waves = [list(range(i, min(i + max_active, len(lanes)))) for i in range(0, len(lanes), max_active)]
    return {
        "ok": True,
        "lane_count": len(lanes),
        "shared_max_active_children": max_active,
        "waves": [len(w) for w in waves],
        "lane_ids": [lane["lane_id"] for lane in lanes],
        "ckrs_full": ckrs_full,
    }


def validate_activation(profile: dict, mode: str, *, goal_card: dict | None = None,
                        plan: dict | None = None, host_receipt: dict | None = None,
                        ckrs_binding: dict | None = None, mission_id: str | None = None) -> dict:
    """Mode activation gate: require GoalCard/ExecPlan/host receipt per profile.

    Returns an AES_ACTIVATION_RECEIPT. Never claims host authenticity.
    """
    modes = profile.get("modes") or {}
    if mode not in modes:
        raise AESError("MODE_INVALID", f"未知 mode：{mode}")
    act = profile.get("activation") or {}
    req_goal = mode in (act.get("require_goal_card_for_modes") or [])
    req_plan = mode in (act.get("require_execplan_for_modes") or [])
    req_host = mode in (act.get("require_host_receipt_for_modes") or [])
    gc = None
    if req_goal:
        if goal_card is None:
            raise AESError("ACTIVATION_REQUIRED", f"{mode} 需要 GoalCard")
        gc = validate_goal_card(goal_card)
    pl = None
    if req_plan:
        if plan is None:
            raise AESError("ACTIVATION_REQUIRED", f"{mode} 需要 ExecPlan")
        pl = validate_plan(plan, goal_card=gc, profile=profile, strict=True)
    if gc is not None and plan is not None and plan.get("goal_id") != gc["goal_id"]:
        raise AESError("GOAL_PLAN_MISMATCH", "plan.goal_id 與 GoalCard 不符")
    hr = None
    if req_host:
        if host_receipt is None:
            raise AESError("ACTIVATION_REQUIRED", f"{mode} 需要 HostCapabilityReceipt")
        if host_receipt.get("kind") != "AES_HOST_CAPABILITY_RECEIPT":
            raise AESError("HOST_RECEIPT_INVALID", "kind 必須是 AES_HOST_CAPABILITY_RECEIPT")
        if host_receipt.get("status") != "AVAILABLE":
            raise AESError("BLOCKED_HOST_CAPABILITY", "host 必要能力缺失")
        hr = host_receipt
    if ckrs_binding is not None and ckrs_binding.get("kind") != "AES_CKRS_BINDING_RECEIPT":
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding kind 不符")
    if mode == "M3" and hr is not None and hr.get("plan_available") is False:
        strict_native_claim = "BLOCKED_LIMITED_PORTABLE_FALLBACK"
    else:
        strict_native_claim = "NOT_REQUESTED" if hr is None else (
            "ELIGIBLE" if hr.get("plan_available") else "BLOCKED_LIMITED_PORTABLE_FALLBACK")
    mission = mission_id or (gc or {}).get("mission_id") or (plan or {}).get("mission_id") or "UNSPECIFIED"
    receipt = {
        "schema_version": 1,
        "kind": "AES_ACTIVATION_RECEIPT",
        "activation_id": "act-" + canonical_digest({
            "mission": mission, "mode": mode,
            "goal": canonical_digest(gc) if gc else None,
            "plan": canonical_digest(plan) if plan else None,
            "host": canonical_digest(hr) if hr else None,
            "ckrs": canonical_digest(ckrs_binding) if ckrs_binding else None,
        })[:16],
        "mission_id": mission,
        "mode": mode,
        "profile": profile.get("profile"),
        "goal_digest": canonical_digest(gc) if gc else None,
        "plan_digest": canonical_digest(plan) if plan else None,
        "host_capability_digest": canonical_digest(hr) if hr else None,
        "ckrs_binding_digest": canonical_digest(ckrs_binding) if ckrs_binding else None,
        "host_authenticity_verified": False,
        "strict_native_claim": strict_native_claim,
        "created_at": utcnow(),
    }
    return receipt
