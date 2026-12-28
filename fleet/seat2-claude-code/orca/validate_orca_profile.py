#!/usr/bin/env python3
"""Static validator for the Seat 2 (Claude Code) Orca read-only worker profile.

Guarantees and boundaries
-------------------------
* Standard library only (tested with the bundled CPython 3.12, `-B` safe).
* Reads only the profile JSON and the read-only evidence snapshot under
  `<seat>/evidence/sources/` and `<seat>/claude/claude-seat2.ps1` (existence
  probe only).
* Never executes, launches, focuses or modifies Orca, `~/.orca`, Orca AppData
  or the registry. It does not run `orca` at all.
* Proves STATIC profile invariants only. It never claims the profile was
  applied to Orca: live apply and worker-start verification stay
  BLOCKED_OWNER_MUST_OPEN until the Owner opens Orca and confirms per
  `orca/ORCA-OWNER-OPEN.md`.

Output (stdout, JSON object)
----------------------------
{ "ok", "static_ok", "live_ready", "live_status", "checks", "errors" }

Exit codes
----------
0  static validation passed (live may still be blocked; that is expected)
1  static validation failed
3  static validation passed, but --require-live was given and live is blocked
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Expected static contract
# ---------------------------------------------------------------------------
SCHEMA_VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
EXPECTED_KIND = "ORCA_SEAT2_READONLY_WORKER_PROFILE"
EXPECTED_SEAT_ID = "seat2-claude-code"
EXPECTED_AGENT_ID = "claude"
EXPECTED_ORCA_VERSION = "1.4.321"
EXPECTED_MODEL_ID = "deepseek-v4.1-flash"
EXPECTED_MODEL_CANONICAL = "deepseek/deepseek-v4.1-flash-1214"
EXPECTED_COMMAND_SEAT_REL = ("claude", "claude-seat2.ps1")
EXPECTED_READONLY_FLAG = "-ReadOnly"
EXPECTED_TOOLS_FLAG = "--tools"
EXPECTED_READONLY_TOOL = "Read"
EXPECTED_SECRET_SOURCE = "env:OPENCODE_API_KEY"
SECRET_ENV_NAME = "OPENCODE_API_KEY"

READONLY_ALLOWED_TOOLS = frozenset({"Read"})
REQUIRED_DENIED_TOOLS = (
    "Edit",
    "Write",
    "NotebookEdit",
    "Bash",
    "WebFetch",
    "WebSearch",
    "Task",
    "Agent",
)
REQUIRED_TELEMETRY_ENV = {"DO_NOT_TRACK": "1", "ORCA_TELEMETRY_DISABLED": "1"}
ALLOWED_LAUNCH_ARG_TOKENS = frozenset(
    {EXPECTED_READONLY_FLAG, EXPECTED_TOOLS_FLAG, EXPECTED_READONLY_TOOL}
)
ALLOWED_LAUNCH_ENV_KEYS = frozenset(REQUIRED_TELEMETRY_ENV)
ALLOWED_INHERITED_ENV_NAMES = frozenset({SECRET_ENV_NAME})

ENV_REF_PATTERN = re.compile(r"^env:[A-Z][A-Z0-9_]*$")
ENV_NAME_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")

# Permission-bypass / auto-approval markers banned from every launch string
# (command, arguments, env keys and values, and any note inside `launch`).
BANNED_FLAG_PATTERNS = (
    ("dangerously-skip-permissions", re.compile(r"dangerously[-_]skip[-_]permissions", re.IGNORECASE)),
    ("dangerously-bypass-*", re.compile(r"dangerously[-_]bypass", re.IGNORECASE)),
    ("bypassPermissions", re.compile(r"bypass[-_]?permissions", re.IGNORECASE)),
    ("dangerouslyDisableSandbox", re.compile(r"dangerously[-_]?disable[-_]?sandbox", re.IGNORECASE)),
    ("yolo", re.compile(r"(?:^|[^A-Za-z0-9])yolo(?:[^A-Za-z0-9]|$)", re.IGNORECASE)),
    ("full-auto", re.compile(r"(?:^|[^A-Za-z0-9])full[-_]auto(?:[^A-Za-z0-9]|$)", re.IGNORECASE)),
    ("skip-permissions", re.compile(r"skip[-_]permissions", re.IGNORECASE)),
    ("no-approvals", re.compile(r"(?:^|[^A-Za-z0-9])no[-_]approvals(?:[^A-Za-z0-9]|$)", re.IGNORECASE)),
    ("acceptEdits", re.compile(r"(?:^|[^A-Za-z0-9])accept[-_]?edits(?:[^A-Za-z0-9]|$)", re.IGNORECASE)),
)

# Secret-like value signatures. Findings only report JSON paths and pattern
# names; matched text is never echoed to stdout/stderr.
SECRET_VALUE_PATTERNS = (
    ("opencode-go-key-prefix", re.compile(r"oc_sk_[A-Za-z0-9_\-]{4,}")),
    ("bare-opencode-key-prefix", re.compile(r"oc_sk_")),
    ("bearer-token", re.compile(r"\bbearer\s+[A-Za-z0-9._~+/=\-]{8,}", re.IGNORECASE)),
    (
        "authorization-header-value",
        re.compile(r"authorization\s*[:=]\s*(?:bearer\s+)?[A-Za-z0-9._~+/=\-]{12,}", re.IGNORECASE),
    ),
    ("anthropic-api-key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{8,}")),
    ("generic-sk-api-key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}")),
)

LIVE_STATUS_OWNER_MUST_OPEN = "BLOCKED_OWNER_MUST_OPEN"
LIVE_STATUS_APP_RUNNING_UNVERIFIED = "BLOCKED_APP_RUNNING_NOT_APPLIED_UNVERIFIED"
LIVE_STATUS_RUNTIME_UNREACHABLE = "BLOCKED_RUNTIME_UNREACHABLE"
LIVE_STATUS_INCONCLUSIVE = "BLOCKED_OBSERVATION_INCONCLUSIVE"
LIVE_STATUS_NO_EVIDENCE = "BLOCKED_OBSERVATION_UNAVAILABLE"

_MISSING = object()


def _get(obj, *keys):
    cur = obj
    for key in keys:
        if not isinstance(cur, dict) or key not in cur:
            return _MISSING
        cur = cur[key]
    return cur


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _walk_strings(obj, path):
    """Yield (json_path, text) for every dict key and string value in obj."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            child = f"{path}.{key}"
            yield f"{child} (key)", str(key)
            yield from _walk_strings(value, child)
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from _walk_strings(value, f"{path}[{index}]")
    elif isinstance(obj, str):
        yield path, obj


class Report:
    def __init__(self):
        self.checks = []
        self.errors = []

    def add(self, check_id, ok, detail, severity="required"):
        ok = bool(ok)
        self.checks.append(
            {"id": check_id, "ok": ok, "severity": severity, "detail": str(detail)}
        )
        if not ok and severity == "required":
            self.errors.append(f"{check_id}: {detail}")
        return ok


def _load_evidence(rep, root):
    """Read the pinned read-only evidence snapshot; never touches live Orca."""
    sources = root / "evidence" / "sources"

    # --- observed-orca-cli-version.txt ------------------------------------
    cli_version = None
    cli_path = sources / "observed-orca-cli-version.txt"
    try:
        cli_text = cli_path.read_text(encoding="utf-8")
        match = re.search(r"^\s*orca_cli_version\s*=\s*(\S+)\s*$", cli_text, re.MULTILINE)
        if match:
            cli_version = match.group(1)
        rep.add(
            "observed_orca_cli_version",
            cli_version == EXPECTED_ORCA_VERSION,
            f"evidence/sources/observed-orca-cli-version.txt -> {cli_version!r} (expected {EXPECTED_ORCA_VERSION!r})",
        )
    except OSError as exc:
        rep.add(
            "observed_orca_cli_version",
            False,
            f"cannot read evidence/sources/observed-orca-cli-version.txt: {type(exc).__name__}",
        )

    # --- observed-orca-status.json ----------------------------------------
    status = None
    status_path = sources / "observed-orca-status.json"
    try:
        loaded = json.loads(status_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            status = loaded
            rep.add(
                "observed_orca_status_parsed",
                loaded.get("ok") is True,
                f"evidence/sources/observed-orca-status.json ok={loaded.get('ok')!r}, id={loaded.get('id')!r}",
            )
        else:
            rep.add("observed_orca_status_parsed", False, "observed-orca-status.json root is not an object")
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        rep.add(
            "observed_orca_status_parsed",
            False,
            f"cannot read/parse evidence/sources/observed-orca-status.json: {type(exc).__name__}",
        )

    observation = {
        "app_running": _MISSING,
        "runtime_state": _MISSING,
        "runtime_reachable": _MISSING,
    }
    if status is not None:
        observation["app_running"] = _get(status, "result", "app", "running")
        observation["runtime_state"] = _get(status, "result", "runtime", "state")
        observation["runtime_reachable"] = _get(status, "result", "runtime", "reachable")

    if observation["app_running"] is False:
        live_status = LIVE_STATUS_OWNER_MUST_OPEN
        live_reason = (
            "Orca desktop app is not running (observed result.app.running=false; "
            f"runtime.state={observation['runtime_state']!r}, "
            f"runtime.reachable={observation['runtime_reachable']!r}). "
            "Owner must open Orca before the profile can be applied and worker-start verified; "
            "this validator does not launch, focus or modify Orca."
        )
    elif observation["app_running"] is True and observation["runtime_reachable"] is True:
        live_status = LIVE_STATUS_APP_RUNNING_UNVERIFIED
        live_reason = (
            "Pinned observation says the Orca app is running and the runtime is reachable, but a static "
            "validator cannot confirm that this profile was applied or that worker-start succeeded; "
            "Owner/harness verification is still required."
        )
    elif observation["app_running"] is True:
        live_status = LIVE_STATUS_RUNTIME_UNREACHABLE
        live_reason = (
            "Pinned observation says the Orca app is running but the runtime is unreachable "
            f"(runtime.state={observation['runtime_state']!r}, runtime.reachable={observation['runtime_reachable']!r})."
        )
    elif status is None:
        live_status = LIVE_STATUS_NO_EVIDENCE
        live_reason = "Orca status evidence is missing or unparseable; live state cannot be classified."
    else:
        live_status = LIVE_STATUS_INCONCLUSIVE
        live_reason = f"Observed Orca status did not yield a usable app.running reading ({observation['app_running']!r})."

    rep.add(
        "observed_orca_app_running",
        observation["app_running"] is False,
        (
            f"observed app.running={observation['app_running']!r}, "
            f"runtime.state={observation['runtime_state']!r}, "
            f"runtime.reachable={observation['runtime_reachable']!r} -> live_status={live_status}"
        ),
        severity="informational",
    )

    # Informational cross-check against the tooling snapshot.
    tooling_path = sources / "observed-tooling.json"
    tooling_version = None
    try:
        tooling = json.loads(tooling_path.read_text(encoding="utf-8"))
        if isinstance(tooling, dict):
            tooling_version = tooling.get("orca_cli_version")
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        tooling_version = None
    rep.add(
        "observed_tooling_orca_version_info",
        tooling_version == cli_version and tooling_version is not None,
        f"evidence/sources/observed-tooling.json orca_cli_version={tooling_version!r}; cli version file={cli_version!r}",
        severity="informational",
    )

    return observation, live_status, live_reason, cli_version


def validate(profile_path: Path, root: Path):
    rep = Report()
    observation, live_status, live_reason, observed_cli_version = _load_evidence(rep, root)
    live_ready = False

    profile = None
    try:
        raw = profile_path.read_text(encoding="utf-8")
        loaded = json.loads(raw)
        if isinstance(loaded, dict):
            profile = loaded
            rep.add("profile_json_loaded", True, f"parsed {profile_path.name} as a JSON object")
        else:
            rep.add("profile_json_loaded", False, "profile root must be a JSON object")
    except FileNotFoundError:
        rep.add("profile_json_loaded", False, f"profile not found: {profile_path}")
    except (OSError, UnicodeDecodeError) as exc:
        rep.add("profile_json_loaded", False, f"cannot read profile: {type(exc).__name__}")
    except json.JSONDecodeError as exc:
        rep.add("profile_json_loaded", False, f"invalid JSON in profile: {exc.msg} (line {exc.lineno})")

    if profile is not None:
        profile_dir = profile_path.parent

        # --- identity / version -------------------------------------------
        schema_version = profile.get("schema_version")
        rep.add(
            "schema_version",
            isinstance(schema_version, str) and bool(SCHEMA_VERSION_PATTERN.match(schema_version)),
            f"schema_version={schema_version!r} (expected a semver string such as '1.0.0')",
        )
        kind = profile.get("kind")
        rep.add("kind", kind == EXPECTED_KIND, f"kind={kind!r} (expected {EXPECTED_KIND!r})")
        seat_id = profile.get("seat_id")
        rep.add("seat_id", seat_id == EXPECTED_SEAT_ID, f"seat_id={seat_id!r} (expected {EXPECTED_SEAT_ID!r})")
        target_agent_id = profile.get("target_agent_id")
        rep.add(
            "target_agent_id",
            target_agent_id == EXPECTED_AGENT_ID,
            f"target_agent_id={target_agent_id!r} (expected {EXPECTED_AGENT_ID!r})",
        )
        orca_version_pinned = profile.get("orca_version_pinned")
        rep.add(
            "orca_version_pinned",
            orca_version_pinned == EXPECTED_ORCA_VERSION,
            f"orca_version_pinned={orca_version_pinned!r} (expected {EXPECTED_ORCA_VERSION!r})",
        )
        rep.add(
            "orca_version_pinned_matches_observed_cli",
            orca_version_pinned == observed_cli_version == EXPECTED_ORCA_VERSION,
            (
                f"profile pin={orca_version_pinned!r}; observed CLI evidence={observed_cli_version!r}; "
                f"expected={EXPECTED_ORCA_VERSION!r}"
            ),
        )

        # --- pinned model --------------------------------------------------
        model_id = _get(profile, "pinned_model", "id")
        model_canonical = _get(profile, "pinned_model", "canonical_id")
        rep.add(
            "pinned_model_id",
            model_id == EXPECTED_MODEL_ID,
            f"pinned_model.id={model_id!r} (expected {EXPECTED_MODEL_ID!r})",
        )
        rep.add(
            "pinned_model_canonical_id",
            model_canonical == EXPECTED_MODEL_CANONICAL,
            f"pinned_model.canonical_id={model_canonical!r} (expected {EXPECTED_MODEL_CANONICAL!r})",
        )

        # --- permissions -----------------------------------------------------
        permissions = profile.get("permissions")
        if not isinstance(permissions, dict):
            rep.add("permissions_present", False, "permissions object missing or not an object")
            permissions = {}
        else:
            rep.add("permissions_present", True, "permissions object present")
        permission_default = permissions.get("agent_permission_default")
        rep.add(
            "permissions_manual_default",
            permission_default == "Manual",
            f"permissions.agent_permission_default={permission_default!r} (expected exact 'Manual')",
        )
        rep.add(
            "permissions_allow_yolo_false",
            permissions.get("allow_yolo") is False,
            f"permissions.allow_yolo={permissions.get('allow_yolo')!r} (must be false)",
        )
        rep.add(
            "permissions_allow_auto_permission_false",
            permissions.get("allow_auto_permission") is False,
            f"permissions.allow_auto_permission={permissions.get('allow_auto_permission')!r} (must be false)",
        )
        rep.add(
            "permissions_allow_permission_bypass_flags_false",
            permissions.get("allow_permission_bypass_flags") is False,
            "permissions.allow_permission_bypass_flags="
            f"{permissions.get('allow_permission_bypass_flags')!r} (must be false)",
        )
        rep.add(
            "permissions_let_coordinators_approve_false",
            permissions.get("let_coordinators_approve") is False,
            "permissions.let_coordinators_approve="
            f"{permissions.get('let_coordinators_approve')!r} (must be false)",
        )
        rep.add(
            "permissions_coordinator_approval_false",
            permissions.get("coordinator_approval") is False,
            f"permissions.coordinator_approval={permissions.get('coordinator_approval')!r} (must be false)",
        )
        max_depth = permissions.get("nested_worker_max_depth")
        rep.add(
            "permissions_nested_worker_max_depth_le_1",
            _is_int(max_depth) and 0 <= max_depth <= 1,
            f"permissions.nested_worker_max_depth={max_depth!r} (integer <= 1 required; profile pins 1)",
        )
        rep.add(
            "permissions_requires_owner_open_true",
            permissions.get("requires_owner_open") is True,
            f"permissions.requires_owner_open={permissions.get('requires_owner_open')!r} (must be true)",
        )

        # --- telemetry -------------------------------------------------------
        telemetry_env = _get(profile, "telemetry", "env")
        if isinstance(telemetry_env, dict):
            for name, want in REQUIRED_TELEMETRY_ENV.items():
                got = telemetry_env.get(name)
                rep.add(
                    f"telemetry_env_{name}",
                    got == want,
                    f"telemetry.env.{name}={got!r} (expected {want!r})",
                )
        else:
            rep.add("telemetry_env_present", False, "telemetry.env object missing or not an object")
        rep.add(
            "telemetry_opt_out_true",
            _get(profile, "telemetry", "opt_out") is True,
            f"telemetry.opt_out={_get(profile, 'telemetry', 'opt_out')!r} (must be true)",
        )

        # --- launch ----------------------------------------------------------
        launch = profile.get("launch")
        if not isinstance(launch, dict):
            rep.add("launch_present", False, "launch object missing or not an object")
            launch = {}
        else:
            rep.add("launch_present", True, "launch object present")

        # command: relative, resolves to <root>/claude/claude-seat2.ps1
        command = launch.get("command")
        expected_command = os.path.normcase(
            os.path.abspath(str(root / EXPECTED_COMMAND_SEAT_REL[0] / EXPECTED_COMMAND_SEAT_REL[1]))
        )
        if isinstance(command, str) and command.strip():
            normalized_command = command.strip().replace("\\", "/")
            looks_absolute = normalized_command.startswith("/") or re.match(r"^[A-Za-z]:", normalized_command) is not None
            if looks_absolute:
                rep.add(
                    "launch_command_relative_to_seat",
                    False,
                    f"launch.command must be relative to the profile, got an absolute path: {command!r}",
                )
            else:
                resolved_command = os.path.normcase(
                    os.path.abspath(os.path.join(str(profile_dir), normalized_command))
                )
                rep.add(
                    "launch_command_relative_to_seat",
                    resolved_command == expected_command,
                    (
                        f"launch.command={command!r} resolves to {resolved_command!r}; "
                        f"expected seat wrapper {expected_command!r}"
                    ),
                )
        else:
            rep.add("launch_command_relative_to_seat", False, "launch.command missing or empty")

        # arguments: read-only profile flag plus the Claude Code tool narrowing
        # pair `--tools Read` (the claude-seat2 wrapper forwards extra args).
        arguments = launch.get("arguments")
        if isinstance(arguments, list) and all(isinstance(arg, str) for arg in arguments):
            rep.add(
                "launch_readonly_flag_present",
                EXPECTED_READONLY_FLAG in arguments,
                f"launch.arguments={arguments!r} (must include {EXPECTED_READONLY_FLAG!r} for the read-only Claude profile)",
            )
            unexpected_args = [arg for arg in arguments if arg not in ALLOWED_LAUNCH_ARG_TOKENS]
            structural_problems = []
            for index, token in enumerate(arguments):
                if token == EXPECTED_TOOLS_FLAG:
                    if index + 1 >= len(arguments) or arguments[index + 1] != EXPECTED_READONLY_TOOL:
                        structural_problems.append("'--tools' must be followed immediately by 'Read'")
                elif token == EXPECTED_READONLY_TOOL:
                    if index == 0 or arguments[index - 1] != EXPECTED_TOOLS_FLAG:
                        structural_problems.append("'Read' is only accepted as the value immediately after '--tools'")
            rep.add(
                "launch_arguments_allowlist",
                not unexpected_args and not structural_problems,
                (
                    f"launch.arguments={arguments!r}; allowed tokens={sorted(ALLOWED_LAUNCH_ARG_TOKENS)!r}; "
                    f"unexpected={unexpected_args!r}; structural={sorted(set(structural_problems))!r}"
                ),
            )
            tools_read_pair = any(
                arguments[i] == EXPECTED_TOOLS_FLAG
                and i + 1 < len(arguments)
                and arguments[i + 1] == EXPECTED_READONLY_TOOL
                for i in range(len(arguments))
            )
            rep.add(
                "launch_tools_flag_read_only",
                tools_read_pair,
                (
                    f"launch.arguments={arguments!r} must contain '--tools Read' so Claude Code's built-in "
                    "tool surface is narrowed to Read only (the claude-seat2 wrapper forwards it unchanged)"
                ),
            )
        else:
            rep.add("launch_readonly_flag_present", False, "launch.arguments missing or not a list of strings")
            rep.add("launch_arguments_allowlist", False, "launch.arguments missing or not a list of strings")
            rep.add("launch_tools_flag_read_only", False, "launch.arguments missing or not a list of strings")

        # env: non-secret telemetry values only; no secret material by value
        launch_env = launch.get("env")
        if isinstance(launch_env, dict):
            rep.add("launch_env_present", True, f"launch.env keys={sorted(launch_env)!r}")
            unexpected_env_keys = sorted(str(k) for k in launch_env if k not in ALLOWED_LAUNCH_ENV_KEYS)
            rep.add(
                "launch_env_keys_allowlist",
                not unexpected_env_keys,
                (
                    f"launch.env allowed non-secret keys={sorted(ALLOWED_LAUNCH_ENV_KEYS)!r}; "
                    f"unexpected={unexpected_env_keys!r}"
                ),
            )
            rep.add(
                "launch_env_has_no_secret_key",
                SECRET_ENV_NAME not in launch_env,
                f"launch.env must not define {SECRET_ENV_NAME}; it is inherited by name only, never stored",
            )
            for name, want in REQUIRED_TELEMETRY_ENV.items():
                got = launch_env.get(name)
                rep.add(
                    f"launch_env_{name}",
                    got == want,
                    f"launch.env.{name}={got!r} (expected {want!r})",
                )
        else:
            rep.add("launch_env_present", False, "launch.env missing or not an object")

        # env_inherit_from_host: names only, exactly the host secret variable
        inherited = launch.get("env_inherit_from_host")
        if isinstance(inherited, list) and all(isinstance(name, str) for name in inherited):
            names_wellformed = all(bool(ENV_NAME_PATTERN.match(name)) for name in inherited)
            rep.add(
                "launch_env_inherit_names_only",
                names_wellformed and set(inherited) <= ALLOWED_INHERITED_ENV_NAMES and SECRET_ENV_NAME in inherited,
                (
                    f"launch.env_inherit_from_host={inherited!r}; names only, must include "
                    f"{SECRET_ENV_NAME!r} and nothing else"
                ),
            )
        else:
            rep.add(
                "launch_env_inherit_names_only",
                False,
                "launch.env_inherit_from_host missing or not a list of environment variable names",
            )

        # secret_source: env-only reference
        secret_source = launch.get("secret_source")
        rep.add(
            "launch_secret_source_env_only",
            isinstance(secret_source, str)
            and bool(ENV_REF_PATTERN.match(secret_source))
            and secret_source == EXPECTED_SECRET_SOURCE,
            (
                f"launch.secret_source={secret_source!r}; must be an env-only reference equal to "
                f"{EXPECTED_SECRET_SOURCE!r} (file/plaintext/command sources are rejected)"
            ),
        )

        # explicit empty bypass list
        bypass_args = launch.get("permission_bypass_args")
        rep.add(
            "launch_permission_bypass_args_empty",
            isinstance(bypass_args, list) and len(bypass_args) == 0,
            f"launch.permission_bypass_args={bypass_args!r} (must be an empty list)",
        )

        # banned yolo/bypass tokens anywhere under launch
        banned_hits = []
        for json_path, text in _walk_strings(launch, "$.launch"):
            for pattern_name, regex in BANNED_FLAG_PATTERNS:
                if regex.search(text):
                    banned_hits.append(f"{json_path} matched {pattern_name}")
        rep.add(
            "launch_no_yolo_or_bypass_flags",
            not banned_hits,
            (
                "scanned every string under $.launch (command, arguments, env keys/values, notes) for "
                "yolo/bypass/auto-approval markers; "
                + ("hits: " + "; ".join(banned_hits) if banned_hits else "hits: none")
            ),
        )

        # tools: read-only allowlist + required denylist, disjoint
        allowed_tools = launch.get("allowed_tools")
        if isinstance(allowed_tools, list) and all(isinstance(tool, str) for tool in allowed_tools):
            allowed_set = set(allowed_tools)
            rep.add(
                "tools_allowed_subset_readonly",
                bool(allowed_set) and allowed_set <= READONLY_ALLOWED_TOOLS and "Read" in allowed_set,
                f"launch.allowed_tools={allowed_tools!r}; must be a non-empty subset of {sorted(READONLY_ALLOWED_TOOLS)!r}",
            )
        else:
            allowed_set = set()
            rep.add(
                "tools_allowed_subset_readonly",
                False,
                "launch.allowed_tools missing or not a list of strings",
            )

        denied_tools = launch.get("denied_tools")
        if isinstance(denied_tools, list) and all(isinstance(tool, str) for tool in denied_tools):
            denied_set = set(denied_tools)
            missing_denied = [tool for tool in REQUIRED_DENIED_TOOLS if tool not in denied_set]
            rep.add(
                "tools_denied_required_present",
                not missing_denied,
                f"launch.denied_tools={denied_tools!r}; missing required={missing_denied!r}",
            )
        else:
            denied_set = set()
            rep.add(
                "tools_denied_required_present",
                False,
                "launch.denied_tools missing or not a list of strings",
            )

        overlap = sorted(allowed_set & denied_set)
        rep.add(
            "tools_allowed_denied_disjoint",
            not overlap,
            f"allowed/denied overlap={overlap!r} (must be empty)",
        )

        # isolation + write scope
        rep.add(
            "launch_isolated_worktree_true",
            launch.get("isolated_worktree") is True,
            f"launch.isolated_worktree={launch.get('isolated_worktree')!r} (must be true)",
        )
        write_scope = launch.get("write_scope")
        write_scope_paths = launch.get("write_scope_paths")
        rep.add(
            "launch_write_scope_none",
            isinstance(write_scope, str)
            and write_scope == "none"
            and isinstance(write_scope_paths, list)
            and len(write_scope_paths) == 0,
            f"launch.write_scope={write_scope!r}, write_scope_paths={write_scope_paths!r} (expected 'none' and [])",
        )

        # --- live status declared in the profile must match the observation ---
        live = profile.get("live_status")
        if isinstance(live, dict):
            declared_status = live.get("status")
            rep.add(
                "live_status_matches_observation",
                declared_status == live_status,
                f"profile.live_status.status={declared_status!r}; computed from evidence={live_status!r}",
            )
            reason = live.get("reason")
            rep.add(
                "live_status_reason_present",
                isinstance(reason, str) and len(reason.strip()) > 0,
                "profile.live_status.reason present" if isinstance(reason, str) and reason.strip() else "profile.live_status.reason missing or empty",
            )
            rep.add(
                "live_status_not_claimed_applied",
                live.get("applied_to_orca") is False and live.get("live_ready") is False,
                f"profile.live_status.applied_to_orca={live.get('applied_to_orca')!r}, live_ready={live.get('live_ready')!r} (both must be false)",
            )
            observed_match = (
                live.get("observed_app_running") is observation["app_running"]
                and live.get("observed_runtime_state") == observation["runtime_state"]
                and live.get("observed_runtime_reachable") is observation["runtime_reachable"]
            )
            rep.add(
                "live_status_observed_values_match_evidence",
                observed_match,
                (
                    f"profile observed_app_running={live.get('observed_app_running')!r}, "
                    f"observed_runtime_state={live.get('observed_runtime_state')!r}, "
                    f"observed_runtime_reachable={live.get('observed_runtime_reachable')!r}; evidence "
                    f"app.running={observation['app_running']!r}, state={observation['runtime_state']!r}, "
                    f"reachable={observation['runtime_reachable']!r}"
                ),
            )
        else:
            rep.add("live_status_matches_observation", False, "profile.live_status missing or not an object")

        # --- cited evidence exists (seat-relative) ----------------------------
        evidence_sources = profile.get("evidence_sources")
        if isinstance(evidence_sources, list) and evidence_sources and all(isinstance(p, str) for p in evidence_sources):
            invalid = []
            for rel in evidence_sources:
                rel_path = Path(rel)
                if rel_path.is_absolute() or ".." in rel_path.parts or not (root / rel_path).is_file():
                    invalid.append(rel)
            rep.add(
                "cited_evidence_sources_exist",
                not invalid,
                f"checked {len(evidence_sources)} seat-relative evidence references; missing/invalid={invalid!r}",
            )
        else:
            rep.add(
                "cited_evidence_sources_exist",
                False,
                "profile.evidence_sources missing or not a list of seat-relative paths",
            )

        # --- secret scan over every key and string value in the profile -------
        scanned = 0
        secret_hits = []
        for json_path, text in _walk_strings(profile, "$"):
            scanned += 1
            for pattern_name, regex in SECRET_VALUE_PATTERNS:
                if regex.search(text):
                    secret_hits.append(f"{json_path} matched {pattern_name}")
        rep.add(
            "profile_no_secret_like_values",
            not secret_hits,
            (
                f"scanned {scanned} strings for oc_sk_ keys, bearer tokens and sk- API keys; "
                + ("hits: " + "; ".join(secret_hits) if secret_hits else "hits: none")
            ),
        )

    # --- informational: sibling wrapper presence (built by T1) -------------
    wrapper = root / EXPECTED_COMMAND_SEAT_REL[0] / EXPECTED_COMMAND_SEAT_REL[1]
    rep.add(
        "wrapper_script_present_info",
        True,
        f"claude/claude-seat2.ps1 present={wrapper.is_file()} (sibling T1 deliverable; absence does not invalidate the static profile)",
        severity="informational",
    )

    static_ok = len(rep.errors) == 0
    result = {
        "ok": static_ok,
        "static_ok": static_ok,
        "live_ready": live_ready,
        "live_status": live_status,
        "checks": rep.checks,
        "errors": rep.errors,
    }
    return result, live_reason


def main(argv=None):
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description=(
            "Static validator for the Seat 2 Orca read-only worker profile. Never launches or modifies Orca."
        )
    )
    parser.add_argument(
        "--profile",
        default=str(script_dir / "seat2-readonly.profile.json"),
        help="Path to the profile JSON (default: seat2-readonly.profile.json next to this script).",
    )
    parser.add_argument(
        "--root",
        default=None,
        help="Seat root used for evidence/ and claude/ lookups (default: parent of the profile's directory).",
    )
    parser.add_argument(
        "--require-live",
        action="store_true",
        help=(
            "Treat a blocked live status as failure: exit 3 unless live apply/dispatch is verified. "
            "This static validator cannot verify a live Orca apply, so it currently always exits 3 "
            "when static checks pass (BLOCKED_OWNER_MUST_OPEN until the Owner opens Orca)."
        ),
    )
    args = parser.parse_args(argv)

    profile_path = Path(os.path.abspath(os.path.expanduser(args.profile)))
    root = (
        Path(os.path.abspath(os.path.expanduser(args.root)))
        if args.root is not None
        else profile_path.parent.parent
    )

    result, live_reason = validate(profile_path, root)

    exit_code = 0 if result["static_ok"] else 1
    blocked_line = None
    if result["static_ok"] and args.require_live and not result["live_ready"]:
        result["ok"] = False
        result["checks"].append(
            {
                "id": "require_live_gate",
                "ok": False,
                "severity": "gate",
                "detail": f"{result['live_status']}: {live_reason}",
            }
        )
        exit_code = 3
        blocked_line = f"BLOCKED ({result['live_status']}): {live_reason}"

    sys.stdout.write(json.dumps(result, indent=2, ensure_ascii=True) + "\n")
    if blocked_line:
        sys.stderr.write(blocked_line + "\n")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
