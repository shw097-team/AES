"""AE-P2-01 / Wave 3: chore lane, gate-generated claims, finding reconciliation."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

from ..r21 import governance as gov
from ..r21.common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    resolve_under,
    seal,
    sha256_file,
    verify_seal,
)
from ..r23 import four_gates as r23_four_gates

CHORE_KINDS = frozenset({"zip", "readme", "hygiene", "closeout", "install", "readback"})
CHORE_CLASSIFICATION = "CHORE_LANE_LIGHT"
UPGRADE_REQUIRED = "UPGRADE_TICKET_REQUIRED"

_CLAIM_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])(RELEASED(?:_[A-Z0-9_]+)?|ACCEPT(?:ED)?)(?![A-Za-z0-9_])"
    r"|(?i:\b(?:technical_pass|private_deliverable_accepted)\s*[:=]\s*true\b)"
)
_MARKER_LINE_RE = re.compile(
    r"<!--\s*AES:CLAIM\s+id=([A-Za-z0-9._:-]+)\s+digest=([0-9a-f]{64})\s*-->"
)


def classify_chore(
    kind: str,
    paths: list[str],
    *,
    after_closeout: bool = True,
    request_version_bump: bool = False,
    operation: str | None = None,
) -> dict[str, Any]:
    """Classify post-closeout operational work without a version bump or full seal."""
    kind_l = str(kind or "").strip().lower()
    operation_l = str(operation or kind_l).strip().lower()
    errors: list[str] = []
    norm: list[str] = []
    for raw in paths or []:
        try:
            norm.append(gov.safe_relative(raw, "chore path"))
        except R21Error as exc:
            errors.append(exc.code)
    if not norm:
        errors.append("CHORE_PATHS_REQUIRED")
    if kind_l not in CHORE_KINDS:
        errors.append("CHORE_KIND_INVALID")
    if request_version_bump:
        errors.append("UNPLANNED_VERSION_BUMP")
    if not after_closeout:
        errors.append("CHORE_LANE_ONLY_AFTER_CLOSEOUT")

    def _path_allowed(rel: str) -> bool:
        base = rel.rsplit("/", 1)[-1]
        if kind_l == "zip":
            return rel.endswith(".zip") and rel.startswith(
                ("evidence/", "deliverables/", "tmp/", "construction/"))
        if kind_l == "readme":
            return base.upper().startswith("README") and (
                rel.startswith(("evidence/", "construction/", "tmp/")))
        if kind_l == "hygiene":
            return rel.startswith(("evidence/hygiene", "tmp/hygiene", "archive/", "hygiene/"))
        if kind_l == "closeout":
            return rel.startswith(("evidence/closeout", "construction/"))
        if kind_l in ("install", "readback"):
            return rel.startswith(("evidence/", "install/", "construction/"))
        return False

    if norm and not all(_path_allowed(p) for p in norm):
        errors.append(UPGRADE_REQUIRED)
    # Never allow a chore receipt to silently downgrade a touch-surface S/M
    # protected tree; shipped release/README/CLOSEOUT paths require a real
    # upgrade ticket or sealed policy exception.
    protected_hits = []
    for rel in norm:
        top = rel.split("/", 1)[0]
        if top in ("src", "core", "AMBP", "release", "plugin-dist", "tests",
                   "v1", "bootstrap", "scripts") or rel in (
                       "README.md", "AGENTS.md", "CLOSEOUT.md", "HANDOFF.md",
                       "pyproject.toml", "DELIVERY-MANIFEST.json"):
            protected_hits.append(rel)
    if protected_hits:
        errors.append("PROTECTED_SURFACE_CHORE_REFUSED")
        errors.append(UPGRADE_REQUIRED)
    allowed = not errors
    receipt = {
        "schema_version": 1,
        "kind": "AES_P2_CHORE_LANE_RECEIPT",
        "ok": allowed,
        "allowed": allowed,
        "chore_kind": kind_l,
        "operation": operation_l,
        "classification": CHORE_CLASSIFICATION if allowed else UPGRADE_REQUIRED,
        "paths": norm,
        "version_bump": False,
        "full_seal": False,
        "full_seal_triggered": False,
        "needs_upgrade_ticket": (UPGRADE_REQUIRED in errors),
        "protected_surface_hits": protected_hits,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal(receipt, digest_key="receipt_digest")


def verify_chore_receipt(receipt: dict[str, Any]) -> str:
    verify_seal(receipt, digest_key="receipt_digest", code="CHORE_RECEIPT_TAMPERED")
    if receipt.get("kind") != "AES_P2_CHORE_LANE_RECEIPT":
        raise R21Error("CHORE_RECEIPT_INVALID", "wrong kind")
    if receipt.get("version_bump") is not False or receipt.get("full_seal") is not False:
        raise R21Error("CHORE_RECEIPT_INVALID", "chore must not bump version or trigger full seal")
    return receipt["receipt_digest"]


def emit_gate_claim_marker(
    acceptance: dict[str, Any],
    *,
    claim_id: str,
    subject_digest: str,
    scope_digest: str,
    oracle_digest: str,
    plan_digest: str,
    claim_ceiling: str | None = None,
) -> dict[str, Any]:
    """Claims may only be generated from a recomputed Gate-V bound acceptance."""
    if not isinstance(acceptance, dict) or acceptance.get("kind") != "AES_GATE_V_BOUND_ACCEPTANCE":
        raise R21Error("GATE_V_BOUND_ACCEPTANCE_REQUIRED",
                       "caller-created acceptance dicts are not accepted")
    verify_seal(acceptance, digest_key="acceptance_digest", code="GATE_V_BOUND_ACCEPTANCE_TAMPERED")
    if acceptance.get("verdict") != "PASS":
        raise R21Error("ACCEPTANCE_NOT_PASSED", "bound acceptance is not PASS")
    if acceptance.get("subject_digest") != subject_digest:
        raise R21Error("SUBJECT_MISMATCH", "acceptance subject differs from claim subject")
    if acceptance.get("scope_digest") != scope_digest:
        raise R21Error("SCOPE_MISMATCH", "acceptance scope differs from claim scope")
    if acceptance.get("oracle_digest") != oracle_digest:
        raise R21Error("ORACLE_MISMATCH", "acceptance oracle differs from claim oracle")
    if acceptance.get("plan_digest") != plan_digest:
        raise R21Error("PLAN_MISMATCH", "acceptance plan differs from claim plan")
    pseudo_receipt = {
        "subject_digest": subject_digest,
        "scope_digest": scope_digest,
        "oracle_digest": oracle_digest,
        "plan_digest": plan_digest,
        "claim_ceiling": claim_ceiling or CLAIM_CEILING,
        "gate_acceptance_digest": acceptance.get("acceptance_digest"),
        "gate_receipt_digest": acceptance.get("gate_receipt_digest"),
    }
    acc_check = verify_gate_acceptance_document(
        acceptance, receipt=pseudo_receipt, subject_digest=subject_digest)
    if not acc_check.get("ok"):
        raise R21Error("GATE_V_RECOMPUTE_FAILED",
                       ";".join(acc_check.get("errors") or ["GATE_V_ACCEPTANCE_INVALID"]))
    gate_receipt = acceptance.get("gate_v_receipt") or {}
    if not isinstance(gate_receipt, dict) or gate_receipt.get("kind") != "AES_PEV3_GATE_V_RECEIPT" \
            or gate_receipt.get("gate") != "V" or gate_receipt.get("ok") is not True \
            or gate_receipt.get("verdict") != "PASS_TEST_ENV_ONLY":
        raise R21Error("GATE_V_RECEIPT_INVALID", "bound Gate V receipt is not a passing V receipt")
    if gate_receipt.get("receipt_digest") != canonical_digest(
            {k: v for k, v in gate_receipt.items() if k != "receipt_digest"}):
        raise R21Error("GATE_V_RECEIPT_TAMPERED", "gate V receipt digest mismatch")
    if acceptance.get("gate_receipt_digest") != gate_receipt.get("receipt_digest"):
        raise R21Error("GATE_V_RECEIPT_BINDING_MISMATCH", "acceptance does not bind gate receipt")
    bound_acceptance = {
        "verdict": "PASS",
        "subject_digest": subject_digest,
        "receipt_digest": gate_receipt["receipt_digest"],
        "acceptance_digest": acceptance["acceptance_digest"],
        "claim_ceiling": claim_ceiling or CLAIM_CEILING,
    }
    receipt = gov.emit_claim_receipt(
        bound_acceptance, claim_id=claim_id, subject_digest=subject_digest,
        scope_digest=scope_digest, oracle_digest=oracle_digest,
        plan_digest=plan_digest, claim_ceiling=claim_ceiling)
    receipt["gate_acceptance_digest"] = acceptance["acceptance_digest"]
    receipt = seal({k: v for k, v in receipt.items() if k != "digest"}, digest_key="digest")
    return {"receipt": receipt, "marker": gov.render_claim_marker(receipt)}


def bind_gate_v_receipt(
    gate_v_receipt: dict[str, Any],
    v_doc: dict[str, Any],
    *,
    authors: list[str],
    binding: dict[str, Any],
    subject_digest: str,
    scope_digest: str,
    oracle_digest: str | None = None,
    plan_digest: str | None = None,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Bind a claim acceptance by recomputing the Gate V predicate from raw doc."""
    rootp = Path(root).resolve() if root else Path(__file__).resolve().parents[3]
    pinned = r23_four_gates.load_gate_bindings(
        rootp / "AMBP/governance/GATE-POLICY-BINDINGS.json")
    expected_binding = pinned["gates"]["V"]
    if binding != expected_binding:
        raise R21Error("GATE_V_POLICY_BINDING_MISMATCH",
                       "binding differs from pinned gate policy binding")
    recomputed = r23_four_gates.gate_v_acceptance(
        v_doc, authors=authors, binding=expected_binding)
    if recomputed.get("ok") is not True or recomputed.get("verdict") != "PASS_TEST_ENV_ONLY":
        raise R21Error("GATE_V_RECOMPUTE_NOT_PASS", ",".join(recomputed.get("errors") or []))
    if not isinstance(gate_v_receipt, dict) \
            or gate_v_receipt.get("receipt_digest") != recomputed.get("receipt_digest"):
        raise R21Error("GATE_V_RECEIPT_NOT_RECOMPUTED",
                       "supplied Gate V receipt does not match recomputation")
    if v_doc.get("subject_digest") != subject_digest:
        raise R21Error("GATE_V_SUBJECT_MISMATCH", "v_doc subject differs from claim subject")
    if oracle_digest is not None and (not isinstance(oracle_digest, str) or len(oracle_digest) != 64):
        raise R21Error("ORACLE_DIGEST_INVALID", "oracle digest must be 64 hex chars")
    if plan_digest is not None and (not isinstance(plan_digest, str) or len(plan_digest) != 64):
        raise R21Error("PLAN_DIGEST_INVALID", "plan digest must be 64 hex chars")
    acc = {
        "schema_version": 1,
        "kind": "AES_GATE_V_BOUND_ACCEPTANCE",
        "verdict": "PASS",
        "subject_digest": subject_digest,
        "scope_digest": scope_digest,
        "oracle_digest": oracle_digest,
        "plan_digest": plan_digest,
        "receipt_digest": recomputed["receipt_digest"],
        "gate_receipt_digest": recomputed["receipt_digest"],
        "gate_v_receipt": recomputed,
        "authors": sorted({str(a) for a in authors}),
        "v_doc": copy.deepcopy(v_doc),
        "gate_binding_digest": canonical_digest(expected_binding),
        "v_doc_sha256": canonical_digest(v_doc),
        "recomputed_by": "AES_P2_WAVE3_BIND_GATE_V_RECEIPT",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    acc = seal(acc, digest_key="acceptance_digest")
    return acc


def store_gate_acceptance(acceptance: dict[str, Any], *, root: str | Path) -> Path:
    """Pin a sealed Gate-V acceptance under the local evidence store."""
    if not isinstance(acceptance, dict) or acceptance.get("kind") != "AES_GATE_V_BOUND_ACCEPTANCE":
        raise R21Error("GATE_V_BOUND_ACCEPTANCE_REQUIRED", "acceptance document required")
    dg = acceptance.get("acceptance_digest")
    body = {k: v for k, v in acceptance.items() if k != "acceptance_digest"}
    if not isinstance(dg, str) or dg != canonical_digest(body):
        raise R21Error("GATE_V_BOUND_ACCEPTANCE_TAMPERED", "acceptance seal mismatch")
    rootp = Path(root).resolve()
    store = rootp / "evidence/p2/gate-acceptances"
    store.mkdir(parents=True, exist_ok=True)
    target = store / (dg + ".json")
    target.write_text(
        json.dumps(acceptance, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    return target


def _acceptance_docs(acceptances: Any, root: str | Path | None) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    if isinstance(acceptances, dict):
        for value in acceptances.values():
            if isinstance(value, dict):
                docs.append(value)
    elif isinstance(acceptances, (list, tuple)):
        docs.extend(x for x in acceptances if isinstance(x, dict))
    elif isinstance(acceptances, (str, Path)):
        p = Path(acceptances)
        if p.is_dir():
            for f in sorted(p.glob("*.json")):
                try:
                    d = json.loads(f.read_text(encoding="utf-8-sig"))
                except Exception:  # noqa: BLE001
                    continue
                if isinstance(d, dict):
                    docs.append(d)
        elif p.is_file():
            try:
                d = json.loads(p.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                d = None
            if isinstance(d, dict):
                docs.append(d)
    if root is not None:
        rootp = Path(root).resolve()
        for store in (rootp / "evidence/p2/gate-acceptances",
                      rootp / "AES/evidence/p2/gate-acceptances"):
            if not store.is_dir():
                continue
            for f in sorted(store.glob("*.json")):
                try:
                    d = json.loads(f.read_text(encoding="utf-8-sig"))
                except Exception:  # noqa: BLE001
                    continue
                if isinstance(d, dict):
                    docs.append(d)
    return docs


def verify_gate_acceptance_document(
    acceptance: Any,
    *,
    receipt: dict[str, Any],
    subject_digest: str | None = None,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Recompute a Gate-V bound acceptance from its raw v_doc and pin."""
    errors: list[str] = []
    if not isinstance(acceptance, dict) or acceptance.get("kind") != "AES_GATE_V_BOUND_ACCEPTANCE":
        return {"ok": False, "errors": ["ACCEPTANCE_KIND_INVALID"]}
    body = {k: v for k, v in acceptance.items() if k != "acceptance_digest"}
    actual_digest = canonical_digest(body)
    if acceptance.get("acceptance_digest") != actual_digest:
        errors.append("ACCEPTANCE_SEAL_MISMATCH")
    if acceptance.get("verdict") != "PASS":
        errors.append("ACCEPTANCE_NOT_PASS")
    expected_subject = subject_digest or receipt.get("subject_digest")
    if not isinstance(expected_subject, str) or len(expected_subject) != 64:
        errors.append("SUBJECT_DIGEST_MISSING")
    if receipt.get("subject_digest") != expected_subject:
        errors.append("SUBJECT_MISMATCH")
    if acceptance.get("subject_digest") != expected_subject:
        errors.append("ACCEPTANCE_SUBJECT_MISMATCH")
    if acceptance.get("scope_digest") != receipt.get("scope_digest"):
        errors.append("ACCEPTANCE_SCOPE_MISMATCH")
    if acceptance.get("oracle_digest") != receipt.get("oracle_digest"):
        errors.append("ACCEPTANCE_ORACLE_MISMATCH")
    if acceptance.get("plan_digest") != receipt.get("plan_digest"):
        errors.append("ACCEPTANCE_PLAN_MISMATCH")
    if acceptance.get("claim_ceiling") != CLAIM_CEILING or receipt.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("ACCEPTANCE_CEILING_INVALID")
    if acceptance.get("acceptance_digest") != receipt.get("gate_acceptance_digest"):
        errors.append("ACCEPTANCE_DIGEST_UNBOUND")
    if receipt.get("gate_receipt_digest") != acceptance.get("gate_receipt_digest"):
        errors.append("GATE_RECEIPT_BINDING_MISMATCH")
    expected_binding = None
    try:
        pinned = r23_four_gates.load_gate_bindings(
            Path(__file__).resolve().parents[3] / "AMBP/governance/GATE-POLICY-BINDINGS.json")
        expected_binding = pinned["gates"]["V"]
    except Exception:  # noqa: BLE001
        errors.append("GATE_POLICY_BINDING_UNREADABLE")
    if expected_binding is not None and \
            acceptance.get("gate_binding_digest") != canonical_digest(expected_binding):
        errors.append("GATE_POLICY_BINDING_MISMATCH")
    v_doc = acceptance.get("v_doc")
    authors = acceptance.get("authors")
    gate_receipt = acceptance.get("gate_v_receipt")
    if not isinstance(v_doc, dict):
        errors.append("ACCEPTANCE_V_DOC_MISSING")
    if not isinstance(authors, list) or not authors:
        errors.append("ACCEPTANCE_AUTHORS_MISSING")
    if acceptance.get("v_doc_sha256") != canonical_digest(v_doc if isinstance(v_doc, dict) else {}):
        errors.append("ACCEPTANCE_V_DOC_SHA_MISMATCH")
    if isinstance(v_doc, dict) and v_doc.get("subject_digest") != expected_subject:
        errors.append("V_DOC_SUBJECT_MISMATCH")
    if not isinstance(gate_receipt, dict) or \
            gate_receipt.get("kind") != "AES_PEV3_GATE_V_RECEIPT" or \
            gate_receipt.get("gate") != "V":
        errors.append("GATE_V_RECEIPT_INVALID")
    if expected_binding is not None and not errors:
        recomputed = r23_four_gates.gate_v_acceptance(
            v_doc, authors=authors, binding=expected_binding)
        if recomputed.get("ok") is not True or recomputed.get("verdict") != "PASS_TEST_ENV_ONLY":
            errors.append("GATE_V_RECOMPUTE_NOT_PASS")
            for e in recomputed.get("errors") or []:
                errors.append("GATE_V_RECOMPUTE:" + str(e))
        rd = recomputed.get("receipt_digest")
        if not isinstance(rd, str) or rd != acceptance.get("receipt_digest") \
                or rd != acceptance.get("gate_receipt_digest") \
                or not isinstance(gate_receipt, dict) or rd != gate_receipt.get("receipt_digest") \
                or gate_receipt.get("receipt_digest") != canonical_digest(
                    {k: v for k, v in gate_receipt.items() if k != "receipt_digest"}):
            errors.append("GATE_V_RECEIPT_NOT_RECOMPUTED")
    elif expected_binding is not None and not isinstance(gate_receipt, dict):
        errors.append("GATE_V_RECEIPT_NOT_RECOMPUTED")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "acceptance_digest": actual_digest}


def verify_claim_document_strict(
    text: str,
    receipts: dict[str, dict] | list[dict],
    *,
    subject_digest: str | None = None,
    acceptances: Any = None,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Strict claim-vs-document check used by the P2 Wave-3 gate.

    Handwritten uppercase ``RELEASED``/``ACCEPT`` tokens are "unclaimed" (not
    gate-issued) and fail this gate.  Only a valid gate marker on the same line
    (or within the immediately preceding marker line) may back such a claim.
    """
    base = gov.verify_claim_document(text, receipts, subject_digest=subject_digest)
    base_ok = bool(base.get("ok"))
    acceptance_docs = _acceptance_docs(acceptances, root)
    acceptance_by_digest: dict[str, list[dict[str, Any]]] = {}
    for acc in acceptance_docs:
        dg = acc.get("acceptance_digest")
        if isinstance(dg, str) and len(dg) == 64:
            acceptance_by_digest.setdefault(dg, []).append(acc)
    receipt_map = {}
    if isinstance(receipts, list):
        receipt_map = {r.get("claim_id"): r for r in receipts if isinstance(r, dict)}
    elif isinstance(receipts, dict):
        receipt_map = receipts
    lines = text.splitlines()
    valid_marker_by_line: dict[int, str] = {}
    unbound_marker_count = 0
    gate_invalid_marker_count = 0
    acceptance_checks: list[dict[str, Any]] = []
    for idx, line in enumerate(lines):
        for m in _MARKER_LINE_RE.finditer(line):
            cid, dg = m.group(1), m.group(2)
            rec = receipt_map.get(cid)
            if not isinstance(rec, dict):
                continue
            try:
                actual = gov.verify_claim_receipt(rec, expected_subject_digest=subject_digest)
            except R21Error:
                continue
            gate_dg = rec.get("gate_acceptance_digest")
            if not isinstance(gate_dg, str) or len(gate_dg) != 64:
                unbound_marker_count += 1
                acceptance_checks.append({"claim_id": cid, "gate_acceptance_digest": gate_dg,
                                          "ok": False, "errors": ["GATE_ACCEPTANCE_DIGEST_MISSING"]})
                continue
            candidates = acceptance_by_digest.get(gate_dg) or []
            if not candidates:
                unbound_marker_count += 1
                acceptance_checks.append({"claim_id": cid, "gate_acceptance_digest": gate_dg,
                                          "ok": False, "errors": ["GATE_ACCEPTANCE_NOT_PINNED"]})
                continue
            matched = False
            candidate_errors: list[str] = []
            for cand in candidates:
                check = verify_gate_acceptance_document(
                    cand, receipt=rec, subject_digest=subject_digest, root=root)
                if check.get("ok"):
                    matched = True
                    candidate_errors = []
                    break
                candidate_errors = check.get("errors") or ["ACCEPTANCE_INVALID"]
            if not matched:
                gate_invalid_marker_count += 1
                acceptance_checks.append({"claim_id": cid, "gate_acceptance_digest": gate_dg,
                                          "ok": False, "errors": candidate_errors})
                continue
            if actual == dg:
                valid_marker_by_line[idx] = cid
                acceptance_checks.append({"claim_id": cid, "gate_acceptance_digest": gate_dg,
                                          "ok": True, "errors": []})
    token_lines: list[int] = []
    unbacked_tokens: list[dict[str, Any]] = []
    for idx, line in enumerate(lines):
        for m in _CLAIM_TOKEN_RE.finditer(line):
            token_lines.append(idx)
            covered = idx in valid_marker_by_line or (idx - 1) in valid_marker_by_line
            if not covered:
                unbacked_tokens.append({"line": idx + 1, "token": m.group(0)})
    ok = bool(base_ok and not unbacked_tokens and not unbound_marker_count
              and not gate_invalid_marker_count)
    reason_code = None
    if unbound_marker_count or gate_invalid_marker_count:
        reason_code = "CLAIM_NOT_GATE_GENERATED"
    elif unbacked_tokens:
        reason_code = "UNCLAIMED_HANDWRITTEN_CLAIM"
    elif not base_ok:
        reason_code = base.get("reason_code")
    out = {
        "schema_version": 1,
        "kind": "AES_P2_STRICT_CLAIM_GATE_RECEIPT",
        "ok": ok,
        "claimed": bool(ok and (valid_marker_by_line or token_lines)),
        "claim_tokens_found": len(token_lines),
        "valid_marker_lines": sorted(valid_marker_by_line),
        "unbacked_handwritten_claims": unbacked_tokens,
        "unbound_marker_count": unbound_marker_count,
        "gate_invalid_marker_count": gate_invalid_marker_count,
        "acceptance_checks": acceptance_checks,
        "reason_code": reason_code,
        "base_marker_validation": base,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal(out, digest_key="receipt_digest")


def reconcile_findings_exact(
    lanes: Any,
    rows: list[dict[str, Any]],
    *,
    declared_count: int | None = None,
    register_version: int = 1,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Exact set + exact count + disposition proof; any dropped item fails."""
    base = gov.reconcile_finding_sets(lanes, rows, register_version=register_version)
    errors = list(base.get("issues") or [])
    actual_rows = len(rows) if isinstance(rows, list) else 0
    expected_count = base.get("expected_count")
    register_count = base.get("register_count")
    count_errors: list[str] = []
    proof_errors: list[str] = []
    if expected_count != register_count or register_count != actual_rows:
        count_errors.append("REGISTER_COUNT_MISMATCH")
    if declared_count is None:
        count_errors.append("DECLARED_COUNT_REQUIRED")
    elif declared_count != expected_count or declared_count != register_count:
        count_errors.append("DECLARED_COUNT_MISMATCH")
    rootp = Path(root).resolve() if root else None
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        fid = str(row.get("id") or "")
        disp = row.get("disposition")
        if disp not in gov.TERMINAL_DISPOSITIONS:
            continue
        if rootp is None:
            proof_errors.append(f"PROOF_ROOT_REQUIRED:{fid}")
            continue
        if disp == "DEFERRED_OWNER":
            op = row.get("owner_decision_path")
            od = row.get("owner_decision_sha256") or row.get("evidence_digest")
            if not op or not od:
                proof_errors.append(f"OWNER_DECISION_PROOF_MISSING:{fid}")
                continue
            try:
                target = resolve_under(rootp, op, name="owner_decision_path")
            except R21Error:
                proof_errors.append(f"OWNER_DECISION_PROOF_UNSAFE:{fid}")
                continue
            if not target.is_file() or sha256_file(target) != od:
                proof_errors.append(f"OWNER_DECISION_PROOF_UNRESOLVED:{fid}")
            continue
        ep = row.get("evidence_path")
        ed = row.get("evidence_digest")
        if not ep or not ed:
            proof_errors.append(f"EVIDENCE_PROOF_UNRESOLVED:{fid}")
            continue
        try:
            target = resolve_under(rootp, ep, name="evidence_path")
        except R21Error:
            proof_errors.append(f"EVIDENCE_PROOF_UNSAFE:{fid}")
            continue
        if not target.is_file() or sha256_file(target) != ed:
            proof_errors.append(f"EVIDENCE_PROOF_UNRESOLVED:{fid}")
    result = dict(base)
    result["declared_count"] = declared_count
    result["actual_register_rows"] = actual_rows
    result["counts_exact"] = not count_errors
    result["count_errors"] = sorted(set(count_errors))
    err_strings = (
        [f"{e.get('code')}:{','.join(e.get('ids') or [])}" for e in errors]
        if all(isinstance(e, dict) for e in errors) else [str(e) for e in errors]
    )
    result["errors"] = sorted(set(err_strings + count_errors))
    result["proof_errors"] = sorted(set(proof_errors))
    result["errors"] = sorted(set(result["errors"]) | set(proof_errors))
    result["gate_pass"] = bool(base.get("ok") and not count_errors and not proof_errors)
    result["ok"] = result["gate_pass"]
    result.pop("digest", None)
    return seal(result, digest_key="receipt_digest")


def run_wave3_gate(
    *,
    chore: dict[str, Any] | None = None,
    claim_text: str | None = None,
    claim_receipts: dict[str, dict] | list[dict] | None = None,
    subject_digest: str | None = None,
    acceptances: Any = None,
    lanes: Any = None,
    finding_rows: list[dict[str, Any]] | None = None,
    declared_count: int | None = None,
    root: str | Path | None = None,
) -> dict[str, Any]:
    checks: dict[str, Any] = {}
    errors: list[str] = []
    if chore is not None:
        try:
            verify_chore_receipt(chore)
            checks["chore"] = {"ok": bool(chore.get("ok"))}
            if not chore.get("ok"):
                errors.append("CHORE_GATE_FAILED")
        except R21Error as exc:
            checks["chore"] = {"ok": False, "error": exc.code}
            errors.append("CHORE_GATE_FAILED")
    if claim_text is not None:
        cr = verify_claim_document_strict(
            claim_text, claim_receipts or {}, subject_digest=subject_digest,
            acceptances=acceptances, root=root)
        checks["claim"] = cr
        if not cr.get("ok"):
            errors.append("CLAIM_GATE_FAILED:" + str(cr.get("reason_code")))
    if lanes is not None or finding_rows is not None:
        fr = reconcile_findings_exact(
            lanes or {}, finding_rows or [], declared_count=declared_count, root=root)
        checks["findings"] = fr
        if not fr.get("gate_pass"):
            errors.append("FINDING_RECONCILIATION_FAILED")
    out = {
        "schema_version": 1,
        "kind": "AES_P2_WAVE3_GATE_RECEIPT",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "checks": checks,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal(out, digest_key="receipt_digest")


__all__ = [
    "CHORE_CLASSIFICATION", "CHORE_KINDS", "UPGRADE_REQUIRED",
    "classify_chore", "emit_gate_claim_marker", "reconcile_findings_exact",
    "bind_gate_v_receipt", "run_wave3_gate", "verify_chore_receipt",
    "store_gate_acceptance", "verify_claim_document_strict",
    "verify_gate_acceptance_document",
]
