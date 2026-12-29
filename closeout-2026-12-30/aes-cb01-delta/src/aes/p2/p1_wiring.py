"""P1 Wave-1/Wave-2/BudgetLedger gaps wired onto the current P2 surface.

P1 implemented these behaviours inside ``aes.r21`` but did not wire them to
the current r23/CLI acceptance surface.  This module reuses the existing r21
implementations (no second copy, no second ledger) and exposes current
subject-bound gates with negative tests.
"""
from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path
from typing import Any, Callable

from ..r21 import controls as ctrl
from ..r21 import convergence as conv
from ..r21 import policy_engine as pe
from ..r21 import policy_runtime as pr
from ..r21.common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    canonical_json,
    sha256_bytes,
    sha256_file,
    verify_seal,
)
from ..r23 import budget_calibration as bc
from ..r23 import touch_surface as ts
from ..r23 import trust_anchors as ta
from . import circuit_breaker as cb


def _default_required_digests(subject_digest: str, oracle_digest: str,
                              scope_digest: str, policy_digest: str) -> dict[str, str]:
    return {
        "oracle_digest": oracle_digest,
        "test_digest": sha256_bytes(("test|" + subject_digest).encode()),
        "assertion_digest": sha256_bytes(("assertion|" + oracle_digest).encode()),
        "fixture_digest": sha256_bytes(("fixture|" + oracle_digest).encode()),
        "helper_digest": sha256_bytes(("helper|" + subject_digest).encode()),
        "scope_digest": scope_digest,
        "policy_digest": policy_digest,
        "toolchain_digest": sha256_bytes(b"aes-p2-toolchain-v1"),
        "runner_digest": sha256_bytes(b"aes-p2-p1-wiring-v1"),
        "platform": "windows-x64",
        "python_digest": sha256_bytes(b"python-3.12"),
        "dependency_digest": sha256_bytes(b"stdlib-only"),
    }


def build_receipt_cache_spec(
    *,
    check_id: str,
    subject_digest: str,
    oracle_digest: str,
    scope_digest: str,
    policy_digest: str,
    command: list[str] | None = None,
    input_raw_digests: dict[str, str] | None = None,
    input_semantic_digests: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Build a CHECK_SPEC_V1 whose key is bound to the current subject."""
    raw = dict(input_raw_digests or {})
    raw["AES/current_subject"] = subject_digest
    sem = dict(input_semantic_digests or {})
    if sem:
        sem["AES/current_subject"] = subject_digest
    spec: dict[str, Any] = {
        "schema": conv.CHECK_SPEC_SCHEMA,
        "check_id": check_id,
        "check_version": "2.0.0",
        "command": command or ["aes", "p2", "gate", "p1-wiring"],
        "input_raw_digests": raw,
        "input_semantic_digests": sem,
        "env_flags": ["PYTHONDONTWRITEBYTECODE=1", "PYTHONUTF8=1"],
    }
    spec.update(_default_required_digests(subject_digest, oracle_digest,
                                          scope_digest, policy_digest))
    return spec


def receipt_cache_get_or_run(
    cache_dir: str | Path,
    *,
    check_id: str,
    subject_digest: str,
    oracle_digest: str,
    scope_digest: str,
    policy_digest: str,
    runner: Callable[[], dict[str, Any]],
    command: list[str] | None = None,
    stale_subject_digest: str | None = None,
) -> dict[str, Any]:
    """Content-addressed receipt reuse; a different subject can never hit.

    ``stale_subject_digest`` is an explicit negative-test hook: if supplied it
    is used for the lookup key while the receipt is reported against the current
    subject.  The returned ``stale_subject_rejected`` flag makes the mismatch a
    hard error for callers.
    """
    current = subject_digest
    lookup_subject = stale_subject_digest or subject_digest
    spec = build_receipt_cache_spec(
        check_id=check_id, subject_digest=lookup_subject,
        oracle_digest=oracle_digest, scope_digest=scope_digest,
        policy_digest=policy_digest, command=command)
    cache = conv.ReceiptCache(cache_dir)
    out = cache.get_or_run(spec, runner, is_fsar=False)
    if stale_subject_digest and stale_subject_digest != current:
        out["stale_subject_rejected"] = True
        out["ok"] = False
        out["reason_code"] = "STALE_SUBJECT_RECEIPT_REUSE_REJECTED"
        return out
    out["ok"] = bool(
        isinstance(out.get("receipt"), dict)
        and out["receipt"].get("verdict", "PASS") == "PASS"
    )
    out["subject_digest"] = subject_digest
    return out


def verify_subject_bound_receipt(
    receipt: dict[str, Any],
    *,
    subject_digest: str,
    oracle_digest: str,
    scope_digest: str,
) -> list[str]:
    """Reject stale, tampered, skipped or wrong-subject receipts."""
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return ["RECEIPT_NOT_OBJECT"]
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    claimed = receipt.get("receipt_digest")
    if not claimed or canonical_digest(body) != claimed:
        errors.append("RECEIPT_TAMPERED_OR_UNSEALED")
    if receipt.get("verdict") != "PASS" or receipt.get("status") == "SKIPPED":
        errors.append("RECEIPT_NOT_PASS_OR_SKIPPED")
    if receipt.get("subject_digest") != subject_digest:
        errors.append("OLD_SUBJECT_RECEIPT_REJECTED")
    if receipt.get("oracle_digest") != oracle_digest:
        errors.append("ORACLE_MISMATCH")
    if receipt.get("scope_digest") != scope_digest:
        errors.append("SCOPE_MISMATCH")
    if receipt.get("cache_hit") is True and receipt.get("status") == "REUSED_VERIFIED_RECEIPT":
        # Reuse is allowed only when the cache entry was subject-bound; the
        # explicit subject checks above already enforce that.
        pass
    return sorted(set(errors))


def invalidation_closure(root: str | Path, changed_paths: list[str]) -> dict[str, Any]:
    """Compute reverse-dependency invalidation closure from the real repo graph."""
    rootp = Path(root).resolve()
    graph_data = ts.build_repo_graph(rootp)
    graph = graph_data["graph"]
    all_paths = set(graph.get("edges", {}))
    changed = sorted({ts._norm(p) for p in changed_paths})
    reverse = graph_data["reverse"]
    force_full = bool(graph.get("dynamic_markers"))
    affected: set[str] = set(changed)
    queue = list(changed)
    while queue:
        cur = queue.pop()
        for dep in reverse.get(cur, []):
            if dep not in affected:
                affected.add(dep)
                queue.append(dep)
    unknown = [p for p in changed if p not in all_paths
               and (rootp / p).exists() is False and not p.endswith("/")]
    if unknown:
        force_full = True
    affected_sorted = sorted(affected)
    test_files: list[str] = []
    test_roots = [p for p in ("tests", "v1/tests") if (rootp / p).is_dir()]
    stems = {Path(p).stem for p in affected_sorted if p.endswith(".py")}
    for tr in test_roots:
        for tf in sorted((rootp / tr).glob("test_*.py")):
            rel = tf.relative_to(rootp).as_posix()
            if force_full:
                test_files.append(rel)
                continue
            try:
                text = tf.read_text(encoding="utf-8", errors="replace")
            except OSError:
                test_files.append(rel)
                continue
            if any(stem and stem in text for stem in stems):
                test_files.append(rel)
    closure = {
        "schema_version": 1,
        "kind": "AES_P2_INVALIDATION_CLOSURE",
        "subject_root": str(rootp),
        "changed_paths": changed,
        "graph_digest": graph.get("graph_digest"),
        "affected_paths": affected_sorted,
        "affected_tests": sorted(set(test_files)),
        "force_full": force_full,
        "dynamic_markers": graph.get("dynamic_markers") or [],
        "claim_ceiling": CLAIM_CEILING,
    }
    closure["closure_digest"] = canonical_digest(closure)
    return closure


def two_stage_gate(
    root: str | Path,
    *,
    base_ref: str,
    head_ref: str = "WORKTREE",
    subject_digest: str,
    oracle_digest: str,
    scope_digest: str,
    light_runner: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    affected_runner: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    full_runner: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    caller_claim: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Two-stage gate: document/claim changes are light; code/contract changes full.

    The caller cannot declare its own routing tier.  A supplied ``caller_claim``
    that disagrees with the recomputed classification is recorded and ignored.
    """
    rootp = Path(root).resolve()
    baseline_errors: list[str] = []
    baseline_doc: dict[str, Any] | None = None
    try:
        bdoc = ta.load_pinned_json("touch-surface-baseline.json")
    except Exception as exc:  # noqa: BLE001
        bdoc = None
        baseline_errors.append("SEALED_TOUCH_BASELINE_MISSING:" + type(exc).__name__)
    if isinstance(bdoc, dict):
        if bdoc.get("kind") != "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE":
            baseline_errors.append("SEALED_TOUCH_BASELINE_KIND_INVALID")
        ref, commit = bdoc.get("baseline_ref"), bdoc.get("baseline_commit")
        if not ref or not commit:
            baseline_errors.append("SEALED_TOUCH_BASELINE_REF_MISSING")
        else:
            resolved: dict[str, str] = {}
            for key, rev in (("ref", str(ref)), ("commit", str(commit))):
                cp = subprocess.run(
                    ["git", "-c", f"safe.directory={rootp}", "-c", "safe.directory=*",
                     "-C", str(rootp), "rev-parse", f"{rev}^{{commit}}"],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", env={**__import__("os").environ})
                resolved[key] = cp.stdout.strip() if cp.returncode == 0 else ""
            if not resolved["ref"] or resolved["ref"] != resolved["commit"]:
                baseline_errors.append("SEALED_TOUCH_BASELINE_COMMIT_MISMATCH")
            else:
                baseline_doc = bdoc
    if baseline_doc is not None:
        pinned_base = str(baseline_doc["baseline_commit"])
        classification = ts.classify_changes(
            rootp, base_ref=pinned_base, head_ref=head_ref)
    else:
        pinned_base = None
        classification = {}
    caller_base_ignored = None
    if baseline_doc is not None and base_ref not in (
            None, pinned_base, str(baseline_doc.get("baseline_ref"))):
        caller_base_ignored = base_ref
    tier = classification.get("routing_tier")
    max_grade = classification.get("max_grade")
    if not tier or max_grade not in ("L", "M", "S"):
        tier = "FULL"
        max_grade = "S"
    caller_ignored = None
    if isinstance(caller_claim, dict) and caller_claim.get("routing_tier") not in (None, tier):
        caller_ignored = caller_claim.get("routing_tier")
    changed = [e.get("path") for e in classification.get("entries") or [] if e.get("path")]
    if tier == "LIGHT":
        mode = "LIGHT"
        runner = light_runner
        payload = {"classification": classification, "changed_paths": changed}
    elif tier == "AFFECTED":
        mode = "AFFECTED"
        runner = affected_runner
        payload = {"classification": classification,
                   "closure": invalidation_closure(rootp, changed)}
    else:
        mode = "FULL"
        runner = full_runner
        payload = {"classification": classification,
                   "closure": invalidation_closure(rootp, changed)}
    errors: list[str] = list(baseline_errors)
    runner_result = None
    if caller_ignored is not None:
        errors.append("CALLER_TIER_IGNORED_RECOMPUTED_" + mode)
    if runner is None:
        errors.append(f"{mode}_RUNNER_REQUIRED")
    else:
        runner_result = runner(payload)
        if not isinstance(runner_result, dict) or runner_result.get("ok") is not True:
            errors.append(f"{mode}_GATE_FAILED")
    receipt = {
        "schema_version": 1,
        "kind": "AES_P2_TWO_STAGE_GATE_RECEIPT",
        "ok": not errors,
        "mode": mode,
        "max_grade": max_grade,
        "subject_digest": subject_digest,
        "oracle_digest": oracle_digest,
        "scope_digest": scope_digest,
        "classification_digest": classification.get("classification_digest"),
        "classification": classification,
        "closure": payload.get("closure"),
        "caller_claim_ignored": caller_ignored,
        "base_ref_source": "SEALED_TOUCH_BASELINE_PIN",
        "pinned_baseline_commit": pinned_base,
        "caller_base_ref_ignored": caller_base_ignored,
        "runner_result": runner_result,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


def closed_schema_gate(schema: dict[str, Any], instance: dict[str, Any]) -> dict[str, Any]:
    """Closed generation: unknown properties are rejected by default."""
    compiled = ctrl.compile_contract(schema, closed_by_default=True)
    report = compiled.validate(instance)
    return {
        "ok": bool(report.get("ok")),
        "kind": "AES_P2_CLOSED_SCHEMA_GATE",
        "report": report,
        "claim_ceiling": CLAIM_CEILING,
    }


def wave2_review_gate(
    findings: list[dict[str, Any]],
    *,
    family_state_path: str | Path | None = None,
    work_order_dir: str | Path | None = None,
    work_order_id: str | None = None,
    ticket_id: str | None = None,
    round_id: str | None = None,
    blocking_total: int | None = None,
    repair_kind_before: str | None = None,
    fuzz_cases: int = 12,
    fuzz_seed: int = 20261229,
    fuzz_target: str = "REAL",
) -> dict[str, Any]:
    """Apply severity floor + persistent family breaker + deterministic fuzz.

    Current P2 enforcement requires ``work_order_dir`` for any blocking
    finding.  The old in-memory r21 registry is intentionally not used here:
    a local in-memory state cannot satisfy cross-session persistence or
    fail-closed admission.
    """
    evaluator = ctrl.SeverityEvaluator()
    evaluations = [evaluator.evaluate(f) for f in findings if isinstance(f, dict)]
    blocking = [e for e in evaluations if e.get("blocking") is True]
    blocking_findings: list[dict[str, Any]] = []
    by_id = {str(f.get("id")): f for f in findings if isinstance(f, dict)}
    for ev in blocking:
        src = by_id.get(str(ev.get("finding_id")), {})
        blocking_findings.append(
            {
                "blocking_id": src.get("blocking_id")
                or ev.get("blocking_id")
                or "B-UNSPECIFIED",
                "invariant_id": src.get("invariant_id"),
                "rule_id": src.get("rule_id"),
                "control_point": src.get("control_point"),
                "failure_mode": src.get("failure_mode"),
                "family_name": src.get("family_name") or src.get("title") or "",
                "mechanism_root_cause_named": bool(
                    src.get("mechanism_root_cause_named")
                ),
                "mechanism_root_cause_key": src.get("mechanism_root_cause_key"),
                "message": ev.get("message") or "",
            }
        )
    fuzz = ctrl.run_property_campaign(
        seed=fuzz_seed, max_cases=fuzz_cases, target=fuzz_target)
    errors: list[str] = []
    if blocking:
        errors.append("BLOCKING_FINDINGS_PRESENT")
    breaker: dict[str, Any] | None = None
    if family_state_path is not None:
        errors.append("LEGACY_IN_MEMORY_FAMILY_STATE_NOT_ENFORCED")
    if blocking_findings:
        if work_order_dir is None or not round_id:
            errors.append("WORK_ORDER_STATE_AND_ROUND_ID_REQUIRED")
        else:
            try:
                breaker = cb.record_review_round(
                    work_order_dir,
                    round_id=round_id,
                    blocking_findings=blocking_findings,
                    work_order_id=work_order_id,
                    ticket_id=ticket_id,
                    blocking_total=blocking_total,
                    repair_kind_before=repair_kind_before,
                )
            except Exception as exc:  # noqa: BLE001
                breaker = {
                    "ok": False,
                    "code": "BREAKER_RECORD_EXCEPTION",
                    "detail": f"{type(exc).__name__}:{exc}",
                }
            if not breaker.get("ok"):
                errors.append(
                    "BREAKER_RECORD_FAILED:"
                    + str(breaker.get("code") or "UNKNOWN")
                )
    if fuzz.get("failed_cases"):
        errors.append("FUZZ_COUNTEREXAMPLES_FOUND")
    out = {
        "schema_version": 1,
        "kind": "AES_P2_WAVE2_REVIEW_GATE",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "evaluations": evaluations,
        "severity_metrics": evaluator.metrics(),
        "family_observations": [],
        "family_metrics": {
            "breaker_mode": (breaker or {}).get("mode"),
            "blocking_rounds": (breaker or {}).get("blocking_rounds"),
            "family_counts": (breaker or {}).get("family_counts"),
            "claim_ceiling": CLAIM_CEILING,
        },
        "breaker": breaker,
        "fuzz": fuzz,
        "fuzz_seed": fuzz_seed,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = canonical_digest(out)
    return out


EMBER_POLICY_REL = "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json"
CALIBRATION_REL = "evidence/p1-pev3/BUDGET-CALIBRATION.json"


def load_calibrated_budget_policy(root: str | Path) -> tuple[dict[str, Any], str]:
    """Load the existing admitted policy and apply P1 calibrated hard caps."""
    rootp = Path(root).resolve()
    policy_path = rootp / EMBER_POLICY_REL
    doc, _digest = pe.load_policy(policy_path)
    cal_path = rootp / CALIBRATION_REL
    if cal_path.is_file():
        cal = json.loads(cal_path.read_text(encoding="utf-8"))
        caps = cal.get("hard_caps") or {}
        bm = doc.setdefault("budget_model", {})
        hc = bm.setdefault("hard_caps", {})
        for unit, values in caps.items():
            if isinstance(values, dict):
                hc[unit] = copy.deepcopy(values)
        bm.setdefault("scope", {})["rolling_window_hours"] = (
            cal.get("calibration", {}).get("rolling_window_hours"))
    return doc, pe.policy_digest_of(doc)


class BudgetGate:
    """Pre-action reserve + post-action charge using the existing BudgetLedger."""

    def __init__(self, root: str | Path, db_path: str | Path):
        doc, digest = load_calibrated_budget_policy(root)
        self.ledger = pr.BudgetLedger(doc, digest, db_path=db_path)

    def close(self) -> None:
        self.ledger.close()

    def begin(self, *, mission_id: str, unit: str, amount: float | None,
              charge_id: str, parent_mission_id: str | None = None,
              agent_id: str = "", lane_id: str = "", retry: bool = False,
              operation_id: str = "", now: float = 0.0,
              unknown_cost: bool = False) -> dict[str, Any]:
        return self.ledger.reserve(
            mission_id=mission_id, unit=unit, amount=amount,
            unknown_cost=unknown_cost, parent_mission_id=parent_mission_id,
            agent_id=agent_id, lane_id=lane_id, retry=retry,
            operation_id=operation_id, charge_id=charge_id, now=now)

    def finish(self, charge_id: str, actual_amount: float | None, *,
               unknown: bool = False, now: float = 0.0) -> dict[str, Any]:
        return self.ledger.charge(
            charge_id, actual_amount, unknown=unknown, now=now)

    def __enter__(self) -> "BudgetGate":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()


__all__ = [
    "BudgetGate", "build_receipt_cache_spec", "closed_schema_gate",
    "invalidation_closure", "load_calibrated_budget_policy",
    "receipt_cache_get_or_run", "two_stage_gate",
    "verify_subject_bound_receipt", "wave2_review_gate",
]
