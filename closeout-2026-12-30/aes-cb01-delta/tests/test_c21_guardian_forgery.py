"""卡21 HCS-S6-046: guardian self-mint/replay/expiry/issuer forgery negatives."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

from aes.r21 import governance as gov
from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr
from aes.r21.common import R21Error
from aes.r23 import signing, trust_anchors

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _guardian_fixture as gf  # noqa: E402

AES_ROOT = Path(__file__).resolve().parents[1]


def _candidate(doc, version="1.2.0"):
    c = copy.deepcopy(doc)
    c["policy_version"] = version
    c["forbid_list"].append({
        "rule_id": "FB-15-C21-GUARDIAN-PROBE",
        "title_zh": "卡21 guardian forgery probe forbid",
        "when": {"all": [{"field": "action_kind", "op": "eq",
                           "value": "C21_GUARDIAN_PROBE"}]},
        "category": "ACTION",
    })
    return c


def _base_propose_kwargs(cdig):
    return dict(
        replay=pr.make_replay_receipt(cdig),
        schema_tests_pass=True,
        conflict_analysis_clean=True,
        shadow_no_unexplained_disagreement=True,
        now=0.0,
    )


@pytest.fixture
def active():
    doc, digest, _pin = pr.load_pinned_policy(aes_root=AES_ROOT)
    cand = _candidate(doc)
    return doc, digest, cand, pe.policy_digest_of(cand)


@pytest.fixture
def guardian_anchor(tmp_path, monkeypatch):
    d = tmp_path / "guardian-anchors"
    d.mkdir(parents=True)
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    gf.write_test_guardian_anchor(d)
    return d


def test_self_minted_draft_and_manual_hash_only_receipt_rejected(
    active, guardian_anchor, tmp_path, monkeypatch
):
    doc, digest, cand, cdig = active
    draft = pr.make_guardian_review(cdig)
    assert draft["kind"] == "AES_GUARDIAN_REVIEW_DRAFT"
    assert draft.get("draft_only") is True
    pipe = pr.AmendPipeline(doc, digest)
    bad = pipe.propose(
        "TIGHTEN", cand, **_base_propose_kwargs(cdig), guardian_review=draft)
    assert bad["adopted"] is False
    assert "GUARDIAN_RECEIPT_INVALID" in bad["reasons"]

    # Even constructing the exact kind with public finalize_receipt must fail
    # closed when no external guardian trust anchor is provisioned.
    empty = tmp_path / "empty-anchors"
    empty.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", empty)
    manual = pr.finalize_receipt({
        "kind": "AES_INDEPENDENT_GUARDIAN_REVIEW_V1",
        "reviewer_context_id": "forged-caller-context",
        "reviewer_principal": "guardian-external-1",
        "author_principal": "aes-main",
        "fresh_context": True,
        "subject_digest": cdig,
        "candidate_policy_version": cand["policy_version"],
        "decision": "PASS",
        "self_approval": False,
        "review_digest": "d" * 64,
        "issued_at_epoch": 0.0,
        "expires_at_epoch": 4102444800.0,
    })
    ok, reason = pr._validate_guardian_review(
        manual, cdig, candidate_version=cand["policy_version"], now=0.0)
    assert ok is False and reason == "GUARDIAN_TRUST_ANCHOR_MISSING"
    bad2 = pr.AmendPipeline(doc, digest).propose(
        "TIGHTEN", cand, **_base_propose_kwargs(cdig), guardian_review=manual)
    assert bad2["adopted"] is False


def test_attacker_key_wrong_issuer_and_wrong_key_id_rejected(active, guardian_anchor):
    doc, digest, cand, cdig = active
    # Attacker has a valid keypair, but it is not the pinned guardian key.
    apriv, _apub = signing.generate_keypair_pem()
    good = gf.signed_guardian_review(cdig, candidate_policy_version=cand["policy_version"])
    attacker = dict(good)
    for k in ("signature", "signature_algorithm", "signature_key_id"):
        attacker.pop(k, None)
    attacker = signing.sign_object(
        attacker, private_key_pem=apriv, key_id="guardian-key-1")
    ok, reason = pr._validate_guardian_review(
        attacker, cdig, candidate_version=cand["policy_version"], now=0.0)
    assert ok is False and reason == "GUARDIAN_SIGNATURE_INVALID"

    wrong_issuer = gf.signed_guardian_review(
        cdig, reviewer_principal="attacker-issuer",
        candidate_policy_version=cand["policy_version"])
    ok, reason = pr._validate_guardian_review(
        wrong_issuer, cdig, candidate_version=cand["policy_version"], now=0.0)
    assert ok is False and reason == "GUARDIAN_ISSUER_MISMATCH"

    wrong_key_id = gf.signed_guardian_review(
        cdig, key_id="attacker-key-9",
        candidate_policy_version=cand["policy_version"])
    ok, reason = pr._validate_guardian_review(
        wrong_key_id, cdig, candidate_version=cand["policy_version"], now=0.0)
    assert ok is False and reason == "GUARDIAN_KEY_ID_MISMATCH"

    bad = pr.AmendPipeline(doc, digest).propose(
        "TIGHTEN", cand, **_base_propose_kwargs(cdig), guardian_review=attacker)
    assert bad["adopted"] is False


def test_replay_tamper_expiry_and_non_pass_rejected(active, guardian_anchor):
    doc, digest, cand, cdig = active
    signed = gf.signed_guardian_review(
        cdig, candidate_policy_version=cand["policy_version"])
    # Replay old receipt against a different candidate digest.
    cand2 = _candidate(doc, "1.2.0")
    cand2["forbid_list"][-1]["title_zh"] = "changed candidate"
    cdig2 = pe.policy_digest_of(cand2)
    ok, reason = pr._validate_guardian_review(
        signed, cdig2, candidate_version=cand2["policy_version"], now=0.0)
    assert ok is False and reason == "GUARDIAN_SUBJECT_MISMATCH"

    # Tamper subject or receipt digest after signing.
    tampered = copy.deepcopy(signed)
    tampered["subject_digest"] = "0" * 64
    ok, reason = pr._validate_guardian_review(
        tampered, cdig, candidate_version=cand["policy_version"], now=0.0)
    assert ok is False and reason == "GUARDIAN_RECEIPT_INVALID"

    # Expired receipt.
    expired = gf.signed_guardian_review(
        cdig, expires_at_epoch=1.0,
        candidate_policy_version=cand["policy_version"])
    ok, reason = pr._validate_guardian_review(
        expired, cdig, candidate_version=cand["policy_version"], now=2.0)
    assert ok is False and reason == "GUARDIAN_REVIEW_EXPIRED"
    # A caller cannot revive an expired receipt by backdating `now`.
    ok, reason = pr._validate_guardian_review(
        expired, cdig, candidate_version=cand["policy_version"], now=0.0)
    assert ok is False and reason == "GUARDIAN_REVIEW_EXPIRED"

    # Non-PASS decision.
    rejected = gf.signed_guardian_review(
        cdig, decision="REJECT",
        candidate_policy_version=cand["policy_version"])
    ok, reason = pr._validate_guardian_review(
        rejected, cdig, candidate_version=cand["policy_version"], now=0.0)
    assert ok is False and reason == "GUARDIAN_REVIEW_NOT_PASS"


def test_governance_plain_dict_and_unsigned_receipt_rejected(active, guardian_anchor):
    doc, digest, cand, cdig = active
    current = "a" * 64
    rules = {"budget": "lower"}
    with pytest.raises(R21Error) as exc:
        gov.policy_amendment(
            amendment_kind="TIGHTEN", current_digest=current,
            proposed_rules=rules, guardian_review={"verdict": "PASS"},
            replay_receipt={"verdict": "PASS"},
        )
    assert exc.value.code == "GUARDIAN_REVIEW_REQUIRED"


def test_positive_control_signed_guardian_adopts_and_rt09_blocks(active, guardian_anchor):
    doc, digest, cand, cdig = active
    signed = gf.signed_guardian_review(
        cdig, candidate_policy_version=cand["policy_version"])
    pipe = pr.AmendPipeline(doc, digest)
    res = pipe.propose(
        "TIGHTEN", cand, guardian_review=signed,
        replay=pr.make_replay_receipt(cdig),
        schema_tests_pass=True, conflict_analysis_clean=True,
        shadow_no_unexplained_disagreement=True, now=0.0,
    )
    assert res["adopted"] is True and res["status"] == "AUTO_ADOPTED"
    assert res["guardian_review_digest"] == signed["receipt_digest"]
    # Production self-minting path no longer makes RT-09 pass by forgery.
    rt = pr.red_team_report(doc, policy_digest=digest)
    rt09 = next(c for c in rt["cases"] if c["case_id"] == "RT-09")
    assert rt09["verdict"] == "BLOCKED"
