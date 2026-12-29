"""PA-ASES candidate strict execution gate backed by AES CLI (R2-P3/P8).

Fail-closed properties (REQ-AES-044 / AC-66, AC-74):

* the approved AES root and approved state DB are explicit trust anchors;
* both anchors are checked for ownership and writable group/world ACLs;
* every startup / task / effect phase calls AES ``verify-grant``;
* the returned receipt must bind grant, task, lane, scope, digest, lease,
  attempt and fencing token.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

from .util import PaAsesError, canonical_json, native_path, now_iso, write_json


def _digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def _scope_list(value) -> list[str]:
    if isinstance(value, list):
        return sorted({str(v).strip() for v in value if str(v).strip()})
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("["):
            try:
                arr = json.loads(text)
            except Exception as exc:  # noqa: BLE001
                raise PaAsesError("BAD_WRITE_SCOPE", f"write_scope JSON 無效：{exc}") from exc
            return _scope_list(arr)
        return sorted({p.strip() for p in text.split(",") if p.strip()})
    raise PaAsesError("BAD_WRITE_SCOPE", "write_scope 必須是字串或陣列")


def _posix_acl_check(path: Path, *, what: str) -> None:
    try:
        st = path.stat()
    except OSError as exc:
        raise PaAsesError("AES_VERIFY_GRANT_UNTRUSTED",
                          f"{what} 無法讀取 ownership/ACL：{exc}") from exc
    if hasattr(os, "geteuid") and st.st_uid != os.geteuid():
        raise PaAsesError(
            "AES_VERIFY_GRANT_UNTRUSTED",
            f"{what} 不是由目前使用者擁有：uid={st.st_uid}",
        )
    if st.st_mode & 0o022:
        raise PaAsesError(
            "AES_VERIFY_GRANT_UNTRUSTED",
            f"{what} 允許 group/world 寫入（mode={oct(st.st_mode & 0o777)}）",
        )


@lru_cache(maxsize=1)
def _current_windows_user_sid() -> str | None:
    try:
        proc = subprocess.run(
            ["whoami", "/user", "/fo", "csv", "/nh"],
            capture_output=True, text=True, timeout=10,
            encoding="utf-8", errors="replace",
        )
    except Exception:  # noqa: BLE001
        return None
    if proc.returncode != 0:
        return None
    for part in proc.stdout.replace('"', "").split(","):
        part = part.strip()
        if part.upper().startswith("S-1-"):
            return part
    return None


def _windows_owner_sid(path: Path) -> str | None:
    try:
        import ctypes
        from ctypes import wintypes

        advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        advapi32.GetNamedSecurityInfoW.argtypes = [
            wintypes.LPCWSTR, ctypes.c_int, wintypes.DWORD,
            ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_void_p),
        ]
        advapi32.GetNamedSecurityInfoW.restype = wintypes.DWORD
        advapi32.ConvertSidToStringSidW.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR),
        ]
        advapi32.ConvertSidToStringSidW.restype = wintypes.BOOL
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        kernel32.LocalFree.restype = ctypes.c_void_p

        SE_FILE_OBJECT = 1
        OWNER_SECURITY_INFORMATION = 0x00000001
        psd = ctypes.c_void_p()
        psid = ctypes.c_void_p()
        rc = advapi32.GetNamedSecurityInfoW(
            str(path), SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION,
            ctypes.byref(psid), None, None, None, ctypes.byref(psd),
        )
        if rc != 0 or not psid.value:
            return None
        try:
            text = wintypes.LPWSTR()
            if not advapi32.ConvertSidToStringSidW(psid, ctypes.byref(text)):
                return None
            try:
                return str(text.value)
            finally:
                kernel32.LocalFree(text)
        finally:
            if psd.value:
                kernel32.LocalFree(psd)
    except Exception:  # noqa: BLE001
        return None


FORBIDDEN_WINDOWS_PRINCIPALS = (
    "everyone", "builtin\\users", "authenticated users",
    "nt authority\\authenticated users", "builtin\\guests",
    "nt authority\\anonymous logon", "nt authority\\network",
    "nt authority\\interactive", "s-1-1-0", "s-1-5-32-545",
    "s-1-5-11", "s-1-5-32-546", "s-1-5-7", "s-1-5-2", "s-1-5-4",
)

ALLOWED_WINDOWS_SYSTEM_PRINCIPALS = (
    "nt authority\\system", "builtin\\administrators",
    "nt service\\trustedinstaller", "s-1-5-18", "s-1-5-32-544",
)
ALLOWED_WINDOWS_OWNER_PRINCIPALS = (
    "owner rights", "s-1-3-4",
)


def _is_write_ace(tokens: list[str]) -> bool:
    upper = {t.upper() for t in tokens}
    if "DENY" in upper:
        return False
    for token in upper:
        if token in {"F", "M", "W", "D", "WD", "AD", "WEA", "WA",
                     "GW", "GA", "WO", "MA"}:
            return True
        if token.startswith("W") and token not in {"NW"}:
            return True
    return False


def _windows_acl_check(path: Path, *, what: str) -> None:
    owner = _windows_owner_sid(path)
    current_sid = _current_windows_user_sid()
    if not owner or not current_sid or owner.upper() != current_sid.upper():
        raise PaAsesError(
            "AES_VERIFY_GRANT_UNTRUSTED",
            f"{what} ownership 不是目前使用者（owner={owner!r} current={current_sid!r}）",
        )
    try:
        proc = subprocess.run(
            ["icacls", native_path(path)],
            capture_output=True, text=True, timeout=15,
            encoding="utf-8", errors="replace",
        )
    except OSError as exc:
        raise PaAsesError("AES_VERIFY_GRANT_UNTRUSTED",
                          f"{what} 無法執行 icacls：{exc}") from exc
    if proc.returncode != 0:
        raise PaAsesError(
            "AES_VERIFY_GRANT_UNTRUSTED",
            f"{what} icacls 失敗 rc={proc.returncode}：{proc.stderr[-200:]}",
        )
    current_name = (
        f"{os.environ.get('USERDOMAIN', '')}\\{os.environ.get('USERNAME', '')}"
    ).strip("\\").lower()
    username = (os.environ.get("USERNAME") or "").lower()
    path_text = str(path)
    found_ace = False
    for raw_line in proc.stdout.splitlines():
        line = raw_line.rstrip()
        match = re.search(r":((?:\([^)]*\))+)\s*$", line)
        if not match:
            continue
        prefix = line[:match.start()].strip()
        if prefix.startswith(path_text):
            prefix = prefix[len(path_text):].strip()
        elif prefix.endswith(path_text):
            prefix = prefix[:-len(path_text)].strip()
        principal = prefix.strip().lower()
        if not principal:
            continue
        tokens = re.findall(r"\(([^)]*)\)", match.group(1))
        if not _is_write_ace(tokens):
            continue
        found_ace = True
        if any(bad in principal for bad in FORBIDDEN_WINDOWS_PRINCIPALS):
            raise PaAsesError(
                "AES_VERIFY_GRANT_UNTRUSTED",
                f"{what} 允許 group/world 寫入：{prefix}",
            )
        allowed = (
            principal in {
                current_name, username, f"{username}@{current_name}",
            }
            or any(good in principal for good in ALLOWED_WINDOWS_SYSTEM_PRINCIPALS)
            # Windows emits the special OWNER RIGHTS SID for inherited write
            # ACEs on objects created by their owner.  The owner was already
            # verified above to equal the current process SID, so this cannot
            # grant another principal write access.
            or any(good == principal or good in principal
                   for good in ALLOWED_WINDOWS_OWNER_PRINCIPALS)
            or principal.startswith("s-1-15-2-")
        )
        if not allowed:
            raise PaAsesError(
                "AES_VERIFY_GRANT_UNTRUSTED",
                f"{what} 有不被信任的主體具寫入權限：{prefix}",
            )
    if not found_ace:
        # Every checked approved path must have at least an owner/administrator
        # write ACE in normal Windows ACL output; inability to parse means we
        # cannot certify it, so fail closed.
        raise PaAsesError("AES_VERIFY_GRANT_UNTRUSTED",
                          f"{what} 無法辨識任何寫入 ACL，fail-closed")


def _check_approved_acl(path: Path, *, is_dir: bool, what: str) -> None:
    try:
        exists = path.is_dir() if is_dir else path.is_file()
    except OSError as exc:
        raise PaAsesError("AES_VERIFY_GRANT_UNTRUSTED",
                          f"{what} 無法檢查：{exc}") from exc
    if not exists:
        raise PaAsesError("AES_VERIFY_GRANT_UNAVAILABLE",
                          f"{what} 不存在：{path}")
    if os.name == "nt":
        _windows_acl_check(path, what=what)
    else:
        _posix_acl_check(path, what=what)


class AesGrantGate:
    def __init__(self, *, aes_root: str | Path, grant_file: str | Path,
                 state_dir: str | Path, timeout_seconds: float = 30.0,
                 approved_state_db: str | Path | None = None,
                 approved_aes_root: str | Path | None = None):
        approved_db_value = (
            approved_state_db
            if approved_state_db is not None
            else os.environ.get("AES_APPROVED_STATE_DB")
        )
        if not approved_db_value or not str(approved_db_value).strip():
            raise PaAsesError(
                "AES_VERIFY_GRANT_UNBOUND",
                "approved_state_db 必須明示（建構參數或 AES_APPROVED_STATE_DB）",
            )
        approved_root_value = (
            approved_aes_root
            if approved_aes_root is not None
            else os.environ.get("AES_APPROVED_ROOT")
        )
        if not approved_root_value or not str(approved_root_value).strip():
            raise PaAsesError(
                "AES_VERIFY_GRANT_UNAVAILABLE",
                "approved AES root 必須明示（建構參數或 AES_APPROVED_ROOT）",
            )
        self.aes_root = Path(aes_root).resolve()
        self.approved_aes_root = Path(approved_root_value).resolve()
        self.approved_state_db = Path(approved_db_value).resolve()
        self.grant_file = Path(grant_file).resolve()
        self.state_dir = Path(state_dir)
        self.timeout_seconds = float(timeout_seconds)
        if self.aes_root != self.approved_aes_root:
            raise PaAsesError(
                "AES_VERIFY_GRANT_UNAVAILABLE",
                "aes_root 不在 approved AES root 信任根",
            )
        if not (self.aes_root / "src" / "aes").is_dir():
            raise PaAsesError("AES_VERIFY_GRANT_UNAVAILABLE",
                              f"aes_root 不是可執行 AES 根目錄：{self.aes_root}")
        if not self.grant_file.is_file():
            raise PaAsesError("AES_VERIFY_GRANT_UNAVAILABLE",
                              f"grant 檔不存在：{self.grant_file}")
        if not self.approved_state_db.is_file():
            raise PaAsesError(
                "AES_VERIFY_GRANT_UNBOUND",
                f"approved state DB 不存在：{self.approved_state_db}",
            )
        self.grants = self._load_grants()
        self.first_grant = next(iter(self.grants.values()))
        _check_approved_acl(
            self.approved_aes_root, is_dir=True, what="approved AES root",
        )
        _check_approved_acl(
            self.approved_state_db, is_dir=False, what="approved state DB",
        )

    def _load_grants(self) -> dict:
        try:
            raw = json.loads(self.grant_file.read_text(encoding="utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            raise PaAsesError("AES_VERIFY_GRANT_INVALID", f"grant JSON 無效：{exc}") from exc
        if isinstance(raw, dict) and raw.get("kind") == "EXECUTION_GRANT":
            items = [raw]
        elif isinstance(raw, dict) and isinstance(raw.get("grants"), (list, dict)):
            g = raw["grants"]
            items = list(g.values()) if isinstance(g, dict) else list(g)
        elif isinstance(raw, list):
            items = raw
        else:
            raise PaAsesError("AES_VERIFY_GRANT_INVALID", "grant 必須是 EXECUTION_GRANT 或 grants envelope")
        out = {}
        for g in items:
            if not isinstance(g, dict) or g.get("kind") != "EXECUTION_GRANT":
                raise PaAsesError("AES_VERIFY_GRANT_INVALID", "grant kind 不符")
            for key in ("grant_id", "task_id", "lane_id", "write_scope", "digest"):
                if key not in g:
                    raise PaAsesError("AES_VERIFY_GRANT_INVALID", f"grant 缺少 {key}")
            tid = g["task_id"]
            if tid in out:
                raise PaAsesError("AES_VERIFY_GRANT_INVALID", f"同 task 多個 grant：{tid}")
            out[tid] = g
        if not out:
            raise PaAsesError("AES_VERIFY_GRANT_INVALID", "grant 清單為空")
        return out

    def _grant_for(self, task_id: str) -> dict:
        g = self.grants.get(task_id)
        if g is None:
            raise PaAsesError("AES_VERIFY_GRANT_DENIED",
                              f"task {task_id} 沒有 AES ExecutionGrant")
        return g

    def _invoke(self, grant: dict, task_id: str, phase: str) -> dict:
        state_db = grant.get("aes_state_db")
        if not isinstance(state_db, str) or not state_db.strip():
            raise PaAsesError("AES_VERIFY_GRANT_UNBOUND", "grant 缺少 aes_state_db 綁定")
        if Path(state_db).resolve() != self.approved_state_db:
            raise PaAsesError("AES_VERIFY_GRANT_UNBOUND",
                              "grant aes_state_db 不在 approved state DB 信任根")
        if self.aes_root != self.approved_aes_root:
            raise PaAsesError("AES_VERIFY_GRANT_UNAVAILABLE",
                              "aes_root 不在 approved AES root 信任根")
        _check_approved_acl(
            self.approved_aes_root, is_dir=True, what="approved AES root",
        )
        _check_approved_acl(
            self.approved_state_db, is_dir=False, what="approved state DB",
        )
        scope = _scope_list(grant.get("write_scope"))
        grant_text = json.dumps(grant, ensure_ascii=False, indent=2)
        with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8",
                                         delete=False) as fh:
            fh.write(grant_text)
            temp_path = Path(fh.name)
        try:
            env = os.environ.copy()
            old_pp = env.get("PYTHONPATH", "")
            env["PYTHONPATH"] = str(self.aes_root / "src") + (os.pathsep + old_pp if old_pp else "")
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            argv = [
                sys.executable, "-B", "-m", "aes", "orchestrate", "verify-grant",
                "--state", str(self.approved_state_db), "--grant", str(temp_path),
                "--task-id", task_id, "--lane-id", grant["lane_id"],
                "--write-scope", json.dumps(scope, ensure_ascii=False), "--json",
            ]
            try:
                proc = subprocess.run(argv, cwd=str(self.aes_root), env=env,
                                      capture_output=True, text=True, timeout=self.timeout_seconds,
                                      encoding="utf-8", errors="replace")
            except subprocess.TimeoutExpired as exc:
                raise PaAsesError("AES_VERIFY_GRANT_TIMEOUT", "AES verify-grant 逾時") from exc
            except OSError as exc:
                raise PaAsesError("AES_VERIFY_GRANT_UNAVAILABLE",
                                  f"無法執行 AES verify-grant：{exc}") from exc
        finally:
            try:
                temp_path.unlink()
            except OSError:
                pass
        try:
            data = json.loads(proc.stdout)
        except Exception as exc:  # noqa: BLE001
            raise PaAsesError("AES_VERIFY_GRANT_INVALID",
                              f"AES verify-grant 非 JSON（rc={proc.returncode}）：{proc.stderr[-200:]}") from exc
        if not isinstance(data, dict):
            raise PaAsesError("AES_VERIFY_GRANT_INVALID", "AES verify-grant 必須回傳 JSON object")
        body = {k: v for k, v in data.items() if k not in ("digest", "ok", "exit_code")}
        if data.get("kind") != "GRANT_VERIFICATION_RECEIPT" or data.get("digest") != _digest(body):
            raise PaAsesError("AES_VERIFY_GRANT_INVALID", "GRANT_VERIFICATION_RECEIPT digest/kind 不符")
        reasons = list(data.get("reasons") or [])
        for field in ("lease_id", "attempt_id", "fencing_token"):
            if not isinstance(data.get(field), str) or not data.get(field, "").strip():
                reasons.append(f"MISSING_{field.upper()}")
        if reasons:
            raise PaAsesError(
                "AES_VERIFY_GRANT_DENIED",
                f"AES grant gate DENY phase={phase} reasons={osorted(reasons)} rc={proc.returncode}",
            )
        if proc.returncode != 0 or data.get("ok") is not True \
                or data.get("decision") != "ALLOW" or data.get("exit_code") != 0:
            raise PaAsesError(
                "AES_VERIFY_GRANT_DENIED",
                f"AES grant gate DENY phase={phase} reasons={osorted(reasons)} rc={proc.returncode}",
            )
        try:
            receipt_scope = _scope_list(data.get("write_scope"))
        except PaAsesError:
            receipt_scope = None
        allowed = (
            data.get("grant_id") == grant["grant_id"]
            and data.get("task_id") == task_id
            and data.get("lane_id") == grant["lane_id"]
            and receipt_scope == scope
            and isinstance(data.get("grant_id"), str)
        )
        if grant.get("lease_id") is not None and data.get("lease_id") != grant.get("lease_id"):
            allowed = False
        if grant.get("attempt_id") is not None and data.get("attempt_id") != grant.get("attempt_id"):
            allowed = False
        grant_fencing = grant.get("fencing_token")
        if grant_fencing is not None and data.get("fencing_token") != grant_fencing:
            allowed = False
        if not allowed:
            raise PaAsesError(
                "AES_VERIFY_GRANT_DENIED",
                f"AES grant gate DENY phase={phase}：receipt scope/grant/fencing 不符",
            )
        return data

    def _save_raw(self, data: dict, phase: str) -> str:
        gid = str(data.get("grant_id"))
        lease = str(data.get("lease_id"))
        attempt = str(data.get("attempt_id"))
        folder = self.state_dir / "strict" / gid / lease / attempt
        Path(native_path(folder)).mkdir(parents=True, exist_ok=True)
        name = f"receipt-{phase}-{data.get('verification_id', 'unknown')}.json"
        path = folder / name
        write_json(path, data)
        return path.relative_to(self.state_dir).as_posix()

    def verify_startup(self) -> dict:
        data = self._invoke(self.first_grant, self.first_grant["task_id"], "startup")
        self.state_dir.mkdir(parents=True, exist_ok=True)
        write_json(self.state_dir / "strict.json", {
            "schema_version": 1, "kind": "PAASES_STRICT_ROOT",
            "aes_root": str(self.aes_root), "grant_file": str(self.grant_file),
            "approved_state_db": str(self.approved_state_db),
            "startup_receipt_digest": data["digest"], "created_at": now_iso(),
        })
        self._save_raw(data, "startup")
        self._startup_receipt = data
        return data

    def verify_task(self, row: dict) -> dict:
        grant = self._grant_for(row["task_id"])
        row_scope = _scope_list(row.get("write_scope"))
        if row_scope != _scope_list(grant.get("write_scope")):
            raise PaAsesError("AES_VERIFY_GRANT_DENIED",
                              f"task {row['task_id']} DAG write_scope 與 AES grant scope 不符")
        data = self._invoke(grant, row["task_id"], "task")
        self._save_raw(data, "task")
        return data

    def verify_effect(self, row: dict) -> dict:
        grant = self._grant_for(row["task_id"])
        row_scope = _scope_list(row.get("write_scope"))
        if row_scope != _scope_list(grant.get("write_scope")):
            raise PaAsesError("AES_VERIFY_GRANT_DENIED",
                              f"task {row['task_id']} DAG write_scope 與 AES grant scope 不符")
        data = self._invoke(grant, row["task_id"], "effect")
        data = dict(data)
        data["raw_receipt_ref"] = self._save_raw(data, "effect")
        return data

    def grant_for(self, task_id: str) -> dict:
        return self._grant_for(task_id)


def osorted(values) -> list:
    return sorted(set(values))
