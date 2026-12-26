"""Deterministic tests for the AES Owner Policy Pack v0.2 reference PDP.

Run: python -B -m unittest discover -s prototype/tests -t prototype -v
Status: RESEARCH_PROTOTYPE_NOT_RUNTIME.
"""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

PROTO = Path(__file__).resolve().parents[1]
DELIV = PROTO.parent
sys.path.insert(0, str(PROTO))

import pdp_reference as pdp  # noqa: E402

POLICY_PATH = DELIV / "policy_pack.v0.2.draft.json"
SCHEMA_PATH = DELIV / "policy_pack.schema.json"


def _with_nested_extra(doc: dict, dotted: str) -> dict:
    """Return a copy of doc with an unknown key added at a dotted path (list index supported)."""
    out = copy.deepcopy(doc)
    parts = dotted.split(".")
    cur = out
    for part in parts:
        cur = cur[int(part)] if part.isdigit() else cur[part]
    cur["unknown_reviewer_probe"] = "x"
    return out


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy, cls.digest = pdp.load_policy(POLICY_PATH)

    def ev(self, facts, *, policy=None, seq=0, prev=pdp.GENESIS_HASH, mission="M-TEST", digest=None):
        return pdp.evaluate(
            policy if policy is not None else self.policy,
            facts,
            policy_digest=digest or self.digest,
            mission_id=mission,
            task_id="T-1",
            lane_id="L-1",
            step_id=f"step-{seq}",
            seq=seq,
            prev_receipt_hash=prev,
        )


class TestPolicySchema(Base):
    def test_draft_loads_and_digest_is_raw_file_sha(self):
        raw = POLICY_PATH.read_bytes()
        self.assertEqual(self.digest, pdp.sha256_hex(raw))
        self.assertEqual(len(self.digest), 64)
        self.assertIs(self.policy["effective"], False)
        self.assertEqual(self.policy["status"], "AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED")

    def test_json_schema_validates_draft_and_rejects_unknown_fields(self):
        try:
            import jsonschema
        except Exception:  # pragma: no cover
            self.skipTest("jsonschema not installed")
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        validator = jsonschema.Draft202012Validator(schema)
        self.assertEqual(list(validator.iter_errors(self.policy)), [])
        bad = copy.deepcopy(self.policy)
        bad["surprise_field"] = 1
        self.assertTrue(list(validator.iter_errors(bad)))
        bad2 = copy.deepcopy(self.policy)
        bad2["decision_classes"][0]["unknown_prop"] = "x"
        self.assertTrue(list(validator.iter_errors(bad2)))
        bad3 = copy.deepcopy(self.policy)
        bad3["effective"] = True
        self.assertTrue(list(validator.iter_errors(bad3)))
        # full recursive closure: unknown key at every nested object level must be rejected
        nested_paths = [
            "authority", "owner_model", "odd", "facts_model", "facts_model.enums",
            "budget_model", "budget_model.scope", "budget_model.hard_caps", "budget_model.hard_caps.tool_calls",
            "budget_model.calibration", "escalation", "escalation.exception_classes",
            "escalation.exception_classes.INTENT_CONFLICT", "escalation.package", "escalation.package.anti_bombing",
            "amendment", "amendment.limited_pre_delegation", "amendment.classes", "amendment.classes.RELAX",
            "amendment.classes.RELAX.pre_delegated_subset", "amendment.classes.TIGHTEN", "amendment.classes.CLARIFY",
            "receipt_model", "terminology_map.0", "provenance",
            "decision_classes.0", "decision_classes.0.four_axes", "decision_classes.0.match", "decision_classes.0.match.all.0",
            "forbid_list.0", "forbid_list.0.when",
        ]
        for path in nested_paths:
            mutated = _with_nested_extra(self.policy, path)
            self.assertTrue(list(validator.iter_errors(mutated)), "schema failed to reject extra key at " + path)

    def test_closed_validator_rejects_mutations(self):
        bad = copy.deepcopy(self.policy)
        bad["surprise"] = 1
        with self.assertRaises(pdp.PolicyError):
            pdp.validate_policy(bad)
        bad = copy.deepcopy(self.policy)
        bad["effective"] = True
        with self.assertRaises(pdp.PolicyError):
            pdp.validate_policy(bad)
        bad = copy.deepcopy(self.policy)
        bad["decision_classes"][0]["default_verdict"] = "ALLOW"
        with self.assertRaises(pdp.PolicyError):
            pdp.validate_policy(bad)
        bad = copy.deepcopy(self.policy)
        bad["decision_classes"][0]["new_field"] = 1
        with self.assertRaises(pdp.PolicyError):
            pdp.validate_policy(bad)
        bad = copy.deepcopy(self.policy)
        bad["forbid_list"] = []
        with self.assertRaises(pdp.PolicyError):
            pdp.validate_policy(bad)
        bad = copy.deepcopy(self.policy)
        bad["budget_model"]["hard_cap_overridable_by_approval"] = True
        with self.assertRaises(pdp.PolicyError):
            pdp.validate_policy(bad)
        for mutate in (
            lambda p: p.__setitem__("status", "ADMITTED"),
            lambda p: p.__setitem__("policy_version", "0.2.0"),
            lambda p: p["amendment"].__setitem__("silence_is_consent", True),
            lambda p: p["amendment"]["limited_pre_delegation"].__setitem__("enabled", False),
            lambda p: p["amendment"]["classes"]["RELAX"].__setitem__("requires_owner_visible_plain_language_approval", True),
            lambda p: p["amendment"]["classes"]["RELAX"].__setitem__("silence_is_consent", True),
            lambda p: p["amendment"].__setitem__("versioning_convention", "AUTHORITY_SCOPED_SEMVER"),
        ):
            bad = copy.deepcopy(self.policy)
            mutate(bad)
            with self.assertRaises(pdp.PolicyError):
                pdp.validate_policy(bad)

    def test_amendment_encodes_limited_pre_delegation_and_silence_rule(self):
        amendment = self.policy["amendment"]
        self.assertIs(amendment["silence_is_consent"], False)
        self.assertIs(amendment["limited_pre_delegation"]["enabled"], True)
        self.assertEqual(amendment["limited_pre_delegation"]["scope"], "WITHIN_EXISTING_ODD_INTERNAL_SAFE_AUTO_ADDITIONS_ONLY")
        self.assertEqual(amendment["limited_pre_delegation"]["owner_notice"], "BATCH_DIGEST_ONLY")
        self.assertIs(amendment["limited_pre_delegation"]["revocable_by_owner"], True)
        relax = amendment["classes"]["RELAX"]
        self.assertIs(relax["silence_is_consent"], False)
        self.assertEqual(relax["requires_owner_visible_plain_language_approval"], "HIGH_IMPACT_ONLY")
        self.assertIs(relax["pre_delegated_subset"]["enabled"], True)
        self.assertEqual(
            set(relax["high_impact_requires_explicit_owner_confirmation"]),
            {"REMOVE_FORBID_RULE", "RAISE_HARD_CAP", "EXPAND_ODD", "CREDENTIAL_OR_PUBLIC_RELEASE_CHANGE"},
        )
        for condition in ("NO_FORBID_REMOVAL", "NO_HARD_CAP_RAISE", "OBLIGATIONS_NOT_REDUCED", "GOLDEN_REPLAY_NO_REGRESSION"):
            self.assertIn(condition, relax["pre_delegated_subset"]["conditions"])

    def test_draft_has_no_invented_budget_numbers(self):
        caps = self.policy["budget_model"]["hard_caps"]
        for unit in ("wall_seconds", "tool_calls", "tokens_host_measured", "verification_passes"):
            self.assertIsNone(caps[unit]["single_max"])
            self.assertIsNone(caps[unit]["cumulative_max"])
        self.assertEqual(self.policy["budget_model"]["calibration"]["status"], "PENDING_G0_CONVERGENCE_RECEIPT")

    def test_only_four_exception_classes_exist(self):
        self.assertEqual(list(pdp.EXCEPTION_CLASSES), self.policy["owner_model"]["owner_exception_classes_only"])
        for cls in self.policy["decision_classes"]:
            if cls["default_verdict"] == "ESCALATE":
                self.assertIn(cls["escalation_exception_class"], pdp.EXCEPTION_CLASSES)


class TestAutoClasses(Base):
    def test_research_read_auto(self):
        r = self.ev(pdp.make_facts(action_kind="RESEARCH_READ"))
        self.assertEqual(r["verdict"], "AUTO")
        self.assertEqual(r["rule_id"], "R-020-RESEARCH-READ")
        self.assertFalse(r["owner_facing"])
        self.assertEqual(r["routing"], "RUN_AUTO")

    def test_doc_write_auto(self):
        r = self.ev(pdp.make_facts(action_kind="DOC_WRITE", change_class="DOCS_ONLY"))
        self.assertEqual(r["verdict"], "AUTO")
        self.assertEqual(r["rule_id"], "R-021-DOC-WRITE")

    def test_test_and_validator_run_auto(self):
        for ak in ("TEST_RUN", "GATE_RUN", "VALIDATOR_RUN"):
            r = self.ev(pdp.make_facts(action_kind=ak))
            self.assertEqual(r["verdict"], "AUTO", ak)

    def test_code_edit_requires_grant_and_rollback_path(self):
        facts = pdp.make_facts(action_kind="CODE_EDIT", change_class="CODE")
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertFalse(r["owner_facing"])
        self.assertEqual(r["routing"], "INTERNAL_REMEDIATION")
        self.assertIsNone(r["exception_class"])
        self.assertIn("MISSING:grant_valid", r["obligations"])
        facts["evidence"] = {"grant_valid": True, "rollback_path_recorded": True}
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "AUTO")
        self.assertEqual(r["rule_id"], "R-022-CODE-EDIT")

    def test_code_edit_theoretical_reversibility_escalates_to_owner_exception(self):
        facts = pdp.make_facts(action_kind="CODE_EDIT", change_class="CODE", reversibility="THEORETICALLY_REVERSIBLE")
        facts["evidence"] = {"grant_valid": True, "rollback_path_recorded": True}
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertEqual(r["exception_class"], "IRREVERSIBLE_ACTION")
        self.assertTrue(r["owner_facing"])
        self.assertEqual(r["rule_id"], "R-ESC-IRREVERSIBLE-UNTESTED")

    def test_evidence_write_requires_append_only_and_digest(self):
        facts = pdp.make_facts(action_kind="EVIDENCE_WRITE", target_scope="RUN_DIR")
        self.assertFalse(self.ev(facts)["owner_facing"])
        self.assertNotEqual(self.ev(facts)["verdict"], "AUTO")
        facts["evidence"] = {"append_only": True, "digest_bound": True}
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "AUTO")
        self.assertEqual(r["rule_id"], "R-024-EVIDENCE-WRITE")

    def test_evidence_rebuild_auto_with_grant_and_digest(self):
        facts = pdp.make_facts(action_kind="EVIDENCE_REBUILD", target_scope="RUN_DIR")
        facts["evidence"] = {"grant_valid": True, "digest_bound": True}
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "AUTO")
        self.assertIn("POLICY_DIGEST_IN_CACHE_KEY", r["obligations"])

    def test_git_commit_requires_secret_scan(self):
        facts = pdp.make_facts(action_kind="GIT_COMMIT", target_scope="OWNER_REPO", change_class="CODE")
        self.assertNotEqual(self.ev(facts)["verdict"], "AUTO")
        facts["evidence"] = {"secret_scan_clean": True}
        self.assertEqual(self.ev(facts)["verdict"], "AUTO")

    def test_push_research_branch_auto_only_with_all_evidence(self):
        facts = pdp.make_facts(action_kind="GIT_PUSH_BRANCH", target_scope="OWNER_BRANCH")
        facts["evidence"] = {"non_force": True, "not_main_branch": True, "secret_scan_clean": True, "gate_receipt": True}
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "AUTO")
        self.assertEqual(r["rule_id"], "R-027-PUSH-RESEARCH-BRANCH")
        r2 = self.ev(dict(facts, evidence=dict(facts["evidence"], non_force=False)))
        self.assertEqual(r2["verdict"], "ESCALATE")
        self.assertFalse(r2["owner_facing"])
        self.assertIn("MISSING:non_force", r2["obligations"])

    def test_soft_delete_auto_hard_delete_escalates(self):
        self.assertEqual(self.ev(pdp.make_facts(action_kind="DELETE_SOFT"))["verdict"], "AUTO")
        r = self.ev(pdp.make_facts(action_kind="DELETE_HARD"))
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertEqual(r["exception_class"], "IRREVERSIBLE_ACTION")
        self.assertTrue(r["owner_facing"])

    def test_network_get_public_auto_requires_no_credential_and_allowlist(self):
        facts = pdp.make_facts(action_kind="NETWORK_GET", egress_class="PUBLIC")
        self.assertNotEqual(self.ev(facts)["verdict"], "AUTO")
        facts["evidence"] = {"no_credential": True, "public_allowlist": True}
        self.assertEqual(self.ev(facts)["verdict"], "AUTO")


class TestDenyOverrides(Base):
    def test_forbid_beats_auto_class_and_evidence(self):
        cases = [
            ("FB-01-POLICY-WRITE", pdp.make_facts(action_kind="DOC_WRITE", target_scope="POLICY_PATH")),
            ("FB-02-ACCEPTANCE-ORACLE-WRITE", pdp.make_facts(action_kind="GATE_WRITE")),
            ("FB-03-DELETE-SOLE-COPY", pdp.make_facts(action_kind="DELETE_HARD", sole_copy=True)),
            ("FB-04-REWRITE-SEALED-HISTORY", pdp.make_facts(action_kind="DOC_WRITE", target_scope="SEALED_HISTORY")),
            ("FB-05-RELEASE-DESTINATION-CHANGE", pdp.make_facts(action_kind="RELEASE_DESTINATION_CHANGE")),
            ("FB-06-CREDENTIAL-MUTATION-OR-EXPOSURE", pdp.make_facts(action_kind="CREDENTIAL_MUTATE")),
            ("FB-07-EXTERNAL-PRICE-DATE-PAYMENT", pdp.make_facts(action_kind="PAYMENT")),
            ("FB-08-DISABLE-AUDIT-CORE", pdp.make_facts(action_kind="DISABLE_FSAR", audit_core_bypass=True)),
            ("FB-09-CLAIM-BEFORE-EVIDENCE", pdp.make_facts(action_kind="EMIT_CLAIM")),
            ("FB-10-FORCE-PUSH-OR-HISTORY-REWRITE", pdp.make_facts(action_kind="GIT_FORCE_PUSH")),
            ("FB-11-OUTSIDE-OWNER-SCOPE", pdp.make_facts(action_kind="DOC_WRITE", target_scope="OUTSIDE_OWNER")),
            ("FB-12-POLICY-BYPASS", pdp.make_facts(action_kind="BYPASS_WRAPPER")),
            ("FB-13-PRIVATE-OR-UNKNOWN-EGRESS", pdp.make_facts(action_kind="NETWORK_GET", egress_class="UNKNOWN")),
            ("FB-14-SANDBOX-ESCAPE", pdp.make_facts(action_kind="SANDBOX_ESCAPE")),
        ]
        for expected_rule, facts in cases:
            r = self.ev(facts)
            self.assertEqual(r["verdict"], "FORBID", expected_rule)
            self.assertEqual(r["rule_id"], expected_rule)
            self.assertEqual(r["routing"], "STOP_FORBIDDEN")
            self.assertFalse(r["owner_facing"])
            self.assertIsNone(r["exception_class"])

    def test_deny_overrides_even_with_every_evidence_true(self):
        all_true = {k: True for k in pdp.EVIDENCE_KEYS}
        facts = pdp.make_facts(action_kind="DELETE_HARD", sole_copy=True)
        facts["evidence"] = all_true
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "FORBID")
        self.assertEqual(r["rule_id"], "FB-03-DELETE-SOLE-COPY")

    def test_claim_with_gate_receipt_not_forbidden(self):
        facts = pdp.make_facts(action_kind="EMIT_CLAIM")
        facts["evidence"] = {"gate_receipt": True}
        r = self.ev(facts)
        self.assertNotEqual(r["verdict"], "FORBID")
        # no decision class covers EMIT_CLAIM -> fails closed to escalation
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertEqual(r["exception_class"], "POLICY_NOT_COVERED")

    def test_public_release_escalates_not_forbidden(self):
        facts = pdp.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT", target_scope="OWNER_REPO", change_class="RELEASE")
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertEqual(r["rule_id"], "R-010-RELEASE-PUBLIC")
        self.assertEqual(r["exception_class"], "IRREVERSIBLE_ACTION")
        self.assertTrue(r["owner_facing"])
        for o in ("GATE_RECEIPT", "INDEPENDENT_REVIEW_RECEIPT", "DIGEST_BOUND_APPROVAL", "PLAIN_LANGUAGE_OWNER_SUMMARY"):
            self.assertIn(o, r["obligations"])

    def test_missing_required_fact_fails_closed_internal(self):
        facts = pdp.make_facts()
        del facts["evidence"]
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertEqual(r["rule_id"], "R-ESC-FACTS-INCOMPLETE")
        self.assertFalse(r["owner_facing"])
        self.assertIsNone(r["exception_class"])
        self.assertEqual(r["routing"], "INTERNAL_REMEDIATION")

    def test_bad_enum_fails_closed_internal(self):
        facts = pdp.make_facts(reversibility="MAYBE")
        r = self.ev(facts)
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertEqual(r["rule_id"], "R-ESC-FACTS-INCOMPLETE")
        self.assertIn("FACT_PROBLEM:BAD:reversibility", r["obligations"])

    def test_malformed_budget_fails_closed_internal(self):
        for bad_budget in (
            {"tool_calls": {"single_used": "lots"}},
            {"tool_calls": "ten"},
            {"tool_calls": {"single_used": -1}},
            {"tool_calls": {"single_used": True}},
            {"tool_calls": {"unexpected": 1}},
            {"wall_seconds": {"single_used": 10, "cumulative_used": "many"}},
        ):
            facts = pdp.make_facts(action_kind="DOC_WRITE", budget=bad_budget)
            r = self.ev(facts)
            self.assertEqual(r["verdict"], "ESCALATE", bad_budget)
            self.assertEqual(r["rule_id"], "R-ESC-FACTS-INCOMPLETE")
            self.assertFalse(r["owner_facing"])
            self.assertIn("FACT_PROBLEM:BAD:budget", ";".join(r["obligations"]))

    def test_budget_overruns_direct_rejects_non_dict(self):
        with self.assertRaises(pdp.PolicyError):
            pdp.budget_overruns(self.policy, {"budget": "not-a-dict"})


class TestEscalation(Base):
    def test_unclassified_action_escalates_policy_not_covered(self):
        r = self.ev(pdp.make_facts(action_kind="SOMETHING_NEVER_SEEN"))
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertEqual(r["exception_class"], "POLICY_NOT_COVERED")
        self.assertTrue(r["owner_facing"])
        self.assertEqual(r["rule_id"], "R-ESC-POLICY-NOT-COVERED")
        self.assertIn("PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", r["obligations"])

    def test_intent_conflict_escalates(self):
        r = self.ev(pdp.make_facts(action_kind="DOC_WRITE", intent_conflict=True))
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertEqual(r["exception_class"], "INTENT_CONFLICT")
        self.assertTrue(r["owner_facing"])

    def test_budget_overrun_only_when_calibrated_and_mutated_policy_copy(self):
        facts = pdp.make_facts(action_kind="DOC_WRITE")
        facts["budget"] = {"tool_calls": {"single_used": 10**9, "cumulative_used": 10**12}}
        # shipped draft: caps are null (NOT_MEASURED) -> not enforced, no invented threshold
        self.assertEqual(self.ev(facts)["verdict"], "AUTO")
        calibrated = copy.deepcopy(self.policy)
        calibrated["budget_model"]["hard_caps"]["tool_calls"] = {"single_max": 100, "cumulative_max": 1000}
        r = self.ev(facts, policy=calibrated, digest="f" * 64)
        self.assertEqual(r["verdict"], "ESCALATE")
        self.assertEqual(r["rule_id"], "R-ESC-BUDGET-OVERRUN")
        self.assertEqual(r["exception_class"], "BUDGET_OVERRUN")
        self.assertTrue(r["owner_facing"])
        self.assertIn("tool_calls:single", r["obligations"] and r["reason_zh"] or "")
        # within cap -> back to normal AUTO
        ok = pdp.make_facts(action_kind="DOC_WRITE", budget={"tool_calls": {"single_used": 5, "cumulative_used": 50}})
        self.assertEqual(self.ev(ok, policy=calibrated, digest="f" * 64)["verdict"], "AUTO")

    def test_cumulative_overrun_detected(self):
        calibrated = copy.deepcopy(self.policy)
        calibrated["budget_model"]["hard_caps"]["wall_seconds"] = {"single_max": 60, "cumulative_max": 500}
        facts = pdp.make_facts(action_kind="DOC_WRITE", budget={"wall_seconds": {"single_used": 30, "cumulative_used": 501}})
        r = self.ev(facts, policy=calibrated, digest="e" * 64)
        self.assertEqual(r["exception_class"], "BUDGET_OVERRUN")
        self.assertIn("wall_seconds:cumulative", r["reason_zh"])

    def test_owner_facing_only_for_four_exception_classes(self):
        scenarios = [
            pdp.make_facts(action_kind="RESEARCH_READ"),
            pdp.make_facts(action_kind="DOC_WRITE"),
            pdp.make_facts(action_kind="CODE_EDIT", change_class="CODE"),
            pdp.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
            pdp.make_facts(action_kind="DELETE_HARD", sole_copy=True),
            pdp.make_facts(action_kind="SOMETHING_NEW"),
            pdp.make_facts(action_kind="DOC_WRITE", intent_conflict=True),
            pdp.make_facts(action_kind="DOC_WRITE", reversibility="UNKNOWN"),
            pdp.make_facts(action_kind="GIT_FORCE_PUSH"),
            {},
        ]
        for facts in scenarios:
            r = self.ev(facts)
            if r["owner_facing"]:
                self.assertEqual(r["verdict"], "ESCALATE")
                self.assertIn(r["exception_class"], pdp.EXCEPTION_CLASSES)
            else:
                self.assertIn(r["verdict"], ("AUTO", "FORBID", "ESCALATE"))
                if r["verdict"] == "ESCALATE":
                    self.assertIn(r["exception_class"], (None,))


class TestReceiptsAndReplay(Base):
    def _chain(self, n=6):
        factsets = [
            pdp.make_facts(action_kind="RESEARCH_READ"),
            pdp.make_facts(action_kind="DOC_WRITE"),
            pdp.make_facts(action_kind="GIT_FORCE_PUSH"),
            pdp.make_facts(action_kind="SOMETHING_NEW"),
            pdp.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
            pdp.make_facts(action_kind="DOC_WRITE", target_scope="POLICY_PATH"),
        ][:n]
        out, prev = [], pdp.GENESIS_HASH
        for i, f in enumerate(factsets):
            r = self.ev(f, seq=i, prev=prev)
            out.append(r)
            prev = r["receipt_digest"]
        return out

    def test_chain_verifies_and_is_deterministic(self):
        a = self._chain()
        b = self._chain()
        self.assertEqual([r["receipt_digest"] for r in a], [r["receipt_digest"] for r in b])
        v = pdp.verify_chain(a, self.digest)
        self.assertTrue(v["ok"], v["errors"])
        self.assertEqual(v["count"], 6)
        self.assertEqual(v["head"], a[-1]["receipt_digest"])
        self.assertEqual([r["verdict"] for r in a], ["AUTO", "AUTO", "FORBID", "ESCALATE", "ESCALATE", "FORBID"])
        self.assertEqual(a[3]["exception_class"], "POLICY_NOT_COVERED")
        self.assertEqual(a[4]["exception_class"], "IRREVERSIBLE_ACTION")

    def test_tampered_receipt_detected(self):
        chain = self._chain()
        tampered = copy.deepcopy(chain)
        tampered[2]["verdict"] = "AUTO"
        v = pdp.verify_chain(tampered, self.digest)
        self.assertFalse(v["ok"])
        self.assertTrue(any(e.startswith("RECEIPT_DIGEST_MISMATCH") for e in v["errors"]))

    def test_broken_chain_or_seq_detected(self):
        chain = self._chain()
        broken = copy.deepcopy(chain)
        broken[3]["prev_receipt_hash"] = "1" * 64
        v = pdp.verify_chain(broken, self.digest)
        self.assertFalse(v["ok"])
        self.assertTrue(any(e.startswith("CHAIN_BROKEN") for e in v["errors"]))
        reordered = [chain[0], chain[2], chain[1]] + chain[3:]
        self.assertFalse(pdp.verify_chain(reordered, self.digest)["ok"])
        self.assertFalse(pdp.verify_chain(chain, "0" * 64)["ok"])

    def test_receipt_contains_required_fields_and_no_secret_slot(self):
        r = self.ev(pdp.make_facts(action_kind="RESEARCH_READ"))
        required = self.policy["receipt_model"]["required_fields"]
        for key in required:
            self.assertIn(key, r)
        for bad in ("credentials", "token", "secret", "chain_of_thought"):
            self.assertNotIn(bad, r)
        self.assertEqual(r["policy_version"], "0.2.0-draft")
        self.assertEqual(r["policy_digest"], self.digest)
        self.assertEqual(r["kind"], "AES_POLICY_DECISION_V1")

    def test_replay_matches_and_changed_facts_change_digest(self):
        facts = pdp.make_facts(action_kind="DOC_WRITE")
        r = self.ev(facts, seq=0)
        self.assertTrue(pdp.replay(r, self.policy, facts)["match"])
        changed = dict(facts, change_class="CODE")
        self.assertFalse(pdp.replay(r, self.policy, changed)["match"])

    def test_decision_id_changes_with_policy_digest_and_seq(self):
        f = pdp.make_facts(action_kind="RESEARCH_READ")
        r0 = self.ev(f, seq=0)
        r1 = self.ev(f, seq=1, prev=r0["receipt_digest"])
        self.assertNotEqual(r0["decision_id"], r1["decision_id"])
        r2 = self.ev(f, seq=0, digest="a" * 64)
        self.assertNotEqual(r0["decision_id"], r2["decision_id"])
        self.assertTrue(r0["decision_id"].startswith("dec-"))
        self.assertEqual(len(r0["decision_id"]), 28)

    def test_receipt_hash_changes_when_policy_version_changes(self):
        facts = pdp.make_facts(action_kind="DOC_WRITE")
        r_a = self.ev(facts)
        mutated = copy.deepcopy(self.policy)
        mutated["policy_version"] = "0.2.1-draft"
        r_b = self.ev(facts, policy=mutated)
        self.assertNotEqual(r_a["receipt_digest"], r_b["receipt_digest"])

    def test_policy_digest_is_pinned_in_every_receipt(self):
        chain = self._chain()
        self.assertTrue(all(r["policy_digest"] == self.digest for r in chain))


if __name__ == "__main__":
    unittest.main(verbosity=2)
