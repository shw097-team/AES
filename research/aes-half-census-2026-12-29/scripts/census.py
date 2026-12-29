"""R04/R05 census enrichment: universe rows -> CENSUS.jsonl/.tsv + derived artifacts.

Research-only. Reads frozen subject and receipts; writes only under this run dir.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parents[1]
AES = WS / "AES"
CKRS = WS / "AES-CKRS"
PA = WS / "AES-PA-ASES"
SUBJECT = "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1"
CLASSIFIER = "MAIN-ROLE-CENSUS(SAME_FAMILY_NOT_CROSS_FAMILY)"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


universe = [json.loads(l) for l in (ROOT / "universe/UNIVERSE.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
den = load(ROOT / "universe/DENOMINATOR.json")
probes = load(ROOT / "probes/RESULTS.json")
ps = load(ROOT / "probes/SUMMARY.json")
recon = load(ROOT / "universe/RECONCILIATION.json")["rows"]

# ---------------------------------------------------------------- lookup data
pp = load(AES / "core/policies/aes-owner-policy-pack.v1.0.json")
pp_text = (AES / "core/policies/aes-owner-policy-pack.v1.0.json").read_text(encoding="utf-8")
reqs = {r["requirement_id"]: r for r in load(AES / "AMBP/r23/bindings/requirements.json")["requirements"]}
acc = load(AES / "AMBP/r23/bindings/acceptance.json")["acceptance"]
oracles = load(AES / "AMBP/r23/bindings/oracles.json")["oracles"]
oracle_by_req = {v.get("outcome_id"): v for v in oracles.values()}
sealed_log = (AES / "evidence/p2/PYTEST-FULL.log").read_text(encoding="utf-8", errors="replace")
policy_classes = {x["class_id"]: x for x in probes["policy_classes"]}
policy_forbid = {x["rule_id"]: x for x in probes["policy_forbid"]}
guards = probes["transition_guards"]
reach = probes["reachability"]
owner_hashes = {x["ref"]: x for x in probes["owner_acceptance_hash_checks"]}


def find_line(path: Path, needle: str) -> tuple[str, str]:
    """Return (locator, verbatim line) for the first line containing needle."""
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return ("", "")
    for i, line in enumerate(lines, 1):
        if needle in line:
            return (f"{path.relative_to(WS).as_posix()}:{i}", line.strip()[:500])
    return (path.relative_to(WS).as_posix() if str(path).startswith(str(WS)) else str(path), "")


def add_test_strength(row: dict) -> dict:
    """Compute per-row test evidence where possible."""
    out = {
        "test_collected": "NA",
        "test_executed": "NA",
        "test_skipped": "NA",
        "test_strength_evidence": (
            f"AES collect={ps['collect']['aes']} equals sealed {ps['sealed_pytest']['passed']}+{ps['sealed_pytest']['skipped']}; "
            "targeted rerun 42 passed (P2 wave3/tuned/u1/lane/residuals/wiring + pev3 gate/transition); "
            "CKRS collect=155, PA collect=353; full AES rerun in census timed out at 600s (NOT_COMPLETED, subject unchanged)"
        ),
        "mutation_probe": "NOT_PERFORMED (only load-bearing/disputed rows perturbed)",
        "negative_probe": "SEE_PROBES",
    }
    return out


def base(row: dict) -> dict:
    c = {
        "schema_version": "1.0",
        "stable_id": row["stable_id"],
        "dedup_key": row["dedup_key"],
        "legacy_ref": row.get("legacy_ref") or "NEW",
        "surface": row["surface"],
        "row_kind": row.get("row_kind", ""),
        "component": row["component"],
        "capability": row["capability"],
        "gap": row.get("gap_hint", ""),
        "claim_verbatim": row.get("capability", ""),
        "claim_locator": row.get("source_locator", ""),
        "claim_level": "DECLARED",
        "proof_level": "DECLARED",
        "claim_ceiling": "TEST_ENV_ONLY",
        "evidence_paths": row.get("source_locator", ""),
        "evidence_grade": "DECLARED",
        "evidence_freshness": "UNBOUND",
        "evidence_subject_hash": SUBJECT,
        "evidence_binding": "UNBOUND",
        "reachability_path": "",
        "reachability_status": "UNKNOWN",
        "existence_flow": "UNKNOWN",
        "claim_drift": "UNVERIFIED",
        "verification_level": "DECLARED",
        "truth_axis": "HALF_SET_MASQUERADING",
        "disposition_axis": "NEXT_STAGE_MAKER",
        "classification_reason": "UNKNOWN_DEFAULT_MASQUERADING_PENDING_CODE_CHECK",
        "classifier": CLASSIFIER,
        "severity": "MEDIUM",
        "dependencies": "",
        "fix_shape": "",
        "cost_tier": "M",
        "acceptance_method": "",
        "interim_disposition": "TEST_ENV_ONLY; not relied on beyond declared ceiling",
        "owner_ticket": "AES-HALF-CENSUS-2026-12-29",
        "trigger": "next subject change or Owner authorization",
        "expiry": "2027-01-15",
        "post_expiry_consequence": "auto-reclassify as expired/masquerading and escalate to Owner",
        "consumers": "B-acceptance-work-order; MAKER-expansion-work-order",
        "handoff_status": "CENSUS_ROW_READY_FOR_B_ACCEPTANCE_INPUT",
        "detection_model": "static code/registry read + actual probe where listed",
        "blind_spot": "dynamic import, external host injection, OS ACL/scheduler/UAC, live remote host",
        "not_checked": "see census/NOT-CHECKED.tsv",
        "single_act": "",
        "not_pressed_consequence": "",
        "petition_ready": "",
        "petition_ref": "",
        "seed_refs": [],
        "notes": "",
    }
    c.update(add_test_strength(row))
    return c


rows = []

# ================================================================ per-row
for u in universe:
    c = base(u)
    kind = u["row_kind"]
    cap = u["capability"]
    legacy = c["legacy_ref"]
    path_hint = u.get("source_locator", "")
    seed_refs = u.get("seed_refs", [])

    # ---------------- CKRS capabilities ----------------
    if kind == "ckrs_capability":
        name = cap
        status = u.get("ckrs_status", "")
        basis = u.get("ckrs_basis", "")
        c["claim_verbatim"] = basis
        c["claim_locator"] = f"receipts/ckrs-capabilities-mounted.stdout.txt (capability={name})"
        c["claim_level"] = "DECLARED"
        c["proof_level"] = "DECLARED"
        c["evidence_paths"] = "receipts/ckrs-capabilities-mounted.stdout.txt; receipts/ckrs-plugins-mounted.stdout.txt"
        c["evidence_grade"] = "SYSTEM_RECEIPT"
        c["evidence_freshness"] = "FRESH_SAME_SUBJECT"
        c["reachability_path"] = "AES-CKRS/plugin-dist/ckrs/scripts/ckrs.py -> command dispatch"
        c["reachability_status"] = "REACHABLE"
        actual = {
            "authorized_local_search": "ckrs-search-transition/residual/installed receipts (3 actual searches)",
            "hybrid_semantic_qmd": "receipts/ckrs-qmd-doctor.stdout.txt (doctor READY; qmd-search not run end-to-end)",
            "outcome_driven_jit_dag": "receipts/ckrs-jit-init.stdout.txt",
            "portable_delivery_manifest": "ckrs delivery-manifest step (run at R07)",
            "report_coverage_audit": "ckrs report-audit (run at R07)",
            "evidence_challenge": "evidence-verify/challenge structural runtime",
            "evidence_semantic_challenge_gate": "evidence-verify/challenge structural runtime",
        }
        special = {
            "kb_fixture_contract": ("HALF_SET_HONEST", "EXPLICIT_NO_DO", "CONTRACT_TEST_ONLY; not production ACL/auth; do not claim PASS", "LOW"),
            "kb_production_connectors": ("HALF_SET_HONEST", "NEXT_STAGE_MAKER", "Wiring available but no authorized production endpoint configured", "MEDIUM"),
            "native_subagent_orchestration": ("HALF_SET_HONEST", "NEXT_STAGE_MAKER", "HOST_RECEIPT_REQUIRED; Python fanout is fixture only; native subagent receipts must be attached separately", "MEDIUM"),
            "conditional_rlm": ("HALF_SET_HONEST", "EXPLICIT_NO_DO", "DEFAULT_HOLD; validated NativeRLMReceipt required; deterministic helper unqualified", "MEDIUM"),
            "background_research": ("HALF_SET_HONEST", "NEXT_STAGE_MAKER", "Local bounded runner available; native_background=false", "LOW"),
            "specialist_deep_positive": ("HALF_SET_HONEST", "EXPLICIT_NO_DO", "U1_DEPENDENT; no U1 HIT configured; LIMITED is not positive PASS", "MEDIUM"),
            "aikd_runtime": ("HALF_SET_HONEST", "EXPLICIT_NO_DO", "CANDIDATE_PARTIAL_PREVIEW; facts-only only; decision authority disabled (AIKD_DECISION guard fails closed)", "MEDIUM"),
            "aikd_nrtv_external_verdict": ("HALF_SET_HONEST", "EXPLICIT_NO_DO", "External signature/NRTV required; otherwise local_unverified never PASS", "MEDIUM"),
            "strict_handoff_guard": ("FULL_SET", "NONE_NO_GAP", "AVAILABLE_FAIL_CLOSED; structural tests present", "INFO"),
            "tree_pin_verification": ("FULL_SET", "NONE_NO_GAP", "LOCAL_PIN_RECORDS; actual version receipts show tree pins", "INFO"),
            "knowledge_v1_single_source_store": ("FULL_SET", "NONE_NO_GAP", "KnowledgeStore runtime tested in CKRS/PA suites; semantic_pass=false honest", "INFO"),
            "canonical_knowledge_v1_runtime": ("FULL_SET", "NONE_NO_GAP", "Canonical runtime consumed by AES/CKRS knowledge_v1", "INFO"),
            "intent_ledger_evidence_consumer": ("FULL_SET", "NONE_NO_GAP", "Raw-byte quote/span/sha consumer; semantic_pass=false", "INFO"),
        }
        if name in special:
            truth, disp, reason, sev = special[name]
            c.update({"truth_axis": truth, "disposition_axis": disp,
                      "classification_reason": reason, "severity": sev})
            if name == "aikd_runtime":
                c["negative_probe"] = "PASS transition_guards: AIKD decision guard fails closed (enabled=false)"
                c["claim_drift"] = "NO_DRIFT (status explicitly candidate partial preview)"
                c["verification_level"] = "TESTED"
                c["reachability_path"] = "AES-CKRS/plugin-dist/ckrs/scripts/ckrs.py -> aikd-preview/evaluate; AES transition_points.guard_aikd_use"
                c["reachability_status"] = "PARTIAL"
                c["existence_flow"] = "PASS"
                c["owner_ticket"] = "MAKER-next-stage (AIKD external NRTV + independent semantic check)"
                c["trigger"] = "external NRTV trust root + three denominators + independent semantic check"
            elif name in ("kb_fixture_contract", "kb_production_connectors", "native_subagent_orchestration", "conditional_rlm", "background_research", "specialist_deep_positive", "aikd_nrtv_external_verdict"):
                c["existence_flow"] = "PASS" if status not in ("NOT_CONFIGURED", "BLOCKED") else "UNKNOWN"
                c["verification_level"] = "TESTED" if "TEST" in status or status.startswith("AVAILABLE") else "DECLARED"
                c["claim_drift"] = "NO_DRIFT (status string explicitly bounded)"
                c["negative_probe"] = "DECLARED_FAIL_CLOSED_BY_STATUS"
                c["proof_level"] = "DECLARED"
            else:
                c["existence_flow"] = "PASS"
                c["verification_level"] = "TESTED"
                c["claim_drift"] = "NO_DRIFT"
                c["negative_probe"] = "COVERED_BY_CKRS_TESTS" if name not in actual else "ACTUAL_RUN"
        elif name == "hybrid_semantic_qmd":
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING",
                      "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "CKRS capability status AVAILABLE_CONFIGURED and qmd-doctor READY (QMD 2.9.0), but census actual chain failed: qmd-index exit 3 QMD_COLLECTION_ADD_FAILED/SQLITE_CANTOPEN; qmd-search returned explicit FALLBACK lexical_fallback with QMD_QUERY_DEADLINE_EXCEEDED and not_hybrid_pass=true. No hybrid PASS claim is made by tool, but availability claim is not met in this environment.",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "AVAILABLE_CLAIM_NOT_MET_IN_ACTUAL_RUN",
                      "negative_probe": "PASS explicit FALLBACK/not_hybrid_pass label (no false hybrid claim)",
                      "severity": "MEDIUM",
                      "evidence_paths": "receipts/ckrs-qmd-doctor.stdout.txt; receipts/ckrs-qmd-sectionize.stdout.txt; receipts/ckrs-qmd-init.stdout.txt; receipts/ckrs-qmd-index.stdout.txt; receipts/ckrs-qmd-search.stdout.txt",
                      "owner_ticket": "RESIDUAL-NEW-QMD-INDEX-FAIL",
                      "trigger": "next host/QMD environment check or QMD reconfiguration", "expiry": "2027-01-15",
                      "post_expiry_consequence": "reclassify as expired; keep QMD hybrid PASS blocked",
                      "interim_disposition": "Use bounded lexical fallback only; never label as QMD/hybrid PASS",
                      "fix_shape": "Diagnose QMD SQLITE_CANTOPEN in isolated work-dir (path/permission/lock); rerun sectionize/init/index/index-update/search with receipt",
                      "acceptance_method": "qmd-index exit 0 + qmd-search retrieval_mode=query_rrf_no_rerank (not FALLBACK) + scoped locators",
                      "reachability_path": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs.py -> qmd-* extension -> QMD 2.9.0", "reachability_status": "PARTIAL"})
        elif name in actual:
            c["existence_flow"] = "PASS"
            c["truth_axis"] = "FULL_SET"
            c["disposition_axis"] = "NONE_NO_GAP"
            c["classification_reason"] = f"Actual receipt/run evidence: {actual[name]}"
            c["verification_level"] = "ACTUAL_RUN" if name in ("authorized_local_search", "outcome_driven_jit_dag") else "TESTED"
            c["claim_drift"] = "NO_DRIFT"
            c["evidence_paths"] = f"{c['evidence_paths']}; {actual[name]}"
            c["negative_probe"] = "PASS (route executed; bounded errors observed)" if name == "authorized_local_search" else "SEE_PROBES"
            c["severity"] = "INFO"
        else:
            # available but only declared: check for test mentions in CKRS tests
            token = name.split("_")[0]
            test_hits = 0
            for tp in list((CKRS / "tests").rglob("*.py")) + list((CKRS / "plugin-dist/ckrs/tests").rglob("*.py")):
                try:
                    txt = tp.read_text(encoding="utf-8", errors="ignore").lower()
                    if name.lower() in txt or token in txt:
                        test_hits += 1
                except Exception:
                    pass
            if test_hits:
                c.update({"truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                          "classification_reason": f"Capability declared {status}; {test_hits} CKRS test files mention it; no end-to-end actual run in census",
                          "verification_level": "TESTED", "existence_flow": "PASS", "claim_drift": "NO_DRIFT",
                          "negative_probe": "COVERED_BY_CKRS_TESTS", "severity": "INFO",
                          "test_strength_evidence": f"CKRS test files mentioning capability={test_hits}; CKRS collect=155"})
            else:
                c.update({"truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                          "classification_reason": f"Declared {status} but no test file mention found; proof remains DECLARED",
                          "verification_level": "DECLARED", "existence_flow": "UNKNOWN", "claim_drift": "NO_DRIFT",
                          "negative_probe": "NOT_RUN", "severity": "LOW",
                          "not_checked": "No end-to-end probe in this census"})

    # ---------------- CKRS routes ----------------
    elif kind == "ckrs_route":
        if cap.startswith("QMD doctor"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "qmd-doctor actual run: ready=true, QMD 2.9.0 version match, 3 model files present (filename presence only)",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED",
                      "evidence_paths": "receipts/ckrs-qmd-doctor.stdout.txt", "evidence_grade": "SYSTEM_RECEIPT",
                      "evidence_freshness": "FRESH_SAME_SUBJECT", "severity": "INFO",
                      "reachability_path": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs.py qmd-doctor", "reachability_status": "REACHABLE"})
        elif cap.startswith("QMD sectionize"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Actual census: qmd-sectionize ok (1 section, source locator GOAL.md#L3), qmd-init ok; qmd-index exit 3 SQLITE_CANTOPEN; qmd-search FALLBACK lexical_fallback (QMD_QUERY_DEADLINE_EXCEEDED, not_hybrid_pass=true). QMD hybrid pipeline not operational in this environment.",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "AVAILABLE_CLAIM_NOT_MET_IN_ACTUAL_RUN",
                      "negative_probe": "PASS explicit FALLBACK label", "severity": "MEDIUM",
                      "evidence_paths": "receipts/ckrs-qmd-sectionize.stdout.txt; receipts/ckrs-qmd-init.stdout.txt; receipts/ckrs-qmd-index.stdout.txt; receipts/ckrs-qmd-search.stdout.txt",
                      "owner_ticket": "RESIDUAL-NEW-QMD-INDEX-FAIL",
                      "trigger": "next host/QMD fix", "expiry": "2027-01-15",
                      "interim_disposition": "Do not claim QMD hybrid PASS; lexical fallback only",
                      "fix_shape": "Fix QMD index open path/permission; rerun index/search; accept only non-FALLBACK retrieval receipt",
                      "acceptance_method": "qmd-index exit 0; qmd-search hybrid/query receipt not FALLBACK"})
        elif cap.startswith("Parser"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "parse-mature capability declared AVAILABLE_CONFIGURED with configured runtime; not exercised on a real PDF/OOXML in this census",
                      "verification_level": "DECLARED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_RUN_IN_CENSUS",
                      "severity": "LOW", "not_checked": "real PDF/OOXML parsing and OCR locator preservation"})
        elif cap.startswith("U1"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "Local CKRS bridge acknowledged; u1_hit_claimed=false; SafeHttpGetFetcher negative tests exist; no real U1 HIT/endpoint configured",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "PASS (U1 tests in targeted 42; http/private/credential rejected)",
                      "evidence_paths": "AES/evidence/p2/U1-CHANNEL-REPORT.json; AES/tests/test_p2_u1.py",
                      "severity": "MEDIUM", "trigger": "authorized public U1 endpoint + allowlist + GET-only receipt",
                      "interim_disposition": "Local bridge only; never label as U1 HIT"})
        elif cap.startswith("Native host receipt"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "native-plan helper exists; fanout is Python fixture only; real host receipts must be captured per session (this census uses native subagents separately)",
                      "verification_level": "DECLARED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_APPLICABLE",
                      "severity": "MEDIUM", "evidence_paths": "receipts/ckrs-plugins-mounted.stdout.txt"})
        elif cap.startswith("KnowledgeStore"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Canonical knowledge_v1 runtime present and tested; semantic_pass=false boundary explicit",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "COVERED_BY_TESTS", "severity": "INFO"})
        elif cap.startswith("evidence-verify"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Commands registered; census runs report-audit/ledger-summary/manifest-build/verify and evidence-verify at R07",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "SEE_R07_RECEIPTS",
                      "severity": "INFO", "evidence_paths": "receipts/ckrs-*.json; ckrs-run/report-audit.json; ckrs-run/delivery-manifest.json"})
        else:
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "CKRS version/identity actual run; repo tree matches AES.lock; installed cache/stale duplicates are separate S2 rows",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED",
                      "severity": "INFO", "evidence_paths": "receipts/ckrs-version-repo-plugin-dist.stdout.txt; receipts/ckrs-version-mounted.stdout.txt"})

    # ---------------- plugins ----------------
    elif kind == "plugin_component":
        c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                  "classification_reason": "Repo plugin-dist manifest exists and matches its declared version/build; P2 pin tree/hash checked for AES; PA lock zip hashes checked; installed host drift is tracked in S2 rows",
                  "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED",
                  "severity": "INFO", "evidence_paths": f"{u['source_locator']}; probes/RESULTS.json#seal_restore",
                  "reachability_path": "host plugin loader -> plugin.json", "reachability_status": "REACHABLE"})

    # ---------------- AES control surfaces ----------------
    elif kind == "aes_control_surface":
        if cap.startswith("AES goal-to-deliverable"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "aes run facade exists and calls policy_engine.evaluate; full host-attested live rollout/PDP-PEP across every step not proven; claim ceiling TEST_ENV_ONLY",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_RUN_IN_CENSUS",
                      "reachability_path": "AES/src/aes/cli.py:run -> aes.r23.run_facade.run_goal", "reachability_status": "PARTIAL",
                      "severity": "MEDIUM", "trigger": "next MAKER turn: add end-to-end PDP/PEP trace + host receipt", "cost_tier": "M"})
        elif cap.startswith("AES P2"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "aes p2 has 14 commands and targeted 42 tests passed; P2 pipeline is not auto-invoked for every action and carries 6 non-blocking R1 advisories",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS (targeted p2 tests 42 passed)",
                      "reachability_path": "AES/src/aes/cli.py:p2 -> aes.p2.p2_cli", "reachability_status": "REACHABLE",
                      "evidence_paths": "receipts/aes-p2-help.stdout.txt; receipts/pytest-aes-full.json (targeted earlier 42 passed)",
                      "severity": "LOW"})
        elif cap.startswith("AES r23 gate"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "r23 command surface and AMBP r23 bindings exist; gate antiritual tests passed; structural only (not host attestation) as declared",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS (test_pev3_gate_antiritual targeted)",
                      "reachability_path": "AES/src/aes/cli.py:r23 -> aes.r23.ambp_r23", "reachability_status": "REACHABLE",
                      "severity": "INFO"})
        elif cap.startswith("AES policy pack PDP"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "Policy evaluator actual probe: 14/14 decision classes and 14/14 forbid rules match and flip on perturbation; full runtime PEP coverage not proven (evaluator is reachable via cli policy explain and run_facade)",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS (14 classes + 14 forbids + unknown->ESCALATE)",
                      "reachability_path": "AES/src/aes/cli.py:policy explain -> aes.r21.policy_runtime.explain -> policy_engine.evaluate; run_facade:636 -> policy_engine.evaluate",
                      "reachability_status": "PARTIAL", "evidence_paths": "probes/RESULTS.json#policy_classes; probes/RESULTS.json#policy_forbid",
                      "severity": "MEDIUM", "trigger": "next MAKER turn: prove PEP on every effect/claim path"})
        elif cap.startswith("AIKD"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "AIKD facts-only runtime exists as candidate partial preview; decision authority explicitly disabled and guard fails closed; seed AIKD facts-only no adjudication",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "PASS guard_aikd_use decision",
                      "severity": "MEDIUM", "seed_refs": seed_refs + ["SEED-AIKD"],
                      "evidence_paths": "receipts/ckrs-capabilities-mounted.stdout.txt; probes/RESULTS.json#transition_guards; AES/AMBP/governance/FOUR-TRANSITION-POINTS.json",
                      "owner_ticket": "MAKER-next-stage only after external NRTV/independent semantic check",
                      "trigger": "external NRTV trust root + independent semantic verification; otherwise remains no decision authority",
                      "interim_disposition": "facts-only M; never decision authority"})
        elif cap.startswith("CEE"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "CEE v1 exists as DESCRIPTIVE_ONLY layer; policy/profile explicitly forbid relative-advantage/release gate use; seed CEE description layer",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "COVERED_BY_CEE_TESTS",
                      "severity": "LOW", "seed_refs": seed_refs + ["SEED-CEE"],
                      "evidence_paths": "AES/core/profiles/aes-joint.json:cee_claim; AES/src/aes/cee_v1.py",
                      "trigger": "new Owner CR if anyone proposes CEE as decision gate",
                      "interim_disposition": "DESCRIPTIVE_ONLY; no superiority/relative-advantage claim"})
        elif cap.startswith("SBB"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "SBB v1 exists as side-effect-free library layer; not an installer or authority; seed SBB library layer",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "COVERED_BY_SBB_TESTS",
                      "severity": "LOW", "seed_refs": seed_refs + ["SEED-SBB"],
                      "evidence_paths": "AES/src/aes/sbb_v1.py; AES/core/profiles/aes-joint.json:tool_realization.sbb_side_effect_free",
                      "trigger": "new Owner CR if SBB install/authority proposed",
                      "interim_disposition": "Library only; side-effect free"})
        elif cap.startswith("OPA/Cedar"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "Pinned stdlib policy engine only; OPA/Cedar runtime imports forbidden by dependency-free guard; transition points disabled; seed evaluator OPA/Cedar",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS transition guards OPA/Cedar disabled",
                      "severity": "MEDIUM", "seed_refs": seed_refs + ["SEED-OPA-CEDAR"],
                      "evidence_paths": "AES/src/aes/r21/policy_runtime.py:4411-4434; probes/RESULTS.json#transition_guards",
                      "trigger": "new CR + version/digest pin + shadow parity + deny-bypass negative + rollback + two independent reviews",
                      "interim_disposition": "OPA shadow only; Cedar not installed; no runtime enforcement"})
        elif cap.startswith("Wave5"):
            c.update({"existence_flow": "FAIL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "Wave5 eval explicitly excluded/deferred in P2 scope/transition receipt; decision predates census; claim downgraded; seed Wave5 exclusion",
                      "verification_level": "DECLARED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_APPLICABLE",
                      "severity": "LOW", "seed_refs": seed_refs + ["SEED-WAVE5"],
                      "evidence_paths": "AES/evidence/p2/TRANSITION-GUARD-RECEIPT.json; construction/AES-P2-UPGRADE-2026-12-29-01/SCOPE-RECONCILIATION.tsv:19",
                      "trigger": "later phase eval authorization", "expiry": "2027-01-31",
                      "interim_disposition": "EXCLUDED_DEFERRED_TO_LATER_PHASE; not claimed complete"})

    # ---------------- installed / repo / tag / remote ----------------
    elif kind == "installed_drift":
        if cap.startswith("Codex active marketplace AES"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Active Codex marketplace/cache AES is r23-20261227 (824 files) not frozen P2 p2-20261229 (901 files); 77 files missing, 16 changed; P2 installed e2e only verified a temp extracted install, not the active host cache",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "OVERCLAIM (installed=P2 parity implied by sealed e2e not true for active cache)",
                      "negative_probe": "doctor on cache CKRS fails BINDING_MISMATCH; AES cache lacks P2 modules",
                      "severity": "HIGH", "fix_shape": "Owner-authorized plugin marketplace/cache refresh to P2 + doctor/readback; verify 901-file tree 99b32550",
                      "cost_tier": "S", "acceptance_method": "installed_tree_mapping(active_cache)==p2 pin && aes doctor ok; negative stale r23 must fail",
                      "owner_ticket": "RESIDUAL-NEW-INSTALL-DRIFT-CODEX-AES",
                      "trigger": "before next host plugin session or any installed=P2 parity claim", "expiry": "2027-01-15",
                      "post_expiry_consequence": "reclassify as expired installed drift; block installed parity claims",
                      "interim_disposition": "Use repo P2 via PYTHONPATH; do not claim active Codex plugin is P2",
                      "evidence_paths": "probes/RESULTS.json#installed_diff.aes_cache_r23_vs_repo_p2; receipts/git-state.json"})
        elif cap.startswith("Codex active marketplace CKRS"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Active Codex cache CKRS r23 tree 61aad57f/71 files differs from pinned c3c33712/73 files; doctor --ckrs-root on cache returns ok=false BINDING_MISMATCH",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "OVERCLAIM if installed considered pinned",
                      "negative_probe": "PASS (doctor cache exit 1 BINDING_MISMATCH)", "severity": "HIGH",
                      "fix_shape": "Refresh CKRS plugin in marketplace/cache to p1-20261228 73 files tree c3c33712; keep LF variant acceptance",
                      "cost_tier": "S", "acceptance_method": "aes doctor --ckrs-root <installed ckrs> ok=true; tree c3c33712",
                      "owner_ticket": "RESIDUAL-NEW-INSTALL-DRIFT-CODEX-CKRS",
                      "trigger": "before next host plugin session or any installed=CKRS-0.9.0-p1 parity claim", "expiry": "2027-01-15",
                      "post_expiry_consequence": "reclassify expired; block parity claim",
                      "interim_disposition": "Use repo plugin-dist; host cache CKRS is not pinned",
                      "evidence_paths": "receipts/aes-doctor-ckrs-cache-v112.stdout.txt; probes/RESULTS.json#installed_diff.ckrs_cache_r23_vs_repo_p1"})
        elif cap.startswith("Codex active marketplace PA"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Active Codex cache matches repo plugin-dist for this PA plugin (62/62 or 64/64 files, identical hashes)",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED",
                      "severity": "INFO", "evidence_paths": "probes/RESULTS.json#installed_diff"})
        elif cap.startswith("Stale duplicate Codex cache"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RETIRE",
                      "classification_reason": "Old CKRS r20 cache (59 files, tree f7a86329) remains in created-by-me-remote and is referenced by skill index r4/r7; duplicate stale install, not the pinned runtime",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "DUPLICATE_STALE (not overclaimed by P2 docs but host skill list still exposes it)",
                      "negative_probe": "ckrs version tree f7a86329 != pinned", "severity": "MEDIUM",
                      "fix_shape": "Owner-authorized retire/remove stale cache entry; keep evidence note; no canonical repo change",
                      "cost_tier": "S", "acceptance_method": "host plugin list/skill index has only pinned CKRS tree c3c33712",
                      "owner_ticket": "RETIRE-STALE-CKRS-CACHE-R20", "trigger": "next host plugin hygiene window",
                      "expiry": "2027-01-31", "post_expiry_consequence": "reclassify; stale duplicate may shadow pinned CKRS",
                      "interim_disposition": "Do not use created-by-me-remote CKRS; pinned repo/cache tree only",
                      "evidence_paths": "receipts/ckrs-version-mounted.stdout.txt (created-by-me-remote); probes/RESULTS.json"})
        elif cap.startswith("Claude Code seat stable mount"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Seat2 mount is AES r20-20261226 (766 files), not P1/P2; P2 e2e explicitly records drift with no parity claim",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT (drift disclosed in P2 e2e)",
                      "negative_probe": "three_site disposition shows DRIFT_RECORDED_NOT_SILENTLY_UPDATED",
                      "severity": "MEDIUM", "fix_shape": "Owner-authorized refresh of seat2 mount to P2 + tree/doctor readback",
                      "cost_tier": "S", "acceptance_method": "seat2 plugin.json buildRevision p2-20261229 + AES tree pin 99b32550",
                      "owner_ticket": "RESIDUAL-NEW-SEAT2-MOUNT-R20", "trigger": "before claiming seat2 parity or running seat2 on P2",
                      "expiry": "2027-01-15", "post_expiry_consequence": "reclassify; block seat2 P2 claims",
                      "interim_disposition": "Seat2 is r20 historical; read-only CLI adapter only",
                      "evidence_paths": "AES/evidence/p2/INSTALLED-FINGERPRINT-E2E.json; fleet/seat2-claude-code/mount/aes-stable-1.1.2/aes/plugin.json"})
        elif cap.startswith("Hermes trial install"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "Historical Hermes r20 trial 29/29 PASS (2026-12-26), explicitly TEST_ENV_ONLY; not refreshed to P1/P2; README dated and bounded",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED",
                      "severity": "LOW", "seed_refs": [],
                      "trigger": "Owner requests Hermes refresh to P2", "expiry": "2027-01-31",
                      "interim_disposition": "Historical trial evidence only; no Hermes P2 claim",
                      "evidence_paths": "hermes-aes-fullstack-trial-2026-12-26-final/README.md; hermes-aes-fullstack-trial-2026-12-26-final/trial/logs/RUN-SUMMARY.json"})
        elif cap.startswith("Muse VM edition"):
            c.update({"existence_flow": "UNKNOWN", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "Muse VM is remote/unreachable without authorized channel; historical 2026-12-24 doc records LF official-zip doctor failure and local-folder overlay workaround; no P2 status",
                      "verification_level": "UNVERIFIED", "claim_drift": "UNVERIFIED_REMOTE",
                      "negative_probe": "NOT_RUN", "severity": "MEDIUM",
                      "trigger": "authorized remote readback channel exists (Owner-provided)", "expiry": "2027-01-31",
                      "post_expiry_consequence": "reclassify; keep UNVERIFIED_REMOTE; never claim parity",
                      "interim_disposition": "Assume UNVERIFIED; no parity claim",
                      "not_checked": "Muse VM remote tree/doctor/loop status",
                      "evidence_paths": "MUSE-EDITION-2026-12-24/AES_MUSE版_本地資料夾安裝_2026-12-24.md; AES/evidence/p2/INSTALLED-FINGERPRINT-E2E.json"})
        elif cap.startswith("AES git tag"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Tag v1.1.2-p2-20261229 points to sealed b21af0e; HEAD 5556779 adds 2 post-seal evidence commits; worktree clean; explained by seal policy",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED",
                      "severity": "INFO", "evidence_paths": "receipts/git-state.json; probes/RESULTS.json#subject_digest"})
        elif cap.startswith("AES-CKRS git tag"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "AES.lock pairs source_commit a5395c0 with release_tag v0.9.0-r23-20261227, but tag points 07f8187 (4 commits earlier); tag v0.9.0 points b6f53da; README still says build r20",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "TAG_COMMIT_DRIFT",
                      "negative_probe": "git rev-parse tags mismatch", "severity": "MEDIUM",
                      "fix_shape": "Reconcile lock/doc tag vs commit (place new tag on HEAD or record superseded tag); no history rewrite",
                      "cost_tier": "S", "acceptance_method": "lock tag resolves to source_commit or documented superseded mapping; README matches plugin.json",
                      "owner_ticket": "RESIDUAL-NEW-CKRS-TAG-COMMIT-DRIFT", "trigger": "before citing CKRS tag as pinned release identity",
                      "expiry": "2027-01-15", "post_expiry_consequence": "reclassify; block tag-based identity claims",
                      "interim_disposition": "Cite commit a5395c0 and tree c3c33712, not tag alone",
                      "evidence_paths": "receipts/git-state.json; AES/core/AES.lock.json"})
        elif cap.startswith("AES-PA-ASES git tag"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "PA tag v0.1.0-r23-20261228-p0r8 points at HEAD 9e1dbb5; no remote (upstream removed); clean worktree",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED",
                      "severity": "INFO", "evidence_paths": "receipts/git-state.json"})
        elif cap.startswith("AES origin remote"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "AES origin points to shw097-team/AES; AES-CKRS/AES-PA-ASES have no remote; no network/push performed in census",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED",
                      "severity": "INFO", "evidence_paths": "receipts/git-state.json"})
        else:
            c.update({"existence_flow": "UNKNOWN", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "Installed/repo drift row requires follow-up", "verification_level": "DECLARED"})

    # ---------------- doc claims ----------------
    elif kind == "doc_claim":
        if cap.startswith("AES README says Current release"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "README says Current release AES 1.1.2 build r20-20261226 / tag v1.1.2; frozen subject is P2 p2-20261229 / tag v1.1.2-p2-20261229",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "STALE_DOC", "severity": "MEDIUM",
                      "claim_verbatim": "Current release: AES `1.1.2` · build `r20-20261226` · ... tag `v1.1.2`",
                      "claim_locator": "AES/README.md:7-9", "fix_shape": "Doc correction to P2 tag/build + delta review; no code change",
                      "cost_tier": "S", "owner_ticket": "RESIDUAL-NEW-DOC-STALE-AES-README",
                      "trigger": "before any consumer uses README as current-version truth", "expiry": "2027-01-15",
                      "post_expiry_consequence": "reclassify; version truth remains canonical pin only",
                      "interim_disposition": "Use core/p2-delivery-pin.json, AES.lock and aes version as truth; README is stale",
                      "evidence_paths": "AES/README.md; AES/core/p2-delivery-pin.json; receipts/git-state.json"})
        elif cap.startswith("AES README says CKRS 0.9.0 GPT package"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "README cites 58-file CKRS zip/tree 7ed12f; repo plugin-dist is p1-20261228 73 files/tree c3c33712; old r20 artifacts retained historically",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "STALE_DOC", "severity": "MEDIUM",
                      "fix_shape": "Doc correction to current CKRS p1 plugin-dist/zip; keep r20 historical note",
                      "cost_tier": "S", "owner_ticket": "RESIDUAL-NEW-DOC-STALE-CKRS-TREE",
                      "trigger": "before citing tree/manifest hashes from AES README", "expiry": "2027-01-15",
                      "interim_disposition": "Use AES.lock/plugin-dist/ckrs version as truth",
                      "evidence_paths": "AES/README.md:13-16; AES/core/AES.lock.json; receipts/ckrs-version-repo-plugin-dist.stdout.txt"})
        elif cap.startswith("AES README carries r23"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "README/AGENTS document r23/r22 but have no P2 section; under-documentation, no overclaim of P2 completion",
                      "verification_level": "DECLARED", "claim_drift": "UNDERCLAIM_MISSING_P2", "severity": "LOW",
                      "owner_ticket": "RESIDUAL-NEW-DOC-MISSING-P2", "trigger": "next doc sync", "expiry": "2027-01-15",
                      "interim_disposition": "P2 truth only in pins/evidence; docs lag",
                      "evidence_paths": "AES/README.md; AES/AGENTS.md; AES/evidence/p2/P2-CLOSURE.json"})
        elif cap.startswith("AES AGENTS.md status"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "AGENTS status table carries r23/r20/1.1.2; claim ceiling TEST_ENV_ONLY honest; no P2 owner acceptance update",
                      "verification_level": "DECLARED", "claim_drift": "STALE_STATUS", "severity": "LOW",
                      "owner_ticket": "RESIDUAL-NEW-DOC-AGENTS-P2", "trigger": "next doc sync / agent session", "expiry": "2027-01-15",
                      "interim_disposition": "Do not cite AGENTS as P2 seal status", "evidence_paths": "AES/AGENTS.md:38-50"})
        elif cap.startswith("AES GLOSSARY"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Glossary definitions match policy/claim ceiling; no overclaim",
                      "verification_level": "DECLARED", "claim_drift": "NO_DRIFT", "severity": "INFO",
                      "evidence_paths": "AES/GLOSSARY.md"})
        elif cap.startswith("AES-CKRS README"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "CKRS README claims current 0.9.0 build r20-20261226, 58 files, tree 7ed12f; repo plugin-dist is p1-20261228, 73 files, tree c3c33712; tag v0.9.0 points older commit",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "STALE_DOC", "severity": "MEDIUM",
                      "fix_shape": "Doc correction to current build/tree/tag mapping; no code change",
                      "cost_tier": "S", "owner_ticket": "RESIDUAL-NEW-DOC-STALE-CKRS-README",
                      "trigger": "before quoting CKRS identity from README", "expiry": "2027-01-15",
                      "interim_disposition": "Use plugin-dist/ckrs/plugin.json + ckrs version + lock c3c33712",
                      "evidence_paths": "AES-CKRS/README.md:3-12; receipts/ckrs-version-repo-plugin-dist.stdout.txt"})
        elif cap.startswith("AES-CKRS STATUS"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "STATUS/RELEASE-STATUS claim build r20-20261226/tree 7ed12f; current repo plugin-dist p1-20261228 tree c3c33712",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "STALE_DOC", "severity": "MEDIUM",
                      "owner_ticket": "RESIDUAL-NEW-DOC-STALE-CKRS-STATUS", "trigger": "next doc sync", "expiry": "2027-01-15",
                      "interim_disposition": "Use runtime version receipt", "evidence_paths": "AES-CKRS/STATUS.md; AES-CKRS/RELEASE-STATUS.md"})
        elif cap.startswith("AES-CKRS VERSION.json"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "VERSION.json updated_at 2026-12-26 still records r20-20261226 / tree 7ed12f; not updated for r23/p1-20261228",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "STALE_VERSION_FILE", "severity": "MEDIUM",
                      "owner_ticket": "RESIDUAL-NEW-DOC-STALE-CKRS-VERSION", "trigger": "next release/doc sync", "expiry": "2027-01-15",
                      "interim_disposition": "Treat VERSION.json as historical r20 record; use lock/plugin-dist",
                      "evidence_paths": "AES-CKRS/VERSION.json"})
        elif cap.startswith("PA Blueprint Compiler"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "PA README/QUALIFICATION-STATUS declare local/tested limits consistent with plugin-dist r23; no release overclaim",
                      "verification_level": "DECLARED", "claim_drift": "NO_DRIFT", "severity": "INFO",
                      "evidence_paths": "AES-PA-ASES/README.md; AES-PA-ASES/QUALIFICATION-STATUS.md"})
        elif cap.startswith("Plugin manifests"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Plugin manifests report actual plugin-dist revisions p2-20261229 / p1-20261228 / r23-20261227; docs lag but manifests truthful",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "severity": "INFO",
                      "evidence_paths": "AES/plugin-dist/aes/plugin.json; AES-CKRS/plugin-dist/ckrs/plugin.json; AES-PA-ASES/plugin-dist/*/plugin.json"})
        elif cap.startswith("Evidence TSV"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "r23 generated acceptance.tsv still NOT_RUN while P1 closeout marks WP-PEV3 done; registry status stale (underclaim), counts exact",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "STALE_STATUS", "severity": "MEDIUM",
                      "owner_ticket": "RESIDUAL-NEW-R23-GENERATED-STATUS", "trigger": "next AMBP registry regeneration", "expiry": "2027-01-15",
                      "interim_disposition": "Use P1 closeout evidence + sealed tests, not generated acceptance status",
                      "evidence_paths": "AES/AMBP/r23/generated/acceptance.tsv; construction/AES-P1-UPGRADE-2026-12-28-01/TASKS.tsv"})

    # ---------------- host adaptation ----------------
    elif kind == "host_adapter":
        if cap.startswith("Codex native host"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Host config loads marketplace aes-fullstack-v112-20261226 (r23 build), not P2; host_authenticity_verified=false; doctor structural only",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "INSTALLED_DRIFT", "severity": "HIGH",
                      "owner_ticket": "RESIDUAL-NEW-INSTALL-DRIFT-CODEX-AES", "trigger": "before claiming Codex host P2 parity",
                      "expiry": "2027-01-15", "interim_disposition": "Codex host loads r23; cluster subject is repo P2; no host attestation",
                      "evidence_paths": "receipts/aes-doctor.stdout.txt; probes/RESULTS.json#installed_diff"})
        elif cap.startswith("Claude Code seat thin adapter"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Thin adapter exists and is read-only; mount is r20 not P2; no P2 install on seat",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "severity": "MEDIUM",
                      "owner_ticket": "RESIDUAL-NEW-SEAT2-MOUNT-R20", "trigger": "before P2 seat2 use", "expiry": "2027-01-15",
                      "interim_disposition": "Read-only CLI adapter only; r20 mount",
                      "evidence_paths": "fleet/seat2-claude-code/aes-adapter/aes_thin_adapter.py; fleet/seat2-claude-code/specs/ADAPTER-SPEC.md"})
        elif cap.startswith("Hermes host bridge"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "Historical Hermes bridge tested 2026-12-26 with 29/29; not P2; host authenticity false",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "severity": "LOW",
                      "trigger": "Owner requests Hermes P2 bridge refresh", "expiry": "2027-01-31",
                      "interim_disposition": "Historical evidence only", "evidence_paths": "hermes-aes-fullstack-trial-2026-12-26-final/tools/hermes_aes_host_bridge.py"})
        elif cap.startswith("Muse VM host bridge"):
            c.update({"existence_flow": "UNKNOWN", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "Muse bridge historical 2026-12-24; remote VM unverified; no P2 channel",
                      "verification_level": "UNVERIFIED", "claim_drift": "UNVERIFIED_REMOTE", "severity": "MEDIUM",
                      "trigger": "authorized remote channel", "expiry": "2027-01-31",
                      "interim_disposition": "Remote unverified", "evidence_paths": "MUSE-EDITION-2026-12-24/aes-muse-bridge-1.0.0-muse.2.manifest.json"})
        elif cap.startswith("AES host-probe"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "host-probe is structural tools-list probe; explicitly not host attestation; portable fallback tested",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "severity": "INFO",
                      "evidence_paths": "AES/src/aes/host_adapter.py; AES/src/aes/host_v1.py"})
        elif cap.startswith("AES child_runtime"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "child_runtime resolver actual run via doctor accepted repo CKRS (tree variant exact) and rejected cache r23 BINDING_MISMATCH; fail-closed ambiguity",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS doctor cache exit 1",
                      "severity": "INFO", "evidence_paths": "receipts/aes-doctor-ckrs-repo.stdout.txt; receipts/aes-doctor-ckrs-cache-v112.stdout.txt"})

    # ---------------- second seat ----------------
    elif kind == "second_seat":
        if cap.startswith("Orca Manual"):
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "Orca Manual read-only profile static 51/51 pass; live apply BLOCKED_OWNER_MUST_OPEN; T13 says Orca V5 not done; direct harness formalized",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "PASS --require-live exits 3 BLOCKED_OWNER_MUST_OPEN",
                      "severity": "MEDIUM", "seed_refs": seed_refs + ["SEED-R-P1-02"],
                      "trigger": "Owner explicitly reopens Orca V5 or provides Orca live readback", "expiry": "2027-01-15",
                      "interim_disposition": "Static only; no Orca live claim",
                      "evidence_paths": "fleet/seat2-claude-code/specs/ORCA-READONLY-PROFILE.md; fleet/seat2-claude-code/trial/raw/V5-orca-require-live.txt"})
        elif cap.startswith("R-P1-02"):
            c.update({"existence_flow": "FAIL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "R-P1-02 Orca V5 live apply/worker-start BLOCKED_OWNER_MUST_OPEN; P2 T13 Owner direction Orca V5 not done / direct harness; not in signed residual ledger; seed R-P1-02",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT (blocked status explicit; P1 ledger/backlog consistency gap tracked elsewhere)",
                      "negative_probe": "PASS V5 live exit 3 BLOCKED_OWNER_MUST_OPEN",
                      "severity": "HIGH", "seed_refs": seed_refs + ["SEED-R-P1-02"],
                      "owner_ticket": "T13 owner direction; revisit only if Owner reopens Orca V5",
                      "trigger": "Owner reopens Orca live second seat or requires Orca live for S signing", "expiry": "2027-01-15",
                      "post_expiry_consequence": "reclassify as missing/blocked if Orca live claimed",
                      "interim_disposition": "Orca V5 not done; direct Claude Code read-only harness used; no Orca live claim",
                      "evidence_paths": "AES/AMBP/governance/P1-BACKLOG.tsv:20; construction/AES-P2-UPGRADE-2026-12-29-01/TASKS.tsv:T13; fleet/seat2-claude-code/trial/raw/V5-orca-require-live.txt"})
        elif cap.startswith("Direct Claude Code"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Direct read-only Claude Code harness exists with real receipts; unsigned cross-harness, same model family (deepseek-v4.1-flash) so independence is downgraded; not separate OS principal (R-P1-01)",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT (explicitly labelled unsigned cross-harness)",
                      "negative_probe": "COVERED_BY_TRIAL_RECEIPTS", "severity": "MEDIUM",
                      "owner_ticket": "R-P1-01 residual",
                      "trigger": "independent OS principal / cross-family reviewer available", "expiry": "2027-01-15",
                      "interim_disposition": "Use as unsigned cross-harness review only; never call it independent OS principal",
                      "evidence_paths": "AES/evidence/p2/DIRECT-REVIEW-HARNESS.json; AES/evidence/p2/EXTERNAL-REVIEW-DELTA.json"})
        elif cap.startswith("Seat2 isolated trial"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "Seat2 trial V1-V6 historical receipts: V6 PASS; V5 Orca live BLOCKED_OWNER_MUST_OPEN; not P2",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "severity": "LOW",
                      "trigger": "Owner requests seat2 P2 trial", "expiry": "2027-01-31",
                      "interim_disposition": "Historical trial only", "evidence_paths": "fleet/seat2-claude-code/trial/raw/; fleet/seat2-claude-code/receipts/TRIAL-RECEIPT.json"})
        elif cap.startswith("Seat3 OpenCode"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "Seat3 standby and OMP trial are trial-only (localhost mock); same model family bounded; not enabled for real L2 dispatch",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "severity": "MEDIUM",
                      "seed_refs": ["R-FLEET-04", "R-FLEET-06", "R-FLEET-05"],
                      "trigger": "real provider trial + Owner authorization before OMP L2 dispatch", "expiry": "2027-01-31",
                      "interim_disposition": "Standby/trial only; no real dispatch claim",
                      "evidence_paths": "fleet/seat3-opencode/STANDBY-RULES.md; fleet/l1l2-lite/omp-isolated-trial/README.md"})
        elif cap.startswith("Second-seat dual-run"):
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": "T02 dual-run + Tuned package candidate; active_routing_changed=false; owner_acceptance PENDING; model chain not switched",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "severity": "MEDIUM",
                      "owner_ticket": "MODEL-CHAIN-DECISION owner accept/reject",
                      "trigger": "Owner ACCEPT/REJECT model chain candidate (TUNED-PACKAGE / MODEL-CHAIN-DECISION)",
                      "expiry": "2027-01-15", "single_act": "Owner ACCEPT or REJECT MODEL-CHAIN-DECISION",
                      "not_pressed_consequence": "Direct official route remains; router fallback-only; no active routing change",
                      "petition_ready": True, "petition_ref": "AES/evidence/p2/MODEL-CHAIN-DECISION.json",
                      "interim_disposition": "Candidate only; no active routing change",
                      "evidence_paths": "AES/evidence/p2/MODEL-CHAIN-DECISION.json; AES/evidence/p2/TUNED-PACKAGE.json; construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T02/DUAL-RUN-DIFF.json"})

    # ---------------- policy clauses ----------------
    elif kind in ("policy_decision_class", "policy_forbid", "policy_escalation", "policy_amendment", "policy_core_block", "policy_gap", "policy_boundary"):
        if kind == "policy_decision_class":
            cid = legacy.split(":", 1)[1] if ":" in legacy else ""
            pr = policy_classes.get(cid, {})
            loc_line, quote = find_line(AES / "core/policies/aes-owner-policy-pack.v1.0.json", f'"class_id": "{cid}"')
            c["claim_verbatim"] = quote or c["capability"]
            c["claim_locator"] = loc_line
            c["claim_level"] = "DECLARED_POLICY"
            c["proof_level"] = "ACTUAL_RUN" if pr.get("ok") else "DECLARED"
            c["evidence_grade"] = "SYSTEM_RECEIPT"
            c["evidence_freshness"] = "FRESH_SAME_SUBJECT"
            c["evidence_paths"] = f"probes/RESULTS.json#policy_classes[{cid}]"
            c["reachability_path"] = "AES/src/aes/cli.py:policy explain -> aes.r21.policy_runtime.explain -> policy_engine.evaluate; run_facade.py:636 -> policy_engine.evaluate"
            c["reachability_status"] = "PARTIAL"
            c["existence_flow"] = "PASS" if pr.get("ok") else "FAIL"
            c["verification_level"] = "ACTUAL_RUN" if pr.get("ok") else "DECLARED"
            c["negative_probe"] = (f"PASS evaluate verdict={pr.get('result',{}).get('verdict')} perturb_changed={pr.get('perturbation_changed')}" if pr.get("ok") else "FAIL")
            c["test_strength_evidence"] = "policy_engine probe actual evaluate + perturbation; AES collect=974; targeted 42 passed"
            if cid == "DC-PUSH-RESEARCH-BRANCH":
                c.update({"truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "PATCH_BASE",
                          "classification_reason": "Policy has no visibility/remote_owner/audience facts; GIT_PUSH_BRANCH OWNER_BRANCH with required evidence evaluates AUTO even for a public repo (probe). Contradicts CLASS-R-01/public-release boundary.",
                          "claim_drift": "OVERCLAIM (branch push AUTO cannot distinguish public repo)",
                          "severity": "HIGH", "cost_tier": "M",
                          "fix_shape": "Add visibility/remote_owner/audience facts; public/unknown repo branch push -> ESCALATE or FORBID; add negative probe; delta revalidation",
                          "acceptance_method": "Probe public repo branch push with all evidence -> must not AUTO; require ESCALATE/FORBID; regression suite green",
                          "owner_ticket": "PATCH-BASE-CLASS-R-01-VISIBILITY",
                          "trigger": "Owner authorizes baseline patch (fake-completion-class safety gap)",
                          "expiry": "next subject change or 2027-01-15",
                          "post_expiry_consequence": "reclassify as expired safety gap; block public-repo branch push claims",
                          "interim_disposition": "Do not rely on branch-push AUTO; treat public/unknown repo push as Owner gate; no push performed",
                          "negative_probe": "PASS visibility_gap probe verdict=AUTO (gap reproduced)",
                          "evidence_paths": "probes/RESULTS.json#policy_visibility_gap; AES/AMBP/governance/P1-BACKLOG.tsv:12"})
            else:
                c.update({"truth_axis": "FULL_SET" if pr.get("ok") else "HALF_SET_MASQUERADING",
                          "disposition_axis": "NONE_NO_GAP" if pr.get("ok") else "PATCH_BASE",
                          "classification_reason": f"Policy clause present and evaluator probe matched default verdict {pr.get('default_verdict')}; perturb changes outcome" if pr.get("ok") else "Policy clause probe failed",
                          "claim_drift": "NO_DRIFT" if pr.get("ok") else "PROBE_FAIL",
                          "severity": "INFO" if pr.get("ok") else "HIGH"})
        elif kind == "policy_forbid":
            rid = legacy.split(":", 1)[1] if ":" in legacy else ""
            pr = policy_forbid.get(rid, {})
            loc_line, quote = find_line(AES / "core/policies/aes-owner-policy-pack.v1.0.json", f'"rule_id": "{rid}"')
            c["claim_verbatim"] = quote or c["capability"]
            c["claim_locator"] = loc_line
            c["claim_level"] = "DECLARED_POLICY"
            c["proof_level"] = "ACTUAL_RUN" if pr.get("ok") else "DECLARED"
            c["evidence_grade"] = "SYSTEM_RECEIPT"
            c["evidence_freshness"] = "FRESH_SAME_SUBJECT"
            c["evidence_paths"] = f"probes/RESULTS.json#policy_forbid[{rid}]"
            c["reachability_path"] = "AES/src/aes/cli.py:policy explain -> policy_runtime.explain -> policy_engine.evaluate"
            c["reachability_status"] = "PARTIAL"
            c["existence_flow"] = "PASS" if pr.get("ok") else "FAIL"
            c["verification_level"] = "ACTUAL_RUN" if pr.get("ok") else "DECLARED"
            c["negative_probe"] = (f"PASS evaluate verdict=FORBID matched={pr.get('matched')} perturb_changed={pr.get('perturbation_changed')}" if pr.get("ok") else "FAIL")
            c.update({"truth_axis": "FULL_SET" if pr.get("ok") else "HALF_SET_MASQUERADING",
                      "disposition_axis": "NONE_NO_GAP" if pr.get("ok") else "PATCH_BASE",
                      "classification_reason": "Forbid rule evaluated FORBID with matching rule_id and perturbation changes outcome" if pr.get("ok") else "Forbid probe failed",
                      "claim_drift": "NO_DRIFT" if pr.get("ok") else "PROBE_FAIL",
                      "severity": "INFO" if pr.get("ok") else "HIGH",
                      "test_strength_evidence": "policy_engine forbidden probe actual evaluate + perturbation"})
        elif kind == "policy_escalation":
            ex = legacy.split(":", 1)[1] if ":" in legacy else ""
            c["claim_verbatim"] = f"exception_class {ex}"
            c["claim_locator"] = find_line(AES / "core/policies/aes-owner-policy-pack.v1.0.json", f'"{ex}"')[0]
            c["evidence_paths"] = "probes/RESULTS.json#policy_escalation_unknown"
            if ex == "POLICY_NOT_COVERED":
                c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                          "classification_reason": "Unknown action evaluates ESCALATE R-ESC-POLICY-NOT-COVERED; however PRIVATE-ENOUGH-v3 V3-06 says POLICY_NOT_COVERED should be internal SAFE_HOLD, while policy pack v1.0 marks owner_facing=true → v3/policy gap",
                          "claim_drift": "V3_POLICY_DRIFT", "verification_level": "ACTUAL_RUN",
                          "negative_probe": f"PASS unknown action -> {probes['policy_escalation_unknown'].get('rule_id')}",
                          "severity": "MEDIUM", "trigger": "next policy amendment aligning with v3 safe-hold", "expiry": "2027-01-31",
                          "interim_disposition": "Unknown action fail-closed ESCALATE; do not claim zero-decision-tax fully closed"})
            elif ex == "BUDGET_OVERRUN":
                c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                          "classification_reason": "Escalation class exists; budget hard caps are null / calibration PENDING so threshold cannot fire mechanically yet",
                          "claim_drift": "NO_DRIFT (caps explicitly null)", "verification_level": "DECLARED",
                          "negative_probe": "NOT_RUN (caps null)", "severity": "LOW",
                          "trigger": "budget calibration values adopted", "expiry": "2027-01-31",
                          "interim_disposition": "Budget caps null; no false precision"})
            else:
                c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                          "classification_reason": "Escalation exception class present and owner-facing as declared; fail-closed default",
                          "claim_drift": "NO_DRIFT", "verification_level": "TESTED", "negative_probe": "COVERED_BY_POLICY_TESTS",
                          "severity": "INFO"})
        elif kind == "policy_amendment":
            c["claim_verbatim"] = f"amendment class {legacy.split(':',1)[-1]}"
            c["claim_locator"] = find_line(AES / "core/policies/aes-owner-policy-pack.v1.0.json", f'"{legacy.split(":",1)[-1]}"')[0]
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "Amendment class defined in policy pack; guardian/replay enforcement is not independently exercised in this census; limited pre-delegation is policy text only",
                      "verification_level": "DECLARED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_RUN_IN_CENSUS",
                      "severity": "LOW", "trigger": "next policy amendment test with guardian+replay receipts",
                      "interim_disposition": "Policy text valid; do not claim amendment automation verified"})
        elif kind == "policy_core_block":
            key = legacy.split(":", 1)[-1]
            c["claim_verbatim"] = f"policy block {key}"
            c["claim_locator"] = f"AES/core/policies/aes-owner-policy-pack.v1.0.json#{key}"
            if key == "budget_model":
                c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                          "classification_reason": "Budget model present; hard caps null / calibration PENDING; anti-splitting defined in text",
                          "verification_level": "DECLARED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_RUN (caps null)",
                          "severity": "LOW", "trigger": "budget calibration review", "expiry": "2027-01-31",
                          "interim_disposition": "Caps null, NOT zero; no budget enforcement claim"})
            elif key == "facts_model":
                c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                          "classification_reason": "Facts schema required; self-report never authorizes; unknown fails closed; evaluator enforces schema via facts_problems",
                          "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "COVERED_BY_POLICY_TESTS",
                          "severity": "INFO"})
            elif key == "receipt_model":
                c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                          "classification_reason": "AES_POLICY_DECISION_V1 deterministic receipt hash chain defined; policy engine returns receipt fields/digests; evaluator probed",
                          "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "COVERED_BY_POLICY_TESTS",
                          "severity": "INFO"})
            else:  # odd
                c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                          "classification_reason": "ODD private single owner/in-scope contexts match claim ceiling; out-of-scope FORBID",
                          "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "COVERED_BY_POLICY_TESTS",
                          "severity": "INFO"})
        elif kind == "policy_gap":
            c.update({"existence_flow": "FAIL", "truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "PATCH_BASE",
                      "classification_reason": "CLASS-R-01 in P1-BACKLOG is DISPOSITIONED_P1 with NONE residual and no policy change/ledger entry; policy evaluator allows GIT_PUSH_BRANCH OWNER_BRANCH AUTO with evidence even for public repo (probe). Seed CLASS-R-01 not actually wired.",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "OVERCLAIM (DISPOSITIONED_P1 without implementation/ledger)",
                      "negative_probe": "PASS gap reproduced: GIT_PUSH_BRANCH OWNER_BRANCH with evidence -> AUTO",
                      "severity": "HIGH", "cost_tier": "M",
                      "fix_shape": "Add repo visibility/remote_owner/audience objective facts; public/unknown repo branch push -> ESCALATE/FORBID; update policy tests and negative probe; delta revalidation",
                      "acceptance_method": "Policy probe public repo branch push must not be AUTO; policy/tests updated; ledger/backlog exact reconcile",
                      "owner_ticket": "PATCH-BASE-POLICY-CLASS-R-01",
                      "trigger": "Owner authorizes baseline patch (fake-completion-class safety gap)", "expiry": "2027-01-15",
                      "post_expiry_consequence": "reclassify as expired safety gap; block any public-push auto claim",
                      "interim_disposition": "Treat public/unknown repo push as Owner gate; no push performed",
                      "evidence_paths": "AES/AMBP/governance/P1-BACKLOG.tsv:12; probes/RESULTS.json#policy_visibility_gap",
                      "claim_verbatim": "CLASS-R-01 ... DISPOSITIONED_P1 ... NONE ... 发布／對外動作（含 public repo branch/main/tag/package/deploy/share/pay/data upload）",
                      "claim_locator": "AES/AMBP/governance/P1-BACKLOG.tsv:12",
                      "seed_refs": ["SEED-CLASS-R-01"]})
        elif kind == "policy_boundary":
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "OPA shadow only/Cedar not installed; policy_runtime require_policy_dependency_free forbids imports; transition guards fail closed; seed evaluator OPA/Cedar",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS transition guards disabled",
                      "severity": "MEDIUM", "seed_refs": ["SEED-OPA-CEDAR"],
                      "evidence_paths": "probes/RESULTS.json#transition_guards; AES/src/aes/r21/policy_runtime.py:4411-4434",
                      "trigger": "new CR + shadow parity + deny-bypass negative + rollback + two independent reviews",
                      "expiry": "2027-01-31", "interim_disposition": "Pinned stdlib engine; OPA/Cedar not authoritative"})

    # ---------------- AMBP r23 requirements ----------------
    elif kind == "r23_requirement":
        rid = legacy
        o = oracle_by_req.get(rid, {})
        node = o.get("test_node", "")
        test_rel = node.split("::")[0] if "::" in node else ""
        test_file = AES / test_rel if test_rel else None
        cross_repo = False
        if test_file is not None and not test_file.is_file():
            alt = CKRS / "plugin-dist/ckrs" / test_rel
            if alt.is_file():
                test_file = alt
                cross_repo = True
        func = node.split("::")[1] if "::" in node else ""
        file_ok = bool(test_file and test_file.is_file())
        node_ok = bool(file_ok and func and re.search(rf"def\s+{re.escape(func)}\s*\(", test_file.read_text(encoding="utf-8", errors="replace")))
        passed = bool(node and f"{node} PASSED" in sealed_log)
        if cross_repo and file_ok:
            ckrs_receipt = load(CKRS / "releases/p1-20261228/ckrs-0.9.0-pytest-receipt.json")
            passed = (test_rel in str(ckrs_receipt.get("command", "")) and ckrs_receipt.get("passed", 0) > 0
                      and ckrs_receipt.get("failed", 0) == 0)
        skipped = bool(node and f"{node} SKIPPED" in sealed_log)
        c["claim_verbatim"] = reqs[rid].get("text", "")
        c["claim_locator"] = find_line(AES / "AMBP/r23/bindings/requirements.json", f'"requirement_id": "{rid}"')[0]
        c["claim_level"] = "DECLARED_ACTIVE"
        c["evidence_paths"] = f"AES/AMBP/r23/bindings/requirements.json; AES/AMBP/r23/bindings/oracles.json; {node.split('::')[0] if node else ''}; AES/evidence/p2/PYTEST-FULL.log"
        c["evidence_grade"] = "SEALED_LOG"
        c["evidence_freshness"] = "FRESH_SAME_SUBJECT" if passed else "UNBOUND"
        c["proof_level"] = "TESTED" if passed else "DECLARED"
        c["reachability_path"] = f"AES/AMBP/r23/bindings/acceptance.json -> pytest {node} -> AES src"
        c["reachability_status"] = "TEST_ONLY" if passed else "UNKNOWN"
        c["existence_flow"] = "PASS" if (file_ok and node_ok and passed) else ("PARTIAL" if file_ok else "UNKNOWN")
        c["test_collected"] = 1 if file_ok else 0
        c["test_executed"] = 1 if passed else 0
        c["test_skipped"] = 1 if skipped else 0
        c["test_strength_evidence"] = f"oracle node exists={node_ok}; sealed log PASSED={passed}; targeted gate tests passed; AES collect=974"
        c["negative_probe"] = "PASS (gate antiritual negatives in targeted 42)" if "GATE" in str(reqs[rid].get("policy_binding_ids")) else "COVERED_BY_SEALED_SUITE"
        c["verification_level"] = "TESTED" if passed else ("DECLARED" if file_ok else "UNVERIFIED")
        c["claim_drift"] = ("ORACLE_PATH_CROSS_REPO_NOT_AES_ROOT" if cross_repo else "REGISTRY_STATUS_STALE_NOT_RUN") if passed else "UNVERIFIED"
        c["truth_axis"] = "FULL_SET" if passed else ("HALF_SET_HONEST" if file_ok else "HALF_SET_MASQUERADING")
        c["disposition_axis"] = "NONE_NO_GAP" if passed else "RESIDUAL_LEDGER"
        c["classification_reason"] = (f"Requirement closed by P1 evidence; oracle test {node} exists={node_ok} (cross_repo={cross_repo}) and passed={passed}; generated acceptance.tsv NOT_RUN is stale registry status" if passed else "Requirement oracle not verified in sealed log")
        c["severity"] = "INFO" if passed else "MEDIUM"
        c["owners"] = "AES-main"

    # ---------------- r23 gate bindings ----------------
    elif kind == "r23_gate_binding":
        gid = legacy
        pb = [g for g in load(AES / "AMBP/r23/bindings/policy-bindings.json")["gate_bindings"] if g["gate_id"] == gid]
        g4 = load(AES / "AMBP/governance/GATE-POLICY-BINDINGS.json")["gates"].get(gid.replace("GATE-", ""))
        ok = bool(pb)
        c["claim_verbatim"] = (pb[0].get("policy_class_id") + " default=" + pb[0].get("default_verdict") + " unknown=" + pb[0].get("unknown_verdict")) if pb else ""
        c["claim_locator"] = find_line(AES / "AMBP/r23/bindings/policy-bindings.json", f'"gate_id": "{gid}"')[0]
        c["evidence_paths"] = "AES/AMBP/r23/bindings/policy-bindings.json; AES/AMBP/governance/GATE-POLICY-BINDINGS.json; AES/tests/test_pev3_gate_antiritual.py"
        c["evidence_grade"] = "TEST_FILE"
        c["evidence_freshness"] = "FRESH_SAME_SUBJECT"
        c["reachability_path"] = "AES/src/aes/r23/ambp_r23.py -> policy-bindings; AES/src/aes/r23/four_gates.py"
        c["reachability_status"] = "REACHABLE"
        c["existence_flow"] = "PASS" if ok else "UNKNOWN"
        c["test_strength_evidence"] = "targeted test_pev3_gate_antiritual.py passed (42-test targeted rerun)"
        c["negative_probe"] = "PASS" if ok else "NOT_RUN"
        c["verification_level"] = "TESTED" if ok else "DECLARED"
        c["claim_drift"] = "NO_DRIFT" if ok else "CHECK"
        c["truth_axis"] = "FULL_SET" if ok else "HALF_SET_MASQUERADING"
        c["disposition_axis"] = "NONE_NO_GAP" if ok else "RESIDUAL_LEDGER"
        c["classification_reason"] = f"Gate binding present in r23 ({len(pb)} rows); governance GATE-POLICY-BINDINGS gate={bool(g4)}; antiritual test passed"
        c["severity"] = "INFO" if ok else "MEDIUM"

    # ---------------- AMBP governance artifacts ----------------
    elif kind == "amBP_artifact":
        cap_l = cap.lower()
        if "denominator" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Denominator frozen with exact counts; generated acceptance.tsv statuses remain NOT_RUN vs P1 DONE score (registry drift)",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "REGISTRY_STATUS_STALE", "severity": "MEDIUM",
                      "owner_ticket": "RESIDUAL-NEW-R23-GENERATED-STATUS", "trigger": "next AMBP registry regeneration", "expiry": "2027-01-15",
                      "interim_disposition": "Counts trustworthy; status fields stale; use sealed evidence",
                      "evidence_paths": "AES/AMBP/r23/denominator.json; universe/RECONCILIATION.tsv"})
        elif "manifest.json" in cap_l:
            man = load(AES / "AMBP/r23/manifest.json")
            bad = []
            for f in man["files"]:
                p = AES / "AMBP/r23" / f["path"]
                if not p.is_file() or sha(p) != f["sha256"]:
                    bad.append(f["path"])
            c.update({"existence_flow": "PASS" if not bad else "FAIL",
                      "truth_axis": "FULL_SET" if not bad else "HALF_SET_MASQUERADING",
                      "disposition_axis": "NONE_NO_GAP" if not bad else "RESIDUAL_LEDGER",
                      "classification_reason": f"manifest files={len(man['files'])}; hash mismatches={len(bad)}",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT" if not bad else "HASH_DRIFT",
                      "negative_probe": "PASS" if not bad else "FAIL", "severity": "INFO" if not bad else "HIGH",
                      "evidence_paths": "AES/AMBP/r23/manifest.json; AES/AMBP/r23/*",
                      "notes": "bad=" + ",".join(bad[:10])})
        elif "intent-ledger" in cap_l:
            p = AES / "AMBP/r23/intent/INTENT-LEDGER.json"
            c.update({"existence_flow": "PASS" if p.is_file() else "FAIL",
                      "truth_axis": "FULL_SET" if p.is_file() else "HALF_SET_MASQUERADING",
                      "disposition_axis": "NONE_NO_GAP" if p.is_file() else "RESIDUAL_LEDGER",
                      "classification_reason": "INTENT-LEDGER and OWNER-INTENT-ANCHOR exist under AMBP r23; not re-validated semantically in this census",
                      "verification_level": "DECLARED" if p.is_file() else "UNVERIFIED",
                      "claim_drift": "NO_DRIFT" if p.is_file() else "MISSING",
                      "negative_probe": "NOT_RUN_IN_CENSUS", "severity": "LOW" if p.is_file() else "HIGH",
                      "not_checked": "Intent ledger semantic validation",
                      "evidence_paths": "AES/AMBP/r23/intent/INTENT-LEDGER.json; AES/AMBP/r23/intent/OWNER-INTENT-ANCHOR.md"})
        elif "independent-spec-verifier" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Spec verifier receipt exists but is unsigned external different-harness review, authors=AES-main; not separate OS principal (R-P1-01)",
                      "legacy_ref": "R-P1-01", "verification_level": "TESTED", "claim_drift": "NO_DRIFT (self-labelled unsigned)",
                      "negative_probe": "NOT_APPLICABLE", "severity": "MEDIUM", "seed_refs": ["SEED-R-P1-01"],
                      "owner_ticket": "R-P1-01", "trigger": "independent OS principal / cross-family reviewer", "expiry": "2027-01-15",
                      "interim_disposition": "Unsigned cross-harness review only",
                      "notes": "Cross-surface duplicate of HCS-S8-018 (same legacy_ref R-P1-01); dedup_key differs by surface.",
                      "evidence_paths": "AES/AMBP/r23/review/independent-spec-verifier.json; AES/AMBP/governance/RESIDUAL-LEDGER.jsonl"})
        elif "p1-backlog" in cap_l or "three-axis" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "47 rows in both files; statuses include DISPOSITIONED_P1 for gaps without ledger/policy change (CLASS-R-01) and R-P1-02 absent from signed ledger",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "STATUS_DRIFT", "negative_probe": "NOT_RUN_IN_CENSUS",
                      "severity": "MEDIUM", "owner_ticket": "RESIDUAL-NEW-BACKLOG-RECONCILE",
                      "trigger": "next ledger/backlog reconcile", "expiry": "2027-01-15",
                      "interim_disposition": "Backlog rows are planning labels, not ledger acceptance",
                      "evidence_paths": "AES/AMBP/governance/P1-BACKLOG.tsv; AES/AMBP/governance/P1-P2-THREE-AXIS.tsv; universe/RECONCILIATION.tsv"})
        elif "residual-ledger" in cap_l:
            chain_ok = probes["residual_chain"]["chain_ok"]
            c.update({"existence_flow": "PASS" if chain_ok else "FAIL",
                      "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": f"8 events / 4 residual ids; chain_ok={chain_ok}; R-P1-03 effective closed by Owner amendment outside ledger; R-P1-02 absent; seed R-P1 ledger",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "EFFECTIVE_ACTIVE_DRIFT",
                      "negative_probe": "PASS chain linkage verified" if chain_ok else "FAIL",
                      "severity": "MEDIUM", "seed_refs": ["SEED-R-P1-01", "SEED-R-P1-03", "SEED-R-P1-04", "SEED-R-P1-05"],
                      "owner_ticket": "RESIDUAL-NEW-LEDGER-R-P1-03-AMENDMENT",
                      "trigger": "Owner-authorized ledger append/re-registration mechanism", "expiry": "2027-01-15",
                      "interim_disposition": "Use effective active 3 (R-P1-01/04/05) per P2, while signed ledger bytes show 4",
                      "evidence_paths": "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl; probe/RESULTS.json#residual_chain"})
        elif "residual-preauth" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "RESIDUAL-PREAUTH.json and pin exist; acceptor caps present",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "COVERED_BY_TESTS",
                      "severity": "INFO", "evidence_paths": "AES/AMBP/governance/RESIDUAL-PREAUTH.json; AES/AMBP/governance/RESIDUAL-PREAUTH.json.pin"})
        elif "p2-policy-pack-standing" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": "T11/T12 standing conditional authorizations recorded, expiry 2027-01-05; currently WAITING_TRIGGER_AUTHORIZED (not executed); seed T11/T12",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_RUN (waiting trigger)",
                      "severity": "MEDIUM", "seed_refs": ["SEED-T11", "SEED-T12"],
                      "owner_ticket": "T11/T12 standing authorization; single act: Owner gh login / one UAC press in window",
                      "trigger": "Owner gh auth + remote facts (T11); Owner present signal + one UAC (T12)", "expiry": "2027-01-05T00:00:00Z",
                      "single_act": "T11: Owner completes gh login + remote facts verification; T12: Owner presses one UAC prompt once in present window",
                      "not_pressed_consequence": "T11: no push/readback; T12: no elevation, S-grade thin signing frozen; both remain TEST_ENV_ONLY",
                      "petition_ready": True, "petition_ref": "AES/evidence/p2/P2-POLICY-PACK-STANDING.json",
                      "post_expiry_consequence": "authorization lapses; report Owner once; no silent extension; reclassify waiting as expired",
                      "interim_disposition": "WAITING_TRIGGER_AUTHORIZED; no push, no UAC, TEST_ENV_ONLY",
                      "evidence_paths": "AES/evidence/p2/P2-POLICY-PACK-STANDING.json; construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T11/CONDITIONAL-PUSH-RESULT.json; .../T12/UAC-TAIL-RESULT.json"})
        elif "owner-acceptance" in cap_l:
            okhash = all(x["match"] for x in probes["owner_acceptance_hash_checks"]) if probes["owner_acceptance_hash_checks"] else False
            c.update({"existence_flow": "PASS" if okhash else "PARTIAL",
                      "truth_axis": "FULL_SET" if okhash else "HALF_SET_MASQUERADING",
                      "disposition_axis": "NONE_NO_GAP" if okhash else "RESIDUAL_LEDGER",
                      "classification_reason": f"Owner acceptance ACCEPTED on 2026-12-29; referenced file hash checks all_match={okhash} ({len(probes['owner_acceptance_hash_checks'])} refs); future_change_policy is textual only (separate patch-rule seed)",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT" if okhash else "HASH_DRIFT",
                      "negative_probe": "NOT_APPLICABLE", "severity": "INFO" if okhash else "HIGH",
                      "evidence_paths": "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json; probes/RESULTS.json#owner_acceptance_hash_checks"})
        else:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "AMBP governance artifact exists; not exhaustively validated in census",
                      "verification_level": "DECLARED", "claim_drift": "UNVERIFIED", "severity": "LOW"})

    # ---------------- R-01..R-14 ----------------
    elif kind == "r_disposition":
        rid = legacy
        status = u.get("disposition_status", "")
        c["claim_verbatim"] = u.get("disposition_text", "") or status
        c["claim_locator"] = find_line(AES / "AMBP/governance/R-01..R-14-DISPOSITION.tsv", rid)[0]
        c["evidence_paths"] = f"AES/AMBP/governance/R-01..R-14-DISPOSITION.tsv; {u.get('source_locator','')}"
        c["evidence_grade"] = "GOVERNANCE_RECORD"
        c["evidence_freshness"] = "FRESH_SAME_SUBJECT"
        c["verification_level"] = "TESTED" if "FIXED_VERIFIED" in status else "DECLARED"
        c["existence_flow"] = "PASS" if ("FIXED_VERIFIED" in status or "SUPERSEDED" in status or "OWNER_BOUNDARY" in status or "PARTIAL_FIXED" in status) else "UNKNOWN"
        c["claim_drift"] = "NO_DRIFT" if "FIXED_VERIFIED" in status else "HALF_SET_HONEST_BOUNDARY"
        c["negative_probe"] = "COVERED_BY_PEV3_TESTS" if "FIXED_VERIFIED" in status else "NOT_APPLICABLE"
        if rid in ("R-02",):
            c.update({"truth_axis": "HALF_SET_HONEST", "disposition_axis": "RETIRE",
                      "classification_reason": "Legacy guardian routine pipeline retired; timer intentionally not repaired; historical receipts kept; replacement = direct Claude Code read-only harness / Orca second seat spec",
                      "severity": "LOW", "seed_refs": ["SEED-R-02"],
                      "trigger": "revisit only if routine guardian timer restored", "expiry": "2027-01-15",
                      "interim_disposition": "Guardian timer retired; no background guardian claim",
                      "fix_shape": "No repair; maintain retirement record; replacement direct harness",
                      "acceptance_method": "No guardian timer claim; historical R-02 receipt preserved"})
        elif rid == "R-03":
            c.update({"truth_axis": "HALF_SET_HONEST", "disposition_axis": "RETIRE",
                      "classification_reason": "Historical validate red preserved; superseded by v3 technical_pass/owner_acceptance split; replacement P1 validation evidence",
                      "severity": "LOW", "seed_refs": ["SEED-R-03"],
                      "interim_disposition": "Historical red kept as-is; use v3 split acceptance",
                      "trigger": "revisit if v3 acceptance split changes", "expiry": "2027-01-15"})
        elif rid in ("R-04", "R-09", "R-10", "R-14"):
            single = {
                "R-04": "Owner authorizes an external host-trust claim/root; not pressed: remain TEST_ENV_ONLY",
                "R-09": "Owner provisions a non-admin principal; not pressed: software boundary not claimed against Admin Main",
                "R-10": "Owner provides clean-machine host attestation; not pressed: remain local TEST_ENV_ONLY",
                "R-14": "Owner authorizes external NRTV trust root/qualification; not pressed: no external qualification claim",
            }[rid]
            c.update({"truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": f"Owner boundary (not residual); status={status}; single act: {single}; petition ready in P1/P2 records",
                      "severity": "MEDIUM", "seed_refs": [f"SEED-{rid}"],
                      "owner_ticket": f"OWNER-BOUNDARY-{rid}",
                      "trigger": f"boundary crossing event for {rid}", "expiry": "2027-01-15",
                      "post_expiry_consequence": "re-report Owner once; no silent extension",
                      "single_act": single, "not_pressed_consequence": single.split("not pressed:")[-1].strip(),
                      "petition_ready": True, "petition_ref": "AES/evidence/p1-pev3/R-04..R-14-DISPOSITION.tsv",
                      "interim_disposition": "Owner boundary; claim ceiling TEST_ENV_ONLY",
                      "fix_shape": "No software patch; Owner decision/host action only",
                      "acceptance_method": f"Owner command/decision receipt; boundary claim updated only after that"})
        elif rid == "R-06":
            c.update({"truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": "Protocol fixed in P1, pending one UAC deploy for S signing; linked to R-P1-05",
                      "severity": "MEDIUM", "seed_refs": ["SEED-R-06"],
                      "owner_ticket": "R-P1-05 / T12 UAC",
                      "trigger": "Owner present signal + one UAC after subject re-verify", "expiry": "2027-01-05T00:00:00Z",
                      "single_act": "Owner presses one UAC once in present window",
                      "not_pressed_consequence": "S-grade thin signing stays frozen; TEST_ENV_ONLY",
                      "petition_ready": True, "petition_ref": "AES/evidence/p2/P2-TRUST-PREPACKAGE-REPORT.json",
                      "interim_disposition": "Protocol fixed; no elevation"})
        else:
            c.update({"truth_axis": "FULL_SET" if "FIXED_VERIFIED" in status else "HALF_SET_HONEST",
                      "disposition_axis": "NONE_NO_GAP" if "FIXED_VERIFIED" in status else "RESIDUAL_LEDGER",
                      "classification_reason": f"Disposition status={status}; evidence refs retained; fixed-verified items treated as TESTED (sealed P1 evidence), no live re-run of OS ACL/UAC items",
                      "severity": "INFO" if "FIXED_VERIFIED" in status else "LOW",
                      "seed_refs": [f"SEED-{rid}"],
                      "interim_disposition": "Honest boundary; no upgrade beyond TEST_ENV_ONLY"})

    # ---------------- evidence artifacts ----------------
    elif kind == "evidence_artifact":
        cap_l = cap.lower()
        if "subject digest" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Subject digest re-computed actual: 34feeb09... / 1118 files matches frozen constant; perturbation changes digest",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS perturbation",
                      "severity": "INFO", "evidence_paths": "receipts/subject-recompute.stdout.txt; probes/RESULTS.json#subject_digest",
                      "test_strength_evidence": "subject perturbation before!=after; sealed pytest total 974==collected 974; targeted 42 passed"})
        elif "p2-closure" in cap_l:
            cl = load(AES / "evidence/p2/P2-CLOSURE.json")
            ok = (cl.get("subject_digest") == SUBJECT and cl.get("file_count") == 1118
                  and cl.get("closure_digest") == "f33ef21a0965b1ae8d9d7a626a426d3878dab44571058628d46fda34414ce6ec"
                  and cl.get("freeze_digest") == "47d2c1df1a312cb1d7d6af1e0e01c18250bac13c699a896a6caa518d6fa716aa")
            c.update({"existence_flow": "PASS" if ok else "FAIL", "truth_axis": "FULL_SET" if ok else "HALF_SET_MASQUERADING",
                      "disposition_axis": "NONE_NO_GAP" if ok else "RESIDUAL_LEDGER",
                      "classification_reason": f"P2 closure fields match frozen constants={ok}; recomputation of closure/freeze body not independently re-run in census",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT" if ok else "DRIFT",
                      "negative_probe": "NOT_APPLICABLE", "severity": "INFO" if ok else "HIGH",
                      "evidence_paths": "AES/evidence/p2/P2-CLOSURE.json"})
        elif "sealed pytest log" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Sealed log 969 passed/0 failed/5 skipped total 974 equals fresh collect-only 974; targeted 42-test rerun passed in census; full suite rerun separate session if completed",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "COVERED_BY_TESTS",
                      "severity": "INFO", "evidence_paths": "AES/evidence/p2/PYTEST-FULL.log; probes/RESULTS.json#collect; probes/RESULTS.json#sealed_pytest",
                      "test_strength_evidence": "collect 974 == sealed 969+5; targeted 42 passed; sealed log sha e4e739fd..."})
        elif "external review round5" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Round5 PASS blocking=0 is unsigned cross-harness review (deepseek-v4.1-flash / Claude Code 2.1.314); not signed, same model family as census subagents; independence downgraded to SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT (explicitly labelled unsigned)",
                      "negative_probe": "NOT_APPLICABLE", "severity": "MEDIUM", "seed_refs": ["SEED-R-P1-01"],
                      "owner_ticket": "R-P1-01", "trigger": "cross-family / separate OS principal reviewer", "expiry": "2027-01-15",
                      "interim_disposition": "Treat as unsigned cross-harness challenge, not independent attestation",
                      "evidence_paths": "AES/evidence/p2/EXTERNAL-REVIEW-DELTA.json; AES/evidence/p2/EXTERNAL-REVIEW-DELTA-ROUND5.stdout.json"})
        elif "residual ledger hash chain" in cap_l:
            c.update({"existence_flow": "PASS" if probes["residual_chain"]["chain_ok"] else "FAIL",
                      "truth_axis": "FULL_SET" if probes["residual_chain"]["chain_ok"] else "HALF_SET_MASQUERADING",
                      "disposition_axis": "NONE_NO_GAP" if probes["residual_chain"]["chain_ok"] else "RESIDUAL_LEDGER",
                      "classification_reason": f"Chain linkage verified={probes['residual_chain']['chain_ok']}; 8 events, 4 ids; acceptor distinct={probes['residual_chain']['acceptor_distinct']}; effective active 3 vs ledger 4 noted separately",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT (content drift tracked in R-P1 rows)",
                      "negative_probe": "PASS chain linkage", "severity": "INFO",
                      "evidence_paths": "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl; probes/RESULTS.json#residual_chain"})
        elif "u1 evidence store" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "u1_hit_claimed=false; local CKRS bridge acknowledged; U1 evidence store/raw receipts exist; not a real U1 HIT",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "PASS U1 negatives in targeted 42",
                      "severity": "MEDIUM", "seed_refs": ["SEED-R-P1-01"],
                      "trigger": "authorized public U1 endpoint/allowlist receipt", "expiry": "2027-01-31",
                      "interim_disposition": "No U1 HIT claim; evidence store local",
                      "evidence_paths": "AES/evidence/p2/U1-CHANNEL-REPORT.json; AES/evidence/p2/U1-FETCH-RECEIPTS.jsonl"})
        elif "edl claim" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": f"Current r20 EDL report status IMPROVED with same_oracle=true and tier=B_REAL_TASK_FIXTURE (toy fixture, not real repo defect); version matches current 1.1.2/r20; r14 report stale; r10 script hardcodes same_oracle=True (legacy). loop status returns STRUCTURAL_PASS_ONLY",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "EDL_CLAIM_WEAK_FIXTURE_ONLY",
                      "negative_probe": "NOT_APPLICABLE", "severity": "MEDIUM", "seed_refs": ["SEED-EDL"],
                      "trigger": "MAKER turn to add a real-defect EDL with measured same-oracle red→green",
                      "expiry": "2027-01-31",
                      "interim_disposition": "Claim fixture-level improvement only; not real-defect/evolution proof",
                      "evidence_paths": "AES/evidence/r20/dogfood/edl-r20-report.json; AES/evidence/r14/dogfood/edl-r14-report.json; AES/scripts/edl_r10_report.py:54-55; probes/RESULTS.json#edl",
                      "fix_shape": "Generate real-defect EDL for a frozen subject defect with measured metrics and no hardcoded same_oracle; keep fixture regression separately",
                      "acceptance_method": "same_oracle recomputed from raw before/after oracle hashes; version/ambp match; real defect red→green; negative --no-fix rejected"})
        elif "model-chain-decision" in cap_l:
            mc = probes["model_chain"]
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": f"MODEL-CHAIN-DECISION status={mc['decision_status']} owner_acceptance={mc['owner_acceptance']} active_routing_changed={mc['active_routing_changed']}; not written back to active routing/policy; TUNED-PACKAGE independent_review field={mc['tuned_independent_review_field']} while review receipt exists; seed MODEL-CHAIN writeback",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "WRITEBACK_GAP",
                      "negative_probe": "NOT_APPLICABLE", "severity": "MEDIUM", "seed_refs": ["SEED-MODEL-CHAIN", "SEED-TUNED-ROUTING"],
                      "owner_ticket": "MODEL-CHAIN-DECISION Owner accept/reject",
                      "trigger": "Owner ACCEPT/REJECT candidate model chain", "expiry": "2027-01-15",
                      "single_act": "Owner ACCEPT or REJECT MODEL-CHAIN-DECISION", "not_pressed_consequence": "Direct official route remains; router fallback only; active routing unchanged",
                      "petition_ready": True, "petition_ref": "AES/evidence/p2/MODEL-CHAIN-DECISION.json",
                      "interim_disposition": "Candidate only; not active routing; no writeback to policy",
                      "fix_shape": "If accepted: write back routing policy/registry with version+digest+rollback; bind review receipt to package; if rejected: record REJECT and close",
                      "acceptance_method": "Owner decision receipt + updated routing pin + rollback + paired eval recompute",
                      "evidence_paths": "AES/evidence/p2/MODEL-CHAIN-DECISION.json; AES/evidence/p2/TUNED-PACKAGE.json; probes/RESULTS.json#model_chain"})
        elif "tuned-package" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": "TUNED-PACKAGE candidate status; active_routing_changed=false; independent_review field null vs TUNED-INDEPENDENT-REVIEW exists; R1-A1..A6 advisories; seed Tuned package/active routing",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "PACKAGE_REVIEW_FIELD_NULL",
                      "negative_probe": "NOT_APPLICABLE", "severity": "MEDIUM", "seed_refs": ["SEED-TUNED-ROUTING", "SEED-R1-A1..A6"],
                      "owner_ticket": "MODEL-CHAIN-DECISION Owner accept/reject",
                      "trigger": "Owner ACCEPT/REJECT", "expiry": "2027-01-15",
                      "single_act": "Owner ACCEPT or REJECT model chain candidate", "not_pressed_consequence": "No active routing change; direct route remains",
                      "petition_ready": True, "petition_ref": "AES/evidence/p2/TUNED-PACKAGE.json",
                      "interim_disposition": "Candidate only; active routing unchanged",
                      "evidence_paths": "AES/evidence/p2/TUNED-PACKAGE.json; AES/evidence/p2/TUNED-INDEPENDENT-REVIEW.json"})
        elif "provider-pin" in cap_l:
            mc = probes["model_chain"]
            c.update({"existence_flow": "PASS" if mc["provider_pin_source_sha_match"] else "FAIL",
                      "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": f"PROVIDER-PIN source file exists={mc['provider_pin_source_exists']} and sha matches={mc['provider_pin_source_sha_match']}; however R1-A1 says validator does not resolve/hash-bind it in package validation",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT_ON_FILE_BUT_VALIDATOR_GAP",
                      "negative_probe": "NOT_APPLICABLE", "severity": "MEDIUM", "seed_refs": ["SEED-R1-A1..A6"],
                      "trigger": "MAKER hardening R1-A1", "expiry": "2027-01-31",
                      "interim_disposition": "Pin file consistent; do not treat validator as evidence-bound until R1-A1 fixed",
                      "evidence_paths": "AES/evidence/p2/PROVIDER-PIN.json; probes/RESULTS.json#model_chain"})
        elif "paired-eval" in cap_l:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "PAIRED-EVAL n=1 descriptive only; router is fallback harness (T02 Orca terminal path), not active router; no causal claim",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT (descriptive only)",
                      "negative_probe": "NOT_APPLICABLE", "severity": "LOW", "seed_refs": ["SEED-TUNED-ROUTING"],
                      "trigger": "MAKER turn: larger paired eval + real router A/B", "expiry": "2027-01-31",
                      "interim_disposition": "Descriptive n=1 only; not qualification/active routing",
                      "evidence_paths": "AES/evidence/p2/PAIRED-EVAL.json"})

    # ---------------- round5 advisories ----------------
    elif kind == "round5_advisory":
        c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                  "classification_reason": f"Non-blocking round5 advisory {legacy} is disclosed in EXTERNAL-REVIEW-DELTA but not yet fixed in frozen subject; not in residual ledger",
                  "verification_level": "DECLARED", "claim_drift": "NO_DRIFT (advisory openly listed)",
                  "negative_probe": "NOT_RUN", "severity": "MEDIUM" if legacy == "R1-A1" else "LOW",
                  "seed_refs": ["SEED-R1-A1..A6"],
                  "trigger": "next MAKER hardening ticket", "expiry": "2027-01-31",
                  "post_expiry_consequence": "reclassify as expired hardening advisory; re-report",
                  "interim_disposition": "Advisory only; fixed-subject evidence not claimed hardened",
                  "fix_shape": f"Address {legacy} with code change + negative test; delta revalidation",
                  "acceptance_method": f"New test proving {legacy} bypass is rejected; review PASS",
                  "evidence_paths": "AES/evidence/p2/EXTERNAL-REVIEW-DELTA.json; AES/evidence/p2/EXTERNAL-REVIEW-DELTA-ROUND5.stdout.json"})

    # ---------------- P1 residuals ----------------
    elif kind == "residual_p1":
        rid = legacy
        if rid == "R-P1-01":
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Accepted-until: AMBP r23 spec verifier is unsigned cross-harness local subagent, not separate OS principal; expires 2027-01-15; acceptor pev3-fresh-verifier-1 != proposer aes-main",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_APPLICABLE",
                      "severity": "MEDIUM", "seed_refs": ["SEED-R-P1-01"],
                      "owner_ticket": "R-P1-01", "trigger": "before any S-grade signing activation or external audit",
                      "expiry": "2027-01-15", "post_expiry_consequence": "EVENT_DRIVEN_AUTO_REOPEN at next preflight; escalate",
                      "interim_disposition": "ACCEPTED_UNTIL within caps; TEST_ENV_ONLY",
                      "evidence_paths": "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl; AES/AMBP/r23/review/independent-spec-verifier.json"})
        elif rid == "R-P1-02":
            c.update({"existence_flow": "FAIL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                      "classification_reason": "Orca V5 live apply/worker-start BLOCKED_OWNER_MUST_OPEN; P2 T13 Owner direction Orca V5 not done / direct harness formalized; absent from signed RESIDUAL-LEDGER; no ledger entry",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT (blocked explicit; ledger inconsistency noted)",
                      "negative_probe": "PASS V5 live exit 3 BLOCKED_OWNER_MUST_OPEN",
                      "severity": "HIGH", "seed_refs": ["SEED-R-P1-02"],
                      "owner_ticket": "T13 Orca V5 not done; revisit only on Owner reopen",
                      "trigger": "Owner reopens Orca V5 / requires Orca live S signing", "expiry": "2027-01-15",
                      "post_expiry_consequence": "reclassify as missing/blocked if Orca live claimed",
                      "interim_disposition": "Orca live not done; direct harness only; not in signed residual ledger",
                      "evidence_paths": "AES/AMBP/governance/P1-BACKLOG.tsv:20; construction/AES-P2-UPGRADE-2026-12-29-01/TASKS.tsv:T13"})
        elif rid == "R-P1-03":
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RETIRE",
                      "classification_reason": "Signed ledger says ACCEPTED_UNTIL (Orca dispatch unavailable, direct Claude Code harness substitution); P2 Owner amendment 2026-12-29 closed/re-registered via direct harness; ledger bytes unchanged due ephemeral key; effective active excludes it",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "LEDGER_EFFECTIVE_DRIFT",
                      "negative_probe": "NOT_APPLICABLE", "severity": "MEDIUM", "seed_refs": ["SEED-R-P1-03"],
                      "owner_ticket": "Owner amendment T13 / direct harness replacement",
                      "trigger": "reopen only if Orca dispatch path restored or direct harness withdrawn", "expiry": "2027-01-15",
                      "post_expiry_consequence": "reclassify if not reconciled to ledger; report Owner once",
                      "interim_disposition": "Treat as closed/replaced (effective active 3); do not cite signed ledger as updated",
                      "fix_shape": "Record Owner amendment in non-forged addendum or new ledger mechanism; reconcile summary vs ledger bytes",
                      "acceptance_method": "Ledger/effective-active exact reconcile receipt without forging old key",
                      "evidence_paths": "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl; AES/evidence/p2/FIVE-CONDITIONS-RECONCILIATION.json:77-113; AES/evidence/p2/RESIDUAL-OWNER-AMENDMENT.json"})
        elif rid == "R-P1-04":
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "StoryForge public reference Owner-authorized 2026-12-18; trademark/LICENSE cleanup before commercialization; expires 2027-06-26; not constructed here",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_APPLICABLE",
                      "severity": "LOW", "seed_refs": ["SEED-R-P1-04"],
                      "owner_ticket": "R-P1-04", "trigger": "any StoryForge external action or new boundary evidence",
                      "expiry": "2027-06-26", "post_expiry_consequence": "EVENT_DRIVEN_AUTO_REOPEN at next preflight; re-report",
                      "interim_disposition": "ACCEPTED_UNTIL; no StoryForge construction/commercialization claim",
                      "evidence_paths": "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl; AES/evidence/p1-pev3/STORYFORGE-BOUNDARY-QUALIFICATION.json"})
        elif rid == "R-P1-05":
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": "Single-UAC trust-root package preverified but not elevated; S-grade thin signing frozen standby; expires 2027-01-15; T12 standing authorization waiting owner-present trigger",
                      "verification_level": "TESTED", "claim_drift": "NO_DRIFT", "negative_probe": "PASS T12 HOLD / no elevation",
                      "severity": "MEDIUM", "seed_refs": ["SEED-R-P1-05"],
                      "owner_ticket": "R-P1-05 / T12 UAC",
                      "trigger": "Owner present signal + one UAC press after subject re-verify", "expiry": "2027-01-05T00:00:00Z",
                      "single_act": "Owner presses one UAC prompt once in present window",
                      "not_pressed_consequence": "No elevation; S-grade thin signing remains frozen; TEST_ENV_ONLY",
                      "petition_ready": True, "petition_ref": "AES/evidence/p2/P2-TRUST-PREPACKAGE-REPORT.json",
                      "interim_disposition": "Preverified package standing by; not elevated",
                      "evidence_paths": "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl; AES/evidence/p2/P2-TRUST-PREPACKAGE-REPORT.json; construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T12/UAC-TAIL-RESULT.json"})

    # ---------------- seal/restore ----------------
    elif kind == "excluded_phase":
        c.update({"existence_flow": "FAIL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                  "classification_reason": "Wave5 eval set explicitly excluded/deferred in P2 SCOPE/TRANSITION receipt; decision predates census; claim downgraded; seed Wave5 exclusion",
                  "verification_level": "DECLARED", "claim_drift": "NO_DRIFT", "negative_probe": "NOT_APPLICABLE",
                  "severity": "LOW", "seed_refs": ["SEED-WAVE5"],
                  "evidence_paths": "AES/evidence/p2/TRANSITION-GUARD-RECEIPT.json; construction/AES-P2-UPGRADE-2026-12-29-01/SCOPE-RECONCILIATION.tsv:19",
                  "trigger": "later phase eval authorization", "expiry": "2027-01-31",
                  "post_expiry_consequence": "reclassify as missing if eval is claimed complete",
                  "interim_disposition": "EXCLUDED_DEFERRED_TO_LATER_PHASE; not claimed complete",
                  "fix_shape": "No work in this baseline; separate later-phase eval ticket"})

    elif kind == "seed":
        c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                  "classification_reason": "Seed doctor LF-hash rechecked actual: LF variant accepted (tree_variant LF_NORMALIZED_OFFICIAL_ZIP, tree 656278...), raw repo accepted exact (c3c33712...), cache r23 rejected BINDING_MISMATCH (wrong tree); historical 2026-12-24 Muse LF defect closed in current doctor",
                  "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS cache r23 BINDING_MISMATCH",
                  "severity": "INFO", "seed_refs": ["SEED-DOCTOR-LF-HASH"],
                  "evidence_paths": "probes/RESULTS.json#doctor_lf_probe; receipts/aes-doctor-ckrs-repo.stdout.txt; MUSE-EDITION-2026-12-24/AES_MUSE版_本地資料夾安裝_2026-12-24.md"})

    elif kind == "seal_restore":
        if cap.startswith("AES tag v1.1.2-p2"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "P2 ZIP sha/bytes/tree/file_count all match pin in probes; tag b21af0e; 901 files",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS zip tree/pin",
                      "severity": "INFO", "evidence_paths": "AES/core/p2-delivery-pin.json; probes/RESULTS.json#seal_restore; receipts/git-state.json"})
        elif cap.startswith("AES P2 plugin-dist tree"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Repo plugin-dist tree digest equals P2 pin (99b32550, 901 files); active Codex cache drift is tracked in S2",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS pin compare",
                      "severity": "INFO", "evidence_paths": "AES/core/p2-delivery-pin.json; probes/RESULTS.json#seal_restore"})
        elif cap.startswith("Restore drill"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Installed fingerprint e2e and LOCAL-SEALED-READBACK evidence exist; referenced readback hash matches OWNER-ACCEPTANCE check; P1 LKG and P2 zip pins verified in probes",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS p1/p2 zip pin checks",
                      "severity": "INFO", "evidence_paths": "AES/evidence/p2/INSTALLED-FINGERPRINT-E2E.json; probes/RESULTS.json#seal_restore; probes/RESULTS.json#owner_acceptance_hash_checks"})
        elif cap.startswith("Worktree clean"):
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "git status clean; tag->b21af0e; HEAD 5556779 = 2 post-seal evidence commits; explained",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED",
                      "severity": "INFO", "evidence_paths": "receipts/git-state.json"})
        elif cap.startswith("Doctor LF/CRLF"):
            lf = probes["doctor_lf_probe"]["lf"]
            raw = probes["doctor_lf_probe"]["raw"]
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": f"LF-normalized CKRS temp tree accepted by doctor ok={lf['doctor_ok']} tree_variant={lf.get('live_binding',{}).get('tree_variant')} tree={lf['tree_sha256'][:12]}; raw repo tree accepted exact={raw['doctor_ok']} tree={raw['tree_sha256'][:12]}; cache r23 rejected BINDING_MISMATCH. Seed doctor LF-hash fixed for LF/CRLF canonical variants; stale cache failure is wrong-tree not LF bug.",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS cache r23 BINDING_MISMATCH",
                      "severity": "INFO", "seed_refs": ["SEED-DOCTOR-LF-HASH"],
                      "evidence_paths": "receipts/aes-doctor-ckrs-repo.stdout.txt; probes/RESULTS.json#doctor_lf_probe"})
        elif cap.startswith("Superseded pointer"):
            c.update({"existence_flow": "FAIL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": "Research-only census has not entered any ledger; superseded=null; ENTRY-INPUT.json prepared for B acceptance work order with exact row count/hash",
                      "verification_level": "UNVERIFIED", "claim_drift": "NOT_ENTERED_YET", "negative_probe": "NOT_APPLICABLE",
                      "severity": "LOW", "owner_ticket": "B-ACCEPTANCE-WORK-ORDER",
                      "trigger": "B acceptance work order accepts census into ledger", "expiry": "2027-01-15",
                      "post_expiry_consequence": "reclassify; table remains unentered research artifact",
                      "interim_disposition": "superseded=null; table not ledger authority",
                      "evidence_paths": "research/aes-half-census-2026-12-29/ENTRY-INPUT.json"})
        elif cap.startswith("doctor LF-hash seed"):
            lf = probes["doctor_lf_probe"]["lf"]
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": f"Seed doctor LF-hash rechecked actual: LF variant accepted={lf['doctor_ok']} ({lf.get('live_binding',{}).get('tree_variant')}), raw repo accepted; historical Muse 2026-12-24 defect closed in current doctor; seed captured",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS cache r23 BINDING_MISMATCH",
                      "severity": "INFO", "seed_refs": ["SEED-DOCTOR-LF-HASH"],
                      "evidence_paths": "probes/RESULTS.json#doctor_lf_probe; receipts/aes-doctor-ckrs-repo.stdout.txt"})
        else:
            c.update({"existence_flow": "PASS", "truth_axis": "FULL_SET", "disposition_axis": "NONE_NO_GAP",
                      "classification_reason": "Seal/restore evidence verified", "verification_level": "ACTUAL_RUN",
                      "claim_drift": "NO_DRIFT", "negative_probe": "NONE_NEEDED", "severity": "INFO"})

    # ---------------- seed governance rows ----------------
    elif kind == "seed_governance":
        if "SEED-T11" in seed_refs:
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": "T11 conditional push standing authorization WAITING_TRIGGER_AUTHORIZED; 6 conditions; expiry 2027-01-05; prior attempt HOLD (gh not logged in / remote facts unresolved); not executed",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS T11 HOLD receipt",
                      "severity": "MEDIUM", "seed_refs": ["SEED-T11"],
                      "owner_ticket": "T11 conditional push (Owner standing authorization)",
                      "trigger": "gh authenticated + remote owner/visibility/HEAD/tag checks + secret scan clean + outgoing digest=sealed + fresh clone readback",
                      "expiry": "2027-01-05T00:00:00Z", "single_act": "Owner completes gh login / remote facts so 6 conditions can be verified; then auto non-force push only if all pass",
                      "not_pressed_consequence": "No push, no remote readback; local sealed baseline remains",
                      "petition_ready": False, "petition_ref": "AES/evidence/p2/P2-POLICY-PACK-STANDING.json",
                      "interim_disposition": "WAITING_TRIGGER_AUTHORIZED; no push performed",
                      "evidence_paths": "construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T11/CONDITIONAL-PUSH-RESULT.json; AES/evidence/p2/P2-POLICY-PACK-STANDING.json"})
        elif "SEED-T12" in seed_refs:
            c.update({"existence_flow": "PARTIAL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": "T12 one-shot UAC standing authorization WAITING_TRIGGER_AUTHORIZED; prior attempt HOLD (Owner did not press in window; admin receipt absent); expiry 2027-01-05; no elevation",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT", "negative_probe": "PASS T12 HOLD receipt",
                      "severity": "MEDIUM", "seed_refs": ["SEED-T12"],
                      "owner_ticket": "T12 UAC tail (Owner standing authorization)",
                      "trigger": "Owner present signal + subject re-verify + phase0; max once per window; total retries 2",
                      "expiry": "2027-01-05T00:00:00Z", "single_act": "Owner presses one UAC prompt once in present window",
                      "not_pressed_consequence": "No elevation; trust-root frozen standby; TEST_ENV_ONLY remains",
                      "petition_ready": True, "petition_ref": "AES/evidence/p2/P2-TRUST-PREPACKAGE-REPORT.json",
                      "interim_disposition": "WAITING_TRIGGER_AUTHORIZED; not elevated",
                      "evidence_paths": "construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T12/UAC-TAIL-RESULT.json; AES/evidence/p2/P2-POLICY-PACK-STANDING.json"})
        else:  # patch rules
            c.update({"existence_flow": "FAIL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "NEXT_STAGE_MAKER",
                      "classification_reason": "Patch rule 'only fake-completion-class defects patch baseline + delta revalidation' exists only as textual future_change_policy in OWNER-ACCEPTANCE-2026-12-29.json; no runtime validator/gate found; seed patch rules mechanical enforcement",
                      "verification_level": "ACTUAL_RUN", "claim_drift": "NO_DRIFT (textual policy not claimed mechanical)",
                      "negative_probe": "FAIL no mechanical enforcement found", "severity": "MEDIUM",
                      "seed_refs": ["SEED-PATCH-RULES"],
                      "owner_ticket": "MAKER-next-stage: mechanical baseline-patch classification gate",
                      "trigger": "next MAKER/baseline patch proposal", "expiry": "2027-01-31",
                      "post_expiry_consequence": "reclassify; do not assume mechanical enforcement",
                      "interim_disposition": "Text-only policy; any baseline patch must cite Owner authorization + delta revalidation manually",
                      "fix_shape": "Add protected classifier/gate: only fake-completion-class defects allowed to patch sealed baseline; require delta revalidation receipt; negative probe for non-fake-completion patch rejection",
                      "acceptance_method": "Non-fake-completion patch request rejected; fake-completion patch requires Owner authorization + delta revalidation; test receipts",
                      "evidence_paths": "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json:15; construction/AES-P2-UPGRADE-2026-12-29-01/CLOSEOUT-REPORT.md:51"})

    # ---------------- fleet boundary ----------------
    elif kind == "fleet_residual_boundary":
        rid = legacy
        c["claim_verbatim"] = u.get("gap_hint", "")
        c["claim_locator"] = "fleet/l1l2-lite/residual-append/PACKET.json"
        c["evidence_paths"] = "fleet/l1l2-lite/residual-append/PACKET.json; construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/CLOSEOUT.md"
        c["evidence_grade"] = "GOVERNANCE_RECORD"
        c["evidence_freshness"] = "FRESH_SAME_SUBJECT"
        c["verification_level"] = "ACTUAL_RUN"
        c["claim_drift"] = "NO_DRIFT (staged/not entered explicitly stated)"
        c["negative_probe"] = "PASS not in AES ledger/backlog (grep)"
        c["test_strength_evidence"] = "staged fleet residual packet; no signed AES ledger append (probe fleet_in_aes_ledger=[])"
        c["handoff_status"] = "STAGED_FLEET_PACKET_NOT_IN_AES_LEDGER"
        c["owner_ticket"] = u.get("fleet_owner_ticket", "future AES ledger integration")
        c["trigger"] = f"fleet trigger; deadline {u.get('fleet_deadline','')}"
        c["expiry"] = u.get("fleet_deadline", "2027-01-31")
        c["interim_disposition"] = "Not in AES global residual ledger; only fleet ticket segment/envelopes; not an accepted AES residual"
        c["fix_shape"] = "After P1 clean basis, append admissible records to AES residual ledger via signed event; R-FLEET-01 remains S open blocker not admissible"
        c["acceptance_method"] = "Signed AES residual ledger event + exact reconcile; boundary attribution explicit"
        if rid == "R-FLEET-01":
            c.update({"existence_flow": "FAIL", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "OWNER_TRUE_GATE",
                      "classification_reason": "R-FLEET-01 S open blocker: P1 clean sealed handoff not confirmed; global_ledger_admissible=false; 0 records sent to AES ledger; evidence ticket basis unconfirmed",
                      "severity": "HIGH", "seed_refs": [rid],
                      "single_act": "Owner confirms clean P1 handoff / AES subject basis and authorizes ledger integration decision",
                      "not_pressed_consequence": "Fleet ticket evidence remains ticket-local; cannot be cited as AES basis",
                      "petition_ready": True, "petition_ref": "fleet/l1l2-lite/residual-append/PACKET.json",
                      "trigger": "P1 clean sealed handoff or AES subject changes", "expiry": "2027-01-15"})
        else:
            c.update({"existence_flow": "PASS", "truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                      "classification_reason": f"{rid} ({u.get('fleet_level')}) staged M residual in fleet packet; global_ledger_admissible={u.get('fleet_admissible')}; not appended to AES ledger; reason: {u.get('gap_hint','')[:240]}",
                      "severity": "MEDIUM" if u.get("fleet_level") == "M" else "LOW",
                      "seed_refs": [rid]})

    # ---------------- fallback ----------------
    else:
        c.update({"existence_flow": "UNKNOWN", "truth_axis": "HALF_SET_MASQUERADING",
                  "disposition_axis": "NEXT_STAGE_MAKER",
                  "classification_reason": "Fallback: row not individually classified; default unknown->masquerading per rule",
                  "verification_level": "UNVERIFIED"})

    # make sure seed_refs propagated
    if u.get("seed_refs"):
        c["seed_refs"] = sorted(set(c.get("seed_refs", []) + u["seed_refs"]))
    else:
        c["seed_refs"] = sorted(set(c.get("seed_refs", [])))

    # generic gap and dispatch normalization
    if c.get("disposition_axis") == "NONE_NO_GAP" and not c.get("fix_shape"):
        c["fix_shape"] = "none (no gap)"
        c["cost_tier"] = "S"
        c["acceptance_method"] = "keep baseline; regression remains green"
        c["interim_disposition"] = "baseline behavior accepted within TEST_ENV_ONLY"
        c["severity"] = c.get("severity", "INFO")
        c["owner_ticket"] = "none"
        c["trigger"] = "next subject change"
        c["expiry"] = "n/a"
        c["post_expiry_consequence"] = "none"
    if not c.get("fix_shape"):
        c["fix_shape"] = "see classification_reason"
    if not c.get("acceptance_method"):
        c["acceptance_method"] = c.get("acceptance_method") or "evidence receipt + negative probe where applicable"
    if not c.get("claim_locator"):
        c["claim_locator"] = u.get("source_locator", "")
    if not c.get("evidence_paths"):
        c["evidence_paths"] = u.get("source_locator", "")
    # consistency: any FULL_SET with no gap -> NONE_NO_GAP unless explicit retire/gate
    if c["truth_axis"] == "FULL_SET" and c["disposition_axis"] not in ("NONE_NO_GAP", "EXPLICIT_NO_DO"):
        c["disposition_axis"] = "NONE_NO_GAP"
    if c["disposition_axis"] == "OWNER_TRUE_GATE":
        if not c.get("single_act"):
            c["single_act"] = c.get("trigger", "Owner decision required")
        if not c.get("not_pressed_consequence"):
            c["not_pressed_consequence"] = "owner does not act -> remain at current TEST_ENV_ONLY boundary; no capability claim upgrade"
        if c.get("petition_ready") in ("", None):
            c["petition_ready"] = bool(c.get("petition_ref"))
        if not c.get("petition_ref"):
            c["petition_ref"] = c.get("evidence_paths", "")
    rows.append(c)

# ------------------------- lane corrections (Harvey/Hooke/Lagrange/James/Noether)
OLD_NEW = {
    "ckrs-capabilities-mounted": "ckrs-capabilities-pinned",
    "ckrs-plugins-mounted": "ckrs-plugins-pinned",
    "ckrs-qmd-doctor": "ckrs-qmd-doctor-pinned",
    "ckrs-qmd-sectionize": "ckrs-qmd-sectionize-pinned",
    "ckrs-qmd-init": "ckrs-qmd-init-pinned",
    "ckrs-qmd-index": "ckrs-qmd-index-pinned",
    "ckrs-qmd-search": "ckrs-qmd-search-pinned",
}


def replace_pinned(s: str) -> str:
    for old, new in OLD_NEW.items():
        s = s.replace(old + "-pinned", old).replace(old, new)
    return s


for c in rows:
    for k, v in list(c.items()):
        if isinstance(v, str):
            c[k] = replace_pinned(v)

# Addendum rows (added after freeze; recorded in UNIVERSE-ADDENDUM.jsonl).
def add_extra(u: dict, **over) -> None:
    c = base(u)
    c.update({
        "existence_flow": "PARTIAL", "verification_level": "TESTED",
        "reachability_status": "REACHABLE", "evidence_grade": "SYSTEM_RECEIPT",
        "evidence_freshness": "FRESH_SAME_SUBJECT", "claim_drift": "NO_DRIFT",
        "evidence_binding": "RECEIPT_BOUND_TO_SUBJECT",
    })
    c.update(over)
    rows.append(c)

add_extra({
    "stable_id": "HCS-S1-043", "dedup_key": "S1_TOOLCHAIN|required_tools_claim|zizmor_missing_path_vs_profile|NEW",
    "legacy_ref": "NEW", "surface": "S1_TOOLCHAIN", "component": "AES toolchain registry",
    "capability": "Required toolchain claim: profile all_required QUALIFIED_ACTIVE_CONSUMED vs PATH probe (zizmor MISSING; python/pytest not on PATH by design)",
    "gap_hint": "", "source_locator": "AES/core/profiles/aes-joint.json:203; probes/RESULTS.json#path_tools",
}, truth_axis="HALF_SET_MASQUERADING", disposition_axis="RESIDUAL_LEDGER", severity="MEDIUM",
   classification_reason="Profile claims all 8 required tools QUALIFIED_ACTIVE_CONSUMED, but PATH probe finds zizmor MISSING; python/pytest absent from PATH by declared single-runtime design (not a defect). Claim 'all_required' overstates actual availability.",
   claim_verbatim="all_required: QUALIFIED_ACTIVE_CONSUMED; required_tools openspec,mise,rea,zizmor,node,python,pytest,git",
   claim_locator="AES/core/profiles/aes-joint.json:203",
   evidence_paths="probes/RESULTS.json#path_tools; universe/RECONCILIATION.tsv:17",
   fix_shape="Make toolchain qualification path-aware or pin/install zizmor; separate declared single runtime python/pytest from PATH probe; update profile all_required or evidence",
   owner_ticket="RESIDUAL-NEW-TOOLCHAIN-ZIZMOR", trigger="next toolchain qualification/refresh", expiry="2027-01-15",
   interim_disposition="python/pytest via declared runtime; zizmor unavailable on PATH; do not claim 8/8 active on PATH",
   acceptance_method="PATH/declared-runtime probe per required tool matches claim; zizmor installed/pinned or claim downgraded",
   negative_probe="PASS zizmor MISSING observed", seed_refs=[])

add_extra({
    "stable_id": "HCS-S8-023", "dedup_key": "S8_EVIDENCE_LEDGER|fresh_full_pytest_rerun|timeout_600s_15F|NEW",
    "legacy_ref": "NEW", "surface": "S8_EVIDENCE_LEDGER", "component": "Evidence/test rerun",
    "capability": "Fresh full AES pytest rerun in census (600s timeout; exit 124; 15 F printed before timeout; subject unchanged)",
    "gap_hint": "", "source_locator": "receipts/pytest-aes-full.json",
}, truth_axis="HALF_SET_HONEST", disposition_axis="RESIDUAL_LEDGER", severity="MEDIUM",
   existence_flow="PARTIAL", verification_level="ACTUAL_RUN", reachability_status="TEST_ONLY",
   classification_reason="Census full-suite rerun timed out at 600s (exit 124, subject unchanged) and stdout had 15 F before timeout; cannot claim fresh full-green. Sealed log 969/0/5 total 974 equals fresh collect 974; targeted 8-module 42-test rerun passed with receipt.",
   claim_verbatim="PYTEST-FULL.log: 969 passed, 0 failed, 5 skipped (sealed); census fresh full rerun timed out",
   claim_locator="receipts/pytest-aes-full.json:1",
   evidence_paths="receipts/pytest-aes-full.json; receipts/pytest-aes-full.stdout.txt; receipts/pytest-targeted8.json; probes/RESULTS.json#collect; probes/RESULTS.json#sealed_pytest",
   claim_drift="FRESH_FULL_GREEN_NOT_ESTABLISHED",
   negative_probe="FAIL observed: 15 F printed before 600s timeout (run incomplete)",
   fix_shape="Re-run full suite to completion with adequate timeout/clean environment (sealed run took ~19 min); record raw stdout/exit/sha",
   owner_ticket="RESIDUAL-NEW-FULL-PYTEST-TIMEOUT", trigger="next full-suite verification window", expiry="2027-01-15",
   interim_disposition="Use sealed 969/0/5 + fresh collect 974 exact + targeted 42 passed receipt; do not claim fresh full-green",
   acceptance_method="full pytest exit 0 with documented pass/fail/skip and subject-bound receipt",
   test_collected=974, test_executed="NOT_COMPLETED", test_skipped="NOT_COMPLETED",
   test_strength_evidence="collect 974 exact == sealed 969+5; targeted 42 passed exit 0 receipt; full rerun timeout observed 15 F",
   seed_refs=[])

TRANS = [
    ("HCS-S6-042", "FOUR-TRANSITION-OPA", "OPA enforce", "SHADOW_ONLY", "guard_opa_enforce('enforce') fails closed",
     "AES/AMBP/governance/FOUR-TRANSITION-POINTS.json:15-55", "SEED-OPA",
     "Transition OPA enforce explicitly SHADOW_ONLY, enabled=false, allowed ci_shadow/decision_log_analysis, prohibited runtime_enforce/receipt_authority/replace_pinned_evaluator; actual probe guard fails closed."),
    ("HCS-S6-043", "FOUR-TRANSITION-CEDAR", "Cedar runtime", "NOT_INSTALLED_SHADOW_ANALYSIS_ONLY", "guard_cedar_runtime(runtime_install=True) fails closed",
     "AES/AMBP/governance/FOUR-TRANSITION-POINTS.json:56-96", "SEED-CEDAR",
     "Transition Cedar runtime explicitly NOT_INSTALLED_SHADOW_ANALYSIS_ONLY, enabled=false, prohibited runtime_pdp_pep/authorization_authority; actual probe guard fails closed."),
    ("HCS-S6-044", "FOUR-TRANSITION-AIKD", "AIKD decision authority", "FACTS_ONLY_LOCAL_UNVERIFIED", "guard_aikd_use('decision',...) fails closed",
     "AES/AMBP/governance/FOUR-TRANSITION-POINTS.json:97-126", "SEED-AIKD-TP",
     "Transition AIKD decision authority explicitly FACTS_ONLY_LOCAL_UNVERIFIED, enabled=false, local_unverified_never_pass=true; facts-only M vs decision S; actual guard fails closed."),
    ("HCS-S6-045", "FOUR-TRANSITION-HERMES", "Hermes / external host policy write", "PROPOSAL_ONLY", "guard_hermes_policy_write fails closed",
     "AES/AMBP/governance/FOUR-TRANSITION-POINTS.json:127-165", "SEED-HERMES-TP",
     "Transition Hermes / external host policy write explicitly PROPOSAL_ONLY, enabled=false, allowed draft_proposal/read_only_diff_review, prohibited active_policy_write/self_widening/auto_promote; actual guard fails closed."),
]
for sid, lref, name, status, guard_note, sloc, seed, reason in TRANS:
    add_extra({
        "stable_id": sid, "dedup_key": f"S6_POLICY_PACK|transition_point|{lref}|{lref}",
        "legacy_ref": lref, "surface": "S6_POLICY_PACK", "component": "Four transition points",
        "capability": f"{name} — {status}, enabled=false", "gap_hint": "", "source_locator": sloc,
    }, truth_axis="HALF_SET_HONEST", disposition_axis="EXPLICIT_NO_DO", severity="MEDIUM",
       existence_flow="PASS", verification_level="ACTUAL_RUN", reachability_status="REACHABLE",
       classification_reason=reason,
       claim_verbatim=f"transition_id={lref.replace('FOUR-TRANSITION-','').replace('OPA','OPA_ENFORCE').replace('CEDAR','CEDAR_RUNTIME').replace('AIKD','AIKD_DECISION').replace('HERMES','HERMES_POLICY_WRITE')}; current_status={status}; enabled=false",
       claim_locator=sloc.split(";")[0],
       evidence_paths=f"{sloc}; probes/RESULTS.json#transition_guards",
       negative_probe=f"PASS {guard_note}",
       fix_shape="No activation; keep disabled; activation requires manifest activation_requires (new CR, pin/parity/negative/rollback/two reviews)",
       owner_ticket="none (explicit no-do; revisit new CR)", trigger="new CR + all activation_requires satisfied",
       expiry="2027-01-31", post_expiry_consequence="auto-reclassify as expired/misconfigured if enabled without CR; escalate Owner",
       interim_disposition=f"{status}; enabled=false; no runtime authority", acceptance_method="guard returns disabled/error; enabled remains false; negative probe",
       seed_refs=[seed])

add_extra({
    "stable_id": "HCS-S6-046", "dedup_key": "S6_POLICY_PACK|guardian_review_gap|caller_make_guardian_review|NEW",
    "legacy_ref": "NEW", "surface": "S6_POLICY_PACK", "component": "Policy runtime amendment/guardian",
    "capability": "Amendment requires INDEPENDENT_GUARDIAN_REVIEW_PASS, but policy_runtime.make_guardian_review can be called by caller to emit PASS receipt; no independent principal enforcement/direct-harness binding",
    "gap_hint": "", "source_locator": "AES/src/aes/r21/policy_runtime.py:2475",
}, truth_axis="HALF_SET_MASQUERADING", disposition_axis="RESIDUAL_LEDGER", severity="HIGH",
   existence_flow="PARTIAL", verification_level="TESTED", reachability_status="REACHABLE",
   classification_reason="policy_runtime.make_guardian_review(subject_digest, decision='PASS', fresh_context=True) returns a finalized AES_INDEPENDENT_GUARDIAN_REVIEW_V1 receipt from caller inputs; amendment policy requires INDEPENDENT_GUARDIAN_REVIEW_PASS. No independent principal/key check found in helper; potential fake-completion verification gap.",
   claim_verbatim="amendment.effective_conditions includes INDEPENDENT_GUARDIAN_REVIEW_PASS; self_approval_by_implementer FORBIDDEN",
   claim_locator="AES/src/aes/r21/policy_runtime.py:2475",
   evidence_paths="AES/src/aes/r21/policy_runtime.py:2475-2505; AES/core/policies/aes-owner-policy-pack.v1.0.json:amendment",
   claim_drift="OVERCLAIM (guardian independence not mechanically enforced)",
   fix_shape="Reject caller-generated guardian receipts in amendment path; require external guardian principal/trust-store signature + raw review hash; negative test caller/self PASS rejected",
   owner_ticket="RESIDUAL-NEW-GUARDIAN-SELFGEN", trigger="next policy/amendment hardening", expiry="2027-01-31",
   interim_disposition="Do not rely on guardian review independence; treat amendment auto-conditions unverified",
   acceptance_method="Caller-forged guardian PASS rejected; real external guardian receipt required; regression tests green",
   negative_probe="NOT_RUN (static code finding)", seed_refs=["SEED-PATCH-RULES"])

add_extra({
    "stable_id": "HCS-S6-047", "dedup_key": "S6_POLICY_PACK|guard_callers|require_policy_dependency_free_tests_only|NEW",
    "legacy_ref": "NEW", "surface": "S6_POLICY_PACK", "component": "OPA/Cedar dependency-free boundary",
    "capability": "require_policy_dependency_free exists but is called only by tests, not by runtime entry; runtime OPA/Cedar dependency-free enforcement not wired",
    "gap_hint": "", "source_locator": "AES/src/aes/r21/policy_runtime.py:4411",
}, truth_axis="HALF_SET_HONEST", disposition_axis="NEXT_STAGE_MAKER", severity="MEDIUM",
   existence_flow="PARTIAL", verification_level="TESTED", reachability_status="TEST_ONLY",
   classification_reason="require_policy_dependency_free has only test callers (test_policy_redteam.py:113, test_policy_shadow.py:191); no runtime startup/import guard caller. OPA/Cedar are not imported by design, but dependency-free boundary is test-only.",
   claim_verbatim="OPA/Cedar boundary dependency-free check (policy_runtime.require_policy_dependency_free)",
   claim_locator="AES/src/aes/r21/policy_runtime.py:4411",
   evidence_paths="AES/src/aes/r21/policy_runtime.py:4411; AES/tests/test_policy_redteam.py:113; AES/tests/test_policy_shadow.py:191",
   claim_drift="GAP_TEST_ONLY_GUARD",
   fix_shape="Wire dependency-free source scan to runtime startup/release gate; add negative test importing opa/cedar fails runtime gate",
   owner_ticket="MAKER-DEP-FREE-RUNTIME-GUARD", trigger="next MAKER/policy runtime hardening", expiry="2027-01-31",
   interim_disposition="OPA/Cedar not authoritative/installed; do not claim runtime dependency-free gate enforced",
   acceptance_method="Runtime gate executes dependency-free scan and rejects opa/cedar import; receipt",
   negative_probe="NOT_RUN (caller scan only)", seed_refs=["SEED-OPA-CEDAR"])

add_extra({
    "stable_id": "HCS-S6-048", "dedup_key": "S6_POLICY_PACK|budget_caps|triple_source_inconsistency|NEW",
    "legacy_ref": "NEW", "surface": "S6_POLICY_PACK", "component": "Budget calibration/policy",
    "capability": "Budget caps triple inconsistency: policy pack v1.0 hard caps null; G0_CALIBRATED_HARD_CAPS in policy_defaults; run_facade uses G0; pev3_calibrated_policy_view only tests",
    "gap_hint": "", "source_locator": "AES/src/aes/r23/policy_defaults.py:23",
}, truth_axis="HALF_SET_MASQUERADING", disposition_axis="RESIDUAL_LEDGER", severity="MEDIUM",
   existence_flow="PARTIAL", verification_level="TESTED", reachability_status="PARTIAL",
   classification_reason="R-11 says budget calibration fixed/verified, but canonical policy pack budget_model hard caps remain null; runtime run_facade.py:879,908 uses compiled G0_CALIBRATED_HARD_CAPS; pev3_calibrated_policy_view only called in tests. Policy-pack budget enforcement claim is not true; runtime applies code constants.",
   claim_verbatim="R-11 budget calibration fixed verified; policy pack hard caps null; run_facade uses G0_CALIBRATED_HARD_CAPS",
   claim_locator="AES/AMBP/governance/R-01..R-14-DISPOSITION.tsv:12",
   evidence_paths="AES/core/policies/aes-owner-policy-pack.v1.0.json:budget_model; AES/src/aes/r23/policy_defaults.py:23; AES/src/aes/r23/run_facade.py:879; AES/tests/test_pev3_budget_calibration.py:47",
   claim_drift="OVERCLAIM_CALIBRATION_NOT_IN_CANONICAL_POLICY",
   fix_shape="Single source of truth: write calibrated caps into canonical policy pack or derive admitted policy view at runtime; run_facade reads policy pack; negative test mismatch rejects",
   owner_ticket="RESIDUAL-NEW-BUDGET-CAPS", trigger="next budget/policy calibration sync", expiry="2027-01-31",
   interim_disposition="Runtime uses compiled G0 constants; policy pack caps null; do not claim policy-pack budget enforcement",
   acceptance_method="Policy digest + calibrated caps consistent; runtime reads admitted policy pack; negative mismatch fails closed",
   negative_probe="NOT_RUN (static + test-call scan)", seed_refs=["SEED-PATCH-RULES"])

# Specific corrections from lanes + classifier.
for c in rows:
    sid = c["stable_id"]
    if sid == "HCS-S1-002":
        c.update({"truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                  "classification_reason": "parse-mature declared AVAILABLE_CONFIGURED but no test/execution/value-flow evidence in census; unknown truth defaults to masquerading per CRITERIA",
                  "claim_drift": "AVAILABLE_CLAIM_NOT_PROVEN", "severity": "MEDIUM",
                  "owner_ticket": "RESIDUAL-NEW-PARSER-E2E", "trigger": "real PDF/OOXML parse probe with locators",
                  "expiry": "2027-01-15", "interim_disposition": "Do not claim parse-mature PASS; parser route not exercised"})
    if sid == "HCS-S1-007":  # conditional_rlm
        c.update({"disposition_axis": "NEXT_STAGE_MAKER", "classification_reason": "DEFAULT_HOLD; validated NativeRLMReceipt required; not an early explicit no-do; condition-based hold -> next stage when provider receipt exists",
                  "trigger": "validated NativeRLMReceipt from real host-model recursive session", "expiry": "2027-01-31"})
    if sid == "HCS-S1-010":  # specialist_deep_positive
        c.update({"disposition_axis": "NEXT_STAGE_MAKER", "classification_reason": "U1_DEPENDENT; no U1 HIT configured; LIMITED is not positive PASS; next stage after U1 branches HIT",
                  "trigger": "authorized U1 channels configured and all branches HIT", "expiry": "2027-01-31"})
    if sid == "HCS-S1-025":  # U1 channel
        c["classification_reason"] = "Base U1 channel configured/acknowledged as local CKRS bridge; u1_hit_claimed=false; operator_fed/local stub, network_used=false; no real U1 HIT"
        c["gap"] = "Local bridge configured/acknowledged; no real U1 HIT/network execution"
        c["interim_disposition"] = "Local CKRS bridge only (configured but no network HIT); never label U1 HIT"
    if sid == "HCS-S1-035":  # AES P2 pipeline
        c["evidence_paths"] = "receipts/pytest-targeted8.json; receipts/aes-p2-help.stdout.txt; probes/RESULTS.json"
        c["test_strength_evidence"] = "8 targeted test modules: 42 collected; targeted rerun receipt exit 0 with 42 dots; full rerun separate HCS-S8-023 timed out"
        c["verification_level"] = "ACTUAL_RUN"
    if sid == "HCS-S1-039":  # CEE
        c.update({"truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                  "existence_flow": "PARTIAL", "reachability_status": "UNREACHABLE",
                  "reachability_path": "aes.cee_v1 unreachable from aes.cli/aes.__main__ AST closure (cli.py:1466 uses aes.cee, not cee_v1)",
                  "classification_reason": "CEE v1 exists and policy declares cee_claim=DESCRIPTIVE_ONLY (decision 2026-12-20); however aes.cee_v1 is unreachable from real CLI closure (cli uses aes.cee); descriptive-only boundary honest, wiring partial",
                  "evidence_paths": "AES/src/aes/cee_v1.py; AES/src/aes/cli.py:1466; AES/core/profiles/aes-joint.json:cee_claim; probes/RESULTS.json#reachability",
                  "proof_level": "DECLARED", "verification_level": "DECLARED",
                  "notes": "Canonical CEE decision is matrix-gated DESCRIPTIVE_ONLY; do not claim cee_v1 wired"})
    if sid == "HCS-S1-040":  # SBB
        c.update({"truth_axis": "HALF_SET_HONEST", "disposition_axis": "EXPLICIT_NO_DO",
                  "existence_flow": "PARTIAL", "reachability_status": "PARTIAL",
                  "reachability_path": "AES adapter aes.sbb_v1 unreachable from AES CLI; canonical PA AES-PA-ASES/src/pa_ases/sbb_v1.py consumed by PA cli/chain_gates (not directly run in census)",
                  "classification_reason": "SBB is library layer (side-effect free); AES adapter aes.sbb_v1 is unreachable from AES CLI; canonical PA sbb_v1 exists and is consumed by PA chain/cli, but no direct runtime probe in census",
                  "evidence_paths": "AES-PA-ASES/src/pa_ases/sbb_v1.py; AES-PA-ASES/src/pa_ases/chain_gates.py; AES/src/aes/sbb_v1.py; probes/RESULTS.json#reachability",
                  "proof_level": "DECLARED", "verification_level": "DECLARED",
                  "notes": "Keep as library only; not installer/authority"})
    if sid in ("HCS-S2-007", "HCS-S4-003", "HCS-S5-004"):
        c.update({"disposition_axis": "NEXT_STAGE_MAKER",
                  "classification_reason": c.get("classification_reason", "") + "; no early explicit-no-do decision record for P2 refresh; treat as historical trial -> next-stage refresh scope",
                  "trigger": "Owner requests host/seat refresh to P2 subject", "expiry": "2027-01-31"})
    if sid == "HCS-S7-026" or sid == "HCS-S8-018":  # R-P1-01
        c["classification_reason"] = "Accepted-until: AMBP r23 spec verifier receipt is second-seat Claude Code 2.1.314 via OpenCode Go (deepseek-v4.1-flash) unsigned cross-harness review (authors=AES-main, signed_external=false), not separate OS principal; signed ephemeral key pinned in review; expires 2027-01-15"
        c["interim_disposition"] = "Unsigned same-family cross-harness review only; not independent OS principal or host attestation"
    if sid == "HCS-S7-027":
        c.update({"truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                  "classification_reason": "P1-BACKLOG is called single source of truth but marks CLASS-R-01 DISPOSITIONED_P1/NONE with no policy/ledger change and omits R-P1-02 from signed ledger; status surface overstates closure",
                  "claim_drift": "STATUS_OVERCLAIM"})
    if sid == "HCS-S7-028":
        c.update({"truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                  "classification_reason": "P1-P2-THREE-AXIS mirrors wrong status: CLASS-R-01 complete/NONE; R-P1-02 absent from signed ledger; authority table inconsistent with evidence",
                  "claim_drift": "STATUS_OVERCLAIM"})
    if sid == "HCS-S7-031":  # T11/T12 standing pack
        c.update({"truth_axis": "HALF_SET_MASQUERADING", "disposition_axis": "RESIDUAL_LEDGER",
                  "classification_reason": "T16/CLOSEOUT claim T11/T12 written into policy pack/ledger standing section, but canonical policy pack has no T11/T12 standing block and RESIDUAL-LEDGER still 8 events/no append; only evidence object AES/evidence/p2/P2-POLICY-PACK-STANDING.json exists. Waiting state/expiry/no-push/no-UAC are correct.",
                  "claim_drift": "OVERCLAIM_POLICY_LEDGER_NOT_WRITTEN",
                  "gap": "Standing authorization exists only in evidence/p2; not in canonical policy pack or signed ledger",
                  "fix_shape": "Either write approved standing section into protected policy path via proper amendment receipt, or correct T16/closeout claim; no forged ledger append",
                  "owner_ticket": "RESIDUAL-NEW-T11-T12-WRITEBACK", "trigger": "next policy/ledger sync or before relying on policy-pack authority",
                  "expiry": "2027-01-15", "interim_disposition": "WAITING_TRIGGER_AUTHORIZED in evidence only; not canonical policy/ledger",
                  "acceptance_method": "Policy digest/amend receipt includes standing section or claim corrected; ledger reconciliation receipt",
                  "petition_ready": True, "petition_ref": "AES/evidence/p2/P2-POLICY-PACK-STANDING.json"})
    if sid in ("HCS-S7-047", "HCS-S7-048"):  # T11/T12 rows
        c.update({"truth_axis": "HALF_SET_MASQUERADING",
                  "claim_drift": "OVERCLAIM_POLICY_LEDGER_NOT_WRITTEN",
                  "classification_reason": c["classification_reason"] + "; T16/CLOSEOUT overclaim that authorization was written into canonical policy pack/ledger (only evidence object exists)",
                  "gap": c.get("gap", "") + "; canonical policy pack/ledger standing writeback missing"})
        c["petition_ready"] = True
        c["petition_ref"] = "AES/evidence/p2/P2-POLICY-PACK-STANDING.json; construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T11/CONDITIONAL-PUSH-RESULT.json"
        if sid == "HCS-S7-047":
            c["single_act"] = "Owner completes gh login (if needed) so T11 remote facts can be verified and 6 conditions evaluated"
            c["not_pressed_consequence"] = "No push/remote readback; local sealed baseline remains; authorization lapses 2027-01-05"
        else:
            c["single_act"] = "Owner presses one UAC prompt once in present window"
            c["not_pressed_consequence"] = "No elevation; S-grade thin signing remains frozen; TEST_ENV_ONLY"
    if sid == "HCS-S7-050":  # R-FLEET-01
        c.update({"truth_axis": "FULL_SET", "disposition_axis": "RETIRE", "severity": "LOW",
                  "existence_flow": "PASS", "verification_level": "ACTUAL_RUN",
                  "classification_reason": "Fleet ticket R-FLEET-01 S blocker was P1 clean basis unconfirmed; P1 CLOSEOUT v2 is converged (Gate A pass, round11 PASS, all five conditions met) and P2 sealed; fleet PACKET p1_clean_action=SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF_NOT_PROPOSED. Superseded/resolved by P1 clean handoff; not an AES residual.",
                  "claim_drift": "STALE_P1_BASIS", "interim_disposition": "Resolved by P1 clean handoff; not appended to AES ledger",
                  "fix_shape": "Retire fleet-ticket R-FLEET-01 record; if reused, re-derive against P2 subject", "owner_ticket": "none (retired)",
                  "trigger": "fleet ticket cleanup / re-derivation", "expiry": "2027-01-15",
                  "single_act": "", "not_pressed_consequence": "", "petition_ready": False,
                  "evidence_paths": "AES/evidence/p1-pev3/P1-CLOSURE.json; construction/AES-P1-UPGRADE-2026-12-28-01/CLOSEOUT-REPORT.md; fleet/l1l2-lite/residual-append/PACKET.json"})
    if sid in ("HCS-S7-036", "HCS-S7-041", "HCS-S7-042", "HCS-S7-046"):  # R-04/09/10/14
        c.update({"disposition_axis": "EXPLICIT_NO_DO",
                  "classification_reason": c.get("classification_reason", "") + "; no current Owner petition/options; boundary decision record R-04..R-14 (2026-12-28) predates census, claim downgraded TEST_ENV_ONLY, revisit only on boundary crossing",
                  "trigger": "explicit boundary-crossing request (external host-trust claim / non-admin principal / clean machine attestation / external NRTV trust root)",
                  "expiry": "2027-01-15", "post_expiry_consequence": "re-report Owner once; remain TEST_ENV_ONLY",
                  "interim_disposition": "Owner boundary; no action requested; claim ceiling TEST_ENV_ONLY",
                  "single_act": "", "not_pressed_consequence": "", "petition_ready": False})
    if sid == "HCS-S8-003":  # pytest log
        c.update({"verification_level": "TESTED",
                  "classification_reason": "Sealed log 969 passed/0 failed/5 skipped total 974 equals fresh collect-only 974; targeted 8-module 42-test rerun passed with receipt; census full rerun timed out (separate HCS-S8-023). No fresh full-green claim.",
                  "interim_disposition": "Sealed log + fresh collect exact + targeted 42 receipt; not fresh full green"})
    if sid == "HCS-S8-005":  # residual chain
        rc = probes["residual_chain"]
        c.update({"classification_reason": f"Chain linkage verified={rc['chain_ok']}; 8 events/4 ids; acceptor distinct={rc['acceptor_distinct']} (proposers aes-main; acceptors verifier/policy); P2 effective active={rc['p2_effective_active']}; R-P1-03 effective closed outside signed ledger, R-P1-02 absent. Independence only local same-machine keys/process, not cross-family.",
                  "knowledge_note": ""})
    if sid == "HCS-S8-007":  # EDL
        c["classification_reason"] = "Current r20 EDL report status IMPROVED with same_oracle=true, version 1.1.2/r20 matches, but tier=B_REAL_TASK_FIXTURE (toy add fixture, not real repo defect); raw_sha256 matches LF-normalized bytes only (not CRLF on disk) and no oracle file in dir so same_oracle cannot be recomputed; r14 report stale (1.1.0/r18); r10 script hardcodes same_oracle=True; loop status only STRUCTURAL_PASS_ONLY."
        c["claim_drift"] = "EDL_CLAIM_WEAK_FIXTURE_ONLY; RAW_SHA_LF_ONLY; NO_ORACLE_FILE"
    if sid in ("HCS-S8-008", "HCS-S8-009"):  # model-chain/tuned
        c.update({"verification_level": "TESTED",
                  "classification_reason": c["classification_reason"] + "; TUNED pkg.independent_review=null is expected: tuned.py:1116-1119 forbids embedding caller review; external TUNED-INDEPENDENT-REVIEW receipt validates separately (package_digest/raw hash match). MODEL-CHAIN-DECISION created_at 05:29:42Z precedes review 06:03:48Z and binds review by path only (no receipt hash); P2 ticket Owner acceptance is closure acceptance, not model-chain active-routing acceptance.",
                  "claim_drift": "WRITEBACK_GAP; REVIEW_BINDING_PATH_ONLY; TIMESTAMP_BEFORE_REVIEW"})
    if sid == "HCS-S8-020":  # R-P1-03
        c.update({"truth_axis": "HALF_SET_HONEST", "disposition_axis": "RESIDUAL_LEDGER",
                  "classification_reason": "Signed ledger still lists R-P1-03 ACCEPTED_UNTIL (Orca dispatch unavailable; direct Claude Code harness substitution); P2 Owner amendment effective-closes/re-registers via direct harness but ledger_mutation=NONE (ephemeral key), effective active 3. Effective-only closure, pending signed addendum/reconcile; not full RETIRE.",
                  "interim_disposition": "Effective active 3 (R-P1-01/04/05) per P2; signed ledger active 4; do not cite ledger as updated",
                  "fix_shape": "Signed addendum/re-registration or new ledger mechanism; exact reconcile summary vs ledger bytes",
                  "owner_ticket": "RESIDUAL-NEW-R-P1-03-LEDGER-RECONCILE"})
    if sid in ("HCS-S8-012", "HCS-S8-013", "HCS-S8-014", "HCS-S8-015", "HCS-S8-016", "HCS-S8-017"):
        c.update({"disposition_axis": "RESIDUAL_LEDGER",
                  "classification_reason": c["classification_reason"] + "; not in signed residual ledger -> propose NEW residual (R1-A1 is major verification binding gap; others minor); fixed-subject evidence not hardened",
                  "owner_ticket": f"RESIDUAL-NEW-{c['legacy_ref']}", "trigger": "next MAKER/residual hardening ticket",
                  "expiry": "2027-01-31", "interim_disposition": "Advisory only; not fixed; TEST_ENV_ONLY",
                  "post_expiry_consequence": "auto-reclassify as expired residual and escalate Owner"})
    if sid == "HCS-S8-019":  # R-P1-02
        c.update({"disposition_axis": "EXPLICIT_NO_DO", "truth_axis": "HALF_SET_HONEST",
                  "classification_reason": "R-P1-02 Orca V5 live apply/worker-start BLOCKED_OWNER_MUST_OPEN; P2 T13 Owner direction Orca V5 not done / direct harness formalized; absent from signed residual ledger; early decision record T13 (2026-12-29) predates census; claim downgraded (no Orca live claim)",
                  "trigger": "Owner reopens Orca live second seat / requires Orca live for S signing", "expiry": "2027-01-15",
                  "interim_disposition": "Orca V5 not done; direct harness only; not in signed residual ledger"})
    if sid == "HCS-S9-002":
        c["notes"] = "Hash root is AES/plugin-dist/aes (901 files/tree 99b32550); hashing outer AES/plugin-dist yields different value and is not the pin basis."
    if sid == "HCS-S9-003":
        c.update({"verification_level": "TESTED",
                  "classification_reason": "Existing INSTALLED-FINGERPRINT-E2E and construction T10 LOCAL-SEALED-READBACK evidence; OWNER-ACCEPTANCE referenced readback hash matches construction copy; P1/P2 ZIP pins recomputed actual in probes. Census did not re-execute restore drill.",
                  "interim_disposition": "Existing restore/readback receipts; not re-run in census",
                  "notes": "Owner ref readback is construction/.../T10/LOCAL-SEALED-READBACK.json (e67c...); AES/evidence/p2/LOCAL-SEALED-READBACK.json is different hash (1f50...), do not mix."})

# Disposition alignment: change amended evidence paths for r_disposition rows and fix R-14 locator.
disp_lines = (AES / "AMBP/governance/R-01..R-14-DISPOSITION.tsv").read_text(encoding="utf-8").splitlines()
disp_by_id = {}
for ln in disp_lines[1:]:
    if ln.strip():
        parts = ln.split("\t")
        disp_by_id[parts[0]] = (ln, parts[4] if len(parts) > 4 else "")
for c in rows:
    if c.get("surface") == "S7_AMBP_GOVERNANCE" and c.get("legacy_ref") in disp_by_id and c["stable_id"] in [f"HCS-S7-{i:03d}" for i in range(33, 47)]:
        rid = c["legacy_ref"]
        ln, ev = disp_by_id[rid]
        ln_no = next(i for i, l in enumerate(disp_lines, 1) if l.startswith(rid + "\t"))
        c["claim_locator"] = f"AES/AMBP/governance/R-01..R-14-DISPOSITION.tsv:{ln_no}"
        c["claim_verbatim"] = ln[:500]
        c["evidence_paths"] = "; ".join(["AES/AMBP/governance/R-01..R-14-DISPOSITION.tsv"] + [x.strip() for x in ev.split(";") if x.strip()])

# Strict truth-axis enforcement: FULL_SET requires real-entry reachability + value flow + discriminating/negative evidence + fresh binding.
for c in rows:
    if c["surface"] == "S6_POLICY_PACK" and c.get("row_kind") in ("policy_decision_class", "policy_forbid") and c.get("existence_flow") == "PASS":
        # policy evaluator probed through real CLI-accessible engine; PEP coverage remains a separate blind spot note
        c["reachability_status"] = "REACHABLE"
        c["reachability_path"] = "AES/src/aes/cli.py:policy explain -> aes.r21.policy_runtime.explain -> policy_engine.evaluate; run_facade.py:636 -> policy_engine.evaluate"
    if c["surface"] == "S7_AMBP_GOVERNANCE" and c.get("row_kind") == "r23_requirement":
        c.update({"truth_axis": "HALF_SET_HONEST" if c["existence_flow"] == "PASS" else c["truth_axis"],
                  "disposition_axis": "RESIDUAL_LEDGER" if c["existence_flow"] == "PASS" else c["disposition_axis"],
                  "classification_reason": c["classification_reason"] + "; AC/generated status NOT_RUN + oracle is test-only (not runtime wiring), so not FULL_SET; residual to reconcile acceptance/verifier closure",
                  "owner_ticket": "RESIDUAL-NEW-R23-REQ-ACCEPTANCE-STATUS",
                  "trigger": "next AMBP r23 acceptance/verifier reconciliation", "expiry": "2027-01-15",
                  "interim_disposition": "Oracle test pass recorded; generated AC status NOT_RUN; no runtime wiring claim"})
    # evidence binding / freshness (no blind auto-green)
    evp = c.get("evidence_paths", "")
    receipt_ok = False
    for piece in [x.strip() for x in evp.split(";")]:
        if piece.startswith("receipts/") and piece.endswith(".json"):
            fp = ROOT / piece
            if fp.is_file():
                try:
                    j = load(fp)
                    if j.get("subject_unchanged") is True or j.get("name") == "subject-recompute":
                        receipt_ok = True
                except Exception:
                    pass
        if piece.startswith("probes/RESULTS.json") and probes.get("subject_digest", {}).get("match"):
            receipt_ok = True
    subject_tree = any(
        p.startswith("AES/") and not p.startswith(("AES/evidence/", "AES/release/", "AES/plugin-dist/", "AES/gpt-upgrade-"))
        for p in [x.strip().split(":")[0] for x in evp.split(";")]
    ) or any(x.strip().split(":")[0] in ("AES/src/aes/cli.py", "AES/src/aes/child_runtime.py") for x in evp.split(";"))
    if receipt_ok:
        c["evidence_freshness"] = "FRESH_SAME_SUBJECT"
        c["evidence_subject_hash"] = SUBJECT
        c["evidence_binding"] = "RECEIPT_BOUND_TO_SUBJECT"
    elif subject_tree and c.get("surface") not in ("S8_EVIDENCE_LEDGER", "S9_SEAL_RESTORE"):
        c["evidence_freshness"] = "FRESH_SAME_SUBJECT"
        c["evidence_subject_hash"] = SUBJECT
        c["evidence_binding"] = "SUBJECT_TREE"
    else:
        if c.get("evidence_freshness") in ("UNBOUND", "", None) or c.get("surface") in ("S8_EVIDENCE_LEDGER", "S9_SEAL_RESTORE"):
            c["evidence_freshness"] = "UNBOUND"
            c["evidence_subject_hash"] = "UNBOUND"
            c["evidence_binding"] = "EXCLUDED_FROM_SUBJECT_UNBOUND"
        elif c.get("evidence_binding") in ("UNBOUND", "", None):
            c["evidence_subject_hash"] = "UNBOUND"
            c["evidence_binding"] = "EXTERNAL_TO_SUBJECT_UNBOUND"
    # strict FULL_SET gate
    if c["truth_axis"] == "FULL_SET":
        ok = (c.get("reachability_status") == "REACHABLE" and c.get("existence_flow") == "PASS"
              and c.get("verification_level") in ("ACTUAL_RUN", "TESTED")
              and c.get("evidence_freshness") == "FRESH_SAME_SUBJECT"
              and c.get("negative_probe") not in ("", "NOT_RUN", "NOT_RUN_IN_CENSUS", "FAIL", "NOT_APPLICABLE"))
        if not ok:
            if c.get("existence_flow") == "UNKNOWN" and c.get("reachability_status") == "UNKNOWN":
                c["truth_axis"] = "HALF_SET_MASQUERADING"
            else:
                c["truth_axis"] = "HALF_SET_HONEST"
            if c["disposition_axis"] == "NONE_NO_GAP":
                c["disposition_axis"] = "NEXT_STAGE_MAKER"
            c["classification_reason"] += f" [strict-downgrade: FULL_SET criteria not all met: reach={c.get('reachability_status')}, exist={c.get('existence_flow')}, verify={c.get('verification_level')}, fresh={c.get('evidence_freshness')}, neg={c.get('negative_probe')}]"
            c["interim_disposition"] += "; 期間宣稱上限：TEST_ENV_ONLY（不得宣稱 capability complete/active）"
            if c.get("trigger") in ("", "next subject change or Owner authorization"):
                c["trigger"] = f"next MAKER/residual ticket for {c['capability'][:60]}"
            if c.get("expiry") in ("2027-01-15", "n/a", ""):
                c["expiry"] = "2027-01-31"
            c["post_expiry_consequence"] = "auto-upgrade to HALF_SET_MASQUERADING / escalate Owner"
            c["severity"] = "MEDIUM" if c.get("severity") == "INFO" else c.get("severity")
    # explicit no-do requires early decision record; generic maker triggers/claim ceilings
    if c["disposition_axis"] == "NEXT_STAGE_MAKER":
        if "期間宣稱上限" not in c.get("interim_disposition", ""):
            c["interim_disposition"] += "; 期間宣稱上限：TEST_ENV_ONLY（不得宣稱完整/已啟用）"
        if c.get("trigger") in ("", "next subject change or Owner authorization"):
            c["trigger"] = f"next MAKER ticket for {c['capability'][:60]}"
        if c.get("expiry") in ("", "n/a"):
            c["expiry"] = "2027-01-31"
        c["post_expiry_consequence"] = "auto-reclassify as HALF_SET_MASQUERADING and escalate Owner"
    if c["disposition_axis"] == "RESIDUAL_LEDGER":
        if c.get("owner_ticket") in ("AES-HALF-CENSUS-2026-12-29", ""):
            c["owner_ticket"] = "RESIDUAL-NEW-" + c["stable_id"]
        if c.get("trigger") in ("next subject change or Owner authorization", ""):
            c["trigger"] = f"next residual preflight for {c['capability'][:60]}"
        if c.get("expiry") in ("", "n/a"):
            c["expiry"] = "2027-01-15"
        if "auto-reclassify" not in c.get("post_expiry_consequence", ""):
            c["post_expiry_consequence"] = "EVENT_DRIVEN_AUTO_REOPEN at next preflight; auto-reclassify expired and escalate Owner"

# seed_refs cleanup (remove cross-contaminated mappings)
for c in rows:
    sr = set(c.get("seed_refs", []))
    if c["stable_id"] == "HCS-S8-006":
        sr.discard("SEED-R-P1-01")
    if c["stable_id"] == "HCS-S5-002":
        sr.discard("SEED-TUNED-ROUTING"); sr.discard("SEED-T11-T12")
    if c["stable_id"] in ("HCS-S1-038", "HCS-S1-041", "HCS-S6-041"):
        sr.discard("SEED-HERMES-TP"); sr.discard("SEED-AIKD-TP"); sr.discard("SEED-OPA"); sr.discard("SEED-CEDAR")
    c["seed_refs"] = sorted(sr)

# ---------------------------------------------------------------- derived files
C = ROOT / "census"
C.mkdir(exist_ok=True)

cols = [
    "schema_version", "stable_id", "dedup_key", "legacy_ref", "surface", "row_kind", "component", "capability", "gap",
    "claim_verbatim", "claim_locator", "claim_level", "proof_level", "claim_ceiling",
    "evidence_paths", "evidence_grade", "evidence_freshness", "evidence_subject_hash", "evidence_binding",
    "reachability_path", "reachability_status", "test_strength_evidence",
    "test_collected", "test_executed", "test_skipped", "mutation_probe", "negative_probe",
    "existence_flow", "claim_drift", "verification_level",
    "truth_axis", "disposition_axis", "classification_reason", "classifier",
    "severity", "dependencies", "fix_shape", "cost_tier", "acceptance_method",
    "interim_disposition", "owner_ticket", "trigger", "expiry", "post_expiry_consequence",
    "single_act", "not_pressed_consequence", "petition_ready", "petition_ref", "seed_refs",
    "consumers", "handoff_status", "detection_model", "blind_spot", "not_checked", "notes",
]
jsonl = "".join(json.dumps({k: c.get(k, "") for k in cols}, ensure_ascii=False, sort_keys=True) + "\n" for c in rows)
(C / "CENSUS.jsonl").write_text(jsonl, encoding="utf-8", newline="\n")
with (C / "CENSUS.tsv").open("w", encoding="utf-8", newline="\n") as fh:
    fh.write("\t".join(cols) + "\n")
    for c in rows:
        vals = []
        for k in cols:
            v = c.get(k, "")
            if isinstance(v, list):
                v = ";".join(str(x) for x in v)
            vals.append(str(v).replace("\t", " ").replace("\n", " ").replace("\r", " "))
        fh.write("\t".join(vals) + "\n")
census_sha = hashlib.sha256(jsonl.encode("utf-8")).hexdigest()
census_tsv_sha = hashlib.sha256((C / "CENSUS.tsv").read_bytes()).hexdigest()

schema = {
    "schema_version": "1.0",
    "kind": "AES_HALF_CENSUS_ROW_SCHEMA",
    "columns": cols,
    "required_columns": cols,
    "truth_axis_values": ["FULL_SET", "HALF_SET_HONEST", "HALF_SET_MASQUERADING"],
    "disposition_axis_values": ["PATCH_BASE", "RESIDUAL_LEDGER", "OWNER_TRUE_GATE", "NEXT_STAGE_MAKER", "EXPLICIT_NO_DO", "RETIRE", "NONE_NO_GAP"],
    "disposition_note": "NONE_NO_GAP added for FULL_SET rows with no gap; the six Owner-facing gap dispositions remain as specified.",
    "verification_levels": ["UNVERIFIED", "DECLARED", "TESTED", "ACTUAL_RUN"],
    "claim_ceiling": "TEST_ENV_ONLY",
    "host_authenticity_verified": False,
    "stable_id_pattern": "^HCS-S[1-9]-[0-9]{3}$",
    "dedup_key_rule": "surface|row_kind|normalized_capability|legacy_ref; duplicates only if identical",
    "superseded_pointer": None,
    "ledger_pointer": None,
}
(C / "SCHEMA.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

# classification file
classification = [{k: c.get(k, "") for k in
                   ("schema_version", "stable_id", "dedup_key", "legacy_ref", "surface",
                    "truth_axis", "disposition_axis", "classification_reason", "classifier",
                    "severity", "owner_ticket", "trigger", "expiry", "post_expiry_consequence")} for c in rows]
with (C / "CLASSIFICATION.tsv").open("w", encoding="utf-8", newline="\n") as fh:
    ccols = list(classification[0].keys())
    fh.write("\t".join(ccols) + "\n")
    for r in classification:
        fh.write("\t".join(str(r.get(k, "")).replace("\t", " ").replace("\n", " ") for k in ccols) + "\n")
(ROOT / "classification/CLASSIFICATION.jsonl").write_text(
    "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in classification),
    encoding="utf-8", newline="\n")

# claim drift
drift = []
for c in rows:
    if c.get("claim_drift") not in ("NO_DRIFT", "", None) or c["truth_axis"] != "FULL_SET":
        drift.append({
            "stable_id": c["stable_id"], "surface": c["surface"], "legacy_ref": c["legacy_ref"],
            "claim_verbatim": c["claim_verbatim"], "claim_locator": c["claim_locator"],
            "claim_level": c["claim_level"], "proof_level": c["proof_level"],
            "claim_drift": c["claim_drift"], "truth_axis": c["truth_axis"],
            "disposition_axis": c["disposition_axis"], "severity": c["severity"],
            "reason": c["classification_reason"],
        })
with (C / "CLAIM-DRIFT.tsv").open("w", encoding="utf-8", newline="\n") as fh:
    dcols = ["stable_id", "surface", "legacy_ref", "claim_verbatim", "claim_locator",
             "claim_level", "proof_level", "claim_drift", "truth_axis", "disposition_axis",
             "severity", "reason"]
    fh.write("\t".join(dcols) + "\n")
    for d in drift:
        fh.write("\t".join(str(d.get(k, "")).replace("\t", " ").replace("\n", " ") for k in dcols) + "\n")

# NOT_CHECKED list
not_checked = []
for c in rows:
    nc = c.get("not_checked", "")
    if nc and nc != "see census/NOT-CHECKED.tsv":
        not_checked.append({"stable_id": c["stable_id"], "surface": c["surface"],
                            "legacy_ref": c["legacy_ref"], "not_checked": nc,
                            "reason": c.get("blind_spot", "")})
not_checked.extend([
    {"stable_id": "GLOBAL-01", "surface": "S4/S5", "legacy_ref": "NEW",
     "not_checked": "Orca live apply / worker-start / GUI", "reason": "Owner has not opened Orca; V5 BLOCKED_OWNER_MUST_OPEN"},
    {"stable_id": "GLOBAL-02", "surface": "S4", "legacy_ref": "NEW",
     "not_checked": "Muse VM remote tree/doctor/loop status", "reason": "No authorized remote channel; UNREACHABLE_UNVERIFIED"},
    {"stable_id": "GLOBAL-03", "surface": "S9", "legacy_ref": "NEW",
     "not_checked": "T12 UAC elevation / admin ACL readback", "reason": "Owner not present; UAC not pressed; research-only"},
    {"stable_id": "GLOBAL-04", "surface": "S2", "legacy_ref": "NEW",
     "not_checked": "GitHub remote readback/push", "reason": "Research-only no network push; gh not authenticated in prior T11 HOLD"},
    {"stable_id": "GLOBAL-05", "surface": "S1", "legacy_ref": "NEW",
     "not_checked": "QMD hybrid PASS (index/search with embeddings)",
     "reason": "Attempted in census: qmd-sectionize/init ok, qmd-index exit 3 SQLITE_CANTOPEN, qmd-search returned explicit FALLBACK lexical_fallback (not_hybrid_pass=true)"},
    {"stable_id": "GLOBAL-06", "surface": "S1", "legacy_ref": "NEW",
     "not_checked": "parse-mature on real PDF/OOXML/OCR corpus", "reason": "Capability declared configured; no real document parse run in census"},
    {"stable_id": "GLOBAL-07", "surface": "S7/S8", "legacy_ref": "NEW",
     "not_checked": "OS ACL/scheduled-task/CNG key live probes for reviewer gate", "reason": "doctor structural/readiness output read only; no elevation or live reviewer gate run"},
])
with (C / "NOT-CHECKED.tsv").open("w", encoding="utf-8", newline="\n") as fh:
    ncols = ["stable_id", "surface", "legacy_ref", "not_checked", "reason"]
    fh.write("\t".join(ncols) + "\n")
    for n in not_checked:
        fh.write("\t".join(str(n.get(k, "")).replace("\t", " ").replace("\n", " ") for k in ncols) + "\n")

# SEEDS: all 25 required seeds mapped to census rows
seed_defs = [
    ("SEED-AIKD", "AIKD facts-only 無判定權", "HALF_SET_HONEST", "EXPLICIT_NO_DO", "transition guard AIKD_DECISION disabled + facts-only candidate; probe guard fails closed"),
    ("SEED-CEE", "CEE 描述層 DESCRIPTIVE_ONLY", "FULL_SET", "EXPLICIT_NO_DO", "policy/profile cee_claim DESCRIPTIVE_ONLY; never gate"),
    ("SEED-SBB", "SBB 函式庫層", "FULL_SET", "EXPLICIT_NO_DO", "sbb_v1 side-effect-free library; not installer/authority"),
    ("SEED-OPA", "四轉換點 OPA enforce 未啟用", "HALF_SET_HONEST", "EXPLICIT_NO_DO", "FOUR-TRANSITION-POINTS OPA SHADOW_ONLY enabled=false; guard fails closed"),
    ("SEED-CEDAR", "四轉換點 Cedar runtime 未啟用", "HALF_SET_HONEST", "EXPLICIT_NO_DO", "Cedar NOT_INSTALLED_SHADOW_ANALYSIS_ONLY; guard fails closed"),
    ("SEED-AIKD-TP", "四轉換點 AIKD decision authority 未啟用", "HALF_SET_HONEST", "EXPLICIT_NO_DO", "AIKD FACTS_ONLY_LOCAL_UNVERIFIED enabled=false"),
    ("SEED-HERMES-TP", "四轉換點 Hermes/external host policy write 未啟用", "HALF_SET_HONEST", "EXPLICIT_NO_DO", "Hermes PROPOSAL_ONLY enabled=false; guard fails closed"),
    ("SEED-WAVE5", "Wave5 排除", "HALF_SET_HONEST", "EXPLICIT_NO_DO", "P2 SCOPE/TRANSITION receipt EXCLUDED_DEFERRED_TO_LATER_PHASE"),
    ("SEED-R-02", "R-02 guardian timer", "HALF_SET_HONEST", "RETIRE", "GUARDIAN pipeline retired; timer not repaired; historical receipts kept"),
    ("SEED-R-04", "R-04 Owner boundary", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "claim ceiling TEST_ENV_ONLY; host-trust claim requires Owner act"),
    ("SEED-R-09", "R-09 Owner boundary", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "Main admin can bypass software boundary; Owner principal boundary"),
    ("SEED-R-10", "R-10 Owner boundary", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "clean-machine/external claim requires Owner host attestation"),
    ("SEED-R-14", "R-14 Owner boundary", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "external NRTV trust root/qualification claim requires Owner"),
    ("SEED-R1-A1", "round5 advisory R1-A1", "HALF_SET_HONEST", "NEXT_STAGE_MAKER", "provider pin/capability_inputs not evidence-bound"),
    ("SEED-R1-A2", "round5 advisory R1-A2", "HALF_SET_HONEST", "NEXT_STAGE_MAKER", "build_tuned_package stores caller paired_eval"),
    ("SEED-R1-A3", "round5 advisory R1-A3", "HALF_SET_HONEST", "NEXT_STAGE_MAKER", "TRANSITION-GUARD-RECEIPT static all-true; producer missing in packet"),
    ("SEED-R1-A4", "round5 advisory R1-A4", "HALF_SET_HONEST", "NEXT_STAGE_MAKER", "tuned-build caller --subject-digest override"),
    ("SEED-R1-A5", "round5 advisory R1-A5", "HALF_SET_HONEST", "NEXT_STAGE_MAKER", "blocking severity recount case-sensitive"),
    ("SEED-R1-A6", "round5 advisory R1-A6", "HALF_SET_HONEST", "NEXT_STAGE_MAKER", "P1-DISPOSITION-AUDIT declarative without per-claim hashes"),
    ("SEED-R-P1-01", "R-P1-01", "HALF_SET_HONEST", "RESIDUAL_LEDGER", "accepted-until unsigned cross-harness verifier; not separate OS principal"),
    ("SEED-R-P1-02", "R-P1-02", "HALF_SET_HONEST", "EXPLICIT_NO_DO", "Orca V5 live blocked owner; T13 Orca V5 not done; absent from signed ledger"),
    ("SEED-R-P1-03", "R-P1-03", "HALF_SET_HONEST", "RETIRE", "accepted-until ledger; Owner amendment closed/re-registered direct harness outside ledger"),
    ("SEED-R-P1-04", "R-P1-04", "HALF_SET_HONEST", "RESIDUAL_LEDGER", "StoryForge public reference boundary; LICENSE/trademark before commercialization"),
    ("SEED-R-P1-05", "R-P1-05", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "single-UAC trust root preverified not elevated; T12 standing authorization waiting trigger"),
    ("SEED-T11", "T11 監看", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "conditional push WAITING_TRIGGER_AUTHORIZED expiry 2027-01-05; no push"),
    ("SEED-T12", "T12 監看", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "conditional UAC WAITING_TRIGGER_AUTHORIZED expiry 2027-01-05; no elevation"),
    ("SEED-PATCH-RULES", "patch 規則機械強制", "HALF_SET_HONEST", "NEXT_STAGE_MAKER", "textual future_change_policy only; no runtime mechanical gate found"),
    ("SEED-MODEL-CHAIN", "MODEL-CHAIN 回寫", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "MODEL-CHAIN-DECISION candidate pending Owner; active routing unchanged; no writeback"),
    ("SEED-CLASS-R-01", "CLASS-R-01 承接", "HALF_SET_MASQUERADING", "PATCH_BASE", "DISPOSITIONED_P1 with no policy change/ledger; push AUTO visibility gap reproduced"),
    ("SEED-OPA-CEDAR", "evaluator OPA/Cedar", "HALF_SET_HONEST", "EXPLICIT_NO_DO", "stdlib policy engine; OPA shadow/Cedar not installed; dependency-free guard"),
    ("SEED-EDL", "EDL 宣稱", "HALF_SET_HONEST", "NEXT_STAGE_MAKER", "r20 IMPROVED fixture tier; r14 stale; r10 hardcodes same_oracle; loop status structural only"),
    ("SEED-DOCTOR-LF-HASH", "doctor LF-hash", "FULL_SET", "NONE_NO_GAP", "LF variant accepted (tree_variant LF_NORMALIZED_OFFICIAL_ZIP); raw accepted; cache r23 rejected wrong tree"),
    ("SEED-TUNED-ROUTING", "Tuned 包/active routing", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "candidate package active_routing_changed=false; owner_acceptance PENDING; router fallback only"),
    ("SEED-R-FLEET-01", "R-FLEET-01", "HALF_SET_HONEST", "OWNER_TRUE_GATE", "S open blocker; fleet-only staged; not in AES ledger"),
    ("SEED-R-FLEET-02", "R-FLEET-02", "HALF_SET_HONEST", "RESIDUAL_LEDGER", "M staged; not in AES ledger; PAVE integration pending"),
    ("SEED-R-FLEET-03", "R-FLEET-03", "HALF_SET_HONEST", "RESIDUAL_LEDGER", "M staged; vendor offline restore dependency"),
    ("SEED-R-FLEET-04", "R-FLEET-04", "HALF_SET_HONEST", "RESIDUAL_LEDGER", "M staged; same-model-family checker bounded"),
    ("SEED-R-FLEET-05", "R-FLEET-05", "HALF_SET_HONEST", "RESIDUAL_LEDGER", "M staged; controlled fault injection not organic failover"),
    ("SEED-R-FLEET-06", "R-FLEET-06", "HALF_SET_HONEST", "RESIDUAL_LEDGER", "M staged; OMP trial-only not L2 dispatch"),
]


def rows_for_seed(sid: str):
    keys = []
    if sid.startswith("SEED-R-P1-"):
        keys.append(sid.replace("SEED-", ""))
    if sid.startswith("SEED-R-FLEET-"):
        keys.append(sid.replace("SEED-", ""))
    if sid in ("SEED-R-02", "SEED-R-04", "SEED-R-09", "SEED-R-10", "SEED-R-14"):
        keys.append(sid.replace("SEED-", ""))
    if sid == "SEED-R1-A1" or sid.startswith("SEED-R1-A"):
        keys.append(sid.replace("SEED-", ""))
    found = {r["stable_id"] for r in rows if (r.get("legacy_ref") in keys or sid in r.get("seed_refs", []))}
    if sid == "SEED-OPA":
        found |= {r["stable_id"] for r in rows if "OPA/Cedar" in r.get("capability", "") or r.get("legacy_ref") == "FOUR-TRANSITION-OPA"}
    if sid == "SEED-CEDAR":
        found |= {r["stable_id"] for r in rows if "OPA/Cedar" in r.get("capability", "") or r.get("legacy_ref") == "FOUR-TRANSITION-CEDAR"}
    if sid == "SEED-AIKD-TP":
        found |= {r["stable_id"] for r in rows if "AIKD runtime" in r.get("capability", "") or r.get("legacy_ref") == "FOUR-TRANSITION-AIKD"}
    if sid == "SEED-HERMES-TP":
        found |= {r["stable_id"] for r in rows if r.get("legacy_ref") == "FOUR-TRANSITION-HERMES"}
    if sid == "SEED-OPA-CEDAR":
        found |= {r["stable_id"] for r in rows if "OPA/Cedar" in r.get("capability", "")}
    if sid == "SEED-TUNED-ROUTING":
        found |= {r["stable_id"] for r in rows if "TUNED-PACKAGE" in r.get("capability", "") or "MODEL-CHAIN" in r.get("capability", "")}
    if sid == "SEED-EDL":
        found |= {r["stable_id"] for r in rows if "EDL" in r.get("capability", "")}
    if sid == "SEED-MODEL-CHAIN":
        found |= {r["stable_id"] for r in rows if "MODEL-CHAIN" in r.get("capability", "")}
    if sid == "SEED-DOCTOR-LF-HASH":
        found |= {r["stable_id"] for r in rows if "LF" in r.get("capability", "")}
    if sid == "SEED-WAVE5":
        found |= {r["stable_id"] for r in rows if "Wave5" in r.get("capability", "")}
    return sorted(found)


seeds = []
for sid, desc, truth, disp, reason in seed_defs:
    ids = rows_for_seed(sid)
    if ids:
        primary = next((r for r in rows if r["stable_id"] == ids[0]), rows[0])
        truth = primary.get("truth_axis", truth)
        disp = primary.get("disposition_axis", disp)
        reason = primary.get("classification_reason", reason)[:300]
    seeds.append({
        "schema_version": "1.0", "seed_id": sid, "description": desc,
        "captured": bool(ids), "census_row_ids": ids,
        "truth_axis": truth, "disposition_axis": disp, "status_summary": reason,
        "classifier": CLASSIFIER,
        "claim_ceiling": "TEST_ENV_ONLY",
    })
(C / "SEEDS.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False, sort_keys=True) + "\n" for s in seeds),
                               encoding="utf-8", newline="\n")
with (C / "SEEDS.tsv").open("w", encoding="utf-8", newline="\n") as fh:
    scol = ["seed_id", "description", "captured", "census_row_ids", "truth_axis", "disposition_axis", "status_summary"]
    fh.write("\t".join(scol) + "\n")
    for s in seeds:
        fh.write("\t".join(str(s.get(k, "")).replace("\t", " ").replace("\n", " ") for k in scol) + "\n")

# coverage summary
def dist(key):
    d = {}
    for c in rows:
        d[c.get(key, "")] = d.get(c.get(key, ""), 0) + 1
    return dict(sorted(d.items()))

addendum_n = len((ROOT / "universe/UNIVERSE-ADDENDUM.jsonl").read_text(encoding="utf-8").splitlines()) if (ROOT / "universe/UNIVERSE-ADDENDUM.jsonl").is_file() else 0
full_rerun_receipt = load(ROOT / "receipts/pytest-aes-full.json") if (ROOT / "receipts/pytest-aes-full.json").is_file() else {}
full_rerun_stdout = (ROOT / "receipts/pytest-aes-full.stdout.txt").read_text(encoding="utf-8", errors="replace") if (ROOT / "receipts/pytest-aes-full.stdout.txt").is_file() else ""
ckrs_collect = probes.get("collect", {}).get("ckrs", {})
pa_collect = probes.get("collect", {}).get("pa", {})

coverage = {
    "schema_version": "1.0",
    "kind": "AES_HALF_CENSUS_COVERAGE",
    "subject_digest": SUBJECT,
    "subject_file_count": 1118,
    "universe_rows": len(universe),
    "universe_addendum_rows": addendum_n,
    "census_rows": len(rows),
    "denominator_exact_compare": (len(universe) + addendum_n == len(rows)),
    "denominator_note": "frozen universe 202 rows + post-freeze addendum 9 rows (UNIVERSE-ADDENDUM.jsonl, recorded per lane findings) == 211 census rows",
    "census_sha256": census_sha,
    "census_sha256_basis": "CENSUS.jsonl",
    "census_tsv_sha256": census_tsv_sha,
    "universe_sha256": den["universe_sha256"],
    "rows_by_surface": dist("surface"),
    "truth_axis_distribution": dist("truth_axis"),
    "disposition_axis_distribution": dist("disposition_axis"),
    "verification_level_distribution": dist("verification_level"),
    "existence_flow_distribution": dist("existence_flow"),
    "evidence_freshness_distribution": dist("evidence_freshness"),
    "evidence_binding_distribution": dist("evidence_binding"),
    "claim_drift_non_no_drift": sum(1 for r in rows if not str(r.get("claim_drift", "")).startswith("NO_DRIFT")),
    "claim_drift_tsv_rows": len(drift),
    "seeds_declared": len(seeds),
    "seeds_captured": sum(1 for s in seeds if s["captured"]),
    "seeds_missing": [s["seed_id"] for s in seeds if not s["captured"]],
    "seed_ids_expanded": len(seeds),
    "seed_refs_unique_in_frozen_universe": den.get("seed_ref_count"),
    "seed_denominator_note": "frozen universe recorded 35 unique seed_ref strings; SEEDS expansion lists 39 seed_ids including 4 transition points individually and 6 R1 advisories individually; exact mapping in SEEDS.tsv",
    "not_checked_rows": len(not_checked),
    "reconciliation_rows": len(recon),
    "reconciliation_exact": sum(1 for r in recon if r["exact_match"]),
    "reconciliation_mismatch": sum(1 for r in recon if not r["exact_match"]),
    "tests": {
        "aes_collected": ps["collect"]["aes"],
        "sealed_passed": ps["sealed_pytest"]["passed"],
        "sealed_failed": ps["sealed_pytest"]["failed"],
        "sealed_skipped": ps["sealed_pytest"]["skipped"],
        "sealed_total": ps["sealed_pytest"]["total"],
        "collect_equals_sealed_total": ps["collect_reconcile"]["aes_collected_equals_sealed_total"],
        "ckrs_collected": ckrs_collect.get("collected"),
        "ckrs_collect_errors": ckrs_collect.get("errors"),
        "ckrs_collect_exit": ckrs_collect.get("exit"),
        "pa_collected": pa_collect.get("collected"),
        "pa_collect_errors": pa_collect.get("errors"),
        "pa_collect_exit": pa_collect.get("exit"),
        "targeted_rerun_passed": 42 if (ROOT / "receipts/pytest-targeted8.json").is_file() else None,
        "targeted_receipt": "receipts/pytest-targeted8.json" if (ROOT / "receipts/pytest-targeted8.json").is_file() else None,
        "full_rerun": {
            "status": "NOT_COMPLETED_TIMEOUT_600S_SUBJECT_UNCHANGED",
            "exit_code": full_rerun_receipt.get("exit_code"),
            "timed_out": full_rerun_receipt.get("timed_out"),
            "subject_unchanged": full_rerun_receipt.get("subject_unchanged"),
            "observed_failures_printed": full_rerun_stdout.count("F"),
            "receipt": "receipts/pytest-aes-full.json",
        },
    },
    "spotcheck": (
        load(ROOT / "classification/SPOTCHECK.json") if (ROOT / "classification/SPOTCHECK.json").is_file()
        else {
            "status": "PENDING_INDEPENDENT_CLASSIFIER_SUBAGENT",
            "spotcheck_rate": None,
            "spotcheck_rows": None,
            "disagreement_rate": None,
            "independence": "SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY",
        }
    ),
    "claim_ceiling": {
        "subject": "v1.1.2-p2-20261229 sealed b21af0e / subject 34feeb09",
        "universe_rows": len(universe),
        "census_rows": len(rows),
        "spotcheck_rows": (load(ROOT / "classification/SPOTCHECK.json").get("spotcheck_rows")
                           if (ROOT / "classification/SPOTCHECK.json").is_file() else None),
        "ceiling": "TEST_ENV_ONLY; host_authenticity_verified=false; formal_qualification=false; production_release=false; public_release=false",
    },
    "superseded_pointer": None,
    "ledger_entry_status": "NOT_ENTERED_RESEARCH_ONLY",
    "tsv_jsonl_note": "CENSUS.jsonl is canonical structured form (list fields as arrays); CENSUS.tsv is flattened text (list fields joined with ';'). Both row counts exact.",
}
(C / "COVERAGE.json").write_text(json.dumps(coverage, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                 encoding="utf-8", newline="\n")
entry = {
    "schema_version": "1.0",
    "kind": "AES_HALF_CENSUS_ENTRY_INPUT",
    "subject_digest": SUBJECT,
    "census_sha256": census_sha,
    "census_tsv_sha256": census_tsv_sha,
    "census_row_count": len(rows),
    "universe_row_count": len(universe),
    "universe_addendum_row_count": addendum_n,
    "denominator_exact_compare": (len(universe) + addendum_n == len(rows)),
    "superseded_pointer": None,
    "ledger_pointer": None,
    "entry_status": "READY_FOR_B_ACCEPTANCE_WORK_ORDER_NOT_YET_ENTERED",
    "entry_rule": "After B acceptance work order enters this table, append a superseded pointer to the ledger and exact-compare row count; do not mutate this file in research-only mode.",
    "consumers": ["B-acceptance-work-order", "MAKER-expansion-work-order"],
    "claim_ceiling": "TEST_ENV_ONLY",
}
(ROOT / "ENTRY-INPUT.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                       encoding="utf-8", newline="\n")

print(json.dumps({
    "census_rows": len(rows), "census_sha256": census_sha,
    "truth_axis": coverage["truth_axis_distribution"],
    "disposition_axis": coverage["disposition_axis_distribution"],
    "verification": coverage["verification_level_distribution"],
    "seeds_captured": coverage["seeds_captured"], "seeds_declared": coverage["seeds_declared"],
    "seeds_missing": coverage["seeds_missing"],
    "claim_drift_rows": len(drift), "not_checked": len(not_checked),
    "recon_mismatch": coverage["reconciliation_mismatch"],
}, ensure_ascii=False, indent=2))
