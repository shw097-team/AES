#!/usr/bin/env python3
"""Static validator for Seat 2 (Claude Code) configuration.

Standard library only. Performs no network access and never invokes a model.
Prints JSON: {ok, checks, errors}; exits non-zero when any check fails.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


CLAUDE_DIR = Path(__file__).resolve().parent
SEAT_DIR = CLAUDE_DIR.parent
SPECS_DIR = SEAT_DIR / "specs"

ENDPOINT = "https://opencode.ai/inference/go/anthropic"
PINNED_MODEL = "deepseek-v4.1-flash"

# Build credential-marker strings without embedding contiguous key-like
# literals in this validator's own source.
AUTH_TOKEN_ENV = "ANTHROPIC_" + "AUTH_" + "TOKEN"
OPENCODE_KEY_PREFIX = "oc" + "_sk_"
ANTHROPIC_KEY_PREFIX = "sk" + "-ant-"
GENERIC_SK_PREFIX = "sk" + "-"

REQUIRED_MODEL_ENV = (
    "ANTHROPIC_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "CLAUDE_CODE_SUBAGENT_MODEL",
)
EXTRA_MODEL_ENV = ("ANTHROPIC_SMALL_FAST_MODEL",)

OFF_SWITCHES = {
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    "DISABLE_TELEMETRY": "1",
    "DISABLE_ERROR_REPORTING": "1",
    "DISABLE_AUTOUPDATER": "1",
    "DISABLE_BUG_COMMAND": "1",
    "API_TIMEOUT_MS": "600000",
}

FORBIDDEN_JSON_VARS = (
    AUTH_TOKEN_ENV,
    "ANTHROPIC_API_KEY",
    "OPENCODE_API_KEY",
    "CLAUDE_CODE_OAUTH_TOKEN",
)

REQUIRED_ALLOW = ("Read", "Glob", "Grep")
REQUIRED_DENY = (
    "Edit",
    "Write",
    "NotebookEdit",
    "Bash",
    "WebFetch",
    "WebSearch",
    "Task",
    "Agent",
)

TEMPLATE = CLAUDE_DIR / "settings.template.json"
RO_TEMPLATE = CLAUDE_DIR / "settings.readonly.template.json"
PROFILE = CLAUDE_DIR / "profile" / "settings.json"
RO_PROFILE = CLAUDE_DIR / "profile-readonly" / "settings.json"
WRAPPER = CLAUDE_DIR / "claude-seat2.ps1"
SHIM = CLAUDE_DIR / "claude-seat2.cmd"
DOC_CONFIG = SPECS_DIR / "CONFIG-TEMPLATE.md"
DOC_READONLY = SPECS_DIR / "READONLY-PROFILE.md"

checks: List[Dict[str, Any]] = []
errors: List[str] = []


def add(name: str, ok: bool, detail: str = "") -> bool:
    passed = bool(ok)
    checks.append({"name": name, "ok": passed, "detail": detail})
    if not passed:
        errors.append(f"{name}: {detail}")
    return passed


def read_text(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8-sig")
    except Exception as exc:  # pragma: no cover - defensive
        add(f"read.{path.name}", False, f"{path}: {exc}")
        return None


def load_json(label: str, path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        add(f"json.exists.{label}", False, f"missing {path}")
        return None
    raw = read_text(path)
    if raw is None:
        return None
    try:
        data = json.loads(raw)
    except Exception as exc:
        add(f"json.valid.{label}", False, f"{path}: {exc}")
        return None
    if not isinstance(data, dict):
        add(f"json.valid.{label}", False, f"{path}: top-level must be an object")
        return None
    add(f"json.valid.{label}", True, str(path))
    return data


SECRET_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("opencode_style_key", re.compile(re.escape(OPENCODE_KEY_PREFIX) + r"[A-Za-z0-9_\-]{3,}")),
    ("anthropic_style_key", re.compile(re.escape(ANTHROPIC_KEY_PREFIX) + r"[A-Za-z0-9_\-]{4,}")),
    ("generic_sk_key", re.compile(r"\b" + re.escape(GENERIC_SK_PREFIX) + r"[A-Za-z0-9_\-]{16,}")),
    ("bearer_literal", re.compile(r"Bearer\s+[A-Za-z0-9._\-]{8,}")),
    ("jwt_literal", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}")),
    ("long_hex_literal", re.compile(r"\b[a-fA-F0-9]{32,}\b")),
)


def scan_secret_patterns(label: str, text: str) -> None:
    hits = [name for name, pattern in SECRET_PATTERNS if pattern.search(text)]
    add(f"secret_patterns.{label}", not hits, "no secret-like literals" if not hits else f"matched {hits}")


def walk_keys(value: Any, prefix: str = "") -> List[str]:
    found: List[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            found.append(name)
            found.extend(walk_keys(child, name))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(walk_keys(child, f"{prefix}[{index}]"))
    return found


def check_settings(label: str, path: Path) -> Optional[Dict[str, Any]]:
    data = load_json(label, path)
    if data is None:
        return None
    raw = read_text(path) or ""

    raw_forbidden = [name for name in FORBIDDEN_JSON_VARS if name in raw]
    add(
        f"no_credential_fields.{label}",
        not raw_forbidden,
        "no credential/token variable names in settings JSON"
        if not raw_forbidden
        else f"forbidden variable names found: {raw_forbidden}",
    )
    scan_secret_patterns(label, raw)

    suspicious_key_tokens = ("TOKEN", "SECRET", "PASSWORD", "CREDENTIAL", "API_KEY", "APIKEY", "AUTH")
    all_keys = walk_keys(data)
    suspicious_paths = [
        key for key in all_keys if any(tok in key.upper() for tok in suspicious_key_tokens)
    ]
    add(
        f"no_credential_keys.{label}",
        not suspicious_paths,
        "no credential-like JSON keys"
        if not suspicious_paths
        else f"credential-like keys found: {suspicious_paths}",
    )

    add(
        f"model_top_level.{label}",
        data.get("model") == PINNED_MODEL,
        f"top-level model={data.get('model')!r}",
    )

    env = data.get("env")
    if not isinstance(env, dict):
        add(f"env_object.{label}", False, "env must be an object")
        return data
    add(f"env_object.{label}", True, f"{len(env)} env keys")

    add(
        f"endpoint.{label}",
        env.get("ANTHROPIC_BASE_URL") == ENDPOINT,
        f"ANTHROPIC_BASE_URL={env.get('ANTHROPIC_BASE_URL')!r}",
    )

    missing_models = [key for key in REQUIRED_MODEL_ENV if key not in env]
    wrong_models = [
        key for key in (REQUIRED_MODEL_ENV + EXTRA_MODEL_ENV)
        if key in env and env.get(key) != PINNED_MODEL
    ]
    model_like = [key for key in env if "MODEL" in key.upper()]
    stray_models = [key for key in model_like if env.get(key) != PINNED_MODEL]
    add(
        f"model_pins.{label}",
        not missing_models and not wrong_models and not stray_models,
        f"pinned={model_like}"
        if not (missing_models or wrong_models or stray_models)
        else f"missing={missing_models} wrong={wrong_models} stray={stray_models}",
    )

    bad_off = {key: env.get(key) for key, want in OFF_SWITCHES.items() if env.get(key) != want}
    add(
        f"traffic_and_timeout.{label}",
        not bad_off,
        "telemetry/update switches off; API_TIMEOUT_MS=600000"
        if not bad_off
        else f"unexpected values: {bad_off}",
    )

    forbidden_present = [name for name in FORBIDDEN_JSON_VARS if name in env]
    add(
        f"no_credential_env.{label}",
        not forbidden_present,
        "no credential env entries"
        if not forbidden_present
        else f"forbidden env entries: {forbidden_present}",
    )
    return data


def rule_tool(rule: str) -> str:
    return rule.split("(", 1)[0].strip()


def denies_tool(deny: List[str], tool: str) -> bool:
    for rule in deny:
        if not isinstance(rule, str):
            continue
        if rule.strip() == tool or rule.strip() == f"{tool}(*)":
            return True
    return False


def check_readonly_permissions(label: str, data: Optional[Dict[str, Any]]) -> None:
    if data is None:
        return
    perms = data.get("permissions")
    if not isinstance(perms, dict):
        add(f"readonly.permissions.{label}", False, "permissions object missing")
        return
    add(
        f"readonly.default_mode.{label}",
        perms.get("defaultMode") == "plan",
        f"defaultMode={perms.get('defaultMode')!r}",
    )

    allow = perms.get("allow")
    deny = perms.get("deny")
    allow_ok = isinstance(allow, list) and all(isinstance(x, str) for x in allow)
    deny_ok = isinstance(deny, list) and all(isinstance(x, str) for x in deny)
    if not allow_ok or not deny_ok:
        add(f"readonly.lists.{label}", False, "allow/deny must be string arrays")
        return
    add(f"readonly.lists.{label}", True, "allow/deny are string arrays")

    allow_tools = {rule_tool(rule) for rule in allow}
    missing_allow = [tool for tool in REQUIRED_ALLOW if tool not in allow_tools]
    allow_has_denied = [tool for tool in REQUIRED_DENY if tool in allow_tools]
    add(
        f"readonly.allow.{label}",
        not missing_allow and not allow_has_denied,
        f"allow={allow}"
        if not (missing_allow or allow_has_denied)
        else f"missing_allow={missing_allow} allow_has_denied={allow_has_denied}",
    )

    missing_deny = [tool for tool in REQUIRED_DENY if not denies_tool(deny, tool)]
    add(
        f"readonly.deny.{label}",
        not missing_deny,
        f"deny covers {list(REQUIRED_DENY)}"
        if not missing_deny
        else f"tools not fully denied: {missing_deny}",
    )


def check_wrapper() -> None:
    if not WRAPPER.is_file():
        add("wrapper.exists", False, f"missing {WRAPPER}")
        return
    add("wrapper.exists", True, str(WRAPPER))
    text = read_text(WRAPPER)
    if text is None:
        return

    for name, pattern in (
        ("param.ReadOnly", r"\[switch\]\s*\$ReadOnly"),
        ("param.ShowConfig", r"\[switch\]\s*\$ShowConfig"),
        ("param.UseUserProfile", r"\[switch\]\s*\$UseUserProfile"),
        ("param.Rest.remaining", r"ValueFromRemainingArguments\s*=\s*\$true"),
        ("param.Rest.array", r"\[string\[\]\]\s*\$Rest"),
    ):
        add(f"wrapper.{name}", re.search(pattern, text) is not None, pattern)

    add(
        "wrapper.reads_opencode_key_env",
        "$ApiKey = $env:OPENCODE_API_KEY" in text and "$env:OPENCODE_API_KEY" in text,
        "reads $env:OPENCODE_API_KEY",
    )
    auth_env_re = re.escape(AUTH_TOKEN_ENV)
    add(
        "wrapper.maps_auth_in_process",
        re.search(r"\$env:" + auth_env_re + r"\s*=\s*\$ApiKey\b", text) is not None,
        "assigns auth token env only from the environment-sourced variable",
    )
    literal_auth = re.search(
        r"\$env:" + auth_env_re + r"\s*=\s*(?!\$ApiKey\b|\$null\b)\S+", text
    )
    add(
        "wrapper.no_literal_auth_assignment",
        literal_auth is None,
        "no literal other than $ApiKey/$null assigned to auth token env"
        if literal_auth is None
        else "auth token env assigned from a non-variable literal",
    )
    add(
        "wrapper.removes_anthropic_api_key",
        re.search(r"\$env:ANTHROPIC_API_KEY\s*=\s*\$null", text) is not None,
        "clears ANTHROPIC_API_KEY in the child process environment",
    )
    add(
        "wrapper.endpoint",
        ENDPOINT in text and "ANTHROPIC_BASE_URL" in text,
        "contains the exact Go Anthropic base URL and ANTHROPIC_BASE_URL",
    )
    add(
        "wrapper.model_constant",
        re.search(r"\$PinnedModel\s*=\s*'deepseek-v4\.1-flash'", text) is not None,
        "pins $PinnedModel to deepseek-v4.1-flash",
    )

    pin_env = REQUIRED_MODEL_ENV + EXTRA_MODEL_ENV
    pins_ok = True
    pin_problems: List[str] = []
    for env_name in pin_env:
        pattern = rf"['\"]?{re.escape(env_name)}['\"]?\s*=\s*\$PinnedModel"
        if re.search(pattern, text) is None:
            pins_ok = False
            pin_problems.append(env_name)
    add(
        "wrapper.model_pins",
        pins_ok,
        f"all model env pins set to $PinnedModel: {list(pin_env)}"
        if pins_ok
        else f"not pinned to $PinnedModel: {pin_problems}",
    )
    add(
        "wrapper.top_level_model_pin",
        re.search(r"['\"]model['\"]\s*=\s*\$PinnedModel", text) is not None,
        "model_pins includes top-level model=$PinnedModel",
    )

    off_bad = []
    for env_name, want in OFF_SWITCHES.items():
        pattern = rf"['\"]?{re.escape(env_name)}['\"]?\s*=\s*'{re.escape(want)}'"
        if re.search(pattern, text) is None:
            off_bad.append(env_name)
    add(
        "wrapper.traffic_and_timeout",
        not off_bad,
        "all telemetry/update switches and API_TIMEOUT_MS present"
        if not off_bad
        else f"missing/incorrect: {off_bad}",
    )

    config_ok = (
        "CLAUDE_CONFIG_DIR" in text
        and "if (-not $UseUserProfile)" in text
        and "Join-Path $SeatRoot 'profile-readonly'" in text
        and "Join-Path $SeatRoot 'profile'" in text
    )
    add(
        "wrapper.seat_local_config_dir",
        config_ok,
        "sets seat-local profile/profile-readonly unless -UseUserProfile",
    )

    add(
        "wrapper.show_config_fields",
        all(token in text for token in ("token_source", "token_exported", "env:OPENCODE_API_KEY")),
        "ShowConfig exposes token_source and token_exported only",
    )

    add(
        "wrapper.fail_closed_missing_key",
        re.search(r"if\s*\(\s*-not\s+\$HasKey\s*\)", text) is not None
        and len(re.findall(r"\bexit\s+2\b", text)) >= 2,
        "missing OPENCODE_API_KEY exits 2 (launch and ShowConfig)",
    )

    echo_lines = []
    for line in text.splitlines():
        if not re.search(r"\b(Write-Output|Write-Host|WriteLine|Console\.Out)\b", line):
            continue
        if re.search(
            r"\$(ApiKey|env:OPENCODE_API_KEY|env:" + auth_env_re + r"|env:ANTHROPIC_API_KEY)\b",
            line,
        ):
            echo_lines.append(line.strip())
    add(
        "wrapper.no_secret_echo",
        not echo_lines,
        "no output statement prints credential variables"
        if not echo_lines
        else f"credential output statements: {echo_lines}",
    )

    add(
        "wrapper.no_opencode_assignment",
        re.search(r"\$env:OPENCODE_API_KEY\s*=", text) is None
        and re.search(r"OPENCODE_API_KEY\s*=\s*['\"]", text) is None,
        "never writes a literal OPENCODE_API_KEY value",
    )
    add(
        "wrapper.no_literal_secret_assignment",
        re.search(
            r"(?:" + auth_env_re + r"|ANTHROPIC_API_KEY|OPENCODE_API_KEY)"
            r"\s*[\"']?\s*[:=]\s*['\"][^'\"]+['\"]",
            text,
        )
        is None,
        "no quoted literal assigned to credential env names",
    )
    scan_secret_patterns("wrapper", text)


def check_shim() -> None:
    if not SHIM.is_file():
        add("shim.exists", False, f"missing {SHIM}")
        return
    text = read_text(SHIM) or ""
    ok = (
        "claude-seat2.ps1" in text
        and "%*" in text
        and "powershell.exe" in text
        and "%ERRORLEVEL%" in text
    )
    add("shim.exists", True, str(SHIM))
    add("shim.forwards_args_and_exit", ok, "calls PowerShell wrapper with %* and returns %ERRORLEVEL%")
    scan_secret_patterns("shim", text)


def check_docs() -> None:
    for label, path in (("config_doc", DOC_CONFIG), ("readonly_doc", DOC_READONLY)):
        if not path.is_file():
            add(f"doc.exists.{label}", False, f"missing {path}")
            continue
        add(f"doc.exists.{label}", True, str(path))
        text = read_text(path) or ""
        add(
            f"doc.no_auth_token_literal.{label}",
            AUTH_TOKEN_ENV not in text,
            "docs describe env-only mapping without embedding credential literal",
        )
        scan_secret_patterns(label, text)

    if DOC_CONFIG.is_file():
        text = read_text(DOC_CONFIG) or ""
        needed = [
            ENDPOINT,
            PINNED_MODEL,
            "OPENCODE_API_KEY",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC",
            "API_TIMEOUT_MS",
            "-ShowConfig",
            "-UseUserProfile",
        ]
        missing = [item for item in needed if item not in text]
        add(
            "doc.config_content",
            not missing,
            "documents endpoint, pinned model, env-only key, traffic switches, and wrapper flags"
            if not missing
            else f"missing: {missing}",
        )
    if DOC_READONLY.is_file():
        text = read_text(DOC_READONLY) or ""
        needed = [
            "defaultMode",
            "plan",
            "--tools Read",
            "--permission-mode plan",
            "Edit",
            "Write",
            "NotebookEdit",
            "Bash",
            "WebFetch",
            "WebSearch",
            "Task",
            "Agent",
        ]
        missing = [item for item in needed if item not in text]
        add(
            "doc.readonly_content",
            not missing,
            "documents read-only mode, denied tools, and Claude Code 2.1.314 flags"
            if not missing
            else f"missing: {missing}",
        )


def main() -> int:
    settings = {
        "template": (TEMPLATE, check_settings("template", TEMPLATE)),
        "readonly_template": (RO_TEMPLATE, check_settings("readonly_template", RO_TEMPLATE)),
        "profile": (PROFILE, check_settings("profile", PROFILE)),
        "profile_readonly": (RO_PROFILE, check_settings("profile_readonly", RO_PROFILE)),
    }

    for label in ("readonly_template", "profile_readonly"):
        path, data = settings[label]
        check_readonly_permissions(label, data)

    for writable_label, ro_label in (("template", "readonly_template"), ("profile", "profile_readonly")):
        data = settings[writable_label][1]
        if isinstance(data, dict) and "permissions" in data:
            perms = data.get("permissions")
            bad_mode = isinstance(perms, dict) and perms.get("defaultMode") == "bypassPermissions"
            add(
                f"writable.no_bypass.{writable_label}",
                not bad_mode,
                "writable profile does not enable bypassPermissions",
            )

    pairs = (
        ("profile_matches_template", TEMPLATE, PROFILE),
        ("readonly_profile_matches_template", RO_TEMPLATE, RO_PROFILE),
    )
    for name, template_path, profile_path in pairs:
        try:
            equal = (
                template_path.is_file()
                and profile_path.is_file()
                and template_path.read_bytes() == profile_path.read_bytes()
            )
        except Exception:
            equal = False
        add(name, equal, f"{profile_path.name} is an exact copy of {template_path.name}")

    check_wrapper()
    check_shim()
    check_docs()

    report = {"ok": not errors, "checks": checks, "errors": errors}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
