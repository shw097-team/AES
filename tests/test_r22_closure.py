"""AMBP r22 construction-closure regression tests (new additive baseline)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from aes import full_scope

ROOT = Path(__file__).resolve().parents[1]
R22 = ROOT / "evidence/r22/AMBP/r22"
R21 = ROOT / "evidence/r21/AMBP/r21"


def _canonical_digest(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def test_r22_self_check_preserves_historical_subject_and_receipt_digest():
    """r22 is sealed historical evidence; r23 is an additive revision.

    The r22 receipt must keep its historical subject/PA-gate pins and remain
    internally digest-valid.  It is intentionally no longer compared to the
    mutable r23 worktree, whose current closure is owned by the r23 validator.
    """
    sc = json.loads((R22 / "R22-SELF-CHECK.json").read_text(encoding="utf-8"))
    assert sc["kind"] == "AES_AMBP_R22_SELF_CHECK"
    assert sc["ok"] is True and sc["errors"] == []
    results = json.loads((R22 / "evidence/R22-PYTEST-RESULTS.json").read_text(encoding="utf-8"))
    assert sc["counts"] == {
        "wps_done": 43, "new_acs_passed": 126, "inherited_acs": 315,
        "gates_done": 7, "dag_done": 288,
        "test_nodes": results["result_count"],
    }
    assert sc["r22_scope_digest"]
    assert sc["implementation_map_digest"]
    assert sc["private_eval_receipt_digest"] == json.loads(
        (R22 / "evidence/R22-PRIVATE-EVAL-RECEIPT.json").read_text(encoding="utf-8"))["digest"]
    assert sc["pa_policy_gate_sha256"] == (
        "deb49dde189d1c2b69ae1a9440cef364fc5bae96d7692f2abb83aaa1fdae14ba"
    )
    body = {k: v for k, v in sc.items() if k != "receipt_digest"}
    assert sc["receipt_digest"] == _canonical_digest(body)
    assert sc["candidate_subject_digest"] == (
        "968106fce5a8ea4cdfac1d16aa623397c70895fd816a728210ff1f8ebad84686"
    )
    assert sc["candidate_subject_file_count"] == 976

    rc = json.loads((R22 / "evidence/R22-CONSTRUCTION-RECEIPT.json").read_text(encoding="utf-8"))
    rc_body = {k: v for k, v in rc.items() if k != "receipt_digest"}
    assert rc["receipt_digest"] == _canonical_digest(rc_body)
    assert rc["status"] == "ALL_43_WPS_IMPLEMENTED_AND_TESTED"
    assert rc["candidate_subject_digest"] == sc["candidate_subject_digest"]
    assert rc["claim_ceiling"] == "TEST_ENV_ONLY"
    assert rc["host_authenticity_verified"] is False


def test_r22_all_wp_and_ac_nodes_present_in_test_receipt():
    results = json.loads((R22 / "evidence/R22-PYTEST-RESULTS.json").read_text(encoding="utf-8"))
    assert results["ok"] is True
    assert results["wp_nodes_expected"] == 43
    assert results["ac_nodes_expected"] == 126
    assert not results["wp_nodes_missing"] and not results["wp_nodes_not_passed"]
    assert not results["ac_nodes_missing"] and not results["ac_nodes_not_passed"]
    by_node = {r["nodeid"]: r["outcome"] for r in results["results"]}
    assert sum(1 for k, v in by_node.items() if "::test_wp_wp_" in k and v == "PASSED") >= 43
    assert results["aes_exit_code"] == 0 and results["pa_exit_code"] == 0


def test_r22_preserves_sealed_r21_and_r20_pins():
    from aes.r21 import convergence
    assert convergence.tree_digest(
        R21,
        excluded_names={
            "MIRROR-SYNC.json", "R21-SELF-CHECK.json",
            "R21-NEGATIVE-TESTS.json", "R21-INDEPENDENT-REVIEW.json",
        },
    ) == "cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a"
    assert convergence.tree_digest(
        ROOT / "AMBP/r20",
        excluded_names={
            "MIRROR-SYNC.json", "R20-SELF-CHECK.json",
            "R20-NEGATIVE-TESTS.json", "R20-INDEPENDENT-REVIEW.json",
        },
    ) == "988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053"
