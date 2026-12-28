#!/usr/bin/env python3
"""Static and effective-config validator for Seat 3 (OpenCode)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SEAT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SEAT_DIR / "opencode.json"
EXE_PATH = SEAT_DIR / "vendor" / "opencode" / "node_modules" / "opencode-windows-x64" / "bin" / "opencode.exe"
PKG_PATH = SEAT_DIR / "vendor" / "opencode" / "node_modules" / "opencode-windows-x64" / "package.json"
RUNTIME = SEAT_DIR / "runtime"
EXPECTED_BIN = "1.19.6"
EXPECTED_MODEL = "deepseek-v4.1-flash"
MODEL_REF = "opencode-go/deepseek-v4.1-flash"
EXPECTED_BASE = "https://opencode.ai/inference/go/openai/v1"
DENY_TOOLS = ["bash", "edit", "write", "task", "webfetch", "websearch", "skill", "todowrite"]
ALLOW_TOOLS = {"read", "glob", "grep"}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def child_env() -> dict[str, str]:
    env = os.environ.copy()
    env["XDG_STATE_HOME"] = str(RUNTIME / "state")
    env["XDG_CACHE_HOME"] = str(RUNTIME / "cache")
    env["XDG_CONFIG_HOME"] = str(RUNTIME / "config")
    env["XDG_DATA_HOME"] = str(RUNTIME / "data")
    env["OPENCODE_DISABLE_AUTOUPDATE"] = "1"
    env["OPENCODE_DISABLE_TELEMETRY"] = "1"
    env["OPENCODE_DISABLE_MODELS_FETCH"] = "1"
    return env


def run_json(argv: list[str], timeout: int = 30) -> tuple[int, Any, str]:
    p = subprocess.run(argv, cwd=str(SEAT_DIR), env=child_env(), capture_output=True, timeout=timeout)
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")
    try:
        doc = json.loads(out)
    except Exception:
        doc = None
    return p.returncode, doc, err


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--skip-effective", action="store_true")
    args = ap.parse_args()
    checks: list[dict[str, Any]] = []

    def chk(cid: str, ok: bool, detail: Any) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    cfg_exists = CONFIG_PATH.is_file()
    chk("config_exists", cfg_exists, str(CONFIG_PATH))
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8")) if cfg_exists else {}
    chk("config_is_v1_shape",
        "provider" in cfg and "permission" in cfg and "agent" in cfg
        and "providers" not in cfg and "permissions" not in cfg and "agents" not in cfg,
        {"v1_keys_present": [k for k in ("provider", "permission", "agent") if k in cfg]})
    chk("model_pinned", cfg.get("model") == MODEL_REF and cfg.get("small_model") == MODEL_REF and cfg.get("default_agent") == "seat3-readonly",
        {"model": cfg.get("model"), "small_model": cfg.get("small_model"), "default_agent": cfg.get("default_agent")})
    prov = (cfg.get("provider") or {}).get("opencode-go") or {}
    opts = prov.get("options") or {}
    chk("provider_go_endpoint", opts.get("baseURL") == EXPECTED_BASE, opts.get("baseURL"))
    chk("provider_npm_openai_compatible", prov.get("npm") == "@ai-sdk/openai-compatible", prov.get("npm"))
    chk("provider_apikey_env_only", opts.get("apiKey") == "{env:OPENCODE_API_KEY}", "template" if opts.get("apiKey") == "{env:OPENCODE_API_KEY}" else "wrong")
    model_names = sorted((prov.get("models") or {}).keys())
    chk("provider_single_pinned_model", model_names == [EXPECTED_MODEL], model_names)
    chk("share_disabled", cfg.get("share") == "disabled", cfg.get("share"))
    chk("autoupdate_off", cfg.get("autoupdate") is False, cfg.get("autoupdate"))

    required_perm = ["edit", "bash", "task", "webfetch", "websearch", "external_directory", "doom_loop", "skill", "question", "todowrite"]
    perm = cfg.get("permission") or {}
    chk("top_permissions_deny_dangerous", all(perm.get(k) == "deny" for k in required_perm),
        {k: perm.get(k) for k in required_perm})
    chk("top_permissions_allow_read_only", all(perm.get(k) == "allow" for k in ("read", "glob", "grep", "list")),
        {k: perm.get(k) for k in ("read", "glob", "grep", "list")})

    ag = (cfg.get("agent") or {}).get("seat3-readonly") or {}
    ag_perm = ag.get("permission") or {}
    ag_tools = ag.get("tools") or {}
    chk("agent_model_pinned", ag.get("model") == MODEL_REF, ag.get("model"))
    chk("agent_permissions_deny_dangerous",
        all(ag_perm.get(k) == "deny" for k in required_perm + ["invalid", "apply_patch"]),
        {k: ag_perm.get(k) for k in required_perm + ["invalid", "apply_patch"]})
    chk("agent_permissions_allow_read_only",
        all(ag_perm.get(k) == "allow" for k in ("read", "glob", "grep", "list")),
        {k: ag_perm.get(k) for k in ("read", "glob", "grep", "list")})
    chk("agent_tools_disable_write_and_shell",
        all(ag_tools.get(k) is False for k in ("invalid", "question", "bash", "task", "webfetch", "todowrite", "websearch", "skill", "apply_patch")),
        ag_tools)

    secret_val = os.environ.get("OPENCODE_API_KEY") or ""
    text = CONFIG_PATH.read_text(encoding="utf-8") if cfg_exists else ""
    chk("config_contains_no_literal_api_key",
        (secret_val == "") or (secret_val not in text),
        "no literal env value found" if not secret_val or secret_val not in text else "SECRET_VALUE_IN_CONFIG")
    chk("api_key_env_present", bool(secret_val), "presence only; value never recorded")

    chk("binary_exists", EXE_PATH.is_file(), str(EXE_PATH))
    pkg_ver = None
    if PKG_PATH.is_file():
        try:
            pkg_ver = json.loads(PKG_PATH.read_text(encoding="utf-8")).get("version")
        except Exception:
            pkg_ver = None
    chk("package_version_pinned", pkg_ver == EXPECTED_BIN, pkg_ver)

    # Sync config to isolated XDG config path (inside seat dir), then verify effective resolution.
    iso_cfg = RUNTIME / "config" / "opencode" / "opencode.json"
    iso_cfg.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(CONFIG_PATH, iso_cfg)
    chk("isolated_config_synced", sha256_file(iso_cfg) == sha256_file(CONFIG_PATH), "byte-identical copy")

    if EXE_PATH.is_file() and not args.skip_effective:
        rc_v, doc_v, err_v = run_json([str(EXE_PATH), "--version"])
        version = (doc_v if isinstance(doc_v, str) else None)
        if version is None:
            try:
                # --version prints plain text, not JSON.
                p = subprocess.run([str(EXE_PATH), "--version"], cwd=str(SEAT_DIR), env=child_env(),
                                   capture_output=True, timeout=30)
                version = p.stdout.decode("utf-8", "replace").strip()
                rc_v = p.returncode
            except Exception:
                version = None
        chk("binary_version_pinned", rc_v == 0 and version == EXPECTED_BIN, version)

        rc_c, doc_c, err_c = run_json([str(EXE_PATH), "debug", "config"])
        chk("effective_config_parses", rc_c == 0 and isinstance(doc_c, dict), {"exit": rc_c, "stderr_tail": err_c[-300:]})
        if isinstance(doc_c, dict):
            p = (doc_c.get("provider") or {}).get("opencode-go") or {}
            o = p.get("options") or {}
            chk("effective_provider_pinned",
                o.get("baseURL") == EXPECTED_BASE and o.get("apiKey") == "***"
                and sorted((p.get("models") or {}).keys()) == [EXPECTED_MODEL],
                {"baseURL": o.get("baseURL"), "apiKey": o.get("apiKey"), "models": sorted((p.get("models") or {}).keys())})
        rc_a, doc_a, err_a = run_json([str(EXE_PATH), "debug", "agent", "seat3-readonly"])
        chk("effective_agent_parses", rc_a == 0 and isinstance(doc_a, dict), {"exit": rc_a, "stderr_tail": err_a[-300:]})
        if isinstance(doc_a, dict):
            tools = doc_a.get("tools") or {}
            chk("effective_agent_tools_read_only",
                all(tools.get(t) is True for t in ("read", "glob", "grep"))
                and all(tools.get(t) is False for t in ("edit", "write", "bash", "task", "webfetch", "websearch", "skill", "todowrite", "question", "invalid")),
                tools)
            eff_perm = doc_a.get("permission") or []
            deny_ok = all(any(r.get("permission") == perm_name and r.get("action") == "deny" for r in eff_perm)
                          for perm_name in ("edit", "bash", "apply_patch", "task", "webfetch", "websearch", "skill", "todowrite", "question"))
            chk("effective_agent_permissions_deny_dangerous", deny_ok,
                sorted({r.get("permission") for r in eff_perm if r.get("action") == "deny"}))
            chk("effective_agent_model_pinned",
                (doc_a.get("model") or {}).get("providerID") == "opencode-go"
                and (doc_a.get("model") or {}).get("modelID") == EXPECTED_MODEL,
                doc_a.get("model"))

    ok = all(c["ok"] for c in checks)
    receipt = {
        "schema": "SWNF_SEAT3_CONFIG_VALIDATION_V1",
        "validated_at_utc": utc_now(),
        "seat_id": "seat3-opencode",
        "ok": ok,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "checks": checks,
        "config_path": str(CONFIG_PATH),
        "config_sha256": sha256_file(CONFIG_PATH) if cfg_exists else None,
        "binary_path": str(EXE_PATH),
        "binary_version": EXPECTED_BIN,
        "model": EXPECTED_MODEL,
        "model_ref": MODEL_REF,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "secret_value_recorded": False,
    }
    if args.out:
        outp = Path(args.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "ok": ok,
        "checks_passed": receipt["checks_passed"],
        "checks_total": receipt["checks_total"],
        "failed": [c for c in checks if not c["ok"]],
        "out": args.out,
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
