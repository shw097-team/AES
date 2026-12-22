"""Full-scope evidence-gated loop primitives (AMBP r11 / AES 0.10.0).

FSOC locks the committed outcome universe, Oracle Lock prevents downstream
threshold weakening, and the final evaluator accepts a Mission only from
verified execution evidence plus a distinct full-scope review.  This module is
pure stdlib control logic; it adds no scheduler, database or plugin.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

from .control_ledger import canonical_digest
from .orchestration import AESError

NECESSITIES = ("REQUIRED", "OPTIONAL_OWNER", "DEFERRED_OWNER", "WITHDRAWN_OWNER")
EVIDENCE_KINDS = ("EXECUTION", "METRIC", "STATIC", "REVIEW", "INHERITED")
DECISIONS = ("REUSE_AS_IS", "REUSE_WITH_ADAPTER", "REUSE_WITH_EXIT",
             "BUILD_MINIMUM", "DEFER_NOT_REQUIRED", "BLOCKED")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _nonempty_list(value) -> bool:
    return isinstance(value, list) and bool(value) and all(_text(v) for v in value)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_json(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        raise AESError("FILE_MISSING", f"檔案不存在：{p}")
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("JSON_INVALID", f"{p}: {exc}") from exc


def digest_without(obj: dict, key: str) -> str:
    return canonical_digest({k: v for k, v in obj.items() if k != key})


def scope_digest(scope: dict) -> str:
    return digest_without(scope, "contract_digest")


def oracle_digest(oracle: dict) -> str:
    return digest_without(oracle, "contract_digest")


def ledger_digest(ledger: dict) -> str:
    return digest_without(ledger, "ledger_digest")


def review_digest(review: dict) -> str:
    return digest_without(review, "review_digest")


def seal(obj: dict, key: str = "contract_digest") -> dict:
    out = dict(obj)
    out[key] = digest_without(out, key)
    return out


def _check_metrics(spec: dict, measured: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(spec, dict):
        return ["METRIC_SPEC_INVALID"]
    if not isinstance(measured, dict):
        return ["MEASUREMENT_MISSING"]
    for name, rule in spec.items():
        if not isinstance(rule, dict):
            errors.append(f"METRIC_RULE_INVALID:{name}")
            continue
        row = measured.get(name)
        if not isinstance(row, dict):
            errors.append(f"METRIC_NOT_MEASURED:{name}")
            continue
        value, unit = row.get("value"), row.get("unit")
        rv = rule.get("value")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            errors.append(f"METRIC_NOT_NUMERIC:{name}")
            continue
        if unit != rule.get("unit"):
            errors.append(f"METRIC_UNIT_MISMATCH:{name}")
        op = rule.get("op")
        ok = False
        if op == ">=":
            ok = value >= rv
        elif op == ">":
            ok = value > rv
        elif op == "<=":
            ok = value <= rv
        elif op == "<":
            ok = value < rv
        elif op == "==":
            ok = value == rv
        elif op == "in":
            ok = value in (rv if isinstance(rv, list) else [])
        else:
            errors.append(f"METRIC_OP_UNSUPPORTED:{name}:{op}")
            continue
        if not ok:
            errors.append(f"METRIC_NOT_MET:{name}")
    return errors


def validate_scope_contract(scope: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(scope, dict):
        return ["SCOPE_NOT_OBJECT"]
    if scope.get("schema_version") != 1 or scope.get("kind") != "AES_FULL_SCOPE_CONTRACT":
        errors.append("SCOPE_SCHEMA_INVALID")
    for key in ("mission_id", "source_manifest_ref", "owner_authority_ref", "claim_ceiling"):
        if not _text(scope.get(key)):
            errors.append(f"SCOPE_FIELD_MISSING:{key}")
    if isinstance(scope.get("scope_revision"), bool) or not isinstance(scope.get("scope_revision"), int) \
            or scope.get("scope_revision", 0) < 1:
        errors.append("SCOPE_REVISION_INVALID")
    outcomes = scope.get("outcomes")
    if not isinstance(outcomes, list) or not outcomes:
        return sorted(set(errors + ["EMPTY_OUTCOME_UNIVERSE"]))
    seen, required_cases, excluded_cases = set(), set(), set()
    for row in outcomes:
        if not isinstance(row, dict):
            errors.append("OUTCOME_INVALID")
            continue
        oid = row.get("id")
        if not _text(oid) or oid in seen:
            errors.append(f"OUTCOME_ID_INVALID:{oid}")
            continue
        seen.add(oid)
        if row.get("necessity") not in NECESSITIES:
            errors.append(f"OUTCOME_NECESSITY_INVALID:{oid}")
        if not _text(row.get("statement")):
            errors.append(f"OUTCOME_STATEMENT_MISSING:{oid}")
        if row.get("necessity") == "REQUIRED":
            if not _nonempty_list(row.get("source_refs")):
                errors.append(f"OUTCOME_SOURCE_REFS_MISSING:{oid}")
            cases = row.get("cases")
            if not _nonempty_list(cases) or len(set(cases)) != len(cases):
                errors.append(f"OUTCOME_CASES_INVALID:{oid}")
            else:
                overlap = required_cases.intersection(cases)
                if overlap:
                    errors.append(f"DUPLICATE_REQUIRED_CASE:{sorted(overlap)[0]}")
                required_cases.update(cases)
            if row.get("inherited_from_revision") and not _text(row.get("inheritance_evidence_ref")):
                errors.append(f"INHERITANCE_EVIDENCE_MISSING:{oid}")
        else:
            if not _text(row.get("owner_decision_ref")):
                errors.append(f"OWNER_DECISION_REQUIRED:{oid}")
    exclusions = scope.get("authorized_exclusions") or []
    if not isinstance(exclusions, list):
        errors.append("AUTHORIZED_EXCLUSIONS_INVALID")
        exclusions = []
    for row in exclusions:
        if not isinstance(row, dict) or not _text(row.get("case_id")) or not _text(row.get("owner_authority_ref")):
            errors.append("AUTHORIZED_EXCLUSION_INVALID")
            continue
        cid = row["case_id"]
        if cid in excluded_cases:
            errors.append(f"AUTHORIZED_EXCLUSION_DUPLICATE:{cid}")
        excluded_cases.add(cid)
        if cid in required_cases:
            errors.append(f"REQUIRED_CASE_CANNOT_BE_EXCLUDED:{cid}")
    if not required_cases:
        errors.append("EMPTY_REQUIRED_CASES")
    if scope.get("contract_digest") is not None and scope.get("contract_digest") != scope_digest(scope):
        errors.append("SCOPE_CONTRACT_DIGEST_MISMATCH")
    return sorted(set(errors))


def validate_oracle_lock(oracle: dict, scope: dict | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(oracle, dict):
        return ["ORACLE_NOT_OBJECT"]
    if oracle.get("schema_version") != 1 or oracle.get("kind") != "AES_ORACLE_LOCK":
        errors.append("ORACLE_SCHEMA_INVALID")
    for key in ("mission_id", "owner_authority_ref", "scope_digest"):
        if not _text(oracle.get(key)):
            errors.append(f"ORACLE_FIELD_MISSING:{key}")
    if scope is not None:
        errors.extend(validate_scope_contract(scope))
        if oracle.get("mission_id") != scope.get("mission_id"):
            errors.append("ORACLE_MISSION_MISMATCH")
        if oracle.get("scope_digest") != scope_digest(scope):
            errors.append("ORACLE_SCOPE_MISMATCH")
        required = {o["id"]: o for o in scope.get("outcomes", [])
                    if isinstance(o, dict) and o.get("necessity") == "REQUIRED"}
        want_cases = {c for o in required.values() for c in o.get("cases", [])}
    else:
        required, want_cases = {}, None
    rows = oracle.get("cases")
    if not isinstance(rows, list) or not rows:
        errors.append("ORACLE_CASES_MISSING")
        return sorted(set(errors))
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            errors.append("ORACLE_CASE_INVALID")
            continue
        cid = row.get("id")
        if not _text(cid) or cid in seen:
            errors.append(f"ORACLE_CASE_ID_INVALID:{cid}")
            continue
        seen.add(cid)
        if row.get("kind") not in EVIDENCE_KINDS:
            errors.append(f"ORACLE_EVIDENCE_KIND_INVALID:{cid}")
        if not _text(row.get("assertion_id")):
            errors.append(f"ORACLE_ASSERTION_MISSING:{cid}")
        if not _text(row.get("outcome_id")):
            errors.append(f"ORACLE_OUTCOME_MISSING:{cid}")
        if required and row.get("outcome_id") not in required:
            errors.append(f"ORACLE_OUTCOME_UNKNOWN:{cid}")
        if row.get("metrics") is not None:
            errors.extend(f"{cid}:{e}" for e in _check_metrics(row.get("metrics"), row.get("metrics")))
    if want_cases is not None and seen != want_cases:
        missing = sorted(want_cases - seen)
        extra = sorted(seen - want_cases)
        if missing:
            errors.append(f"ORACLE_CASE_SET_MISSING:{missing[0]}")
        if extra:
            errors.append(f"ORACLE_CASE_SET_EXTRA:{extra[0]}")
    if oracle.get("contract_digest") is not None and oracle.get("contract_digest") != oracle_digest(oracle):
        errors.append("ORACLE_CONTRACT_DIGEST_MISMATCH")
    return sorted(set(errors))


def check_scope_preservation(parent: dict, child: dict) -> dict:
    """Reject silent removal/optionalisation of parent REQUIRED outcomes."""
    errors = validate_scope_contract(parent) + validate_scope_contract(child)
    if errors:
        return {"ok": False, "errors": sorted(set(errors)), "checked": 0}
    changes = {(c.get("outcome_id"), c.get("change")): c
               for c in (child.get("authorized_scope_changes") or [])
               if isinstance(c, dict)}
    child_map = {o["id"]: o for o in child["outcomes"]}
    checked = 0
    for p in parent["outcomes"]:
        if p.get("necessity") != "REQUIRED":
            continue
        checked += 1
        c = child_map.get(p["id"])
        if c is None:
            ch = changes.get((p["id"], "REMOVED"))
            if not ch or not _text(ch.get("owner_authority_ref")) or not _text(ch.get("change_ref")):
                errors.append(f"SCOPE_OUTCOME_REMOVED:{p['id']}")
            continue
        if c.get("necessity") != "REQUIRED":
            ch = changes.get((p["id"], "OPTIONALIZED"))
            if not ch or not _text(ch.get("owner_authority_ref")) or not _text(ch.get("change_ref")):
                errors.append(f"SCOPE_REQUIRED_OPTIONALIZED:{p['id']}")
        if c.get("statement") != p.get("statement"):
            ch = changes.get((p["id"], "REVISED"))
            if not ch or not _text(ch.get("owner_authority_ref")) or not _text(ch.get("change_ref")):
                errors.append(f"SCOPE_STATEMENT_CHANGED:{p['id']}")
        if not set(p.get("cases", [])).issubset(set(c.get("cases", []))):
            ch = changes.get((p["id"], "REVISED"))
            if not ch or not _text(ch.get("owner_authority_ref")):
                errors.append(f"SCOPE_CASES_REMOVED:{p['id']}")
    return {"ok": not errors, "errors": sorted(set(errors)), "checked": checked}


def _metric_strength(rule: dict):
    op, val = rule.get("op"), rule.get("value")
    if op in (">=", ">"):
        return ("lower", float(val) + (1e-12 if op == ">" else 0.0))
    if op in ("<=", "<"):
        return ("upper", float(val) - (1e-12 if op == "<" else 0.0))
    return ("equal", val)


def compare_oracle_locks(authoritative: dict, candidate: dict,
                         *, authorized_change_ref: str | None = None) -> dict:
    """Detect a weaker downstream oracle.  Opaque/domain values stay opaque."""
    errors = validate_oracle_lock(authoritative) + validate_oracle_lock(candidate)
    if errors:
        return {"ok": False, "errors": sorted(set(errors)), "downgraded": []}
    auth = {r["id"]: r for r in authoritative["cases"]}
    cand = {r["id"]: r for r in candidate["cases"]}
    downgraded: list[str] = []
    if set(auth) != set(cand):
        errors.append("ORACLE_CASE_UNIVERSE_CHANGED")
    for cid, a in auth.items():
        c = cand.get(cid)
        if c is None:
            downgraded.append(cid)
            continue
        if a.get("kind") != c.get("kind") or a.get("assertion_id") != c.get("assertion_id"):
            downgraded.append(cid)
            continue
        if a.get("metrics"):
            cmetrics = c.get("metrics") or {}
            for name, ar in a["metrics"].items():
                cr = cmetrics.get(name)
                if not isinstance(cr, dict):
                    downgraded.append(f"{cid}:{name}")
                    continue
                if ar.get("unit") != cr.get("unit"):
                    downgraded.append(f"{cid}:{name}")
                    continue
                at, av = _metric_strength(ar)
                ct, cv = _metric_strength(cr)
                if at != ct:
                    downgraded.append(f"{cid}:{name}")
                    continue
                weaker = (at == "lower" and (isinstance(av, float) and cv < av)) or \
                         (at == "upper" and cv > av) or (at == "equal" and cv != av)
                if weaker:
                    downgraded.append(f"{cid}:{name}")
        elif a.get("expected") is not None and c.get("expected") != a.get("expected"):
            downgraded.append(cid)
    if downgraded and not _text(authorized_change_ref):
        errors.append("ORACLE_DOWNGRADE_DENIED")
    return {"ok": not errors and (not downgraded or bool(_text(authorized_change_ref))),
            "errors": sorted(set(errors)), "downgraded": sorted(set(downgraded)),
            "authorized_change_ref": authorized_change_ref}


def _safe_raw(root: Path, ref: str, expected_sha: str) -> list[str]:
    errors: list[str] = []
    if not _text(ref) or not HEX64.match(str(expected_sha or "")):
        return ["RAW_REF_INVALID"]
    p = Path(ref)
    if p.is_absolute() or ".." in p.parts:
        return ["UNSAFE_RAW_REF"]
    target = (root / p).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError:
        return ["UNSAFE_RAW_REF"]
    if not target.is_file():
        return ["RAW_REF_MISSING"]
    if _sha256_bytes(target.read_bytes()) != expected_sha:
        errors.append("RAW_HASH_MISMATCH")
    return errors


def evaluate_execution(scope: dict, oracle: dict, ledger: dict, review: dict,
                       binding: dict, *, root: str | Path | None = None,
                       require_review: bool = True) -> dict:
    """Validate actual evidence + full-scope review against frozen identities."""
    from .closure import validate_contract  # local import avoids cycle

    errors: list[str] = []
    errors.extend(validate_scope_contract(scope))
    errors.extend(validate_oracle_lock(oracle, scope))
    if errors:
        return {"ok": False, "mission_accepted": False, "status": "FAIL_CLOSED",
                "errors": sorted(set(errors)), "remaining_outcomes": [], "authority": "EXECUTION"}
    if not isinstance(binding, dict):
        return {"ok": False, "mission_accepted": False, "status": "FAIL_CLOSED",
                "errors": ["BINDING_INVALID"], "remaining_outcomes": [], "authority": "EXECUTION"}
    required_outcomes = {o["id"]: o for o in scope["outcomes"] if o["necessity"] == "REQUIRED"}
    expected_cases = {c for o in required_outcomes.values() for c in o["cases"]}
    sd, od = scope_digest(scope), oracle_digest(oracle)
    for key, want in {
        "mission_id": scope["mission_id"], "scope_digest": sd,
        "oracle_digest": od,
    }.items():
        if binding.get(key) != want:
            errors.append(f"BINDING_MISMATCH:{key}")
    for key in ("subject_digest", "build_digest", "plan_digest", "plan_revision"):
        if not _text(binding.get(key)) and key.endswith("revision") is False:
            errors.append(f"BINDING_FIELD_MISSING:{key}")
    if binding.get("plan_revision") in (None, ""):
        errors.append("BINDING_FIELD_MISSING:plan_revision")
    if not isinstance(ledger, dict) or ledger.get("kind") != "AES_VERIFIED_EXECUTION_LEDGER":
        errors.append("STRUCTURAL_NOT_EXECUTION")
        return {"ok": False, "mission_accepted": False, "status": "FAIL_CLOSED",
                "errors": sorted(set(errors)), "remaining_outcomes": sorted(required_outcomes),
                "authority": "EXECUTION"}
    if ledger.get("structural_projection") is True:
        errors.append("STRUCTURAL_NOT_EXECUTION")
    if ledger.get("ledger_digest") and ledger.get("ledger_digest") != ledger_digest(ledger):
        errors.append("LEDGER_DIGEST_MISMATCH")
    if binding.get("ledger_digest") and binding.get("ledger_digest") != ledger_digest(ledger):
        errors.append("BINDING_LEDGER_MISMATCH")
    for key, want in {
        "mission_id": scope["mission_id"], "scope_digest": sd,
        "oracle_digest": od, "subject_digest": binding.get("subject_digest"),
        "build_digest": binding.get("build_digest"), "plan_digest": binding.get("plan_digest"),
        "plan_revision": binding.get("plan_revision"),
    }.items():
        if ledger.get(key) != want:
            errors.append(f"LEDGER_BINDING_MISMATCH:{key}")
    if ledger.get("unknown_effects"):
        errors.append("EFFECTS_UNRECONCILED")
    if ledger.get("blocking_findings"):
        errors.append("BLOCKING_FINDINGS")
    rows = ledger.get("cases")
    if not isinstance(rows, list):
        errors.append("LEDGER_CASES_INVALID")
        rows = []
    by_case: dict[str, dict] = {}
    for row in rows:
        if not isinstance(row, dict) or not _text(row.get("case_id")) or row["case_id"] in by_case:
            errors.append("LEDGER_CASE_INVALID_OR_DUPLICATE")
            continue
        by_case[row["case_id"]] = row
    if set(by_case) != expected_cases:
        for cid in sorted(expected_cases - set(by_case)):
            errors.append(f"REQUIRED_CASE_MISSING:{cid}")
        for cid in sorted(set(by_case) - expected_cases):
            errors.append(f"UNEXPECTED_CASE:{cid}")
    oracle_by_case = {r["id"]: r for r in oracle["cases"]}
    for cid in sorted(expected_cases):
        row, expect = by_case.get(cid), oracle_by_case.get(cid)
        if row is None or expect is None:
            continue
        if row.get("status") != "PASS":
            errors.append(f"NOT_PASSED:{cid}")
        if row.get("kind") != expect["kind"] or row.get("outcome_id") not in (None, expect["outcome_id"]):
            errors.append(f"EVIDENCE_SEMANTIC_MISMATCH:{cid}")
        if row.get("assertion_id") != expect["assertion_id"]:
            errors.append(f"ASSERTION_MISMATCH:{cid}")
        if not _text(row.get("producer_receipt_ref")):
            errors.append(f"EXECUTION_PROVENANCE_MISSING:{cid}")
        for fld in ("subject_digest", "build_digest", "oracle_digest"):
            if row.get(fld) != binding.get(fld):
                errors.append(f"STALE_CASE:{cid}:{fld}")
        if row.get("scope_digest") not in (None, sd):
            errors.append(f"STALE_CASE:{cid}:scope_digest")
        if row.get("plan_revision") not in (None, binding.get("plan_revision")):
            errors.append(f"STALE_CASE:{cid}:plan_revision")
        if row.get("structural_projection") is True or row.get("synthetic") is True:
            errors.append(f"STRUCTURAL_NOT_EXECUTION:{cid}")
        if root is not None:
            errors.extend(f"{cid}:{e}" for e in _safe_raw(Path(root), row.get("raw_ref"), row.get("raw_sha256")))
        if expect["kind"] in ("EXECUTION", "METRIC"):
            argv = row.get("argv")
            if not isinstance(argv, list) or not argv or any(not _text(v) for v in argv):
                errors.append(f"EXECUTION_PROVENANCE_MISSING:{cid}")
            if isinstance(row.get("exit"), bool) or not isinstance(row.get("exit"), int) or row.get("exit") != 0:
                errors.append(f"RUN_FAILED:{cid}")
        if expect["kind"] == "REVIEW":
            if not _text(row.get("review_method")) or not _text(row.get("reviewer_receipt_ref")):
                errors.append(f"REVIEW_PROVENANCE_MISSING:{cid}")
        if expect["kind"] == "INHERITED":
            outcome = required_outcomes.get(expect["outcome_id"], {})
            if not outcome.get("inherited_from_revision") or not _text(row.get("inheritance_ref")):
                errors.append(f"INHERITANCE_PROVENANCE_MISSING:{cid}")
            if scope.get("parent_scope_digest") and row.get("parent_scope_digest") != scope.get("parent_scope_digest"):
                errors.append(f"INHERITANCE_PARENT_MISMATCH:{cid}")
        if expect.get("metrics"):
            errors.extend(f"{cid}:{e}" for e in _check_metrics(expect["metrics"], row.get("measurements")))
    if require_review:
        if not isinstance(review, dict) or review.get("kind") != "AES_FULL_SCOPE_REVIEW":
            errors.append("FSAR_REVIEW_MISSING")
        else:
            if review.get("schema_version") != 1:
                errors.append("FSAR_SCHEMA_INVALID")
            if review.get("review_digest") and review.get("review_digest") != review_digest(review):
                errors.append("FSAR_REVIEW_DIGEST_MISMATCH")
            for key in ("frozen_scope_digest", "candidate_digest", "build_digest",
                        "oracle_digest", "plan_digest", "reviewer_context_id", "snapshot_digest"):
                if not _text(review.get(key)):
                    errors.append(f"REVIEW_SUBJECT_BINDING_MISSING:{key}")
            if review.get("frozen_scope_digest") != sd:
                errors.append("REVIEW_SCOPE_MISMATCH")
            if review.get("candidate_digest") != binding.get("subject_digest") \
                    or review.get("build_digest") != binding.get("build_digest"):
                errors.append("REVIEW_SUBJECT_BINDING_MISSING")
            if review.get("oracle_digest") != od or review.get("plan_digest") != binding.get("plan_digest"):
                errors.append("STALE_REVIEW_DENIED")
            if review.get("full_scope") is not True or review.get("verdict") not in ("ACCEPT", "ACCEPTED", "PASS"):
                errors.append("FSAR_VERDICT_NOT_ACCEPT")
            if set(review.get("covered_outcomes") or []) != set(required_outcomes):
                errors.append("FSAR_COVERAGE_MISMATCH")
            if review.get("missing_outcomes"):
                errors.append("FSAR_MISSING_OUTCOMES")
            if review.get("unsupported_acceptances"):
                errors.append("FSAR_UNSUPPORTED_ACCEPTANCES")
            if review.get("blocking_findings"):
                errors.append("FSAR_BLOCKING_FINDINGS")
            ctx, maker = review.get("reviewer_context_id"), binding.get("maker_context_id")
            if review.get("independent_context") is not True or not _text(maker) or ctx == maker:
                errors.append("REVIEWER_CONTEXT_NOT_INDEPENDENT")
            mech = str(review.get("isolation_mechanism") or "")
            if mech in ("", "PROMPT_ONLY", "SELF_DECLARED"):
                errors.append("INDEPENDENCE_UNVERIFIED")
            if review.get("host_authenticity_verified") is not False:
                errors.append("FSAR_CLAIM_CEILING_INVALID")
            if review.get("claim_ceiling") not in ("LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED", "TEST_ENV_ONLY"):
                errors.append("FSAR_CLAIM_CEILING_INVALID")
            if root is not None and review.get("raw_ref"):
                errors.extend(f"FSAR:{e}" for e in _safe_raw(Path(root), review.get("raw_ref"), review.get("raw_sha256")))
    remaining = []
    for oid, outcome in required_outcomes.items():
        if any((by_case.get(c) or {}).get("status") != "PASS" for c in outcome["cases"]):
            remaining.append(oid)
    ok = not errors
    return {
        "schema_version": 1,
        "kind": "AES_FULL_SCOPE_ACCEPTANCE_RESULT",
        "ok": ok, "mission_accepted": ok, "status": "FULL_SCOPE_ACCEPTED" if ok else "FAIL_CLOSED",
        "errors": sorted(set(errors)), "remaining_outcomes": remaining,
        "required_outcomes": sorted(required_outcomes), "required_cases": sorted(expected_cases),
        "scope_digest": sd, "oracle_digest": od, "ledger_digest": ledger_digest(ledger),
        "authority": "EXECUTION", "host_authenticity_verified": False,
        "claim_ceiling": "TEST_ENV_ONLY",
    }


def evaluate_mission_files(scope_path: str | Path, oracle_path: str | Path,
                           ledger_path: str | Path, review_path: str | Path,
                           binding_path: str | Path, *, root: str | Path) -> dict:
    return evaluate_execution(
        _read_json(scope_path), _read_json(oracle_path), _read_json(ledger_path),
        _read_json(review_path), _read_json(binding_path), root=root, require_review=True)


def remaining_outcomes(scope: dict, ledger: dict) -> list[str]:
    passed = {r.get("case_id") for r in (ledger.get("cases") or [])
              if isinstance(r, dict) and r.get("status") == "PASS"}
    out = []
    for o in scope.get("outcomes", []):
        if o.get("necessity") == "REQUIRED" and not set(o.get("cases") or []).issubset(passed):
            out.append(o["id"])
    return sorted(out)


def next_ready_tasks(tasks: dict[str, dict], accepted_tasks: list[str] | set[str]) -> list[str]:
    done = set(accepted_tasks)
    ready = []
    for tid, spec in tasks.items():
        if tid in done:
            continue
        if all(d in done for d in (spec.get("depends_on") or [])):
            ready.append(tid)
    return sorted(ready)


def validate_sbb_decision(record: dict, *, tasks: dict | None = None,
                          root: str | Path | None = None) -> list[str]:
    """SBB-LI decision record must be fit-gap bound before architecture freeze."""
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["SBB_DECISION_NOT_OBJECT"]
    if record.get("kind") != "SBB_DECISION_RECORD" or record.get("schema_version") != 1:
        errors.append("SBB_DECISION_SCHEMA_INVALID")
    for key in ("decision_id", "outcome_id", "trigger_basis", "source_refs",
                "candidates", "decision", "fit_gap", "evidence_kind", "pin",
                "authority", "consumer_phase", "consumer_task_id", "rollback", "output_digest"):
        val = record.get(key)
        if key in ("source_refs", "candidates"):
            if not isinstance(val, list) or not val:
                errors.append(f"SBB_FIELD_MISSING:{key}")
        elif not _text(val):
            errors.append(f"SBB_FIELD_MISSING:{key}")
    if record.get("decision") not in DECISIONS:
        errors.append("SBB_DECISION_INVALID")
    if tasks is not None and record.get("consumer_task_id") not in tasks:
        errors.append("SBB_CONSUMER_TASK_MISSING")
    if root is not None:
        for ref in record.get("source_refs") or []:
            if not isinstance(ref, str) or not ref:
                continue
            # source_refs may be owner/source ids or repo-relative files.
            rel = ref.split("#", 1)[0]
            if rel.startswith(("owner:", "turn:", "W", "D", "R")) or not Path(rel).suffix:
                continue
            errors.extend(f"SBB:{e}" for e in _safe_raw(Path(root), rel, record.get("source_sha256", {}).get(ref, ""))
                          if record.get("source_sha256", {}).get(ref))
    return sorted(set(errors))


def validate_fsar_findings(findings, *, tasks: dict | None = None,
                           root: str | Path | None = None) -> list[str]:
    """Every FSAR finding must drive an exact repair/regression obligation."""
    errors: list[str] = []
    if not isinstance(findings, list):
        return ["FSAR_FINDINGS_NOT_LIST"]
    seen = set()
    for item in findings:
        if not isinstance(item, dict):
            errors.append("FSAR_FINDING_NOT_OBJECT")
            continue
        fid = item.get("id")
        if not _text(fid) or fid in seen:
            errors.append(f"FSAR_FINDING_ID_INVALID:{fid}")
            continue
        seen.add(fid)
        for key in ("source", "case", "expected", "actual", "raw_ref",
                    "classification", "repair_task_id", "repair_owner"):
            if not _text(item.get(key)):
                errors.append(f"FSAR_FINDING_FIELD_MISSING:{fid}:{key}")
        if not _nonempty_list(item.get("affected_outcomes")):
            errors.append(f"FSAR_FINDING_AFFECTED_OUTCOMES_MISSING:{fid}")
        if not _nonempty_list(item.get("regression_case_ids")):
            errors.append(f"FSAR_FINDING_REGRESSION_MISSING:{fid}")
        if item.get("repair_owner") != "Main":
            errors.append(f"FSAR_FINDING_OWNER_NOT_MAIN:{fid}")
        if tasks is not None and item.get("repair_task_id") not in tasks:
            errors.append(f"FSAR_REPAIR_TASK_UNKNOWN:{fid}")
        if type(item.get("blocking")) is not bool:
            errors.append(f"FSAR_FINDING_BLOCKING_FLAG_INVALID:{fid}")
        ref = str(item.get("raw_ref") or "").split("#", 1)[0]
        if root is not None and ref and Path(ref).suffix:
            if not (Path(root) / ref).is_file():
                errors.append(f"FSAR_FINDING_RAW_MISSING:{fid}")
    return sorted(set(errors))
