"""Control plane for ``aes bootstrap-reviewers`` (P0-8 local OS provisioning).

The Python side only resolves parameters, computes an idempotent plan and
launches the packaged PowerShell bootstrap through a single UAC elevation.
Passwords are generated and kept inside the elevated PowerShell process
memory only; they are never returned to Python, logged or written to disk.
"""
from __future__ import annotations

import json
import hashlib
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING
from . import readiness, review_gate

ELEVATION_LOG_REL = "audit/elevation-log.jsonl"
MAX_SAME_ERROR_ELEVATIONS = 2


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def bootstrap_dir() -> Path:
    """Repo ``AES/bootstrap`` or installed ``runtime/bootstrap``."""
    return Path(__file__).resolve().parents[3] / "bootstrap"


def _first_existing(candidates: list[str | None]) -> str | None:
    for c in candidates:
        if c and Path(c).is_file():
            return str(Path(c))
    return None


def _default_workspace() -> str:
    bd = bootstrap_dir()
    for p in [bd, *bd.parents]:
        if (p / "AES").is_dir() and (p / "AES-PA-ASES").is_dir():
            return str(p)
    return str(Path.cwd())


_APPX_CODEX_CACHE: tuple[str | None, str | None, str | None] | None = None


def _sha256_file_stream(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _discover_appx_codex() -> tuple[str | None, str | None, str | None]:
    """Locate the newest installed Appx OpenAI.Codex codex.exe + SHA/version."""
    global _APPX_CODEX_CACHE
    if _APPX_CODEX_CACHE is not None:
        return _APPX_CODEX_CACHE
    candidates: list[Path] = []
    env_exe = os.environ.get("AES_CODEX_EXE")
    if env_exe:
        candidates.append(Path(env_exe))
    # Pinned known package first (Main cannot enumerate the protected package root).
    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    pinned = (program_files / "WindowsApps"
              / "OpenAI.Codex_26.1218.6710.0_x64__2p2nqsd0c76g0"
              / "app/resources/codex.exe")
    candidates.append(pinned)
    root = program_files / "WindowsApps"
    if root.is_dir():
        try:
            candidates.extend(sorted(
                (p / "app/resources/codex.exe" for p in root.iterdir()
                 if p.is_dir() and p.name.startswith("OpenAI.Codex_")),
                key=lambda p: p.as_posix(), reverse=True,
            ))
        except OSError:
            pass
    for pkg in candidates:
        exe = pkg / "app/resources/codex.exe" if pkg.is_dir() else pkg
        if not exe.is_file():
            continue
        sha = _sha256_file_stream(exe)
        version = None
        try:
            cp = subprocess.run([str(exe), "--version"], capture_output=True,
                                text=True, timeout=20)
            if cp.returncode == 0:
                version = (cp.stdout or "").strip() or None
        except Exception:  # noqa: BLE001
            version = None
        _APPX_CODEX_CACHE = (str(exe), sha, version)
        return _APPX_CODEX_CACHE
    _APPX_CODEX_CACHE = (None, None, None)
    return _APPX_CODEX_CACHE


def resolve_bootstrap_config(*, workspace: str | None = None,
                             program_root: str | None = None,
                             python_exe: str | None = None,
                             codex_exe: str | None = None,
                             codex_exe_sha256: str | None = None) -> dict[str, Any]:
    root = Path(program_root) if program_root else readiness.default_program_root()
    ws = Path(workspace) if workspace else Path(_default_workspace())
    py = python_exe or os.environ.get("AES_PYTHON") or sys.executable
    version = None
    if not codex_exe:
        codex_exe, discovered_sha, version = _discover_appx_codex()
        if not codex_exe_sha256:
            codex_exe_sha256 = discovered_sha
    elif not codex_exe_sha256 and Path(codex_exe).is_file():
        codex_exe_sha256 = hashlib.sha256(Path(codex_exe).read_bytes()).hexdigest()
    pkg_name = None
    if codex_exe:
        try:
            parts = Path(codex_exe).parts
            for part in parts:
                if part.startswith("OpenAI.Codex_"):
                    pkg_name = part
                    break
        except OSError:
            pkg_name = None
    domain = os.environ.get("COMPUTERNAME") or ""
    return {
        "schema_version": 2,
        "kind": "AES_REVIEWER_BOOTSTRAP_CONFIG_INPUT",
        "created_at": utcnow(),
        "workspace": str(ws),
        "program_root": str(root),
        "domain": domain,
        "python_exe": str(py),
        "runtime_kind": "APPX_CODEX_EXE",
        "codex_exe": str(codex_exe) if codex_exe else None,
        "codex_exe_sha256": str(codex_exe_sha256) if codex_exe_sha256 else None,
        "codex_package_full_name": pkg_name,
        "codex_version": version,
        "bootstrap_dir": str(bootstrap_dir()),
        "bootstrap_script": str(bootstrap_dir() / "bootstrap-reviewers.ps1"),
        "credential_mode": "Password",
        "password_plaintext_written_to_disk": False,
        "account_names": dict(readiness.ROLE_ACCOUNTS),
        "task_names": list(readiness.TASK_NAMES),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def _os_account_probe(names: list[str]) -> dict[str, Any]:
    quoted = "@(" + ",".join(f"'{n}'" for n in names) + ")"
    ps = (
        "$ErrorActionPreference='SilentlyContinue'; $r=@{}; "
        f"foreach($n in {quoted}){{ $u=Get-LocalUser -Name $n; "
        "$r[$n]=@{ exists=[bool]$u; enabled=$(if($u){[bool]$u.Enabled}else{$false}) } }; "
        "$r | ConvertTo-Json -Depth 4 -Compress"
    )
    try:
        cp = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps],
                            capture_output=True, text=True, encoding="utf-8",
                            errors="replace", timeout=60)
        out = cp.stdout or ""
        return json.loads(out[out.find("{"): out.rfind("}") + 1])
    except Exception as exc:  # noqa: BLE001
        return {"probe_error": f"{type(exc).__name__}: {exc}"}


def bootstrap_plan(cfg: dict[str, Any], *, probe_os: bool | None = None) -> dict[str, Any]:
    """Read-only idempotent plan: verify existing items, create only missing."""
    root = Path(cfg["program_root"])
    if probe_os is None:
        try:
            probe_os = root.resolve() == readiness.default_program_root().resolve()
        except OSError:
            probe_os = False
    files = {
        "bootstrap_config": (root / readiness.BOOTSTRAP_CONFIG_REL).is_file(),
        "trust_store": (root / readiness.TRUST_STORE_REL).is_file(),
        "trust_pin": (root / readiness.TRUST_PIN_REL).is_file(),
        "readiness_receipt": (root / readiness.READINESS_RECEIPT_REL).is_file(),
        "public_key_R1": (root / "review-output/R1/public-key.json").is_file(),
        "public_key_R2": (root / "review-output/R2/public-key.json").is_file(),
    }
    os_state: dict[str, Any] = {"probe_mode": "SKIPPED_NON_DEFAULT_ROOT"}
    if probe_os:
        os_state = {"probe_mode": "LIVE_GET_LOCALUSER",
                    "accounts": _os_account_probe(list(readiness.ROLE_ACCOUNTS.values()))}
    keys_present = files["public_key_R1"] and files["public_key_R2"]
    trust_present = files["trust_store"] and files["trust_pin"]
    return {
        "schema_version": 1,
        "kind": "AES_REVIEWER_BOOTSTRAP_PLAN",
        "created_at": utcnow(),
        "workspace": cfg["workspace"],
        "program_root": cfg["program_root"],
        "bootstrap_dir": cfg["bootstrap_dir"],
        "credential_mode": "Password",
        "password_handling": "GENERATED_IN_ELEVATED_PROCESS_MEMORY_ONLY",
        "password_plaintext_written_to_disk": False,
        "account_actions": {
            name: ("verify_existing" if (
                isinstance(os_state.get("accounts"), dict)
                and (os_state["accounts"].get(name) or {}).get("exists"))
                else "create_if_missing")
            for name in readiness.ROLE_ACCOUNTS.values()
        },
        "key_actions": {
            role: ("verify_existing_key_no_regenerate" if files[f"public_key_{role}"]
                   else "create_via_keygen_task")
            for role in ("R1", "R2")
        },
        "trust_actions": {
            "trust_store": "verify_existing_pin_no_rewrite" if trust_present else "build_new",
            "keys_present": keys_present,
        },
        "task_actions": {name: "register_if_missing_else_verify_configuration"
                         for name in readiness.TASK_NAMES},
        "readiness_receipt_action": ("refresh_from_elevated_readback"
                                     if files["readiness_receipt"]
                                     else "create"),
        "observed_files": files,
        "observed_os": os_state,
        "idempotent": True,
        "password_reset_after_keygen": "FORBIDDEN",
        "elevation": "SINGLE_UAC_START_PROCESS_RUNAS",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def remove_plan(cfg: dict[str, Any]) -> dict[str, Any]:
    """List everything ``--remove`` would delete; deletion needs both switches."""
    root = Path(cfg["program_root"])
    workspace = Path(cfg["workspace"])
    return {
        "schema_version": 1,
        "kind": "AES_REVIEWER_GATE_REMOVE_PLAN",
        "created_at": utcnow(),
        "requires_elevation": True,
        "requires_owner_approval": True,
        "executed": False,
        "items": {
            "scheduled_tasks": list(readiness.TASK_NAMES),
            "local_accounts": list(readiness.ROLE_ACCOUNTS.values()),
            "directories": [
                str(root / "trust"),
                str(root / "review-output"),
                str(root / "review-requests"),
                str(root / "reviewers"),
                str(root / "gate"),
            ],
            "program_data_audit_kept": [str(root / "audit")],
            "workspace_acl_to_restore": [
                f"remove deny ACE for AESReviewers on {workspace}",
            ],
            "npm_acl_to_restore": [
                "remove AESReviewers RX ACE from the user npm root if added by bootstrap",
            ],
            "user_profiles_manual": [
                r"C:\Users\AESReviewerR1", r"C:\Users\AESReviewerR2",
            ],
            "trust_pin_revoked": True,
        },
        "how_to_execute": "aes bootstrap-reviewers --remove --confirm-remove (elevated; Owner approval first)",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def _ps_syntax_check(script_dir: Path) -> list[str]:
    files = [str(script_dir / "common.ps1")] + [
        str(script_dir / n) for n in readiness.BOOTSTRAP_FILES
        if n.endswith(".ps1") and n != "common.ps1"
    ]
    quoted = ",".join(_ps_quote(f) for f in files)
    ps = (
        "$errs=@(); foreach($f in @(" + quoted + ")){ "
        "$t=$null; $e=$null; "
        "[void][System.Management.Automation.Language.Parser]::ParseFile($f,[ref]$t,[ref]$e); "
        "foreach($x in $e){ $errs += ($f + ': ' + $x.Message) } }; "
        "$errs | ConvertTo-Json -Compress"
    )
    try:
        cp = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps],
                            capture_output=True, text=True, encoding="utf-8",
                            errors="replace", timeout=90)
        text = (cp.stdout or "").strip()
        if not text:
            return []
        data = json.loads(text)
        if isinstance(data, str):
            return [data]
        return [str(x) for x in data]
    except Exception as exc:  # noqa: BLE001
        return [f"PS_SYNTAX_CHECK_FAILED:{type(exc).__name__}"]


def _elevation_log(root: Path) -> list[dict[str, Any]]:
    path = root / ELEVATION_LOG_REL
    if not path.is_file():
        return []
    out = []
    try:
        for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:  # noqa: BLE001
                continue
    except OSError:
        return []
    return out


def preflight(cfg: dict[str, Any]) -> dict[str, Any]:
    """Non-elevated preflight: if this fails, no UAC prompt is shown."""
    errors: list[str] = []
    checks: dict[str, Any] = {}
    ws = Path(cfg["workspace"])
    checks["workspace"] = ws.is_dir()
    if not ws.is_dir():
        errors.append("PREFLIGHT_WORKSPACE_MISSING")
    root = Path(cfg["program_root"])
    checks["program_root_parent"] = root.parent.is_dir()
    if not root.parent.is_dir():
        errors.append("PREFLIGHT_PROGRAM_ROOT_PARENT_MISSING")
    try:
        root.resolve().relative_to(Path(root.anchor))
    except Exception:  # noqa: BLE001
        errors.append("PREFLIGHT_PROGRAM_ROOT_NOT_ABSOLUTE")
    py = Path(str(cfg.get("python_exe") or ""))
    py_ok = py.is_file()
    py_version = None
    if py_ok:
        try:
            cp = subprocess.run([str(py), "-c",
                                 "import sys;print('%d.%d' % sys.version_info[:2])"],
                                capture_output=True, text=True, timeout=30)
            py_version = (cp.stdout or "").strip()
            if cp.returncode != 0 or not py_version.startswith(("3.11", "3.12", "3.13", "3.14")):
                py_ok = False
        except Exception:  # noqa: BLE001
            py_ok = False
    checks["python"] = {"ok": py_ok, "path": str(py), "version": py_version}
    if not py_ok:
        errors.append("PREFLIGHT_PYTHON_INVALID")
    codex = Path(str(cfg.get("codex_exe") or ""))
    expected_codex_sha = str(cfg.get("codex_exe_sha256") or "").lower()
    actual_codex_sha = (hashlib.sha256(codex.read_bytes()).hexdigest()
                        if codex.is_file() else None)
    codex_ok = bool(
        cfg.get("runtime_kind") == "APPX_CODEX_EXE"
        and cfg.get("schema_version") == 2
        and codex.is_file()
        and actual_codex_sha == expected_codex_sha
        and not review_gate.path_main_writable(codex)
    )
    checks["codex_exe"] = {
        "ok": codex_ok, "path": str(codex),
        "expected_sha256": expected_codex_sha,
        "actual_sha256": actual_codex_sha,
        "runtime_kind": cfg.get("runtime_kind"),
    }
    if not codex_ok:
        errors.append("PREFLIGHT_CODEX_EXE_INVALID")
    bd = Path(cfg["bootstrap_dir"])
    missing = [n for n in readiness.BOOTSTRAP_FILES if not (bd / n).is_file()]
    if not (bd / "common.ps1").is_file():
        missing.append("common.ps1")
    checks["bootstrap_files"] = {"ok": not missing, "missing": missing}
    if missing:
        errors.append("PREFLIGHT_BOOTSTRAP_ASSETS_MISSING")
    ps_errors = _ps_syntax_check(bd) if not missing else []
    checks["powershell_syntax"] = {"ok": not ps_errors, "errors": ps_errors[:10]}
    if ps_errors:
        errors.append("PREFLIGHT_POWERSHELL_SYNTAX")
    # Existing state consistency (no OS mutation, read-only).
    pub1 = (root / "review-output/R1/public-key.json").is_file()
    pub2 = (root / "review-output/R2/public-key.json").is_file()
    trust_p = root / readiness.TRUST_STORE_REL
    pin_p = root / readiness.TRUST_PIN_REL
    checks["existing_state"] = {
        "public_key_R1": pub1, "public_key_R2": pub2,
        "trust_store": trust_p.is_file(), "trust_pin": pin_p.is_file(),
    }
    if pub1 != pub2:
        errors.append("PREFLIGHT_PARTIAL_PUBLIC_KEYS")
    if trust_p.is_file() != pin_p.is_file():
        errors.append("PREFLIGHT_TRUST_PIN_PARTIAL_STATE")
    if trust_p.is_file() and pin_p.is_file():
        try:
            trust = json.loads(trust_p.read_text(encoding="utf-8-sig"))
            pin = json.loads(pin_p.read_text(encoding="utf-8-sig"))
            digest = readiness.canonical_digest(trust)
            sha = hashlib.sha256(trust_p.read_bytes()).hexdigest()
            if pin.get("trust_store_digest") != digest or pin.get("trust_store_sha256") != sha:
                errors.append("PREFLIGHT_EXISTING_TRUST_PIN_MISMATCH")
            checks["existing_state"]["trust_pin_consistent"] = (
                pin.get("trust_store_digest") == digest
                and pin.get("trust_store_sha256") == sha)
        except Exception:  # noqa: BLE001
            errors.append("PREFLIGHT_EXISTING_TRUST_UNREADABLE")
    cfg_p = root / readiness.BOOTSTRAP_CONFIG_REL
    if cfg_p.is_file():
        try:
            existing = json.loads(cfg_p.read_text(encoding="utf-8-sig"))
            if existing.get("credential_mode") not in (None, "Password"):
                errors.append("PREFLIGHT_CREDENTIAL_MODE_NOT_PASSWORD")
        except Exception:  # noqa: BLE001
            errors.append("PREFLIGHT_BOOTSTRAP_CONFIG_UNREADABLE")
    # Same-error elevated retry guard (max 2 consecutive identical failures).
    log = _elevation_log(root)
    tail = log[-MAX_SAME_ERROR_ELEVATIONS:]
    if (len(tail) == MAX_SAME_ERROR_ELEVATIONS
            and all(e.get("ok") is False for e in tail)
            and tail[0].get("error_fingerprint")
            and tail[0].get("error_fingerprint") == tail[1].get("error_fingerprint")):
        errors.append("PREFLIGHT_ELEVATION_RETRY_LIMIT_REACHED")
    checks["elevation_log_entries"] = len(log)
    return {
        "schema_version": 1,
        "kind": "AES_REVIEWER_BOOTSTRAP_PREFLIGHT",
        "ok": not errors,
        "errors": errors,
        "checks": checks,
        "remediation": ["fix the preflight error; no UAC elevation was requested"],
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def _ps_quote(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def run_bootstrap(cfg: dict[str, Any], *, remove: bool = False,
                  confirm_remove: bool = False, timeout: float = 1800.0,
                  result_path: str | None = None) -> dict[str, Any]:
    """Invoke the packaged PowerShell bootstrap; it self-elevates once."""
    script = Path(cfg["bootstrap_script"])
    if not script.is_file():
        return {"ok": False, "error": "BOOTSTRAP_SCRIPT_MISSING",
                "missing": str(script)}
    if remove and not confirm_remove:
        plan = remove_plan(cfg)
        plan["note"] = ("listing only; nothing was deleted. Re-run with "
                        "--confirm-remove after Owner approval to execute elevated removal")
        return plan
    pre = preflight(cfg)
    if not pre["ok"]:
        return {"ok": False, "error": "PREFLIGHT_FAILED", "preflight": pre,
                "uac_elevations_this_invocation": 0}
    out = Path(result_path) if result_path else (
        Path(cfg["program_root"]) / (
            "audit/remove-result.json" if remove else readiness.BOOTSTRAP_RESULT_REL))
    if out.exists():
        try:
            out.unlink()
        except OSError:
            pass
    args = [
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(script),
        "-Workspace", cfg["workspace"],
        "-ProgramRoot", cfg["program_root"],
        "-PythonExe", cfg["python_exe"],
        "-CodexExe", str(cfg.get("codex_exe") or ""),
        "-CodexExeSha256", str(cfg.get("codex_exe_sha256") or ""),
        "-ResultPath", str(out),
    ]
    if remove:
        args += ["-Remove", "-ExecuteRemoval"]
    try:
        cp = subprocess.run(args, capture_output=True, text=True,
                            encoding="utf-8", errors="replace",
                            timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "BOOTSTRAP_TIMEOUT",
                "timeout_seconds": timeout, "result_path": str(out)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"BOOTSTRAP_LAUNCH_FAILED:{type(exc).__name__}",
                "message": str(exc)}
    result: dict[str, Any] | None = None
    if out.is_file():
        try:
            result = json.loads(out.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            result = None
    if result is None:
        return {
            "ok": False, "error": "BOOTSTRAP_RESULT_MISSING",
            "exit_code": cp.returncode,
            "stdout_tail": (cp.stdout or "")[-1500:],
            "stderr_tail": (cp.stderr or "")[-1500:],
            "result_path": str(out),
        }
    result.setdefault("exit_code", cp.returncode)
    result.setdefault("uac_elevations_this_invocation",
                      1 if result.get("elevated") else 0)
    return result


__all__ = [
    "bootstrap_dir",
    "bootstrap_plan",
    "preflight",
    "remove_plan",
    "resolve_bootstrap_config",
    "run_bootstrap",
]
