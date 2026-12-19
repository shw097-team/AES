"""Adapter to the CKRS v0.5.0 governance CLI (web-muse profile r4).

The profile never copies or modifies the core brief/evidence logic; it
invokes the CKRS CLI and consumes the JSON it emits. CKRS 0.5 changed two
stdout contracts to receipts (BriefReceipt / EvidenceVerifyReceipt): the
full document is written to the --out path and stdout carries a ref plus
SHA-256. This adapter accepts both the 0.5 receipt form and the legacy
embedded form, and verifies the on-disk document against the receipt hash
when one is present.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from .util import DEFAULT_CKRS_CLI, REPO_ROOT, WebMuseError


def _run_ckrs(cli_path: Path, args: list[str], timeout: int = 180,
              allow_refusal: bool = False) -> tuple[dict, dict]:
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
    if not allow_refusal and (
            proc.returncode != 0 or not isinstance(body, dict)
            or body.get("ok") is not True):
        err = body.get("error") if isinstance(body, dict) else None
        raise WebMuseError(
            "CKRS_GOVERNANCE_REFUSED",
            json.dumps({"exit_code": proc.returncode, "error": err}, ensure_ascii=False),
            422,
        )
    return body, raw


def _read_document(path: Path, expected_kind: str, code: str) -> dict:
    if not path.is_file():
        raise WebMuseError(code + "_MISSING", f"{path.name} was not written", 500)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise WebMuseError(code + "_UNREADABLE", str(exc), 500) from exc
    if not isinstance(doc, dict) or doc.get("kind") != expected_kind:
        raise WebMuseError(code + "_INVALID",
                           f"{path.name} kind != {expected_kind}", 500)
    return doc


def _verify_receipt_hash(path: Path, receipt: dict, sha_key: str, code: str) -> None:
    expected = receipt.get(sha_key)
    if not expected:
        return
    if not path.is_file():
        raise WebMuseError(code + "_MISSING", f"{path.name} was not written", 500)
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise WebMuseError(code + "_HASH_MISMATCH",
                           f"{path.name} sha256 {actual} != receipt {expected}", 500)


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
    if isinstance(brief, dict) and brief.get("kind") == "ResearchBrief":
        if not brief_path.is_file():
            raise WebMuseError("CKRS_BRIEF_MISSING", "brief.json was not written", 500)
        return brief, raw
    if body.get("kind") == "BriefReceipt":
        _verify_receipt_hash(brief_path, body, "brief_sha256", "CKRS_BRIEF")
        brief = _read_document(brief_path, "ResearchBrief", "CKRS_BRIEF")
        if body.get("status") and brief.get("status") != body["status"]:
            raise WebMuseError("CKRS_BRIEF_INVALID",
                               "brief status disagrees with BriefReceipt", 500)
        return brief, raw
    raise WebMuseError("CKRS_BRIEF_INVALID", "CKRS brief output invalid", 500)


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
    written = out_dir / "evidence-result.json"
    result = body.get("result")
    if isinstance(result, dict) and result.get("kind") == "EvidenceVerificationResult":
        _read_document(written, "EvidenceVerificationResult", "CKRS_EVIDENCE")
        return result, raw
    if body.get("kind") == "EvidenceVerifyReceipt":
        _verify_receipt_hash(written, body, "result_sha256", "CKRS_EVIDENCE")
        result = _read_document(written, "EvidenceVerificationResult", "CKRS_EVIDENCE")
        if body.get("research_status") and \
                result.get("research_status") != body["research_status"]:
            raise WebMuseError("CKRS_EVIDENCE_INVALID",
                               "research_status disagrees with receipt", 500)
        return result, raw
    raise WebMuseError("CKRS_EVIDENCE_INVALID", "CKRS evidence-verify result invalid", 500)


def report_audit(cli_path: Path, report_path: Path, brief_path: Path | None,
                 dimensions: list[str], out_path: Path,
                 strict: bool = False) -> tuple[dict, dict]:
    """CKRS 0.5 deterministic coverage audit (advisory unless strict).

    Returns (receipt, raw). A non-ok audit is data, not an exception,
    unless strict=True, where it fails closed as REPORT_AUDIT_FAILED.
    Dimensions come from the brief OutcomeContract coverage obligations
    when the caller passes none and a brief file is available.
    """
    args = ["report-audit", "--report", str(report_path),
            "--out", str(out_path)]
    if brief_path is not None and Path(brief_path).is_file():
        args += ["--brief-file", str(brief_path)]
    for dim in dimensions:
        args += ["--dimension", dim]
    if strict:
        args += ["--strict-coverage"]
    body, raw = _run_ckrs(cli_path, args, allow_refusal=True)
    if body.get("kind") != "ReportAuditReceipt":
        raise WebMuseError("REPORT_AUDIT_INVALID",
                           "report-audit output is not a ReportAuditReceipt", 500)
    if strict and body.get("ok") is not True:
        raise WebMuseError(
            "REPORT_AUDIT_FAILED",
            json.dumps({k: body.get(k) for k in
                        ("missing_dimensions", "errors", "warnings")},
                       ensure_ascii=False),
            409,
        )
    return body, raw
