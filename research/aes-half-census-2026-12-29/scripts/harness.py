"""Read-only research harness: run a command, persist stdout/stderr + receipt.

Writes ONLY under research/aes-half-census-2026-12-29/. Never modifies the
subject repos. Records subject digest before/after via AES full_scope.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # research/aes-half-census-2026-12-29
WS = ROOT.parents[1]                                # AES_Workspace
AES = WS / "AES"
RECEIPTS = ROOT / "receipts"
PY = r"C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def subject_digest() -> dict:
    sys.path.insert(0, str(AES / "src"))
    from aes import full_scope  # noqa: E402
    digest, count = full_scope._subject_from_root(AES)
    return {"subject_digest": digest, "file_count": count}


def run(name: str, argv: list[str], *, cwd: Path | None = None,
        env_extra: dict | None = None, timeout: int = 600) -> dict:
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    cwd = cwd or WS
    env = dict(os.environ)
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    env.setdefault("PYTHONUTF8", "1")
    if env_extra:
        env.update(env_extra)
    before = subject_digest()
    started = now()
    try:
        cp = subprocess.run(argv, cwd=str(cwd), env=env, capture_output=True,
                            text=True, encoding="utf-8", errors="replace",
                            timeout=timeout)
        out, err, code = cp.stdout, cp.stderr, cp.returncode
        timed_out = False
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        err = (exc.stderr or "") if isinstance(exc.stderr, str) else ""
        code, timed_out = 124, True
    ended = now()
    after = subject_digest()
    out_p = RECEIPTS / f"{name}.stdout.txt"
    err_p = RECEIPTS / f"{name}.stderr.txt"
    out_p.write_text(out, encoding="utf-8", newline="\n")
    err_p.write_text(err, encoding="utf-8", newline="\n")
    rec = {
        "schema_version": 1,
        "kind": "AES_HALF_CENSUS_HARNESS_RECEIPT",
        "name": name,
        "argv": argv,
        "cwd": str(cwd),
        "started_at": started,
        "ended_at": ended,
        "exit_code": code,
        "timed_out": timed_out,
        "stdout_ref": f"receipts/{name}.stdout.txt",
        "stderr_ref": f"receipts/{name}.stderr.txt",
        "stdout_sha256": sha256_bytes(out.encode("utf-8")),
        "stderr_sha256": sha256_bytes(err.encode("utf-8")),
        "stdout_bytes": len(out.encode("utf-8")),
        "stderr_bytes": len(err.encode("utf-8")),
        "subject_before": before,
        "subject_after": after,
        "subject_unchanged": before == after,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    rec["receipt_digest"] = sha256_bytes(
        json.dumps(rec, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    (RECEIPTS / f"{name}.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    return rec


if __name__ == "__main__":
    # usage: harness.py <name> <cwd> -- <argv...>
    name = sys.argv[1]
    cwd = Path(sys.argv[2])
    idx = sys.argv.index("--")
    argv = sys.argv[idx + 1:]
    rec = run(name, argv, cwd=cwd)
    print(json.dumps({"name": name, "exit_code": rec["exit_code"],
                      "stdout_ref": rec["stdout_ref"],
                      "subject_unchanged": rec["subject_unchanged"]}, ensure_ascii=False))
