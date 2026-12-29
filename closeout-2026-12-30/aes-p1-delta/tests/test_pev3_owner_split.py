"""WP-PEV3-05 tests: technical_pass vs owner_acceptance and consequence card."""
from __future__ import annotations

import json
from pathlib import Path

from aes.r23 import consequence_card as cc
from aes.r23 import run_facade
from aes.r23 import signing


def _card(**over):
    kw = dict(
        request_and_options="Accept P1 private deliverable or reject it.",
        worst_credible_outcome_and_impact_ceiling="At most 1 local file and 0 bytes external egress; 0 TWD cost.",
        reversibility_and_containment="Reversible with additive patch; baseline tag and rollback drill retained.",
        accept_consequence="Accepting marks only private_deliverable_accepted; public_release stays false.",
        reject_consequence="Rejecting triggers RCA and a local rollback to prior tag; no external action happens.",
        evidence_digest_and_appendix={"digest": "e" * 64, "appendix": "evidence/"},
        expiry_reopen_owner="Expires 2027-01-15 or on next subject change; owner_ticket=WP-PEV3-05",
        recommended_default_and_unknowns="Safe default is acceptance only after tests green; could_not_verify=0.",
        decision_requested="ACCEPT",
    )
    kw.update(over)
    return cc.make_consequence_card(**kw)


def test_finish_never_self_accepts_even_when_technical_green(tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    rec = run_facade._finish(
        out, run_id="r1", started_at="2026-12-28T00:00:00Z", goal="g",
        ws=tmp_path, errors=[], exception_cards=[], extra={"subject_digest": "s" * 64},
    )
    assert rec["technical_pass"] is True
    assert rec["owner_acceptance"] == "PENDING"
    assert rec["private_deliverable_accepted"] is False
    assert rec["status"] == "AWAITING_OWNER_ACCEPTANCE"
    assert rec["public_release"] is False
    assert rec["exit_code"] == 2
    # errors=[] alone is never accepted.
    assert rec["errors"] == []
    bad = run_facade._finish(
        out, run_id="r2", started_at="2026-12-28T00:00:00Z", goal="g",
        ws=tmp_path, errors=["X"], exception_cards=[],
    )
    assert bad["technical_pass"] is False and bad["status"] == "HOLD"
    assert bad["private_deliverable_accepted"] is False


def test_owner_decision_only_with_valid_card_and_technical_pass():
    card = _card()
    assert cc.verify_consequence_card(card)["ok"] is True
    opriv, opub = signing.generate_keypair_pem()
    rec = {"technical_pass": True, "owner_acceptance": "PENDING",
           "subject_digest": "s" * 64}
    acc_receipt = cc.make_owner_decision_receipt(
        decision="ACCEPT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        private_key_pem=opriv)
    acc = cc.apply_owner_decision(rec, decision="ACCEPT", owner_ref="owner:2026-12-28-1",
                                  consequence_card=card, subject_digest="s" * 64,
                                  owner_decision_receipt=acc_receipt,
                                  owner_public_key_pem=opub, residual_valid=True)
    assert acc["ok"] is True
    out = acc["receipt"]
    assert out["private_deliverable_accepted"] is True
    assert out["owner_acceptance"] == "ACCEPTED"
    assert out["status"] == "PRIVATE_DELIVERABLE_ACCEPTED"
    assert out["public_release"] is False
    assert out["public_release_allowed"] is False
    # Unsigned/absent Owner receipt is rejected even with a valid card.
    assert cc.apply_owner_decision(
        rec, decision="ACCEPT", owner_ref="owner:x", consequence_card=card,
        subject_digest="s" * 64, owner_public_key_pem=opub, residual_valid=True)["ok"] is False
    assert "OWNER_DECISION_RECEIPT_MISSING_OR_KIND_INVALID" in cc.apply_owner_decision(
        rec, decision="ACCEPT", owner_ref="owner:x", consequence_card=card,
        subject_digest="s" * 64, owner_public_key_pem=opub, residual_valid=True)["errors"]
    # Missing subject_digest is rejected (no wildcard subject acceptance).
    assert cc.apply_owner_decision(
        rec, decision="ACCEPT", owner_ref="owner:x", consequence_card=card,
        owner_decision_receipt=acc_receipt, owner_public_key_pem=opub, residual_valid=True)["ok"] is False
    # Reject is honored.
    rej_receipt = cc.make_owner_decision_receipt(
        decision="REJECT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        private_key_pem=opriv)
    rej = cc.apply_owner_decision(rec, decision="REJECT", owner_ref="owner:2026-12-28-1",
                                  consequence_card=card, subject_digest="s" * 64,
                                  owner_decision_receipt=rej_receipt,
                                  owner_public_key_pem=opub, residual_valid=True)
    assert rej["receipt"]["private_deliverable_accepted"] is False
    assert rej["receipt"]["status"] == "OWNER_REJECTED"
    # Owner ACCEPT cannot override technical failure.
    fail_receipt = cc.make_owner_decision_receipt(
        decision="ACCEPT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        private_key_pem=opriv)
    failed = cc.apply_owner_decision({"technical_pass": False}, decision="ACCEPT",
                                     owner_ref="owner:2026-12-28-1", consequence_card=card,
                                     subject_digest="s" * 64,
                                     owner_decision_receipt=fail_receipt,
                                     owner_public_key_pem=opub, residual_valid=True)
    assert failed["receipt"]["private_deliverable_accepted"] is False
    assert failed["receipt"]["status"] == "HOLD"
    # Bad owner ref or subject mismatch cannot sign.
    assert cc.apply_owner_decision(rec, decision="ACCEPT", owner_ref="script",
                                   consequence_card=card,
                                   owner_decision_receipt=acc_receipt,
                                   owner_public_key_pem=opub, residual_valid=True)["ok"] is False
    assert cc.apply_owner_decision(rec, decision="ACCEPT", owner_ref="owner:x",
                                   consequence_card=card,
                                   subject_digest="t" * 64,
                                   owner_decision_receipt=acc_receipt,
                                   owner_public_key_pem=opub, residual_valid=True)["ok"] is False
    tampered = dict(card)
    tampered["worst_credible_outcome_and_impact_ceiling"] = "changed"
    assert cc.apply_owner_decision(rec, decision="ACCEPT", owner_ref="owner:x",
                                   consequence_card=tampered,
                                   owner_decision_receipt=acc_receipt,
                                   owner_public_key_pem=opub, residual_valid=True)["ok"] is False


def test_consequence_card_eight_fields_and_quality_negatives():
    base = _card()
    assert set(cc.CARD_FIELDS).issubset(set(base.keys()))
    # Missing any required field -> invalid.
    for field in cc.CARD_FIELDS:
        missing = dict(base)
        missing.pop(field)
        missing.pop("card_digest", None)
        assert cc.validate_consequence_card(missing), field
    bad_cases = [
        dict(base, worst_credible_outcome_and_impact_ceiling="風險很低，應該沒事"),
        dict(base, worst_credible_outcome_and_impact_ceiling="no number at all"),
        dict(base, reject_consequence="停"),
        dict(base, accept_consequence="ok"),
        dict(base, expiry_reopen_owner="never"),
        dict(base, evidence_digest_and_appendix=""),
    ]
    for i, card in enumerate(bad_cases):
        card = {k: v for k, v in card.items() if k != "card_digest"}
        assert cc.validate_consequence_card(card), i
    # Forged digest catches edits.
    forged = dict(base)
    forged["request_and_options"] = "different request"
    assert cc.verify_consequence_card(forged)["ok"] is False
    assert "CARD_DIGEST_MISMATCH" in cc.verify_consequence_card(forged)["errors"]


def test_derive_state_no_shortcut_and_write_acceptance_sidecar(tmp_path: Path):
    # Even with zero errors and technical_pass, no owner decision -> not accepted.
    s = cc.derive_acceptance_state({"technical_pass": True, "errors": [],
                                    "owner_acceptance": "PENDING"})
    assert s["private_deliverable_accepted"] is False
    assert s["ready_for_owner_acceptance"] is True
    assert s["exit_code"] == 2
    assert cc.derive_acceptance_state({"technical_pass": False})["exit_code"] == 3
    # Sidecar writer refuses non-owner refs and invalid cards.
    card = _card()
    p = tmp_path / "owner-decisions.jsonl"
    opriv, opub = signing.generate_keypair_pem()
    signed = cc.make_owner_decision_receipt(
        decision="ACCEPT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        private_key_pem=opriv)
    try:
        cc.write_acceptance_receipt(str(p), "ACCEPT", "script", card,
                                    owner_decision_receipt=signed,
                                    owner_public_key_pem=opub)
        assert False, "must reject non-owner ref"
    except ValueError:
        pass
    try:
        cc.write_acceptance_receipt(str(p), "ACCEPT", "owner:2026-12-28-1", card,
                                    subject_digest="s" * 64)
        assert False, "must reject unsigned owner receipt"
    except ValueError:
        pass
    doc = cc.write_acceptance_receipt(str(p), "ACCEPT", "owner:2026-12-28-1", card,
                                     subject_digest="s" * 64,
                                     owner_decision_receipt=signed,
                                     owner_public_key_pem=opub)
    assert doc["decision"] == "ACCEPT" and doc["owner_ref"].startswith("owner:")
    assert json.loads(p.read_text(encoding="utf-8").splitlines()[0])["decision"] == "ACCEPT"


def test_custody_worker_never_self_accepts_owner_decision():
    """The authoritative protected custody worker must split technical_pass
    from owner_acceptance instead of deriving acceptance from `not errors`."""
    repo = Path(__file__).resolve().parents[1]
    src = (repo / "bootstrap/run_custody_worker.py").read_text(encoding="utf-8")
    assert "accepted = not errors" not in src
    assert "technical_pass = not errors" in src
    assert "private_deliverable_accepted = False" in src
    assert '"status": status, "technical_pass": technical_pass' in src
    assert '"owner_acceptance": owner_acceptance' in src
    assert 'AWAITING_OWNER_ACCEPTANCE' in src
    # The worker must not derive acceptance from errors anywhere.
    assert '"private_deliverable_accepted": accepted' not in src


def test_owner_accept_requires_explicit_residual_valid_proof():
    """F-09: no default-to-true residual_valid; ACCEPT needs explicit proof."""
    card = _card()
    opriv, opub = signing.generate_keypair_pem()
    odr = cc.make_owner_decision_receipt(
        decision="ACCEPT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        private_key_pem=opriv)
    rec = {"technical_pass": True, "owner_acceptance": "PENDING",
           "subject_digest": "s" * 64}
    bad = cc.apply_owner_decision(
        rec, decision="ACCEPT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        owner_decision_receipt=odr, owner_public_key_pem=opub)
    assert bad["ok"] is False
    assert "OWNER_ACCEPT_BLOCKED_RESIDUAL_INVALID" in bad["errors"]
    # A receipt self-claiming residual_valid=true is still not proof.
    claimed = dict(rec, residual_valid=True)
    bad2 = cc.apply_owner_decision(
        claimed, decision="ACCEPT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        owner_decision_receipt=odr, owner_public_key_pem=opub)
    assert bad2["ok"] is False
    bad3 = cc.apply_owner_decision(
        rec, decision="ACCEPT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        owner_decision_receipt=odr, owner_public_key_pem=opub,
        residual_valid=False)
    assert bad3["ok"] is False
    # Explicit proof from caller (typically residual preflight) allows ACCEPT.
    ok = cc.apply_owner_decision(
        rec, decision="ACCEPT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        owner_decision_receipt=odr, owner_public_key_pem=opub,
        residual_valid=True)
    assert ok["ok"] is True
    assert ok["receipt"]["private_deliverable_accepted"] is True


def test_verify_run_receipt_verifies_owner_decision_signature(tmp_path: Path):
    """F-05: a self-asserted Owner acceptance in run.json cannot be verified."""
    card = _card()
    opriv, opub = signing.generate_keypair_pem()
    odr = cc.make_owner_decision_receipt(
        decision="ACCEPT", owner_ref="owner:2026-12-28-1",
        consequence_card=card, subject_digest="s" * 64,
        private_key_pem=opriv)
    from aes.r23 import run_facade
    base = {
        "schema_version": 2, "kind": run_facade.RUN_KIND,
        "execution_mode": "PROTECTED_CUSTODY_WORKER",
        "technical_pass": True, "owner_acceptance": "ACCEPTED",
        "private_deliverable_accepted": True,
        "subject_digest": "s" * 64,
        "consequence_card_digest": card["card_digest"],
        "public_release": False, "claim_ceiling": "TEST_ENV_ONLY",
        "errors": [],
    }
    # (a) Self-asserted ACCEPTED without a signed Owner decision receipt.
    bad = dict(base)
    bad["receipt_digest"] = run_facade.canonical_digest(bad)
    p1 = tmp_path / "bad-run.json"
    p1.write_text(json.dumps(bad), encoding="utf-8")
    r1 = run_facade.verify_run_receipt(p1, owner_public_key_pem=opub)
    assert "RUN_OWNER_ACCEPTANCE_UNVERIFIED" in r1["errors"]
    assert "RUN_ACCEPTANCE_SELF_SIGNED_OR_UNBOUND" in r1["errors"]
    assert r1["closure_eligible"] is False
    assert r1["private_deliverable_accepted"] is False
    # (b) Signed Owner decision receipt present but no pinned key supplied.
    good = dict(base, owner_decision_receipt=odr,
                status="PRIVATE_DELIVERABLE_ACCEPTED")
    good["receipt_digest"] = run_facade.canonical_digest(good)
    p2 = tmp_path / "good-run.json"
    p2.write_text(json.dumps(good), encoding="utf-8")
    r2 = run_facade.verify_run_receipt(p2)
    assert "RUN_OWNER_ACCEPTANCE_UNVERIFIED" in r2["errors"]
    assert any("OWNER_DECISION_NO_PINNED_TRUST_KEY_FAIL_CLOSED" in e for e in r2["errors"])
    # (c) With pinned Owner key, signature/scope/subject/card binding passes.
    r3 = run_facade.verify_run_receipt(p2, owner_public_key_pem=opub)
    assert not any("RUN_OWNER_ACCEPTANCE_UNVERIFIED" in e for e in r3["errors"])
    assert not any("RUN_ACCEPTANCE_SELF_SIGNED" in e for e in r3["errors"])
    assert r3["owner_acceptance_verified"] is True
    assert r3["closure_eligible"] is True
    # (d) Wrong card digest or wrong key makes it unverified again.
    bad2 = dict(good, consequence_card_digest="0" * 64)
    bad2["receipt_digest"] = run_facade.canonical_digest(bad2)
    p3 = tmp_path / "bad2-run.json"
    p3.write_text(json.dumps(bad2), encoding="utf-8")
    r4 = run_facade.verify_run_receipt(p3, owner_public_key_pem=opub)
    assert "RUN_OWNER_ACCEPTANCE_UNVERIFIED" in r4["errors"]
    assert r4["closure_eligible"] is False
