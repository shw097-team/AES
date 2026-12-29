#!/usr/bin/env python3
"""Fail-closed promotion verifier and planner (no secrets, no protection stop).

This tool is deployment preparation for an isolated authorized management
surface.  It never calls GitHub, never reads credentials, never disables a
ruleset and never writes a protected ref.  It accepts a JSON record describing
the candidate, qualification, ruleset, main ref and required check, then emits
GO/NO_GO plus a safe plan.

Two phases exist and are never interchangeable (CR-QUALIFICATION-PHASE-CONTRACT,
2026-12-10).  ``phase: PREFLIGHT`` proves only what can exist before the
``pa-ase/qualified`` check is published (ruleset, ancestry, frozen scope,
artifacts, method, freshness) and must not claim a check success.  ``phase:
FINAL`` (or no phase) is the real promotion readiness: it needs a PRE_CHECK
release gate for the exact subject plus an enforced, successful, dedicated-App
check.  The chain therefore terminates: PREFLIGHT -> gate(PRE_CHECK) -> check
-> FINAL promotion, instead of the gate and the promotion requiring each other.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
EXACT_SCOPE = re.compile(r"^product-[a-z0-9][a-z0-9._-]*$")
SAFE_METHODS = {"protected-workflow-pr-merge", "approved-fast-forward"}
# CTRL01:G10 binds the promotion to the artifacts of the run it describes.
# Naming the frozen set means a record cannot omit one of them (or rename it)
# and still read as ready.
REQUIRED_ARTIFACTS = ("candidate-result", "product-subject", "attested-result")


def _hex(value, length, field, reasons):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{%d}" % length, value):
        reasons.append(f"BAD_{field.upper()}")


def _policy_digest(policy: dict) -> str:
    return hashlib.sha256(json.dumps(
        policy, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")).hexdigest()


def verify(doc: dict, release_gate: dict | None = None,
           require_release_gate: bool = True,
           policy: dict | None = None) -> dict:
    """Fail-closed promotion verdict.

    ``require_release_gate`` defaults to True: the formal entry always needs an
    ADMIT gate for the exact candidate.  ``--planning`` in the CLI is the only
    way to evaluate without a gate, and its result is explicitly marked
    non-formal / non-promotable.
    """
    reasons: list[str] = []
    q = doc.get("qualification") or {}
    ps = q.get("product_subject") or {}
    candidate = doc.get("candidate_sha")
    run_id = doc.get("run_id")
    attempt = doc.get("attempt")
    declared_phase = doc.get("phase")
    if declared_phase not in (None, "PREFLIGHT", "FINAL"):
        reasons.append("PHASE_UNKNOWN")
    preflight = declared_phase == "PREFLIGHT"

    admitted_policy = isinstance(policy, dict) and \
        policy.get("kind") == "PAASES_RELEASE_POLICY"
    if not admitted_policy:
        reasons.append("POLICY_MISSING")
    full_scope = policy.get("full_prequal_scope") if admitted_policy else None
    full_cases = policy.get("full_prequal_cases") if admitted_policy else None
    publisher_app = policy.get("publisher_app_id") if admitted_policy else None
    policy_pin = _policy_digest(policy) if admitted_policy else None

    if preflight:
        # A preflight is the *input* of the release gate, so it can depend on
        # neither the gate nor the check the gate is used to create.
        if release_gate is not None:
            reasons.append("PREFLIGHT_TAKES_NO_GATE")
        if require_release_gate:
            reasons.append("PREFLIGHT_IS_NOT_FORMAL")
        claimed = doc.get("required_check") or {}
        if claimed.get("enforced") is True or claimed.get("conclusion") is not None:
            reasons.append("PREFLIGHT_CLAIMS_CHECK")
        if claimed.get("name") not in (None, "pa-ase/qualified"):
            reasons.append("REQUIRED_CHECK_NAME")
        if doc.get("expected_qualification_verdict", "PASS") != "PASS":
            reasons.append("EXPECTED_QUALIFICATION_NOT_PASS")
        scope = str(doc.get("approved_scope") or "")
        approved_scope = doc.get("approved_scope")
        details = doc.get("expected_case_details") or {}
        if not isinstance(details, dict) or not details:
            reasons.append("CASE_SET_NOT_FULL_PREQUAL")
    else:
        if q.get("verdict") != "PASS":
            reasons.append("QUALIFICATION_NOT_PASS")
        scope = str(q.get("scope") or "")
        approved_scope = doc.get("approved_scope")
        details = ps.get("case_details") or {}
        if ps.get("required") is not True or ps.get("ok") is not True or ps.get("required_checks_ok") is not True:
            reasons.append("PRODUCT_SUBJECT_NOT_OK")
        if q.get("run_id") != run_id or q.get("attempt") != attempt:
            reasons.append("RUN_ID_MISMATCH")
        if not isinstance(run_id, int) or isinstance(run_id, bool):
            reasons.append("RUN_ID_MISSING")
        if not isinstance(attempt, int) or isinstance(attempt, bool):
            reasons.append("ATTEMPT_MISSING")
        if q.get("candidate_sha") != candidate:
            reasons.append("CANDIDATE_MISMATCH")

    # Exact equality against the frozen approved scope: no prefix, wildcard or
    # caller-inferred scope may stand in for the approved one (r2 §5.7.2).
    if not isinstance(approved_scope, str) or not EXACT_SCOPE.match(approved_scope):
        reasons.append("SCOPE_NOT_FROZEN")
    if not isinstance(full_scope, str) or approved_scope != full_scope:
        reasons.append("SCOPE_NOT_FULL_PREQUAL")
    if scope != approved_scope:
        reasons.append("SCOPE_MISMATCH")
    _hex(candidate, 40, "candidate_sha", reasons)
    if not isinstance(full_cases, int) or isinstance(full_cases, bool) or full_cases <= 0:
        reasons.append("FULL_PREQUAL_CASES_NOT_FROZEN")
    elif not isinstance(details, dict) or len(details) != full_cases:
        reasons.append("CASE_SET_NOT_FULL_PREQUAL")
    elif any(value not in ("ACCEPTED", "PASS") for value in details.values()):
        reasons.append("CASE_NOT_ACCEPTED")
    exact_digest = policy.get("full_prequal_case_set_sha256") if admitted_policy else None
    if admitted_policy:
        # Counting 291 cases proves nothing about which 291 they are.  A policy
        # that has not frozen the approved union digest cannot back a GO (F08).
        if not isinstance(exact_digest, str) or not HEX64.match(exact_digest):
            reasons.append("CASE_SET_NOT_PINNED")
        elif isinstance(details, dict) and details:
            got = hashlib.sha256(json.dumps(sorted(details.keys()), ensure_ascii=False,
                                            separators=(",", ":")).encode("utf-8")).hexdigest()
            if got != exact_digest:
                reasons.append("CASE_SET_NOT_FROZEN")

    artifacts = doc.get("artifacts") or {}
    if not artifacts:
        reasons.append("ARTIFACTS_MISSING")
    elif not isinstance(artifacts, dict):
        reasons.append("ARTIFACTS_MALFORMED")
    else:
        for name, value in artifacts.items():
            _hex(value, 64, f"artifact_{name}", reasons)
        for name in REQUIRED_ARTIFACTS:
            if name not in artifacts:
                reasons.append(f"ARTIFACT_MISSING:{name}")

    ruleset = doc.get("ruleset") or {}
    if ruleset.get("enforcement") != "active":
        reasons.append("RULESET_NOT_ACTIVE")
    if ruleset.get("bypass_actors"):
        reasons.append("BYPASS_ACTORS_PRESENT")
    if not ruleset.get("id"):
        reasons.append("RULESET_ID_MISSING")

    main = doc.get("main") or {}
    _hex(main.get("current_sha"), 40, "main_current_sha", reasons)
    if main.get("ancestor") is not True:
        reasons.append("CANDIDATE_NOT_ANCESTOR")
    if main.get("default_branch") != "main":
        reasons.append("DEFAULT_BRANCH_NOT_MAIN")

    check = doc.get("required_check") or {}
    if not preflight:
        if check.get("name") != "pa-ase/qualified":
            reasons.append("REQUIRED_CHECK_NAME")
        if check.get("enforced") is not True:
            reasons.append("REQUIRED_CHECK_NOT_ENFORCED")
        if check.get("conclusion") != "success":
            reasons.append("REQUIRED_CHECK_NOT_SUCCESS")
        if check.get("subject_sha") != candidate:
            reasons.append("REQUIRED_CHECK_SUBJECT")
        if check.get("source") != "trusted":
            reasons.append("REQUIRED_CHECK_SOURCE")
        if not isinstance(publisher_app, int) or isinstance(publisher_app, bool) \
                or publisher_app <= 0:
            reasons.append("PUBLISHER_APP_NOT_FROZEN")
        elif check.get("app_id") != publisher_app:
            reasons.append("REQUIRED_CHECK_APP")

    method = doc.get("method")
    if method not in SAFE_METHODS:
        reasons.append("UNSAFE_METHOD")

    fresh = doc.get("fresh_seconds")
    if not isinstance(fresh, int) or fresh < 0 or fresh > 7 * 24 * 3600:
        reasons.append("STALE_OR_UNKNOWN_FRESHNESS")

    if not preflight:
        if require_release_gate and release_gate is None:
            reasons.append("RELEASE_GATE_MISSING")
        if release_gate is not None:
            if release_gate.get("subject") != candidate:
                reasons.append("RELEASE_GATE_SUBJECT")
            if release_gate.get("verdict") != "ADMIT" or release_gate.get("releasable") is not True:
                reasons.append("RELEASE_GATE_NOT_ADMIT")
            # A FINAL promotion may only stand on the PRE_CHECK gate the check
            # was itself built from (never on a gate that required the check).
            if release_gate.get("phase") != "PRE_CHECK":
                reasons.append("RELEASE_GATE_PHASE")
            if policy_pin is not None and release_gate.get("policy_sha256") != policy_pin:
                reasons.append("RELEASE_GATE_POLICY")
            if release_gate.get("scope") != approved_scope:
                reasons.append("RELEASE_GATE_SCOPE")

    formal = bool(require_release_gate) and not preflight
    admitted = not reasons
    return {
        "schema_version": 1,
        "kind": "PROMOTE_SAFE_VERDICT",
        "phase": "PREFLIGHT" if preflight else "FINAL",
        "candidate_sha": candidate,
        "run_id": run_id,
        "attempt": attempt,
        "approved_scope": approved_scope,
        "scope": scope or None,
        "policy_sha256": policy_pin,
        "formal": formal,
        "promotable": bool(formal and admitted),
        "verdict": ("PREFLIGHT_READY" if preflight else "GO") if admitted else "NO_GO",
        "reasons": sorted(set(reasons)),
        "release_gate_required": formal,
        "release_gate_checked": release_gate is not None,
        "no_protection_stop": True,
    }


def plan(doc: dict, verdict: dict) -> dict:
    return {
        "schema_version": 1,
        "kind": "PROMOTE_SAFE_PLAN",
        "verdict": verdict["verdict"],
        "steps": [
            "Freeze old/new trust SHA, candidate SHA, run/attempt, artifact digests and expected scope.",
            "Independent authorized management surface reads current ruleset, environment reviewers and main ref.",
            "Use only a fixed trusted program with the candidate as data; never disable/downgrade the ruleset.",
            "Require the platform pa-ase/qualified check on the exact subject/merge SHA from a trusted source.",
            "Promote only if verify() returns GO; keep old main SHA and LKG for rollback.",
            "Read back main, ruleset, required check, trust-root and LKG; record APPLIED/NO_GO.",
        ],
        "forbidden": [
            "disable or downgrade a ruleset",
            "force-push or overwrite protected refs",
            "use Maker self-hash, latest run, or CI SUCCESS as a substitute",
            "execute the historical promote.py stop-protection path",
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--release-gate")
    ap.add_argument("--policy")
    ap.add_argument("--planning", action="store_true",
                    help="non-formal plan check; result is never promotable")
    args = ap.parse_args()
    doc = json.loads(Path(args.input).read_text(encoding="utf-8"))
    gate = (json.loads(Path(args.release_gate).read_text(encoding="utf-8"))
            if args.release_gate else None)
    policy = (json.loads(Path(args.policy).read_text(encoding="utf-8"))
              if args.policy else None)
    verdict = verify(doc, gate, require_release_gate=not args.planning,
                     policy=policy)
    out = {"verdict": verdict, "plan": plan(doc, verdict)}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False))
    return 0 if verdict["promotable"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
