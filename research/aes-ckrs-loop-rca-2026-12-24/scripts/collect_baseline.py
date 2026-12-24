"""Collect a credential-free baseline and mount readback for the RCA."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
AES = WS / "AES"
RCA = WS / "research" / "aes-ckrs-loop-rca-2026-12-24"
OUT = RCA / "evidence" / "mount-and-baseline.json"
CACHE = Path.home() / ".codex" / "plugins" / "cache" / "aes-fullstack-v100"
CONFIG = Path.home() / ".codex" / "config.toml"

sys.path.insert(0, str(AES / "src"))
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
os.environ.setdefault("PYTHONUTF8", "1")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(argv: list[str], cwd: Path) -> dict:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(AES / "src")
    proc = subprocess.run(
        argv,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    return {
        "argv": argv,
        "cwd": str(cwd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def main() -> int:
    from aes import binding_v1

    matrix = binding_v1.build_version_matrix(AES, WS)
    live = binding_v1.check_live_bindings(AES, WS, require_release_zip=True)

    installed = []
    for manifest in sorted(CACHE.rglob("plugin.json")):
        if ".codex-plugin" in manifest.parts:
            continue
        obj = json.loads(manifest.read_text(encoding="utf-8"))
        plugin_dir = manifest.parent
        installed.append(
            {
                "name": obj.get("name"),
                "version": obj.get("version"),
                "manifest": str(manifest),
                "manifest_sha256": sha256(manifest),
                "dir": str(plugin_dir),
                "file_count": sum(1 for p in plugin_dir.rglob("*") if p.is_file()),
            }
        )

    cfg_keys = []
    if CONFIG.is_file():
        for line in CONFIG.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip() in {
                "[marketplaces.aes-fullstack-v100]",
                '[plugins."aes@aes-fullstack-v100"]',
                '[plugins."ckrs@aes-fullstack-v100"]',
                '[plugins."pa-ases-blueprint-compiler@aes-fullstack-v100"]',
                '[plugins."pa-ases-fde-stack@aes-fullstack-v100"]',
            }:
                cfg_keys.append(line.strip())

    legacy_cache = {}
    for label, path in {
        "pa-ases-blueprint-compiler": Path.home()
        / ".codex/plugins/cache/created-by-me-remote/pa-ases-blueprint-compiler/0.5.0",
        "pa-ases-fde-stack": Path.home()
        / ".codex/plugins/cache/created-by-me-remote/pa-ases-fde-stack/0.4.0",
        "ckrs": Path.home() / ".codex/plugins/cache/ckrs-local/ckrs/0.7.0",
    }.items():
        legacy_cache[label] = {
            "path": str(path),
            "exists": path.is_dir(),
            "note": "Hard-coded in AES binding_v1.build_version_matrix; not the official v100 install path.",
        }

    data = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "python": platform.python_version(),
        "mount": {
            "marketplace": "aes-fullstack-v100",
            "source_root": str(WS / "codex-local-plugins" / "fullstack-v100"),
            "official_install_root": str(CACHE),
            "installed": installed,
            "config_keys_present": cfg_keys,
            "legacy_hardcoded_cache_paths": legacy_cache,
        },
        "commands": {
            "aes_version": run(
                [sys.executable, "-B", str(AES / "scripts" / "aes_cli.py"), "version"],
                WS,
            ),
            "aes_doctor_v1": run(
                [
                    sys.executable,
                    "-B",
                    str(AES / "scripts" / "aes_cli.py"),
                    "doctor",
                    "--root",
                    str(AES / "plugin-dist" / "aes" / "runtime"),
                    "--ckrs-root",
                    str(WS / "AES-CKRS" / "plugin-dist" / "ckrs"),
                ],
                WS,
            ),
            "aes_loop_status": run(
                [sys.executable, "-B", "-m", "aes", "loop", "status"], AES
            ),
            "ckrs_version": run(
                [
                    sys.executable,
                    "-B",
                    str(WS / "AES-CKRS" / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"),
                    "version",
                ],
                WS,
            ),
        },
        "version_matrix": matrix,
        "live_bindings": live,
        "git_readback": {
            "AES": run(["git", "status", "--short", "--branch"], AES)["stdout"],
            "AES-CKRS": run(["git", "status", "--short", "--branch"], WS / "AES-CKRS")["stdout"],
            "AES-PA-ASES": run(
                ["git", "status", "--short", "--branch"], WS / "AES-PA-ASES"
            )["stdout"],
        },
        "research_tool": {
            "aes_plugin_version_source": str(
                CACHE / "aes" / "1.0.0" / "plugin.json"
            ),
            "ckrs_plugin_version_source": str(
                CACHE / "ckrs" / "0.7.0" / "plugin.json"
            ),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "live_ok": live.get("ok"), "matrix_digest": matrix.get("matrix_digest")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
