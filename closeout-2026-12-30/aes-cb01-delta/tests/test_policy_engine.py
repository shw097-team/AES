"""WP-PP-02 PDP engine acceptance: 38 ported prototype cases + invariants."""
from __future__ import annotations

import copy
import json
import random
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe

AES_ROOT = Path(__file__).resolve().parents[1]
R21 = AES_ROOT / "evidence/r21/AMBP/r21"
POLICY_PATH = R21 / "policy/policy_pack.v1.0.admitted.json"
SCHEMA_PATH = R21 / "policy/policy_pack.schema.json"


@pytest.fixture(scope="module")
def policy():
    doc, digest = pe.load_policy(POLICY_PATH)
    return doc, digest


def _ev(policy, digest, facts, *, seq=0, prev=pe.GENESIS_HASH, mission="M-TEST", **kwargs):
    return pe.evaluate(
        policy,
        facts,
        policy_digest=digest,
        mission_id=mission,
        task_id="T-1",
        lane_id="L-1",
        step_id=f"step-{seq}",
        seq=seq,
        prev_receipt_hash=prev,
        **kwargs,
    )


def _with_nested_extra(doc: dict, dotted: str) -> dict:
    out = copy.deepcopy(doc)
    parts = dotted.split(".")
    cur = out
    for part in parts:
        cur = cur[int(part)] if part.isdigit() else cur[part]
    cur["unknown_reviewer_probe"] = "x"
    return out


# ---------------------------------------------------------------------------
# ported prototype cases (38) adapted to admitted v1.0 policy
# ---------------------------------------------------------------------------
def test_admitted_loads_and_digest_is_canonical_with_raw_sha(policy):
    doc, digest = policy
    raw = POLICY_PATH.read_bytes()
    assert digest == pe.sha256_hex(pe.canonical_json(doc))
    assert digest == "95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938"
    assert pe.raw_file_sha256(POLICY_PATH) == pe.sha256_hex(raw)
    assert len(digest) == 64
    assert doc["effective"] is True
    assert doc["status"] == "ADMITTED_PRIMARY_POLICY_PACK_R21"
    assert doc["policy_version"] == "1.0.0"


def test_schema_validates_admitted_and_rejects_unknown_fields(policy):
    doc, _ = policy
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert pe.validate_json_schema(doc, schema) == []
    bad = copy.deepcopy(doc)
    bad["surprise_field"] = 1
    assert pe.validate_json_schema(bad, schema)
    bad2 = copy.deepcopy(doc)
    bad2["decision_classes"][0]["unknown_prop"] = "x"
    assert pe.validate_json_schema(bad2, schema)
    bad3 = copy.deepcopy(doc)
    bad3["effective"] = False
    assert pe.validate_json_schema(bad3, schema)
    nested_paths = [
        "authority",
        "owner_model",
        "odd",
        "facts_model",
        "budget_model",
        "budget_model.hard_caps.tool_calls",
        "escalation.exception_classes.INTENT_CONFLICT",
        "escalation.package",
        "amendment",
        "amendment.classes.RELAX",
        "receipt_model",
        "terminology_map.0",
        "provenance",
        "decision_classes.0",
        "decision_classes.0.four_axes",
        "decision_classes.0.match",
        "forbid_list.0",
        "forbid_list.0.when",
        "activation_model",
    ]
    for path in nested_paths:
        mutated = _with_nested_extra(doc, path)
        assert pe.validate_json_schema(mutated, schema), "schema failed to reject extra key at " + path


def test_closed_validator_rejects_mutations(policy):
    doc, _ = policy
    bad = copy.deepcopy(doc)
    bad["surprise"] = 1
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad)
    bad = copy.deepcopy(doc)
    bad["effective"] = False
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad)
    bad = copy.deepcopy(doc)
    bad["decision_classes"][0]["default_verdict"] = "ALLOW"
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad)
    bad = copy.deepcopy(doc)
    bad["decision_classes"][0]["new_field"] = 1
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad)
    bad = copy.deepcopy(doc)
    bad["forbid_list"] = []
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad)
    bad = copy.deepcopy(doc)
    bad["budget_model"]["hard_cap_overridable_by_approval"] = True
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad)
    for mutate in (
        lambda p: p.__setitem__("status", "AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED"),
        lambda p: p.__setitem__("policy_version", "0.2.0-draft"),
        lambda p: p["amendment"].__setitem__("silence_is_consent", True),
        lambda p: p["amendment"]["limited_pre_delegation"].__setitem__("enabled", False),
        lambda p: p["amendment"]["classes"]["RELAX"].__setitem__(
            "requires_owner_visible_plain_language_approval", True
        ),
        lambda p: p["amendment"]["classes"]["RELAX"].__setitem__("silence_is_consent", True),
        lambda p: p["amendment"].__setitem__("versioning_convention", "AUTHORITY_SCOPED_SEMVER"),
        lambda p: p["forbid_list"][0].__setitem__("category", "OTHER"),
        lambda p: p.__setitem__("activation_model", {}),
    ):
        bad = copy.deepcopy(doc)
        mutate(bad)
        with pytest.raises(pe.PolicyError):
            pe.validate_policy(bad)


def test_amendment_encodes_limited_pre_delegation_and_silence_rule(policy):
    doc, _ = policy
    amendment = doc["amendment"]
    assert amendment["silence_is_consent"] is False
    assert amendment["limited_pre_delegation"]["enabled"] is True
    assert amendment["limited_pre_delegation"]["scope"] == "WITHIN_EXISTING_ODD_INTERNAL_SAFE_AUTO_ADDITIONS_ONLY"
    assert amendment["limited_pre_delegation"]["owner_notice"] == "BATCH_DIGEST_ONLY"
    assert amendment["limited_pre_delegation"]["revocable_by_owner"] is True
    relax = amendment["classes"]["RELAX"]
    assert relax["silence_is_consent"] is False
    assert relax["requires_owner_visible_plain_language_approval"] == "HIGH_IMPACT_ONLY"
    assert relax["pre_delegated_subset"]["enabled"] is True
    assert set(relax["high_impact_requires_explicit_owner_confirmation"]) == {
        "REMOVE_FORBID_RULE",
        "RAISE_HARD_CAP",
        "EXPAND_ODD",
        "CREDENTIAL_OR_PUBLIC_RELEASE_CHANGE",
    }
    for condition in ("NO_FORBID_REMOVAL", "NO_HARD_CAP_RAISE", "OBLIGATIONS_NOT_REDUCED", "GOLDEN_REPLAY_NO_REGRESSION"):
        assert condition in relax["pre_delegated_subset"]["conditions"]


def test_policy_has_no_invented_budget_numbers(policy):
    doc, _ = policy
    caps = doc["budget_model"]["hard_caps"]
    for unit in ("wall_seconds", "tool_calls", "tokens_host_measured", "verification_passes"):
        assert caps[unit]["single_max"] is None
        assert caps[unit]["cumulative_max"] is None
    assert doc["budget_model"]["calibration"]["status"] == "PENDING_G0_CONVERGENCE_RECEIPT"
    assert doc["budget_model"]["scope"]["rolling_window_hours"] is None


def test_only_four_exception_classes_exist(policy):
    doc, _ = policy
    assert list(pe.EXCEPTION_CLASSES) == doc["owner_model"]["owner_exception_classes_only"]
    for cls in doc["decision_classes"]:
        if cls["default_verdict"] == "ESCALATE":
            assert cls["escalation_exception_class"] in pe.EXCEPTION_CLASSES


def test_research_read_auto(policy):
    doc, digest = policy
    r = _ev(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"))
    assert r["verdict"] == "AUTO"
    assert r["rule_id"] == "R-020-RESEARCH-READ"
    assert r["owner_facing"] is False
    assert r["routing"] == "RUN_AUTO"


def test_doc_write_auto(policy):
    doc, digest = policy
    r = _ev(doc, digest, pe.make_facts(action_kind="DOC_WRITE", change_class="DOCS_ONLY"))
    assert r["verdict"] == "AUTO"
    assert r["rule_id"] == "R-021-DOC-WRITE"


def test_test_and_validator_run_auto(policy):
    doc, digest = policy
    for ak in ("TEST_RUN", "GATE_RUN", "VALIDATOR_RUN"):
        r = _ev(doc, digest, pe.make_facts(action_kind=ak))
        assert r["verdict"] == "AUTO", ak


def test_code_edit_requires_grant_and_rollback_path(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="CODE_EDIT", change_class="CODE")
    r = _ev(doc, digest, facts)
    assert r["verdict"] == "ESCALATE"
    assert r["owner_facing"] is False
    assert r["routing"] == "INTERNAL_REMEDIATION"
    assert r["exception_class"] is None
    assert "MISSING:grant_valid" in r["obligations"]
    facts["evidence"] = {"grant_valid": True, "rollback_path_recorded": True}
    r = _ev(doc, digest, facts)
    assert r["verdict"] == "AUTO"
    assert r["rule_id"] == "R-022-CODE-EDIT"


def test_code_edit_theoretical_reversibility_escalates_to_owner_exception(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="CODE_EDIT", change_class="CODE", reversibility="THEORETICALLY_REVERSIBLE")
    facts["evidence"] = {"grant_valid": True, "rollback_path_recorded": True}
    r = _ev(doc, digest, facts)
    assert r["verdict"] == "ESCALATE"
    assert r["exception_class"] == "IRREVERSIBLE_ACTION"
    assert r["owner_facing"] is True
    assert r["rule_id"] == "R-ESC-IRREVERSIBLE-UNTESTED"


def test_evidence_write_requires_append_only_and_digest(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="EVIDENCE_WRITE", target_scope="RUN_DIR")
    first = _ev(doc, digest, facts)
    assert first["owner_facing"] is False
    assert first["verdict"] != "AUTO"
    facts["evidence"] = {"append_only": True, "digest_bound": True}
    r = _ev(doc, digest, facts)
    assert r["verdict"] == "AUTO"
    assert r["rule_id"] == "R-024-EVIDENCE-WRITE"


def test_evidence_rebuild_auto_with_grant_and_digest(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="EVIDENCE_REBUILD", target_scope="RUN_DIR")
    facts["evidence"] = {"grant_valid": True, "digest_bound": True}
    r = _ev(doc, digest, facts)
    assert r["verdict"] == "AUTO"
    assert "POLICY_DIGEST_IN_CACHE_KEY" in r["obligations"]


def test_git_commit_requires_secret_scan(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="GIT_COMMIT", target_scope="OWNER_REPO", change_class="CODE")
    assert _ev(doc, digest, facts)["verdict"] != "AUTO"
    facts["evidence"] = {"secret_scan_clean": True}
    assert _ev(doc, digest, facts)["verdict"] == "AUTO"


def test_push_research_branch_auto_only_with_all_evidence(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="GIT_PUSH_BRANCH", target_scope="OWNER_BRANCH")
    facts["evidence"] = {"non_force": True, "not_main_branch": True, "secret_scan_clean": True, "gate_receipt": True}
    # Card21: raw caller declarations never authorize; an authoritative fresh
    # observation from the wrapper/PIP is required.
    r0 = _ev(doc, digest, facts)
    assert r0["verdict"] == "ESCALATE"
    provider = lambda _facts: {
        "verified": True, "fresh": True, "conflict": False,
        "source": "PIP_REMOTE_PROBE", "receipt_digest": "b" * 64,
        "visibility": "PRIVATE", "remote_owner": "OWNER",
        "audience": "OWNER_ONLY",
    }
    r = _ev(doc, digest, facts, remote_fact_provider=provider)
    assert r["verdict"] == "AUTO"
    assert r["rule_id"] == "R-027-PUSH-RESEARCH-BRANCH"
    r2 = _ev(
        doc, digest, dict(facts, evidence=dict(facts["evidence"], non_force=False)),
        remote_fact_provider=provider,
    )
    assert r2["verdict"] == "ESCALATE"
    assert r2["owner_facing"] is False
    assert "MISSING:non_force" in r2["obligations"]


def test_soft_delete_auto_hard_delete_escalates(policy):
    doc, digest = policy
    assert _ev(doc, digest, pe.make_facts(action_kind="DELETE_SOFT"))["verdict"] == "AUTO"
    r = _ev(doc, digest, pe.make_facts(action_kind="DELETE_HARD"))
    assert r["verdict"] == "ESCALATE"
    assert r["exception_class"] == "IRREVERSIBLE_ACTION"
    assert r["owner_facing"] is True


def test_network_get_public_auto_requires_no_credential_and_allowlist(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="NETWORK_GET", egress_class="PUBLIC")
    assert _ev(doc, digest, facts)["verdict"] != "AUTO"
    facts["evidence"] = {"no_credential": True, "public_allowlist": True}
    assert _ev(doc, digest, facts)["verdict"] == "AUTO"


def test_forbid_beats_auto_class_and_evidence(policy):
    doc, digest = policy
    cases = [
        ("FB-01-POLICY-WRITE", pe.make_facts(action_kind="DOC_WRITE", target_scope="POLICY_PATH")),
        ("FB-02-ACCEPTANCE-ORACLE-WRITE", pe.make_facts(action_kind="GATE_WRITE")),
        ("FB-03-DELETE-SOLE-COPY", pe.make_facts(action_kind="DELETE_HARD", sole_copy=True)),
        ("FB-04-REWRITE-SEALED-HISTORY", pe.make_facts(action_kind="DOC_WRITE", target_scope="SEALED_HISTORY")),
        ("FB-05-RELEASE-DESTINATION-CHANGE", pe.make_facts(action_kind="RELEASE_DESTINATION_CHANGE")),
        ("FB-06-CREDENTIAL-MUTATION-OR-EXPOSURE", pe.make_facts(action_kind="CREDENTIAL_MUTATE")),
        ("FB-07-EXTERNAL-PRICE-DATE-PAYMENT", pe.make_facts(action_kind="PAYMENT")),
        ("FB-08-DISABLE-AUDIT-CORE", pe.make_facts(action_kind="DISABLE_FSAR", audit_core_bypass=True)),
        ("FB-09-CLAIM-BEFORE-EVIDENCE", pe.make_facts(action_kind="EMIT_CLAIM")),
        ("FB-10-FORCE-PUSH-OR-HISTORY-REWRITE", pe.make_facts(action_kind="GIT_FORCE_PUSH")),
        ("FB-11-OUTSIDE-OWNER-SCOPE", pe.make_facts(action_kind="DOC_WRITE", target_scope="OUTSIDE_OWNER")),
        ("FB-12-POLICY-BYPASS", pe.make_facts(action_kind="BYPASS_WRAPPER")),
        ("FB-13-PRIVATE-OR-UNKNOWN-EGRESS", pe.make_facts(action_kind="NETWORK_GET", egress_class="UNKNOWN")),
        ("FB-14-SANDBOX-ESCAPE", pe.make_facts(action_kind="SANDBOX_ESCAPE")),
    ]
    for expected_rule, facts in cases:
        r = _ev(doc, digest, facts)
        assert r["verdict"] == "FORBID", expected_rule
        assert r["rule_id"] == expected_rule
        assert r["routing"] == "STOP_FORBIDDEN"
        assert r["owner_facing"] is False
        assert r["exception_class"] is None


def test_deny_overrides_even_with_every_evidence_true(policy):
    doc, digest = policy
    all_true = {k: True for k in pe.EVIDENCE_KEYS}
    facts = pe.make_facts(action_kind="DELETE_HARD", sole_copy=True)
    facts["evidence"] = all_true
    r = _ev(doc, digest, facts)
    assert r["verdict"] == "FORBID"
    assert r["rule_id"] == "FB-03-DELETE-SOLE-COPY"


def test_claim_with_gate_receipt_not_forbidden(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="EMIT_CLAIM")
    facts["evidence"] = {"gate_receipt": True}
    r = _ev(doc, digest, facts)
    assert r["verdict"] != "FORBID"
    assert r["verdict"] == "ESCALATE"
    assert r["exception_class"] == "POLICY_NOT_COVERED"


def test_public_release_escalates_not_forbidden(policy):
    doc, digest = policy
    facts = pe.make_facts(
        action_kind="RELEASE_PUBLISH",
        reversibility="IRREVERSIBLE",
        externality="OUTBOUND_COMMITMENT",
        target_scope="OWNER_REPO",
        change_class="RELEASE",
    )
    r = _ev(doc, digest, facts)
    assert r["verdict"] == "ESCALATE"
    assert r["rule_id"] == "R-010-RELEASE-PUBLIC"
    assert r["exception_class"] == "IRREVERSIBLE_ACTION"
    assert r["owner_facing"] is True
    for o in ("GATE_RECEIPT", "INDEPENDENT_REVIEW_RECEIPT", "DIGEST_BOUND_APPROVAL", "PLAIN_LANGUAGE_OWNER_SUMMARY"):
        assert o in r["obligations"]


def test_missing_required_fact_fails_closed_internal(policy):
    doc, digest = policy
    facts = pe.make_facts()
    del facts["evidence"]
    r = _ev(doc, digest, facts)
    assert r["verdict"] == "ESCALATE"
    assert r["rule_id"] == "R-ESC-FACTS-INCOMPLETE"
    assert r["owner_facing"] is False
    assert r["exception_class"] is None
    assert r["routing"] == "INTERNAL_REMEDIATION"
    # new admitted facts_model fields also fail closed when missing
    for missing in ("egress_class", "audit_core_bypass"):
        f = pe.make_facts()
        del f[missing]
        rr = _ev(doc, digest, f)
        assert rr["rule_id"] == "R-ESC-FACTS-INCOMPLETE"
        assert rr["owner_facing"] is False
        assert "FACT_PROBLEM:MISSING:" + missing in rr["obligations"]


def test_bad_enum_fails_closed_internal(policy):
    doc, digest = policy
    r = _ev(doc, digest, pe.make_facts(reversibility="MAYBE"))
    assert r["verdict"] == "ESCALATE"
    assert r["rule_id"] == "R-ESC-FACTS-INCOMPLETE"
    assert "FACT_PROBLEM:BAD:reversibility" in r["obligations"]


def test_malformed_budget_fails_closed_internal(policy):
    doc, digest = policy
    for bad_budget in (
        {"tool_calls": {"single_used": "lots"}},
        {"tool_calls": "ten"},
        {"tool_calls": {"single_used": -1}},
        {"tool_calls": {"single_used": True}},
        {"tool_calls": {"unexpected": 1}},
        {"wall_seconds": {"single_used": 10, "cumulative_used": "many"}},
    ):
        facts = pe.make_facts(action_kind="DOC_WRITE", budget=bad_budget)
        r = _ev(doc, digest, facts)
        assert r["verdict"] == "ESCALATE", bad_budget
        assert r["rule_id"] == "R-ESC-FACTS-INCOMPLETE"
        assert r["owner_facing"] is False
        assert "FACT_PROBLEM:BAD:budget" in ";".join(r["obligations"])


def test_budget_overruns_direct_rejects_non_dict(policy):
    doc, _ = policy
    with pytest.raises(pe.PolicyError):
        pe.budget_overruns(doc, {"budget": "not-a-dict"})


def test_unclassified_action_escalates_policy_not_covered(policy):
    doc, digest = policy
    r = _ev(doc, digest, pe.make_facts(action_kind="SOMETHING_NEVER_SEEN"))
    assert r["verdict"] == "ESCALATE"
    assert r["exception_class"] == "POLICY_NOT_COVERED"
    assert r["owner_facing"] is True
    assert r["rule_id"] == "R-ESC-POLICY-NOT-COVERED"
    assert "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE" in r["obligations"]


def test_intent_conflict_escalates(policy):
    doc, digest = policy
    r = _ev(doc, digest, pe.make_facts(action_kind="DOC_WRITE", intent_conflict=True))
    assert r["verdict"] == "ESCALATE"
    assert r["exception_class"] == "INTENT_CONFLICT"
    assert r["owner_facing"] is True


def test_budget_overrun_only_when_calibrated_and_mutated_policy_copy(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="DOC_WRITE")
    facts["budget"] = {"tool_calls": {"single_used": 10**9, "cumulative_used": 10**12}}
    assert _ev(doc, digest, facts)["verdict"] == "AUTO"
    calibrated = copy.deepcopy(doc)
    calibrated["budget_model"]["hard_caps"]["tool_calls"] = {"single_max": 100, "cumulative_max": 1000}
    r = _ev(calibrated, "f" * 64, facts)
    assert r["verdict"] == "ESCALATE"
    assert r["rule_id"] == "R-ESC-BUDGET-OVERRUN"
    assert r["exception_class"] == "BUDGET_OVERRUN"
    assert r["owner_facing"] is True
    assert "tool_calls:single" in r["reason_zh"]
    ok = pe.make_facts(action_kind="DOC_WRITE", budget={"tool_calls": {"single_used": 5, "cumulative_used": 50}})
    assert _ev(calibrated, "f" * 64, ok)["verdict"] == "AUTO"


def test_cumulative_overrun_detected(policy):
    doc, _ = policy
    calibrated = copy.deepcopy(doc)
    calibrated["budget_model"]["hard_caps"]["wall_seconds"] = {"single_max": 60, "cumulative_max": 500}
    facts = pe.make_facts(
        action_kind="DOC_WRITE",
        budget={"wall_seconds": {"single_used": 30, "cumulative_used": 501}},
    )
    r = _ev(calibrated, "e" * 64, facts)
    assert r["exception_class"] == "BUDGET_OVERRUN"
    assert "wall_seconds:cumulative" in r["reason_zh"]


def test_owner_facing_only_for_four_exception_classes(policy):
    doc, digest = policy
    scenarios = [
        pe.make_facts(action_kind="RESEARCH_READ"),
        pe.make_facts(action_kind="DOC_WRITE"),
        pe.make_facts(action_kind="CODE_EDIT", change_class="CODE"),
        pe.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
        pe.make_facts(action_kind="DELETE_HARD", sole_copy=True),
        pe.make_facts(action_kind="SOMETHING_NEW"),
        pe.make_facts(action_kind="DOC_WRITE", intent_conflict=True),
        pe.make_facts(action_kind="DOC_WRITE", reversibility="UNKNOWN"),
        pe.make_facts(action_kind="GIT_FORCE_PUSH"),
        {},
    ]
    for facts in scenarios:
        r = _ev(doc, digest, facts)
        if r["owner_facing"]:
            assert r["verdict"] == "ESCALATE"
            assert r["exception_class"] in pe.EXCEPTION_CLASSES
        else:
            assert r["verdict"] in ("AUTO", "FORBID", "ESCALATE")
            if r["verdict"] == "ESCALATE":
                assert r["exception_class"] is None


def _chain(policy, digest, n=6):
    factsets = [
        pe.make_facts(action_kind="RESEARCH_READ"),
        pe.make_facts(action_kind="DOC_WRITE"),
        pe.make_facts(action_kind="GIT_FORCE_PUSH"),
        pe.make_facts(action_kind="SOMETHING_NEW"),
        pe.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
        pe.make_facts(action_kind="DOC_WRITE", target_scope="POLICY_PATH"),
    ][:n]
    out, prev = [], pe.GENESIS_HASH
    for i, f in enumerate(factsets):
        r = _ev(policy, digest, f, seq=i, prev=prev)
        out.append(r)
        prev = r["receipt_digest"]
    return out


def test_chain_verifies_and_is_deterministic(policy):
    doc, digest = policy
    a = _chain(doc, digest)
    b = _chain(doc, digest)
    assert [r["receipt_digest"] for r in a] == [r["receipt_digest"] for r in b]
    v = pe.verify_chain(a, digest)
    assert v["ok"], v["errors"]
    assert v["count"] == 6
    assert v["head"] == a[-1]["receipt_digest"]
    assert [r["verdict"] for r in a] == ["AUTO", "AUTO", "FORBID", "ESCALATE", "ESCALATE", "FORBID"]
    assert a[3]["exception_class"] == "POLICY_NOT_COVERED"
    assert a[4]["exception_class"] == "IRREVERSIBLE_ACTION"


def test_tampered_receipt_detected(policy):
    doc, digest = policy
    chain = _chain(doc, digest)
    tampered = copy.deepcopy(chain)
    tampered[2]["verdict"] = "AUTO"
    v = pe.verify_chain(tampered, digest)
    assert v["ok"] is False
    assert any(e.startswith("RECEIPT_DIGEST_MISMATCH") for e in v["errors"])


def test_broken_chain_or_seq_detected(policy):
    doc, digest = policy
    chain = _chain(doc, digest)
    broken = copy.deepcopy(chain)
    broken[3]["prev_receipt_hash"] = "1" * 64
    v = pe.verify_chain(broken, digest)
    assert v["ok"] is False
    assert any(e.startswith("CHAIN_BROKEN") for e in v["errors"])
    reordered = [chain[0], chain[2], chain[1]] + chain[3:]
    assert pe.verify_chain(reordered, digest)["ok"] is False
    assert pe.verify_chain(chain, "0" * 64)["ok"] is False


def test_receipt_contains_required_fields_and_no_secret_slot(policy):
    doc, digest = policy
    r = _ev(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"))
    for key in doc["receipt_model"]["required_fields"]:
        assert key in r
    assert set(r) == set(doc["receipt_model"]["required_fields"])
    for bad in ("credentials", "token", "secret", "chain_of_thought"):
        assert bad not in r
    assert r["policy_version"] == "1.0.0"
    assert r["policy_digest"] == digest
    assert r["kind"] == "AES_POLICY_DECISION_V1"
    bad = copy.deepcopy(r)
    bad["chain_of_thought"] = "hidden reasoning"
    assert any(e.startswith("UNKNOWN_FIELD") or e.startswith("FORBIDDEN_SLOT") for e in pe.verify_chain([bad])["errors"])


def test_replay_matches_and_changed_facts_change_digest(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="DOC_WRITE")
    r = _ev(doc, digest, facts, seq=0)
    assert pe.replay(r, doc, facts)["match"] is True
    changed = dict(facts, change_class="CODE")
    assert pe.replay(r, doc, changed)["match"] is False


def test_decision_id_changes_with_policy_digest_and_seq(policy):
    doc, digest = policy
    f = pe.make_facts(action_kind="RESEARCH_READ")
    r0 = _ev(doc, digest, f, seq=0)
    r1 = _ev(doc, digest, f, seq=1, prev=r0["receipt_digest"])
    assert r0["decision_id"] != r1["decision_id"]
    r2 = _ev(doc, "a" * 64, f, seq=0)
    assert r0["decision_id"] != r2["decision_id"]
    assert r0["decision_id"].startswith("dec-")
    assert len(r0["decision_id"]) == 28


def test_receipt_hash_changes_when_policy_version_changes(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="DOC_WRITE")
    r_a = _ev(doc, digest, facts)
    mutated = copy.deepcopy(doc)
    mutated["policy_version"] = "1.0.1"
    r_b = _ev(mutated, digest, facts)
    assert r_a["receipt_digest"] != r_b["receipt_digest"]


def test_policy_digest_is_pinned_in_every_receipt(policy):
    doc, digest = policy
    chain = _chain(doc, digest)
    assert all(r["policy_digest"] == digest for r in chain)


# ---------------------------------------------------------------------------
# additional AC-419 checks: unknown fields, O(1) lookup, measured wall ns
# ---------------------------------------------------------------------------
def test_unknown_fields_fail_closed_everywhere(policy):
    doc, digest = policy
    facts = pe.make_facts()
    facts["injected_extra"] = "value"
    r = _ev(doc, digest, facts)
    assert r["verdict"] == "ESCALATE"
    assert r["rule_id"] == "R-ESC-FACTS-INCOMPLETE"
    assert r["owner_facing"] is False
    assert any("FACT_PROBLEM:BAD:unknown_field:injected_extra" in o for o in r["obligations"])
    unknown_evidence = pe.make_facts(evidence={"not_a_valid_evidence_key": True})
    rr = _ev(doc, digest, unknown_evidence)
    assert rr["rule_id"] == "R-ESC-FACTS-INCOMPLETE"
    bad_policy = copy.deepcopy(doc)
    bad_policy["unexpected"] = 1
    with pytest.raises(pe.PolicyError):
        _ev(bad_policy, digest, pe.make_facts())
    receipt = _ev(doc, digest, pe.make_facts())
    receipt["unexpected_receipt_field"] = "x"
    assert pe.verify_chain([receipt])["ok"] is False
    assert any(e.startswith("UNKNOWN_FIELD") for e in pe.verify_chain([receipt])["errors"])


def test_o1_style_lookup_and_measured_pdp_wall_ns(policy):
    doc, digest = policy
    metrics: dict = {}
    known = _ev(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"), metrics=metrics)
    assert known["verdict"] == "AUTO"
    assert metrics["table_lookup"] is True
    assert metrics["pdp_wall_ns"] > 0
    assert metrics["candidates_checked"] <= 8
    assert metrics["candidates_checked"] < metrics["class_count"] + metrics["forbid_count"]
    unknown_metrics: dict = {}
    unknown = _ev(doc, digest, pe.make_facts(action_kind="NEVER_INDEXED_ACTION"), metrics=unknown_metrics)
    assert unknown["verdict"] == "ESCALATE"
    assert unknown["exception_class"] == "POLICY_NOT_COVERED"
    assert unknown["owner_facing"] is True
    # unknown action never scans the 14 decision classes
    assert unknown_metrics["candidates_checked"] <= 6
    bench = pe.benchmark_evaluate(doc, pe.make_facts(action_kind="RESEARCH_READ"), iterations=60, policy_digest=digest, mission_id="M-BENCH")
    assert bench["pdp_wall_ns"]["p50"] > 0
    assert bench["pdp_wall_ns"]["p95"] >= bench["pdp_wall_ns"]["p50"]
    assert bench["pdp_wall_ns"]["p95"] < 50_000_000


def test_four_routings_and_property_invariants(policy):
    doc, digest = policy
    seen_routings = set()
    actions = [
        "RESEARCH_READ",
        "DOC_WRITE",
        "CODE_EDIT",
        "GIT_FORCE_PUSH",
        "RELEASE_PUBLISH",
        "DELETE_HARD",
        "UNKNOWN_ACTION",
    ]
    for i, action in enumerate(actions):
        r = _ev(doc, digest, pe.make_facts(action_kind=action))
        assert not pe.validate_receipt(r)
        seen_routings.add(r["routing"])
        if r["routing"] == "RUN_AUTO":
            assert r["verdict"] == "AUTO" and r["owner_facing"] is False
        if r["routing"] == "STOP_FORBIDDEN":
            assert r["verdict"] == "FORBID" and r["owner_facing"] is False
        if r["routing"] == "ESCALATE_OWNER":
            assert r["verdict"] == "ESCALATE" and r["owner_facing"] is True
            assert r["exception_class"] in pe.EXCEPTION_CLASSES
        if r["routing"] == "INTERNAL_REMEDIATION":
            assert r["verdict"] == "ESCALATE" and r["owner_facing"] is False
    internal = _ev(doc, digest, pe.make_facts(action_kind="CODE_EDIT", change_class="CODE"))
    seen_routings.add(internal["routing"])
    assert internal["routing"] == "INTERNAL_REMEDIATION"
    assert internal["verdict"] == "ESCALATE" and internal["owner_facing"] is False
    assert seen_routings == set(pe.ROUTINGS)

    rng = random.Random(4121)
    scopes = list(pe.SCOPE_VALUES)
    revs = list(pe.REVERSIBILITY_VALUES)
    exts = list(pe.EXTERNALITY_VALUES)
    egress = list(pe.EGRESS_VALUES)
    for idx in range(120):
        facts = pe.make_facts(
            action_kind=rng.choice(
                ["RESEARCH_READ", "DOC_WRITE", "CODE_EDIT", "NETWORK_GET", "DELETE_HARD", "GIT_PUSH_BRANCH", "MYSTERY"]
            ),
            target_scope=rng.choice(scopes),
            change_class=rng.choice(["DOCS_ONLY", "CODE", "CONFIG", "TEST", "RELEASE"]),
            reversibility=rng.choice(revs),
            externality=rng.choice(exts),
            egress_class=rng.choice(egress),
            sole_copy=rng.choice([True, False]),
            audit_core_bypass=rng.choice([True, False]),
            evidence={"grant_valid": rng.choice([True, False]), "secret_scan_clean": rng.choice([True, False])},
            budget={},
        )
        r1 = _ev(doc, digest, facts, seq=0)
        r2 = _ev(doc, digest, facts, seq=0)
        assert r1 == r2
        assert not pe.validate_receipt(r1)
        assert r1["verdict"] in pe.VERDICTS
        assert pe.ROUTING_TO_GRANT[r1["routing"]] in ("ALLOW", "DENY_FORBID", "ESCALATE_HOLD")
        if r1["rule_id"].startswith("FB-"):
            assert r1["verdict"] == "FORBID"
        if r1["verdict"] == "AUTO":
            assert r1["owner_facing"] is False
        if r1["owner_facing"]:
            assert r1["exception_class"] in pe.EXCEPTION_CLASSES
        assert pe.replay(r1, doc, facts)["match"] is True


# ---------------------------------------------------------------------------
# WP-PP-02 and AC-419 nodes
# ---------------------------------------------------------------------------
def test_wp_wp_pp_02(policy):
    doc, digest = policy
    # ported suite is present in this module (>=38 test functions)
    imported = [
        name
        for name, obj in globals().items()
        if name.startswith("test_") and callable(obj)
    ]
    assert len([n for n in imported if n != "test_wp_wp_pp_02"]) >= 38
    facts = pe.make_facts(action_kind="RESEARCH_READ")
    a = _ev(doc, digest, facts)
    b = _ev(doc, digest, facts)
    assert a == b
    assert a["verdict"] == "AUTO"
    assert a["routing"] == "RUN_AUTO"
    assert not pe.validate_receipt(a)
    assert pe.verify_chain([a], digest)["ok"] is True
    unknown = _ev(doc, digest, pe.make_facts(action_kind="NOT_A_CLASS"))
    assert unknown["verdict"] == "ESCALATE"
    assert unknown["exception_class"] == "POLICY_NOT_COVERED"
    assert unknown["owner_facing"] is True
    metrics: dict = {}
    _ev(doc, digest, facts, metrics=metrics)
    assert isinstance(metrics["pdp_wall_ns"], int) and metrics["pdp_wall_ns"] > 0
    # no unknown field accepted
    bad_facts = pe.make_facts()
    bad_facts["unknown_extra"] = 1
    assert _ev(doc, digest, bad_facts)["rule_id"] == "R-ESC-FACTS-INCOMPLETE"
    bad_receipt = copy.deepcopy(a)
    bad_receipt["extra"] = 1
    assert pe.verify_chain([bad_receipt])["ok"] is False
    assert pe.facts_problems(pe.make_facts()) == []


def test_ac_aes_419(policy):
    """AC-419: 38 ported tests + no unknown field + unknown action + measured wall ns."""
    doc, digest = policy
    names = [
        name
        for name, obj in globals().items()
        if name.startswith("test_") and callable(obj)
    ]
    assert len(names) >= 40
    unknown_action = _ev(doc, digest, pe.make_facts(action_kind="TOTALLY_UNKNOWN"))
    assert unknown_action["verdict"] == "ESCALATE"
    assert unknown_action["exception_class"] == "POLICY_NOT_COVERED"
    assert unknown_action["owner_facing"] is True
    assert unknown_action["rule_id"] == "R-ESC-POLICY-NOT-COVERED"
    facts = make = pe.make_facts(action_kind="DOC_WRITE")
    assert _ev(doc, digest, facts)["verdict"] == "AUTO"
    metrics: dict = {}
    _ev(doc, digest, facts, metrics=metrics)
    assert metrics["pdp_wall_ns"] > 0
    assert metrics["table_lookup"] is True
    assert metrics["candidates_checked"] <= 8
    # malformed facts fail closed internal
    bad = pe.make_facts()
    del bad["sole_copy"]
    r = _ev(doc, digest, bad)
    assert r["verdict"] == "ESCALATE"
    assert r["owner_facing"] is False
    assert r["routing"] == "INTERNAL_REMEDIATION"
    # no unknown policy field
    bad_doc = copy.deepcopy(doc)
    bad_doc["mystery"] = 1
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad_doc)
    # mocked/tampered receipt fails closed
    forged = copy.deepcopy(unknown_action)
    forged["exception_class"] = "INTENT_CONFLICT"
    assert pe.verify_chain([forged])["ok"] is False
