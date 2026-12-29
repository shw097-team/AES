"""WP-PEV3-02 / V3-03 anti-ritual Gate R/A/I/V positive and negative tests."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from aes.r23 import four_gates as fg
from aes.r23 import signing
from aes.r23 import trust_anchors

BINDINGS_PATH = Path(__file__).resolve().parents[1] / "AMBP" / "governance" / "GATE-POLICY-BINDINGS.json"


def _binding(gate: str):
    b = fg.load_gate_bindings(BINDINGS_PATH)["gates"][gate]
    assert b["generic_auto"] is False
    return b


_VERIFY_KEYS = [signing.generate_keypair_pem() for _ in range(4)]


@pytest.fixture(autouse=True)
def _verifier_anchor(tmp_path, monkeypatch):
    d = tmp_path / "anchors"
    d.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    trust_anchors.write_pinned_json("verifier-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_VERIFIER_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": [{"key_id": f"vk{i}",
                  "principal": ("independent-reviewer-1" if i < 2 else
                                ("r1" if i == 2 else "r2")),
                  "public_key_pem": pub}
                 for i, (_priv, pub) in enumerate(_VERIFY_KEYS)],
    })
    return d


def _verify_public_keys():
    return [pub for _priv, pub in _VERIFY_KEYS]


def _sign_verifier(gate: str, doc: dict, priv: str, key_id: str, principal: str) -> dict:
    payload = fg.verifier_signature_payload(gate, doc)
    payload["principal"] = principal
    payload["key_id"] = key_id
    return signing.sign_object(payload, private_key_pem=priv, key_id=key_id)


def _valid_r():
    raw = {"S1": "source text: AES 私人自用 only, no external release"}
    q1 = "AES 私人自用"
    q2 = "no external release"
    doc = {
        "outcome_contract": {
            "decision_question": "Is AES private-only?", "scope": "AES repo",
            "time_window": "2026-12", "authority": "owner:p1",
            "exclusions": ["external"], "budget": {"tokens": 1000},
            "output_format": "json",
        },
        "source_ledger": [{
            "source_id": "S1", "acquisition": "U1 GET",
            "locator": "https://example.invalid/src", "retrieved_at": "2026-12-28T00:00:00Z",
            "raw_sha256": fg.sha256_text(raw["S1"]), "bytes": len(raw["S1"]), "status": "OK",
        }],
        "claim_ledger": [
            {"claim_id": "C1", "source_id": "S1", "status": "VERIFIED", "locator": "L1",
             "quote": q1, "quote_sha256": fg.sha256_text(q1), "semantic_alignment": "ALIGNED"},
            {"claim_id": "C2", "source_id": "S1", "status": "VERIFIED", "locator": "L2",
             "quote": q2, "quote_sha256": fg.sha256_text(q2), "semantic_alignment": "ALIGNED",
             "decision_flip": True},
        ],
        "counterquery": [{
            "claim_id": "C2", "query": "AES external release permission counter evidence",
            "candidates": [{"id": "cand-1", "title": "release policy"}],
            "reviewed": True, "rejected_reasons": ["does not override owner-only scope"],
            "status": "RESISTED",
        }],
        "denominator": {
            "items": [
                {"id": "Q1", "disposition": "ASSESSED", "in_claim_ledger": True},
                {"id": "Q2", "disposition": "UNASSESSED"},
            ],
            "total": 2, "unassessed": ["Q2"],
            "hidden_items_dropped": False, "coverage_recomputed_from_raw": True,
        },
        "report_audit": {"ok": True, "checked_claim_ids": ["C1", "C2"],
                         "unreviewed_items_disappeared": False},
    }
    return doc, raw


def test_gate_r_positive():
    doc, raw = _valid_r()
    res = fg.gate_r_research(doc, raw_sources=raw, binding=_binding("R"))
    assert res["ok"] is True, res["errors"]
    assert res["verdict"] == "PASS_TEST_ENV_ONLY"
    assert res["policy_class"] == "GATE_R_RESEARCH_ADMISSION"


def test_gate_r_negatives():
    def errs(mutate, **kw):
        doc, raw = _valid_r()
        mutate(doc, raw)
        r = fg.gate_r_research(doc, raw_sources=raw, binding=_binding("R"))
        assert r["ok"] is False
        return r["errors"]
    # Missing scope -> NEEDS_SCOPE
    assert "R_NEEDS_SCOPE" in errs(lambda d, r: d["outcome_contract"].update(scope=""))
    # Quote hash wrong / not found in raw -> fail
    e = errs(lambda d, r: d["claim_ledger"][0].update(quote_sha256="0" * 64))
    assert "R_QUOTE_HASH_MISMATCH:C1" in e
    e = errs(lambda d, r: d["claim_ledger"][0].update(quote="fabricated quote"))
    assert any("R_QUOTE_NOT_FOUND_IN_RAW" in x for x in e)
    # Missing quote cannot be VERIFIED
    e = errs(lambda d, r: d["claim_ledger"][0].update(quote="", quote_sha256=""))
    assert any("R_CLAIM_UNVERIFIED_MISSING_LOCATOR_OR_QUOTE" in x for x in e)
    e = errs(lambda d, r: d["claim_ledger"][0].update(quote="", quote_sha256=""))
    assert any("R_MISSING_QUOTE_CANNOT_BE_VERIFIED" in x for x in e)
    # Claim from SKIPPED/unavailable source cannot be VERIFIED.
    def skip_source(d, r):
        d["source_ledger"][0]["status"] = "SKIPPED"
        d["source_ledger"][0]["unavailable_reason"] = "network unavailable"
        d["source_ledger"][0].pop("raw_sha256", None)
    e = errs(skip_source)
    assert any("R_CLAIM_USES_UNAVAILABLE_SOURCE:C1" in x for x in e)
    # Claim citing an undeclared source_id is rejected even if raw_sources has text.
    def undeclared_claim(d, r):
        r["X"] = r["S1"]
        d["claim_ledger"][0]["source_id"] = "X"
    e = errs(undeclared_claim)
    assert any("R_CLAIM_SOURCE_UNDECLARED:C1:X" in x for x in e)
    # Provenance-only is not semantic alignment
    e = errs(lambda d, r: d["claim_ledger"][0].update(semantic_alignment="PROVENANCE_ONLY"))
    assert "R_PROVENANCE_NOT_SEMANTIC_ALIGNMENT:C1" in e
    # Decision-flip claim requires real counterquery
    e = errs(lambda d, r: d.update(counterquery=[]))
    assert "R_COUNTERQUERY_MISSING:C2" in e
    e = errs(lambda d, r: d["counterquery"][0].update(query="aes"))
    assert "R_COUNTERQUERY_GENERIC:C2" in e
    e = errs(lambda d, r: d["counterquery"][0].update(candidates=[]))
    assert "R_COUNTERQUERY_ZERO_CANDIDATES:C2" in e
    e = errs(lambda d, r: d["counterquery"][0].update(reviewed=False))
    assert "R_COUNTERQUERY_NOT_REVIEWED:C2" in e
    # Denominator drops item / not recomputed
    e = errs(lambda d, r: d["denominator"].update(hidden_items_dropped=True))
    assert "R_DENOMINATOR_ITEM_DROPPED" in e
    e = errs(lambda d, r: d["denominator"].update(total=1))
    assert "R_DENOMINATOR_TOTAL_MISMATCH" in e
    e = errs(lambda d, r: d["denominator"].update(coverage_recomputed_from_raw=False))
    assert "R_DENOMINATOR_NOT_RECOMPUTED_FROM_RAW" in e
    # No result treated as absent / research pass != implementation pass
    e = errs(lambda d, r: d["claim_ledger"][0].update(no_search_result_treated_as_absent=True))
    assert any("R_NO_RESULT_TREATED_AS_ABSENT" in x for x in e)
    e = errs(lambda d, r: d.update(report_audit={"ok": False}))
    assert "R_REPORT_AUDIT_NOT_PASSED" in e


def _a_doc(authors=("main",)):
    bindings = fg.load_gate_bindings(BINDINGS_PATH)["gates"]
    gates = []
    for gid in ("R", "A", "I", "V"):
        b = bindings[gid]
        gates.append({
            "stage": gid, "policy_class": b["policy_class"], "rule_id": b["rule_id"],
            "default_verdict": b["default_verdict"], "obligations": b["obligations"],
            "negative_fixture": b["negative_fixture"],
        })
    atom_text = "必須完整不縮小範圍，且不得假完成。"
    reqs = []
    for i in (1, 2):
        reqs.append({
            "req_id": f"REQ-{i}", "active": True, "source_atoms": ["A1"],
            "projection": {"status": "PRESERVED", "text": atom_text},
            "wp_id": f"WP-{i}", "write_scope": [f"src/file{i}.py"], "owner": "aes-main",
            "oracle": f"OR-{i}", "ac_ids": [f"AC-{i}"], "evidence_schema": "evidence.json",
            "rollback": "tag:previous", "budget": {"tokens": 1000},
        })
    doc = {
        "intent_atoms": [{"atom_id": "A1", "text": atom_text, "active": True}],
        "requirements": reqs,
        "work_packages": {
            f"WP-{i}": {"owner": "aes-main", "write_scope": [f"src/file{i}.py"]}
            for i in (1, 2)
        },
        "acceptance": {
            f"AC-{i}": {
                "executable_steps": [{"step_id": "s1", "argv": ["pytest", "-q"]}],
                "expected_outcome": "green", "negative_control": {"kind": "fixture"},
                "executable": True,
            } for i in (1, 2)
        },
        "oracles": {f"OR-{i}": {"test_node": f"tests/test_x.py::test_{i}"} for i in (1, 2)},
        "dag": [{"from": "WP-1", "to": "WP-2"}],
        "hard_gates": gates,
        "verifier": {
            "principal": "independent-reviewer-1", "is_author": False,
            "fresh_read_only": True, "denominator_recomputed": True,
            "intent_projection_recomputed": True, "ac_executability_recomputed": True,
        },
    }
    fs = {
        "requirements": sorted(r["req_id"] for r in reqs),
        "work_packages": sorted(doc["work_packages"]),
        "acceptance": sorted(doc["acceptance"]),
        "oracles": sorted(doc["oracles"]),
    }
    doc["denominator"] = {
        "frozen": True, "requirements": fs["requirements"],
        "work_packages": fs["work_packages"], "acceptance": fs["acceptance"],
        "oracles": fs["oracles"], "hash": fg.canonical_digest(fs),
        "full_quantity_required": True, "scope_reduction_allowed": False,
        "partial_acceptance_allowed": False, "changed_without_receipt": False,
    }
    doc["subject_digest"] = "s" * 64
    doc["verifier"]["signatures"] = [
        _sign_verifier("A", doc, _VERIFY_KEYS[0][0], "vk0", "independent-reviewer-1")
    ]
    return doc


def test_gate_a_positive():
    doc = _a_doc()
    res = fg.gate_a_ambp(doc, authors=["main"], binding=_binding("A"))
    assert res["ok"] is True, res["errors"]
    assert res["policy_class"] == "GATE_A_AMBP_ADMISSION"


def test_gate_a_negatives():
    def errs(mutate):
        d = _a_doc()
        mutate(d)
        r = fg.gate_a_ambp(d, authors=["main"], binding=_binding("A"))
        assert r["ok"] is False
        return r["errors"]
    # Paraphrased PRESERVED projection
    e = errs(lambda d: d["requirements"][0]["projection"].update(text="summary paraphrase"))
    assert "A_PRESERVED_PROJECTION_NOT_VERBATIM:REQ-1" in e
    # AI-derived upgraded to OWNER_EXPLICIT
    e = errs(lambda d: d["requirements"][0].update(
        projection={"status": "DERIVED", "text": "ai summary"}, owner_explicit=True))
    assert "A_AI_DERIVED_UPGRADED_TO_OWNER_EXPLICIT:REQ-1" in e
    # Source hash only without per-atom mapping -> orphan
    e = errs(lambda d: d["requirements"][0].update(source_atoms=[]))
    assert "A_ORPHAN_REQUIREMENT_NO_SOURCE_ATOM:REQ-1" in e
    # Shared generic policy binding / AUTO
    e = errs(lambda d: d["hard_gates"][1].update(
        policy_class=d["hard_gates"][0]["policy_class"], default_verdict="AUTO"))
    assert "A_HARD_GATE_GENERIC_AUTO_FORBIDDEN" in e
    assert any("A_HARD_GATE_SHARED_POLICY_CLASS" in x for x in e)
    # AC not executable / missing negative control
    e = errs(lambda d: d["acceptance"]["AC-1"].update(executable_steps=[]))
    assert "A_AC_NOT_EXECUTABLE:AC-1" in e
    e = errs(lambda d: d["acceptance"]["AC-1"].update(negative_control=""))
    assert "A_AC_FIELD_MISSING:AC-1:negative_control" in e
    # Delete an AC from denominator or optionalize required scope
    e = errs(lambda d: d["denominator"]["acceptance"].pop())
    assert "A_DENOMINATOR_AC_SET_MISMATCH" in e
    e = errs(lambda d: d["requirements"][0].update(optional=True))
    assert "A_REQUIRED_ITEM_BECAME_OPTIONAL:REQ-1" in e
    # Self-evaluation by authorm/Main and frozen flags false
    e = errs(lambda d: d["verifier"].update(principal="main", is_author=True))
    assert "A_SELF_EVALUATION_FORBIDDEN" in e
    e = errs(lambda d: d["denominator"].update(frozen=False, scope_reduction_allowed=True))
    assert "A_DENOMINATOR_NOT_FROZEN" in e and "A_SCOPE_REDUCTION_ALLOWED" in e
    # DAG cycle
    e = errs(lambda d: d["dag"].append({"from": "WP-2", "to": "WP-1"}))
    assert "A_DAG_CYCLE" in e
    # Active atom unmapped
    e = errs(lambda d: d["intent_atoms"].append({"atom_id": "A2", "text": "more", "active": True}))
    assert "A_ACTIVE_INTENT_ATOM_UNMAPPED:A2" in e
    # Orphan acceptance
    def _add_orphan_ac(d):
        d["acceptance"]["AC-9"] = {
            "executable_steps": [{"x": 1}], "expected_outcome": "x",
            "negative_control": "y", "executable": True}
    e = errs(_add_orphan_ac)
    assert "A_ORPHAN_ACCEPTANCE:AC-9" in e


def _i_doc():
    muts = [{"control": c, "bad_red": True, "good_green": True}
            for c in fg.REQUIRED_NEGATIVE_MUTANTS]
    doc = {
        "baseline_tree_digest": "b" * 64, "subject_digest": "s" * 64,
        "facts_source": "state_probe", "facts_caller_self_reported": False,
        "change_mapping": [{"req_id": "REQ-1", "wp_id": "WP-1"}],
        "write_scope": ["src/a.py"], "lkg": "tag:v0",
        "rollback": {"tested": True, "readback_receipt": "evidence/rb.json"},
        "effects": [{"effect_id": "E1", "wrapper": "begin_effect",
                     "receipt_digest": "a" * 64, "policy_verdict": "AUTO"}],
        "requirements": [{
            "req_id": "REQ-1", "entrypoint": "cli:main",
            "call_chain": ["cli:main", "module:run"], "trigger": "aes run",
            "producer": "cli", "consumer": "module", "producer_digest": "1" * 64,
            "consumer_digest": "1" * 64,
            "invocation": {"argv": ["aes", "run"], "exit_code": 0, "observed_digest": "2" * 64},
            "observable_behavior": "writes output file",
        }],
        "negative_mutants": muts,
        "installed": {"source_digest": "x" * 64, "installed_digest": "x" * 64,
                      "smoke_exit_code": 0, "installed_entry": "/installed/aes",
                      "version": "1.1.3", "plugin_pin": "p", "deps_pin": "d"},
        "grade": "S",
        "review": {"principal": "independent-reviewer-1", "independent": True,
                   "fresh_read_only": True},
    }
    doc["review"]["signatures"] = [
        _sign_verifier("I", doc, _VERIFY_KEYS[2][0], "vk2", "r1"),
        _sign_verifier("I", doc, _VERIFY_KEYS[3][0], "vk3", "r2"),
    ]
    return doc


def test_gate_i_positive():
    r = fg.gate_i_implementation(_i_doc(), authors=["main"], binding=_binding("I"))
    assert r["ok"] is True, r["errors"]
    assert r["policy_class"] == "GATE_I_IMPLEMENTATION_ADMISSION"


def test_gate_i_negatives():
    def errs(mutate):
        d = _i_doc()
        mutate(d)
        r = fg.gate_i_implementation(d, authors=["main"], binding=_binding("I"))
        assert r["ok"] is False
        return r["errors"]
    e = errs(lambda d: d["effects"][0].update(wrapper="direct"))
    assert "I_EFFECT_DIRECT_BYPASS:E1" in e
    e = errs(lambda d: d["requirements"][0].update(trigger=""))
    assert "I_REQ_NO_TRIGGER:REQ-1" in e
    e = errs(lambda d: d["requirements"][0].update(only_file_exists=True, mock_only=True))
    assert "I_REQ_EXISTENCE_OR_MOCK_ONLY:REQ-1" in e
    e = errs(lambda d: d["requirements"][0]["invocation"].update(exit_code=1))
    assert "I_REQ_NOT_INVOKED:REQ-1" in e
    e = errs(lambda d: d["negative_mutants"].pop())
    assert any("I_NEGATIVE_MUTANT_MISSING" in x for x in e)
    e = errs(lambda d: d["negative_mutants"][0].update(bad_red=False))
    assert "I_NEGATIVE_MUTANT_NOT_RED_GREEN:missing_receipt" in e
    e = errs(lambda d: d["installed"].update(installed_digest="y" * 64))
    assert "I_INSTALLED_SOURCE_DIGEST_MISMATCH" in e
    e = errs(lambda d: d["review"].update(principal="main", independent=False))
    assert "I_REVIEW_NOT_INDEPENDENT" in e and "I_REVIEW_BY_AUTHOR_OR_MAIN" in e
    e = errs(lambda d: d["review"]["signatures"].pop())
    assert "I_S_REQUIRES_TWO_INDEPENDENT_SIGNATURES" in e
    e = errs(lambda d: d["rollback"].update(tested=False))
    assert "I_ROLLBACK_NOT_TESTED" in e
    e = errs(lambda d: d.update(facts_caller_self_reported=True))
    assert "I_CALLER_SELF_REPORTED_FACTS_FORBIDDEN" in e
    e = errs(lambda d: d.update(test_or_oracle_or_policy_changed=True, grade="M"))
    assert any("I_PROTECTED_ORACLE_TEST_POLICY_CHANGE_NOT_S" in x for x in e)


def _v_doc():
    results = [
        {"id": "R1", "outcome": "PASS", "raw_ref": "r1.log", "raw_sha256": "1" * 64,
         "recomputed_by_verifier": True},
        {"id": "R2", "outcome": "PASS", "raw_ref": "r2.log", "raw_sha256": "2" * 64,
         "recomputed_by_verifier": True},
        {"id": "R3", "outcome": "PASS", "raw_ref": "r3.log", "raw_sha256": "3" * 64,
         "recomputed_by_verifier": True},
        {"id": "R4", "outcome": "NA"},
    ]
    doc = {
        "results": results, "required_ids": ["R1", "R2", "R3", "R4"],
        "denominator": {"required": 4, "passed": 3, "failed": 0,
                        "skipped_unapproved": 0, "could_not_verify": 0,
                        "not_applicable": 1},
        "core_ids": ["R1", "R2", "R3"], "cv_ids": [],
        "verifier": {"principal": "independent-reviewer-1", "is_author": False,
                     "is_main": False, "recomputed_from_raw": True, "signed": True,
                     "key_id": "vk2", "nonce": "n1", "fresh_read_only": True,
                     },
        "grade": "S", "subject_digest": "s" * 64,
        "verified_subject_digest": "s" * 64, "used_old_verdict": False,
        "re_review": {"scope": "FULL", "full_suite_executed": True,
                      "closure_computed_by": "protected_verifier",
                      "fixed_sentinel": ["sentinel-1"], "dynamic_caller_unknown": False,
                      "shared_oracle_or_policy_or_trust": False, "too_wide": False},
        "terminal_acceptance": True, "review_attempts": 2, "delivery_rounds": 1,
        "renamed_ledger_reset": False, "review_attempts_reset_delivery_round": False,
        "technical_pass": True, "owner_acceptance": "PENDING",
        "private_deliverable_accepted": False, "accepted_equals_not_errors": False,
        "residual_preflight": {"ok": True, "expired": [], "forbidden_items": [],
                               "open_blockers": []},
        "public_release": False,
    }
    doc["verifier"]["signatures"] = [
        _sign_verifier("V", doc, _VERIFY_KEYS[2][0], "vk2", "r1"),
        _sign_verifier("V", doc, _VERIFY_KEYS[3][0], "vk3", "r2"),
    ]
    return doc


def test_gate_v_positive_pending_owner_is_not_accepted():
    r = fg.gate_v_acceptance(_v_doc(), authors=["main"], binding=_binding("V"))
    assert r["ok"] is True, r["errors"]
    assert r["ready_for_owner_acceptance"] is True
    assert r["private_deliverable_accepted_derived"] is False
    assert r["owner_acceptance"] == "PENDING"
    assert r["pass_numerator"] == 3 and r["pass_denominator_required"] == 4


def test_gate_v_negatives():
    def errs(mutate):
        d = _v_doc()
        mutate(d)
        r = fg.gate_v_acceptance(d, authors=["main"], binding=_binding("V"))
        assert r["ok"] is False
        return r["errors"]
    # CV cannot be in pass numerator
    def cv_in_pass(d):
        d["results"][0].update(could_not_verify=True)
    e = errs(cv_in_pass)
    assert "V_CV_IN_PASS_NUMERATOR:R1" in e
    # Core CV -> HOLD
    def core_cv(d):
        d["results"][0] = {"id": "R1", "outcome": "CV"}
        d["denominator"].update(passed=2, could_not_verify=1, required=4)
    e = errs(core_cv)
    assert "V_CORE_CANNOT_VERIFY_HOLD" in e or "V_CORE_COULD_NOT_VERIFY_HOLD" in e
    # Any required FAIL blocks technical_pass / ready_for_owner_acceptance.
    def required_fail(d):
        d["results"][0]["outcome"] = "FAIL"
        d["denominator"].update(passed=2, failed=1)
    e = errs(required_fail)
    assert "V_REQUIRED_FAILURES_PRESENT" in e
    assert "V_TECHNICAL_PASS_CONTRADICTS_FAILED_RESULTS" in e
    # CV flag directly in denominator
    e = errs(lambda d: d["denominator"].update(could_not_verify_in_pass_numerator=True))
    assert "V_CV_IN_PASS_NUMERATOR" in e
    # Denominator shrunk / removed items / count mismatch
    e = errs(lambda d: d["denominator"].update(denominator_shrunk=True))
    assert "V_DENOMINATOR_SHRUNK" in e
    e = errs(lambda d: d["results"].pop())
    assert any("V_DENOMINATOR_COUNT_MISMATCH" in x or "V_DENOMINATOR_ITEM_SET_MISMATCH" in x for x in e)
    # accepted = not errors / self accept without owner
    def self_accept(d):
        d["private_deliverable_accepted"] = True
        d["accepted_equals_not_errors"] = True
    e = errs(self_accept)
    assert "V_PRIVATE_ACCEPTED_WITHOUT_TECHNICAL_PASS_AND_OWNER_ACCEPT" in e
    assert "V_ACCEPTED_EQUALS_NOT_ERRORS_FORBIDDEN" in e
    # Owner ACCEPTED string without a signed receipt / pinned key is rejected.
    def unsigned_owner(d):
        d["owner_acceptance"] = "ACCEPTED"
        d["private_deliverable_accepted"] = True
    e = errs(unsigned_owner)
    assert "V_OWNER_ACCEPTANCE_UNVERIFIED" in e
    # Omitting subject binding entirely cannot pass.
    def missing_subject(d):
        d["subject_digest"] = None
        d["verified_subject_digest"] = None
    e = errs(missing_subject)
    assert "V_SUBJECT_DIGEST_REQUIRED" in e
    # S without independent dual signoff / verifier is Main
    e = errs(lambda d: d["verifier"].update(principal="main", is_author=True))
    assert "V_MAKER_CHECKER_NOT_SEPARATED" in e
    e = errs(lambda d: d["verifier"]["signatures"].pop())
    assert "V_S_REQUIRES_DOUBLE_INDEPENDENT_SIGNOFF" in e
    # Old subject verdict
    e = errs(lambda d: d.update(verified_subject_digest="t" * 64))
    assert "V_SUBJECT_DIGEST_MISMATCH_OR_OLD_VERDICT" in e
    e = errs(lambda d: d.update(used_old_verdict=True))
    assert "V_OLD_VERDICT_REUSED" in e
    # Pass without raw log / not recomputed
    e = errs(lambda d: d["results"][0].update(raw_ref=""))
    assert "V_PASS_WITHOUT_RAW_LOG:R1" in e
    e = errs(lambda d: d["results"][0].update(recomputed_by_verifier=False))
    assert "V_PASS_NOT_RECOMPUTED_FROM_RAW:R1" in e
    # Terminal must be FULL suite; dynamic caller cannot stay AFFECTED
    e = errs(lambda d: d["re_review"].update(scope="AFFECTED", full_suite_executed=False))
    assert "V_TERMINAL_ACCEPTANCE_MUST_RUN_FULL_SUITE" in e
    e = errs(lambda d: d["re_review"].update(
        scope="AFFECTED", terminal_acceptance=False, dynamic_caller_unknown=True))
    assert "V_DYNAMIC_OR_SHARED_IMPACT_MUST_BE_FULL" in e
    # Residual expired/forbidden/open blocker
    e = errs(lambda d: d["residual_preflight"].update(ok=False, expired=["R-OLD"]))
    assert "V_RESIDUAL_PREFLIGHT_NOT_OK" in e and "V_RESIDUAL_EXPIRED" in e
    # Loop accounting renamed reset
    e = errs(lambda d: d.update(renamed_ledger_reset=True))
    assert "V_LOOP_ACCOUNTING_RENAMED_RESET" in e
    # Private gate cannot set public release
    e = errs(lambda d: d.update(public_release=True))
    assert "V_PRIVATE_GATE_CANNOT_SET_PUBLIC_RELEASE" in e


def test_gate_policy_bindings_dedicated_and_no_generic_auto():
    doc = json.loads(BINDINGS_PATH.read_text(encoding="utf-8"))
    ok = fg.verify_gate_policy_bindings(doc)
    assert ok["ok"] is True, ok["errors"]
    bad = copy.deepcopy(doc)
    bad["gates"]["A"]["policy_class"] = bad["gates"]["R"]["policy_class"]
    assert any("BINDING_POLICY_CLASS_SHARED" in e for e in fg.verify_gate_policy_bindings(bad)["errors"])
    bad2 = copy.deepcopy(doc)
    bad2["gates"]["V"]["generic_auto"] = True
    assert "GENERIC_AUTO_FORBIDDEN:V" in fg.verify_gate_policy_bindings(bad2)["errors"]
    bad3 = copy.deepcopy(doc)
    bad3["gates"]["I"]["default_verdict"] = "AUTO"
    assert "BINDING_DEFAULT_NOT_FAIL_CLOSED:I" in fg.verify_gate_policy_bindings(bad3)["errors"]


def test_aiv_verifier_flags_without_pinned_signatures_fail_closed():
    """F-04: claimed independent verification must verify against pinned keys
    and the signed payload must bind subject + classification digest."""
    # Gate A: flags alone / unpinned key / post-sign flag edit all rejected.
    a = _a_doc()
    a["verifier"].pop("signatures", None)
    r = fg.gate_a_ambp(a, authors=["main"], binding=_binding("A"))
    assert r["ok"] is False and "A_VERIFIER_SIGNATURE_MISSING" in r["errors"]
    a = _a_doc()
    fpriv, _fpub = signing.generate_keypair_pem()
    a["verifier"]["signatures"] = [
        _sign_verifier("A", a, fpriv, "unpinned-a", "independent-reviewer-1")]
    r = fg.gate_a_ambp(a, authors=["main"], binding=_binding("A"))
    assert r["ok"] is False
    assert any("A_VERIFIER_SIGNATURE_UNVERIFIED" in e for e in r["errors"])
    # Gate I: metadata-only signatures are not cryptographic signatures.
    i = _i_doc()
    i["review"]["signatures"] = [{"principal": "r1", "key_id": "k1"},
                                 {"principal": "r2", "key_id": "k2"}]
    r = fg.gate_i_implementation(i, authors=["main"], binding=_binding("I"))
    assert r["ok"] is False
    assert any("I_VERIFIER_SIGNATURE_" in e for e in r["errors"])
    assert "I_S_REQUIRES_TWO_INDEPENDENT_SIGNATURES" in r["errors"]
    # Gate V: unpinned signer cannot satisfy double independent signoff.
    v = _v_doc()
    p1, _q1 = signing.generate_keypair_pem()
    p2, _q2 = signing.generate_keypair_pem()
    v["verifier"]["signatures"] = [
        _sign_verifier("V", v, p1, "unpinned-v1", "r1"),
        _sign_verifier("V", v, p2, "unpinned-v2", "r2"),
    ]
    r = fg.gate_v_acceptance(v, authors=["main"], binding=_binding("V"))
    assert r["ok"] is False
    assert any("V_VERIFIER_SIGNATURE_UNVERIFIED" in e for e in r["errors"])
    assert "V_S_REQUIRES_DOUBLE_INDEPENDENT_SIGNOFF" in r["errors"]
    # Post-sign mutation of subject digest breaks payload binding.
    v2 = _v_doc()
    v2["subject_digest"] = "t" * 64
    v2["verified_subject_digest"] = "t" * 64
    r = fg.gate_v_acceptance(v2, authors=["main"], binding=_binding("V"))
    assert r["ok"] is False
    assert any("V_VERIFIER_SIGNATURE_PAYLOAD_MISMATCH" in e
               or "V_VERIFIER_SIGNATURE_UNVERIFIED" in e for e in r["errors"])


def test_gate_v_rejects_duplicate_and_empty_result_or_required_ids():
    """F-03: duplicate PASS rows cannot hide an unexecuted required item."""
    d = _v_doc()
    # Nine unique PASS rows + a duplicate PASS row matched by a duplicated
    # required id must be rejected, never reconciled to PASS.
    d["results"] = [dict(r) for r in d["results"]]
    d["results"].append(dict(d["results"][0]))  # duplicate R1 PASS
    d["required_ids"] = list(d["required_ids"]) + ["R1"]
    d["denominator"] = {"required": 5, "passed": 4, "failed": 0,
                        "skipped_unapproved": 0, "could_not_verify": 0,
                        "not_applicable": 1}
    r = fg.gate_v_acceptance(d, authors=["main"], binding=_binding("V"))
    assert r["ok"] is False
    assert any("V_DUPLICATE_RESULT_ID" in e for e in r["errors"])
    assert any("V_REQUIRED_IDS_DUPLICATE_OR_EMPTY" in e for e in r["errors"])
    # Empty result id is a hard row error.
    d2 = _v_doc()
    d2["results"] = [dict(r) for r in d2["results"]]
    d2["results"][0]["id"] = " "
    r2 = fg.gate_v_acceptance(d2, authors=["main"], binding=_binding("V"))
    assert r2["ok"] is False and "V_RESULT_ROW_INVALID" in r2["errors"]
    # Duplicate required id alone is rejected.
    d3 = _v_doc()
    d3["required_ids"] = ["R1", "R1", "R2", "R3", "R4"]
    r3 = fg.gate_v_acceptance(d3, authors=["main"], binding=_binding("V"))
    assert r3["ok"] is False
    assert "V_REQUIRED_IDS_DUPLICATE_OR_EMPTY" in r3["errors"]
