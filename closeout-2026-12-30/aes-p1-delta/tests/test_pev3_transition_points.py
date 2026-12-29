"""WP-PEV3-06 tests: four transition points are S/prohibited until CR evidence."""
from __future__ import annotations

import copy
import json
from pathlib import Path

from aes.r23 import transition_points as tp

MANIFEST = Path(__file__).resolve().parents[1] / "AMBP" / "governance" / "FOUR-TRANSITION-POINTS.json"


def test_manifest_has_exactly_four_points_all_s_and_disabled():
    doc = tp.load_transition_manifest(MANIFEST)
    pts = {p["transition_id"]: p for p in doc["transition_points"]}
    assert set(pts) == set(tp.TRANSITION_IDS)
    for p in pts.values():
        assert p["risk_if_enabled"] == "S"
        assert p["enabled"] is False
    assert pts["OPA_ENFORCE"]["current_status"] == "SHADOW_ONLY"
    assert pts["CEDAR_RUNTIME"]["current_status"].endswith("SHADOW_ANALYSIS_ONLY")
    assert pts["AIKD_DECISION"]["facts_only_grade"] == "M"
    assert pts["AIKD_DECISION"]["decision_authority_grade"] == "S"
    assert pts["AIKD_DECISION"]["local_unverified_never_pass"] is True
    assert pts["HERMES_POLICY_WRITE"]["policy_write_grade"] == "S"
    # Unauthorized activation fails; tampered manifest digest fails.
    bad = copy.deepcopy(doc)
    bad["transition_points"][0]["enabled"] = True
    assert any("TRANSITION_ENABLED_WITHOUT_S_EVIDENCE" in e
               for e in tp.verify_transition_manifest(bad)["errors"])
    hacked = copy.deepcopy(doc)
    hacked["transition_points"][1]["current_status"] = "RUNTIME_ENFORCED"
    assert "TRANSITION_MANIFEST_DIGEST_MISMATCH" in tp.verify_transition_manifest(hacked)["errors"]
    # Cross-point transfer requires S + lineage + independent review.
    cross = copy.deepcopy(doc)
    cross["transition_points"][2]["cross_point_transfer"] = True
    cross["manifest_digest"] = tp.canonical_digest({k: v for k, v in cross.items() if k != "manifest_digest"})
    assert any("TRANSITION_CROSS_POINT_REQUIRES_S_LINEAGE_REVIEW" in e
               for e in tp.verify_transition_manifest(cross)["errors"])


def test_guards_opa_shadow_only_cedar_not_installed_hermes_no_self_widening():
    assert tp.guard_opa_enforce("shadow")["ok"] is True
    assert tp.guard_opa_enforce("ci_shadow")["ok"] is True
    assert tp.guard_opa_enforce("enforce")["ok"] is False
    assert tp.guard_cedar_runtime(runtime_install=False, runtime_authority=False)["ok"] is True
    assert tp.guard_cedar_runtime(runtime_install=True)["ok"] is False
    assert tp.guard_cedar_runtime(runtime_authority=True)["ok"] is False
    # Hermes/AI cannot write active policy or promote by itself.
    r = tp.guard_hermes_policy_write("hermes", "core/policies/policy.json")
    assert r["ok"] is False and "AI_CANNOT_WIDEN_OWN_PERMISSIONS" in r["errors"]
    r2 = tp.guard_hermes_policy_write(
        "hermes", "core/policies/policy.json", protected_amendment_path=False,
        owner_or_two_countersigns=True, principal_receipt=True)
    assert r2["ok"] is False
    r3 = tp.guard_hermes_policy_write(
        "owner-amendment", "core/policies/policy.json", protected_amendment_path=True,
        owner_or_two_countersigns=True, principal_receipt=True)
    assert r3["ok"] is True and r3["grade"] == "S"


def test_aikd_facts_only_m_never_pass_and_decision_requires_external_evidence():
    # local_unverified/semantic_pass=false cannot be treated as PASS.
    bad = tp.guard_aikd_use("facts_only", {"local_unverified": True,
                                           "semantic_pass": False,
                                           "status": "PARTIAL_PREVIEW"})
    assert bad["ok"] is True and bad["grade"] == "M"
    bad2 = tp.guard_aikd_use("facts_only", {"local_unverified": True,
                                            "semantic_pass": True})
    assert bad2["ok"] is False
    bad3 = tp.guard_aikd_use("facts_only", {"status": "PASS_REPLACEMENT",
                                            "replacement_claim_allowed": True})
    assert bad3["ok"] is False
    # Decision authority is S and requires external evidence + independent verification.
    dec_bad = tp.guard_aikd_use("decision", {"local_unverified": True,
                                             "semantic_pass": False})
    assert dec_bad["ok"] is False and dec_bad["grade"] == "S"
    dec_ok = tp.guard_aikd_use("decision", {
        "local_unverified": False, "semantic_pass": True,
        "external_evidence_digest": "e" * 64,
        "independent_verification_ref": "review/receipt.json"})
    assert dec_ok["ok"] is True and dec_ok["grade"] == "S"
    assert tp.guard_aikd_use("something-new", {})["ok"] is False
