"""Executable evidence receipt contract for v1 PASS claims (REQ-AES-126)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .control_ledger import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
ALLOWED_STATUS = ("PASS_TESTED", "FAIL", "LIMITED", "NOT_RUN")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_evidence_receipt(*, case_id: str, test_node: str, executable: str,
                          raw_path: str | Path, exit_code: int, subject_digest: str,
                          status: str = "PASS_TESTED", failure_history: list | None = None,
                          tool: str = "python -B -m pytest", environment: str = "local-windows-python3.11.9",
                          claim_ceiling: str = CLAIM_CEILING) -> dict:
    errors = []
    if not case_id or not test_node or not executable:
        errors.append("EXECUTABLE_CODE_AND_TEST_NODE_REQUIRED")
    if status not in ALLOWED_STATUS:
        errors.append("STATUS_INVALID")
    if not isinstance(subject_digest, str) or len(subject_digest) != 64:
        errors.append("SUBJECT_DIGEST_REQUIRED")
    raw = Path(raw_path)
    if not raw.is_file():
        errors.append("RAW_OUTPUT_MISSING")
        raw_sha = None
    else:
        raw_sha = _sha(raw)
    if status == "PASS_TESTED" and exit_code != 0:
        errors.append("NONZERO_EXIT_CANNOT_PASS")
    if claim_ceiling != "TEST_ENV_ONLY":
        errors.append("CLAIM_CEILING_INVALID")
    receipt = {
        "schema_version": 1,
        "kind": "AES_V1_EVIDENCE_RECEIPT",
        "ok": not errors,
        "status": status if not errors else "FAIL_CLOSED",
        "case_id": case_id,
        "test_node": test_node,
        "executable": executable,
        "raw_path": str(raw_path),
        "raw_sha256": raw_sha,
        "exit_code": exit_code,
        "subject_digest": subject_digest,
        "tool": tool,
        "environment": environment,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "failure_history": list(failure_history or []),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "errors": errors,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


def reject_structure_only_pass(claim: dict) -> dict:
    """A pytest green / structural pass / file count is never semantic proof."""
    text = json.dumps(claim or {}, ensure_ascii=False).lower()
    forbidden = (
        "pytest green", "pytest_green", "structural_pass_only", "file_count",
        "can_accept_mission=false", "summary_only", "no raw", "raw_missing",
    )
    hits = [x for x in forbidden if x in text]
    if hits:
        return {"ok": False, "code": "SEMANTIC_PROOF_INSUFFICIENT", "hits": hits}
    if not claim.get("raw_path") or not claim.get("raw_sha256") or not claim.get("test_node"):
        return {"ok": False, "code": "EVIDENCE_INCOMPLETE"}
    return {"ok": True, "code": "EVIDENCE_COMPLETE", "claim_ceiling": CLAIM_CEILING}
