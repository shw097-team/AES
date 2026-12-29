"""PA-ASES FDE Stack canonical bounded RCA and nine-gate contract implementation."""
from __future__ import annotations

from .v1_common import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
RCA_DEPTH_LEVELS = ("R0", "R1", "R2", "R3")
RCA_CLASSES = ("SPEC", "CODE", "TOOL", "INTENT", "DATA", "HOST", "UNKNOWN")
NINE_GATES = (
    "oracle_lock",
    "exact_case_set",
    "subject_digest",
    "raw_exit_zero",
    "no_skip_or_tamper",
    "a1_a2_parser",
    "fresh_review",
    "claim_ceiling",
    "final_gate",
)


def validate_rca(record: dict) -> dict:
    errors: list[str] = []
    if not isinstance(record, dict):
        return {"ok": False, "errors": ["RCA_NOT_OBJECT"]}
    depth = record.get("depth")
    if depth not in RCA_DEPTH_LEVELS:
        errors.append("RCA_DEPTH_INVALID")
    cls = record.get("classification")
    if cls not in RCA_CLASSES:
        errors.append("RCA_CLASS_INVALID")
    if cls == "UNKNOWN" and record.get("reversible") is not True:
        errors.append("RCA_UNKNOWN_REQUIRES_REVERSIBLE_SINGLE_CHANGE")
    if not record.get("evidence_refs"):
        errors.append("RCA_EVIDENCE_REQUIRED")
    if not isinstance(record.get("counterevidence"), list) or not record.get("counterevidence"):
        errors.append("RCA_COUNTEREVIDENCE_REQUIRED")
    if not isinstance(record.get("hypotheses"), list) or not record.get("hypotheses"):
        errors.append("RCA_HYPOTHESES_REQUIRED")
    if record.get("cross_role_violation") is True:
        errors.append("RCA_ROLE_VIOLATION")
    for key in ("evidence_refs", "counterevidence"):
        if len(record.get(key) or []) > 20:
            errors.append(f"RCA_UNBOUNDED:{key}")
    if record.get("rounds_used") is not None and int(record["rounds_used"]) > 3:
        errors.append("RCA_ROUNDS_EXCEEDED")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "classification": cls,
        "depth": depth,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def nine_gate_receipt(gates: dict, *, subject_digest: str | None = None) -> dict:
    # r23 additive path: with a subject digest, every gate must be backed by
    # typed evidence with recomputable digests.  Boolean maps remain readable
    # only for historical r21/r22 callers that omit subject_digest.
    if subject_digest is not None:
        from .chain_gates import validate_nine_gate_evidence
        return validate_nine_gate_evidence(
            gates, subject_digest=subject_digest)
    errors = []
    if not isinstance(gates, dict):
        return {"ok": False, "errors": ["GATES_NOT_OBJECT"]}
    for name in NINE_GATES:
        if gates.get(name) is not True:
            errors.append(f"GATE_NOT_PASSED:{name}")
    for name in gates:
        if name not in NINE_GATES:
            errors.append(f"UNKNOWN_GATE:{name}")
    out = {
        "schema_version": 1,
        "kind": "AES_V1_FDE_NINE_GATE_RECEIPT",
        "ok": not errors,
        "status": "PASS_TESTED" if not errors else "FAIL_CLOSED",
        "gates_checked": len(NINE_GATES),
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = canonical_digest(out)
    return out
