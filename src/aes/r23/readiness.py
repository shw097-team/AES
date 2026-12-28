"""Reviewer-gate readiness checks for ``aes doctor`` and bootstrap receipts.

All results are local structural/OS observations only.  They are
``TEST_ENV_ONLY``; nothing here is host attestation or formal qualification.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING
from . import review_gate

READINESS_KIND = "AES_REVIEWER_GATE_READINESS_RECEIPT"
CHECK_KIND = "AES_REVIEWER_GATE_READINESS_CHECK"
BOOTSTRAP_CONFIG_REL = "trust/reviewers/bootstrap-config.json"
TRUST_STORE_REL = "trust/reviewers/trust-store.json"
TRUST_PIN_REL = "trust/reviewers/trust-store.pin.json"
READINESS_RECEIPT_REL = "audit/readiness-receipt.json"
BOOTSTRAP_RESULT_REL = "audit/bootstrap-result.json"

ROLE_ACCOUNTS = {"R1": "AESReviewerR1", "R2": "AESReviewerR2"}
ROLE_TRUST_KEYS = {"R1": "R1_STRUCTURAL", "R2": "R2_ADVERSARIAL"}
TASK_NAMES = (
    "AES-Reviewer-R1-Keygen",
    "AES-Reviewer-R2-Keygen",
    "AES-Reviewer-R1-Review",
    "AES-Reviewer-R2-Review",
)
TASK_ROLE = {
    "AES-Reviewer-R1-Keygen": "R1",
    "AES-Reviewer-R1-Review": "R1",
    "AES-Reviewer-R2-Keygen": "R2",
    "AES-Reviewer-R2-Review": "R2",
}
BOOTSTRAP_FILES = (
    "common.ps1",
    "01_accounts_acls.ps1",
    "02_scheduler_keys_trust.ps1",
    "03_readiness_and_isolation.ps1",
    "04_remove_reviewers.ps1",
    "bootstrap-reviewers.ps1",
    "keygen_reviewer.ps1",
    "sign_payload.ps1",
    "reviewer_task.ps1",
    "run_review_gate.ps1",
    "review_runner.py",
    "gate_verify.py",
    "gate_identity.py",
    "run_custody_worker.py",
    "build_trust_store.py",
    "readiness_tool.py",
)
REQUIRED_LOGON_RIGHTS = (
    "SeBatchLogonRight",
    "SeDenyInteractiveLogonRight",
    "SeDenyNetworkLogonRight",
    "SeDenyRemoteInteractiveLogonRight",
)
FORBIDDEN_LOGON_RIGHTS = (
    "SeInteractiveLogonRight",
    "SeRemoteInteractiveLogonRight",
    "SeServiceLogonRight",
)
ALLOWED_GROUP_NAMES = frozenset({"Users", "AESReviewers"})
ALLOWED_TASK_SIDS = frozenset({"S-1-5-18", "S-1-5-32-544"})
_SID_RE = re.compile(r"S-1-\d+(?:-\d+)+")

REMEDIATION = {
    "REVIEWER_GATE_NOT_PROVISIONED": "aes bootstrap-reviewers",
    "BOOTSTRAP_CONFIG_MISSING": "aes bootstrap-reviewers",
    "TRUST_STORE_MISSING": "aes bootstrap-reviewers",
    "TRUST_PIN_MISSING": "aes bootstrap-reviewers",
    "PUBLIC_KEY_MISSING": "aes bootstrap-reviewers (re-runs keygen task; existing CNG key is reused, never regenerated)",
    "READINESS_RECEIPT_MISSING": "aes bootstrap-reviewers",
    "READINESS_RECEIPT_DIGEST_MISMATCH": "aes bootstrap-reviewers (elevated; regenerates the protected readiness receipt)",
    "READINESS_RECEIPT_NOT_OK": "aes bootstrap-reviewers (elevated; repairs the failing gate item, then re-runs doctor)",
    "TRUST_PIN_DIGEST_MISMATCH": "restore C:\\ProgramData\\AES\\trust\\reviewers\\trust-store.json to the pinned bytes, or rotate trust (new CNG key + new pin) with Owner approval",
    "TRUST_PIN_SHA_MISMATCH": "restore C:\\ProgramData\\AES\\trust\\reviewers\\trust-store.json to the pinned bytes, or rotate trust (new CNG key + new pin) with Owner approval",
    "READINESS_TRUST_DRIFT": "aes bootstrap-reviewers (elevated; re-reads the pinned trust store into the readiness receipt)",
    "ACCOUNT_MISSING": "aes bootstrap-reviewers (elevated; creates missing reviewer account)",
    "ACCOUNT_DISABLED": "aes bootstrap-reviewers (Owner-approved re-enable; never resets the password after keygen)",
    "ACCOUNT_SID_MISMATCH": "aes bootstrap-reviewers (elevated; the trust pin must be rotated when an account SID changes)",
    "TASK_MISSING": "aes bootstrap-reviewers (elevated; registers the missing reviewer task)",
    "TASK_NOT_PROTECTED": "aes bootstrap-reviewers (elevated; restores the task security descriptor)",
    "MAIN_CAN_WRITE": "aes bootstrap-reviewers (elevated; restores reviewer-gate ACLs)",
    "REVIEWER_PRIVATE_AREA_READABLE": "aes bootstrap-reviewers (elevated; restores reviewer directory ACLs)",
    "GATE_SIGNER_READABLE": "aes bootstrap-reviewers (elevated; removes Main ACEs from the gate directory)",
}


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_program_root() -> Path:
    env = os.environ.get("AES_REVIEWER_PROGRAM_ROOT")
    if env:
        return Path(env)
    return Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "AES"


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _sha(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def canonical_digest(obj: Any) -> str:
    return review_gate.canonical_digest(obj)


def validate_bootstrap_config(config: Any, *, check_acl: bool = False) -> list[str]:
    """Validate the r23 Appx-codex reviewer runtime pin."""
    errors: list[str] = []
    if not isinstance(config, dict):
        return ["BOOTSTRAP_CONFIG_INVALID"]
    if config.get("schema_version") != 2:
        errors.append("BOOTSTRAP_CONFIG_SCHEMA_NOT_V2")
    if config.get("runtime_kind") != "APPX_CODEX_EXE":
        errors.append("BOOTSTRAP_CONFIG_RUNTIME_NOT_APPX_CODEX")
    exe = config.get("codex_exe")
    expected = str(config.get("codex_exe_sha256") or "").lower()
    if not isinstance(exe, str) or not exe.strip():
        errors.append("BOOTSTRAP_CONFIG_CODEX_EXE_MISSING")
        return errors
    p = Path(exe)
    if not p.is_file():
        errors.append("BOOTSTRAP_CONFIG_CODEX_EXE_NOT_FOUND")
        return errors
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        errors.append("BOOTSTRAP_CONFIG_CODEX_SHA_INVALID")
    elif _sha(p) != expected:
        errors.append("BOOTSTRAP_CONFIG_CODEX_SHA_MISMATCH")
    if check_acl:
        try:
            p.resolve().relative_to(Path.home().resolve())
            errors.append("BOOTSTRAP_CONFIG_CODEX_EXE_IN_MAIN_PROFILE")
        except ValueError:
            pass
        if review_gate.path_main_writable(p):
            errors.append("BOOTSTRAP_CONFIG_CODEX_EXE_MAIN_WRITABLE")
    return errors


def logon_rights_ok(rights: list[str] | tuple[str, ...]) -> list[str]:
    errors = []
    present = {str(r) for r in rights or []}
    for right in REQUIRED_LOGON_RIGHTS:
        if right not in present:
            errors.append(f"LOGON_RIGHT_MISSING:{right}")
    for right in FORBIDDEN_LOGON_RIGHTS:
        if right in present:
            errors.append(f"LOGON_RIGHT_FORBIDDEN:{right}")
    return errors


def groups_ok(groups: list[str] | tuple[str, ...]) -> list[str]:
    errors = []
    for name in groups or []:
        if name not in ALLOWED_GROUP_NAMES:
            errors.append(f"ACCOUNT_GROUP_FORBIDDEN:{name}")
    return errors


def _dacl_sids(sddl: str) -> set[str]:
    text = str(sddl or "")
    idx = text.find("D:")
    dacl = text[idx:] if idx >= 0 else ""
    return set(_SID_RE.findall(dacl))


def validate_task_entry(name: str, task: dict[str, Any] | None,
                        trust: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    role = TASK_ROLE[name]
    account = ROLE_ACCOUNTS[role]
    entry = (trust.get("reviewers") or {}).get(ROLE_TRUST_KEYS[role]) or {}
    account_sid = str(entry.get("os_sid") or "")
    if not isinstance(task, dict):
        return [f"TASK_MISSING:{name}"]
    if str(task.get("logon_type") or "") != "Password":
        errors.append(f"TASK_LOGON_TYPE_NOT_PASSWORD:{name}")
    if str(task.get("run_level") or "") != "Limited":
        errors.append(f"TASK_RUN_LEVEL_NOT_LIMITED:{name}")
    user_id = str(task.get("user_id") or "")
    if user_id.split("\\")[-1].lower() != account.lower():
        errors.append(f"TASK_PRINCIPAL_MISMATCH:{name}")
    sddl = task.get("sddl")
    if not isinstance(sddl, str) or not sddl.strip():
        errors.append(f"TASK_SD_UNREADABLE:{name}")
        return errors
    sids = _dacl_sids(sddl)
    allowed = set(ALLOWED_TASK_SIDS)
    if account_sid:
        allowed.add(account_sid)
    extra = sorted(sids - allowed)
    if extra:
        errors.append(f"TASK_SD_UNEXPECTED_PRINCIPAL:{name}:" + ",".join(extra))
    if account_sid and account_sid not in sids:
        errors.append(f"TASK_SD_MISSING_REVIEWER_ACE:{name}")
    return errors


def build_readiness_receipt(program_root: str | Path, *,
                            workspace: str | Path,
                            inputs: dict[str, Any]) -> dict[str, Any]:
    """Build the protected elevated readiness receipt (written by 03 stage)."""
    root = Path(program_root)
    errors: list[str] = []
    trust_path = root / TRUST_STORE_REL
    pin_path = root / TRUST_PIN_REL
    cfg_path = root / BOOTSTRAP_CONFIG_REL
    config = None
    trust = None
    pin = None
    try:
        config = _load(cfg_path)
    except Exception:
        errors.append("BOOTSTRAP_CONFIG_MISSING")
    if isinstance(config, dict):
        errors.extend(validate_bootstrap_config(config))
    try:
        trust = _load(trust_path)
    except Exception:
        errors.append("TRUST_STORE_MISSING")
    try:
        pin = _load(pin_path)
    except Exception:
        errors.append("TRUST_PIN_MISSING")
    trust_digest = None
    trust_sha = _sha(trust_path)
    if isinstance(trust, dict):
        trust_digest = canonical_digest(trust)
        if isinstance(pin, dict):
            if pin.get("trust_store_digest") != trust_digest:
                errors.append("TRUST_PIN_DIGEST_MISMATCH")
            if pin.get("trust_store_sha256") != trust_sha:
                errors.append("TRUST_PIN_SHA_MISMATCH")
        v = review_gate.validate_trust_store(
            trust, pinned_digest=(pin or {}).get("trust_store_digest"),
            require_protected_path=False)
        errors.extend(v.get("errors") or [])
    public_keys: dict[str, Any] = {}
    reviewers = (trust or {}).get("reviewers") if isinstance(trust, dict) else {}
    reviewers = reviewers if isinstance(reviewers, dict) else {}
    for role, account in ROLE_ACCOUNTS.items():
        p = root / "review-output" / role / "public-key.json"
        try:
            doc = _load(p)
        except Exception:
            errors.append(f"PUBLIC_KEY_MISSING:{role}")
            continue
        entry = reviewers.get(ROLE_TRUST_KEYS[role]) or {}
        if doc.get("account") != account:
            errors.append(f"PUBLIC_KEY_ACCOUNT_MISMATCH:{role}")
        if str(doc.get("key_thumbprint")) != str(entry.get("key_thumbprint")):
            errors.append(f"PUBLIC_KEY_THUMBPRINT_MISMATCH:{role}")
        if str(doc.get("os_sid")) != str(entry.get("os_sid")):
            errors.append(f"PUBLIC_KEY_SID_MISMATCH:{role}")
        if review_gate.public_key_thumbprint(str(doc.get("public_key_pem") or "")) \
                != doc.get("key_thumbprint"):
            errors.append(f"PUBLIC_KEY_PEM_THUMBPRINT_MISMATCH:{role}")
        public_keys[role] = {
            "account": doc.get("account"),
            "os_sid": doc.get("os_sid"),
            "os_identity": doc.get("os_identity"),
            "key_name": doc.get("key_name"),
            "key_thumbprint": doc.get("key_thumbprint"),
            "non_exportable": doc.get("non_exportable"),
            "private_export_denied": doc.get("private_export_denied"),
            "export_policy": doc.get("export_policy"),
            "public_key_sha256": _sha(p),
        }
    accounts_in = (inputs or {}).get("accounts") or {}
    accounts: dict[str, Any] = {}
    for role, account in ROLE_ACCOUNTS.items():
        a = accounts_in.get(account)
        if not isinstance(a, dict):
            errors.append(f"ACCOUNT_MISSING:{account}")
            continue
        entry = reviewers.get(ROLE_TRUST_KEYS[role]) or {}
        if str(a.get("sid")) != str(entry.get("os_sid")):
            errors.append(f"ACCOUNT_SID_MISMATCH:{account}")
        if a.get("enabled") is not True:
            errors.append(f"ACCOUNT_DISABLED:{account}")
        errors.extend(f"{account}:{e}" for e in groups_ok(a.get("groups") or []))
        errors.extend(f"{account}:{e}" for e in logon_rights_ok(a.get("logon_rights") or []))
        accounts[account] = a
    tasks_in = (inputs or {}).get("tasks") or {}
    tasks: dict[str, Any] = {}
    for name in TASK_NAMES:
        task = tasks_in.get(name)
        errors.extend(validate_task_entry(name, task, trust or {}))
        if isinstance(task, dict):
            tasks[name] = task
    receipt = {
        "schema_version": 1,
        "kind": READINESS_KIND,
        "created_at": utcnow(),
        "program_root": str(root),
        "workspace": str(workspace),
        "domain": (inputs or {}).get("domain"),
        "elevated_identity": (inputs or {}).get("elevated_identity"),
        "credential_mode": (config or {}).get("credential_mode"),
        "bootstrap_config": {
            "path": str(cfg_path),
            "sha256": _sha(cfg_path),
            "credential_mode": (config or {}).get("credential_mode"),
            "schema_version": (config or {}).get("schema_version"),
            "runtime_kind": (config or {}).get("runtime_kind"),
            "codex_exe": (config or {}).get("codex_exe"),
            "codex_exe_sha256": (config or {}).get("codex_exe_sha256"),
            "task_names": (config or {}).get("task_names"),
        },
        "trust_store": {
            "path": str(trust_path),
            "canonical_digest": trust_digest,
            "file_sha256": trust_sha,
        },
        "trust_pin": {
            "path": str(pin_path),
            "sha256": _sha(pin_path),
            "trust_store_digest": (pin or {}).get("trust_store_digest"),
            "trust_store_sha256": (pin or {}).get("trust_store_sha256"),
        },
        "public_keys": public_keys,
        "accounts": accounts,
        "tasks": tasks,
        "acls": (inputs or {}).get("acls") or {},
        "workspace_acl": (inputs or {}).get("workspace_acl"),
        "ok": not errors,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


def _run_ps(command: str, timeout: float = 60.0) -> tuple[int, str]:
    try:
        cp = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", command],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout,
        )
        return cp.returncode, (cp.stdout or "") + (cp.stderr or "")
    except Exception as exc:  # noqa: BLE001
        return -1, f"{type(exc).__name__}: {exc}"


def _live_accounts(trust: dict[str, Any]) -> dict[str, Any]:
    via_win = _live_accounts_winapi()
    if via_win is not None:
        return via_win
    names = "@(" + ",".join(f"'{a}'" for a in ROLE_ACCOUNTS.values()) + ")"
    groups = "@('Administrators','Users','AESReviewers')"
    ps = (
        "$ErrorActionPreference='SilentlyContinue'; $r=@{}; "
        f"foreach($n in {names}){{ "
        "$u=Get-LocalUser -Name $n; $g=@(); "
        f"foreach($gn in {groups}){{ try {{ $m=@(Get-LocalGroupMember -Group $gn -ErrorAction Stop | "
        "Where-Object { $_.Name -ieq ($env:COMPUTERNAME + '\\' + $n) }); if($m.Count -gt 0){ $g += $gn } } catch {} }; "
        "$r[$n]=@{ exists=[bool]$u; sid=$(if($u){$u.SID.Value}else{$null}); "
        "enabled=$(if($u){[bool]$u.Enabled}else{$false}); groups=$g } }; "
        "$r | ConvertTo-Json -Depth 6 -Compress"
    )
    rc, out = _run_ps(ps)
    try:
        data = json.loads(out[out.find("{"): out.rfind("}") + 1])
    except Exception:
        return {"probe_error": f"ACCOUNT_PROBE_FAILED:rc={rc}", "raw": out[-400:]}
    return data


def _live_accounts_winapi() -> dict[str, Any] | None:
    """Account/SID/group probe without spawning PowerShell.

    Installed-only e2e runs doctor under a stripped environment where Windows
    PowerShell 5.1 cannot load its managed runtime.  The Win32 account APIs
    give the same facts (existence, SID, disabled flag, local groups) without
    depending on a user profile.
    """
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
        netapi32 = ctypes.WinDLL("netapi32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        class USER_INFO_1(ctypes.Structure):
            _fields_ = [
                ("usri1_name", wintypes.LPWSTR),
                ("usri1_password", wintypes.LPWSTR),
                ("usri1_password_age", wintypes.DWORD),
                ("usri1_priv", wintypes.DWORD),
                ("usri1_home_dir", wintypes.LPWSTR),
                ("usri1_comment", wintypes.LPWSTR),
                ("usri1_flags", wintypes.DWORD),
                ("usri1_script_path", wintypes.LPWSTR),
            ]

        advapi32.LookupAccountNameW.argtypes = [
            wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p,
            ctypes.POINTER(wintypes.DWORD), wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD)]
        advapi32.LookupAccountNameW.restype = wintypes.BOOL
        advapi32.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p,
                                                    ctypes.POINTER(wintypes.LPWSTR)]
        advapi32.ConvertSidToStringSidW.restype = wintypes.BOOL
        netapi32.NetUserGetInfo.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR,
                                            wintypes.DWORD, ctypes.c_void_p]
        netapi32.NetUserGetInfo.restype = wintypes.DWORD
        netapi32.NetUserGetLocalGroups.argtypes = [
            wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
            ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
            ctypes.POINTER(wintypes.DWORD)]
        netapi32.NetUserGetLocalGroups.restype = wintypes.DWORD
        netapi32.NetApiBufferFree.argtypes = [ctypes.c_void_p]
        netapi32.NetApiBufferFree.restype = wintypes.DWORD
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        kernel32.LocalFree.restype = ctypes.c_void_p

        out: dict[str, Any] = {}
        for name in ROLE_ACCOUNTS.values():
            sid_size = wintypes.DWORD(0)
            dom = ctypes.create_unicode_buffer(256)
            dom_size = wintypes.DWORD(256)
            stype = wintypes.DWORD(0)
            advapi32.LookupAccountNameW(
                None, name, None, ctypes.byref(sid_size), dom,
                ctypes.byref(dom_size), ctypes.byref(stype))
            if sid_size.value == 0:
                out[name] = {"exists": False, "sid": None, "enabled": False,
                             "groups": [], "probe": "WIN32_LOOKUP_ACCOUNT"}
                continue
            sid_buf = ctypes.create_string_buffer(sid_size.value)
            ok = advapi32.LookupAccountNameW(
                None, name, ctypes.cast(sid_buf, ctypes.c_void_p),
                ctypes.byref(sid_size), dom, ctypes.byref(dom_size),
                ctypes.byref(stype))
            if not ok:
                out[name] = {"exists": False, "sid": None, "enabled": False,
                             "groups": [], "probe": "WIN32_LOOKUP_ACCOUNT"}
                continue
            strsid = wintypes.LPWSTR()
            sid_val = ctypes.cast(sid_buf, ctypes.c_void_p)
            if advapi32.ConvertSidToStringSidW(sid_val, ctypes.byref(strsid)):
                sid_str = strsid.value
                kernel32.LocalFree(strsid)
            else:
                sid_str = None
            enabled = False
            flags = 0
            pbuf = ctypes.c_void_p()
            if netapi32.NetUserGetInfo(None, name, 1, ctypes.byref(pbuf)) == 0 and pbuf:
                info = ctypes.cast(pbuf, ctypes.POINTER(USER_INFO_1)).contents
                flags = int(info.usri1_flags)
                enabled = not bool(flags & 0x2)
                netapi32.NetApiBufferFree(pbuf)
            groups: list[str] = []
            gbuf = ctypes.c_void_p()
            entries = wintypes.DWORD(0)
            total = wintypes.DWORD(0)
            rc = netapi32.NetUserGetLocalGroups(
                None, name, 0, 1, ctypes.byref(gbuf), 0xFFFFFFFF,
                ctypes.byref(entries), ctypes.byref(total))
            if rc == 0 and gbuf:
                arr = ctypes.cast(gbuf, ctypes.POINTER(wintypes.LPWSTR))
                for i in range(entries.value):
                    groups.append(arr[i])
                netapi32.NetApiBufferFree(gbuf)
            out[name] = {"exists": True, "sid": sid_str, "enabled": enabled,
                         "groups": groups, "flags": flags,
                         "probe": "WIN32_LOOKUP_ACCOUNT"}
        return out
    except Exception:  # noqa: BLE001
        return None


def _classify_schtasks(rc: int, text: str) -> str:
    low = text.lower()
    if rc == 0:
        return "QUERY_ALLOWED"
    denied = ("access is denied", "存取被拒", "拒絕存取", "存取遭到拒絕", "denied")
    missing = ("cannot find", "找不到", "does not exist", "不存在")
    if any(t in low for t in denied):
        return "ACCESS_DENIED"
    if any(t in low for t in missing):
        return "NOT_FOUND"
    return "UNOBSERVABLE"


def _live_tasks() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in TASK_NAMES:
        try:
            cp = subprocess.run(
                ["schtasks.exe", "/Query", "/TN", name],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=30,
            )
            text = (cp.stdout or "") + (cp.stderr or "")
            out[name] = {"exit_code": cp.returncode,
                         "classification": _classify_schtasks(cp.returncode, text),
                         "output_tail": text.strip()[-200:]}
        except Exception as exc:  # noqa: BLE001
            out[name] = {"exit_code": -1, "classification": "UNOBSERVABLE",
                         "output_tail": f"{type(exc).__name__}: {exc}"}
    return out


def _write_probe(path: Path) -> dict[str, Any]:
    target = path / f".aes_readiness_probe_{os.getpid()}_{uuid.uuid4().hex[:8]}"
    try:
        with target.open("x", encoding="utf-8") as fh:
            fh.write("probe")
    except Exception as exc:  # noqa: BLE001
        return {"path": str(path), "write_allowed": False,
                "error": f"{type(exc).__name__}: {exc}"}
    try:
        target.unlink()
    except OSError:
        pass
    return {"path": str(path), "write_allowed": True, "probe_removed": not target.exists()}


def _read_probe(path: Path) -> dict[str, Any]:
    try:
        if path.is_file():
            data = path.read_bytes()
        else:
            data = None
            if path.is_dir():
                list(path.iterdir())
        return {"path": str(path), "read_allowed": True,
                "bytes": len(data or b"")}
    except Exception as exc:  # noqa: BLE001
        return {"path": str(path), "read_allowed": False,
                "error": f"{type(exc).__name__}: {exc}"}


def _cng_open_probe(key_name: str) -> dict[str, Any]:
    ps = (
        "$ErrorActionPreference='Stop'; try { "
        "$k=[System.Security.Cryptography.CngKey]::Open("
        f"'{key_name}',[System.Security.Cryptography.CngProvider]::MicrosoftSoftwareKeyStorageProvider); "
        "$k.Dispose(); 'OPENED' } catch { 'DENIED:' + $_.Exception.Message }"
    )
    rc, out = _run_ps(ps, timeout=60)
    text = out.strip()
    return {"key_name": key_name, "opened": text == "OPENED",
            "output_tail": text[-300:], "exit_code": rc}


def live_isolation_probes(root: Path) -> dict[str, Any]:
    trust_dir = root / "trust" / "reviewers"
    out_base = root / "review-output"
    gate_dir = root / "gate"
    probes = {
        "identity": (os.environ.get("USERNAME") or ""),
        "writes": {
            "trust_store_dir": _write_probe(trust_dir),
            "review_output_R1": _write_probe(out_base / "R1"),
            "review_output_R2": _write_probe(out_base / "R2"),
            "gate_dir": _write_probe(gate_dir),
        },
        "read_gate_signer": _read_probe(gate_dir / "sign_payload.ps1"),
        "read_reviewer_private_area": _read_probe(Path(r"C:\Users\AESReviewerR1")),
        "cng_open": {
            "R1": _cng_open_probe("AESReviewerR1-r23-20261227"),
            "R2": _cng_open_probe("AESReviewerR2-r23-20261227"),
        },
    }
    probes["writes_all_denied"] = all(
        not v["write_allowed"] for v in probes["writes"].values())
    probes["gate_signer_not_readable"] = not probes["read_gate_signer"]["read_allowed"]
    probes["reviewer_private_area_not_readable"] = not probes[
        "read_reviewer_private_area"]["read_allowed"]
    probes["cng_keys_not_openable"] = all(
        not v["opened"] for v in probes["cng_open"].values())
    return probes


def check_reviewer_gate(program_root: str | Path | None = None, *,
                        live: bool = True) -> dict[str, Any]:
    root = Path(program_root) if program_root is not None else default_program_root()
    errors: list[str] = []
    checks: dict[str, Any] = {}

    cfg_path = root / BOOTSTRAP_CONFIG_REL
    trust_path = root / TRUST_STORE_REL
    pin_path = root / TRUST_PIN_REL
    receipt_path = root / READINESS_RECEIPT_REL
    provisioned_marker = (root / "trust").exists() or (root / "gate").exists() \
        or (root / "review-output").exists()
    if not cfg_path.is_file() and not provisioned_marker:
        check = {
            "schema_version": 1, "kind": CHECK_KIND, "ok": False,
            "status": "NOT_PROVISIONED",
            "errors": ["REVIEWER_GATE_NOT_PROVISIONED"],
            "remediation": [REMEDIATION["REVIEWER_GATE_NOT_PROVISIONED"]],
            "program_root": str(root),
            "checks": {
                "bootstrap_config": {"ok": False, "error": "BOOTSTRAP_CONFIG_MISSING"},
            },
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
        return check

    trust: dict[str, Any] | None = None
    pin: dict[str, Any] | None = None
    try:
        cfg = _load(cfg_path)
        checks["bootstrap_config"] = {"ok": True, "path": str(cfg_path),
                                      "credential_mode": cfg.get("credential_mode"),
                                      "schema_version": cfg.get("schema_version"),
                                      "runtime_kind": cfg.get("runtime_kind"),
                                      "codex_exe": cfg.get("codex_exe"),
                                      "codex_exe_sha256": cfg.get("codex_exe_sha256")}
        cfg_errors = validate_bootstrap_config(cfg)
        if cfg_errors:
            checks["bootstrap_config"]["ok"] = False
            checks["bootstrap_config"]["errors"] = cfg_errors
            errors.extend(cfg_errors)
    except Exception:
        errors.append("BOOTSTRAP_CONFIG_MISSING")
        checks["bootstrap_config"] = {"ok": False, "error": "BOOTSTRAP_CONFIG_MISSING"}
    try:
        trust = _load(trust_path)
    except Exception:
        errors.append("TRUST_STORE_MISSING")
    try:
        pin = _load(pin_path)
    except Exception:
        errors.append("TRUST_PIN_MISSING")

    trust_digest = None
    trust_sha = _sha(trust_path)
    if isinstance(trust, dict) and isinstance(pin, dict):
        trust_digest = canonical_digest(trust)
        pin_ok = True
        if pin.get("trust_store_digest") != trust_digest:
            errors.append("TRUST_PIN_DIGEST_MISMATCH")
            pin_ok = False
        if pin.get("trust_store_sha256") != trust_sha:
            errors.append("TRUST_PIN_SHA_MISMATCH")
            pin_ok = False
        v = review_gate.validate_trust_store(
            trust, pinned_digest=str(pin.get("trust_store_digest")),
            require_protected_path=False)
        for e in v.get("errors") or []:
            if e not in errors:
                errors.append(e)
        if v.get("errors"):
            pin_ok = False
        checks["trust_pin"] = {
            "ok": pin_ok,
            "trust_store_path": str(trust_path),
            "trust_store_canonical_digest": trust_digest,
            "trust_store_file_sha256": trust_sha,
            "pin_digest": pin.get("trust_store_digest"),
            "pin_sha256": pin.get("trust_store_sha256"),
            "trust_store_errors": v.get("errors") or [],
        }
        pk_ok = True
        reviewers = (trust.get("reviewers") or {})
        for role, account in ROLE_ACCOUNTS.items():
            p = root / "review-output" / role / "public-key.json"
            try:
                doc = _load(p)
            except Exception:
                errors.append(f"PUBLIC_KEY_MISSING:{role}")
                pk_ok = False
                continue
            entry = reviewers.get(ROLE_TRUST_KEYS[role]) or {}
            if str(doc.get("key_thumbprint")) != str(entry.get("key_thumbprint")):
                errors.append(f"PUBLIC_KEY_THUMBPRINT_MISMATCH:{role}")
                pk_ok = False
            if str(doc.get("os_sid")) != str(entry.get("os_sid")):
                errors.append(f"PUBLIC_KEY_SID_MISMATCH:{role}")
                pk_ok = False
        checks["public_keys"] = {"ok": pk_ok}

    receipt: dict[str, Any] | None = None
    try:
        receipt = _load(receipt_path)
    except Exception:
        errors.append("READINESS_RECEIPT_MISSING")
        checks["readiness_receipt"] = {"ok": False, "error": "READINESS_RECEIPT_MISSING",
                                        "path": str(receipt_path)}
    if isinstance(receipt, dict):
        r_errors = []
        if receipt.get("kind") != READINESS_KIND:
            r_errors.append("READINESS_RECEIPT_KIND_INVALID")
        body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
        if receipt.get("receipt_digest") != canonical_digest(body):
            r_errors.append("READINESS_RECEIPT_DIGEST_MISMATCH")
        if receipt.get("ok") is not True:
            r_errors.append("READINESS_RECEIPT_NOT_OK")
        if (receipt.get("trust_store") or {}).get("canonical_digest") != trust_digest:
            r_errors.append("READINESS_TRUST_DRIFT")
        if (receipt.get("trust_store") or {}).get("file_sha256") != trust_sha:
            r_errors.append("READINESS_TRUST_DRIFT")
        for name in TASK_NAMES:
            r_errors.extend(
                validate_task_entry(name, (receipt.get("tasks") or {}).get(name), trust or {}))
        for role, account in ROLE_ACCOUNTS.items():
            a = (receipt.get("accounts") or {}).get(account) or {}
            r_errors.extend(f"{account}:{e}" for e in logon_rights_ok(a.get("logon_rights") or []))
            r_errors.extend(f"{account}:{e}" for e in groups_ok(a.get("groups") or []))
        for e in r_errors:
            if e not in errors:
                errors.append(e)
        checks["readiness_receipt"] = {
            "ok": not r_errors, "path": str(receipt_path),
            "created_at": receipt.get("created_at"),
            "receipt_digest": receipt.get("receipt_digest"),
            "elevated_identity": receipt.get("elevated_identity"),
            "errors": sorted(set(r_errors)),
        }

    identity = ""
    is_default_root = False
    try:
        is_default_root = Path(root).resolve() == default_program_root().resolve()
    except OSError:
        is_default_root = False
    if live and is_default_root:
        try:
            cp = subprocess.run(["whoami"], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=15)
            identity = (cp.stdout or "").strip()
        except Exception:  # noqa: BLE001
            identity = ""
        checks["identity"] = identity
        sandbox_identity = "codexsandboxoffline" in identity.lower()
        if isinstance(cfg, dict):
            cfg_acl_errors = validate_bootstrap_config(cfg, check_acl=True)
            if cfg_acl_errors:
                checks["bootstrap_config"]["live_errors"] = cfg_acl_errors
                errors.extend(cfg_acl_errors)
        acc = _live_accounts(trust or {})
        acc_errors = []
        reviewers = (trust or {}).get("reviewers") or {}
        for role, account in ROLE_ACCOUNTS.items():
            a = acc.get(account) if isinstance(acc, dict) else None
            if not isinstance(a, dict) or not a.get("exists"):
                acc_errors.append(f"ACCOUNT_MISSING:{account}")
                continue
            entry = reviewers.get(ROLE_TRUST_KEYS[role]) or {}
            if str(a.get("sid")) != str(entry.get("os_sid")):
                acc_errors.append(f"ACCOUNT_SID_MISMATCH:{account}")
            if a.get("enabled") is not True:
                acc_errors.append(f"ACCOUNT_DISABLED:{account}")
            for g in a.get("groups") or []:
                if g == "Administrators":
                    acc_errors.append(f"ACCOUNT_IN_ADMINISTRATORS:{account}")
            if "AESReviewers" not in (a.get("groups") or []):
                acc_errors.append(f"ACCOUNT_NOT_IN_REVIEWER_GROUP:{account}")
        checks["accounts_live"] = {"ok": not acc_errors, "errors": acc_errors,
                                    "probe": acc}
        errors.extend(acc_errors)
        tasks = _live_tasks()
        task_errors = []
        for name, row in tasks.items():
            cls = row.get("classification")
            if cls == "QUERY_ALLOWED":
                task_errors.append(f"TASK_NOT_PROTECTED:{name}")
            elif cls == "ACCESS_DENIED":
                continue
            elif cls == "NOT_FOUND":
                if sandbox_identity:
                    # The offline sandbox identity cannot see any Task
                    # Scheduler path; the protected elevated receipt remains
                    # authoritative for existence in that context.
                    continue
                task_errors.append(f"TASK_MISSING:{name}")
            else:
                if not sandbox_identity:
                    task_errors.append(f"TASK_QUERY_UNOBSERVABLE:{name}")
        checks["tasks_live"] = {
            "ok": not task_errors,
            "probe_mode": "SANDBOX_IDENTITY_RECEIPT_AUTHORITATIVE"
                          if sandbox_identity else "USER_IDENTITY_LIVE",
            "errors": task_errors,
            "tasks": tasks,
        }
        errors.extend(task_errors)
        iso = live_isolation_probes(root)
        iso_errors = []
        for label, row in iso["writes"].items():
            if row["write_allowed"]:
                iso_errors.append(f"MAIN_CAN_WRITE:{label}")
        if iso["read_gate_signer"]["read_allowed"]:
            iso_errors.append("GATE_SIGNER_READABLE")
        if iso["read_reviewer_private_area"]["read_allowed"]:
            iso_errors.append("REVIEWER_PRIVATE_AREA_READABLE")
        for role, row in iso["cng_open"].items():
            if row["opened"]:
                iso_errors.append(f"MAIN_CAN_OPEN_REVIEWER_CNG_KEY:{role}")
        checks["isolation_live"] = {"ok": not iso_errors, "errors": iso_errors,
                                     "probes": iso}
        errors.extend(iso_errors)
    else:
        checks["live_probes"] = {
            "ok": None,
            "status": "SKIPPED_OFFLINE_FIXTURE" if live else "SKIPPED_BY_REQUEST",
        }

    errors = sorted(set(errors))
    remediation: list[str] = []
    for err in errors:
        key = err.split(":", 1)[0]
        fix = REMEDIATION.get(key)
        if fix and fix not in remediation:
            remediation.append(fix)
    if not remediation and errors:
        remediation.append("aes bootstrap-reviewers")
    return {
        "schema_version": 1,
        "kind": CHECK_KIND,
        "ok": not errors,
        "status": "READY" if not errors else "NOT_READY",
        "errors": errors,
        "remediation": remediation,
        "program_root": str(root),
        "checks": checks,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


__all__ = [
    "BOOTSTRAP_FILES",
    "READINESS_KIND",
    "TASK_NAMES",
    "build_readiness_receipt",
    "canonical_digest",
    "check_reviewer_gate",
    "default_program_root",
    "live_isolation_probes",
    "validate_task_entry",
]
