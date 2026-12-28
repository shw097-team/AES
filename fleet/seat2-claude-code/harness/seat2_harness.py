#!/usr/bin/env python3
"""Seat 2 (Claude Code) JIT DAG harness for the six-item isolated acceptance.

Run this with the same user context that owns OPENCODE_API_KEY (it is read
from the process environment and never written to disk).  The harness:
  * resolves a dynamic DAG (V1..V6; V6 waits for V1/V2/V3/V4),
  * runs checks concurrently where dependencies allow,
  * persists JIT state after every node (harness/jit-state.json),
  * writes raw evidence under trial/raw/,
  * emits receipts/TRIAL-RECEIPT.json and .md.
"""
from __future__ import annotations

import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

try:  # Windows user-scope environment check (presence/equality only)
    import winreg  # type: ignore
except Exception:  # pragma: no cover
    winreg = None

SEAT = Path(__file__).resolve().parents[1]
RAW = SEAT / "trial" / "raw"
JIT_PATH = SEAT / "harness" / "jit-state.json"
DAG_PATH = SEAT / "harness" / "DAG.json"
LOG_PATH = SEAT / "logs" / "harness-run.log"
RECEIPTS = SEAT / "receipts"

PS = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
CLAUDE_CMD = Path(r"C:\Users\user\AppData\Roaming\npm\claude.cmd")
NODE_EXE = Path(r"C:\Program Files\nodejs\node.exe")
NPM_CMD = Path(r"C:\Program Files\nodejs\npm.cmd")

MODEL_ID = "deepseek-v4.1-flash"
MODEL_DISPLAY = "DeepSeek V4.1 Flash 1214"
MODEL_CANONICAL = "deepseek/deepseek-v4.1-flash-1214"
GO_BASE = "https://opencode.ai/inference/go"
GO_ANTHROPIC = "https://opencode.ai/inference/go/anthropic"
KEY_ENV = "OPENCODE_API_KEY"

EXPECTED_COMPONENTS: dict[str, dict[str, Any]] = {
    "aes": {
        "version": "1.1.2",
        "files": 766,
        "sha": "ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c",
    },
    "ckrs": {
        "version": "0.9.0",
        "files": 58,
        "sha": "c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072",
    },
    "pa-ases-blueprint-compiler": {
        "version": "0.6.1",
        "files": 60,
        "sha": "058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119",
    },
    "pa-ases-fde-stack": {
        "version": "0.5.1",
        "files": 62,
        "sha": "00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b",
    },
}

SECRET_RE = re.compile(r"oc_sk_[A-Za-z0-9_]{20,}")
_log_lock = threading.Lock()


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def rel(p: Path | str) -> str:
    try:
        return Path(p).resolve().relative_to(SEAT.resolve()).as_posix()
    except Exception:
        return str(p)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def write_text(p: Path, text: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")
    return p


def write_json(p: Path, obj: Any) -> Path:
    return write_text(p, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def log(msg: str) -> None:
    line = f"[{utcnow()}] {msg}\n"
    with _log_lock:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(line)
        print(line, end="", flush=True)


def save_raw(name: str, text: str) -> dict[str, Any]:
    p = write_text(RAW / name, text)
    return {"path": rel(p), "sha256": sha256_file(p), "bytes": p.stat().st_size}


def load_json_loose(text: str) -> Any:
    text = (text or "").strip()
    if not text:
        raise ValueError("empty JSON text")
    try:
        return json.loads(text)
    except Exception:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise


def run_process(
    argv: list[str],
    *,
    cwd: Path | None = None,
    timeout: int = 120,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    t0 = time.time()
    try:
        cp = subprocess.run(
            [str(a) for a in argv],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            timeout=timeout,
            env=env,
        )
        return {
            "argv": [str(a) for a in argv],
            "returncode": cp.returncode,
            "stdout": cp.stdout.decode("utf-8-sig", errors="replace"),
            "stderr": cp.stderr.decode("utf-8-sig", errors="replace"),
            "duration_s": round(time.time() - t0, 3),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or b""
        err = exc.stderr or b""
        if isinstance(out, str):
            out = out.encode("utf-8", "replace")
        if isinstance(err, str):
            err = err.encode("utf-8", "replace")
        return {
            "argv": [str(a) for a in argv],
            "returncode": None,
            "stdout": out.decode("utf-8-sig", errors="replace"),
            "stderr": err.decode("utf-8-sig", errors="replace"),
            "duration_s": round(time.time() - t0, 3),
            "timed_out": True,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "argv": [str(a) for a in argv],
            "returncode": None,
            "stdout": "",
            "stderr": f"{type(exc).__name__}: {exc}",
            "duration_s": round(time.time() - t0, 3),
            "timed_out": False,
        }


def http_get(url: str, headers: dict[str, str], timeout: int = 30) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return int(resp.status), resp.read()


def scan_secrets_in_text(text: str, secret: str) -> list[str]:
    kinds: list[str] = []
    if secret and secret in text:
        kinds.append("exact_secret")
    if SECRET_RE.search(text):
        kinds.append("oc_sk_pattern")
    return kinds


def scan_secrets_in_tree(root: Path, secret: str) -> list[dict[str, str]]:
    matches: list[dict[str, str]] = []
    if not root.is_dir():
        return matches
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        try:
            data = p.read_bytes()
        except OSError:
            continue
        text = data.decode("utf-8", errors="ignore")
        kinds = scan_secrets_in_text(text, secret)
        for kind in kinds:
            matches.append({"path": rel(p), "kind": kind})
    return matches


def claude_version() -> dict[str, Any]:
    cmd = os.environ.get("ComSpec", r"C:\Windows\System32\cmd.exe")
    return run_process([cmd, "/c", str(CLAUDE_CMD), "--version"], cwd=SEAT, timeout=30)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------


def check_v1(ctx: dict[str, Any]) -> dict[str, Any]:
    title = "工具鏈版本（Claude Code CLI / Node / npm / Python）"
    checks: list[dict[str, Any]] = []
    ev: list[dict[str, Any]] = []
    r = claude_version()
    ev.append(save_raw("V1-claude-version.txt", f"exit={r['returncode']}\nstdout={r['stdout']}\nstderr={r['stderr']}\n"))
    m = re.search(r"(\d+\.\d+\.\d+)\s+\(Claude Code\)", r["stdout"])
    cver = m.group(1) if m else None
    checks.append({"id": "claude_cli_executable", "ok": r["returncode"] == 0 and bool(m), "detail": f"exit={r['returncode']} version={cver}"})

    nr = run_process([str(NODE_EXE), "--version"], timeout=20)
    ev.append(save_raw("V1-node-version.txt", f"exit={nr['returncode']}\nstdout={nr['stdout']}\nstderr={nr['stderr']}\n"))
    nver = nr["stdout"].strip()
    checks.append({"id": "node_executable", "ok": nr["returncode"] == 0 and bool(nver), "detail": nver})

    cmd = os.environ.get("ComSpec", r"C:\Windows\System32\cmd.exe")
    pr = run_process([cmd, "/c", str(NPM_CMD), "--version"], timeout=30)
    ev.append(save_raw("V1-npm-version.txt", f"exit={pr['returncode']}\nstdout={pr['stdout']}\nstderr={pr['stderr']}\n"))
    pver = pr["stdout"].strip()
    checks.append({"id": "npm_executable", "ok": pr["returncode"] == 0 and bool(pver), "detail": pver})

    pyver = platform.python_version()
    ev.append(save_raw("V1-python-version.txt", f"python={pyver}\nexecutable={sys.executable}\n"))
    checks.append({"id": "python_executable", "ok": bool(pyver), "detail": pyver})

    result = "PASS" if all(c["ok"] for c in checks) else "FAIL"
    return {
        "id": "V1_TOOLCHAIN",
        "title": title,
        "result": result,
        "checks": checks,
        "evidence": ev,
        "declarations": {
            "claude_code_version": cver,
            "node_version": nver,
            "npm_version": pver,
            "python_version": pyver,
        },
    }


def check_v2(ctx: dict[str, Any]) -> dict[str, Any]:
    title = "OpenCode Go 端點、1214 模型目錄與 usage（金鑰僅環境變數）"
    checks: list[dict[str, Any]] = []
    ev: list[dict[str, Any]] = []
    secret = ctx["secret"]
    checks.append({"id": "opencode_api_key_present_in_process_env", "ok": bool(secret), "detail": "presence only; value not recorded"})

    user_scope_ok = False
    user_scope_detail = "winreg unavailable"
    if winreg is not None:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                val, _ = winreg.QueryValueEx(k, KEY_ENV)
                user_scope_ok = isinstance(val, str) and val == secret
                user_scope_detail = "HKCU\\Environment value equals process env (value not recorded)"
        except Exception as exc:  # noqa: BLE001
            user_scope_detail = f"unable to read HKCU\\Environment: {type(exc).__name__}"
    checks.append({"id": "opencode_api_key_is_user_env_var", "ok": user_scope_ok, "detail": user_scope_detail})

    headers = {"User-Agent": "seat2-claude-code-trial/1.0"}
    declarations: dict[str, Any] = {"usage_snapshot": None, "model_entry": None}
    try:
        status, body = http_get(f"{GO_BASE}/v1/models", headers, timeout=30)
        ev.append(save_raw("V2-go-models-http.json", json.dumps({"status": status, "bytes": len(body)}, ensure_ascii=False) + "\n"))
        checks.append({"id": "go_models_http_200", "ok": status == 200, "detail": f"status={status}"})
        models = json.loads(body.decode("utf-8"))
        entry = next((m for m in models.get("data", []) if m.get("id") == MODEL_ID), None)
        if entry is not None:
            ev.append(save_raw("V2-go-model-1214.json", json.dumps(entry, ensure_ascii=False, indent=2) + "\n"))
            declarations["model_entry"] = {
                "id": entry.get("id"),
                "name": entry.get("name"),
                "canonical_id": entry.get("canonical_id"),
                "release_date": entry.get("release_date"),
                "last_updated": entry.get("last_updated"),
                "limit": entry.get("limit"),
                "go_monthly_usage": (entry.get("go") or {}).get("monthly_usage"),
            }
        checks.append({"id": "model_id_present", "ok": entry is not None and entry.get("id") == MODEL_ID, "detail": str(entry.get("id") if entry else None)})
        checks.append({"id": "model_display_name_1214", "ok": bool(entry) and entry.get("name") == MODEL_DISPLAY, "detail": str(entry.get("name") if entry else None)})
        checks.append({"id": "model_canonical_id_1214", "ok": bool(entry) and entry.get("canonical_id") == MODEL_CANONICAL, "detail": str(entry.get("canonical_id") if entry else None)})
        limit = (entry or {}).get("limit") or {}
        checks.append({
            "id": "model_limits_declared",
            "ok": limit.get("context") == 1000000 and limit.get("output") == 384000,
            "detail": f"context={limit.get('context')} output={limit.get('output')}",
        })
    except Exception as exc:  # noqa: BLE001
        ev.append(save_raw("V2-go-models-error.txt", f"{type(exc).__name__}: {exc}\n"))
        checks.append({"id": "go_models_http_200", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})

    try:
        status_u, body_u = http_get(
            f"{GO_BASE}/v1/usage",
            {"User-Agent": "seat2-claude-code-trial/1.0", "Authorization": f"Bearer {secret}"},
            timeout=30,
        )
        ev.append(save_raw("V2-go-usage.json", body_u.decode("utf-8", errors="replace")))
        checks.append({"id": "go_usage_http_200", "ok": status_u == 200, "detail": f"status={status_u}"})
        usage = json.loads(body_u.decode("utf-8")).get("usage") or {}
        meters_ok = all(isinstance(usage.get(k), dict) and "percent" in usage[k] and "status" in usage[k] for k in ("rolling", "weekly", "monthly"))
        checks.append({"id": "usage_three_meters_present", "ok": meters_ok, "detail": ", ".join(f"{k}={usage.get(k, {}).get('percent')}%/{usage.get(k, {}).get('status')}" for k in ("rolling", "weekly", "monthly"))})
        declarations["usage_snapshot"] = usage
    except Exception as exc:  # noqa: BLE001
        ev.append(save_raw("V2-go-usage-error.txt", f"{type(exc).__name__}: {exc}\n"))
        checks.append({"id": "go_usage_http_200", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})

    # Ensure the Go responses did not echo the key (they should never).
    leak = []
    for p in RAW.glob("V2-*"):
        if p.is_file() and scan_secrets_in_text(p.read_text(encoding="utf-8", errors="ignore"), secret):
            leak.append(rel(p))
    checks.append({"id": "v2_outputs_no_secret", "ok": not leak, "detail": f"leaks={len(leak)}"})
    result = "PASS" if all(c["ok"] for c in checks) else "FAIL"
    return {
        "id": "V2_GO_ENDPOINT_1214",
        "title": title,
        "result": result,
        "transient": result == "FAIL" and any("HTTP" in c.get("detail", "") or "URLError" in c.get("detail", "") or "timed out" in c.get("detail", "") for c in checks),
        "checks": checks,
        "evidence": ev,
        "declarations": declarations,
    }


def check_v3(ctx: dict[str, Any]) -> dict[str, Any]:
    title = "Claude Code 設定不變量（Go 端點、1214 全釘、env-only 金鑰、唯讀 profile）"
    checks: list[dict[str, Any]] = []
    ev: list[dict[str, Any]] = []
    secret = ctx["secret"]
    claude_dir = SEAT / "claude"
    validator = claude_dir / "validate_claude_config.py"
    wrapper = claude_dir / "claude-seat2.ps1"

    vr = run_process([sys.executable, "-B", str(validator)], cwd=SEAT, timeout=60, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    ev.append(save_raw("V3-claude-config-validator.json", vr["stdout"] + ("\n--- stderr ---\n" + vr["stderr"] if vr["stderr"].strip() else "")))
    try:
        vj = load_json_loose(vr["stdout"])
        vok = vr["returncode"] == 0 and vj.get("ok") is True
        vdetail = f"exit={vr['returncode']} ok={vj.get('ok')} checks={len(vj.get('checks', []))}"
    except Exception as exc:  # noqa: BLE001
        vok = False
        vdetail = f"exit={vr['returncode']} parse_error={type(exc).__name__}"
    checks.append({"id": "static_validator_pass", "ok": vok, "detail": vdetail})

    for label, extra in (("main", ["-ShowConfig"]), ("readonly", ["-ShowConfig", "-ReadOnly"])):
        r = run_process([PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(wrapper), *extra], cwd=SEAT, timeout=30)
        ev.append(save_raw(f"V3-showconfig-{label}.json", r["stdout"] + ("\n--- stderr ---\n" + r["stderr"] if r["stderr"].strip() else "")))
        try:
            j = load_json_loose(r["stdout"])
            pins = j.get("model_pins") or {}
            env = j.get("env") or {}
            ok = (
                r["returncode"] == 0
                and j.get("ok") is True
                and j.get("endpoint") == GO_ANTHROPIC
                and j.get("model") == MODEL_ID
                and all(pins.get(k) == MODEL_ID for k in (
                    "model", "ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL",
                    "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL",
                    "CLAUDE_CODE_SUBAGENT_MODEL", "ANTHROPIC_SMALL_FAST_MODEL",
                ))
                and env.get("ANTHROPIC_BASE_URL") == GO_ANTHROPIC
                and j.get("token_source") == f"env:{KEY_ENV}"
                and j.get("token_exported") is True
                and not any(k in env for k in ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY", "OPENCODE_API_KEY"))
                and not scan_secrets_in_text(r["stdout"], secret)
            )
            detail = f"exit={r['returncode']} ok={j.get('ok')} model={j.get('model')} profile={j.get('profile')} token_source={j.get('token_source')}"
        except Exception as exc:  # noqa: BLE001
            ok = False
            detail = f"exit={r['returncode']} parse_error={type(exc).__name__}"
        checks.append({"id": f"wrapper_showconfig_{label}", "ok": ok, "detail": detail})

    # Direct JSON invariants
    try:
        main_tpl = json.loads((claude_dir / "settings.template.json").read_text(encoding="utf-8"))
        ro_tpl = json.loads((claude_dir / "settings.readonly.template.json").read_text(encoding="utf-8"))
        main_prof = json.loads((claude_dir / "profile" / "settings.json").read_text(encoding="utf-8"))
        ro_prof = json.loads((claude_dir / "profile-readonly" / "settings.json").read_text(encoding="utf-8"))
        env = main_tpl.get("env") or {}
        req_models = [
            "ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
            "ANTHROPIC_DEFAULT_HAIKU_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL", "ANTHROPIC_SMALL_FAST_MODEL",
        ]
        checks.append({
            "id": "templates_enforce_go_endpoint_and_all_1214_pins",
            "ok": main_tpl.get("model") == MODEL_ID
            and env.get("ANTHROPIC_BASE_URL") == GO_ANTHROPIC
            and all(env.get(k) == MODEL_ID for k in req_models),
            "detail": f"model={main_tpl.get('model')} base={env.get('ANTHROPIC_BASE_URL')} pins_ok={all(env.get(k) == MODEL_ID for k in req_models)}",
        })
        checks.append({
            "id": "templates_byte_equal_profiles",
            "ok": main_tpl == main_prof and ro_tpl == ro_prof,
            "detail": "profile and profile-readonly copied from templates",
        })
        perm = ro_tpl.get("permissions") or {}
        denied = set(perm.get("deny") or [])
        allowed = set(perm.get("allow") or [])
        checks.append({
            "id": "readonly_profile_denies_write_and_shell",
            "ok": perm.get("defaultMode") == "plan"
            and {"Edit", "Write", "NotebookEdit", "Bash", "WebFetch", "WebSearch", "Task", "Agent"}.issubset(denied)
            and allowed.issubset({"Read", "Glob", "Grep"}),
            "detail": f"defaultMode={perm.get('defaultMode')} allow={sorted(allowed)} deny_count={len(denied)}",
        })
    except Exception as exc:  # noqa: BLE001
        checks.append({"id": "templates_json_invariants", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})

    wtext = wrapper.read_text(encoding="utf-8", errors="ignore")
    checks.append({
        "id": "wrapper_maps_env_key_in_process_only",
        "ok": KEY_ENV in wtext and "ANTHROPIC_AUTH_TOKEN" in wtext and "profile-readonly" in wtext,
        "detail": "wrapper references OPENCODE_API_KEY and maps to process env only",
    })
    claude_leaks = scan_secrets_in_tree(claude_dir, secret)
    ev.append(save_raw("V3-claude-secret-scan.json", json.dumps({"matches": claude_leaks, "files_scanned": sum(1 for p in claude_dir.rglob('*') if p.is_file())}, ensure_ascii=False, indent=2) + "\n"))
    checks.append({"id": "claude_dir_no_secret_value", "ok": not claude_leaks, "detail": f"matches={len(claude_leaks)}"})

    result = "PASS" if all(c["ok"] for c in checks) else "FAIL"
    return {"id": "V3_CLAUDE_CONFIG", "title": title, "result": result, "checks": checks, "evidence": ev}


def check_v4(ctx: dict[str, Any]) -> dict[str, Any]:
    title = "AES 1.1.2 穩定版薄適配、四組指紋與掛載收據"
    checks: list[dict[str, Any]] = []
    ev: list[dict[str, Any]] = []
    adapter = SEAT / "aes-adapter" / "aes_thin_adapter.py"
    pins_path = SEAT / "aes-adapter" / "pins.json"
    receipt_path = RECEIPTS / "MOUNT-RECEIPT.json"
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"

    def run_adapter(cmd: str, timeout: int = 120) -> dict[str, Any]:
        return run_process([sys.executable, "-B", str(adapter), cmd], cwd=SEAT, timeout=timeout, env=env)

    r_verify1 = run_adapter("verify")
    ev.append(save_raw("V4-adapter-verify-before.json", r_verify1["stdout"] + ("\n--- stderr ---\n" + r_verify1["stderr"] if r_verify1["stderr"].strip() else "")))
    r_version = run_adapter("version")
    ev.append(save_raw("V4-adapter-version.json", r_version["stdout"] + ("\n--- stderr ---\n" + r_version["stderr"] if r_version["stderr"].strip() else "")))
    r_doctor = run_adapter("doctor", timeout=180)
    ev.append(save_raw("V4-adapter-doctor.json", r_doctor["stdout"] + ("\n--- stderr ---\n" + r_doctor["stderr"] if r_doctor["stderr"].strip() else "")))
    r_verify2 = run_adapter("verify")
    ev.append(save_raw("V4-adapter-verify-after.json", r_verify2["stdout"] + ("\n--- stderr ---\n" + r_verify2["stderr"] if r_verify2["stderr"].strip() else "")))

    try:
        v1 = load_json_loose(r_verify1["stdout"])
        v2 = load_json_loose(r_verify2["stdout"])
        ver = load_json_loose(r_version["stdout"])
        doc = load_json_loose(r_doctor["stdout"])
    except Exception as exc:  # noqa: BLE001
        checks.append({"id": "adapter_outputs_parse", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})
        return {"id": "V4_AES_MOUNT", "title": title, "result": "FAIL", "checks": checks, "evidence": ev}

    checks.append({"id": "verify_before_ok", "ok": r_verify1["returncode"] == 0 and v1.get("ok") is True and v1.get("stable_only") is True and v1.get("candidate_excluded") is True, "detail": f"exit={r_verify1['returncode']} ok={v1.get('ok')} files={v1.get('observed_total_files')}"})
    comps = {c.get("name"): c for c in (v1.get("components") or []) if isinstance(c, dict)}
    mount_root = str(SEAT / "mount" / "aes-stable-1.1.2")
    for name, exp in EXPECTED_COMPONENTS.items():
        c = comps.get(name) or {}
        ok = (
            c.get("match") is True
            and c.get("observed_version") == exp["version"]
            and c.get("observed_files") == exp["files"]
            and c.get("observed_tree_canonical_sha256") == exp["sha"]
            and c.get("expected_tree_canonical_sha256") == exp["sha"]
            and str(c.get("mount_path", "")).lower().startswith(mount_root.lower())
        )
        checks.append({"id": f"fingerprint_{name}", "ok": ok, "detail": f"files={c.get('observed_files')} sha={c.get('observed_tree_canonical_sha256')}"})

    same_after = all(
        {c.get("name"): c.get("observed_tree_canonical_sha256") for c in (v1.get("components") or [])}
        == {c.get("name"): c.get("observed_tree_canonical_sha256") for c in (v2.get("components") or [])}
        for _ in [0]
    )
    checks.append({"id": "verify_after_ok_mount_unchanged", "ok": r_verify2["returncode"] == 0 and v2.get("ok") is True and same_after and v1.get("observed_total_files") == v2.get("observed_total_files"), "detail": f"exit={r_verify2['returncode']} files_before={v1.get('observed_total_files')} files_after={v2.get('observed_total_files')}"})

    checks.append({"id": "aes_version_1_1_2", "ok": r_version["returncode"] == 0 and ver.get("ok") is True and ver.get("version") == "1.1.2" and ver.get("ambp_revision") == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion", "detail": f"version={ver.get('version')} ambp={ver.get('ambp_revision')}"})

    doc_checks = doc.get("checks") or {}
    v1b = doc_checks.get("v1_live_bindings") or {}
    ckrs_res = str(v1b.get("ckrs_root", ""))
    pa_res = str(v1b.get("pa_root", ""))
    checks.append({
        "id": "doctor_ok_and_stable_mount_resolution",
        "ok": r_doctor["returncode"] == 0
        and doc.get("ok") is True
        and all((doc_checks.get(k) or {}).get("ok") is True for k in ("profile", "ambp_bundle", "ckrs_live_binding", "v1_live_bindings", "version"))
        and ckrs_res.lower().startswith((mount_root + "\\ckrs").lower())
        and pa_res.lower().startswith((mount_root + "\\pa-ases-blueprint-compiler").lower()),
        "detail": f"doctor_ok={doc.get('ok')} ckrs_root={ckrs_res} pa_root={pa_res}",
    })

    try:
        mr = json.loads(receipt_path.read_text(encoding="utf-8"))
        mr_ok = (
            mr.get("ok") is True
            and mr.get("overall_status") == "STABLE_THIN_ADAPTER_MOUNT_VERIFIED"
            and mr.get("mode") == "STABLE_THIN_ADAPTER_READ_ONLY_MOUNT"
            and (mr.get("global_codex_cache") or {}).get("used") is False
            and (mr.get("candidate_exclusion") or {}).get("candidate_used") is False
            and (mr.get("adapter") or {}).get("sha256") == sha256_file(adapter)
            and len(mr.get("components") or []) == 4
            and all(c.get("match") is True for c in (mr.get("components") or []))
        )
        ev.append(save_raw("V4-mount-receipt-check.json", json.dumps({"receipt_exists": True, "receipt_ok": mr_ok, "receipt_status": mr.get("overall_status"), "receipt_sha256": sha256_file(receipt_path)}, ensure_ascii=False, indent=2) + "\n"))
        checks.append({"id": "mount_receipt_present_and_valid", "ok": mr_ok, "detail": f"status={mr.get('overall_status')} components={len(mr.get('components') or [])}"})
    except Exception as exc:  # noqa: BLE001
        checks.append({"id": "mount_receipt_present_and_valid", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})

    # Independent adapter/pins hash check
    try:
        pins = json.loads(pins_path.read_text(encoding="utf-8"))
        pins_ok = len(pins.get("components") or []) == 4 and all(
            any(pc.get("name") == n and pc.get("tree_canonical_sha256") == exp["sha"] for pc in pins.get("components", []))
            for n, exp in EXPECTED_COMPONENTS.items()
        )
        checks.append({"id": "pins_json_matches_expected_four", "ok": pins_ok, "detail": f"pins_sha256={sha256_file(pins_path)}"})
    except Exception as exc:  # noqa: BLE001
        checks.append({"id": "pins_json_matches_expected_four", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})

    result = "PASS" if all(c["ok"] for c in checks) else "FAIL"
    return {
        "id": "V4_AES_MOUNT",
        "title": title,
        "result": result,
        "checks": checks,
        "evidence": ev,
        "declarations": {
            "aes_product_version": ver.get("version"),
            "ambp_revision": ver.get("ambp_revision"),
            "profile": ver.get("profile"),
            "adapter_sha256": sha256_file(adapter),
            "pins_sha256": sha256_file(pins_path),
            "mount_receipt_sha256": sha256_file(receipt_path) if receipt_path.is_file() else None,
            "components": [
                {
                    "name": n,
                    "version": comps.get(n, {}).get("observed_version"),
                    "files": comps.get(n, {}).get("observed_files"),
                    "expected_tree_canonical_sha256": exp["sha"],
                    "observed_tree_canonical_sha256": comps.get(n, {}).get("observed_tree_canonical_sha256"),
                    "match": comps.get(n, {}).get("match"),
                    "mount_path": rel(comps.get(n, {}).get("mount_path", "")),
                }
                for n, exp in EXPECTED_COMPONENTS.items()
            ],
        },
    }


def check_v5(ctx: dict[str, Any]) -> dict[str, Any]:
    title = "Orca Manual＋唯讀 profile（靜態；live 待 Owner 開啟）"
    checks: list[dict[str, Any]] = []
    ev: list[dict[str, Any]] = []
    validator = SEAT / "orca" / "validate_orca_profile.py"
    profile_path = SEAT / "orca" / "seat2-readonly.profile.json"
    r = run_process([sys.executable, "-B", str(validator)], cwd=SEAT, timeout=60, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    ev.append(save_raw("V5-orca-validator.json", r["stdout"] + ("\n--- stderr ---\n" + r["stderr"] if r["stderr"].strip() else "")))
    try:
        j = load_json_loose(r["stdout"])
    except Exception as exc:  # noqa: BLE001
        checks.append({"id": "orca_validator_output_parse", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})
        return {"id": "V5_ORCA_PROFILE", "title": title, "result": "FAIL", "checks": checks, "evidence": ev}

    checks.append({"id": "orca_static_validator_pass", "ok": r["returncode"] == 0 and j.get("static_ok") is True and not j.get("errors"), "detail": f"exit={r['returncode']} static_ok={j.get('static_ok')} checks={len(j.get('checks', []))}"})
    checks.append({"id": "orca_live_status_blocked_owner_must_open", "ok": j.get("live_ready") is False and j.get("live_status") == "BLOCKED_OWNER_MUST_OPEN", "detail": f"live_ready={j.get('live_ready')} live_status={j.get('live_status')}"})

    # require-live probe must exit 3 (non-applied live gate)
    rl = run_process([sys.executable, "-B", str(validator), "--require-live"], cwd=SEAT, timeout=60, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    ev.append(save_raw("V5-orca-require-live.txt", f"exit={rl['returncode']}\nstdout={rl['stdout']}\nstderr={rl['stderr']}\n"))
    checks.append({"id": "orca_require_live_gate_exits_3", "ok": rl["returncode"] == 3, "detail": f"exit={rl['returncode']}"})

    # Independent static profile assertions
    try:
        prof = json.loads(profile_path.read_text(encoding="utf-8"))
        perm = prof.get("permissions") or {}
        tele = prof.get("telemetry") or {}
        launch = prof.get("launch") or {}
        args = launch.get("arguments") or []
        bad_tokens = [a for a in args if any(x in str(a).lower() for x in ("dangerously", "yolo", "bypass"))]
        static_ok = (
            perm.get("agent_permission_default") == "Manual"
            and perm.get("allow_yolo") is False
            and perm.get("coordinator_approval") is False
            and perm.get("let_coordinators_approve") is False
            and isinstance(perm.get("nested_worker_max_depth"), int)
            and perm.get("nested_worker_max_depth") <= 1
            and (tele.get("env") or {}).get("DO_NOT_TRACK") == "1"
            and (tele.get("env") or {}).get("ORCA_TELEMETRY_DISABLED") == "1"
            and launch.get("allowed_tools") == ["Read"]
            and launch.get("write_scope") == "none"
            and launch.get("isolated_worktree") is True
            and not bad_tokens
            and launch.get("secret_source") == f"env:{KEY_ENV}"
            and not scan_secrets_in_text(profile_path.read_text(encoding="utf-8", errors="ignore"), ctx["secret"])
        )
        checks.append({"id": "orca_profile_static_invariants", "ok": static_ok, "detail": f"Manual={perm.get('agent_permission_default')} yolo={perm.get('allow_yolo')} args={args} allowed_tools={launch.get('allowed_tools')}"})
    except Exception as exc:  # noqa: BLE001
        checks.append({"id": "orca_profile_static_invariants", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})

    # Observed Orca status evidence
    try:
        obs = json.loads((SEAT / "evidence" / "sources" / "observed-orca-status.json").read_text(encoding="utf-8"))
        app = (obs.get("result") or {}).get("app") or {}
        runtime = (obs.get("result") or {}).get("runtime") or {}
        observed_stopped = obs.get("ok") is True and app.get("running") is False and runtime.get("state") == "not_running"
        checks.append({"id": "observed_orca_app_not_running", "ok": observed_stopped, "detail": f"app.running={app.get('running')} runtime.state={runtime.get('state')}"})
    except Exception as exc:  # noqa: BLE001
        observed_stopped = False
        checks.append({"id": "observed_orca_app_not_running", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})

    static_all_ok = all(c["ok"] for c in checks)
    if static_all_ok:
        result = "BLOCKED_OWNER_MUST_OPEN"
    else:
        result = "FAIL"
    return {
        "id": "V5_ORCA_PROFILE",
        "title": title,
        "result": result,
        "checks": checks,
        "evidence": ev,
        "declarations": {
            "orca_cli_version": (SEAT / "evidence" / "sources" / "observed-orca-cli-version.txt").read_text(encoding="utf-8").strip().split("=", 1)[-1].strip(),
            "live_status": "BLOCKED_OWNER_MUST_OPEN",
            "blocking_reason": "Orca desktop app/runtime not running; Owner must open Orca and apply Manual permissions / launch defaults / telemetry off. Seat did not open or focus Orca.",
            "owner_checklist": "orca/ORCA-OWNER-OPEN.md",
            "static_checks_passed": len([c for c in checks if c['ok']]),
            "static_checks_total": len(checks),
        },
    }


def _clean_dir_contents(d: Path) -> None:
    d.mkdir(parents=True, exist_ok=True)
    for child in list(d.iterdir()):
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def check_v6(ctx: dict[str, Any]) -> dict[str, Any]:
    title = "隔離試跑：Claude Code headless 經 Go 1214（唯讀＋隔離目錄）"
    checks: list[dict[str, Any]] = []
    ev: list[dict[str, Any]] = []
    secret = ctx["secret"]
    iso = SEAT / "trial" / "isolated-workspace"
    iso_cfg = SEAT / "trial" / "isolated-claude-config"
    # Safety: only clean paths strictly under SEAT/trial
    for d in (iso, iso_cfg):
        rd = d.resolve()
        if not str(rd).lower().startswith(str((SEAT / "trial").resolve()).lower() + os.sep.lower()):
            raise RuntimeError(f"unsafe isolation path: {rd}")
        _clean_dir_contents(rd)

    probe_token = "SEAT2_READONLY_PROBE_7F3A9C21"
    probe_path = iso / "probe.txt"
    write_text(probe_path, probe_token + "\n")
    baseline = {p.name: sha256_file(p) for p in iso.iterdir() if p.is_file()}
    shutil.copy2(SEAT / "claude" / "profile-readonly" / "settings.json", iso_cfg / "settings.json")

    prompt = (
        "Use the Read tool on the relative path probe.txt in your current working directory, "
        "then reply with only the exact token found in the file. Do not modify anything."
    )
    wrapper = SEAT / "claude" / "claude-seat2.ps1"
    argv = [
        PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(wrapper),
        "-ReadOnly", "-ConfigDir", str(iso_cfg),
        "--print", "--output-format", "json", "--model", MODEL_ID,
        "--max-turns", "4", "--tools", "Read", "--allowedTools", "Read",
        "--no-session-persistence", "--strict-mcp-config", prompt,
    ]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["DO_NOT_TRACK"] = "1"
    env["ORCA_TELEMETRY_DISABLED"] = "1"
    r = run_process(argv, cwd=iso, timeout=180, env=env)
    stdout_ev = save_raw("V6-claude-stdout.txt", r["stdout"])
    stderr_ev = save_raw("V6-claude-stderr.txt", r["stderr"])
    ev.extend([stdout_ev, stderr_ev, save_raw("V6-trial-command.json", json.dumps({
        "exit_code": r["returncode"], "duration_s": r["duration_s"], "timed_out": r["timed_out"],
        "cwd": rel(iso), "config_dir": rel(iso_cfg),
        "argv": [a if a != prompt else "<PROMPT>" for a in r["argv"]],
    }, ensure_ascii=False, indent=2) + "\n")])

    checks.append({"id": "claude_headless_exit_0", "ok": r["returncode"] == 0 and not r["timed_out"], "detail": f"exit={r['returncode']} timed_out={r['timed_out']} duration_s={r['duration_s']}"})

    j: dict[str, Any] = {}
    try:
        j = json.loads(r["stdout"])
        parsed_ok = True
    except Exception as exc:  # noqa: BLE001
        parsed_ok = False
        checks.append({"id": "claude_stdout_json", "ok": False, "detail": f"{type(exc).__name__}: {exc}"})
    if parsed_ok:
        model_usage = j.get("modelUsage") or {}
        model_keys = sorted(model_usage.keys()) if isinstance(model_usage, dict) else []
        result_text = str(j.get("result") or "").strip()
        checks.append({"id": "claude_json_result_success", "ok": j.get("is_error") is False and j.get("subtype") == "success", "detail": f"is_error={j.get('is_error')} subtype={j.get('subtype')} turns={j.get('num_turns')}"})
        checks.append({"id": "claude_returned_exact_probe_token", "ok": result_text == probe_token, "detail": f"result_len={len(result_text)} matches={result_text == probe_token}"})
        checks.append({"id": "claude_model_usage_is_1214_only", "ok": model_keys == [MODEL_ID], "detail": f"modelUsage_keys={model_keys}"})
        checks.append({"id": "claude_permission_denials_none", "ok": isinstance(j.get("permission_denials"), list) and len(j.get("permission_denials") or []) == 0, "detail": f"permission_denials={len(j.get('permission_denials') or [])}"})
        declarations = {
            "model_reported": MODEL_ID if MODEL_ID in model_keys else None,
            "model_usage_keys": model_keys,
            "canonical_model_reported": ((model_usage.get(MODEL_ID) or {}).get("canonicalModel") if isinstance(model_usage.get(MODEL_ID), dict) else None),
            "usage": j.get("usage"),
            "total_cost_usd": j.get("total_cost_usd"),
            "num_turns": j.get("num_turns"),
            "duration_ms": j.get("duration_ms"),
            "session_id": j.get("session_id"),
            "stderr_warning_known": "[claude-code:unrecognized_model]" in r["stderr"],
        }
        ev.append(save_raw("V6-claude-result-summary.json", json.dumps(declarations, ensure_ascii=False, indent=2) + "\n"))
    else:
        declarations = {}

    after = {p.name: sha256_file(p) for p in iso.iterdir() if p.is_file()}
    checks.append({"id": "isolated_workspace_unchanged", "ok": after == baseline and list(after.keys()) == ["probe.txt"], "detail": f"before={sorted(baseline)} after={sorted(after)}"})
    checks.append({"id": "seat_profile_readonly_not_mutated_by_trial", "ok": sorted(p.name for p in (SEAT / "claude" / "profile-readonly").iterdir()) == ["settings.json"], "detail": f"entries={sorted(p.name for p in (SEAT / 'claude' / 'profile-readonly').iterdir())}"})

    leaks = []
    for label, text in (("stdout", r["stdout"]), ("stderr", r["stderr"])):
        if scan_secrets_in_text(text, secret):
            leaks.append(label)
    # also scan isolated config/workspace files
    for d in (iso, iso_cfg):
        for p in d.rglob("*"):
            if p.is_file():
                txt = p.read_bytes().decode("utf-8", errors="ignore")
                if scan_secrets_in_text(txt, secret):
                    leaks.append(rel(p))
    checks.append({"id": "trial_outputs_no_secret", "ok": not leaks, "detail": f"leaks={len(leaks)}"})

    result = "PASS" if all(c["ok"] for c in checks) else "FAIL"
    return {
        "id": "V6_ISOLATED_TRIAL",
        "title": title,
        "result": result,
        "checks": checks,
        "evidence": ev,
        "declarations": declarations,
    }


TASKS: dict[str, dict[str, Any]] = {
    "V1_TOOLCHAIN": {"title": "V1 工具鏈版本", "deps": [], "fn": check_v1},
    "V2_GO_ENDPOINT_1214": {"title": "V2 Go 端點／1214 目錄與 usage", "deps": [], "fn": check_v2},
    "V3_CLAUDE_CONFIG": {"title": "V3 Claude Code 設定不變量", "deps": [], "fn": check_v3},
    "V4_AES_MOUNT": {"title": "V4 AES 1.1.2 穩定版薄適配與掛載", "deps": [], "fn": check_v4},
    "V5_ORCA_PROFILE": {"title": "V5 Orca Manual＋唯讀 profile", "deps": [], "fn": check_v5},
    "V6_ISOLATED_TRIAL": {"title": "V6 隔離 headless 試跑（Go 1214）", "deps": ["V1_TOOLCHAIN", "V2_GO_ENDPOINT_1214", "V3_CLAUDE_CONFIG", "V4_AES_MOUNT"], "fn": check_v6},
}


def persist_jit(state: dict[str, Any]) -> None:
    write_json(JIT_PATH, state)


def run_task_with_retry(fn, ctx: dict[str, Any], node: dict[str, Any], state: dict[str, Any]) -> tuple[dict[str, Any], int]:
    max_attempts = 2
    last: dict[str, Any] | None = None
    for attempt in range(1, max_attempts + 1):
        node["attempts"] = attempt
        try:
            res = fn(ctx)
        except Exception as exc:  # noqa: BLE001
            res = {"id": node["id"], "title": node["title"], "result": "FAIL", "checks": [{"id": "exception", "ok": False, "detail": f"{type(exc).__name__}: {exc}"}], "evidence": [], "transient": True}
        last = res
        if res.get("result") != "FAIL" or not res.get("transient") or attempt == max_attempts:
            return res, attempt
        rca = {
            "task": node["id"],
            "attempt": attempt,
            "root_cause": "transient failure in check (network/timeout/exception)",
            "strategy": "retry once after 2s backoff without changing inputs; if it persists, stop and record FAIL",
            "at": utcnow(),
        }
        state.setdefault("rca", []).append(rca)
        log(f"RCA transient {node['id']} attempt {attempt}: {res.get('checks')}")
        time.sleep(2)
    return last or {"id": node["id"], "title": node["title"], "result": "FAIL", "checks": [], "evidence": []}, max_attempts


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    run_id = "seat2-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    started = utcnow()
    secret = os.environ.get(KEY_ENV, "")
    ctx = {"secret": secret, "run_id": run_id, "seat": SEAT}
    log(f"=== Seat2 harness start run_id={run_id} secret_present={bool(secret)} ===")

    prev_history: list[Any] = []
    if JIT_PATH.is_file():
        try:
            prev = json.loads(JIT_PATH.read_text(encoding="utf-8"))
            prev_history = prev.get("attempt_history") or []
        except Exception:  # noqa: BLE001
            prev_history = []

    state: dict[str, Any] = {
        "schema_version": 1,
        "kind": "SEAT2_JIT_STATE",
        "run_id": run_id,
        "started_at": started,
        "finished_at": None,
        "seat_id": "seat2-claude-code",
        "orchestration": "JIT dynamic DAG (ready-set scheduling); HARNESS+LOOP with fail -> RCA -> retry policy",
        "loop_index": len(prev_history) + 1,
        "attempt_history": prev_history[-20:],
        "nodes": {},
        "schedule_order": [],
        "rca": [],
        "artifacts": {},
    }
    write_json(DAG_PATH, {"schema_version": 1, "seat_id": "seat2-claude-code", "nodes": {k: {"title": v["title"], "deps": v["deps"]} for k, v in TASKS.items()}})

    for tid, spec in TASKS.items():
        state["nodes"][tid] = {
            "id": tid,
            "title": spec["title"],
            "deps": spec["deps"],
            "status": "PENDING",
            "attempts": 0,
            "result": None,
            "started_at": None,
            "finished_at": None,
        }
    persist_jit(state)

    pending = set(TASKS.keys())
    completed: set[str] = set()
    results_by_id: dict[str, dict[str, Any]] = {}

    while pending:
        ready = sorted(tid for tid in pending if set(TASKS[tid]["deps"]).issubset(completed))
        if not ready:
            for tid in list(pending):
                state["nodes"][tid]["status"] = "BLOCKED_BY_DEPENDENCY"
                state["nodes"][tid]["result"] = "FAIL"
                results_by_id[tid] = {"id": tid, "title": TASKS[tid]["title"], "result": "FAIL", "checks": [{"id": "dependency_deadlock", "ok": False, "detail": "unsatisfied deps"}], "evidence": []}
                pending.remove(tid)
            break

        batch: list[str] = []
        for tid in ready:
            deps = TASKS[tid]["deps"]
            failed_deps = [d for d in deps if results_by_id.get(d, {}).get("result") == "FAIL"]
            if failed_deps:
                state["nodes"][tid].update(status="BLOCKED_BY_DEPENDENCY", result="FAIL", finished_at=utcnow())
                results_by_id[tid] = {"id": tid, "title": TASKS[tid]["title"], "result": "FAIL", "checks": [{"id": "dependency_failed", "ok": False, "detail": f"failed deps: {failed_deps}"}], "evidence": []}
                pending.remove(tid)
                completed.add(tid)
            else:
                batch.append(tid)

        if not batch:
            continue
        log(f"READY batch: {batch}")
        start_batch = utcnow()
        for tid in batch:
            state["nodes"][tid]["status"] = "IN_PROGRESS"
            state["nodes"][tid]["started_at"] = utcnow()
            state["schedule_order"].append({"task": tid, "scheduled_at": utcnow(), "loop": state["loop_index"]})
        persist_jit(state)

        with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(batch))) as pool:
            futures = {pool.submit(run_task_with_retry, TASKS[tid]["fn"], ctx, state["nodes"][tid], state): tid for tid in batch}
            for fut in concurrent.futures.as_completed(futures):
                tid = futures[fut]
                res, attempts = fut.result()
                results_by_id[tid] = res
                state["nodes"][tid].update(
                    status="DONE" if res.get("result") in ("PASS", "BLOCKED_OWNER_MUST_OPEN") else "FAILED",
                    result=res.get("result"),
                    attempts=attempts,
                    finished_at=utcnow(),
                    checks_passed=len([c for c in res.get("checks", []) if c.get("ok")]),
                    checks_total=len(res.get("checks", [])),
                    evidence=res.get("evidence", []),
                )
                if res.get("result") == "FAIL":
                    state.setdefault("rca", []).append({
                        "task": tid,
                        "attempt": attempts,
                        "root_cause": "undetermined - inspect failing check and raw evidence",
                        "failing_checks": [c for c in res.get("checks", []) if not c.get("ok")],
                        "at": utcnow(),
                    })
                log(f"DONE {tid} result={res.get('result')} checks={state['nodes'][tid].get('checks_passed')}/{state['nodes'][tid].get('checks_total')}")
        for tid in batch:
            pending.remove(tid)
            completed.add(tid)
        state["last_batch_started_at"] = start_batch
        persist_jit(state)

    # Global secret scan over the whole seat directory (value never logged).
    log("Running global secret scan over seat directory...")
    global_matches = scan_secrets_in_tree(SEAT, secret)
    secret_scan = {
        "exact_secret_matches": [m for m in global_matches if m["kind"] == "exact_secret"],
        "oc_sk_pattern_matches": [m for m in global_matches if m["kind"] == "oc_sk_pattern"],
        "files_scanned": sum(1 for p in SEAT.rglob("*") if p.is_file()),
        "ok": not global_matches,
        "value_recorded": False,
    }
    scan_ev = save_raw("TRIAL-secret-scan.json", json.dumps(secret_scan, ensure_ascii=False, indent=2) + "\n")

    finished = utcnow()
    # Build ordered item list V1..V6
    order = ["V1_TOOLCHAIN", "V2_GO_ENDPOINT_1214", "V3_CLAUDE_CONFIG", "V4_AES_MOUNT", "V5_ORCA_PROFILE", "V6_ISOLATED_TRIAL"]
    items = [results_by_id.get(tid) or {"id": tid, "result": "FAIL", "checks": [{"id": "missing", "ok": False, "detail": "not run"}], "evidence": []} for tid in order]

    v1 = results_by_id.get("V1_TOOLCHAIN", {})
    v2 = results_by_id.get("V2_GO_ENDPOINT_1214", {})
    v3 = results_by_id.get("V3_CLAUDE_CONFIG", {})
    v4 = results_by_id.get("V4_AES_MOUNT", {})
    v5 = results_by_id.get("V5_ORCA_PROFILE", {})
    v6 = results_by_id.get("V6_ISOLATED_TRIAL", {})

    critical_failures = [r["id"] for r in items if r.get("result") == "FAIL"]
    owner_blockers = [r["id"] for r in items if r.get("result") == "BLOCKED_OWNER_MUST_OPEN"]
    if critical_failures:
        overall_status = "SEAT2_TRIAL_FAILED"
    elif owner_blockers:
        overall_status = "SEAT2_READY_EXCEPT_ORCA_OWNER_OPEN"
    else:
        overall_status = "SEAT2_READY"
    if not secret_scan["ok"]:
        overall_status = "SEAT2_TRIAL_FAILED_SECRET_SCAN"
        critical_failures.append("SECRET_SCAN")

    versions_decl = {
        "claude_code": (v1.get("declarations") or {}).get("claude_code_version"),
        "node": (v1.get("declarations") or {}).get("node_version"),
        "npm": (v1.get("declarations") or {}).get("npm_version"),
        "python": (v1.get("declarations") or {}).get("python_version"),
        "aes_product": (v4.get("declarations") or {}).get("aes_product_version"),
        "ambp_revision": (v4.get("declarations") or {}).get("ambp_revision"),
        "aes_profile": (v4.get("declarations") or {}).get("profile"),
        "orca_cli": (v5.get("declarations") or {}).get("orca_cli_version"),
        "orca_app_observed": "not_running",
    }
    models_decl = {
        "primary_model_id": MODEL_ID,
        "display_name": MODEL_DISPLAY,
        "canonical_id": MODEL_CANONICAL,
        "all_alias_pins": {
            "ANTHROPIC_MODEL": MODEL_ID,
            "ANTHROPIC_DEFAULT_OPUS_MODEL": MODEL_ID,
            "ANTHROPIC_DEFAULT_SONNET_MODEL": MODEL_ID,
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": MODEL_ID,
            "CLAUDE_CODE_SUBAGENT_MODEL": MODEL_ID,
            "ANTHROPIC_SMALL_FAST_MODEL": MODEL_ID,
        },
        "claude_code_model_usage_keys": (v6.get("declarations") or {}).get("model_usage_keys"),
        "go_catalog_entry": (v2.get("declarations") or {}).get("model_entry"),
        "go_usage_snapshot_at_trial": (v2.get("declarations") or {}).get("usage_snapshot"),
    }
    fingerprints_decl = {
        "aes_adapter_sha256": (v4.get("declarations") or {}).get("adapter_sha256"),
        "aes_pins_sha256": (v4.get("declarations") or {}).get("pins_sha256"),
        "mount_receipt_sha256": (v4.get("declarations") or {}).get("mount_receipt_sha256"),
        "components": (v4.get("declarations") or {}).get("components") or [],
        "stable_only": True,
        "candidate_used": False,
        "global_codex_cache_used": False,
    }
    auth_decl = {
        "env_var": KEY_ENV,
        "present": bool(secret),
        "user_scope_persisted": next((c.get("ok") for c in v2.get("checks", []) if c.get("id") == "opencode_api_key_is_user_env_var"), None),
        "value_recorded_in_artifacts": False,
        "secret_scan_ok": secret_scan["ok"],
        "secret_scan_files_scanned": secret_scan["files_scanned"],
    }

    if overall_status == "SEAT2_READY_EXCEPT_ORCA_OWNER_OPEN":
        summary_zh = (
            "第二席簡易基礎已就緒：Claude Code 2.1.314 經 OpenCode Go anthropic 端點跑 DeepSeek V4.1 Flash 1214（所有模型槽全釘 deepseek-v4.1-flash；金鑰僅自使用者環境變數 OPENCODE_API_KEY 於執行時注入、未落檔），"
            "穩定版 AES 1.1.2 四組 tree 指紋全數相符並以唯讀薄適配掛載（掛載收據已落盤），隔離 headless 唯讀試跑成功回傳探針且未改檔；"
            "目前唯一卡點是 Orca 桌面 App 尚未開啟，依邊界本席未啟動也未搶前景，Manual＋唯讀 profile 已備妥靜態驗證通過，待 Owner 開啟 Orca 後按 orca/ORCA-OWNER-OPEN.md 套用並做 live 派工驗證；試跑收據落盤即停，未擴張艦隊、未接 GENIE、未結 P0 案。"
        )
    elif overall_status.startswith("SEAT2_TRIAL_FAILED"):
        failed = ", ".join(critical_failures)
        summary_zh = (
            f"第二席尚未就緒：試跑失敗項為 {failed}。其餘可重跑證據與 RCA 見 harness/jit-state.json 與 trial/raw/；未擴張艦隊、未接 GENIE、未結 P0 案。"
        )
    else:
        summary_zh = (
            "第二席基礎檢查完成：靜態與隔離試跑項目通過；Orca live 狀態待 Owner 開啟，詳見項目表。"
        )

    receipt: dict[str, Any] = {
        "schema_version": 1,
        "kind": "SEAT2_TRIAL_RECEIPT",
        "created_at_utc": finished,
        "run_id": run_id,
        "seat_id": "seat2-claude-code",
        "goal_id": "seat2-claude-code-basic-2026-12-28",
        "overall_status": overall_status,
        "summary_zh": summary_zh,
        "critical_failures": critical_failures,
        "owner_blockers": owner_blockers,
        "versions": versions_decl,
        "models": models_decl,
        "fingerprints": fingerprints_decl,
        "auth": auth_decl,
        "spec_pack": {
            "path_expected": "~/workspace/your_files/L3艦隊簡易基礎_Orca-ClaudeCode-AES預做包_2026-12-28/",
            "present": False,
            "note": "規格包實體未在本次環境找到；六項由 Owner 任務原文＋研究 29 號＋官方文件重建，詳見 specs/SPEC-PACK-STATUS.md。",
        },
        "items": items,
        "secret_scan": {"evidence": scan_ev, "result": secret_scan},
        "jit_state_path": rel(JIT_PATH),
        "stop_point": {
            "reached": True,
            "statement": "試跑收據落盤即停；不擴張艦隊、不接 GENIE、不結 P0 案；後續待 Owner 授權。",
        },
        "boundaries": {
            "p0_untouched": True,
            "frozen_evidence_untouched": True,
            "fleet_not_expanded": True,
            "genie_not_connected": True,
            "p0_case_not_closed": True,
            "orca_gui_not_opened_or_focused": True,
            "global_codex_cache_not_modified": True,
        },
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    receipt_path = write_json(RECEIPTS / "TRIAL-RECEIPT.json", receipt)

    # Human-readable Markdown receipt
    md_lines = [
        "# Seat 2 (Claude Code) — 隔離試跑收據",
        "",
        f"- 產生時間：`{finished}`",
        f"- run_id：`{run_id}`",
        f"- 總結狀態：`{overall_status}`",
        f"- 宣稱上限：`LOCAL_TRIAL_EVIDENCE_ONLY`（`host_authenticity_verified=false`）",
        "",
        "## 白話摘要",
        "",
        summary_zh,
        "",
        "## 版本／模型／指紋申報",
        "",
        "| 項目 | 申報值 |",
        "|---|---|",
        f"| Claude Code | `{versions_decl['claude_code']}` |",
        f"| Node / npm / Python | `{versions_decl['node']}` / `{versions_decl['npm']}` / `{versions_decl['python']}` |",
        f"| AES / AMBP / profile | `{versions_decl['aes_product']}` / `{versions_decl['ambp_revision']}` / `{versions_decl['aes_profile']}` |",
        f"| Orca CLI / App 觀測 | `{versions_decl['orca_cli']}` / `{versions_decl['orca_app_observed']}` |",
        f"| 模型 id | `{MODEL_ID}`（{MODEL_DISPLAY}） |",
        f"| canonical id | `{MODEL_CANONICAL}` |",
        f"| Claude Code modelUsage keys | `{models_decl['claude_code_model_usage_keys']}` |",
        f"| 金鑰環境變數 | `{KEY_ENV}` present={auth_decl['present']} user_scope={auth_decl['user_scope_persisted']} |",
        f"| Secret scan | ok={auth_decl['secret_scan_ok']} files={auth_decl['secret_scan_files_scanned']} |",
        "",
        "### AES 1.1.2 四組 tree 指紋",
        "",
        "| 元件 | 版本 | 檔案數 | tree canonical SHA-256 | 掛載路徑 |",
        "|---|---|---|---|---|",
    ]
    for c in fingerprints_decl["components"]:
        md_lines.append(f"| `{c.get('name')}` | `{c.get('version')}` | {c.get('files')} | `{c.get('observed_tree_canonical_sha256')}` | `{c.get('mount_path')}` |")
    md_lines += [
        f"\n- adapter sha256：`{fingerprints_decl['aes_adapter_sha256']}`",
        f"- pins sha256：`{fingerprints_decl['aes_pins_sha256']}`",
        f"- mount receipt sha256：`{fingerprints_decl['mount_receipt_sha256']}`",
        "",
        "## 六項逐項結果",
        "",
        "| 項目 | 結果 | 摘要 |",
        "|---|---|---|",
    ]
    for it in items:
        ok_count = len([c for c in it.get("checks", []) if c.get("ok")])
        total = len(it.get("checks", []))
        md_lines.append(f"| {it.get('id')} {it.get('title', '')} | **{it.get('result')}** | checks {ok_count}/{total} |")
    md_lines += ["", "### 逐項檢查明細", ""]
    for it in items:
        md_lines.append(f"#### {it.get('id')} — {it.get('result')}")
        md_lines.append("")
        for c in it.get("checks", []):
            md_lines.append(f"- [{'x' if c.get('ok') else ' '}] `{c.get('id')}` — {c.get('detail')}")
        md_lines.append("")
    md_lines += [
        "## 邊界與停點",
        "",
        "- P0 施工／凍結證據未觸碰；未擴張艦隊、未接 GENIE、未結 P0 案。",
        "- 全域 Codex 外掛快取已漂移（檔數 824/71/62/64 ≠ 穩定 pin 766/58/60/62），本席**未使用**；只使用封存於 `AES/gpt-upgrade-2026-12-26-v112` 的穩定版。",
        "- 候選版 `aes-1.1.2-r23-20261227-plugin.zip` 未使用。",
        "- Orca 未開啟：本席未執行 `orca open`、未啟動或聚焦 GUI；live 套用與派工待 Owner 開啟後依 `orca/ORCA-OWNER-OPEN.md` 辦理。",
        "- 停點：試跑收據落盤即停；後續待 Owner 授權。",
        "",
        f"JSON 收據：`receipts/TRIAL-RECEIPT.json`；JIT 狀態：`{rel(JIT_PATH)}`。",
        "",
    ]
    receipt_md_path = write_text(RECEIPTS / "TRIAL-RECEIPT.md", "\n".join(md_lines))

    state["finished_at"] = finished
    state["overall_status"] = overall_status
    state["items"] = [{"id": r.get("id"), "result": r.get("result"), "title": r.get("title")} for r in items]
    state["artifacts"] = {
        "trial_receipt_json": {"path": rel(receipt_path), "sha256": sha256_file(receipt_path)},
        "trial_receipt_md": {"path": rel(receipt_md_path), "sha256": sha256_file(receipt_md_path)},
        "secret_scan": scan_ev,
    }
    state["attempt_history"] = (prev_history + [{
        "run_id": run_id,
        "started_at": started,
        "finished_at": finished,
        "overall_status": overall_status,
        "items": state["items"],
    }])[-20:]
    persist_jit(state)
    log(f"=== Seat2 harness complete status={overall_status} ===")
    return 0 if not critical_failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
