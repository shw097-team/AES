"""AES orchestration contracts: host probe, GoalCard, ExecPlan/DAG and lanes."""

from __future__ import annotations

import hashlib
import json
import posixpath
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from . import AMBP_REVISION, PROFILE_NAME, RUNTIME_ID, V1_PLUGIN_BINDINGS, __version__


class AESError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


REQUIRED_HOST_GROUPS = ("goal", "spawn", "send", "wait", "close")
ALLOWED_GOAL_SOURCES = ("HOST_NATIVE_GOAL", "PORTABLE_GOAL")
ALLOWED_PLAN_STATUSES = ("DRAFT", "ACTIVE", "SUPERSEDED")
ALLOWED_LANE_ROLES = ("researcher", "implementer", "reviewer", "verifier_readonly")
ALLOWED_MODES = ("M0", "M1", "M2", "M3", "M4")
SHA64 = re.compile(r"^[0-9a-f]{64}$")
CKRS_V050_PLUGIN_TREE = "61aad57f15034e309544cf7e45561e2d189e0d93841e4ff772f9e55826f5a4ee"
CKRS_V050_PLUGIN_TREE_LF = "3f32a474ef907806ce813f6e85860f3cc1157287f3beb7ee781420e3e05e8b90"
_HEX_COMMIT = re.compile(r"^[0-9a-fA-F]{7,64}$")
_DRIVE_RE = re.compile(r"^[a-zA-Z]:")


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


def _truthy_list(value) -> bool:
    return (isinstance(value, list) and bool(value)
            and all(isinstance(v, str) and v.strip() for v in value))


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


def _tool_tokens(name: str) -> set[str]:
    return {t for t in re.split(r"[^a-z0-9]+", name.casefold()) if t}


def _probe_command(command: str, args: list[str], *, cwd: str | None = None,
                   timeout: float = 10.0) -> dict:
    path = shutil.which(command)
    if not path:
        return {"available": False, "command": None, "version": None,
                "returncode": None, "error": "NOT_FOUND"}
    try:
        proc = subprocess.run(
            [path, *args], cwd=cwd, capture_output=True, text=True,
            timeout=timeout, encoding="utf-8", errors="replace",
        )
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "command": path, "version": None,
                "returncode": None, "error": type(exc).__name__}
    stdout = (proc.stdout or "").strip()
    first = next((line.strip() for line in stdout.splitlines() if line.strip()), "")
    ok = proc.returncode == 0 and bool(first)
    return {
        "available": ok,
        "command": path,
        "version": first or None,
        "returncode": proc.returncode,
        "error": None if ok else "NONZERO_OR_EMPTY_VERSION",
    }


def _probe_git_worktree(git_path: str | None) -> dict:
    if not git_path:
        return {"available": False, "command": None, "returncode": None,
                "worktree_count": 0, "error": "GIT_NOT_FOUND"}
    repo_cwd = None
    candidates = [Path.cwd()]
    try:
        candidates.append(Path(__file__).resolve().parents[2])
    except IndexError:
        pass
    for base in candidates:
        try:
            if (base / ".git").exists():
                repo_cwd = str(base)
                break
        except OSError:
            continue
    try:
        proc = subprocess.run(
            [git_path, "worktree", "list", "--porcelain"], cwd=repo_cwd,
            capture_output=True, text=True, timeout=10.0,
            encoding="utf-8", errors="replace",
        )
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "command": git_path, "returncode": None,
                "worktree_count": 0, "error": type(exc).__name__}
    lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
    count = sum(1 for ln in lines if ln.startswith("worktree "))
    ok = proc.returncode == 0 and count >= 1
    return {
        "available": ok,
        "command": git_path,
        "returncode": proc.returncode,
        "worktree_count": count,
        "error": None if ok else "GIT_WORKTREE_UNAVAILABLE",
    }


def _observe_local_processes() -> dict:
    git = _probe_command("git", ["--version"])
    codex = _probe_command("codex", ["--version"])
    worktree = _probe_git_worktree(git.get("command"))
    checks = {"git": git, "codex": codex, "git_worktree": worktree}
    missing = [f"process:{name}" for name, rec in checks.items()
               if not rec.get("available")]
    observed_available = not missing
    return {
        "evidence_class": "LOCAL_PROCESS_PROBE",
        "observed_available": observed_available,
        "checks": checks,
        "git": git,
        "codex": codex,
        "git_worktree": worktree,
        "missing": missing,
        "command_paths": {
            "git": git.get("command"),
            "codex": codex.get("command"),
            "git_worktree": worktree.get("command"),
        },
        "host_authenticity_verified": False,
        "limitations": [
            "LOCAL_PROCESS_PROBE observes local PATH command presence/version and git worktree output only.",
            "Not a cryptographic host signature or formal host attestation.",
        ],
    }


def probe_host(tools) -> dict:
    """Observe caller-declared tool surface plus real local process facts.

    Caller-declared tool names are never sufficient by themselves to claim
    AVAILABLE: local PATH tools (git, codex) and git worktree support must
    also be observed through shutil.which + subprocess.  The receipt remains
    LOCAL_PROCESS_PROBE, not a host authenticity attestation.
    Tool groups are matched on whole identifier tokens (split on '_', '__', '.', '-')
    so that names such as 'goalkeeper_tool' do not masquerade as a goal tool.
    """
    names = _tool_names(tools)
    token_sets = [_tool_tokens(n) for n in names]
    flags = {
        "goal": any(({"goal", "goals"} & t) for t in token_sets),
        "plan": any(({"plan", "plans"} & t) for t in token_sets),
        "spawn": any("spawn" in t and "agent" in t for t in token_sets),
        "send": any("send" in t and ("agent" in t or "multi" in t) for t in token_sets),
        "wait": any("wait" in t and ("agent" in t or "multi" in t) for t in token_sets),
        "close": any("close" in t and ("agent" in t or "multi" in t) for t in token_sets),
    }
    missing_tool_groups = [g for g in REQUIRED_HOST_GROUPS if not flags[g]]
    observed = _observe_local_processes()
    observed_available = bool(observed["observed_available"])
    missing = list(missing_tool_groups) + list(observed["missing"])
    caller_tools_complete = not missing_tool_groups
    ok = caller_tools_complete and observed_available
    plan_mode = "native_plan" if flags["plan"] else "portable_execplan_fallback"
    if not observed_available:
        strict_native_claim = "BLOCKED_HOST_CAPABILITY"
    elif not flags["plan"]:
        strict_native_claim = "BLOCKED_LIMITED_PORTABLE_FALLBACK"
    else:
        strict_native_claim = "ELIGIBLE"
    return {
        "schema_version": 1,
        "kind": "AES_HOST_CAPABILITY_RECEIPT",
        "created_at": utcnow(),
        "ok": ok,
        "status": "AVAILABLE" if ok else "BLOCKED_HOST_CAPABILITY",
        "evidence_class": "LOCAL_PROCESS_PROBE",
        "observed_available": observed_available,
        "observed_commands": dict(observed["command_paths"]),
        "command_paths": dict(observed["command_paths"]),
        "observed": observed,
        "observed_missing": list(observed["missing"]),
        "caller_tools_complete": caller_tools_complete,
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
        "missing_tool_groups": missing_tool_groups,
        "portable_plan_fallback": (
            "PORTABLE_EXECPLAN_FALLBACK_REQUIRED" if not flags["plan"] else "NOT_NEEDED"),
        "strict_native_plan_claim": strict_native_claim,
        "host_authenticity_verified": False,
        "limitations": [
            "Observed caller-supplied tool surface plus LOCAL_PROCESS_PROBE (git/codex/worktree); not a host authenticity proof.",
            "Missing native plan => portable ExecPlan fallback is LIMITED; never claim native plan E2E.",
        ],
    }


def _bad_profile(message: str):
    raise AESError("PROFILE_INVALID", message)


def load_profile(root: str | Path) -> dict:
    """Load and fully validate the aes-joint profile contract."""
    path = Path(root) / "core" / "profiles" / "aes-joint.json"
    if not path.is_file():
        raise AESError("PROFILE_MISSING", f"缺少 profile：{path}")
    try:
        profile = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("PROFILE_INVALID", f"profile JSON 無效：{exc}") from exc
    if not isinstance(profile, dict):
        _bad_profile("profile 必須是 JSON object")
    required = (
        "schema_version", "kind", "profile", "status", "product_version",
        "ambp_revision", "runtime", "canonical_task_source", "canonical_writer",
        "plugin_bindings", "max_delivery_rounds", "early_stop_on_acceptance",
        "reset_rounds_on_resume", "max_same_root_cause_strategies", "lanes",
        "activation", "budget", "release_separate", "allow_unapproved_effects",
        "unknown_effect_policy", "modes", "claim_status", "purpose",
        "nonblocking", "capability_routing", "tool_realization", "closure",
        "toolchain",
    )
    for key in required:
        if key not in profile:
            _bad_profile(f"缺少必要欄位 {key}")
    if profile["schema_version"] != 1 or isinstance(profile["schema_version"], bool):
        _bad_profile("schema_version 必須是 1")
    if profile["kind"] != "AES_JOINT_PROFILE" or profile["profile"] != PROFILE_NAME:
        _bad_profile("profile kind/name 不符")
    if profile["status"] != "ACTIVE":
        _bad_profile("profile.status 必須是 ACTIVE")
    for key in ("product_version", "ambp_revision", "runtime", "canonical_task_source"):
        if not isinstance(profile[key], str) or not profile[key].strip():
            _bad_profile(f"{key} 必須是非空字串")
    if profile["product_version"] != __version__:
        _bad_profile(f"product_version 必須等於套件版本 {__version__}")
    if profile["ambp_revision"] != AMBP_REVISION:
        _bad_profile(f"ambp_revision 必須等於 {AMBP_REVISION}")
    if profile["canonical_writer"] != "main":
        _bad_profile("canonical_writer 必須是 main")
    bindings = profile["plugin_bindings"]
    expected_bindings = dict(V1_PLUGIN_BINDINGS)
    if bindings != expected_bindings:
        _bad_profile("plugin_bindings 必須等於預期版本 " + json.dumps(expected_bindings, ensure_ascii=False))
    if profile.get("ckrs_plugin_tree_sha256") != CKRS_V050_PLUGIN_TREE:
        _bad_profile("ckrs_plugin_tree_sha256 必須等於 CKRS v0.9.0 plugin tree")
    if profile.get("ckrs_plugin_tree_lf_sha256") != CKRS_V050_PLUGIN_TREE_LF:
        _bad_profile("ckrs_plugin_tree_lf_sha256 必須等於 CKRS v0.9.0 LF-normalized plugin tree")
    ckrs_pin = profile.get("ckrs_product_pin")
    if (not isinstance(ckrs_pin, dict)
            or ckrs_pin.get("version") != expected_bindings.get("ckrs")
            or ckrs_pin.get("tree_sha256") != CKRS_V050_PLUGIN_TREE):
        _bad_profile("ckrs_product_pin 必須與 plugin_bindings/tree pin 一致")
    if profile.get("ckrs_mounted_plugin_tree_sha256") not in {
            CKRS_V050_PLUGIN_TREE, CKRS_V050_PLUGIN_TREE_LF}:
        _bad_profile("ckrs_mounted_plugin_tree_sha256 必須等於 CKRS pinned tree（raw/LF）")
    if profile["max_delivery_rounds"] != 3 or isinstance(profile["max_delivery_rounds"], bool):
        _bad_profile("max_delivery_rounds 必須為 3")
    if profile["early_stop_on_acceptance"] is not True:
        _bad_profile("early_stop_on_acceptance 必須為 true")
    if profile["reset_rounds_on_resume"] is not False:
        _bad_profile("reset_rounds_on_resume 必須為 false")
    if profile["max_same_root_cause_strategies"] != 2 or isinstance(profile["max_same_root_cause_strategies"], bool):
        _bad_profile("max_same_root_cause_strategies 必須為 2")
    lanes = profile["lanes"]
    if not isinstance(lanes, dict):
        _bad_profile("lanes 必須是物件")
    for key, want in (("shared_max_active_children", 3), ("ckrs_full_min_readonly_lanes", 2),
                      ("ckrs_full_max_readonly_lanes", 4)):
        if lane_cfg_int(lanes, key) != want:
            _bad_profile(f"lanes.{key} 必須為 {want}")
    for key in ("require_disjoint_write_scope", "require_worktree_isolation_for_multi_lane",
                "python_threads_never_count_as_lanes"):
        if lanes.get(key) is not True:
            _bad_profile(f"lanes.{key} 必須為 true")
    roles = lanes.get("allowed_roles")
    if (not isinstance(roles, list) or not roles
            or any(r not in ALLOWED_LANE_ROLES for r in roles) or len(set(roles)) != len(roles)):
        _bad_profile("lanes.allowed_roles 不合法")
    activation = profile["activation"]
    if not isinstance(activation, dict):
        _bad_profile("activation 必須是物件")
    expected_mode_lists = {
        "require_goal_card_for_modes": ["M2", "M3", "M4"],
        "require_execplan_for_modes": ["M1", "M2", "M3", "M4"],
        "require_host_receipt_for_modes": ["M2", "M3", "M4"],
        "require_lane_matrix_for_modes": ["M1", "M2", "M3", "M4"],
    }
    for key, want in expected_mode_lists.items():
        if activation.get(key) != want:
            _bad_profile(f"activation.{key} 必須恰為 {want}")
    if activation.get("require_ckrs_gate_when_ckrs_full") is not True:
        _bad_profile("activation.require_ckrs_gate_when_ckrs_full 必須為 true")
    if activation.get("require_single_lane_reason") is not True:
        _bad_profile("activation.require_single_lane_reason 必須為 true")
    if activation.get("allow_portable_execplan_fallback") is not True:
        _bad_profile("activation.allow_portable_execplan_fallback 必須為 true")
    for key in ("missing_subagent_or_isolation", "missing_native_plan"):
        if not isinstance(activation.get(key), str) or not activation[key].strip():
            _bad_profile(f"activation.{key} 必須是非空字串")
    budget = profile["budget"]
    if not isinstance(budget, dict):
        _bad_profile("budget 必須是物件")
    for key in ("tasks_max", "wall_seconds_max"):
        val = budget.get(key)
        if isinstance(val, bool) or not isinstance(val, (int, float)) or val <= 0:
            _bad_profile(f"budget.{key} 必須是正數")
    if budget.get("tokens") != "NOT_MEASURED_UNLESS_HOST_RECEIPT":
        _bad_profile("budget.tokens 必須維持 NOT_MEASURED_UNLESS_HOST_RECEIPT")
    if budget.get("missing_telemetry_value") is not None:
        _bad_profile("budget.missing_telemetry_value 必須為 null")
    if not isinstance(budget.get("ckrs_hard_caps_scope"), str) or not budget["ckrs_hard_caps_scope"].strip():
        _bad_profile("budget.ckrs_hard_caps_scope 必須是非空字串")
    if profile["release_separate"] is not True or profile["allow_unapproved_effects"] is not False:
        _bad_profile("release_separate/allow_unapproved_effects 契約不符")
    if profile["unknown_effect_policy"] != "BLOCK_RECONCILE":
        _bad_profile("unknown_effect_policy 必須是 BLOCK_RECONCILE")
    modes = profile["modes"]
    if not isinstance(modes, dict) or set(modes.keys()) != set(ALLOWED_MODES):
        _bad_profile("modes 必須恰為 M0–M4")
    for mode, spec in modes.items():
        if not isinstance(spec, dict):
            _bad_profile(f"modes.{mode} 必須是物件")
        if not isinstance(spec.get("description"), str) or not spec["description"].strip():
            _bad_profile(f"modes.{mode}.description 必須非空")
        for key in ("pa_ases_required", "ckrs_full_allowed"):
            if not isinstance(spec.get(key), bool):
                _bad_profile(f"modes.{mode}.{key} 必須是布林")
    claim = profile["claim_status"]
    if not isinstance(claim, dict):
        _bad_profile("claim_status 必須是物件")
    expected_claim_keys = {"native_plan_e2e", "formal_release"}
    if set(claim.keys()) != expected_claim_keys:
        _bad_profile("claim_status 僅允許 native_plan_e2e／formal_release；歷史優勢比較欄位不得再出現")
    for key in ("native_plan_e2e", "formal_release"):
        if not isinstance(claim.get(key), str) or not claim[key].strip():
            _bad_profile(f"claim_status.{key} 必須是非空字串")
    if claim["native_plan_e2e"] != "LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION":
        _bad_profile("native_plan_e2e 必須維持 LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION")
    if claim["formal_release"] != "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY":
        _bad_profile("formal_release 必須等於 RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY")
    purpose = profile["purpose"]
    if not isinstance(purpose, dict) or purpose.get("id") != "PERSONAL_PRIVATE_COMMUNITY":
        _bad_profile("purpose.id 必須是 PERSONAL_PRIVATE_COMMUNITY")
    if not isinstance(purpose.get("governance"), str) or not purpose["governance"].strip():
        _bad_profile("purpose.governance 必須非空")
    if profile["nonblocking"] != ["OWNER_WORK_LICENSE_SELECTION",
                                  "EXTERNAL_INDEPENDENT_EVALUATION",
                                  "J5_HOST_SIGNATURE"]:
        _bad_profile("nonblocking 必須恰為三個已裁定可選項目")
    cr = profile["capability_routing"]
    if not isinstance(cr, dict):
        _bad_profile("capability_routing 必須是物件")
    if (cr.get("enabled") is not True or cr.get("require_all_considered") is not True
            or cr.get("orphan_output_is_defect") is not True
            or cr.get("triggered_authorized_must_invoke") is not True
            or cr.get("registry_size") != 14
            or cr.get("statuses") != ["INVOKED", "NOT_TRIGGERED", "BLOCKED", "SKIPPED_BY_POLICY"]):
        _bad_profile("capability_routing 契約不符 r9")
    tr = profile["tool_realization"]
    if not isinstance(tr, dict):
        _bad_profile("tool_realization 必須是物件")
    if (tr.get("policies") != ["REQUIRED_BOOTSTRAP", "BEFORE_USE", "CONDITIONAL_JIT",
                               "OPTIONAL", "NATIVE_PROVIDED", "METHOD_ONLY", "EXTERNAL_HOLD"]
            or tr.get("states") != ["RESOLVED", "INSTALLED", "WIRED", "QUALIFIED",
                                    "INTEGRATED", "ACTIVE", "CONSUMED"]
            or tr.get("require_dag_deadline") is not True
            or tr.get("sbb_side_effect_free") is not True):
        _bad_profile("tool_realization 契約不符 r9")
    cl = profile["closure"]
    if not isinstance(cl, dict):
        _bad_profile("closure 必須是物件")
    if (cl.get("contract") != "AES_RCC_CLOSURE_CONTRACT"
            or cl.get("r8_baseline_requirements") != 48
            or cl.get("r9_cohort") != ["REQ-AES-049", "REQ-AES-060"]
            or cl.get("require_task_and_case") is not True
            or cl.get("claim_ceiling") != "STRUCTURAL_PASS_ONLY"):
        _bad_profile("closure 契約不符 r9")
    if profile.get("runtime") != RUNTIME_ID:
        _bad_profile(f"runtime 必須是 {RUNTIME_ID}")
    tc = profile.get("toolchain")
    if not isinstance(tc, dict):
        _bad_profile("toolchain 必須是物件")
    if (tc.get("registry") != "core/toolchains/r14-toolchain.json"
            or tc.get("required_tools") != ["openspec", "mise", "rea", "zizmor",
                                             "node", "python", "pytest", "git"]
            or tc.get("all_required") != "QUALIFIED_ACTIVE_CONSUMED"):
        _bad_profile("toolchain 契約不符 r11")
    if profile["closure"].get("r10_cohort") != ["REQ-AES-061", "REQ-AES-072"]:
        _bad_profile("closure.r10_cohort 必須是 REQ-AES-061..072")
    if profile["closure"].get("r11_cohort") != ["REQ-AES-073", "REQ-AES-092"]:
        _bad_profile("closure.r11_cohort 必須是 REQ-AES-073..092")
    if profile["closure"].get("r14_cohort") != ["REQ-AES-107", "REQ-AES-130"]:
        _bad_profile("closure.r14_cohort 必須是 REQ-AES-107..130")
    return profile


def lane_cfg_int(lanes: dict, key: str) -> int:
    value = lanes.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise AESError("PROFILE_INVALID", f"lanes.{key} 必須是整數")
    return value


def validate_goal_card(card: dict, *, intent_ledger: dict | None = None,
                       trusted_pins=None, evidence_root=None) -> dict:
    if not isinstance(card, dict):
        raise AESError("GOAL_CARD_INVALID", "GoalCard 必須是物件")
    for key in ("goal_id", "mission_id", "objective", "acceptance_ref", "scope_ref"):
        _req_str(card, key, "GOAL_CARD_INVALID", "goal_card")
    for key in ("constraints", "verification", "stop_conditions"):
        if not _truthy_list(card.get(key)):
            raise AESError("GOAL_CARD_INVALID", f"goal_card.{key} 必須是非空字串陣列")
    if card.get("source") not in ALLOWED_GOAL_SOURCES:
        raise AESError("GOAL_CARD_INVALID", "goal_card.source 必須是 HOST_NATIVE_GOAL 或 PORTABLE_GOAL")
    intent_required = bool(
        intent_ledger is not None
        or card.get("intent_binding_required") is True
        or card.get("intent_ledger_digest")
        or card.get("intent_projection_id")
    )
    if intent_required:
        if intent_ledger is None:
            raise AESError("INTENT_LEDGER_MISSING",
                           "GoalCard 需要 PA intent ledger JSON receipt")
        from .intent_binding_v1 import validate_goal_card_intent
        validate_goal_card_intent(card, intent_ledger, strict=True,
                                  trusted_pins=trusted_pins,
                                  evidence_root=evidence_root)
    out = dict(card)
    out["intent_status"] = (
        "VERIFIED_INTENT_BOUND" if intent_required else "UNVERIFIED_LEGACY")
    out["claim_ceiling"] = "TEST_ENV_ONLY" if intent_required else "UNVERIFIED_LEGACY"
    out["canonical_digest"] = canonical_digest({
        k: v for k, v in card.items()
        if k not in ("canonical_digest", "intent_status", "claim_ceiling")
    })
    return out


def _normalize_scope(scope: str) -> str:
    if not isinstance(scope, str):
        raise AESError("PLAN_INVALID", "write_scope 必須是字串")
    s = scope.strip().replace("\\", "/").casefold()
    if not s:
        raise AESError("SCOPE_INVALID", "write_scope 不可為空")
    if "\x00" in s or _DRIVE_RE.match(s) or s.startswith("/") or ":" in s:
        raise AESError("SCOPE_INVALID", f"write_scope 不得為絕對/磁碟/UNC 路徑：{scope!r}")
    if s == "*":
        return "*"
    parts: list[str] = []
    for part in s.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise AESError("SCOPE_INVALID", f"write_scope 不得含 ..：{scope!r}")
        parts.append(part)
    if not parts:
        raise AESError("SCOPE_INVALID", f"write_scope 無效：{scope!r}")
    return "/".join(parts)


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
    return [_normalize_scope(p) for p in parts if p.strip()]


def _scope_overlap(a: str, b: str) -> bool:
    a, b = _normalize_scope(a), _normalize_scope(b)
    if a == "*" or b == "*" or a == b:
        return True
    # directory prefix overlap: "core/x" overlaps "core/x/y" (but not "core/xy")
    return a.startswith(b + "/") or b.startswith(a + "/")


def validate_plan(plan: dict, goal_card: dict | None = None, profile: dict | None = None,
                    strict: bool = True, *, intent_ledger: dict | None = None,
                    trusted_pins=None, evidence_root=None) -> dict:
    if not isinstance(plan, dict):
        raise AESError("PLAN_INVALID", "ExecPlan 必須是物件")
    for key in ("plan_id", "goal_id", "change_reason"):
        _req_str(plan, key, "PLAN_INVALID", "plan")
    if not isinstance(plan.get("plan_version"), int) or isinstance(plan.get("plan_version"), bool) or plan["plan_version"] < 1:
        raise AESError("PLAN_INVALID", "plan_version 必須是 >=1 整數")
    if plan.get("status") not in ALLOWED_PLAN_STATUSES:
        raise AESError("PLAN_INVALID", "status 必須是 DRAFT/ACTIVE/SUPERSEDED")
    if "base_digest" in plan and plan["base_digest"] is not None:
        if not isinstance(plan["base_digest"], str) or not SHA64.match(plan["base_digest"]):
            raise AESError("PLAN_INVALID", "base_digest 必須是 64 hex")
    if goal_card is not None:
        gc = validate_goal_card(goal_card, intent_ledger=intent_ledger,
                                trusted_pins=trusted_pins,
                                evidence_root=evidence_root)
        if gc["goal_id"] != plan["goal_id"]:
            raise AESError("GOAL_PLAN_MISMATCH", "plan.goal_id 與 goal_card.goal_id 不符")
    intent_required = bool(
        intent_ledger is not None
        or (isinstance(goal_card, dict) and (
            goal_card.get("intent_binding_required") is True
            or goal_card.get("intent_ledger_digest")
            or goal_card.get("intent_projection_id")))
        or plan.get("intent_binding_required") is True
        or plan.get("intent_ledger_digest")
        or plan.get("intent_projection_id")
    )
    if intent_required:
        if goal_card is None or intent_ledger is None:
            raise AESError("INTENT_LEDGER_MISSING",
                           "intent-bound plan 需要 goal_card 與 PA intent ledger")
        from .intent_binding_v1 import validate_plan_intent
        validate_plan_intent(plan, goal_card, intent_ledger, strict=True,
                             trusted_pins=trusted_pins,
                             evidence_root=evidence_root)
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
    reach: dict[str, set[str]] = {t: set() for t in order}
    for t in reversed(topo):
        for ch in children[t]:
            reach[t].add(ch)
            reach[t] |= reach[ch]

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
                continue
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
    seen_worktrees: set[str] = set()
    scopes: list[tuple[str, list[str]]] = []
    worktree_required = (len(lanes) > 1 and lcfg.get("require_worktree_isolation_for_multi_lane") is True)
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
        if worktree_required:
            wt = lane.get("worktree")
            bc = lane.get("base_commit")
            if not isinstance(wt, str) or not wt.strip():
                raise AESError("LANE_WORKTREE_REQUIRED", f"{lid} 多 lane 必須聲明 worktree")
            if not isinstance(bc, str) or not _HEX_COMMIT.match(bc.strip()):
                raise AESError("LANE_WORKTREE_REQUIRED", f"{lid} 必須聲明 base_commit（7–64 hex）")
            wt_norm = wt.strip().replace("\\", "/")
            while wt_norm.startswith("./"):
                wt_norm = wt_norm[2:]
            wt_norm = posixpath.normpath(wt_norm).casefold()
            if wt_norm in ("", "."):
                raise AESError("LANE_WORKTREE_REQUIRED", f"{lid} worktree 路徑無效")
            if wt_norm in seen_worktrees:
                raise AESError("LANE_WORKTREE_DUPLICATE", f"worktree 重複：{wt}")
            seen_worktrees.add(wt_norm)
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
        "worktree_isolation_verified": worktree_required,
        "worktree_isolation_basis": "DECLARED_PLANNED_PATHS_ONLY_NOT_FILESYSTEM_ATTESTED",
    }


def _validate_host_receipt(hr: dict) -> dict:
    if not isinstance(hr, dict):
        raise AESError("HOST_RECEIPT_INVALID", "HostCapabilityReceipt 必須是物件")
    if hr.get("kind") != "AES_HOST_CAPABILITY_RECEIPT":
        raise AESError("HOST_RECEIPT_INVALID", "kind 必須是 AES_HOST_CAPABILITY_RECEIPT")
    missing = hr.get("missing")
    if hr.get("status") != "AVAILABLE" or (isinstance(missing, list) and missing):
        raise AESError("BLOCKED_HOST_CAPABILITY", "host 必要能力缺失（status 非 AVAILABLE 或有 missing）")
    if hr.get("ok") is not True:
        raise AESError("HOST_RECEIPT_INVALID", "host receipt ok 必須為 true")
    if not isinstance(missing, list) or missing:
        raise AESError("HOST_RECEIPT_INVALID", "host receipt missing 必須為空陣列")
    for key in ("goal_available", "spawn_available", "send_available", "wait_available", "close_available"):
        if hr.get(key) is not True:
            raise AESError("HOST_RECEIPT_INVALID", f"host receipt 的 {key} 必須為 true")
    if not isinstance(hr.get("plan_available"), bool):
        raise AESError("HOST_RECEIPT_INVALID", "plan_available 必須是布林")
    if hr["plan_available"]:
        if hr.get("plan_mode") != "native_plan":
            raise AESError("HOST_RECEIPT_INVALID", "plan_available=true 時 plan_mode 必須是 native_plan")
    else:
        if hr.get("plan_mode") != "portable_execplan_fallback":
            raise AESError("HOST_RECEIPT_INVALID", "plan_available=false 時 plan_mode 必須是 portable_execplan_fallback")
    if hr.get("host_authenticity_verified") is not False:
        raise AESError("HOST_RECEIPT_INVALID", "host_authenticity_verified 必須固定 false")
    if hr.get("evidence_class") != "LOCAL_PROCESS_PROBE":
        raise AESError("HOST_RECEIPT_INVALID",
                       "HostCapabilityReceipt 必須來自 LOCAL_PROCESS_PROBE 實際本地探測")
    if hr.get("observed_available") is not True:
        raise AESError("BLOCKED_HOST_CAPABILITY",
                       "HostCapabilityReceipt.observed_available 非 true")
    observed = hr.get("observed")
    if (not isinstance(observed, dict)
            or observed.get("evidence_class") != "LOCAL_PROCESS_PROBE"
            or observed.get("observed_available") is not True):
        raise AESError("HOST_RECEIPT_INVALID",
                       "HostCapabilityReceipt.observed 缺少 LOCAL_PROCESS_PROBE 證據")
    command_paths = hr.get("observed_commands") or observed.get("command_paths")
    if (not isinstance(command_paths, dict)
            or not isinstance(command_paths.get("git"), str)
            or not command_paths.get("git")
            or not isinstance(command_paths.get("codex"), str)
            or not command_paths.get("codex")):
        raise AESError("HOST_RECEIPT_INVALID",
                       "HostCapabilityReceipt 缺少 git/codex command path")
    return hr


def _validate_ckrs_binding(ckrs_binding: dict, goal_card: dict | None, plan: dict | None, mission: str) -> dict:
    cb = ckrs_binding
    if not isinstance(cb, dict):
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding 必須是物件")
    if cb.get("kind") != "AES_CKRS_V050_BINDING_RECEIPT":
        raise AESError("DEPRECATED_CKRS_BINDING",
                       "只接受 CKRS v0.5.0 bind-ckrs-v050 receipt；0.6.x binding 僅屬 legacy counterexample")
    if (cb.get("ok") is not True
            or cb.get("host_authenticity_verified") is not False
            or cb.get("acceptance_scope") != "LOCAL_TEST_ENV_ONLY_STRUCTURAL"
            or cb.get("contract_family") != "ckrs-v0.5.0"):
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding 必要欄位不合法")
    pb = cb.get("plugin_binding")
    if (not isinstance(pb, dict) or pb.get("id") != "ckrs" or pb.get("version") != "0.9.0"
            or pb.get("plugin_tree_sha256") != CKRS_V050_PLUGIN_TREE):
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding plugin_binding 必須綁 ckrs@0.9.0 與預期 tree")
    if not isinstance(cb.get("mission_id"), str) or not cb["mission_id"].strip():
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding.mission_id 必須非空")
    if mission and cb["mission_id"] != mission:
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding.mission_id 與 activation mission 不符")
    parent = cb.get("parent")
    if not isinstance(parent, dict):
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding.parent 必須是物件")
    for key in ("goal_digest", "plan_digest"):
        if not isinstance(parent.get(key), str) or not SHA64.match(parent[key]):
            raise AESError("CKRS_BINDING_INVALID", f"ckrs_binding.parent.{key} 必須是 64 hex")
    if goal_card is not None and parent["goal_digest"] != goal_card["canonical_digest"]:
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding.parent.goal_digest 與 GoalCard canonical_digest 不符")
    if plan is not None and parent["plan_digest"] != canonical_digest(plan):
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding.parent.plan_digest 與 ExecPlan canonical digest 不符")
    checks = cb.get("checks")
    if not isinstance(checks, dict):
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding.checks 必須是物件")
    for check in ("brief_jit_bound", "jit_complete", "query_summary_computed",
                  "report_audit_ok", "report_hash_bound", "manifest_verified",
                  "triggered_challenge_complete", "run_binding_verified"):
        if checks.get(check) is not True:
            raise AESError("CKRS_BINDING_INVALID", f"ckrs_binding.checks.{check} 必須為 true")
    child = cb.get("child_ckrs_run")
    if not isinstance(child, dict):
        raise AESError("CKRS_BINDING_INVALID", "ckrs_binding.child_ckrs_run 必須是物件")
    if child.get("jit_status") != "COMPLETE":
        raise AESError("CKRS_BINDING_INVALID", "child_ckrs_run.jit_status 必須是 COMPLETE")
    if (not isinstance(child.get("files_manifest_verified"), int)
            or isinstance(child.get("files_manifest_verified"), bool)
            or child["files_manifest_verified"] < 1):
        raise AESError("CKRS_BINDING_INVALID", "child_ckrs_run.files_manifest_verified 必須是正整數")
    for key in ("brief_sha256", "jit_state_sha256", "report_audit_sha256",
                "query_summary_sha256", "delivery_manifest_sha256",
                "canonical_report_sha256"):
        if not isinstance(child.get(key), str) or not SHA64.match(child[key]):
            raise AESError("CKRS_BINDING_INVALID", f"child_ckrs_run.{key} 必須是 64 hex")
    return cb


def validate_activation(profile: dict, mode: str, *, goal_card: dict | None = None,
                        plan: dict | None = None, host_receipt: dict | None = None,
                        ckrs_binding: dict | None = None, mission_id: str | None = None,
                        lanes=None, ckrs_full: bool = False) -> dict:
    """Mode activation gate: require GoalCard/ExecPlan/LaneMatrix/host receipt per profile.

    Returns an AES_ACTIVATION_RECEIPT. Never claims host authenticity. Pure
    function; single-active Goal/Plan CAS is enforced by RoundGuard.register_activation.
    """
    modes = profile.get("modes") or {}
    if mode not in modes:
        raise AESError("MODE_INVALID", f"未知 mode：{mode}")
    if ckrs_full and mode not in ("M2", "M3", "M4"):
        raise AESError("CKRS_FULL_MODE_INVALID", "CKRS full 只允許 M2/M3/M4")
    act = profile.get("activation") or {}
    req_goal = mode in (act.get("require_goal_card_for_modes") or [])
    req_plan = mode in (act.get("require_execplan_for_modes") or [])
    req_host = mode in (act.get("require_host_receipt_for_modes") or [])
    req_lanes = mode in (act.get("require_lane_matrix_for_modes") or [])
    gc = None
    if req_goal:
        if goal_card is None:
            raise AESError("ACTIVATION_REQUIRED", f"{mode} 需要 GoalCard")
        gc = validate_goal_card(goal_card)
    pl = None
    if req_plan:
        if plan is None:
            raise AESError("ACTIVATION_REQUIRED", f"{mode} 需要 ExecPlan")
        if not isinstance(plan, dict) or plan.get("status") != "ACTIVE":
            raise AESError("PLAN_NOT_ACTIVE", f"{mode} 需要 status=ACTIVE 的 ExecPlan")
        validate_plan(plan, goal_card=gc, profile=profile, strict=True)
        pl = plan
    if gc is not None and pl is not None and pl.get("goal_id") != gc["goal_id"]:
        raise AESError("GOAL_PLAN_MISMATCH", "plan.goal_id 與 GoalCard 不符")
    mission = mission_id or (gc or {}).get("mission_id") or (pl or {}).get("mission_id") or "UNSPECIFIED"
    if not isinstance(mission, str) or not mission.strip():
        raise AESError("ACTIVATION_REQUIRED", "mission_id 必須是非空字串")
    mission = mission.strip()
    if mission_id and gc and gc.get("mission_id") != mission:
        raise AESError("MISSION_MISMATCH", "mission_id 與 GoalCard.mission_id 不符")
    hr = None
    if req_host:
        if host_receipt is None:
            raise AESError("ACTIVATION_REQUIRED", f"{mode} 需要 HostCapabilityReceipt")
        hr = _validate_host_receipt(host_receipt)
    lane_list = None
    if req_lanes:
        if lanes is None:
            raise AESError("ACTIVATION_REQUIRED", f"{mode} 需要 LaneMatrix（GOAL、PLAN、多子代理並行協作）")
        raw_lanes = lanes.get("lanes") if isinstance(lanes, dict) else lanes
        if mode == "M1":
            if not isinstance(raw_lanes, list) or len(raw_lanes) != 1:
                raise AESError("LANE_COUNT", "M1 必須恰為單一 lane")
            if not isinstance(raw_lanes[0], dict):
                raise AESError("LANES_INVALID", "lane 必須是物件")
            if act.get("require_single_lane_reason") is True:
                reason = raw_lanes[0].get("single_lane_reason")
                if not isinstance(reason, str) or not reason.strip():
                    raise AESError("SINGLE_LANE_JUSTIFIED_REQUIRED",
                                   "M1 單 lane 必須提供單一 lane 理由 single_lane_reason")
            validate_lanes(raw_lanes, profile, ckrs_full=False)
        else:
            validate_lanes(raw_lanes, profile, ckrs_full=True)
        lane_list = lanes
    cb = None
    if ckrs_full and ckrs_binding is None:
        raise AESError("CKRS_BINDING_REQUIRED",
                       "已請求 CKRS full；必須提供 bind-ckrs-v050 產出的 v0.5 binding receipt")
    if ckrs_binding is not None:
        cb = _validate_ckrs_binding(ckrs_binding, gc, pl, mission)
    if mode == "M3" and hr is not None and hr.get("plan_available") is False:
        strict_native_claim = "BLOCKED_LIMITED_PORTABLE_FALLBACK"
    else:
        strict_native_claim = "NOT_REQUESTED" if hr is None else (
            "ELIGIBLE" if hr.get("plan_available") else "BLOCKED_LIMITED_PORTABLE_FALLBACK")
    receipt = {
        "schema_version": 1,
        "kind": "AES_ACTIVATION_RECEIPT",
        "ok": True,
        "status": "LOCAL_TEST_ENV_ONLY",
        "activation_id": "act-" + canonical_digest({
            "mission": mission, "mode": mode,
            "goal": gc["canonical_digest"] if gc else None,
            "plan": canonical_digest(pl) if pl else None,
            "host": canonical_digest(hr) if hr else None,
            "lanes": canonical_digest(lane_list) if lane_list is not None else None,
            "ckrs": canonical_digest(cb) if cb else None,
        })[:16],
        "mission_id": mission,
        "mode": mode,
        "profile": profile.get("profile"),
        "goal_digest": gc["canonical_digest"] if gc else None,
        "plan_digest": canonical_digest(pl) if pl else None,
        "lane_matrix_digest": canonical_digest(lane_list) if lane_list is not None else None,
        "host_capability_digest": canonical_digest(hr) if hr else None,
        "ckrs_binding_digest": canonical_digest(cb) if cb else None,
        "host_authenticity_verified": False,
        "strict_native_claim": strict_native_claim,
        "created_at": utcnow(),
    }
    return receipt


def route_mode(profile: dict, *, risk: str = "low", atomic: bool = False,
               need_full_research: bool = False, multi_slice: bool = False,
               evaluation: bool = False, host_receipt: dict | None = None) -> dict:
    """Profile-driven need/risk -> M0..M4 routing candidate (pure decision helper).

    Never upgrades a portable fallback to M2/M3 without a HostCapabilityReceipt.
    """
    if risk not in ("low", "medium", "high"):
        raise AESError("MODE_ROUTE_INVALID", "risk 必須是 low/medium/high")
    modes = set((profile.get("modes") or {}).keys())
    if not {"M0", "M1", "M2", "M3", "M4"} <= modes:
        raise AESError("MODE_ROUTE_INVALID", "profile 缺少 M0..M4")
    hr = None
    if host_receipt is not None:
        hr = _validate_host_receipt(host_receipt)
    plan_ok = bool(hr and hr.get("plan_available") is True)
    host_ok = hr is not None
    strict_blocked = False
    degraded = False
    if evaluation:
        mode = "M4"
        rationale = "evaluation/CEE isolation (DESCRIPTIVE_ONLY)"
        if not host_ok:
            degraded = True
            strict_blocked = True
            rationale += "; HostCapabilityReceipt absent -> BLOCKED for full M4"
    elif risk == "high" or need_full_research or multi_slice:
        if host_ok and plan_ok and (risk == "high" or need_full_research):
            mode = "M3"
            rationale = "high-risk/full need with HostCapabilityReceipt and native plan"
        elif host_ok and multi_slice and risk != "high" and not need_full_research:
            mode = "M2"
            rationale = "adaptive cross-core disjoint slices with HostCapabilityReceipt"
        else:
            mode = "M1"
            strict_blocked = True
            degraded = True
            rationale = ("BLOCKED_HOST_CAPABILITY: M2/M3 require HostCapabilityReceipt; "
                         "M3 additionally requires native plan; degraded to M1 portable LIMITED")
    elif atomic and risk == "low":
        mode = "M0"
        rationale = "low-risk atomic task: native direct (OUT_OF_STRICT_SCOPE)"
    else:
        mode = "M1"
        rationale = "default thin single-lane posthoc"
    return {"ok": True, "kind": "AES_MODE_ROUTE_DECISION", "mode": mode,
            "risk": risk, "atomic": bool(atomic), "need_full_research": bool(need_full_research),
            "multi_slice": bool(multi_slice), "evaluation": bool(evaluation),
            "host_receipt_present": host_ok, "host_plan_available": plan_ok,
            "strict_blocked": strict_blocked, "degraded": degraded,
            "rationale": rationale, "claim_ceiling": "LOCAL_TEST_ENV_ONLY"}
