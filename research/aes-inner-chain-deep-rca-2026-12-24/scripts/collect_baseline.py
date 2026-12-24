"""Capture the read-only current snapshot for the second-round RCA."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
RCA = WS / "research" / "aes-inner-chain-deep-rca-2026-12-24"
OUT = RCA / "evidence" / "snapshot-baseline.json"


def run(argv: list[str], cwd: Path | None = None) -> dict:
    p = subprocess.run(
        argv,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    return {
        "argv": argv,
        "cwd": str(cwd) if cwd else None,
        "returncode": p.returncode,
        "stdout": p.stdout,
        "stderr": p.stderr,
    }


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    repos = {
        "AES": WS / "AES",
        "AES-CKRS": WS / "AES-CKRS",
        "AES-PA-ASES": WS / "AES-PA-ASES",
    }
    out: dict = {
        "schema_version": 1,
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "repos": {},
        "artifacts": {},
        "previous_rca": {
            "folder": "research/aes-ckrs-loop-rca-2026-12-24",
            "remote_readback": json.loads(
                (WS / "research/aes-ckrs-loop-rca-2026-12-24/FINAL-REMOTE-READBACK.json").read_text(
                    encoding="utf-8"
                )
            ),
        },
    }
    ref_sets = {
        "AES": [
            "HEAD",
            "v0.11.0^{commit}",
            "v1.0.0^{commit}",
            "328e0e740a8ac20703828b97663ed23c6776b180",
        ],
        "AES-CKRS": [
            "HEAD",
            "v0.5.0^{commit}",
            "v0.5.1^{commit}",
            "v0.5.2^{commit}",
            "v0.6.0^{commit}",
            "v0.7.0^{commit}",
        ],
        "AES-PA-ASES": [
            "HEAD",
            "pa-ases-blueprint-compiler-v0.3.5^{commit}",
            "pa-ases-fde-stack-v0.1.1^{commit}",
            "pa-ases-blueprint-compiler-v0.4.0^{commit}",
            "pa-ases-fde-stack-v0.2.0^{commit}",
            "pa-ases-blueprint-compiler-v0.5.0^{commit}",
            "pa-ases-fde-stack-v0.4.0^{commit}",
        ],
    }
    for name, repo in repos.items():
        data = {
            "path": str(repo),
            "status": run(["git", "-C", str(repo), "status", "--short", "--branch"]),
            "refs": {},
        }
        for ref in ref_sets[name]:
            data["refs"][ref] = run(["git", "-C", str(repo), "rev-parse", ref])
        out["repos"][name] = data

    artifacts = {
        "aes_release_zip": WS / "AES/release/aes-1.0.0-plugin.zip",
        "ckrs_070_zip": WS / "AES-CKRS/releases/ckrs-0.7.0-skills-plugin.zip",
        "compiler_zip": WS / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler.zip",
        "fde_zip": WS / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack.zip",
    }
    for k, p in artifacts.items():
        out["artifacts"][k] = {
            "path": str(p),
            "exists": p.is_file(),
            "bytes": p.stat().st_size if p.is_file() else None,
            "sha256": sha(p) if p.is_file() else None,
            "mtime_utc": (
                datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat()
                if p.is_file()
                else None
            ),
        }

    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    cache = Path.home() / ".codex/plugins/cache/aes-fullstack-v100"
    ckrs_cache = cache / "ckrs/0.7.0/scripts/ckrs.py"
    aes_cache = cache / "aes/1.0.0/scripts/aes_cli.py"
    out["host_cache"] = {
        "root": str(cache),
        "ckrs_version": (
            subprocess.run(
                [__import__("sys").executable, "-B", str(ckrs_cache), "version"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            ).stdout
            if ckrs_cache.is_file()
            else "MISSING"
        ),
        "aes_version": (
            subprocess.run(
                [__import__("sys").executable, "-B", str(aes_cache), "version"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            ).stdout
            if aes_cache.is_file()
            else "MISSING"
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "captured_at_utc": out["captured_at_utc"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
