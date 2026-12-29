"""AE-P2-02: B-line premise check, model-chain ruling and AES Tuned package.

This module produces a candidate decision package only.  It never changes the
active routing or authority; the package remains pending the Owner decision.
"""
from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..r21 import evaluation as ev
from ..r21.common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    is_hex64,
    sha256_file,
)

OFFICIAL_ROUTE = "direct_official_cli"
FALLBACK_ROUTE = "router_fallback"

BLINE_PREMISE_FIELDS = (
    "direct_official",
    "same_brief",
    "same_subject",
    "same_model_gate",
    "read_only_enforced",
    "paired_raw_present",
)

BLINE_REQUIRED_ROLES = (
    "task_receipt",
    "dual_run_diff",
    "brief",
    "direct_envelope",
    "direct_stdout",
    "direct_settings",
    "orca_envelope",
    "orca_stdout",
    "orca_exec_receipt",
    "orca_settings",
)

T02_CANONICAL_PREFIX = (
    "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T02/"
)
T02_ROLE_BY_LEAF = {
    "T02-TASK-RECEIPT.json": "task_receipt",
    "DUAL-RUN-DIFF.json": "dual_run_diff",
    "dual-run/run/brief.md": "brief",
    "seat2-cli/decision-envelope.json": "direct_envelope",
    "seat2-cli/seat2-direct.stdout.txt": "direct_stdout",
    "seat2-cli/claude-config/settings.json": "direct_settings",
    "seat2-orca/decision-envelope.json": "orca_envelope",
    "seat2-orca/stdout.txt": "orca_stdout",
    "seat2-orca/exec-receipt.json": "orca_exec_receipt",
    "seat2-orca/claude-config-155339667718/settings.json": "orca_settings",
}

PINNED_REVIEWER = {
    "harness": "Claude Code 2.1.314",
    "provider": "OpenCode Go anthropic endpoint",
    "model": "deepseek-v4.1-flash",
    "canonical_model": "deepseek/deepseek-v4.1-flash-1214",
    "tools": ["Read", "Glob", "Grep"],
    "label": "未簽章外審/異 harness 複核",
}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _arg_after(argv: list[Any], flag: str) -> Any:
    for i, val in enumerate(argv[:-1]):
        if str(val) == flag:
            return argv[i + 1]
    return None


def _load_bline_raw(raw_refs: Any, *, root: str | Path | None) -> tuple[dict[str, dict[str, Any]], list[str]]:
    errors: list[str] = []
    loaded: dict[str, dict[str, Any]] = {}
    if not isinstance(raw_refs, list) or not raw_refs:
        return loaded, ["BLINE_RAW_REFS_MISSING"]
    if root is None:
        return loaded, ["BLINE_RAW_REF_ROOT_REQUIRED"]
    rootp = Path(root).resolve()
    for ref in raw_refs:
        if not isinstance(ref, dict) or not ref.get("path") or not is_hex64(ref.get("sha256")):
            errors.append("BLINE_RAW_REF_INVALID")
            continue
        rel_text = str(ref["path"]).replace("\\", "/")
        rel_path = Path(rel_text)
        if rel_path.is_absolute() or ".." in Path(rel_text).parts or rel_text.startswith("/"):
            errors.append("BLINE_RAW_REF_PATH_UNCONFINED:" + rel_text)
            continue
        if not rel_text.startswith(T02_CANONICAL_PREFIX):
            errors.append("BLINE_RAW_REF_PATH_NOT_CANONICAL_T02:" + rel_text)
            continue
        leaf = rel_text[len(T02_CANONICAL_PREFIX):]
        server_role = T02_ROLE_BY_LEAF.get(leaf)
        if not server_role:
            errors.append("BLINE_RAW_REF_LEAF_NOT_CANONICAL_T02:" + leaf)
            continue
        if "role" in ref and ref.get("role") != server_role:
            errors.append("BLINE_RAW_REF_ROLE_MISMATCH:" + leaf)
            continue
        rp = (rootp / rel_text).resolve()
        try:
            rp.relative_to(rootp)
        except Exception:  # noqa: BLE001
            errors.append("BLINE_RAW_REF_PATH_UNCONFINED:" + rel_text)
            continue
        if not rp.is_file():
            errors.append("BLINE_RAW_REF_FILE_MISSING:" + str(ref.get("path")))
            continue
        actual_sha = sha256_file(rp)
        if actual_sha != ref.get("sha256"):
            errors.append("BLINE_RAW_REF_SHA_MISMATCH:" + str(ref.get("path")))
            continue
        posix = rp.as_posix()
        role = server_role
        if role in loaded:
            errors.append("BLINE_RAW_REF_DUPLICATE_ROLE:" + role)
            continue
        loaded[role] = {"path": rp, "sha256": actual_sha, "ref": ref, "posix": posix}
    for role in BLINE_REQUIRED_ROLES:
        if role not in loaded:
            errors.append("BLINE_RAW_ROLE_MISSING:" + role)
    return loaded, sorted(set(errors))


def _task_check_ok(task_receipt: dict[str, Any], check_id: str) -> bool:
    checks = task_receipt.get("checks")
    if not isinstance(checks, list):
        return False
    for chk in checks:
        if isinstance(chk, dict) and chk.get("id") == check_id:
            return chk.get("ok") is True
    return False


def _settings_read_only_ok(settings: dict[str, Any]) -> bool:
    if not isinstance(settings, dict):
        return False
    perms = settings.get("permissions") or {}
    allow = sorted(str(x) for x in (perms.get("allow") or []))
    deny = {str(x) for x in (perms.get("deny") or [])}
    required_deny = {"Edit", "Write", "NotebookEdit", "Bash", "WebFetch", "WebSearch"}
    if allow != ["Glob", "Grep", "Read"]:
        return False
    if not required_deny.issubset(deny):
        return False
    if perms.get("defaultMode") != "plan":
        return False
    if settings.get("model") != "deepseek-v4.1-flash":
        return False
    env = settings.get("env") or {}
    for key in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL",
                "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL",
                "CLAUDE_CODE_SUBAGENT_MODEL", "ANTHROPIC_SMALL_FAST_MODEL"):
        if env.get(key) != "deepseek-v4.1-flash":
            return False
    return True


def derive_bline_premises(
    raw_refs: list[dict[str, Any]],
    *,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Derive every B-line premise from the referenced raw T02 evidence."""
    premises = {f: False for f in BLINE_PREMISE_FIELDS}
    loaded, errors = _load_bline_raw(raw_refs, root=root)
    if errors:
        return {"ok": False, "premises": premises, "errors": errors,
                "raw_files_verified": False, "evidence": {}}
    try:
        task_receipt = _read_json(loaded["task_receipt"]["path"])
        diff = _read_json(loaded["dual_run_diff"]["path"])
        direct_env = _read_json(loaded["direct_envelope"]["path"])
        orca_env = _read_json(loaded["orca_envelope"]["path"])
        orca_exec = _read_json(loaded["orca_exec_receipt"]["path"])
        direct_settings = _read_json(loaded["direct_settings"]["path"])
        orca_settings = _read_json(loaded["orca_settings"]["path"])
        direct_stdout_obj = _read_json(loaded["direct_stdout"]["path"])
        orca_stdout_obj = _read_json(loaded["orca_stdout"]["path"])
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "premises": premises,
                "errors": [f"BLINE_RAW_UNREADABLE:{type(exc).__name__}:{exc}"],
                "raw_files_verified": False, "evidence": {}}

    direct_binding = direct_env.get("binding") or {}
    orca_binding = orca_env.get("binding") or {}
    direct_raw = direct_env.get("raw") or {}
    orca_raw = orca_env.get("raw") or {}
    diff_bindings = diff.get("bindings") or {}
    direct_decision = direct_env.get("decision") or {}
    orca_decision = orca_env.get("decision") or {}
    direct_argv = direct_raw.get("argv") or []
    orca_argv = orca_exec.get("argv_non_secret") or []

    brief_sha = loaded["brief"]["sha256"]
    direct_stdout_sha = loaded["direct_stdout"]["sha256"]
    orca_stdout_sha = loaded["orca_stdout"]["sha256"]

    try:
        argv_brief = _arg_after(direct_argv, "--append-system-prompt-file")
        direct_argv_brief_ok = bool(
            argv_brief and Path(str(argv_brief)).resolve() == loaded["brief"]["path"].resolve()
        )
    except Exception:  # noqa: BLE001
        direct_argv_brief_ok = False
    premises["direct_official"] = bool(
        direct_env.get("status") == "VALID"
        and not direct_env.get("errors")
        and direct_env.get("route") == "direct_cli"
        and _task_check_ok(task_receipt, "contract_direct_cli_official_orca_presentation")
        and task_receipt.get("official_route") == "direct_cli"
        and task_receipt.get("orca_role") == "presentation_and_dispatch_only"
        and orca_env.get("route") == "orca_terminal"
        and direct_decision.get("model") == "deepseek-v4.1-flash"
        and orca_decision.get("model") == "deepseek-v4.1-flash"
        and "-ReadOnly" in [str(x) for x in direct_argv]
        and _arg_after(direct_argv, "--tools") == "Read,Glob,Grep"
        and _arg_after(direct_argv, "--model") == "deepseek-v4.1-flash"
        and any("claude-seat2.ps1" in str(x) for x in direct_argv)
        and direct_argv_brief_ok
    )

    task_brief_detail = None
    for chk in (task_receipt.get("checks") or []):
        if isinstance(chk, dict) and chk.get("id") == "same_brief_for_both_routes":
            task_brief_detail = chk.get("detail") or {}
    try:
        orca_argv_brief = _arg_after(orca_argv, "--append-system-prompt-file")
        orca_argv_brief_ok = bool(
            orca_argv_brief and Path(str(orca_argv_brief)).resolve() == loaded["brief"]["path"].resolve()
        )
    except Exception:  # noqa: BLE001
        orca_argv_brief_ok = False
    d_brief = direct_binding.get("brief_sha256")
    o_brief = orca_binding.get("brief_sha256")
    premises["same_brief"] = bool(
        is_hex64(d_brief)
        and d_brief == o_brief == diff_bindings.get("brief_sha256")
        == task_receipt.get("brief_sha256") == brief_sha
        and diff_bindings.get("same_brief_sha256") is True
        and _task_check_ok(task_receipt, "same_brief_for_both_routes")
        and isinstance(task_brief_detail, dict)
        and task_brief_detail.get("direct") == task_brief_detail.get("orca") == brief_sha
        and direct_argv_brief_ok and orca_argv_brief_ok
    )

    d_subject = direct_binding.get("subject_sha256")
    o_subject = orca_binding.get("subject_sha256")
    premises["same_subject"] = bool(
        is_hex64(d_subject)
        and d_subject == o_subject == diff_bindings.get("subject_sha256")
        == task_receipt.get("subject_sha256")
        == direct_decision.get("subject_sha256")
        == orca_decision.get("subject_sha256")
        and diff_bindings.get("same_subject_sha256") is True
        and _task_check_ok(task_receipt, "same_subject_for_both_routes")
    )

    direct_stdout_models = sorted(str(k) for k in (direct_stdout_obj.get("modelUsage") or {}).keys())
    orca_stdout_models = sorted(str(k) for k in (orca_stdout_obj.get("modelUsage") or {}).keys())
    premises["same_model_gate"] = bool(
        direct_decision.get("model") == orca_decision.get("model") == "deepseek-v4.1-flash"
        and direct_binding.get("model_expected") == orca_binding.get("model_expected") == "deepseek-v4.1-flash"
        and direct_binding.get("model_canonical_expected") == orca_binding.get("model_canonical_expected")
        == "deepseek/deepseek-v4.1-flash-1214"
        and direct_binding.get("model_gate_pass") is True
        and orca_binding.get("model_gate_pass") is True
        and direct_binding.get("same_model_bounded") is True
        and orca_binding.get("same_model_bounded") is True
        and direct_binding.get("model_usage_keys") == ["deepseek-v4.1-flash"]
        and orca_binding.get("model_usage_keys") == ["deepseek-v4.1-flash"]
        and direct_raw.get("claude_model_usage_keys") == ["deepseek-v4.1-flash"]
        and orca_raw.get("claude_model_usage_keys") == ["deepseek-v4.1-flash"]
        and direct_stdout_models == ["deepseek-v4.1-flash"]
        and orca_stdout_models == ["deepseek-v4.1-flash"]
        and diff_bindings.get("same_model_gate") is True
        and diff_bindings.get("model_usage_keys_direct") == ["deepseek-v4.1-flash"]
        and diff_bindings.get("model_usage_keys_orca") == ["deepseek-v4.1-flash"]
        and _task_check_ok(task_receipt, "model_hard_gate_both_routes")
    )

    def _ro_env_ok(env: dict[str, Any], settings: dict[str, Any],
                   settings_sha: str, argv_ok: bool) -> bool:
        ro = (env.get("binding") or {}).get("read_only_evidence") or {}
        prof = ro.get("profile_checks") or {}
        return bool(
            _settings_read_only_ok(settings)
            and prof.get("default_mode_plan") is True
            and prof.get("allow_read_only") is True
            and prof.get("deny_write_shell_net_agents") is True
            and prof.get("settings_sha256") == settings_sha
            and ro.get("run_dir_tree_unchanged") is True
            and ro.get("run_dir_file_count_before") == ro.get("run_dir_file_count_after")
            and ro.get("not_prompt_only") is True
            and argv_ok
        )

    direct_argv_ro = bool(
        "-ReadOnly" in [str(x) for x in direct_argv]
        and _arg_after(direct_argv, "--tools") == "Read,Glob,Grep"
        and _arg_after(direct_argv, "--model") == "deepseek-v4.1-flash"
    )
    orca_argv_ro = bool(
        "-ReadOnly" in [str(x) for x in orca_argv]
        and _arg_after(orca_argv, "--tools") == "Read,Glob,Grep"
        and _arg_after(orca_argv, "--model") == "deepseek-v4.1-flash"
        and any("claude-seat2.ps1" in str(x) for x in orca_argv)
    )
    premises["read_only_enforced"] = bool(
        _ro_env_ok(direct_env, direct_settings, loaded["direct_settings"]["sha256"], direct_argv_ro)
        and _ro_env_ok(orca_env, orca_settings, loaded["orca_settings"]["sha256"], orca_argv_ro)
        and isinstance(direct_stdout_obj.get("permission_denials"), list)
        and len(direct_stdout_obj.get("permission_denials") or []) == 0
        and isinstance(orca_stdout_obj.get("permission_denials"), list)
        and len(orca_stdout_obj.get("permission_denials") or []) == 0
        and direct_decision.get("read_only") is True
        and orca_decision.get("read_only") is True
        and _task_check_ok(task_receipt, "read_only_enforced_by_tools_not_prompt")
    )

    task_evidence = task_receipt.get("evidence") or {}

    def _task_evidence_sha(key: str) -> str | None:
        item = task_evidence.get(key)
        return item.get("sha256") if isinstance(item, dict) else None

    premises["paired_raw_present"] = bool(
        direct_env.get("status") == "VALID" and not direct_env.get("errors")
        and orca_env.get("status") == "VALID" and not orca_env.get("errors")
        and direct_env.get("route") == "direct_cli"
        and orca_env.get("route") == "orca_terminal"
        and direct_raw.get("stdout_sha256") == direct_stdout_sha
        and orca_raw.get("stdout_sha256") == orca_stdout_sha
        and orca_exec.get("stdout_sha256") == orca_stdout_sha
        and orca_exec.get("stderr_sha256") == orca_raw.get("stderr_sha256")
        and orca_exec.get("brief_sha256") == brief_sha
        and orca_exec.get("exit_code") == 0
        and direct_raw.get("exit_code") == 0
        and _task_evidence_sha("direct_envelope") == loaded["direct_envelope"]["sha256"]
        and _task_evidence_sha("orca_envelope") == loaded["orca_envelope"]["sha256"]
        and _task_evidence_sha("diff") == loaded["dual_run_diff"]["sha256"]
        and diff.get("decision_digest_direct") == direct_env.get("decision_digest")
        and diff.get("decision_digest_orca") == orca_env.get("decision_digest")
        and (diff.get("statuses") or {}).get("direct") == "VALID"
        and (diff.get("statuses") or {}).get("orca") == "VALID"
        and (diff.get("overall") or {}).get("equal") is True
        and _task_check_ok(task_receipt, "direct_cli_envelope_valid")
        and _task_check_ok(task_receipt, "orca_terminal_envelope_valid")
        and _task_check_ok(task_receipt, "dual_run_diff_recorded")
    )

    premises_ok = all(premises.values())
    for field, value in premises.items():
        if not value:
            errors.append("BLINE_PREMISE_NOT_MET:" + field)
    return {
        "ok": premises_ok and not errors,
        "premises": premises,
        "errors": sorted(set(errors)),
        "raw_files_verified": True,
        "raw_file_sha256": {role: item["sha256"] for role, item in sorted(loaded.items())},
        "evidence": {
            "brief_sha256": brief_sha,
            "subject_sha256": d_subject,
            "model_expected": direct_binding.get("model_expected"),
            "direct_stdout_sha256": direct_stdout_sha,
            "orca_stdout_sha256": orca_stdout_sha,
        },
    }


def verify_bline_closure(doc: dict[str, Any], *, root: str | Path | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(doc, dict) or doc.get("kind") != "AES_BLINE_VALIDATION_CLOSURE":
        return {"ok": False, "errors": ["BLINE_CLOSURE_KIND_INVALID"],
                "derived_premises": {f: False for f in BLINE_PREMISE_FIELDS}}
    if not isinstance(doc.get("closure_digest"), str) or len(doc.get("closure_digest") or "") != 64:
        errors.append("BLINE_FIELD_MISSING:closure_digest")
    body = {k: v for k, v in doc.items() if k != "closure_digest"}
    if doc.get("closure_digest") != canonical_digest(body):
        errors.append("BLINE_CLOSURE_DIGEST_MISMATCH")
    if doc.get("status") != "CLOSED_TEST_ENV_ONLY":
        errors.append("BLINE_NOT_CLOSED")
    if doc.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("BLINE_CEILING_INVALID")

    derived = derive_bline_premises(doc.get("raw_refs") or [], root=root)
    errors.extend(derived.get("errors") or [])
    derived_premises = derived.get("premises") or {f: False for f in BLINE_PREMISE_FIELDS}
    for field in BLINE_PREMISE_FIELDS:
        declared = doc.get(field)
        actual = bool(derived_premises.get(field))
        if declared is not True:
            errors.append("BLINE_PREMISE_NOT_MET:" + field)
        if declared is not actual:
            errors.append("BLINE_PREMISE_DECLARED_CONTRADICTS_RAW:" + field)
        if not actual:
            errors.append("BLINE_PREMISE_NOT_MET:" + field)
    supplemental = doc.get("supplemental_validation") or {}
    if not isinstance(supplemental, dict):
        errors.append("BLINE_SUPPLEMENTAL_VALIDATION_MISSING")
        supplemental = {}
    if supplemental.get("ok") is not True or not derived.get("ok"):
        errors.append("BLINE_SUPPLEMENTAL_VALIDATION_MISSING")
    if supplemental.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("BLINE_SUPPLEMENTAL_CEILING_INVALID")
    if supplemental.get("paired_eval_claim_scope") != "DESCRIPTIVE_ONLY":
        errors.append("BLINE_PAIRED_EVAL_SCOPE_INVALID")
    if supplemental.get("independent_review_required") is not True:
        errors.append("BLINE_INDEPENDENT_REVIEW_FLAG_MISSING")
    for field in BLINE_PREMISE_FIELDS:
        if field in supplemental and supplemental.get(field) is not derived_premises.get(field):
            errors.append("BLINE_SUPPLEMENTAL_PREMISE_CONTRADICTS_RAW:" + field)
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "derived_premises": derived_premises,
        "raw_files_verified": bool(derived.get("raw_files_verified")),
        "premise_evidence": derived.get("evidence") or {},
    }


def capability_matrix(model_entry: dict[str, Any], *,
                      provider_caps: list[str],
                      harness_caps: list[str],
                      policy_caps: list[str],
                      health_caps: list[str],
                      task_need: list[str]) -> dict[str, Any]:
    """capability = task_need ∩ model ∩ provider ∩ harness ∩ policy ∩ health."""
    caps = model_entry.get("capabilities") or {}
    model_caps: list[str] = []
    if (caps.get("tools") or {}).get("supported") is True:
        model_caps.append("tool_calls")
    if caps.get("structured_output") is True:
        model_caps.append("structured_output")
    if (caps.get("reasoning") or {}).get("supported") is True:
        model_caps.append("reasoning")
    if "text" in ((model_entry.get("modalities") or {}).get("input") or []):
        model_caps.append("text")
    adm = ev.capability_admission(
        task_need,
        model=model_caps,
        provider=provider_caps,
        harness=harness_caps,
        policy=policy_caps,
        health=health_caps,
    )
    unverified = ["parallel", "code_mode"]
    adm["model_declared_caps"] = sorted(model_caps)
    adm["unverified_not_claimed"] = unverified
    adm["explicitly_not_admitted"] = sorted(
        set(unverified) | (set(task_need) - set(adm.get("effective") or []))
    )
    adm["task_need"] = sorted(task_need)
    adm["claim_ceiling"] = CLAIM_CEILING
    return adm


def reasoning_decision(task: dict[str, Any], *, matrix: dict[str, Any],
                       policy: dict[str, Any] | None = None) -> dict[str, Any]:
    """Task-policy reasoning tier; high/max is not permanent by default."""
    if not isinstance(matrix, dict) or matrix.get("admitted") is not True:
        return {
            "ok": False, "error_code": "NO_ADMITTED_ROUTE",
            "reason": "CAPABILITY_MATRIX_NOT_ADMITTED",
            "claim_ceiling": CLAIM_CEILING,
        }
    default = str((policy or {}).get("default_effort") or "medium")
    if default not in ("low", "medium", "high", "max"):
        default = "medium"
    requested = str(task.get("requested_effort") or task.get("effort_policy") or default)
    reasons = ["ALL_LAYERS_ADMITTED"]
    effort = requested
    if requested == "max" and not task.get("policy_requires_max"):
        effort = "high" if task.get("policy_requires_high") else default
        reasons.append("MAX_REQUIRES_TASK_POLICY")
    elif requested == "high" and not task.get("policy_requires_high"):
        effort = default
        reasons.append("HIGH_NOT_PERMANENT_WITHOUT_TASK_POLICY")
    return {
        "ok": True,
        "kind": "AES_P2_REASONING_DECISION",
        "chosen_effort": effort,
        "requested_effort": requested,
        "default_effort": default,
        "permanent_high": False,
        "task_policy_requires_high": bool(task.get("policy_requires_high")),
        "task_policy_requires_max": bool(task.get("policy_requires_max")),
        "reason": "+".join(reasons),
        "claim_scope": "DESCRIPTIVE_ONLY",
        "claim_ceiling": CLAIM_CEILING,
    }


def make_paired_eval(
    tasks: list[dict[str, Any]],
    observations: dict[str, list[dict[str, Any]]],
    *,
    seed: int,
    repo_snapshot_digest: str,
) -> dict[str, Any]:
    """Freeze protocol then score paired observations (descriptive only)."""
    if set(observations) != {"direct", "router"}:
        raise R21Error("PAIRED_ROUTES_REQUIRED", "need direct and router observations")
    protocol = ev.freeze_ab_protocol(
        tasks, seed=seed, repo_snapshot_digest=repo_snapshot_digest)
    score = ev.score_ab(protocol, observations, tasks=tasks)
    # The r21 score_ab helper emits legacy route-decision-shaped fields.  In
    # the P2 descriptive evaluation they are explicitly NOT routing authority.
    score["legacy_route_chosen_field"] = score.get("route_chosen")
    score["legacy_fallback_retained_until_parity_field"] = score.get(
        "fallback_retained_until_parity")
    score["route_chosen"] = "NOT_A_ROUTING_DECISION_DESCRIPTIVE_ONLY"
    score["fallback_retained_until_parity"] = None
    score["routing_authority"] = "NONE_ACTIVE_ROUTING_UNCHANGED"
    direct_by_id = {str(o.get("task_id")): o for o in observations.get("direct", [])}
    router_by_id = {str(o.get("task_id")): o for o in observations.get("router", [])}
    paired_rows = []
    for t in tasks:
        tid = str(t.get("task_id"))
        d = direct_by_id.get(tid)
        r = router_by_id.get(tid)
        if not d or not r:
            paired_rows.append({"task_id": tid, "complete": False})
            continue
        paired_rows.append({
            "task_id": tid,
            "complete": True,
            "wall_delta_s": round(float(r.get("wall_s", 0)) - float(d.get("wall_s", 0)), 6),
            "turns_delta": int(r.get("turns", 0)) - int(d.get("turns", 0)),
            "prompt_token_delta": int(r.get("prompt_tokens", 0)) - int(d.get("prompt_tokens", 0)),
            "cached_token_delta": int(r.get("cached_tokens", 0)) - int(d.get("cached_tokens", 0)),
            "completion_token_delta": int(r.get("completion_tokens", 0)) - int(d.get("completion_tokens", 0)),
            "correct_equal": bool(d.get("correct")) == bool(r.get("correct")),
            "false_completion_equal": bool(d.get("false_completion")) == bool(r.get("false_completion")),
        })
    complete = [x for x in paired_rows if x.get("complete")]

    def _summary(key: str) -> dict[str, Any]:
        vals = [float(x[key]) for x in complete]
        if not vals:
            return {"n": 0, "mean": None, "min": None, "max": None}
        return {"n": len(vals), "mean": round(sum(vals) / len(vals), 6),
                "min": min(vals), "max": max(vals)}

    score["paired_analysis"] = {
        "paired_tasks": paired_rows,
        "n_pairs": len(complete),
        "summary": {
            "wall_delta_s": _summary("wall_delta_s"),
            "turns_delta": _summary("turns_delta"),
            "prompt_token_delta": _summary("prompt_token_delta"),
            "cached_token_delta": _summary("cached_token_delta"),
            "completion_token_delta": _summary("completion_token_delta"),
        },
        "interval_note": "MIN_MAX_RANGE_ON_OBSERVED_PAIRS_DESCRIPTIVE_NOT_SIGNIFICANCE",
        "causal_claim": False,
    }
    score["paired_eval_digest"] = canonical_digest(score)
    return {
        "protocol": protocol,
        "score": score,
        "inputs": {
            "tasks": copy.deepcopy(tasks),
            "observations": copy.deepcopy(observations),
            "seed": seed,
            "repo_snapshot_digest": repo_snapshot_digest,
        },
    }


def build_paired_eval_from_raw_refs(
    raw_refs: list[dict[str, Any]],
    *,
    root: str | Path,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Derive paired observations from the canonical raw T02 stdout files."""
    loaded, errors = _load_bline_raw(raw_refs, root=root)
    if errors:
        raise R21Error("PAIRED_RAW_T02_BINDING_INVALID", ",".join(errors))
    try:
        direct = _read_json(loaded["direct_stdout"]["path"])
        orca = _read_json(loaded["orca_stdout"]["path"])
    except Exception as exc:  # noqa: BLE001
        raise R21Error("PAIRED_RAW_T02_UNREADABLE", str(exc)) from exc

    def _obs(rec: dict[str, Any], task_id: str = "checker-task") -> dict[str, Any]:
        u = rec.get("usage") or {}
        return {
            "task_id": task_id,
            "correct": rec.get("subtype") == "success",
            "false_completion": False,
            "wall_s": round(float(rec.get("duration_ms") or 0) / 1000.0, 3),
            "turns": int(rec.get("num_turns") or 0),
            "tool_error": False,
            "prompt_tokens": int(u.get("input_tokens") or 0),
            "cached_tokens": int(u.get("cache_read_input_tokens") or 0),
            "completion_tokens": int(u.get("output_tokens") or 0),
        }

    tasks = [{"task_id": "checker-task", "need": ["read", "structured_output"]}]
    paired = make_paired_eval(
        tasks, {"direct": [_obs(direct)], "router": [_obs(orca)]},
        seed=seed,
        repo_snapshot_digest=sha256_file(loaded["dual_run_diff"]["path"]))
    paired["source_refs"] = copy.deepcopy(raw_refs)
    paired["raw_t02_stdout_sha256"] = {
        "direct": loaded["direct_stdout"]["sha256"],
        "router": loaded["orca_stdout"]["sha256"],
    }
    return paired


def _find_p2_evidence_dir(base: Path) -> Path | None:
    for cand in (base / "AES/evidence/p2", base / "evidence/p2"):
        if cand.is_dir():
            return cand
    return None


def _read_json_obj(path: Path) -> dict[str, Any] | None:
    try:
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None
    return obj if isinstance(obj, dict) else None


def _bind_tuned_evidence(
    pkg: dict[str, Any],
    *,
    root: str | Path | None,
    bline_root: str | Path | None = None,
) -> list[str]:
    """Bind provider pin and capability inputs to pinned evidence files.

    Card21 R1-A1 patch: provider_pin.observed_receipt_sha256 and
    capability_inputs model/provider/harness values must resolve to the
    evidence files under AES/evidence/p2, not merely be checksum-shaped.
    """
    errors: list[str] = []
    base = Path(bline_root if bline_root is not None else root or "").resolve()
    ev = _find_p2_evidence_dir(base)
    if ev is None:
        return ["TUNED_EVIDENCE_ROOT_MISSING"]
    pp_path = ev / "PROVIDER-PIN.json"
    me_path = ev / "MODEL-ENTRY.json"
    hr_path = ev / "HARNESS-READONLY.json"
    dr_path = ev / "DIRECT-REVIEW-HARNESS.json"
    for p in (pp_path, me_path, hr_path, dr_path):
        if not p.is_file():
            errors.append("TUNED_EVIDENCE_FILE_MISSING:" + p.name)
    if errors:
        return errors
    pp = _read_json_obj(pp_path) or {}
    me = _read_json_obj(me_path) or {}
    hr = _read_json_obj(hr_path) or {}
    dr = _read_json_obj(dr_path) or {}
    if pp.get("claim_ceiling") != CLAIM_CEILING or hr.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("TUNED_EVIDENCE_CLAIM_CEILING_INVALID")
    if hr.get("registration_digest") != dr.get("registration_digest"):
        errors.append("TUNED_HARNESS_REGISTRATION_MISMATCH")
    src_ref = pp.get("source_ref")
    src_sha = pp.get("source_sha256")
    if not isinstance(src_ref, str) or not src_ref.strip():
        errors.append("PROVIDER_PIN_SOURCE_REF_MISSING")
    else:
        src_path = (base / src_ref).resolve()
        try:
            src_path.relative_to(base)
        except Exception:  # noqa: BLE001
            errors.append("PROVIDER_PIN_SOURCE_REF_UNCONFINED")
        else:
            if not src_path.is_file():
                errors.append("PROVIDER_PIN_SOURCE_REF_MISSING_FILE")
            elif sha256_file(src_path) != src_sha:
                errors.append("PROVIDER_PIN_SOURCE_SHA_MISMATCH")
    me_sha = sha256_file(me_path)
    p = pkg.get("provider_pin") if isinstance(pkg.get("provider_pin"), dict) else {}
    if p.get("source_ref") not in (None, pp.get("source_ref")):
        errors.append("PROVIDER_PIN_SOURCE_REF_MISMATCH")
    if p.get("source_sha256") not in (None, pp.get("source_sha256")):
        errors.append("PROVIDER_PIN_SOURCE_SHA_FIELD_MISMATCH")
    for key in ("provider_id", "endpoint", "model_id", "canonical_model_id"):
        if p.get(key) != pp.get(key):
            errors.append("PROVIDER_PIN_MISMATCH:" + key)
    if p.get("observed_receipt_sha256") != pp.get("receipt_sha256"):
        errors.append("PROVIDER_PIN_OBSERVED_SHA_MISMATCH")
    if p.get("observed_receipt_sha256") != me_sha:
        errors.append("PROVIDER_PIN_MODEL_ENTRY_SHA_MISMATCH")
    if p.get("model_release_date") != me.get("release_date"):
        errors.append("PROVIDER_PIN_RELEASE_DATE_MISMATCH")
    if p.get("provider_observed") is not True:
        errors.append("PROVIDER_PIN_OBSERVED_FLAG_INVALID")
    ci = pkg.get("capability_inputs") if isinstance(pkg.get("capability_inputs"), dict) else {}
    if not isinstance(ci.get("model_entry"), dict) or \
            canonical_digest(ci.get("model_entry")) != canonical_digest(me):
        errors.append("CAPABILITY_MODEL_ENTRY_NOT_EVIDENCE_BOUND")
    if sorted(ci.get("provider_caps") or []) != sorted(pp.get("capabilities") or []):
        errors.append("CAPABILITY_PROVIDER_CAPS_NOT_EVIDENCE_BOUND")
    if sorted(ci.get("harness_caps") or []) != sorted(hr.get("capabilities") or []):
        errors.append("CAPABILITY_HARNESS_CAPS_NOT_EVIDENCE_BOUND")
    harness = ci.get("harness") if isinstance(ci.get("harness"), dict) else {}
    if harness.get("harness") != hr.get("harness") or \
            harness.get("registration_digest") != hr.get("registration_digest") or \
            harness.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("CAPABILITY_HARNESS_NOT_EVIDENCE_BOUND")
    return sorted(set(errors))


def build_tuned_package(
    *,
    bline_closure: dict[str, Any],
    model_entry: dict[str, Any],
    provider: dict[str, Any],
    harness: dict[str, Any],
    policy_caps: list[str],
    task_need: list[str],
    health_caps: list[str],
    paired_eval: dict[str, Any],
    rollback: dict[str, Any],
    reasoning_policy: dict[str, Any],
    root: str | Path | None = None,
    reasoning_task: dict[str, Any] | None = None,
    subject_digest: str | None = None,
) -> dict[str, Any]:
    """Build the candidate AES Tuned package; never switches active routing."""
    premise = verify_bline_closure(bline_closure, root=root)
    errors: list[str] = list(premise["errors"])
    cap = capability_matrix(
        model_entry, provider_caps=provider.get("capabilities") or [],
        harness_caps=harness.get("capabilities") or [],
        policy_caps=policy_caps, health_caps=health_caps, task_need=task_need)
    if not cap.get("admitted"):
        errors.append("CAPABILITY_ADMISSION_INTERSECTION_NOT_ADMITTED")
    score = (paired_eval or {}).get("score") or {}
    if not score:
        errors.append("PAIRED_EVAL_REQUIRED")
    elif score.get("claim_scope") != "DESCRIPTIVE_ONLY":
        errors.append("PAIRED_EVAL_CLAIM_SCOPE_INVALID")
    baseline = score.get("baseline") or {}
    if "mean_turns" not in baseline or "tokens" not in baseline:
        errors.append("PAIRED_EVAL_MISSING_DATA")
    for field in ("provider_id", "endpoint", "model_id", "canonical_model_id"):
        if not provider.get(field):
            errors.append("PROVIDER_PIN_MISSING:" + field)
    if model_entry.get("id") != provider.get("model_id") or \
            model_entry.get("canonical_id") != provider.get("canonical_model_id"):
        errors.append("PROVIDER_MODEL_PIN_MISMATCH")
    if not provider.get("receipt_sha256"):
        errors.append("PROVIDER_OBSERVATION_RECEIPT_REQUIRED")
    if rollback.get("reversible") is not True or rollback.get("router_preserved") is not True:
        errors.append("ROLLBACK_PLAN_INVALID")
    if rollback.get("credential_migration") is not False:
        errors.append("CREDENTIAL_MIGRATION_FORBIDDEN")
    if reasoning_policy.get("permanent_high") is not False:
        errors.append("PERMANENT_HIGH_FORBIDDEN")
    if reasoning_policy.get("default") not in ("low", "medium", "high", "max"):
        errors.append("REASONING_DEFAULT_INVALID")
    if not is_hex64(subject_digest):
        errors.append("SUBJECT_DIGEST_REQUIRED")
    reasoning_example = None
    if cap.get("admitted") is True:
        reasoning_example = reasoning_decision(
            reasoning_task or {"need": task_need},
            matrix=cap,
            policy={"default_effort": reasoning_policy.get("default") or "medium"},
        )
        if not reasoning_example.get("ok"):
            errors.append("REASONING_POLICY_NOT_ADMITTED")
    pkg = {
        "schema_version": 1,
        "kind": "AES_TUNED_PACKAGE_V1",
        "status": ("CANDIDATE_PENDING_OWNER_ACCEPTANCE" if not errors
                   else ("PREMISE_MISSING" if premise["errors"] else "CANDIDATE_BUILD_ERRORS")),
        "official_route": OFFICIAL_ROUTE,
        "fallback_route": FALLBACK_ROUTE,
        "router_role": "FALLBACK_ONLY",
        "active_routing_changed": False,
        "authority_changed": False,
        "owner_acceptance": "PENDING",
        "formal_qualification_claimed": False,
        "provider_pin": {
            "provider_id": provider.get("provider_id"),
            "endpoint": provider.get("endpoint"),
            "model_id": provider.get("model_id"),
            "canonical_model_id": provider.get("canonical_model_id"),
            "model_release_date": model_entry.get("release_date"),
            "provider_observed": bool(provider.get("receipt_sha256")),
            "observed_receipt_sha256": provider.get("receipt_sha256"),
            "source_ref": provider.get("source_ref"),
            "source_sha256": provider.get("source_sha256"),
        },
        "capability_admission": cap,
        "reasoning_policy": reasoning_policy,
        "reasoning_decision_example": reasoning_example,
        "paired_eval": paired_eval,
        "rollback": rollback,
        "bline_closure_digest": bline_closure.get("closure_digest"),
        "bline_closure": copy.deepcopy(bline_closure),
        "bline_derived_premises": premise.get("derived_premises"),
        "subject_digest": subject_digest,
        "capability_inputs": {
            "model_entry": copy.deepcopy(model_entry),
            "provider_caps": list(provider.get("capabilities") or []),
            "harness": copy.deepcopy(harness),
            "harness_caps": list(harness.get("capabilities") or []),
            "policy_caps": list(policy_caps),
            "task_need": list(task_need),
            "health_caps": list(health_caps),
        },
        "independent_review": None,
        "independent_review_status": "PENDING_INDEPENDENT_REVIEW",
        "errors": sorted(set(errors)),
        "ok": not errors,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "limitations": [
            "Model evaluation is descriptive only, not formal qualification.",
            "Active routing/authority is NOT switched by this package.",
            "parallel/code_mode are unverified and not admitted.",
            "Paired eval intervals are observed min/max, not statistical significance.",
        ],
    }
    if root is not None:
        ev = _find_p2_evidence_dir(Path(root).resolve())
        if ev is not None:
            pp = _read_json_obj(ev / "PROVIDER-PIN.json") or {}
            if not pkg["provider_pin"].get("source_ref"):
                pkg["provider_pin"]["source_ref"] = pp.get("source_ref")
            if not pkg["provider_pin"].get("source_sha256"):
                pkg["provider_pin"]["source_sha256"] = pp.get("source_sha256")
        bind_errors = _bind_tuned_evidence(pkg, root=root)
        if bind_errors:
            errors.extend(bind_errors)
            pkg["errors"] = sorted(set(errors))
            pkg["ok"] = False
            pkg["status"] = ("PREMISE_MISSING" if premise["errors"]
                             else "CANDIDATE_BUILD_ERRORS")
    pkg["package_digest"] = canonical_digest(pkg)
    return pkg


def _rel_to_root(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except Exception:  # noqa: BLE001
        return path.resolve().as_posix()


def _resolve_under_root(root: Path, ref: str) -> Path | None:
    if not isinstance(ref, str) or not ref.strip():
        return None
    p = Path(ref)
    cand = p.resolve() if p.is_absolute() else (root / p).resolve()
    try:
        cand.relative_to(root.resolve())
    except Exception:  # noqa: BLE001
        return None
    return cand


def _decision_from_raw(raw_obj: dict[str, Any]) -> dict[str, Any] | None:
    result = raw_obj.get("result")
    if isinstance(result, str):
        try:
            result = json.loads(result)
        except Exception:  # noqa: BLE001
            return None
    return result if isinstance(result, dict) else None


def _review_model_usage_ok(raw_obj: dict[str, Any]) -> bool:
    model_usage = raw_obj.get("modelUsage")
    if not isinstance(model_usage, dict) or not model_usage:
        return False
    return sorted(str(k) for k in model_usage.keys()) == [PINNED_REVIEWER["model"]]


def build_independent_review_receipt(
    pkg: dict[str, Any],
    *,
    review_record_path: str | Path,
    root: str | Path,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Build a sealed unsigned receipt from the raw external review artifacts."""
    rootp = Path(root).resolve()
    rec_path = Path(review_record_path)
    if not rec_path.is_absolute():
        rec_path = rootp / rec_path
    if not rec_path.is_file():
        raise R21Error("EXTERNAL_REVIEW_RECORD_MISSING", str(rec_path))
    rec = _read_json(rec_path)
    verdict = rec.get("verdict") or {}
    if verdict.get("decision") != "PASS":
        raise R21Error("EXTERNAL_REVIEW_RECORD_NOT_PASS", str(verdict.get("decision")))
    blocking = sum(1 for f in (verdict.get("findings") or [])
                   if isinstance(f, dict) and f.get("severity") == "blocking")
    if blocking != 0:
        raise R21Error("EXTERNAL_REVIEW_BLOCKING_FINDINGS", str(blocking))
    latest = rec.get("latest_verdict_round")
    if not isinstance(latest, int) or latest < 1:
        raise R21Error("EXTERNAL_REVIEW_ROUND_INVALID", "latest_verdict_round missing")
    row = next((r for r in (rec.get("rounds") or [])
                if isinstance(r, dict) and r.get("round") == latest), None)
    if not isinstance(row, dict):
        raise R21Error("EXTERNAL_REVIEW_ROUND_ROW_MISSING", "raw round row missing")
    raw_ref_aes = row.get("raw_stdout_ref")
    if not isinstance(raw_ref_aes, str) or not raw_ref_aes.strip():
        raise R21Error("EXTERNAL_REVIEW_RAW_REF_MISSING", "raw_stdout_ref missing")
    raw_path = Path(raw_ref_aes)
    if not raw_path.is_absolute():
        raw_path = rootp / "AES" / raw_path
    if not raw_path.is_file():
        raise R21Error("EXTERNAL_REVIEW_RAW_MISSING", str(raw_path))
    raw_sha = sha256_file(raw_path)
    if raw_sha != row.get("raw_stdout_sha256"):
        raise R21Error("EXTERNAL_REVIEW_RAW_SHA_MISMATCH", "raw stdout hash mismatch")
    raw_obj = _read_json(raw_path)
    decision = _decision_from_raw(raw_obj)
    if not isinstance(decision, dict) or decision.get("decision") != "PASS":
        raise R21Error("EXTERNAL_REVIEW_RAW_NOT_PASS", "raw review decision is not PASS")
    raw_blocking = sum(1 for f in (decision.get("findings") or [])
                       if isinstance(f, dict) and f.get("severity") == "blocking")
    if raw_blocking != 0:
        raise R21Error("EXTERNAL_REVIEW_RAW_BLOCKING_FINDINGS", str(raw_blocking))
    if not _review_model_usage_ok(raw_obj):
        raise R21Error("EXTERNAL_REVIEW_REVIEWER_MODEL_MISMATCH", "raw modelUsage not pinned")
    if int(raw_obj.get("num_turns") or 0) < 1:
        raise R21Error("EXTERNAL_REVIEW_TURNS_MISSING", "num_turns missing")
    pkg_digest = pkg.get("package_digest")
    pkg_recomputed = canonical_digest({k: v for k, v in pkg.items() if k != "package_digest"})
    if pkg_digest != pkg_recomputed:
        raise R21Error("TUNED_PACKAGE_DIGEST_MISMATCH", "package digest recompute mismatch")
    subject_digest = pkg.get("subject_digest")
    if not is_hex64(subject_digest):
        raise R21Error("TUNED_PACKAGE_SUBJECT_DIGEST_REQUIRED", "package subject_digest missing")
    if rec.get("subject_digest") != subject_digest:
        raise R21Error("EXTERNAL_REVIEW_RECORD_SUBJECT_MISMATCH",
                       "external review record subject differs from package subject")
    if decision.get("subject_digest") != subject_digest:
        raise R21Error("EXTERNAL_REVIEW_SUBJECT_BINDING_MISMATCH",
                       "raw review verdict subject binding missing/mismatched")
    if decision.get("tuned_package_digest") != pkg_digest:
        raise R21Error("EXTERNAL_REVIEW_PACKAGE_BINDING_MISMATCH",
                       "raw review verdict package binding missing/mismatched")
    rec_verdict = rec.get("verdict") or {}
    if rec_verdict.get("subject_digest") != subject_digest or \
            rec_verdict.get("tuned_package_digest") != pkg_digest:
        raise R21Error("EXTERNAL_REVIEW_RECORD_VERDICT_BINDING_MISMATCH",
                       "external review record verdict binding mismatch")
    receipt: dict[str, Any] = {
        "schema_version": 1,
        "kind": "AES_P2_TUNED_PACKAGE_INDEPENDENT_REVIEW",
        "created_at": created_at or _now(),
        "verdict": "PASS",
        "decision": "PASS",
        "signed": False,
        "label": PINNED_REVIEWER["label"],
        "package_digest": pkg_digest,
        "package_digest_recomputed": pkg_recomputed,
        "subject_digest": subject_digest,
        "tuned_package_digest": pkg_digest,
        "review_round": latest,
        "external_review_record_ref": _rel_to_root(rootp, rec_path),
        "external_review_record_sha256": sha256_file(rec_path),
        "raw_stdout_ref": _rel_to_root(rootp, raw_path),
        "raw_stdout_sha256": raw_sha,
        "reviewer": {
            "harness": PINNED_REVIEWER["harness"],
            "provider": PINNED_REVIEWER["provider"],
            "model": PINNED_REVIEWER["model"],
            "canonical_model": PINNED_REVIEWER["canonical_model"],
            "tools": list(PINNED_REVIEWER["tools"]),
            "isolated_read_only": True,
            "same_model_bounded": True,
            "signed": False,
        },
        "independence": {
            "implementer_principal": "aes-main",
            "reviewer_is_implementer": False,
            "distinct_harness_from_implementer": True,
            "isolated_read_only": True,
            "same_model_bounded": True,
        },
        "active_routing_changed": False,
        "authority_changed": False,
        "owner_acceptance": "PENDING",
        "formal_qualification_claimed": False,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "note": (
            "Unsigned cross-harness external review receipt; bound to the raw "
            "review stdout hash and the candidate package digest. Not a signed "
            "verdict, formal qualification or Owner acceptance."
        ),
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


def verify_independent_review_receipt(
    receipt: dict[str, Any],
    *,
    pkg: dict[str, Any],
    root: str | Path | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(receipt, dict) or receipt.get("kind") != "AES_P2_TUNED_PACKAGE_INDEPENDENT_REVIEW":
        return {"ok": False, "errors": ["INDEPENDENT_REVIEW_KIND_INVALID"]}
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    if receipt.get("receipt_digest") != canonical_digest(body):
        errors.append("INDEPENDENT_REVIEW_RECEIPT_DIGEST_MISMATCH")
    if receipt.get("verdict") != "PASS" or receipt.get("decision") != "PASS":
        errors.append("INDEPENDENT_REVIEW_NOT_PASS")
    if receipt.get("signed") is not False or receipt.get("label") != PINNED_REVIEWER["label"]:
        errors.append("INDEPENDENT_REVIEW_UNSIGNED_LABEL_REQUIRED")
    pkg_digest = pkg.get("package_digest")
    if receipt.get("package_digest") != pkg_digest or \
            receipt.get("package_digest_recomputed") != \
            canonical_digest({k: v for k, v in pkg.items() if k != "package_digest"}):
        errors.append("INDEPENDENT_REVIEW_PACKAGE_DIGEST_MISMATCH")
    if not is_hex64(pkg.get("subject_digest")) or \
            receipt.get("subject_digest") != pkg.get("subject_digest") or \
            receipt.get("tuned_package_digest") != pkg_digest:
        errors.append("INDEPENDENT_REVIEW_SUBJECT_BINDING_MISMATCH")
    if receipt.get("active_routing_changed") is not False or receipt.get("authority_changed") is not False:
        errors.append("INDEPENDENT_REVIEW_ROUTING_CHANGE_FORBIDDEN")
    if receipt.get("owner_acceptance") != "PENDING":
        errors.append("INDEPENDENT_REVIEW_OWNER_ACCEPTANCE_FORBIDDEN")
    if receipt.get("formal_qualification_claimed") is not False:
        errors.append("INDEPENDENT_REVIEW_FORMAL_QUALIFICATION_FORBIDDEN")
    reviewer = receipt.get("reviewer") or {}
    for k in ("harness", "provider", "model", "canonical_model", "tools"):
        if reviewer.get(k) != PINNED_REVIEWER[k]:
            errors.append("INDEPENDENT_REVIEW_REVIEWER_MISMATCH:" + k)
    if reviewer.get("isolated_read_only") is not True or \
            reviewer.get("same_model_bounded") is not True or reviewer.get("signed") is not False:
        errors.append("INDEPENDENT_REVIEW_REVIEWER_FLAGS_INVALID")
    indep = receipt.get("independence") or {}
    if (indep.get("implementer_principal") != "aes-main"
            or indep.get("reviewer_is_implementer") is not False
            or indep.get("distinct_harness_from_implementer") is not True
            or indep.get("isolated_read_only") is not True
            or indep.get("same_model_bounded") is not True):
        errors.append("INDEPENDENT_REVIEW_INDEPENDENCE_INVALID")
    round_no = receipt.get("review_round")
    if isinstance(round_no, bool) or not isinstance(round_no, int) or round_no < 1:
        errors.append("INDEPENDENT_REVIEW_ROUND_INVALID")
    if root is None:
        errors.append("INDEPENDENT_REVIEW_ROOT_REQUIRED")
        return {"ok": False, "errors": sorted(set(errors))}
    rootp = Path(root).resolve()
    raw_path = _resolve_under_root(rootp, receipt.get("raw_stdout_ref"))
    if raw_path is None or not raw_path.is_file():
        errors.append("INDEPENDENT_REVIEW_RAW_MISSING")
    elif sha256_file(raw_path) != receipt.get("raw_stdout_sha256"):
        errors.append("INDEPENDENT_REVIEW_RAW_SHA_MISMATCH")
    else:
        try:
            raw_obj = _read_json(raw_path)
        except Exception:  # noqa: BLE001
            raw_obj = {}
        decision = _decision_from_raw(raw_obj) if isinstance(raw_obj, dict) else None
        if not isinstance(decision, dict) or decision.get("decision") != "PASS":
            errors.append("INDEPENDENT_REVIEW_RAW_NOT_PASS")
        if isinstance(decision, dict):
            raw_blocking = sum(
                1 for f in (decision.get("findings") or [])
                if isinstance(f, dict) and f.get("severity") == "blocking")
            if raw_blocking != 0:
                errors.append("INDEPENDENT_REVIEW_RAW_BLOCKING_FINDINGS")
            if decision.get("subject_digest") != pkg.get("subject_digest"):
                errors.append("INDEPENDENT_REVIEW_RAW_SUBJECT_MISMATCH")
            if decision.get("tuned_package_digest") != pkg_digest:
                errors.append("INDEPENDENT_REVIEW_RAW_PACKAGE_MISMATCH")
        if not isinstance(raw_obj, dict) or not _review_model_usage_ok(raw_obj):
            errors.append("INDEPENDENT_REVIEW_REVIEWER_MODEL_MISMATCH")
        if not isinstance(raw_obj, dict) or int(raw_obj.get("num_turns") or 0) < 1:
            errors.append("INDEPENDENT_REVIEW_TURNS_MISSING")
    rec_path = _resolve_under_root(rootp, receipt.get("external_review_record_ref"))
    if rec_path is None or not rec_path.is_file():
        errors.append("INDEPENDENT_REVIEW_RECORD_MISSING")
    elif sha256_file(rec_path) != receipt.get("external_review_record_sha256"):
        errors.append("INDEPENDENT_REVIEW_RECORD_SHA_MISMATCH")
    else:
        try:
            rec = _read_json(rec_path)
        except Exception:  # noqa: BLE001
            rec = {}
        verdict = rec.get("verdict") or {}
        blocking = sum(1 for f in (verdict.get("findings") or [])
                       if isinstance(f, dict) and f.get("severity") == "blocking")
        if verdict.get("decision") != "PASS" or blocking != 0:
            errors.append("INDEPENDENT_REVIEW_RECORD_NOT_PASS")
        if rec.get("subject_digest") != pkg.get("subject_digest"):
            errors.append("INDEPENDENT_REVIEW_RECORD_SUBJECT_MISMATCH")
        if verdict.get("subject_digest") != pkg.get("subject_digest") or \
                verdict.get("tuned_package_digest") != pkg_digest:
            errors.append("INDEPENDENT_REVIEW_RECORD_PACKAGE_BINDING_MISMATCH")
        if rec.get("latest_verdict_round") != round_no:
            errors.append("INDEPENDENT_REVIEW_RECORD_ROUND_MISMATCH")
        row = next((r for r in (rec.get("rounds") or [])
                    if isinstance(r, dict) and r.get("round") == round_no), None)
        if not isinstance(row, dict):
            errors.append("INDEPENDENT_REVIEW_RECORD_ROUND_ROW_MISSING")
        else:
            if row.get("raw_stdout_sha256") != receipt.get("raw_stdout_sha256"):
                errors.append("INDEPENDENT_REVIEW_RECORD_RAW_HASH_MISMATCH")
            rec_raw = row.get("raw_stdout_ref")
            if isinstance(rec_raw, str):
                rp = Path(rec_raw)
                if not rp.is_absolute():
                    rp = rootp / "AES" / rp
                if raw_path is None or rp.resolve() != raw_path.resolve():
                    errors.append("INDEPENDENT_REVIEW_RECORD_RAW_REF_MISMATCH")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "receipt_digest": receipt.get("receipt_digest"),
            "claim_ceiling": CLAIM_CEILING}


def validate_tuned_package(
    pkg: dict[str, Any], *,
    independent_review: dict[str, Any] | None = None,
    require_independent_review: bool = True,
    root: str | Path | None = None,
    bline_root: str | Path | None = None,
    expected_subject_digest: str | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(pkg, dict) or pkg.get("kind") != "AES_TUNED_PACKAGE_V1":
        return {"ok": False, "errors": ["TUNED_PACKAGE_KIND_INVALID"]}
    body = {k: v for k, v in pkg.items() if k != "package_digest"}
    if pkg.get("package_digest") != canonical_digest(body):
        errors.append("TUNED_PACKAGE_DIGEST_MISMATCH")
    subject = pkg.get("subject_digest")
    if not is_hex64(subject):
        errors.append("TUNED_PACKAGE_SUBJECT_DIGEST_REQUIRED")
    if not is_hex64(expected_subject_digest):
        errors.append("EXPECTED_SUBJECT_DIGEST_REQUIRED")
    elif subject != expected_subject_digest:
        errors.append("TUNED_PACKAGE_SUBJECT_MISMATCH")
    if pkg.get("active_routing_changed") is not False or pkg.get("authority_changed") is not False:
        errors.append("ACTIVE_ROUTING_CHANGE_FORBIDDEN_WITHOUT_OWNER")
    if pkg.get("official_route") != OFFICIAL_ROUTE:
        errors.append("OFFICIAL_ROUTE_NOT_DIRECT")
    if pkg.get("router_role") != "FALLBACK_ONLY":
        errors.append("ROUTER_NOT_FALLBACK")
    if pkg.get("owner_acceptance") != "PENDING":
        errors.append("OWNER_ACCEPTANCE_MUST_BE_PENDING_FOR_CANDIDATE")
    if pkg.get("formal_qualification_claimed") is not False:
        errors.append("FORMAL_QUALIFICATION_OVERCLAIM")
    # Recompute the B-line closure premises from raw T02 evidence; never
    # trust the package's self-declared booleans or skip when omitted.
    closure = pkg.get("bline_closure")
    if not isinstance(closure, dict):
        errors.append("TUNED_PACKAGE_BLINE_CLOSURE_REQUIRED")
    else:
        bres = verify_bline_closure(
            closure, root=bline_root if bline_root is not None else root)
        if not bres.get("ok"):
            errors.append("TUNED_PACKAGE_BLINE_CLOSURE_INVALID")
            errors.extend("BLINE:" + e for e in (bres.get("errors") or []))
        derived = bres.get("derived_premises") or {}
        if pkg.get("bline_closure_digest") != closure.get("closure_digest"):
            errors.append("TUNED_PACKAGE_BLINE_CLOSURE_DIGEST_MISMATCH")
        declared_derived = pkg.get("bline_derived_premises")
        if not isinstance(declared_derived, dict) or not declared_derived:
            errors.append("TUNED_PACKAGE_BLINE_DERIVED_PREMISES_REQUIRED")
        else:
            if declared_derived != derived:
                errors.append("TUNED_PACKAGE_BLINE_DERIVED_PREMISES_MISMATCH")
            if any(derived.get(f) is not True for f in BLINE_PREMISE_FIELDS) or \
                    any(declared_derived.get(f) is not True for f in BLINE_PREMISE_FIELDS):
                errors.append("TUNED_PACKAGE_BLINE_DERIVED_PREMISES_NOT_TRUE")
    # Recompute capability admission from embedded inputs.
    cap = pkg.get("capability_admission") or {}
    ci = pkg.get("capability_inputs")
    if not isinstance(ci, dict):
        errors.append("CAPABILITY_INPUTS_REQUIRED")
    else:
        missing_ci = [k for k in ("model_entry", "provider_caps", "harness_caps",
                                  "policy_caps", "task_need", "health_caps")
                      if k not in ci]
        if missing_ci:
            errors.append("CAPABILITY_INPUTS_INCOMPLETE:" + ",".join(missing_ci))
        else:
            try:
                cap_re = capability_matrix(
                    ci["model_entry"], provider_caps=list(ci["provider_caps"]),
                    harness_caps=list(ci["harness_caps"]),
                    policy_caps=list(ci["policy_caps"]),
                    health_caps=list(ci["health_caps"]),
                    task_need=list(ci["task_need"]))
            except Exception as exc:  # noqa: BLE001
                errors.append("CAPABILITY_RECOMPUTE_FAILED:" + type(exc).__name__)
                cap_re = None
            if isinstance(cap_re, dict):
                if cap_re.get("admitted") is not True:
                    errors.append("CAPABILITY_ADMISSION_NOT_ADMITTED_RECOMPUTED")
                if canonical_digest(cap_re) != canonical_digest(cap):
                    errors.append("CAPABILITY_ADMISSION_RECOMPUTE_MISMATCH")
    if cap.get("admitted") is not True:
        errors.append("CAPABILITY_ADMISSION_NOT_ADMITTED")
    if cap.get("unverified_not_claimed") != ["parallel", "code_mode"]:
        errors.append("UNVERIFIED_CAPABILITIES_MUST_NOT_BE_CLAIMED")
    if pkg.get("ok") is not True or pkg.get("errors"):
        errors.append("TUNED_PACKAGE_BUILD_ERRORS")
    if pkg.get("status") != "CANDIDATE_PENDING_OWNER_ACCEPTANCE":
        errors.append("TUNED_PACKAGE_NOT_CANDIDATE")
    if pkg.get("independent_review") is not None:
        errors.append("TUNED_PACKAGE_MUST_NOT_EMBED_CALLER_REVIEW")
    if pkg.get("independent_review_status") != "PENDING_INDEPENDENT_REVIEW":
        errors.append("TUNED_PACKAGE_REVIEW_STATUS_MUST_BE_PENDING")
    provider_pin = pkg.get("provider_pin") or {}
    if not provider_pin.get("observed_receipt_sha256"):
        errors.append("PROVIDER_PIN_OBSERVATION_UNBOUND")
    errors.extend(_bind_tuned_evidence(
        pkg, root=root, bline_root=bline_root))
    # Recompute paired eval from raw T02 stdout files (not embedded observations).
    pe = pkg.get("paired_eval") or {}
    score = pe.get("score") or {}
    pin = pe.get("inputs")
    if not isinstance(pin, dict) or not isinstance(pin.get("tasks"), list) \
            or not isinstance(pin.get("observations"), dict):
        errors.append("PAIRED_EVAL_INPUTS_REQUIRED")
    expected_raw = None
    if isinstance(closure, dict):
        try:
            expected_raw = build_paired_eval_from_raw_refs(
                closure.get("raw_refs") or [],
                root=bline_root if bline_root is not None else root)
        except Exception as exc:  # noqa: BLE001
            errors.append("PAIRED_EVAL_RAW_T02_BINDING_FAILED:"
                          + getattr(exc, "code", type(exc).__name__))
    if expected_raw is not None:
        if canonical_digest(pin) != canonical_digest(expected_raw["inputs"]):
            errors.append("PAIRED_EVAL_RAW_T02_BINDING_MISMATCH")
        if canonical_digest(pe.get("source_refs")) != canonical_digest(
                closure.get("raw_refs")):
            errors.append("PAIRED_EVAL_SOURCE_REFS_MISMATCH")
        if canonical_digest(pe.get("protocol")) != canonical_digest(expected_raw["protocol"]):
            errors.append("PAIRED_EVAL_PROTOCOL_RECOMPUTE_MISMATCH")
        if canonical_digest(score) != canonical_digest(expected_raw["score"]):
            errors.append("PAIRED_EVAL_RECOMPUTE_MISMATCH")
        n_pairs = int((expected_raw["score"].get("paired_analysis") or {}).get("n_pairs", 0))
        if n_pairs < 1:
            errors.append("PAIRED_ANALYSIS_MISSING")
        if int((score.get("paired_analysis") or {}).get("n_pairs", -1)) != n_pairs:
            errors.append("PAIRED_ANALYSIS_COUNT_MISMATCH")
        if expected_raw["score"].get("claim_scope") != "DESCRIPTIVE_ONLY":
            errors.append("PAIRED_EVAL_CLAIM_SCOPE_INVALID")
    rv = independent_review if independent_review is not None else pkg.get("independent_review")
    if require_independent_review:
        if not isinstance(rv, dict):
            errors.append("INDEPENDENT_REVIEW_REQUIRED")
        else:
            check = verify_independent_review_receipt(rv, pkg=pkg, root=root)
            if not check.get("ok"):
                errors.append("INDEPENDENT_REVIEW_INVALID")
                errors.extend("INDEPENDENT_REVIEW:" + e for e in (check.get("errors") or []))
    return {"ok": not errors, "errors": sorted(set(errors)),
            "claim_ceiling": CLAIM_CEILING,
            "package_digest": pkg.get("package_digest")}


__all__ = [
    "BLINE_PREMISE_FIELDS", "FALLBACK_ROUTE", "OFFICIAL_ROUTE",
    "PINNED_REVIEWER", "build_independent_review_receipt",
    "build_paired_eval_from_raw_refs", "build_tuned_package",
    "capability_matrix", "derive_bline_premises",
    "make_paired_eval", "reasoning_decision", "validate_tuned_package",
    "verify_bline_closure", "verify_independent_review_receipt",
]
