"""Subprocess boundary to the profile-local ckrs-muse-bridge."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from .util import DEFAULT_BRIDGE_CLI, WebMuseError


def _run_bridge(bridge_cli: Path, args: list[str], timeout: int = 120) -> tuple[dict, dict]:
    bridge_cli = Path(bridge_cli)
    if not bridge_cli.is_file():
        raise WebMuseError("BRIDGE_CLI_MISSING", f"bridge CLI not found: {bridge_cli}", 500)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    try:
        proc = subprocess.run(
            [sys.executable, "-B", str(bridge_cli), *args],
            env=env, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise WebMuseError("BRIDGE_TIMEOUT", str(exc), 504) from exc
    raw = {
        "bridge": str(bridge_cli),
        "args": list(args),
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }
    try:
        body = json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001
        raise WebMuseError(
            "BRIDGE_BAD_JSON",
            f"exit={proc.returncode}; stdout={proc.stdout[:300]!r}; stderr={proc.stderr[:300]!r}",
            502,
        ) from exc
    return body, raw


def discover(task_dir: Path, query: str, policy_path: Path, retries: int,
             bridge_cli: Path = DEFAULT_BRIDGE_CLI,
             engine: str = "ddg", limit: int = 10) -> tuple[dict, dict]:
    args = [
        "discover", "--query", query, "--config", str(policy_path),
        "--out", str(task_dir), "--retries", str(retries),
        "--limit", str(limit), "--engine", engine,
    ]
    return _run_bridge(bridge_cli, args, timeout=120)


def fetch(task_dir: Path, fetch_id: str, url: str, policy_path: Path,
          approved_hosts: list[str], retries: int,
          bridge_cli: Path = DEFAULT_BRIDGE_CLI,
          source: str = "discovery_candidate") -> tuple[dict, dict, Path]:
    snapshot_dir = Path(task_dir) / "snapshots" / fetch_id
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    if source not in ("discovery_candidate", "operator_seeded", "jit_fetch"):
        source = "discovery_candidate"
    args = [
        "fetch", "--url", url, "--config", str(policy_path),
        "--out", str(snapshot_dir), "--retries", str(retries),
        "--approval-source", source,
    ]
    for host in sorted(set(approved_hosts)):
        args.extend(["--allow-host", host])
    body, raw = _run_bridge(bridge_cli, args, timeout=180)
    return body, raw, snapshot_dir
