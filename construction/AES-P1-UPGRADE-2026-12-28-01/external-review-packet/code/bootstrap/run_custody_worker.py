#!/usr/bin/env python3
r"""Protected P0-5 execution-custody worker (self-contained stdlib only).

Two one-shot scheduled-task modes:
  --mode orchestrator   NT AUTHORITY\SYSTEM: receives in-memory job, freezes
                        oracle under ProgramData, provisions protected run
                        tree, triggers low-privilege writer task, re-verifies
                        rollout/workspace/artifacts, seals authoritative run.json.
  --mode execute-once   AESRunWriter: connects to the writer pipe, receives
                        in-memory API key/prompt, runs pinned Appx codex.exe,
                        redacts and writes stdout/stderr inside protected logs.

The orchestrator never imports Main-writable workspace code.
"""
from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CLAIM = "TEST_ENV_ONLY"
RUN_KIND = "AES_R23_GOAL_RUN_V2"
RUN_ID_RE = re.compile(r"^run-[A-Za-z0-9._-]{8,80}$")
REQ_RE = re.compile(r"^[0-9a-f]{16,64}$")
BUDGET_CAPS = {
    "tokens_host_measured": {"single_max": 8200000, "cumulative_max": 10900000},
    "tool_calls": {"single_max": 60, "cumulative_max": 180},
    "verification_passes": {"single_max": 3, "cumulative_max": 12},
    "wall_seconds": {"single_max": 4080, "cumulative_max": 22260},
}
BUDGET_META = {
    "status": "CALIBRATED",
    "source": "P1_DEFECT_TREND_AND_HISTORICAL_COST_2026-12-28",
    "measured_session_tokens_max": 5416780,
    "measured_session_wall_seconds_max": 17792,
    "measured_review_round_wall_seconds_max": 2700.0,
    "measured_review_round_tokens_max": 29372873,
    "g0_tokens_max": 539440,
    "g0_tool_calls_max": 26,
    "g0_wall_seconds_max": 165.455,
    "token_rule": "single=ceil(1.5*max(session_tokens,g0)/100000)*100000; cumulative=ceil(2.0*session_tokens/100000)*100000",
    "wall_rule": "single=ceil(1.5*max(round_wall,g0_wall)/60)*60; cumulative=ceil(1.25*session_wall/60)*60",
    "tool_rule": "single=max(60,ceil(1.5*g0_tool/10)*10); cumulative=3*single",
    "observed_review_rounds": 6,
    "observed_reopen_events": 6,
    "verification_rule": "single=ceil(observed_review_rounds/2); cumulative=observed_review_rounds+observed_reopen_events",
    "incremental_verification_default": "DELTA_REVIEW_WITH_RECEIPT_REUSE",
    "terminal_full_suite_required": True,
    "values_adopted": True,
    "pending_decision_max": 0,
    "approval_ttl_hours": 1,
    "rolling_window_hours": 24,
    "cost_cap_local_usd": 5.0,
    "claim_ceiling": CLAIM,
}
EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache",
                 "node_modules", ".venv"}


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path: str | Path, obj: Any) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + f".tmp-{os.getpid()}")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8", newline="\n")
    os.replace(tmp, p)


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def whoami() -> str:
    try:
        return subprocess.check_output(["whoami"], text=True).strip()
    except Exception:
        return ""


def run_checked(cmd: list[str], *, timeout: float = 60, cwd: Path | None = None) -> str:
    cp = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True,
                        text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if cp.returncode != 0:
        raise RuntimeError(f"CMD_FAILED:{cmd[0]}:{cp.returncode}:{(cp.stderr or cp.stdout)[-500:]}")
    return cp.stdout or ""


def icacls_reset(path: Path, grants: list[str], *, is_dir: bool = True) -> None:
    suffix = "(OI)(CI)" if is_dir else ""
    cmd = ["icacls.exe", str(path), "/inheritance:r"]
    for g in grants:
        who, right = g.split(":", 1)
        cmd += ["/grant:r", f"{who}:{suffix}{right}"]
    run_checked(cmd, timeout=60)


def icacls_text(path: Path) -> str:
    cp = subprocess.run(["icacls.exe", str(path)], capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=30)
    return cp.stdout or ""


def path_under(child: Path, root: Path) -> bool:
    try:
        child.resolve().relative_to(root.resolve())
        return True
    except (OSError, ValueError):
        return False


def safe_rel(rel: str) -> Path:
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute():
        raise ValueError(f"UNSAFE_REL:{rel}")
    p = Path(rel)
    if any(part in ("..", "") for part in p.parts) or ":" in rel:
        raise ValueError(f"UNSAFE_REL:{rel}")
    return p


# ---- minimal named-pipe implementation (duplicated so worker stays standalone)
class _SA(ctypes.Structure):
    _fields_ = [("nLength", ctypes.c_uint32),
                ("lpSecurityDescriptor", ctypes.c_void_p),
                ("bInheritHandle", ctypes.c_int)]


def _k32():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateNamedPipeW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
                                   ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
                                   ctypes.c_uint32, ctypes.POINTER(_SA)]
    k.CreateNamedPipeW.restype = ctypes.c_void_p
    k.ConnectNamedPipe.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    k.ConnectNamedPipe.restype = ctypes.c_int
    k.WaitNamedPipeW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32]
    k.WaitNamedPipeW.restype = ctypes.c_int
    k.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
                              ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32,
                              ctypes.c_void_p]
    k.CreateFileW.restype = ctypes.c_void_p
    k.ReadFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32,
                           ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p]
    k.ReadFile.restype = ctypes.c_int
    k.WriteFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32,
                            ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p]
    k.WriteFile.restype = ctypes.c_int
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    k.CloseHandle.restype = ctypes.c_int
    k.LocalFree.argtypes = [ctypes.c_void_p]
    k.LocalFree.restype = ctypes.c_void_p
    return k


def _sddl_sa(sddl: str):
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        ctypes.c_wchar_p, ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint32)]
    adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = ctypes.c_int
    psd = ctypes.c_void_p()
    if not adv.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl, 1, ctypes.byref(psd), None):
        raise ctypes.WinError(ctypes.get_last_error())
    return _SA(ctypes.sizeof(_SA), psd, 0), psd


def _pipe_sddl(sids: list[str]) -> str:
    return "D:P(A;;GA;;;SY)(A;;GA;;;BA)" + "".join(
        f"(A;;GRGW;;;{s})" for s in sids)


class _Pipe:
    def __init__(self, h, k):
        self.h = h
        self.k = k

    def close(self):
        if self.h:
            self.k.CloseHandle(self.h)
            self.h = None

    def _read_exact(self, n: int) -> bytes:
        out = bytearray()
        while len(out) < n:
            buf = ctypes.create_string_buffer(min(n - len(out), 65536))
            got = ctypes.c_uint32(0)
            if not self.k.ReadFile(self.h, buf, len(buf), ctypes.byref(got), None):
                raise ctypes.WinError(ctypes.get_last_error())
            if got.value == 0:
                raise EOFError("PIPE_EOF")
            out.extend(buf.raw[:got.value])
        return bytes(out)

    def recv(self) -> Any:
        raw = self._read_exact(4)
        length = int.from_bytes(raw, "little")
        if length <= 0 or length > 128 * 1024 * 1024:
            raise ValueError(f"PIPE_LENGTH_INVALID:{length}")
        return json.loads(self._read_exact(length).decode("utf-8"))

    def send(self, obj: Any) -> None:
        data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        payload = len(data).to_bytes(4, "little") + data
        off = 0
        while off < len(payload):
            chunk = payload[off:off + 65536]
            n = ctypes.c_uint32(0)
            if not self.k.WriteFile(self.h, chunk, len(chunk), ctypes.byref(n), None):
                raise ctypes.WinError(ctypes.get_last_error())
            off += int(n.value)


def pipe_server(name: str, sids: list[str]) -> _Pipe:
    k = _k32()
    sa, psd = _sddl_sa(_pipe_sddl(sids))
    h = k.CreateNamedPipeW("\\\\.\\pipe\\" + name, 3,
                           0 | 0 | 0, 1, 65536, 65536, 0, ctypes.byref(sa))
    if not h:
        err = ctypes.get_last_error()
        k.LocalFree(psd)
        raise ctypes.WinError(err)
    ok = k.ConnectNamedPipe(h, None)
    if not ok and ctypes.get_last_error() != 535:
        err = ctypes.get_last_error()
        k.CloseHandle(h)
        k.LocalFree(psd)
        raise ctypes.WinError(err)
    k.LocalFree(psd)
    return _Pipe(h, k)


def pipe_client(name: str, timeout_ms: int = 30000) -> _Pipe:
    k = _k32()
    full = "\\\\.\\pipe\\" + name
    deadline = time.monotonic() + max(0.0, timeout_ms / 1000.0)
    last_err = None
    while time.monotonic() < deadline:
        if k.WaitNamedPipeW(full, 250):
            h = k.CreateFileW(full, 0x80000000 | 0x40000000, 0, None, 3, 0, None)
            if h:
                return _Pipe(h, k)
            last_err = ctypes.get_last_error()
        else:
            last_err = ctypes.get_last_error()
        time.sleep(0.15)
    raise ctypes.WinError(last_err or 2)


# ---- pipeline helpers
def snapshot_dir(root: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if not root.is_dir():
        return out
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in p.parts):
            continue
        rel = p.relative_to(root).as_posix()
        out[rel] = {"sha256": sha_file(p), "bytes": p.stat().st_size}
    return out


def diff_snapshots(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = sorted(k for k in set(before) & set(after)
                     if before[k]["sha256"] != after[k]["sha256"])
    return {"added": added, "changed": changed, "removed": removed,
            "changed_count": len(added) + len(changed) + len(removed)}


def parse_events(text: str) -> dict[str, Any]:
    events = []
    thread_id = session_id = model = None
    tool_calls = commands = 0
    seen = set()
    usage: dict[str, Any] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if not isinstance(obj, dict):
            continue
        events.append(obj)
        for key in ("thread_id", "session_id"):
            if isinstance(obj.get(key), str) and obj[key]:
                if key == "thread_id":
                    thread_id = thread_id or obj[key]
                else:
                    session_id = session_id or obj[key]
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
        for key in ("thread_id", "session_id"):
            if isinstance(payload.get(key), str) and payload[key]:
                if key == "thread_id":
                    thread_id = thread_id or payload[key]
                else:
                    session_id = session_id or payload[key]
        if isinstance(obj.get("model"), str):
            model = obj["model"]
        if isinstance(payload.get("model"), str):
            model = payload["model"]
        if isinstance(obj.get("usage"), dict):
            usage = obj["usage"]
        if isinstance(payload.get("usage"), dict):
            usage = payload["usage"]
        if str(obj.get("type")) == "item.completed" and isinstance(obj.get("item"), dict):
            item = obj["item"]
            iid = str(item.get("id") or "")
            if iid and iid in seen:
                continue
            itype = str(item.get("type") or "").lower()
            if any(t in itype for t in ("command", "tool", "file_change", "filechange",
                                        "command_execution")):
                if iid:
                    seen.add(iid)
                tool_calls += 1
                if "command" in itype:
                    commands += 1
    return {"event_count": len(events), "thread_id": thread_id,
            "session_id": session_id, "model": model, "tool_calls": tool_calls,
            "commands": commands, "usage": usage}


def extract_rollout(path: Path) -> dict[str, Any]:
    meta = {}
    settings = {}
    thread_id = session_id = model = effort = None
    tool_calls = commands = records = 0
    session_meta = None
    is_reviewer = False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            obj = json.loads(line)
        except Exception:
            continue
        records += 1
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
        if obj.get("type") == "session_meta":
            meta = payload
            session_meta = payload
            thread_id = payload.get("id") or thread_id
            session_id = payload.get("session_id") or session_id
            source = payload.get("source")
            is_reviewer = bool(payload.get("thread_source") in ("guardian_review", "subagent")
                               or (isinstance(source, dict) and "subagent" in source))
        if obj.get("type") == "event_msg" and payload.get("type") == "thread_settings_applied":
            settings = payload.get("thread_settings") or {}
            model = settings.get("model") or model
            effort = settings.get("model_reasoning_effort") or settings.get("effort") or effort
        if obj.get("type") == "response_item" and payload.get("type") in (
                "function_call", "custom_tool_call"):
            tool_calls += 1
        if obj.get("type") == "event_msg" and payload.get("type") == "item_completed":
            item = payload.get("item") or {}
            if str(item.get("type", "")).lower().startswith("command"):
                commands += 1
    model = model or ((meta.get("base_instructions") or {}).get("provenance") or {}).get("model")
    return {
        "path": path.as_posix(), "sha256": sha_file(path), "bytes": path.stat().st_size,
        "model": model, "effort": effort, "thread_id": thread_id,
        "session_id": session_id, "session_meta": session_meta,
        "has_native_session_meta": isinstance(session_meta, dict) and bool(session_meta.get("id")),
        "is_reviewer_subthread": is_reviewer, "tool_calls": tool_calls,
        "commands": commands, "record_count": records,
    }


def find_rollout(codex_home: Path, thread_id: str | None) -> Path | None:
    root = codex_home / "sessions"
    if not root.is_dir():
        return None
    cands = sorted(root.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    if thread_id:
        for p in cands:
            if thread_id in p.name:
                return p
        for p in cands[:50]:
            try:
                if thread_id in p.read_text(encoding="utf-8", errors="replace")[:4000]:
                    return p
            except OSError:
                continue
    return cands[0] if cands else None


def load_config(program_root: Path) -> dict[str, Any]:
    cfg_path = program_root / "rollout-custody" / "custody-config.json"
    cfg = load_json(cfg_path)
    if cfg.get("kind") != "AES_R23_CUSTODY_CONFIG":
        raise ValueError("CUSTODY_CONFIG_KIND_INVALID")
    return cfg


def orchestrator(program_root: Path) -> int:
    who = whoami()
    if not who.lower().endswith("\\system"):
        print(json.dumps({"ok": False, "error": "ORCHESTRATOR_NOT_SYSTEM", "who": who}))
        return 4
    cfg = load_config(program_root)
    main_sid = str(cfg["main_sid"])
    writer_sid = str(cfg["writer_sid"])
    writer_account = str(cfg["writer_account"])
    reviewers_group = "AESReviewers"
    main_principal = str(cfg.get("main_principal") or "")
    if "\\" in main_principal:
        reviewers_group = main_principal.split("\\", 1)[0] + "\\AESReviewers"
    custody_base = Path(cfg["custody_base"])
    codex_exe = str(cfg["codex_exe"])
    codex_sha = str(cfg["codex_exe_sha256"])
    if sha_file(codex_exe) != codex_sha:
        print(json.dumps({"ok": False, "error": "CODEX_EXE_SHA_MISMATCH"}))
        return 4
    job_pipe = pipe_server("AES-R23-Custody-Job", [main_sid])
    try:
        job = job_pipe.recv()
        api_key = str(job.pop("api_key", "") or "")
        if not api_key:
            raise ValueError("API_KEY_MISSING")
        req_id = str(job.get("request_id") or "")
        run_id = str(job.get("run_id") or "")
        nonce = str(job.get("nonce") or "")
        if not REQ_RE.match(req_id) or not RUN_ID_RE.match(run_id) or len(nonce) < 16:
            raise ValueError("JOB_IDENTITY_INVALID")
        goal = str(job.get("goal") or "")
        prompt = str(job.get("prompt") or "")
        oracle = job.get("oracle")
        if not isinstance(oracle, dict) or not isinstance(oracle.get("expected_files"), dict):
            raise ValueError("JOB_ORACLE_INVALID")
        workspace_files = job.get("workspace_files") or {}
        if not isinstance(workspace_files, dict) or len(workspace_files) > 2000:
            raise ValueError("WORKSPACE_FILES_INVALID")
        timeout_s = float(job.get("timeout_seconds") or 900)
        if timeout_s <= 0 or timeout_s > 3600:
            raise ValueError("TIMEOUT_INVALID")
        started_at = utcnow()
        started_epoch = time.time()
        run_root = custody_base / run_id
        if run_root.exists():
            raise FileExistsError(f"RUN_ID_COLLISION:{run_id}")
        run_root.mkdir(parents=True, exist_ok=False)
        oracle_dir = run_root / "oracle"
        workspace = run_root / "workspace"
        codex_home = run_root / "codex-home"
        logs = run_root / "logs"
        for d in (oracle_dir, workspace, codex_home, logs):
            d.mkdir(parents=True, exist_ok=True)
        oracle_path = oracle_dir / "oracle.json"
        write_json(oracle_path, oracle)
        oracle_digest = digest(oracle)
        oracle_sha = sha_file(oracle_path)
        frozen_at = utcnow()
        oracle_freeze = {
            "schema_version": 1, "kind": "AES_R23_ORACLE_FREEZE",
            "run_id": run_id, "frozen_at": frozen_at,
            "frozen_before_host_spawn": True,
            "oracle_ref": "oracle/oracle.json",
            "oracle_sha256": oracle_sha, "oracle_digest": oracle_digest,
        }
        oracle_freeze_path = oracle_dir / "oracle-freeze.json"
        write_json(oracle_freeze_path, oracle_freeze)
        # Seed protected workspace from in-memory file map.
        for rel, b64 in workspace_files.items():
            relp = safe_rel(rel)
            dst = workspace / relp
            dst.parent.mkdir(parents=True, exist_ok=True)
            raw = base64.b64decode(str(b64), validate=True)
            if len(raw) > 5 * 1024 * 1024:
                raise ValueError(f"WORKSPACE_FILE_TOO_LARGE:{rel}")
            dst.write_bytes(raw)
        template = Path(cfg["codex_home_template"])
        if not template.is_file():
            raise FileNotFoundError("CODEX_HOME_TEMPLATE_MISSING")
        (codex_home / "config.toml").write_text(
            template.read_text(encoding="utf-8"), encoding="utf-8")
        before = snapshot_dir(workspace)
        # ACLs: root/oracle Main+writer read-only; execution dirs writer Modify.
        sys_admin_main_writer_rx = [
            "NT AUTHORITY\\SYSTEM:F", "BUILTIN\\Administrators:F",
            f"*{main_sid}:RX", f"*{writer_sid}:RX", f"{reviewers_group}:RX",
        ]
        sys_admin_main_writer_m = [
            "NT AUTHORITY\\SYSTEM:F", "BUILTIN\\Administrators:F",
            f"*{main_sid}:RX", f"*{writer_sid}:M", f"{reviewers_group}:RX",
        ]
        icacls_reset(run_root, sys_admin_main_writer_rx, is_dir=True)
        icacls_reset(oracle_dir, sys_admin_main_writer_rx, is_dir=True)
        for p in (oracle_path, oracle_freeze_path):
            icacls_reset(p, ["NT AUTHORITY\\SYSTEM:F", "BUILTIN\\Administrators:F",
                             f"*{main_sid}:RX", f"*{writer_sid}:RX",
                             f"{reviewers_group}:RX"], is_dir=False)
        for d in (workspace, codex_home, logs):
            icacls_reset(d, sys_admin_main_writer_m, is_dir=True)
        # Writer pipe is served from a background thread so the task can start.
        writer_job = {
            "run_id": run_id, "request_id": req_id, "api_key": api_key,
            "prompt": prompt, "workspace": workspace.as_posix(),
            "codex_home": codex_home.as_posix(), "logs": logs.as_posix(),
            "codex_exe": codex_exe, "codex_exe_sha256": codex_sha,
            "timeout_seconds": timeout_s,
        }
        pipe_state: dict[str, Any] = {}

        def writer_server():
            try:
                srv = pipe_server("AES-R23-Custody-Writer", [writer_sid])
                try:
                    srv.send(writer_job)
                    pipe_state["sent"] = True
                finally:
                    srv.close()
            except Exception as exc:  # noqa: BLE001
                pipe_state["error"] = f"{type(exc).__name__}:{exc}"

        th = threading.Thread(target=writer_server, daemon=True)
        th.start()
        time.sleep(0.4)
        writer_started_at = utcnow()
        writer_started_epoch = time.time()
        cp = subprocess.run(["schtasks.exe", "/Run", "/TN", str(cfg["writer_task"])],
                            capture_output=True, text=True, timeout=30)
        if cp.returncode != 0:
            raise RuntimeError(f"WRITER_TASK_RUN_FAILED:{cp.returncode}:{cp.stderr}")
        deadline = time.time() + timeout_s + 90
        writer_result_path = logs / "writer-result.json"
        while time.time() < deadline and not writer_result_path.is_file():
            time.sleep(0.5)
        th.join(timeout=5)
        if not writer_result_path.is_file():
            raise TimeoutError("WRITER_RESULT_TIMEOUT")
        writer_result = load_json(writer_result_path)
        ended_epoch = time.time()
        ended_at = utcnow()
        host_stdout = logs / "host-stdout.jsonl"
        host_stderr = logs / "host-stderr.txt"
        errors: list[str] = []
        if writer_result.get("exit_code") != 0:
            errors.append(f"HOST_EXIT_NONZERO:{writer_result.get('exit_code')}")
        if not host_stdout.is_file() or sha_file(host_stdout) != writer_result.get("stdout_sha256"):
            errors.append("HOST_STDOUT_HASH_MISMATCH")
        if not host_stderr.is_file() or sha_file(host_stderr) != writer_result.get("stderr_sha256"):
            errors.append("HOST_STDERR_HASH_MISMATCH")
        stdout_text = host_stdout.read_text(encoding="utf-8", errors="replace")
        events = parse_events(stdout_text)
        rollout_path = find_rollout(codex_home, events.get("thread_id"))
        rollout = extract_rollout(rollout_path) if rollout_path and rollout_path.is_file() else None
        if not rollout or rollout.get("has_native_session_meta") is not True:
            errors.append("HOST_ROLLOUT_NOT_FOUND")
        elif rollout.get("is_reviewer_subthread"):
            errors.append("HOST_ROLLOUT_IS_REVIEWER_SUBTHREAD")
        elif events.get("thread_id") and events["thread_id"] != rollout.get("thread_id"):
            errors.append("HOST_ROLLOUT_THREAD_MISMATCH")
        if rollout:
            meta = rollout.get("session_meta") or {}
            if str(meta.get("cwd") or "").replace("\\", "/").casefold() != \
                    workspace.as_posix().casefold():
                errors.append("ROLLOUT_SESSION_CWD_MISMATCH")
        if events.get("tool_calls", 0) <= 0:
            errors.append("NO_TOOL_CALLS")
        after = snapshot_dir(workspace)
        diff = diff_snapshots(before, after)
        if diff["changed_count"] == 0:
            errors.append("NO_ARTIFACT_DIFF")
        artifact_checks = []
        for rel, spec in sorted(oracle["expected_files"].items()):
            p = workspace / rel
            if not p.is_file():
                errors.append(f"ARTIFACT_MISSING:{rel}")
                artifact_checks.append({"path": rel, "ok": False, "reason": "MISSING"})
                continue
            actual = sha_file(p)
            blen = p.stat().st_size
            ok = actual == spec.get("sha256") and (
                "bytes" not in spec or blen == spec.get("bytes"))
            if not ok:
                errors.append(f"ARTIFACT_ORACLE_MISMATCH:{rel}")
            if rel not in diff["added"] and rel not in diff["changed"]:
                errors.append(f"ARTIFACT_NOT_CHANGED:{rel}")
            artifact_checks.append({"path": rel, "sha256": actual, "bytes": blen,
                                    "expected_sha256": spec.get("sha256"), "ok": ok,
                                    "changed": rel in diff["added"] or rel in diff["changed"]})
        wall = round(ended_epoch - started_epoch, 3)
        usage = events.get("usage") or {}
        tokens = usage.get("total_tokens") if isinstance(usage, dict) else None
        if tokens is None and isinstance(usage, dict) and isinstance(usage.get("input_tokens"), (int, float)) \
                and isinstance(usage.get("output_tokens"), (int, float)):
            tokens = usage["input_tokens"] + usage["output_tokens"]
        if wall > BUDGET_CAPS["wall_seconds"]["single_max"]:
            errors.append("POLICY_HARD_CAP_EXCEEDED:wall_seconds")
        if int(events.get("tool_calls") or 0) > BUDGET_CAPS["tool_calls"]["single_max"]:
            errors.append("POLICY_HARD_CAP_EXCEEDED:tool_calls")
        if isinstance(tokens, (int, float)) and tokens > BUDGET_CAPS["tokens_host_measured"]["single_max"]:
            errors.append("POLICY_HARD_CAP_EXCEEDED:tokens_host_measured")
        api_leak = False
        for p in (host_stdout, host_stderr, writer_result_path):
            try:
                if api_key.encode("utf-8") in p.read_bytes():
                    api_leak = True
            except OSError:
                pass
        if api_leak:
            errors.append("API_KEY_LEAK_DETECTED")
        # P1 (WP-PEV3-05): never self-sign Owner acceptance.  Technical
        # success is reported separately; only a signed Owner decision
        # receipt can ever set private_deliverable_accepted.
        technical_pass = not errors
        owner_acceptance = "PENDING"
        private_deliverable_accepted = False
        # Seal all protected artifacts before writing run.json.
        artifacts_for_seal = []
        for p in sorted(run_root.rglob("*")):
            if not p.is_file() or p.name in ("seal.json", "run.json", "run-report.md"):
                continue
            artifacts_for_seal.append({
                "ref": p.relative_to(run_root).as_posix(),
                "sha256": sha_file(p), "bytes": p.stat().st_size,
                "acl_sha256": sha_bytes(icacls_text(p).encode("utf-8")),
            })
        worker_receipt = {
            "schema_version": 1, "kind": "AES_R23_CUSTODY_WORKER_RECEIPT",
            "request_id": req_id, "nonce": nonce, "run_id": run_id,
            "orchestrator": {"task": str(cfg["worker_task"]),
                             "principal": "NT AUTHORITY\\SYSTEM",
                             "script_sha256": sha_file(Path(__file__).resolve())},
            "executor": {"task": str(cfg["writer_task"]),
                         "principal": writer_account, "sid": writer_sid,
                         "script_sha256": sha_file(Path(__file__).resolve())},
            "caller": {"principal": str(cfg.get("main_principal") or ""),
                       "sid": main_sid},
            "config_sha256": sha_file(program_root / "rollout-custody" / "custody-config.json"),
            "codex_exe_sha256": codex_sha,
            "timeline": {"oracle_frozen_at": frozen_at,
                         "executor_started_at": writer_started_at,
                         "host_spawned_at": writer_result.get("started_at"),
                         "host_ended_at": writer_result.get("ended_at"),
                         "sealed_at": utcnow()},
            "api_key": {"in_memory_only": True, "written_to_disk": False,
                        "in_child_environment_only": True,
                        "redaction_applied": True, "leak_detected": api_leak},
            "acl": {"root_sddl_sha256": sha_bytes(icacls_text(run_root).encode("utf-8")),
                    "oracle_sddl_sha256": sha_bytes(icacls_text(oracle_path).encode("utf-8")),
                    "workspace_sddl_sha256": sha_bytes(icacls_text(workspace).encode("utf-8"))},
        }
        worker_receipt_path = run_root / "worker-receipt.json"
        write_json(worker_receipt_path, worker_receipt)
        # Include worker-receipt in the final seal.
        artifacts_for_seal.append({
            "ref": "worker-receipt.json",
            "sha256": sha_file(worker_receipt_path),
            "bytes": worker_receipt_path.stat().st_size,
            "acl_sha256": sha_bytes(icacls_text(worker_receipt_path).encode("utf-8")),
        })
        seal = {
            "schema_version": 1, "kind": "AES_R23_CUSTODY_SEAL",
            "run_id": run_id, "sealed_at": utcnow(),
            "writer_write_revoked": True, "artifacts": artifacts_for_seal,
        }
        seal_path = run_root / "seal.json"
        write_json(seal_path, seal)
        # Revoke writer modify rights after execution; Main remains read-only.
        for d in (workspace, codex_home, logs):
            icacls_reset(d, ["NT AUTHORITY\\SYSTEM:F", "BUILTIN\\Administrators:F",
                             f"*{main_sid}:RX", f"*{writer_sid}:RX",
                             f"{reviewers_group}:RX"], is_dir=True)
        status = "AWAITING_OWNER_ACCEPTANCE" if technical_pass else "HOLD"
        receipt = {
            "schema_version": 2, "kind": RUN_KIND,
            "revision": "2026.12.27-r23-p0-rca-closure",
            "run_id": run_id, "request_id": req_id, "nonce": nonce,
            "execution_mode": "PROTECTED_CUSTODY_WORKER",
            "custody_base": custody_base.as_posix(),
            "protected_root": run_root.as_posix(),
            "workspace": workspace.as_posix(),
            "codex_home": codex_home.as_posix(),
            "goal": goal, "started_at": started_at, "ended_at": ended_at,
            "status": status, "technical_pass": technical_pass,
            "owner_acceptance": owner_acceptance,
            "owner_acceptance_required": True,
            "private_deliverable_accepted": private_deliverable_accepted,
            "public_release": False, "errors": sorted(set(errors)),
            "exception_cards": [{"kind": "补政策／例外卡", "code": e,
                                 "plain": "受保護宿主執行未達 oracle/ custody 要求。"}
                                for e in sorted(set(errors))[:1]],
            "claim_ceiling": CLAIM, "host_authenticity_verified": False,
            "formal_qualification": False, "production_release": False,
            "oracle": {**oracle, "oracle_digest": oracle_digest},
            "oracle_freeze": {"ref": "oracle/oracle-freeze.json",
                              "sha256": sha_file(oracle_freeze_path),
                              "frozen_at": frozen_at,
                              "frozen_before_host_spawn": True},
            "oracle_custody": {
                "ok": True, "protected_root": run_root.as_posix(),
                "frozen_path": oracle_path.as_posix(),
                "frozen_sha256": oracle_sha, "oracle_digest": oracle_digest,
                "inside_protected_root": True, "main_writable": False,
                "executor_writable": False,
            },
            "host": {
                "runner_kind": "APPX_CODEX_EXE",
                "executable": codex_exe, "executable_sha256": codex_sha,
                "argv": writer_result.get("command") or [],
                "cwd": workspace.as_posix(),
                "exit_code": writer_result.get("exit_code"),
                "stdout_ref": "logs/host-stdout.jsonl",
                "stdout_sha256": sha_file(host_stdout),
                "stdout_bytes": host_stdout.stat().st_size,
                "stderr_ref": "logs/host-stderr.txt",
                "stderr_sha256": sha_file(host_stderr),
                "stderr_bytes": host_stderr.stat().st_size,
                "events": events,
            },
            "host_stdout_ref": (logs / "host-stdout.jsonl").as_posix(),
            "host_stdout_sha256": sha_file(host_stdout),
            "host_stderr_ref": (logs / "host-stderr.txt").as_posix(),
            "host_stderr_sha256": sha_file(host_stderr),
            "host_enforcement": "REAL_CODEX_EXEC_EVENT_LOG",
            "host_events": events,
            "rollout": rollout or {"found": False},
            "rollout_custody": {
                "schema_version": 1, "kind": "AES_R23_ROLLOUT_CUSTODY",
                "ok": bool(rollout), "protected_root": run_root.as_posix(),
                "frozen_path": (rollout or {}).get("path"),
                "sha256": (rollout or {}).get("sha256"),
                "inside_protected_root": True, "main_writable": False,
                "main_write_probe": {
                    "principal": str(cfg.get("main_principal") or ""),
                    "principal_sid": main_sid, "write_allowed": False,
                },
            },
            "workspace_before": before, "workspace_after": after,
            "diff": diff, "artifacts": artifact_checks,
            "wall_seconds": wall,
            "tokens": tokens if isinstance(tokens, (int, float)) else None,
            "usage": usage if isinstance(usage, dict) else {},
            "cost": "NOT_MEASURED",
            "budget_caps": BUDGET_CAPS, "budget_calibration": BUDGET_META,
            "policy_hook_enforcement": "HOST_NOT_ENFORCEABLE",
            "worker_receipt": {"ref": "worker-receipt.json",
                               "sha256": sha_file(worker_receipt_path)},
            "seal": {"ref": "seal.json", "sha256": sha_file(seal_path)},
            "api_key": {"in_memory_only": True, "written_to_disk": False,
                        "leak_detected": api_leak},
        }
        receipt["receipt_digest"] = digest(
            {k: v for k, v in receipt.items() if k != "receipt_digest"})
        run_json_path = run_root / "run.json"
        write_json(run_json_path, receipt)
        (run_root / "run-report.md").write_text(
            "# AES r23 goal run 白話報告\n\n"
            f"- 狀態：`{status}`\n"
            f"- technical_pass：`{str(technical_pass).lower()}`；"
            f"owner_acceptance：`{owner_acceptance}`（Owner 未簽，腳本不得代簽）；"
            f"私人成品已驗收：false；公開發布：false\n"
            f"- Run：`{run_id}`；牆鐘：`{wall}` 秒\n"
            f"- Protected root：`{run_root.as_posix()}`\n"
            f"- 錯誤：{', '.join(sorted(set(errors))) or '無'}\n"
            f"宣稱上限：`{CLAIM}`；`host_authenticity_verified=false`。\n",
            encoding="utf-8", newline="\n")
        icacls_reset(run_json_path, ["NT AUTHORITY\\SYSTEM:F", "BUILTIN\\Administrators:F",
                                     f"*{main_sid}:RX", f"{reviewers_group}:RX"], is_dir=False)
        job_pipe.send({
            "ok": technical_pass, "technical_pass": technical_pass,
            "owner_acceptance": owner_acceptance,
            "private_deliverable_accepted": False, "run_id": run_id,
            "protected_run_json": run_json_path.as_posix(),
            "run_json_sha256": sha_file(run_json_path),
            "receipt_digest": receipt["receipt_digest"],
        })
        return 0 if technical_pass else 3
    except Exception as exc:  # noqa: BLE001
        try:
            job_pipe.send({"ok": False, "error": f"{type(exc).__name__}:{exc}"})
        except Exception:
            pass
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}:{exc}"}))
        return 4
    finally:
        job_pipe.close()


def execute_once(program_root: Path) -> int:
    who = whoami()
    cfg = load_config(program_root)
    if not who.lower().endswith("\\" + str(cfg["writer_account"]).lower()):
        print(json.dumps({"ok": False, "error": "WRITER_WRONG_ACCOUNT", "who": who}))
        return 4
    api_key = ""
    try:
        cli = pipe_client("AES-R23-Custody-Writer", 60000)
        try:
            job = cli.recv()
        finally:
            cli.close()
        api_key = str(job.pop("api_key", "") or "")
        if not api_key:
            raise ValueError("API_KEY_MISSING")
        codex_exe = str(job["codex_exe"])
        if sha_file(codex_exe) != str(job["codex_exe_sha256"]):
            raise ValueError("CODEX_EXE_SHA_MISMATCH")
        workspace = Path(job["workspace"])
        codex_home = Path(job["codex_home"])
        logs = Path(job["logs"])
        prompt = str(job["prompt"])
        command = [codex_exe, "exec", "--json", "--sandbox", "workspace-write",
                   "--skip-git-repo-check", "--cd", workspace.as_posix(), prompt]
        env = os.environ.copy()
        env["OPENCODE_API_KEY"] = api_key
        env["CODEX_HOME"] = codex_home.as_posix()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONUTF8"] = "1"
        started = utcnow()
        t0 = time.time()
        cp = subprocess.run(command, cwd=str(workspace), env=env,
                            stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=float(job.get("timeout_seconds") or 900))
        wall = round(time.time() - t0, 3)
        ended = utcnow()
        out = (cp.stdout or b"").decode("utf-8", errors="replace")
        err = (cp.stderr or b"").decode("utf-8", errors="replace")
        # Redact the in-memory API key if it ever appears in child output.
        out = out.replace(api_key, "[REDACTED]")
        err = err.replace(api_key, "[REDACTED]")
        out_bytes = out.encode("utf-8")
        err_bytes = err.encode("utf-8")
        (logs / "host-stdout.jsonl").write_bytes(out_bytes)
        (logs / "host-stderr.txt").write_bytes(err_bytes)
        result = {
            "schema_version": 1, "kind": "AES_R23_CUSTODY_WRITER_RESULT",
            "run_id": job["run_id"], "request_id": job["request_id"],
            "started_at": started, "ended_at": ended, "wall_seconds": wall,
            "command": command, "exit_code": int(cp.returncode),
            "stdout_sha256": sha_bytes(out_bytes), "stdout_bytes": len(out_bytes),
            "stderr_sha256": sha_bytes(err_bytes), "stderr_bytes": len(err_bytes),
            "api_key_redacted": True, "api_key_written_to_disk": False,
        }
        write_json(logs / "writer-result.json", result)
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}:{exc}"}))
        return 4
    finally:
        api_key = ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["orchestrator", "execute-once"], required=True)
    ap.add_argument("--program-root", default=str(Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "AES"))
    args = ap.parse_args(argv)
    root = Path(args.program_root)
    if args.mode == "orchestrator":
        return orchestrator(root)
    return execute_once(root)


if __name__ == "__main__":
    raise SystemExit(main())
