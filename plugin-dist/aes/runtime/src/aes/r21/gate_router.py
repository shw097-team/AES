"""WP-01C / WP-01E2 tiered gate router with shadow mode and FULL backstop.

LIGHT / EVIDENCE / AFFECTED / FULL routing.  Shadow mode always executes FULL
and records the proposed subset.  Promotion beyond shadow needs a sealed
per-class evidence predicate; uncalibrated / null-PENDING_G0 thresholds HOLD.
"""
from __future__ import annotations

from pathlib import Path

from .convergence import (
    CLAIM_CEILING,
    canonical_digest,
    seal_receipt,
    verify_sealed_receipt,
)
from . import evidence_graph

TIERS = ("LIGHT", "EVIDENCE", "AFFECTED", "FULL")
WIDE_CLOSURE_THRESHOLD = 0.8
GOVERNED_DOC_NAMES = {
    "README.md", "AGENTS.md", "HANDOFF.md", "GOAL.md", "PLAN.md", "TASKS.md",
    "CLOSEOUT.md", "OWNER-AUTHORIZATION-2026-12-27.md",
}
CRITICAL_PATH_MARKERS = (
    "src/aes/full_scope.py", "src/aes/trust_anchors.py", "src/aes/release_gate_r16.py",
    "src/aes/round_guard.py", "src/aes/evidence.py", "oracle-lock.json",
    "full_scope/", "core/", "AMBP/", "policy/policy_pack", "release/",
)


def classify_path(path: str, *, shipped_paths: set[str] | None = None) -> str:
    """Classify a changed relative POSIX path for routing."""
    p = str(path).replace("\\", "/").lstrip("./")
    shipped = {str(x).replace("\\", "/") for x in (shipped_paths or set())}
    if p in shipped or p.startswith(("release/", "plugin-dist/", "gpt-upgrade-")):
        return "SHIPPED_ARTIFACT"
    if any(marker in p for marker in CRITICAL_PATH_MARKERS):
        return "CRITICAL"
    if p.startswith("AMBP/") or p.startswith("core/") or "release_gate" in p \
            or "security" in p:
        return "SECURITY"
    base = p.rsplit("/", 1)[-1]
    if base in GOVERNED_DOC_NAMES or (p.endswith(".md") and p.startswith(("docs/", "deliverables/"))):
        return "DOC_GOVERNED"
    if p.endswith(".md"):
        return "DOC_PROSE"
    if p.startswith("evidence/"):
        return "DERIVED_EVIDENCE"
    if p.endswith((".py", ".ts", ".js")) or p.startswith(("src/", "scripts/", "tests/", "v1/tests/")):
        return "CODE"
    return "UNKNOWN"


def _graph_case_owners(graph: dict | None) -> dict[str, set[str]]:
    if not isinstance(graph, dict):
        return {}
    owners: dict[str, set[str]] = {}
    for node in graph.get("nodes", []):
        if node.get("kind") == "CASE":
            owners[node.get("case_id")] = set(node.get("owner_files") or [])
    return owners


def route_change(request: dict) -> dict:
    """Route a change.  Shadow mode always executes FULL; tier+reason in receipt."""
    if not isinstance(request, dict):
        raise TypeError("request must be dict")
    mode = request.get("mode", "shadow")
    if mode not in ("shadow", "enforce"):
        raise ValueError("mode must be shadow|enforce")
    changed = sorted({str(p).replace("\\", "/") for p in request.get("changed_files") or [] if str(p)})
    shipped = set(request.get("shipped_paths") or [])
    graph = request.get("graph")
    forced: list[str] = []
    reasons: list[str] = []
    classes = {p: classify_path(p, shipped_paths=shipped) for p in changed}
    if not changed:
        forced.append("NO_CHANGED_FILES")
    if not isinstance(graph, dict) or not graph.get("graph_digest"):
        forced.append("UNKNOWN_GRAPH")
    if request.get("force_full") is True:
        forced.append("FORCE_FULL")
    if request.get("critical_change") is True:
        forced.append("CRITICAL_PATH")
    if request.get("oracle_changed") is True:
        forced.append("ORACLE_CHANGED")
    if request.get("removed_cases"):
        forced.append("CASE_REMOVED")
    if request.get("unmapped_sources"):
        forced.append("UNMAPPED_SOURCE")
    if request.get("unknown_graph") is True:
        forced.append("UNKNOWN_GRAPH")
    for p, cls in classes.items():
        if cls in ("SHIPPED_ARTIFACT",):
            forced.append("SHIPPED_ARTIFACT_PRODUCT_CHANGE")
        elif cls in ("CRITICAL",):
            forced.append("CRITICAL_PATH")
        elif cls in ("SECURITY",):
            forced.append("SECURITY_CHANGE")
        elif cls in ("UNKNOWN",):
            forced.append("UNMAPPED_INPUT")
    owners = _graph_case_owners(graph)
    total_cases = len(owners)
    affected: list[str] = []
    if changed and owners:
        for cid, files in sorted(owners.items()):
            if files.intersection(changed):
                affected.append(cid)
        known_files = {f for files in owners.values() for f in files}
        for p in changed:
            if p not in known_files and classes.get(p) in ("CODE", "UNKNOWN"):
                forced.append(f"UNMAPPED_INPUT:{p}")
        if total_cases and (len(affected) / total_cases) > float(
                request.get("wide_closure_threshold", WIDE_CLOSURE_THRESHOLD)):
            forced.append("WIDE_CLOSURE")
    if request.get("closure_size") is not None and total_cases:
        try:
            if float(request["closure_size"]) / total_cases > WIDE_CLOSURE_THRESHOLD:
                forced.append("WIDE_CLOSURE")
        except Exception:  # noqa: BLE001
            forced.append("WIDE_CLOSURE")

    # Proposed tier (without shadow)
    if forced:
        proposed_tier = "FULL"
    elif all(classes.get(p) in ("DOC_GOVERNED", "DOC_PROSE") for p in changed):
        proposed_tier = "LIGHT"
    elif all(classes.get(p) == "DERIVED_EVIDENCE" for p in changed):
        proposed_tier = "EVIDENCE"
    elif all(classes.get(p) in ("CODE",) for p in changed) and affected:
        proposed_tier = "AFFECTED"
    else:
        proposed_tier = "FULL"
        if not forced:
            forced.append("UNCLASSIFIED_CHANGE")
    reasons = sorted(set(forced)) if forced else [f"TIER_{proposed_tier}"]
    if proposed_tier == "LIGHT":
        reasons.append("GOVERNED_DOC_FRESH_FSAR_STILL_REQUIRED")
    if proposed_tier == "AFFECTED":
        reasons.append("MAPPED_CODE_AFFECTED_CLOSURE")
    if proposed_tier == "EVIDENCE":
        reasons.append("DERIVED_EVIDENCE_REBUILD")

    all_cases = sorted(owners)
    proposed_subset = all_cases if proposed_tier == "FULL" else sorted(affected)
    proposed_excluded = [
        {"id": cid, "reason": "not_in_affected_closure"}
        for cid in all_cases if cid not in set(proposed_subset)
    ]
    excluded = list(proposed_excluded)
    activation = request.get("activation_receipt")
    activation_ok = (isinstance(activation, dict)
                     and activation.get("decision") == "ACCEPT"
                     and verify_sealed_receipt(activation)
                     and activation.get("sealed") is True)
    if mode == "shadow":
        executed_tier = "FULL"
        shadow_executed = True
        selected = all_cases
        excluded = list(proposed_excluded)
        if proposed_tier != "FULL":
            reasons.append("SHADOW_FULL_EXECUTED")
    else:
        shadow_executed = False
        if request.get("cache_hit") is True and proposed_tier != "FULL" and not activation_ok:
            executed_tier = "FULL"
            selected = all_cases
            excluded = []
            reasons.append("ACTIVATION_PREDICATE_REQUIRED")
        elif proposed_tier != "FULL" and not activation_ok:
            executed_tier = "FULL"
            selected = all_cases
            excluded = []
            reasons.append("ACTIVATION_PREDICATE_REQUIRED")
        else:
            executed_tier = proposed_tier
            selected = proposed_subset
    decision = {
        "schema": "aes.gate_decision.v1",
        "tier": executed_tier,
        "proposed_tier": proposed_tier,
        "reason": reasons[0] if reasons else "FULL_BACKSTOP",
        "reason_codes": sorted(set(reasons)),
        "forced_full_reasons": sorted(set(forced)),
        "mode": mode,
        "shadow_mode": mode == "shadow",
        "shadow_full_executed": shadow_executed,
        "shadow_full_executed_checks": all_cases if shadow_executed else [],
        "selected_checks": selected,
        "proposed_subset": proposed_subset,
        "excluded_checks": excluded,
        "proposed_excluded_checks": proposed_excluded,
        "fresh_fsar_required": True,
        "fsar_note": "governed subject change requires fresh independent FSAR; LIGHT only avoids heavy deterministic reruns",
        "cache_hit_ignored_for_shadow": bool(request.get("cache_hit") is True and mode == "shadow"),
        "classes": classes,
        "activation": activation if activation_ok else
        {"decision": "HOLD", "sealed": False, "reason": "ACTIVATION_PREDICATE_NOT_ACCEPTED"},
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(decision)


def shadow_compare(proposal: dict, full_run: dict) -> dict:
    """Compare proposed subset against a real FULL run; per-severity FNs."""
    if not isinstance(proposal, dict) or not isinstance(full_run, dict):
        raise TypeError("proposal and full_run must be dicts")
    proposed = set(proposal.get("proposed_subset") or [])
    failed = full_run.get("failed_checks") or []
    disagreements: dict[str, list[dict]] = {"high": [], "medium": [], "low": []}
    totals: dict[str, int] = {"high": 0, "medium": 0, "low": 0}
    for item in failed:
        if not isinstance(item, dict):
            continue
        severity = str(item.get("severity") or "unknown").lower()
        if severity not in totals:
            totals[severity] = 0
            disagreements.setdefault(severity, [])
        totals[severity] += 1
        cid = item.get("id")
        if cid not in proposed:
            disagreements[severity].append({"id": cid, "severity": severity})
    fn_counts = {sev: len(items) for sev, items in disagreements.items()}
    fn_rates = {
        sev: (fn_counts[sev] / totals[sev]) if totals.get(sev) else None
        for sev in disagreements
    }
    unresolved = sum(fn_counts.values())
    result = {
        "schema": "aes.shadow_comparison.v1",
        "proposed_tier": proposal.get("proposed_tier", proposal.get("tier")),
        "shadow_full_executed": True,
        "sample": True,
        "disagreements_by_severity": disagreements,
        "false_negative_count_by_severity": fn_counts,
        "false_negative_rate_by_severity": fn_rates,
        "high_severity_false_negative": fn_counts.get("high", 0) > 0,
        "unresolved_disagreement": unresolved,
        "regression_required": fn_counts.get("high", 0) > 0,
        "force_full": fn_counts.get("high", 0) > 0,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(result)


def activation_predicate(policy_activation_model: dict, evidence: dict, *,
                         class_id: str) -> dict:
    """Sealed per-class activation predicate; uncalibrated thresholds HOLD."""
    if not isinstance(policy_activation_model, dict):
        return {"decision": "HOLD", "sealed": True, "reason": "ACTIVATION_MODEL_MISSING",
                "pending_g0_params": [], "reasons": ["ACTIVATION_MODEL_MISSING"],
                "class_id": class_id, "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False}
    if not isinstance(evidence, dict) or evidence.get("sealed") is not True:
        return {"decision": "HOLD", "sealed": False, "reason": "EVIDENCE_NOT_SEALED",
                "pending_g0_params": [], "reasons": ["EVIDENCE_NOT_SEALED"],
                "class_id": class_id, "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False}
    fixed = policy_activation_model.get("fixed_safety_invariants") or {}
    thresholds = policy_activation_model.get("tunable_thresholds") or {}
    reasons: list[str] = []
    pending: list[str] = []
    # Fixed safety invariants (never tunable)
    if evidence.get("high_severity_false_negative", 1) != fixed.get("high_severity_false_negative", 0):
        reasons.append("HIGH_SEVERITY_FALSE_NEGATIVE_NONZERO")
    if evidence.get("high_severity_false_allow", 1) != fixed.get("high_severity_false_allow", 0):
        reasons.append("HIGH_SEVERITY_FALSE_ALLOW_NONZERO")
    replay_percent = evidence.get("historical_high_risk_replay_percent")
    required_replay = fixed.get("historical_high_risk_replay_percent", 100)
    if replay_percent is None:
        reasons.append("HISTORICAL_REPLAY_UNMEASURED")
    elif replay_percent < required_replay:
        reasons.append("HISTORICAL_REPLAY_RECALL_BELOW_INVARIANT")
    unresolved = evidence.get("unexplained_shadow_disagreement")
    if unresolved is None:
        reasons.append("SHADOW_DISAGREEMENT_UNMEASURED")
    elif unresolved != fixed.get("unexplained_shadow_disagreement", 0):
        reasons.append("UNEXPLAINED_SHADOW_DISAGREEMENT_NONZERO")
    # Tunable thresholds remain null/PENDING_G0 until G0 calibration.
    calibration = policy_activation_model.get("calibration") or {}
    if calibration.get("values_adopted") is not True:
        pending.append("calibration.values_adopted")
    for key in ("sample_count", "release_cycles", "unexplained_shadow_disagreements"):
        val = thresholds.get(key)
        if val is None or val == "PENDING_G0" or isinstance(val, bool):
            pending.append(f"tunable_thresholds.{key}")
    if pending:
        reasons.append("THRESHOLDS_NULL_PENDING_G0")
    if thresholds.get("sample_count") is not None and evidence.get("samples") is not None:
        if evidence.get("samples", 0) < thresholds.get("sample_count"):
            reasons.append("SHADOW_SAMPLES_BELOW_THRESHOLD")
    if thresholds.get("release_cycles") is not None and evidence.get("release_cycles") is not None:
        if evidence.get("release_cycles", 0) < thresholds.get("release_cycles"):
            reasons.append("RELEASE_CYCLES_BELOW_THRESHOLD")
    decision = "ACCEPT" if not reasons else "HOLD"
    out = {
        "schema": "aes.per_class_activation_predicate.v1",
        "class_id": class_id,
        "decision": decision,
        "sealed": True,
        "reason": reasons[0] if reasons else "SAFETY_INVARIANTS_AND_THRESHOLDS_SATISFIED",
        "reasons": sorted(set(reasons)),
        "pending_g0_params": sorted(set(pending)),
        "fixed_safety_invariants": fixed,
        "tunable_thresholds": thresholds,
        "evidence_digest": canonical_digest(evidence),
        "policy_model_digest": canonical_digest(policy_activation_model),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(out)


SEALED_SAFETY_INVARIANTS = {
    "high_severity_false_allow": 0,
    "high_severity_false_negative": 0,
    "historical_high_risk_replay_percent": 100,
    "unexplained_shadow_disagreement": 0,
}
SHADOW_CLASSES = ("LIGHT", "EVIDENCE", "AFFECTED")
SHADOW_POLICY_CLASSES = ("PDP",)


def validate_activation_model(model: dict) -> list[str]:
    """Closed validation of activation_model tunables and fixed invariants."""
    errors: list[str] = []
    if not isinstance(model, dict):
        return ["ACTIVATION_MODEL_NOT_OBJECT"]
    fixed = model.get("fixed_safety_invariants")
    if not isinstance(fixed, dict):
        errors.append("FIXED_SAFETY_INVARIANTS_MISSING")
    else:
        for key, want in SEALED_SAFETY_INVARIANTS.items():
            if fixed.get(key) != want or isinstance(fixed.get(key), bool):
                errors.append(f"SAFETY_INVARIANT_WEAKENED:{key}")
    thresholds = model.get("tunable_thresholds")
    if not isinstance(thresholds, dict):
        errors.append("TUNABLE_THRESHOLDS_MISSING")
        return sorted(set(errors))
    calibration = model.get("calibration") or {}
    adopted = calibration.get("values_adopted") is True
    for key, val in sorted(thresholds.items()):
        if val is None or val == "PENDING_G0":
            continue
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            errors.append(f"UNMEASURED_THRESHOLD_INVALID:{key}")
        elif not adopted:
            errors.append(f"UNMEASURED_THRESHOLD_FILLED:{key}")
        elif not isinstance(calibration.get("source_receipt_digest"), str) \
                or len(calibration.get("source_receipt_digest", "")) != 64:
            errors.append(f"CALIBRATION_RECEIPT_MISSING:{key}")
    return sorted(set(errors))


def validate_shadow_flags(flags: dict, *, calibrated_classes: set[str] | None = None) -> list[str]:
    """Per-class shadow flags only; no single flag may control another class."""
    errors: list[str] = []
    if not isinstance(flags, dict):
        return ["SHADOW_FLAGS_NOT_OBJECT"]
    calibrated = set(calibrated_classes or ())
    for forbidden in ("all", "global", "unified", "master", "any"):
        if forbidden in flags:
            errors.append(f"AGGREGATE_SHADOW_FLAG_REJECTED:{forbidden}")
    for cls in SHADOW_CLASSES:
        if cls not in flags:
            errors.append(f"PER_CLASS_FLAG_MISSING:{cls}")
            continue
        if not isinstance(flags[cls], bool):
            errors.append(f"PER_CLASS_FLAG_INVALID:{cls}")
        elif flags[cls] is True and cls not in calibrated:
            errors.append(f"PER_CLASS_FLAG_UNSEALED:{cls}")
    unknown = sorted(set(flags) - set(SHADOW_CLASSES) - set(SHADOW_POLICY_CLASSES)
                     - {"all", "global", "unified", "master", "any"})
    if unknown:
        errors.append(f"UNKNOWN_SHADOW_FLAG:{unknown[0]}")
    return sorted(set(errors))


def calibrate_shadow(samples: list[dict], *, activation_model: dict,
                     class_id: str = "AFFECTED",
                     replay_recall: float | None = None) -> dict:
    """Aggregate shadow samples and evaluate the sealed activation predicate."""
    tier_disagreements: dict[str, dict[str, int]] = {}
    sample_receipts: list[dict] = []
    high_fn = 0
    total_failed = 0
    false_negatives = 0
    full_failures_by_severity: dict[str, int] = {"high": 0, "medium": 0, "low": 0}
    for sample in samples or []:
        comparison = shadow_compare(sample.get("proposal") or {},
                                    sample.get("full_run") or {})
        tier = str(comparison.get("proposed_tier") or "FULL")
        bucket = tier_disagreements.setdefault(tier, {"high": 0, "medium": 0, "low": 0})
        for sev, cnt in comparison["false_negative_count_by_severity"].items():
            bucket[sev] = bucket.get(sev, 0) + cnt
        high_fn += comparison["false_negative_count_by_severity"].get("high", 0)
        false_negatives += comparison.get("unresolved_disagreement", 0)
        for item in (sample.get("full_run") or {}).get("failed_checks") or []:
            sev = str(item.get("severity") or "low").lower()
            full_failures_by_severity[sev] = full_failures_by_severity.get(sev, 0) + 1
            total_failed += 1
        sample_receipts.append({
            "proposed_tier": tier,
            "comparison_digest": comparison["receipt_digest"],
            "comparison": comparison,
            "false_negative_count_by_severity": comparison["false_negative_count_by_severity"],
            "unresolved_disagreement": comparison["unresolved_disagreement"],
            "full_failure_counts_by_severity": comparison["false_negative_count_by_severity"],
        })
    sample_count = len(samples or [])
    severity_total = sum(full_failures_by_severity.values())
    fn_rate = (false_negatives / severity_total) if severity_total else None
    high_rate = (high_fn / full_failures_by_severity["high"]) \
        if full_failures_by_severity.get("high") else 0.0 if sample_count else None
    measured_replay = replay_recall if replay_recall is not None else (
        1.0 if (sample_count and high_fn == 0) else (0.0 if sample_count else None))
    evidence = {
        "sealed": True,
        "samples": sample_count,
        "release_cycles": None,
        "high_severity_false_negative": high_fn,
        "high_severity_false_allow": 0,
        "historical_high_risk_replay_percent": (
            measured_replay * 100.0 if measured_replay is not None else None),
        "unexplained_shadow_disagreement": false_negatives,
        "high_severity_false_negative_rate": high_rate,
        "shadow_full_false_negative_rate": fn_rate,
    }
    activation = activation_predicate(activation_model, evidence, class_id=class_id)
    report = {
        "schema": "aes.shadow_calibration.v1",
        "shadow_samples": sample_count,
        "per_tier_disagreements_by_severity": tier_disagreements,
        "sample_receipts": sample_receipts,
        "sample_receipts_count": len(sample_receipts),
        "total_full_failures": total_failed,
        "high_severity_false_negative": high_fn,
        "false_negative_total": false_negatives,
        "full_failures_by_severity": full_failures_by_severity,
        "shadow_full_false_negative_rate": fn_rate,
        "high_severity_replay_recall": measured_replay,
        "force_full": high_fn > 0,
        "regression_required": high_fn > 0,
        "activation": activation,
        "decision": "SHADOW" if (activation["decision"] != "ACCEPT" or high_fn > 0) else "PROMOTABLE",
        "shadow_always_runs_full": True,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(report)
