#!/usr/bin/env python3
"""Executable research prototype for AES engineering convergence.

This file is deliberately isolated under the research run directory. It does
not import or modify the AES runtime. It makes the proposed contracts
falsifiable: change tiering, dependency-closure selection, content-addressed
receipt reuse, same-family escalation, finding reconciliation, claim gating,
and protected severity floors.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any, Mapping, Sequence

POLICY_VERSION = "aes-convergence-policy-v1"

TEXT_SUFFIXES = {
    ".md", ".txt", ".json", ".jsonl", ".tsv", ".csv", ".yaml", ".yml",
    ".py", ".ps1", ".sh", ".toml", ".ini", ".cfg", ".xml", ".html",
}
PROTECTED_KINDS = {
    "SECURITY", "EVIDENCE_FORGERY", "SCOPE_DRIFT", "CLAIM_BEFORE_EVIDENCE",
    "CREDENTIAL_EXPOSURE", "HISTORICAL_REWRITE",
}
TERMINAL_DISPOSITIONS = {"FIXED", "DEFERRED_OWNER", "NOT_APPLICABLE", "DUPLICATE"}


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def normalize_bytes(path: str, value: bytes) -> bytes:
    """Normalize text line endings and UTF-8 BOM; keep binary bytes exact."""
    suffix = PurePosixPath(path.replace("\\", "/")).suffix.lower()
    if suffix not in TEXT_SUFFIXES:
        return value
    if value.startswith(b"\xef\xbb\xbf"):
        value = value[3:]
    return value.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def raw_digest(value: bytes | str) -> str:
    """Exact-byte authority digest; never normalize."""
    raw = value.encode("utf-8") if isinstance(value, str) else value
    return hashlib.sha256(raw).hexdigest()


def semantic_digest(path: str, value: bytes | str) -> str:
    """Non-authoritative optional index digest with text line-ending/BOM normalization."""
    raw = value.encode("utf-8") if isinstance(value, str) else value
    return hashlib.sha256(normalize_bytes(path, raw)).hexdigest()


def classify_path(path: str) -> str:
    p = path.replace("\\", "/")
    low = p.lower()
    if p.startswith("AMBP/") and any(x in p for x in (
        "oracle-lock", "scope.json", "OWNER-", "CR-REGISTER", "acceptance/",
    )):
        return "CONTRACT"
    if p.startswith("core/") or p.startswith(".github/workflows/") and p.endswith((".yml", ".yaml")):
        return "CONTRACT"
    if p.startswith("src/") or p.startswith("scripts/"):
        return "CODE"
    if p.startswith("tests/") or p.startswith("v1/tests/"):
        return "CODE"
    if p.startswith("evidence/") or p.startswith("release/") or p.startswith("plugin-dist/"):
        return "DERIVED"
    if low.endswith((".md", ".txt")) and "/" not in p:
        return "DOC_PROSE"
    if low.endswith((".md", ".txt")):
        return "DOC_PROSE"
    if any(token in low for token in ("secret", "credential", "auth", "trust")):
        return "SECURITY"
    return "UNKNOWN"


def is_critical_path(path: str) -> bool:
    p = path.replace("\\", "/")
    exact = {
        "AMBP/r20/full_scope/oracle-lock.json",
        "AMBP/r20/full_scope/scope.json",
        "core/AES.lock.json",
        "core/profiles/aes-joint.json",
        "src/aes/full_scope.py",
        "src/aes/release_gate_r16.py",
        "scripts/full_scope_gate.py",
        "scripts/release_gate_r16.py",
        "scripts/secret_scan.py",
    }
    return p in exact or p.startswith("AMBP/r20/governance/")


@dataclass(frozen=True)
class CheckSpec:
    check_id: str
    kind: str
    inputs: tuple[str, ...]
    command: str
    deterministic: bool = True
    fresh_required: bool = False
    version: str = "1"
    oracle_digest: str = ""
    assertion_digest: str = ""
    fixture_digest: str = ""
    helper_digest: str = ""


@dataclass(frozen=True)
class GateContext:
    scope_digest: str = "scope-fixture-v1"
    policy_digest: str = POLICY_VERSION
    toolchain_digest: str = "toolchain-fixture-v1"
    runner_digest: str = "runner-fixture-v1"
    platform: str = "test-platform"
    python_digest: str = "python-fixture-v1"
    dependency_digest: str = "deps-fixture-v1"
    env_flags: str = "PYTHONDONTWRITEBYTECODE=1"
    oracle_digest: str = "oracle-fixture-v1"
    fixture_digest: str = "fixture-fixture-v1"
    helper_digest: str = "helper-fixture-v1"


@dataclass
class Receipt:
    check_id: str
    cache_key: str
    status: str
    policy_version: str = POLICY_VERSION
    claim_ceiling: str = "TEST_ENV_ONLY"
    details: dict[str, Any] = field(default_factory=dict)


def cache_key(
    check: CheckSpec,
    files: Mapping[str, bytes | str],
    policy_version: str,
    context: GateContext,
) -> str:
    """Authority key: exact raw bytes plus all execution-contract closures."""
    input_raw = {p.replace("\\", "/"): raw_digest(files[p]) for p in check.inputs}
    input_semantic = {p.replace("\\", "/"): semantic_digest(p, files[p]) for p in check.inputs}
    payload = {
        "schema": "aes.check_cache_key.v2",
        "policy_version": policy_version,
        "check_id": check.check_id,
        "check_kind": check.kind,
        "check_version": check.version,
        "command": check.command,
        "input_raw_digests": input_raw,
        "input_semantic_digests": input_semantic,
        "oracle_digest": check.oracle_digest or context.oracle_digest,
        "assertion_digest": check.assertion_digest,
        "fixture_digest": check.fixture_digest or context.fixture_digest,
        "helper_digest": check.helper_digest or context.helper_digest,
        "scope_digest": context.scope_digest,
        "policy_digest": context.policy_digest,
        "toolchain_digest": context.toolchain_digest,
        "runner_digest": context.runner_digest,
        "platform": context.platform,
        "python_digest": context.python_digest,
        "dependency_digest": context.dependency_digest,
        "env_flags": context.env_flags,
    }
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def semantic_index_key(check: CheckSpec, files: Mapping[str, bytes | str]) -> str:
    """Optional non-authoritative lookup only; never sufficient for reuse."""
    payload = {
        "schema": "aes.check_semantic_index.v1",
        "check_id": check.check_id,
        "input_semantic_digests": {
            p.replace("\\", "/"): semantic_digest(p, files[p]) for p in check.inputs
        },
    }
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def raw_pin_matches(files: Mapping[str, bytes | str], path: str, expected_sha256: str) -> bool:
    return path in files and raw_digest(files[path]) == expected_sha256


def _independent_fsar_check(files: Mapping[str, bytes | str]) -> CheckSpec:
    return CheckSpec(
        check_id="fsar.independent",
        kind="INDEPENDENT_REVIEW",
        inputs=tuple(sorted(files)),
        command="fresh independent FSAR bound to subject_digest",
        deterministic=False,
        fresh_required=True,
    )


def _docs_checks(files: Mapping[str, bytes | str]) -> list[CheckSpec]:
    docs = tuple(sorted(p for p in files if classify_path(p) == "DOC_PROSE"))
    return [CheckSpec(
        check_id="docs.links_and_claims",
        kind="DETERMINISTIC_LIGHT",
        inputs=docs,
        command="python -B scripts/check_docs_claims.py",
    )]


def _contract_and_security_checks(files: Mapping[str, bytes | str]) -> list[CheckSpec]:
    contracts = tuple(sorted(
        p for p in files
        if classify_path(p) in {"CONTRACT", "SECURITY"} or is_critical_path(p)
    ))
    all_paths = tuple(sorted(files))
    return [
        CheckSpec(
            check_id="contract.invariants",
            kind="DETERMINISTIC_CONTRACT",
            inputs=contracts or all_paths,
            command="python -B AMBP/r20/validation/validate_r20.py --root .",
        ),
        CheckSpec(
            check_id="security.secret_scan",
            kind="DETERMINISTIC_SECURITY",
            inputs=all_paths,
            command="python -B scripts/secret_scan.py",
        ),
        _independent_fsar_check(files),
    ]


def plan_gate(
    files: Mapping[str, bytes | str],
    changed_paths: Sequence[str],
    test_inputs: Mapping[str, Sequence[str]],
    *,
    explicit_classes: Mapping[str, str] | None = None,
    cached_receipts: Mapping[str, Receipt] | None = None,
    policy_version: str = POLICY_VERSION,
    full_scope_requested: bool = False,
    context: GateContext | None = None,
) -> dict[str, Any]:
    """Route a change to a minimal safe gate and identify reusable receipts."""
    explicit_classes = explicit_classes or {}
    cached_receipts = cached_receipts or {}
    context = context or GateContext()
    changed = sorted({p.replace("\\", "/") for p in changed_paths})
    if not changed:
        raise ValueError("changed_paths must not be empty")
    missing = [p for p in changed if p not in files]
    if missing:
        raise KeyError(f"changed files missing from snapshot: {missing}")
    classes = {p: explicit_classes.get(p, classify_path(p)) for p in changed}
    reasons: list[str] = []

    forced = full_scope_requested or any(is_critical_path(p) for p in changed)
    if forced:
        reasons.append("CRITICAL_OR_FULL_SCOPE_REQUESTED")
    if any(c in {"CONTRACT", "SECURITY", "UNKNOWN", "RELEASE"} for c in classes.values()):
        forced = True
        reasons.append("CONTRACT_SECURITY_UNKNOWN_OR_RELEASE")

    all_tests = {}
    for tid, ps in test_inputs.items():
        test_path = tid if tid in files else None
        assertion_digest = raw_digest(files[test_path]) if test_path else raw_digest(tid)
        all_tests[tid] = CheckSpec(
            check_id=f"test::{tid}",
            kind="DETERMINISTIC_TEST",
            inputs=tuple(sorted(ps)),
            command=f"pytest {tid}",
            oracle_digest=context.oracle_digest,
            assertion_digest=assertion_digest,
            fixture_digest=context.fixture_digest,
            helper_digest=context.helper_digest,
        )

    if forced:
        tier = "RELEASE_FULL" if "RELEASE" in classes.values() else "FULL_SAFE"
        selected = list(all_tests.values()) + _contract_and_security_checks(files)
        if tier == "RELEASE_FULL":
            selected.append(CheckSpec(
                check_id="release.gate",
                kind="RELEASE_SEAL",
                inputs=tuple(sorted(files)),
                command="python -B scripts/release_gate_r16.py --claim-release",
                deterministic=False,
                fresh_required=True,
            ))
    elif all(c in {"DOC_PROSE"} for c in classes.values()):
        tier = "LIGHT"
        selected = _docs_checks(files) + [_independent_fsar_check(files)]
    elif all(c in {"DERIVED"} for c in classes.values()):
        tier = "EVIDENCE"
        selected = _docs_checks(files) + _contract_and_security_checks(files)[:1] + [_independent_fsar_check(files)]
        reasons.append("DERIVED_ONLY_REBUILD_AND_PROVENANCE")
    elif all(c in {"CODE", "DOC_PROSE", "DERIVED"} for c in classes.values()) and any(
        c == "CODE" for c in classes.values()
    ):
        tier = "AFFECTED"
        selected_tests: set[str] = set()
        unknown_coverage = False
        for p, cls in classes.items():
            if cls != "CODE":
                continue
            dependents = {tid for tid, inputs in test_inputs.items() if p in inputs}
            if not dependents:
                unknown_coverage = True
            selected_tests.update(dependents)
        if unknown_coverage or not selected_tests:
            tier = "FULL_SAFE"
            reasons.append("UNMAPPED_CODE_INPUT_ESCALATES_FULL")
            selected_tests = set(all_tests)
        elif len(selected_tests) > max(1, int(0.8 * len(all_tests))):
            tier = "FULL_SAFE"
            reasons.append("AFFECTED_CLOSURE_EXCEEDS_80_PERCENT")
            selected_tests = set(all_tests)
        selected = [all_tests[t] for t in sorted(selected_tests)]
        selected += _contract_and_security_checks(files)
        selected += _docs_checks(files)
    else:
        raise AssertionError(f"unroutable class map: {classes}")

    # Deduplicate selected checks while preserving deterministic order.
    dedup: dict[str, CheckSpec] = {}
    for check in selected:
        dedup.setdefault(check.check_id, check)
    selected = list(dedup.values())

    reused: list[str] = []
    rerun: list[str] = []
    cache_keys: dict[str, str] = {}
    for check in selected:
        key = cache_key(check, files, policy_version, context)
        cache_keys[check.check_id] = key
        receipt = cached_receipts.get(key)
        reusable = (
            check.deterministic
            and not check.fresh_required
            and receipt is not None
            and receipt.check_id == check.check_id
            and receipt.cache_key == key
            and receipt.status == "PASS"
            and receipt.policy_version == policy_version
        )
        (reused if reusable else rerun).append(check.check_id)

    return {
        "schema": "aes.gate_plan.v1",
        "tier": tier,
        "classes": classes,
        "selected": [c.check_id for c in selected],
        "reused": reused,
        "rerun": rerun,
        "cache_keys": cache_keys,
        "reasons": sorted(set(reasons)),
        "fresh_independent_required": any(c.fresh_required for c in selected),
        "claim_ceiling": "TEST_ENV_ONLY",
        "note": "Research prototype routing only; not runtime admission or release authority.",
    }


class FamilyBreaker:
    """Escalate a recurring failure family before a third local patch."""

    def __init__(self, limit: int = 2):
        if limit < 1:
            raise ValueError("limit must be >= 1")
        self.limit = limit
        self.counts: dict[str, int] = {}
        self.escalated: set[str] = set()

    def observe(self, family: str, *, blocking: bool) -> str:
        if not family:
            raise ValueError("family is required")
        if not blocking:
            self.counts[family] = 0
            self.escalated.discard(family)
            return "CLEAR"
        self.counts[family] = self.counts.get(family, 0) + 1
        if self.counts[family] >= self.limit:
            self.escalated.add(family)
            return "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"
        return "REPAIR_ALLOWED"

    def require_strategy_change(self, family: str) -> None:
        self.counts[family] = 0
        self.escalated.discard(family)


def reconcile_findings(
    lane_findings: Mapping[str, Sequence[str]],
    registry: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    expected = {fid for ids in lane_findings.values() for fid in ids}
    registered = {fid for fid in registry if fid in expected}
    missing = sorted(expected - registered)
    duplicates = sorted(
        fid for fid, ids in lane_findings.items()
        if len(ids) != len(set(ids))
    )
    invalid: list[str] = []
    for fid, row in registry.items():
        if fid not in expected:
            continue
        disposition = str(row.get("disposition", "")).upper()
        if disposition not in TERMINAL_DISPOSITIONS:
            invalid.append(f"{fid}:NON_TERMINAL_OR_UNKNOWN")
        if disposition == "DEFERRED_OWNER" and not row.get("owner_decision_ref"):
            invalid.append(f"{fid}:DEFERRED_WITHOUT_OWNER_DECISION")
    ok = not (missing or duplicates or invalid)
    return {
        "ok": ok,
        "expected_count": len(expected),
        "registered_count": len(registered),
        "missing": missing,
        "duplicate_lane_lists": duplicates,
        "invalid": sorted(invalid),
    }


def effective_severity(kind: str, proposed: str, floor: str = "ADVISORY") -> str:
    order = {"INFO": 0, "ADVISORY": 1, "BLOCKING": 2}
    if proposed not in order or floor not in order:
        raise ValueError("unknown severity")
    if kind in PROTECTED_KINDS:
        return "BLOCKING"
    return proposed if order[proposed] >= order[floor] else floor


CLAIM_LINE = re.compile(
    r"^(?P<key>RELEASE_STATUS|VERDICT|MISSION_ACCEPTED):\s*(?P<value>\S+)\s*$"
)


def render_claim_block(receipt: Mapping[str, Any], *, expected_subject_digest: str) -> dict[str, Any]:
    """Only a validated receipt may generate structured claims."""
    verdict = str(receipt.get("verdict") or receipt.get("status") or "").upper()
    allowed = {"ACCEPT", "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY", "FULL_SCOPE_ACCEPTED"}
    errors: list[str] = []
    if verdict not in allowed:
        errors.append("RECEIPT_VERDICT_NOT_ACCEPTED")
    if receipt.get("subject_digest") != expected_subject_digest:
        errors.append("SUBJECT_DIGEST_MISMATCH")
    if not re.fullmatch(r"[0-9a-f]{64}", str(receipt.get("receipt_digest", ""))):
        errors.append("RECEIPT_DIGEST_MISSING_OR_INVALID")
    if receipt.get("claim_ceiling") != "TEST_ENV_ONLY":
        errors.append("CLAIM_CEILING_INVALID")
    if errors:
        return {"ok": False, "errors": errors, "claims": []}
    claims = [
        f"VERDICT: {verdict}",
        f"SUBJECT_DIGEST: {expected_subject_digest}",
        f"RECEIPT_DIGEST: {receipt['receipt_digest']}",
        "CLAIM_CEILING: TEST_ENV_ONLY",
    ]
    return {"ok": True, "errors": [], "claims": claims}


def validate_structured_claims(text: str, receipts: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Validate only machine claim blocks, never natural-language prose."""
    errors: list[str] = []
    for line in text.splitlines():
        match = CLAIM_LINE.match(line.strip())
        if not match:
            continue
        key, value = match.group("key"), match.group("value")
        evidence = receipts.get(key) or receipts.get("default")
        if not isinstance(evidence, Mapping):
            errors.append(f"UNBACKED_CLAIM:{key}={value}")
            continue
        allowed = evidence.get("allowed", {})
        if not isinstance(allowed, Mapping) or allowed.get(key) != value:
            errors.append(f"CLAIM_VALUE_MISMATCH:{key}={value}")
    return sorted(set(errors))


if __name__ == "__main__":
    demo_files = {
        "README.md": b"# demo\n",
        "src/a.py": b"print('a')\n",
        "src/b.py": b"print('b')\n",
        "tests/test_a.py": b"assert True\n",
        "tests/test_b.py": b"assert True\n",
    }
    demo_tests = {"tests/test_a.py": ["src/a.py", "tests/test_a.py"],
                  "tests/test_b.py": ["src/b.py", "tests/test_b.py"]}
    print(canonical_json(plan_gate(demo_files, ["README.md"], demo_tests)))
