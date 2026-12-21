"""PA-ASES candidate strict execution gate backed by AES CLI (R2-P3)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .util import PaAsesError, canonical_json, native_path, now_iso, read_json, write_json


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


class AesGrantGate:
    def __init__(self, *, aes_root: str | Path, grant_file: str | Path,
                 state_dir: str | Path, timeout_seconds: float = 30.0,
                 approved_state_db: str | Path | None = None):
        self.aes_root = Path(aes_root).resolve()
        self.approved_state_db = (Path(approved_state_db).resolve()
                                  if approved_state_db is not None else None)
        self.grant_file = Path(grant_file).resolve()
        self.state_dir = Path(state_dir)
        self.timeout_seconds = float(timeout_seconds)
        if not (self.aes_root / "src" / "aes").is_dir():
            raise PaAsesError("AES_VERIFY_GRANT_UNAVAILABLE",
                              f"aes_root 不是可執行 AES 根目錄：{self.aes_root}")
        if not self.grant_file.is_file():
            raise PaAsesError("AES_VERIFY_GRANT_UNAVAILABLE",
                              f"grant 檔不存在：{self.grant_file}")
        self.grants = self._load_grants()
        self.first_grant = next(iter(self.grants.values()))
        self._startup_receipt = None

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
        approved_db = self.approved_state_db or (Path(os.environ["AES_APPROVED_STATE_DB"]).resolve()
                                                 if os.environ.get("AES_APPROVED_STATE_DB") else None)
        if approved_db is not None and Path(state_db).resolve() != approved_db:
            raise PaAsesError("AES_VERIFY_GRANT_UNBOUND",
                              "grant aes_state_db 不在 approved state DB 信任根")
        approved_root = (Path(os.environ["AES_APPROVED_ROOT"]).resolve()
                         if os.environ.get("AES_APPROVED_ROOT") else None)
        if approved_root is not None and self.aes_root != approved_root:
            raise PaAsesError("AES_VERIFY_GRANT_UNAVAILABLE",
                              "aes_root 不在 approved AES root 信任根")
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
                "--state", state_db, "--grant", str(temp_path),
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
        allowed = (
            proc.returncode == 0 and data.get("ok") is True
            and data.get("decision") == "ALLOW" and data.get("exit_code") == 0
            and data.get("grant_id") == grant["grant_id"]
            and data.get("task_id") == task_id and data.get("lane_id") == grant["lane_id"]
            and _scope_list(data.get("write_scope")) == scope
            and data.get("lease_id") and data.get("attempt_id")
        )
        if not allowed:
            reasons = data.get("reasons") or []
            raise PaAsesError("AES_VERIFY_GRANT_DENIED",
                              f"AES grant gate DENY phase={phase} reasons={reasons} rc={proc.returncode}")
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
        if self._startup_receipt is not None:
            return self._startup_receipt
        data = self._invoke(self.first_grant, self.first_grant["task_id"], "startup")
        self.state_dir.mkdir(parents=True, exist_ok=True)
        write_json(self.state_dir / "strict.json", {
            "schema_version": 1, "kind": "PAASES_STRICT_ROOT",
            "aes_root": str(self.aes_root), "grant_file": str(self.grant_file),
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
