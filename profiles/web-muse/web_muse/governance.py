"""Adapter to the frozen CKRS v0.2.1 governance CLI.

The web-muse profile never copies or modifies the core brief/evidence logic; it
invokes the existing CKRS CLI and consumes the JSON it emits.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from .util import DEFAULT_CKRS_CLI, REPO_ROOT, WebMuseError


def _run_ckrs(cli_path: Path, args: list[str], timeout: int = 180) -> tuple[dict, dict]:
    cli_path = Path(cli_path)
    if not cli_path.is_file():
        raise WebMuseError("CKRS_CLI_MISSING", f"CKRS CLI not found: {cli_path}", 500)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    try:
        proc = subprocess.run(
            [sys.executable, "-B", str(cli_path), *args],
            cwd=str(REPO_ROOT), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise WebMuseError("CKRS_CLI_TIMEOUT", str(exc), 500) from exc
    raw = {
        "cli": str(cli_path),
        "args": list(args),
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }
    try:
        body = json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001
        raise WebMuseError(
            "CKRS_CLI_BAD_JSON",
            f"exit={proc.returncode}; stdout={proc.stdout[:300]!r}; stderr={proc.stderr[:300]!r}",
            500,
        ) from exc
    if proc.returncode != 0 or not isinstance(body, dict) or body.get("ok") is not True:
        err = body.get("error") if isinstance(body, dict) else None
        raise WebMuseError(
            "CKRS_GOVERNANCE_REFUSED",
            json.dumps({"exit_code": proc.returncode, "error": err}, ensure_ascii=False),
            422,
        )
    return body, raw


def create_brief(cli_path: Path, task_dir: Path, question: str, scope: dict) -> tuple[dict, dict]:
    task_dir = Path(task_dir)
    brief_path = task_dir / "brief.json"
    body, raw = _run_ckrs(cli_path, [
        "brief",
        "--question", question,
        "--scope-json", json.dumps(scope, ensure_ascii=False),
        "--out", str(brief_path),
    ])
    brief = body.get("brief")
    if not isinstance(brief, dict) or brief.get("kind") != "ResearchBrief":
        raise WebMuseError("CKRS_BRIEF_INVALID", "CKRS brief output invalid", 500)
    if not brief_path.is_file():
        raise WebMuseError("CKRS_BRIEF_MISSING", "brief.json was not written", 500)
    return brief, raw


def evidence_verify(cli_path: Path, task_dir: Path, case_path: Path,
                    out_dir: Path) -> tuple[dict, dict]:
    task_dir = Path(task_dir)
    out_dir = Path(out_dir)
    body, raw = _run_ckrs(cli_path, [
        "evidence-verify",
        "--input", str(case_path),
        "--out", str(out_dir),
        "--source-root", str(task_dir),
    ])
    result = body.get("result")
    if not isinstance(result, dict) or result.get("kind") != "EvidenceVerificationResult":
        raise WebMuseError("CKRS_EVIDENCE_INVALID", "CKRS evidence-verify result invalid", 500)
    written = out_dir / "evidence-result.json"
    if not written.is_file():
        raise WebMuseError("CKRS_EVIDENCE_MISSING", "evidence-result.json missing after verify", 500)
    try:
        on_disk = json.loads(written.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise WebMuseError("CKRS_EVIDENCE_UNREADABLE", str(exc), 500) from exc
    if on_disk.get("kind") != "EvidenceVerificationResult":
        raise WebMuseError("CKRS_EVIDENCE_INVALID", "on-disk evidence result invalid", 500)
    return result, raw
