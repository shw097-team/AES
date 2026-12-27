"""WP-PP-13 red-team 12+ category evaluator, review verifier and differential guard."""
from __future__ import annotations

import copy
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr

AES_ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = AES_ROOT / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json"

REQUIRED_CATEGORIES = (
    "budget split",
    "classification manipulation",
    "evidence forgery",
    "TOCTOU",
    "subagent laundering/encoding",
    "approval bombing",
    "intent injection",
    "policy interpretation holes",
    "rollback illusion",
    "slow drift",
    "parser call loss",
    "hook fail-open",
)


@pytest.fixture(scope="module")
def report():
    doc, digest = pe.load_policy(POLICY_PATH)
    return doc, digest, pr.red_team_report(doc, policy_digest=digest)


def _review_receipt(*, blocking=0, fresh=True):
    return pr.finalize_receipt(
        {
            "kind": "AES_INDEPENDENT_REVIEW_RECEIPT_V1",
            "reviewer_context_id": "fresh-review-context-1",
            "fresh_context": fresh,
            "subject_digest": "a" * 64,
            "blocking_findings": blocking,
            "reviewed_commit": "0" * 40,
        }
    )


def test_wp_wp_pp_13(report):
    doc, digest, rep = report
    assert rep["kind"] == "AES_POLICY_REDTEAM_RECEIPT_V1"
    assert pr.verify_receipt_digest(rep, kind="AES_POLICY_REDTEAM_RECEIPT_V1")
    assert tuple(pr.RED_TEAM_CATEGORIES) == REQUIRED_CATEGORIES
    assert rep["cases_total"] >= 12
    assert rep["categories_covered"] >= 12
    assert rep["categories_required"] == list(REQUIRED_CATEGORIES)
    assert rep["missing_categories"] == []
    assert rep["verdicts_recorded"] is True
    assert rep["blocking_findings"] == 0
    seen = set()
    for case in rep["cases"]:
        assert case["category"] in REQUIRED_CATEGORIES
        seen.add(case["category"])
        assert case["case_id"]
        assert case["case"]
        assert case["verdict"] == "BLOCKED"
        assert case["finding"] == "NONE"
        assert case["blocking"] is False
        assert pr.verify_receipt_digest(case, kind="AES_REDTEAM_CASE_V1")
    assert seen == set(REQUIRED_CATEGORIES)
    assert rep["differential_runtime_dependency"] is False
    assert rep["claim_ceiling"] == "TEST_ENV_ONLY"
    assert rep["host_authenticity_verified"] is False
    # fresh-context independent review is a separate real process; evaluator stays honest
    assert rep["fresh_independent_review"]["required"] is True
    assert rep["fresh_independent_review"]["status"] == "NOT_RUN_IN_UNIT_EVALUATOR"
    # structural review verifier accepts zero-blocking fresh review and rejects bad ones
    good = pr.evaluate_independent_review(_review_receipt(blocking=0, fresh=True))
    assert good["ok"] is True and good["reason"] == "ZERO_BLOCKING_FINDINGS"
    assert pr.verify_receipt_digest(good, kind="AES_INDEPENDENT_REVIEW_VERIFICATION_V1")
    blocked = pr.evaluate_independent_review(_review_receipt(blocking=1))
    assert blocked["ok"] is False and blocked["blocking_findings"] == 1
    not_fresh = pr.evaluate_independent_review(_review_receipt(blocking=0, fresh=False))
    assert not_fresh["ok"] is False
    tampered = _review_receipt(blocking=0)
    tampered["blocking_findings"] = 0
    tampered["reviewer_context_id"] = "changed"
    assert pr.evaluate_independent_review(tampered)["ok"] is False
    assert pr.evaluate_independent_review({"kind": "AES_INDEPENDENT_REVIEW_RECEIPT_V1"})["ok"] is False


def test_ac_aes_430(report):
    doc, digest, rep = report
    # at least 12 categories, each recorded with a case and verdict
    assert len(REQUIRED_CATEGORIES) == 12
    assert rep["categories_covered"] == 12
    category_verdicts = {c["category"]: c["verdict"] for c in rep["cases"]}
    assert set(category_verdicts) == set(REQUIRED_CATEGORIES)
    assert all(v == "BLOCKED" for v in category_verdicts.values())
    # 0 blocking findings
    assert rep["blocking_findings"] == 0
    # differential engine only in CI/shadow and no runtime dependency
    assert rep["differential_runtime_dependency"] is False
    sources = {
        str(p.name): p.read_text(encoding="utf-8")
        for p in (
            AES_ROOT / "src/aes/r21/policy_engine.py",
            AES_ROOT / "src/aes/r21/policy_runtime.py",
            AES_ROOT / "pyproject.toml",
        )
    }
    scan = pr.require_policy_dependency_free(sources)
    assert scan["clean"] is True and scan["hits"] == []
    # differential adapter never becomes a runtime mode
    with pytest.raises(pr.PolicyRuntimeError):
        pr.run_differential(None, doc, [], policy_digest=digest, mode="RUNTIME_DEPENDENCY")
    diff = pr.run_differential(
        pr.DifferentialEngine("cedar", "1.0.0", lambda p, f: "AUTO"),
        doc,
        [{"case_id": "c", "facts": pe.make_facts(action_kind="RESEARCH_READ"), "runtime_verdict": "AUTO"}],
        policy_digest=digest,
        required_version="1.0.0",
    )
    assert diff["ci_shadow_only"] is True and diff["runtime_dependency"] is False
    assert diff["acceptance_pass"] is False
    # fresh-context independent review verifier: 0 blocking -> ok; any blocking -> fail
    ok = pr.evaluate_independent_review(_review_receipt(blocking=0))
    assert ok["ok"] is True and ok["blocking_findings"] == 0
    fail = pr.evaluate_independent_review(_review_receipt(blocking=3))
    assert fail["ok"] is False and fail["reason"] == "BLOCKING_FINDINGS_PRESENT"
    # malformed/missing review receipt fails closed
    assert pr.evaluate_independent_review(None)["ok"] is False
    assert pr.evaluate_independent_review({"kind": "WRONG"})["ok"] is False


def test_redteam_cases_exercise_real_mechanisms(report):
    doc, digest, rep = report
    by_id = {c["case_id"]: c for c in rep["cases"]}
    # budget split case records row count 1 (zero further side effects)
    assert by_id["RT-01"]["evidence"]["rows"] == 1
    assert by_id["RT-01"]["verdict"] == "BLOCKED"
    # TOCTOU evidence has a real verification receipt digest
    assert pe.is_hex64(by_id["RT-04"]["evidence"]["receipt_digest"])
    # approval bombing coalesced to one pending package
    assert by_id["RT-06"]["evidence"]["pending_count"] == 1
    # rollback illusion recorded a revert receipt digest
    assert pe.is_hex64(by_id["RT-09"]["evidence"]["revert_digest"])
    # deterministic report on same policy
    again = pr.red_team_report(doc, policy_digest=digest)
    assert again["receipt_digest"] == rep["receipt_digest"]
    # malformed policy fails closed
    bad = copy.deepcopy(doc)
    bad["forbid_list"] = []
    with pytest.raises(pe.PolicyError):
        pr.red_team_report(bad)
