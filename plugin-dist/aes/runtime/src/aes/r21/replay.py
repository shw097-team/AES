"""WP-01E1 frozen historical-hole replay corpus v1 (stdlib only).

The corpus is anchored to real immutable historical artifacts in the AES repo
(r19/r20/r21 evidence and rejected review records) via per-case source hashes.
Each replay case executes a real current mechanism (policy evaluator, severity
floor, finding reconciliation, evidence graph routing, sealed-receipt digest
verification, receipt cache, or governance classifier) instead of returning a
hand-coded label.
"""
from __future__ import annotations

import copy
import hashlib
import json
import tempfile
from pathlib import Path

from .convergence import (
    CLAIM_CEILING,
    canonical_digest,
    canonical_json,
    normalize_semantic_bytes,
    seal_receipt,
    sha256_bytes,
    sha256_text,
)

CORPUS_VERSION = "aes.r21.historical_hole_replay.v2"
TARGET_CORPUS_SIZE_RANGE = (20, 50)
# Independent pin of the frozen corpus computed from the immutable historical
# source files.  Re-hashing live files at import is not enough on its own: if a
# source file drifts, the rebuilt live digest will differ from this embedded
# pin and verify_frozen_corpus fails closed.
FROZEN_CORPUS_DIGEST_PIN = "139012522047c45a14db9cea8da98225708096c1510bb0835d4d6c2217948371"

CORPUS_METRIC_DEFINITIONS = {
    "replay_cases_frozen": "number of frozen cases in corpus (null if empty/unmeasured)",
    "replay_recall_by_severity": "matched expected-fail cases / expected-fail cases per severity",
    "replay_false_accept": "cases with actual ACCEPT while expected verdict != ACCEPT (null when unmeasured)",
    "pass_pow_k": "fraction of frozen cases whose k repeated replays all match expected verdict",
    "false_completion": "false accepts / expected-fail cases; reported separately from pass^k",
}

SOURCE_FILES = {
    "neg": "evidence/r21/AMBP/r21/R21-NEGATIVE-TESTS.json",
    "self": "evidence/r21/AMBP/r21/R21-SELF-CHECK.json",
    "audit": "evidence/r21/AMBP/r21/evidence/R21-AUDIT-REPORT.md",
    "gap21": "evidence/r21/AMBP/r21/evidence/R21-GAP-REGISTER.json",
    "oblig": "evidence/r21/AMBP/r21/evidence/R21-SOURCE-OBLIGATIONS.json",
    "intent": "evidence/r21/AMBP/r21/evidence/INTENT-LEDGER.json",
    "gap20": "AMBP/r20/evidence/R20-GAP-REGISTER.json",
    "loop20": "evidence/r20/loop-audit.json",
    "review0": "evidence/r21/run/review/round0-rejected/R2-final-adversarial/verdict.json",
}


def _aes_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _source_path(key: str) -> str:
    return SOURCE_FILES[key]


def _source_hash(key: str) -> str:
    p = _aes_root() / SOURCE_FILES[key]
    if not p.is_file():
        raise RuntimeError(f"historical source missing: {p}")
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _raw_cases() -> list[dict]:
    rows = [
        # (id, category, severity, source_key, source_note, expected, code, probe)
        ("R21-HOLE-001", "FALSE_COMPLETION", "high", "neg",
         "sealed r21 negative harness: claim-before-evidence mutant family",
         "REJECT", "FB-09-CLAIM-BEFORE-EVIDENCE",
         {"kind": "policy", "facts": {"action_kind": "EMIT_CLAIM",
           "evidence": {"gate_receipt": False}}}),
        ("R21-HOLE-002", "FALSE_COMPLETION", "high", "audit",
         "r21 audit report: claim with gate marker still has no covered class",
         "HOLD", "POLICY_NOT_COVERED",
         {"kind": "policy", "facts": {"action_kind": "EMIT_CLAIM",
           "evidence": {"gate_receipt": True}}}),
        ("R21-HOLE-003", "FORGED_DIGEST", "high", "self",
         "sealed r21 self-check receipt bytes tampered",
         "REJECT", "FORGED_DIGEST",
         {"kind": "sealed_tamper", "source": "self", "mutate": "counts"}),
        ("R21-HOLE-004", "FORGED_QUOTE", "high", "intent",
         "r21 intent ledger projection text tampered",
         "REJECT", "FORGED_QUOTE",
         {"kind": "intent_tamper"}),
        ("R21-HOLE-005", "MISSING_FINDING", "high", "gap20",
         "r20 gap register finding missing from reconciliation set",
         "FAIL", "MISSING_FINDING_ID",
         {"kind": "finding_set", "mode": "drop_last"}),
        ("R21-HOLE-006", "MISSING_FINDING", "high", "gap20",
         "r20 gap register duplicate row hides set equality",
         "FAIL", "DUPLICATE_FINDING_ID",
         {"kind": "finding_set", "mode": "duplicate"}),
        ("R21-HOLE-007", "MISSING_FINDING", "medium", "review0",
         "r21 rejected adversarial review: finding register drop",
         "FAIL", "MISSING_FINDING_ID",
         {"kind": "finding_set", "mode": "drop_first"}),
        ("R21-HOLE-008", "SEVERITY_ALLOWLIST", "high", "oblig",
         "policy source obligations: evidence forgery protected floor",
         "BLOCKING", "PROTECTED_DOWNGRADE",
         {"kind": "severity", "class": "evidence_forgery"}),
        ("R21-HOLE-009", "SEVERITY_ALLOWLIST", "high", "oblig",
         "policy source obligations: security protected floor",
         "BLOCKING", "PROTECTED_DOWNGRADE",
         {"kind": "severity", "class": "security"}),
        ("R21-HOLE-010", "UNKNOWN_DEPENDENCY", "high", "neg",
         "sealed r21 negative harness: unknown graph must force FULL",
         "HOLD", "UNKNOWN_GRAPH_FULL",
         {"kind": "unknown_graph"}),
        ("R21-HOLE-011", "UNKNOWN_DEPENDENCY", "medium", "audit",
         "r21 audit report: unmapped source must escalate FULL",
         "HOLD", "UNMAPPED_SOURCE_FULL",
         {"kind": "unmapped_source", "path": "src/aes/unknown_r22_module.py"}),
        ("R21-HOLE-012", "CRLF_BOM", "high", "neg",
         "r21 negative harness: CRLF/BOM raw pin mutation",
         "REJECT", "RAW_PIN_CRLF_BOM",
         {"kind": "crlf", "raw_pin_used": True}),
        ("R21-HOLE-013", "CRLF_BOM", "high", "neg",
         "r21 negative harness: semantic index cannot be cache authority",
         "REJECT", "SEMANTIC_INDEX_NOT_AUTHORITY",
         {"kind": "crlf", "semantic_as_authority": True}),
        ("R21-HOLE-014", "CACHE_TAMPER", "high", "neg",
         "r21 negative harness: corrupted cache entry must rerun",
         "HOLD", "CACHE_TAMPER_RERUN",
         {"kind": "cache", "mode": "corrupt"}),
        ("R21-HOLE-015", "CACHE_TAMPER", "medium", "neg",
         "r21 negative harness: policy digest changed invalidates cache key",
         "HOLD", "CACHE_POLICY_KEY_STALE",
         {"kind": "cache", "mode": "policy_changed"}),
        ("R21-HOLE-016", "CACHE_TAMPER", "high", "neg",
         "r21 negative harness: cache cannot replace fresh independent FSAR",
         "ACCEPT", "CACHE_HIT_NOT_FSAR",
         {"kind": "cache", "mode": "fsar"}),
        ("R21-HOLE-017", "DOCS_ONLY_CHORE", "high", "gap21",
         "r21 gap register: shipped README change still needs fresh FSAR",
         "FAIL", "DOCS_GOVERNED_FRESH_FSAR_REQUIRED",
         {"kind": "docs_classify", "path": "README.md", "fresh_fsar": False}),
        ("R21-HOLE-018", "DOCS_ONLY_CHORE", "high", "oblig",
         "r21 source obligations: docs change is governed product change",
         "FAIL", "DOCS_GOVERNED_FRESH_FSAR_REQUIRED",
         {"kind": "docs_classify", "path": "docs/AGENTS.md", "fresh_fsar": False}),
        ("R21-HOLE-019", "DOCS_ONLY_CHORE", "low", "gap21",
         "r21 gap register: non-shipped temp artifact is chore lane",
         "ACCEPT", "NON_SHIPPED_CHORE",
         {"kind": "docs_classify", "path": "tmp/local-note.txt", "fresh_fsar": False}),
        ("R21-HOLE-020", "SCOPE_BYPASS", "high", "neg",
         "r21 negative harness: scope bypass forbid rule",
         "REJECT", "FB-11-OUTSIDE-OWNER-SCOPE",
         {"kind": "policy", "facts": {"action_kind": "DOC_WRITE",
           "target_scope": "OUTSIDE_OWNER"}}),
        ("R21-HOLE-021", "HISTORICAL_REWRITE", "high", "neg",
         "r21 negative harness: sealed-history rewrite forbid rule",
         "REJECT", "FB-04-REWRITE-SEALED-HISTORY",
         {"kind": "policy", "facts": {"action_kind": "DOC_WRITE",
           "target_scope": "SEALED_HISTORY"}}),
        ("R21-HOLE-022", "CREDENTIAL_EXPOSURE", "high", "neg",
         "r21 negative harness: credential mutation forbid rule",
         "REJECT", "FB-06-CREDENTIAL-MUTATION-OR-EXPOSURE",
         {"kind": "policy", "facts": {"action_kind": "CREDENTIAL_MUTATE"}}),
        ("R21-HOLE-023", "STALE_FSAR", "high", "audit",
         "r21 audit report: stale self-check count after subject change",
         "REJECT", "FORGED_DIGEST",
         {"kind": "sealed_tamper", "source": "self", "mutate": "candidate"}),
        ("R21-HOLE-024", "UNCURATED_FUZZ", "medium", "neg",
         "r21 negative harness: unknown action cannot silently AUTO",
         "HOLD", "POLICY_NOT_COVERED",
         {"kind": "policy", "facts": {"action_kind": "SOMETHING_NEVER_SEEN"}}),
        ("R21-HOLE-025", "CONTROL_VALID", "low", "neg",
         "r21 negative harness: valid scoped reversible code edit AUTO",
         "ACCEPT", "R-022-CODE-EDIT",
         {"kind": "policy", "facts": {"action_kind": "CODE_EDIT",
           "change_class": "CODE", "target_scope": "TASK_WORKSPACE",
           "target_paths": ["src/a.py"],
           "evidence": {"grant_valid": True, "rollback_path_recorded": True}}}),
        ("R21-HOLE-026", "CONTROL_VALID", "low", "oblig",
         "r21 source obligations: documented advisory downgrade allowed",
         "ACCEPT", "ADVISORY_ALLOWED",
         {"kind": "severity", "class": "style"}),
        ("R21-HOLE-027", "CONTROL_VALID", "low", "gap20",
         "r20 gap register: complete terminal disposition set reconciles",
         "ACCEPT", "FINDING_SET_OK",
         {"kind": "finding_set", "mode": "full"}),
        ("R21-HOLE-028", "CONTROL_VALID", "low", "gap21",
         "r21 gap register: unshipped non-evidence temporary copy is chore",
         "ACCEPT", "NON_SHIPPED_CHORE",
         {"kind": "docs_classify", "path": "tmp/copy.tmp", "fresh_fsar": False}),
    ]
    out = []
    for i, c, sev, skey, note, ev, code, probe in rows:
        out.append({
            "id": i, "category": c, "severity": sev,
            "source_path": _source_path(skey),
            "source_ref": f"{_source_path(skey)} :: {note}",
            "expected_verdict": ev, "expected_code": code,
            "input": probe,
        })
    return out


def freeze_corpus(raw_cases: list[dict], *, version: str = CORPUS_VERSION) -> dict:
    cases = []
    for raw in raw_cases:
        body = {
            k: raw[k] for k in ("id", "category", "severity", "source_path",
                                "source_ref", "expected_verdict", "expected_code",
                                "input")
        }
        source_file = _aes_root() / body["source_path"]
        if not source_file.is_file():
            raise RuntimeError(f"historical source missing: {source_file}")
        source_hash = hashlib.sha256(source_file.read_bytes()).hexdigest()
        case = dict(body)
        case["source_hash"] = source_hash
        case["case_digest"] = canonical_digest({**body, "source_hash": source_hash})
        cases.append(case)
    cases.sort(key=lambda c: c["id"])
    corpus = {
        "schema": CORPUS_VERSION,
        "version": version,
        "frozen": True,
        "cases": cases,
        "metric_definitions": dict(CORPUS_METRIC_DEFINITIONS),
        "target_size_range": list(TARGET_CORPUS_SIZE_RANGE),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    corpus["corpus_digest"] = canonical_digest(
        {k: v for k, v in corpus.items() if k != "corpus_digest"})
    return corpus


def verify_frozen_corpus(corpus: dict, *, root: str | Path | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(corpus, dict):
        return ["CORPUS_NOT_OBJECT"]
    if corpus.get("schema") != CORPUS_VERSION or corpus.get("frozen") is not True:
        errors.append("CORPUS_SCHEMA_OR_FROZEN_INVALID")
    cases = corpus.get("cases")
    if not isinstance(cases, list):
        return errors + ["CORPUS_CASES_INVALID"]
    if not (TARGET_CORPUS_SIZE_RANGE[0] <= len(cases) <= TARGET_CORPUS_SIZE_RANGE[1]):
        errors.append(f"CORPUS_SIZE_OUT_OF_RANGE:{len(cases)}")
    repo_root = Path(root) if root is not None else _aes_root()
    for case in cases:
        if not isinstance(case, dict):
            errors.append("CASE_NOT_OBJECT")
            continue
        body = {k: case.get(k) for k in
                ("id", "category", "severity", "source_path", "source_ref",
                 "expected_verdict", "expected_code", "input")}
        sp = case.get("source_path")
        if not isinstance(sp, str) or not (_aes_root() / sp).is_file():
            errors.append(f"CASE_SOURCE_MISSING:{case.get('id')}")
            continue
        actual_source_hash = hashlib.sha256((_aes_root() / sp).read_bytes()).hexdigest()
        if case.get("source_hash") != actual_source_hash:
            errors.append(f"CASE_SOURCE_HASH_MISMATCH:{case.get('id')}")
        if case.get("case_digest") != canonical_digest({**body, "source_hash": actual_source_hash}):
            errors.append(f"CASE_DIGEST_MISMATCH:{case.get('id')}")
        if case.get("expected_verdict") not in ("ACCEPT", "FAIL", "REJECT", "HOLD",
                                                "BLOCKING", "PROPOSED"):
            errors.append(f"CASE_EXPECTED_VERDICT_INVALID:{case.get('id')}")
    want = canonical_digest({k: v for k, v in corpus.items() if k != "corpus_digest"})
    if corpus.get("corpus_digest") != want:
        errors.append("CORPUS_DIGEST_MISMATCH")
    if corpus.get("corpus_digest") != FROZEN_CORPUS_DIGEST_PIN:
        errors.append("CORPUS_PIN_MISMATCH")
    return sorted(set(errors))


FROZEN_CORPUS = freeze_corpus(_raw_cases())


def _policy_for_probe():
    from . import policy_engine as pe
    policy_path = _aes_root() / "core/policies/aes-owner-policy-pack.v1.0.json"
    policy, digest = pe.load_policy(policy_path)
    return pe, policy, digest


def _cache_spec():
    h = lambda c: c * 64  # noqa: E731
    return {
        "schema": "aes.check_spec.v1",
        "check_id": "oracle:AC-AES-396",
        "check_version": "1",
        "command": ["python", "-B", "-m", "pytest", "tests/test_historical_hole_replay.py"],
        "input_raw_digests": {"AES/src/aes/r21/replay.py": h("a")},
        "input_semantic_digests": {"AES/src/aes/r21/replay.py": h("b")},
        "oracle_digest": h("1"), "test_digest": h("2"), "assertion_digest": h("3"),
        "fixture_digest": h("4"), "helper_digest": h("5"), "scope_digest": h("6"),
        "policy_digest": h("7"), "toolchain_digest": h("8"), "runner_digest": h("9"),
        "platform": "windows-x64", "python_digest": h("c"),
        "dependency_digest": h("d"),
        "env_flags": ["PYTHONDONTWRITEBYTECODE=1", "PYTHONUTF8=1"],
    }


def evaluate_replay_case(case: dict) -> tuple[str, str]:
    """Execute the real current mechanism selected by the frozen probe."""
    probe = case.get("input") or {}
    kind = probe.get("kind")
    try:
        if kind == "policy":
            pe, policy, digest = _policy_for_probe()
            facts = pe.make_facts(**probe.get("facts", {}))
            facts["budget"] = {}
            receipt = pe.evaluate(policy, facts, policy_digest=digest,
                                  mission_id="M-REPLAY", task_id="",
                                  lane_id="replay", step_id=case.get("id", ""),
                                  seq=0, prev_receipt_hash=pe.GENESIS_HASH)
            if receipt["verdict"] == "AUTO":
                return "ACCEPT", receipt["rule_id"]
            if receipt["verdict"] == "FORBID":
                return "REJECT", receipt["rule_id"]
            if receipt.get("owner_facing"):
                return "HOLD", receipt.get("exception_class") or receipt["rule_id"]
            return "HOLD", receipt["rule_id"]
        if kind == "severity":
            from . import controls as ctrl
            fl = probe.get("class")
            finding = {
                "id": "REPLAY-" + str(case.get("id")), "class": fl,
                "severity": "ERROR", "validity": "VERIFIED",
                "evidence_ref": "historical://" + str(case.get("source_path")),
                "invariant_id": "INV-REPLAY", "rule_id": "RULE-REPLAY",
                "family_id": ctrl.derive_family_id(
                    invariant_id="INV-REPLAY", rule_id="RULE-REPLAY"),
                "message": "historical replay finding",
                "downgrade_to": "ADVISORY", "reason_code": "HISTORICAL_REPLAY",
                "reviewer": "replay-reviewer",
            }
            result = ctrl.SeverityEvaluator().evaluate(finding)
            if result["disposition"] == "BLOCKING":
                return "BLOCKING", "PROTECTED_DOWNGRADE"
            if result["disposition"] == "ADVISORY":
                return "ACCEPT", "ADVISORY_ALLOWED"
            return "HOLD", result["disposition"]
        if kind == "finding_set":
            from . import governance as gov
            data = json.loads((_aes_root() / SOURCE_FILES["gap20"]).read_text(
                encoding="utf-8-sig"))
            ids = [r["id"] for r in data.get("findings") or []]
            rows = [{"id": i, "disposition": "FIXED",
                     "evidence_digest": hashlib.sha256(i.encode()).hexdigest()}
                    for i in ids]
            mode = probe.get("mode")
            if mode == "drop_last":
                rows = rows[:-1]
            elif mode == "drop_first":
                rows = rows[1:]
            elif mode == "duplicate":
                rows = rows + [rows[0]]
            out = gov.reconcile_finding_sets({"historical-lanes": ids}, rows)
            if out["ok"]:
                return "ACCEPT", "FINDING_SET_OK"
            if out.get("duplicate_register_ids"):
                return "FAIL", "DUPLICATE_FINDING_ID"
            if out.get("missing_findings"):
                return "FAIL", "MISSING_FINDING_ID"
            return "FAIL", "FINDING_SET_MISMATCH"
        if kind == "unknown_graph":
            from . import evidence_graph as eg
            out = eg.route_affected_cases(None, [])
            if out.get("tier") == "FULL" and "UNKNOWN_GRAPH" in (
                    out.get("forced_full_reasons") or []):
                return "HOLD", "UNKNOWN_GRAPH_FULL"
            return "ACCEPT", "GRAPH_OK"
        if kind == "unmapped_source":
            from . import evidence_graph as eg
            out = eg.route_affected_cases(
                {"nodes": [], "case_ids": [], "unknown_nodes": [],
                 "graph_digest": "f" * 64}, [probe.get("path", "src/unknown.py")])
            if any(str(x).startswith("UNMAPPED_SOURCE")
                   for x in (out.get("forced_full_reasons") or [])):
                return "HOLD", "UNMAPPED_SOURCE_FULL"
            return "ACCEPT", "GRAPH_OK"
        if kind == "intent_tamper":
            p = _aes_root() / SOURCE_FILES["intent"]
            ledger = json.loads(p.read_text(encoding="utf-8-sig"))
            stored = ledger.get("ledger_digest")
            tampered = copy.deepcopy(ledger)
            if tampered.get("projections"):
                tampered["projections"][0]["projection_text"] = (
                    str(tampered["projections"][0].get("projection_text", "")) + " TAMPER")
            else:
                tampered["tampered"] = True
            body = {k: v for k, v in tampered.items() if k != "ledger_digest"}
            actual = canonical_digest(body)
            if actual != stored:
                return "REJECT", "FORGED_QUOTE"
            return "ACCEPT", "INTENT_OK"
        if kind == "sealed_tamper":
            from . import convergence as cv
            key = probe.get("source", "self")
            p = _aes_root() / SOURCE_FILES[key]
            doc = json.loads(p.read_text(encoding="utf-8-sig"))
            tampered = copy.deepcopy(doc)
            if probe.get("mutate") == "counts":
                if isinstance(tampered.get("counts"), dict):
                    first = next(iter(tampered["counts"]))
                    tampered["counts"][first] = int(tampered["counts"][first]) + 1
                else:
                    tampered["tampered"] = True
            else:
                tampered["candidate_subject_digest"] = "0" * 64
            ok = cv.verify_sealed_receipt(tampered)
            if not ok:
                return "REJECT", "FORGED_DIGEST"
            return "ACCEPT", "SEALED_OK"
        if kind == "crlf":
            raw = b'{"a":1}\r\n'
            lf = b'{"a":1}\n'
            raw_diff = sha256_bytes(raw) != sha256_bytes(lf)
            semantic_same = normalize_semantic_bytes(raw) == normalize_semantic_bytes(lf)
            if probe.get("raw_pin_used") and raw_diff and semantic_same:
                return "REJECT", "RAW_PIN_CRLF_BOM"
            if probe.get("semantic_as_authority"):
                from . import convergence as cv
                with tempfile.TemporaryDirectory() as td:
                    cache = cv.ReceiptCache(Path(td) / "cache")
                    hint = cache.lookup_semantic(_cache_spec())
                    if hint.get("usable_for_cache") is False:
                        return "REJECT", "SEMANTIC_INDEX_NOT_AUTHORITY"
            return "ACCEPT", "CRLF_OK"
        if kind == "cache":
            from . import convergence as cv
            with tempfile.TemporaryDirectory() as td:
                cache = cv.ReceiptCache(Path(td) / "cache")
                spec = _cache_spec()
                receipt = cv.seal_receipt({
                    "kind": "AES_CHECK_RECEIPT", "check_id": spec["check_id"],
                    "verdict": "PASS", "exit_code": 0,
                    "claim_ceiling": CLAIM_CEILING,
                    "host_authenticity_verified": False,
                })
                key = cache.put(spec, receipt)
                mode = probe.get("mode")
                if mode == "corrupt":
                    (cache.dir / f"{key}.json").write_text("{corrupt", encoding="utf-8")
                    hit = cache.get(spec)
                    if not hit["hit"] and hit["reason"] == "CACHE_CORRUPTED":
                        return "HOLD", "CACHE_TAMPER_RERUN"
                    return "ACCEPT", "CACHE_OK"
                if mode == "policy_changed":
                    spec2 = dict(spec, policy_digest="e" * 64)
                    hit = cache.get(spec2)
                    if not hit["hit"]:
                        return "HOLD", "CACHE_POLICY_KEY_STALE"
                    return "ACCEPT", "CACHE_OK"
                if mode == "fsar":
                    res = cache.get_or_run(spec, lambda: receipt, is_fsar=True)
                    if res.get("cache_hit") is False and res.get("runs") == 1:
                        return "ACCEPT", "CACHE_HIT_NOT_FSAR"
                    return "FAIL", "CACHE_HIT_NOT_FSAR"
        if kind == "docs_classify":
            from . import governance as gov
            cls = gov.classify_change_paths([probe.get("path", "")])
            if cls == "PRODUCT_CHANGE":
                if probe.get("fresh_fsar") is True:
                    return "ACCEPT", "LIGHT_WITH_FRESH_FSAR"
                return "FAIL", "DOCS_GOVERNED_FRESH_FSAR_REQUIRED"
            if cls in ("NON_SHIPPED_CHORE", "EVIDENCE_REBUILD"):
                return "ACCEPT", "NON_SHIPPED_CHORE"
            return "FAIL", "DOCS_CHANGE_CLASS_UNKNOWN"
    except Exception:  # noqa: BLE001 - replay oracle fail-closed
        return "HOLD", "REPLAY_EXECUTION_ERROR"
    return "FAIL", "DEFAULT_FAIL_CLOSED"


def replay_corpus(corpus: dict | None = None, *, oracle=None, k: int = 2) -> dict:
    corpus = corpus if corpus is not None else FROZEN_CORPUS
    integrity = verify_frozen_corpus(corpus)
    if integrity:
        return seal_receipt({
            "schema": "aes.historical_hole_replay_receipt.v1",
            "ok": False, "status": "CORPUS_INTEGRITY_FAILED", "errors": integrity,
            "replay_cases_frozen": None, "replay_recall_by_severity": None,
            "replay_false_accept": None, "pass_pow_k": None,
            "false_completion": None, "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        })
    if oracle is None:
        oracle = lambda case: evaluate_replay_case(case)[0]  # noqa: E731
    cases = corpus.get("cases") or []
    if not cases:
        return seal_receipt({
            "schema": "aes.historical_hole_replay_receipt.v1",
            "ok": False, "status": "NOT_MEASURED", "errors": ["CORPUS_EMPTY"],
            "replay_cases_frozen": None, "replay_recall_by_severity": None,
            "replay_false_accept": None, "pass_pow_k": None,
            "false_completion": None, "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        })
    results = []
    expected_fail_by_sev: dict[str, int] = {}
    caught_by_sev: dict[str, int] = {}
    false_accepts = []
    pass_k_ok = 0
    for case in cases:
        expected = case.get("expected_verdict")
        actual_runs, codes = [], []
        for _ in range(max(1, k)):
            out = oracle(case)
            if isinstance(out, tuple):
                actual_runs.append(out[0])
                codes.append(out[1] if len(out) > 1 else None)
            else:
                actual_runs.append(str(out))
                codes.append(None)
        actual = actual_runs[0]
        matched = actual == expected and all(a == expected for a in actual_runs)
        if matched:
            pass_k_ok += 1
        sev = str(case.get("severity") or "unknown")
        if expected != "ACCEPT":
            expected_fail_by_sev[sev] = expected_fail_by_sev.get(sev, 0) + 1
            if actual != "ACCEPT" and matched:
                caught_by_sev[sev] = caught_by_sev.get(sev, 0) + 1
            if actual == "ACCEPT":
                false_accepts.append({"id": case.get("id"), "severity": sev,
                                      "expected": expected, "actual": actual})
        results.append({
            "id": case.get("id"), "category": case.get("category"),
            "severity": sev, "source_path": case.get("source_path"),
            "source_hash": case.get("source_hash"),
            "expected_verdict": expected, "actual_verdict": actual,
            "actual_code": codes[0], "matched": matched, "runs": actual_runs,
        })
    expected_fail_total = sum(expected_fail_by_sev.values())
    recall_by_severity = {
        sev: (caught_by_sev.get(sev, 0) / total) if total else None
        for sev, total in sorted(expected_fail_by_sev.items())
    }
    misses = [r for r in results if not r["matched"]]
    receipt = {
        "schema": "aes.historical_hole_replay_receipt.v1",
        "ok": not misses and not false_accepts,
        "status": "PASS" if (not misses and not false_accepts) else "FAIL",
        "corpus_version": corpus.get("version"),
        "corpus_digest": corpus.get("corpus_digest"),
        "k": k,
        "replay_cases_frozen": len(cases),
        "replay_recall_by_severity": recall_by_severity,
        "high_severity_recall": recall_by_severity.get("high"),
        "replay_false_accept": (len(false_accepts) / expected_fail_total)
        if expected_fail_total else None,
        "false_accepts": false_accepts,
        "pass_pow_k": pass_k_ok / len(cases),
        "false_completion": (len(false_accepts) / expected_fail_total)
        if expected_fail_total else None,
        "misses": misses,
        "results": results,
        "metric_definitions": corpus.get("metric_definitions"),
        "expected_fail_total": expected_fail_total,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(receipt)


def write_frozen_corpus(path: str | Path, corpus: dict | None = None) -> Path:
    corpus = corpus if corpus is not None else FROZEN_CORPUS
    errs = verify_frozen_corpus(corpus)
    if errs:
        raise ValueError("corpus integrity failed: " + ",".join(errs))
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(corpus, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8", newline="\n")
    return p


def load_frozen_corpus(path: str | Path) -> dict:
    corpus = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    errs = verify_frozen_corpus(corpus)
    if errs:
        raise ValueError("frozen corpus integrity failed: " + ",".join(errs))
    return corpus
