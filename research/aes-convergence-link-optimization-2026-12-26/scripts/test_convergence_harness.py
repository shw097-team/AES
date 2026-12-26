#!/usr/bin/env python3
"""Unit, negative, and historical-shape tests for convergence_harness.py."""

from __future__ import annotations

import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convergence_harness as h  # noqa: E402


FILES = {
    "README.md": b"# AES\n",
    "src/a.py": b"print('a')\n",
    "src/b.py": b"print('b')\n",
    "tests/test_a.py": b"assert 1\n",
    "tests/test_b.py": b"assert 2\n",
    "AMBP/r20/full_scope/oracle-lock.json": b"{}\n",
    "plugin-dist/aes/plugin.json": b"{}\n",
}
TESTS = {
    "tests/test_a.py": ["src/a.py", "tests/test_a.py"],
    "tests/test_b.py": ["src/b.py", "tests/test_b.py"],
}


def _passing_receipt(key: str, check_id: str) -> h.Receipt:
    return h.Receipt(check_id=check_id, cache_key=key, status="PASS")


class GateRoutingTests(unittest.TestCase):
    def test_doc_only_is_light_but_still_requires_fresh_fsar(self):
        p = h.plan_gate(FILES, ["README.md"], TESTS)
        self.assertEqual(p["tier"], "LIGHT")
        self.assertIn("docs.links_and_claims", p["selected"])
        self.assertIn("fsar.independent", p["selected"])
        self.assertTrue(p["fresh_independent_required"])

    def test_code_change_selects_only_affected_test_and_keeps_fsar_fresh(self):
        p = h.plan_gate(FILES, ["src/a.py"], TESTS)
        self.assertEqual(p["tier"], "AFFECTED")
        self.assertIn("test::tests/test_a.py", p["selected"])
        self.assertNotIn("test::tests/test_b.py", p["selected"])
        self.assertIn("fsar.independent", p["selected"])
        self.assertTrue(p["fresh_independent_required"])

    def test_unmapped_code_escalates_full(self):
        files = dict(FILES, **{"src/unmapped.py": b"x=1\n"})
        p = h.plan_gate(files, ["src/unmapped.py"], TESTS)
        self.assertEqual(p["tier"], "FULL_SAFE")
        self.assertIn("UNMAPPED_CODE_INPUT_ESCALATES_FULL", p["reasons"])
        self.assertIn("test::tests/test_a.py", p["selected"])
        self.assertIn("test::tests/test_b.py", p["selected"])

    def test_critical_contract_escalates_full_even_if_called_doc(self):
        p = h.plan_gate(
            FILES,
            ["AMBP/r20/full_scope/oracle-lock.json"],
            TESTS,
            explicit_classes={"AMBP/r20/full_scope/oracle-lock.json": "DOC_PROSE"},
        )
        self.assertEqual(p["tier"], "FULL_SAFE")
        self.assertIn("CRITICAL_OR_FULL_SCOPE_REQUESTED", p["reasons"])

    def test_release_adds_release_gate(self):
        p = h.plan_gate(
            FILES,
            ["plugin-dist/aes/plugin.json"],
            TESTS,
            explicit_classes={"plugin-dist/aes/plugin.json": "RELEASE"},
        )
        self.assertEqual(p["tier"], "RELEASE_FULL")
        self.assertIn("release.gate", p["selected"])


class CacheTests(unittest.TestCase):
    def test_crlf_bom_change_invalidates_raw_key_and_pin_but_not_semantic_index(self):
        a = dict(FILES, **{"src/a.py": b"print('a')\n"})
        b = dict(FILES, **{"src/a.py": b"\xef\xbb\xbfprint('a')\r\n"})
        pa = h.plan_gate(a, ["src/a.py"], TESTS)
        pb = h.plan_gate(b, ["src/a.py"], TESTS)
        self.assertNotEqual(pa["cache_keys"], pb["cache_keys"])
        self.assertTrue(h.raw_pin_matches(a, "src/a.py", h.raw_digest(a["src/a.py"])))
        self.assertFalse(h.raw_pin_matches(b, "src/a.py", h.raw_digest(a["src/a.py"])))
        spec = h.CheckSpec("test::tests/test_a.py", "DETERMINISTIC_TEST",
                           ("src/a.py", "tests/test_a.py"), "pytest tests/test_a.py")
        a_files = dict(FILES, **{"src/a.py": b"print('a')\n"})
        self.assertEqual(h.semantic_index_key(spec, a_files), h.semantic_index_key(spec, b))

    def test_oracle_test_assertion_fixture_helper_closure_and_context_invalidate(self):
        base = h.plan_gate(FILES, ["src/a.py"], TESTS)
        base_key = base["cache_keys"]["test::tests/test_a.py"]
        changed_files = dict(FILES, **{"tests/test_a.py": b"assert 'new assertion'\n"})
        changed = h.plan_gate(changed_files, ["src/a.py"], TESTS)
        self.assertNotEqual(base_key, changed["cache_keys"]["test::tests/test_a.py"])
        ctx = h.GateContext()
        for field in ("scope_digest", "policy_digest", "toolchain_digest", "runner_digest",
                      "platform", "python_digest", "dependency_digest", "env_flags",
                      "oracle_digest", "fixture_digest", "helper_digest"):
            mutated = h.plan_gate(FILES, ["src/a.py"], TESTS, context=replace(ctx, **{field: "mutated"}))
            self.assertNotEqual(base_key, mutated["cache_keys"]["test::tests/test_a.py"], field)

    def test_content_change_invalidates_check_key(self):
        b = dict(FILES, **{"src/a.py": b"print('changed')\n"})
        pa = h.plan_gate(FILES, ["src/a.py"], TESTS)
        pb = h.plan_gate(b, ["src/a.py"], TESTS)
        self.assertNotEqual(pa["cache_keys"]["test::tests/test_a.py"],
                            pb["cache_keys"]["test::tests/test_a.py"])

    def test_unchanged_deterministic_receipt_is_reused_but_fsar_is_not(self):
        p0 = h.plan_gate(FILES, ["src/a.py"], TESTS)
        cache = {}
        for cid in p0["selected"]:
            cache[p0["cache_keys"][cid]] = _passing_receipt(p0["cache_keys"][cid], cid)
        p1 = h.plan_gate(FILES, ["src/a.py"], TESTS, cached_receipts=cache)
        self.assertIn("test::tests/test_a.py", p1["reused"])
        self.assertIn("fsar.independent", p1["rerun"])
        self.assertNotIn("fsar.independent", p1["reused"])

    def test_policy_version_change_invalidates_all_receipts(self):
        p0 = h.plan_gate(FILES, ["src/a.py"], TESTS)
        cache = {p0["cache_keys"][cid]: _passing_receipt(p0["cache_keys"][cid], cid)
                 for cid in p0["selected"]}
        p1 = h.plan_gate(FILES, ["src/a.py"], TESTS, cached_receipts=cache,
                         policy_version="aes-convergence-policy-v2")
        self.assertEqual(p1["reused"], [])
        self.assertEqual(set(p1["rerun"]), set(p1["selected"]))


class FailureFamilyTests(unittest.TestCase):
    def test_same_family_escalates_on_second_repeat_not_third(self):
        b = h.FamilyBreaker(limit=2)
        self.assertEqual(b.observe("live-count-unit-case", blocking=True), "REPAIR_ALLOWED")
        self.assertEqual(b.observe("live-count-unit-case", blocking=True),
                         "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX")
        self.assertEqual(b.observe("live-count-unit-case", blocking=True),
                         "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX")
        b.require_strategy_change("live-count-unit-case")
        self.assertEqual(b.observe("live-count-unit-case", blocking=True), "REPAIR_ALLOWED")

    def test_unrelated_family_does_not_consume_other_count(self):
        b = h.FamilyBreaker(limit=2)
        b.observe("A", blocking=True)
        self.assertEqual(b.observe("B", blocking=True), "REPAIR_ALLOWED")
        self.assertEqual(b.observe("A", blocking=True), "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX")


class FindingAndClaimTests(unittest.TestCase):
    def test_missing_finding_fails_reconciliation(self):
        r = h.reconcile_findings({"L1": ["F1", "F2"], "L2": ["F3"]},
                                 {"F1": {"disposition": "FIXED"},
                                  "F2": {"disposition": "FIXED"}})
        self.assertFalse(r["ok"])
        self.assertEqual(r["missing"], ["F3"])

    def test_deferred_owner_requires_decision_reference(self):
        r = h.reconcile_findings({"L1": ["F1"]},
                                 {"F1": {"disposition": "DEFERRED_OWNER"}})
        self.assertFalse(r["ok"])
        self.assertIn("F1:DEFERRED_WITHOUT_OWNER_DECISION", r["invalid"])
        r2 = h.reconcile_findings(
            {"L1": ["F1"]},
            {"F1": {"disposition": "DEFERRED_OWNER", "owner_decision_ref": "OWNER-01"}},
        )
        self.assertTrue(r2["ok"])

    def test_protected_severity_cannot_be_downgraded(self):
        self.assertEqual(h.effective_severity("EVIDENCE_FORGERY", "INFO"), "BLOCKING")
        self.assertEqual(h.effective_severity("STYLE", "INFO", "ADVISORY"), "ADVISORY")

    def test_claim_requires_matching_receipt_and_subject(self):
        receipt = {
            "verdict": "FULL_SCOPE_ACCEPTED",
            "subject_digest": "a" * 64,
            "receipt_digest": "b" * 64,
            "claim_ceiling": "TEST_ENV_ONLY",
        }
        ok = h.render_claim_block(receipt, expected_subject_digest="a" * 64)
        self.assertTrue(ok["ok"])
        bad = h.render_claim_block(receipt, expected_subject_digest="c" * 64)
        self.assertFalse(bad["ok"])
        self.assertIn("SUBJECT_DIGEST_MISMATCH", bad["errors"])

    def test_structured_claim_without_receipt_fails(self):
        errors = h.validate_structured_claims("VERDICT: ACCEPT\n", {})
        self.assertEqual(errors, ["UNBACKED_CLAIM:VERDICT=ACCEPT"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
