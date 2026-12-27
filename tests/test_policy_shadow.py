"""WP-PP-10 shadow PDP audit-only, seed cases, calibration and differential tests."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr

AES_ROOT = Path(__file__).resolve().parents[1]
R21 = AES_ROOT / "evidence/r21/AMBP/r21"
POLICY_PATH = R21 / "policy/policy_pack.v1.0.admitted.json"
TOOL_REGISTRY = R21 / "TOOLCHAIN-REGISTRY.json"


@pytest.fixture(scope="module")
def policy():
    doc, digest = pe.load_policy(POLICY_PATH)
    return doc, digest


def _runtime_receipt(doc, digest, facts, *, mission="M-SHADOW"):
    return pe.evaluate(
        doc,
        facts,
        policy_digest=digest,
        mission_id=mission,
        task_id="T-1",
        lane_id="L-1",
        step_id="step-0",
        seq=0,
        prev_receipt_hash=pe.GENESIS_HASH,
    )


def _calibrated(doc):
    cal = copy.deepcopy(doc)
    cal["activation_model"]["tunable_thresholds"] = {
        "sample_count": 2,
        "release_cycles": 1,
        "unexplained_shadow_disagreements": 0,
    }
    cal["activation_model"]["calibration"] = {
        "status": "CALIBRATED_TEST_FIXTURE",
        "values_adopted": True,
    }
    return cal, pe.policy_digest_of(cal)


def test_wp_wp_pp_10(policy):
    doc, digest = policy
    shadow = pr.ShadowPDP(doc, digest)
    assert len(shadow.flags) == 14
    assert all(v["mode"] == "AUDIT_ONLY" and v["affects_runtime_verdict"] is False for v in shadow.flags.values())
    facts = pe.make_facts(action_kind="RESEARCH_READ")
    runtime_receipt = _runtime_receipt(doc, digest, facts)
    record = shadow.observe(facts, runtime_receipt=runtime_receipt, mission_id="M-SHADOW")
    assert record["kind"] == "AES_SHADOW_PDP_RECORD_V1"
    assert record["audit_only"] is True
    assert record["affects_runtime_verdict"] is False
    assert record["disagreement"] is False
    assert record["unexplained_disagreement"] is False
    assert record["high_severity_false_allow"] is False
    assert record["runtime_receipt_digest"] == runtime_receipt["receipt_digest"]
    assert record["decision_class"] == "DC-RESEARCH-READ"
    assert record["class_flag"]["mode"] == "AUDIT_ONLY"
    assert pr.verify_receipt_digest(record, kind="AES_SHADOW_PDP_RECORD_V1")
    # runtime verdict is untouched
    assert runtime_receipt["verdict"] == "AUTO"
    # thresholds remain null until G0 calibration -> activation predicate HOLD
    report = shadow.report()
    assert report["unexplained_disagreements"] == 0
    assert report["high_severity_false_allow"] == 0
    activation = pr.evaluate_activation(doc, report)
    assert activation["status"] == "HOLD"
    assert activation["reason"] == "ACTIVATION_THRESHOLDS_NULL_UNCALIBRATED"
    assert activation["allow_enforcement"] is False
    assert set(activation["null_thresholds"]) == {
        "sample_count",
        "release_cycles",
        "unexplained_shadow_disagreements",
    }
    assert pr.verify_receipt_digest(activation, kind="AES_SHADOW_ACTIVATION_RECEIPT_V1")
    # seed cases are unlabeled candidates from archived incidents
    seeds = pr.seed_cases()
    assert len(seeds) == 4
    assert all(s["label"] == "SEED_CANDIDATE_NOT_LABELED" for s in seeds)
    incidents = {s["incident"] for s in seeds}
    assert incidents == {
        "CMITP governance-not-run",
        "claim-before-evidence",
        "register drop",
        "chore escalation",
    }
    replay = shadow.replay_seed_cases()
    assert replay["labels_are_seed_candidates"] is True
    assert all(e["label"] == "SEED_CANDIDATE_NOT_LABELED" for e in replay["cases"])
    assert replay["activation"]["status"] == "HOLD"
    assert pr.verify_receipt_digest(replay, kind="AES_SHADOW_SEED_REPLAY_RECEIPT_V1")
    # owner-visible report
    visible = shadow.owner_visible_report()
    assert visible["samples"] == 1
    assert visible["audit_only"] is True
    assert visible["activation"]["status"] == "HOLD"

    # high-severity false-allow and unexplained disagreement accounting
    permissive = copy.deepcopy(doc)
    permissive["decision_classes"][0]["default_verdict"] = "AUTO"
    pd = pe.policy_digest_of(permissive)
    release = pe.make_facts(
        action_kind="RELEASE_PUBLISH",
        reversibility="ROLLBACK_TESTED",
        externality="OUTBOUND_COMMITMENT",
    )
    bad_runtime = _runtime_receipt(permissive, pd, release)
    assert bad_runtime["verdict"] == "AUTO"
    shadow2 = pr.ShadowPDP(doc, digest)
    rec = shadow2.observe(release, runtime_receipt=bad_runtime, mission_id="M-SHADOW")
    assert rec["disagreement"] is True
    assert rec["unexplained_disagreement"] is True
    assert rec["high_severity"] is True
    assert rec["high_severity_false_allow"] is True
    explained = shadow2.observe(
        release,
        runtime_receipt=bad_runtime,
        mission_id="M-SHADOW",
        explanation="known runtime policy version mismatch",
    )
    assert explained["disagreement"] is True
    assert explained["unexplained_disagreement"] is False
    rep2 = shadow2.report()
    assert rep2["unexplained_disagreements"] == 1
    assert rep2["high_severity_false_allow"] == 2
    assert pr.evaluate_activation(doc, rep2)["status"] == "HOLD"


def test_ac_aes_367(policy):
    doc, digest = policy
    shadow = pr.ShadowPDP(
        doc,
        digest,
        flags={"DC-RESEARCH-READ": {"enabled": True, "mode": "AUDIT_ONLY"}},
    )
    # flags are per decision class
    assert len(shadow.flags) == 14
    assert all("mode" in flag for flag in shadow.flags.values())
    assert all(flag["audit_only"] if "audit_only" in flag else flag["mode"] == "AUDIT_ONLY" for flag in shadow.flags.values())
    facts = pe.make_facts(action_kind="DOC_WRITE")
    runtime_receipt = _runtime_receipt(doc, digest, facts)
    before_verdict = runtime_receipt["verdict"]
    record = shadow.observe(facts, runtime_receipt=runtime_receipt)
    assert record["audit_only"] is True
    assert record["affects_runtime_verdict"] is False
    # runtime receipt and verdict unchanged
    assert runtime_receipt["verdict"] == before_verdict == "AUTO"
    assert shadow.flags[record["decision_class"]]["affects_runtime_verdict"] is False
    # below shadow threshold, runtime decision remains authoritative
    activation = pr.evaluate_activation(doc, shadow.report())
    assert activation["status"] == "HOLD"
    assert activation["enforcement_active"] is False
    assert activation["allow_enforcement"] is False
    # observed record is only a record, not a decision receipt
    assert record["kind"] == "AES_SHADOW_PDP_RECORD_V1"
    assert record["kind"] != "AES_POLICY_DECISION_V1"


def test_ac_aes_368(policy):
    registry = json.loads(TOOL_REGISTRY.read_text(encoding="utf-8-sig"))
    by_id = {t.get("id"): t for t in registry["tools"]}
    for tid in ("policy-opa", "policy-cedar", "policy-cedarpy"):
        assert by_id[tid]["disposition"] == "SUPPORT_ONLY"
        assert "no runtime dependency" in by_id[tid]["acceptance"]
    for tid, reason_token in (
        ("policy-openfga", "no resident service"),
        ("policy-gatekeeper", "no Kubernetes"),
    ):
        assert by_id[tid]["disposition"] == "REJECTED"
        assert reason_token in by_id[tid]["anti_degradation_rule"]
    # runtime dependency check: 0 hits in AES runtime source + pyproject
    sources = {
        str(p.name): p.read_text(encoding="utf-8")
        for p in [
            AES_ROOT / "src/aes/r21/policy_engine.py",
            AES_ROOT / "src/aes/r21/policy_runtime.py",
            AES_ROOT / "pyproject.toml",
        ]
    }
    scan = pr.require_policy_dependency_free(sources)
    assert scan["clean"] is True and scan["hits"] == [] and scan["runtime_dependency"] is False
    assert pr.verify_receipt_digest(scan, kind="AES_POLICY_DEPENDENCY_SCAN_RECEIPT_V1")
    # a real import of the optional engine would be caught
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.require_policy_dependency_free({"bad.py": "import opa\nfrom cedar import x\n"})
    assert exc.value.code == "POLICY_RUNTIME_DEPENDENCY_FOUND"


def test_ac_aes_369(policy):
    doc, digest = policy
    cases = [
        {"case_id": "c1", "facts": pe.make_facts(action_kind="RESEARCH_READ"), "runtime_verdict": "AUTO"},
        {"case_id": "c2", "facts": pe.make_facts(action_kind="GIT_FORCE_PUSH"), "runtime_verdict": "FORBID"},
    ]
    # missing engine -> NOT_RUN, never blocks runtime nor fakes PASS
    missing = pr.run_differential(None, doc, cases, policy_digest=digest)
    assert missing["status"] == "NOT_RUN"
    assert missing["reason"] == "ENGINE_MISSING"
    assert missing["pass"] is False
    assert missing["acceptance_pass"] is False
    assert missing["blocks_runtime"] is False
    # version mismatch -> INSUFFICIENT
    adapter = pr.DifferentialEngine(
        "opa",
        "0.1.0",
        lambda policy, facts: pe.evaluate(
            policy, facts, policy_digest=digest, mission_id="M-DIFF", seq=0
        )["verdict"],
    )
    mismatch_ver = pr.run_differential(
        adapter, doc, cases, policy_digest=digest, required_version="9.9.9"
    )
    assert mismatch_ver["status"] == "INSUFFICIENT"
    assert mismatch_ver["pass"] is False
    assert mismatch_ver["blocks_runtime"] is False
    # crash -> NOT_RUN / INSUFFICIENT
    def crash(policy, facts):
        raise RuntimeError("engine crash")

    crashed = pr.run_differential(
        pr.DifferentialEngine("cedar", "1.0.0", crash),
        doc,
        cases,
        policy_digest=digest,
        required_version="1.0.0",
    )
    assert crashed["status"] in ("NOT_RUN", "INSUFFICIENT")
    assert crashed["pass"] is False
    assert crashed["blocks_runtime"] is False
    assert crashed["acceptance_pass"] is False
    # mismatch -> fail-closed for CI/shadow but not a runtime block
    diffs = pr.run_differential(
        pr.DifferentialEngine("opa", "0.1.0", lambda p, f: "ESCALATE"),
        doc,
        cases,
        policy_digest=digest,
        required_version="0.1.0",
    )
    assert diffs["status"] == "MISMATCH"
    assert diffs["fail_closed"] is True
    assert diffs["pass"] is False
    assert diffs["acceptance_pass"] is False
    assert diffs["blocks_runtime"] is False
    assert len(diffs["mismatches"]) == 2
    # match -> differential_match only, never acceptance PASS
    match = pr.run_differential(adapter, doc, cases, policy_digest=digest, required_version="0.1.0")
    assert match["status"] == "MATCH"
    assert match["differential_match"] is True
    assert match["acceptance_pass"] is False
    assert match["runtime_dependency"] is False
    assert match["ci_shadow_only"] is True
    # plenty of matching cases
    assert match["checked"] == 2
    # differential engine is CI/shadow only, not a runtime mode
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.run_differential(adapter, doc, cases, policy_digest=digest, mode="RUNTIME")
    assert exc.value.code == "DIFFERENTIAL_RUNTIME_MODE_FORBIDDEN"


def test_ac_aes_427(policy):
    doc, digest = policy
    # activation thresholds remain null until G0 calibration
    act_policy = doc["activation_model"]
    assert act_policy["tunable_thresholds"] == {
        "sample_count": None,
        "release_cycles": None,
        "unexplained_shadow_disagreements": None,
    }
    assert act_policy["calibration"]["values_adopted"] is False
    assert act_policy["fixed_safety_invariants"]["high_severity_false_allow"] == 0
    assert act_policy["fixed_safety_invariants"]["unexplained_shadow_disagreement"] == 0
    # owner-visible report and uncalibrated predicate HOLD
    shadow = pr.ShadowPDP(doc, digest)
    facts = pe.make_facts(action_kind="RESEARCH_READ")
    shadow.observe(facts, runtime_receipt=_runtime_receipt(doc, digest, facts))
    report = shadow.report()
    assert report["owner_visible"] is True
    visible = shadow.owner_visible_report()
    assert visible["activation"]["status"] == "HOLD"
    assert visible["activation"]["reason"] == "ACTIVATION_THRESHOLDS_NULL_UNCALIBRATED"
    # calibrated thresholds -> eligible only with 0 unexplained, 0 high-severity false allow
    cal, _ = _calibrated(doc)
    good_report = {
        "samples": 5,
        "unexplained_disagreements": 0,
        "high_severity_false_allow": 0,
        "high_severity_false_negative": 0,
        "historical_high_risk_replay_percent": 100,
        "release_cycles": 2,
    }
    eligible = pr.evaluate_activation(cal, good_report)
    assert eligible["status"] == "ENFORCEMENT_ELIGIBLE"
    assert eligible["allow_enforcement"] is True
    assert eligible["enforcement_active"] is False
    # high severity false allow -> HOLD
    bad_allow = dict(good_report, high_severity_false_allow=1)
    assert pr.evaluate_activation(cal, bad_allow)["status"] == "HOLD"
    assert "SAFETY_INVARIANT_VIOLATED" in pr.evaluate_activation(cal, bad_allow)["reason"]
    # unexplained disagreement -> HOLD
    bad_disagree = dict(good_report, unexplained_disagreements=1)
    res = pr.evaluate_activation(cal, bad_disagree)
    assert res["status"] == "HOLD"
    assert "SAFETY_INVARIANT_VIOLATED" in res["reason"]
    # below sample/cycle thresholds -> HOLD
    below = dict(good_report, samples=1, release_cycles=0)
    res2 = pr.evaluate_activation(cal, below)
    assert res2["status"] == "HOLD"
    assert "CALIBRATED_THRESHOLD_NOT_MET" in res2["reason"]
    # seeds from archived incidents, labeled SEED_CANDIDATE_NOT_LABELED
    replay = shadow.replay_seed_cases()
    labels = {e["label"] for e in replay["cases"]}
    assert labels == {"SEED_CANDIDATE_NOT_LABELED"}
    assert replay["activation"]["status"] == "HOLD"
    # tampered runtime receipt fails closed in shadow observe
    bad_receipt = copy.deepcopy(_runtime_receipt(doc, digest, facts))
    bad_receipt["verdict"] = "FORBID"
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        shadow.observe(facts, runtime_receipt=bad_receipt)
    assert exc.value.code == "SHADOW_RUNTIME_RECEIPT_INVALID"
