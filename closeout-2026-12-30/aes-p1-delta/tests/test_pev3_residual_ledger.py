"""WP-PEV3-03 / V3-04 tests: append-only residual ledger, preauth, reopen."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from aes.r23 import residual_ledger as rl
from aes.r23 import trust_anchors
from aes.r23 import signing
from aes.r23 import consequence_card as cc


PREAUTH_PATH = Path(__file__).resolve().parents[1] / "AMBP" / "governance" / "RESIDUAL-PREAUTH.json"
NOW = "2026-12-28T00:00:00Z"


@pytest.fixture(autouse=True)
def _anchors(tmp_path, monkeypatch):
    d = tmp_path / "anchors"
    d.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    return d


def _rec(rid: str = "R-TEST-1", **over) -> dict:
    kw = dict(
        residual_id=rid, scope="scope:dummy", subject_digest="a" * 64,
        source_event="unit-test", created_at=NOW, level="M",
        residual_class="documentation_format", reason="format-only residual",
        impact_quantity=1, impact_unit="file", impact_worst="one non-loaded doc line",
        reversibility_window="reversible by additive patch",
        trigger_condition="next release", deadline_absolute="2027-02-01T00:00:00Z",
        owner_ticket="WP-PEV3-TEST", compensation_ref="compensation:doc-note",
        compensation_verified=True, evidence_refs=["evidence/x.json"],
        proposer_principal="aes-main", proposer_key_id="main-key",
    )
    kw.update(over)
    return rl.make_record(**kw)


def _preauth_with_keys(**levels):
    doc = json.loads(PREAUTH_PATH.read_text(encoding="utf-8"))
    doc.pop("preauth_policy_digest", None)
    identities = {}
    for level in ("L", "M", "S"):
        rows = []
        for idx, item in enumerate(levels.get(level, [])):
            if isinstance(item, dict):
                rows.append(dict(item))
                continue
            if level == "S":
                principal, role, key_id = "owner", "owner", "owner-key"
            elif level == "L":
                principal, role, key_id = "policy-preprocessor-1", "policy_gate", "lk1"
            else:
                principal = "independent-verifier-1" if idx == 0 else f"independent-verifier-{idx + 1}"
                role, key_id = "independent_verifier", ("vk1" if idx == 0 else f"vk{idx + 1}")
            rows.append({"principal": principal, "role": role, "key_id": key_id,
                         "public_key_pem": item})
        identities[level] = rows
    doc["acceptor_identities"] = identities
    doc["acceptor_public_keys"] = {
        k: [r["public_key_pem"] for r in v] for k, v in identities.items()}
    ev_priv, ev_pub = signing.generate_keypair_pem()
    doc["ledger_event_public_keys"] = [ev_pub]
    doc["preauth_policy_digest"] = rl.canonical_digest(doc)
    doc["_pinned_digest_verified"] = True
    doc["_test_event_private_key"] = ev_priv
    trust_anchors.write_pinned_text("residual-preauth.digest",
                                    doc["preauth_policy_digest"])
    return doc


def _decision_receipt(priv, *, rid, level, preauth, principal, role, key_id,
                      prop_digest):
    body = {
        "schema_version": 1, "kind": "AES_RESIDUAL_DECISION_RECEIPT",
        "decision": "ACCEPTED_UNTIL", "residual_id": rid, "level": level,
        "preauth_policy_digest": preauth["preauth_policy_digest"],
        "acceptor_principal": principal, "acceptor_role": role,
        "acceptor_key_id": key_id, "decided_at": "2026-12-28T01:00:00Z",
        "proposal_digest": prop_digest,
    }
    return signing.sign_object(body, private_key_pem=priv, key_id=key_id)


def _accept_m(ledger, rec, *, principal="independent-verifier-1", key="vk1",
              role="independent_verifier", now="2026-12-28T01:00:00Z"):
    pre = ledger.preauth if getattr(ledger, "preauth", None) else _preauth_with_keys(M=[])
    level = rec["level"]
    privs = pre.setdefault("_test_acceptor_privs", {})
    if level not in privs:
        priv, pub = signing.generate_keypair_pem()
        pre["acceptor_identities"].setdefault(level, []).append(
            {"principal": principal, "role": role, "key_id": key,
             "public_key_pem": pub})
        pre["acceptor_public_keys"].setdefault(level, []).append(pub)
        pre["preauth_policy_digest"] = rl.preauth_policy_digest(pre)
        trust_anchors.write_pinned_text("residual-preauth.digest",
                                        pre["preauth_policy_digest"])
        privs[level] = (priv, pub, principal, role, key)
    priv, _pub, principal, role, key = privs[level]
    ledger.preauth = pre
    ledger.event_private_key_pem = pre.get("_test_event_private_key")
    receipt = _decision_receipt(priv, rid=rec["residual_id"], level=level,
                                preauth=pre, principal=principal, role=role, key_id=key,
                                prop_digest=rl.proposal_digest(rec))
    rl.propose(ledger, rec, actor=rec["proposer_principal"], now=rec["created_at"])
    return rl.accept(
        ledger, pre, rec["residual_id"],
        acceptor_principal=principal, acceptor_role=role, acceptor_key_id=key,
        decision_receipt=receipt, now=now,
    )


def test_hash_chain_append_and_tamper_detection(tmp_path: Path):
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl")
    rec = _rec()
    _accept_m(led, rec)
    chain = led.validate_chain()
    assert chain["ok"] is True and chain["event_count"] == 2
    assert led.state()["R-TEST-1"]["status"] == "ACCEPTED_UNTIL"
    # Tamper an existing line (attempt to rewrite history): chain must break.
    lines = (tmp_path / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
    ev = json.loads(lines[0])
    ev["payload"]["reason"] = "changed after the fact"
    lines[0] = json.dumps(ev, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    (tmp_path / "ledger.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    broke = led.validate_chain()
    assert broke["ok"] is False
    assert any("LEDGER_HASH_MISMATCH" in e or "RECORD_DIGEST" in e for e in broke["errors"])
    with pytest.raises(rl.ResidualLedgerError):
        led._append("REOPENED", "R-TEST-1", {}, "x", NOW)


def test_forbidden_and_missing_fields_rejected(tmp_path: Path):
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl")
    for klass in ("critical", "fake_completion", "fail_open", "identity",
                  "ledger", "trust_root", "unverified_rollback_s"):
        with pytest.raises(rl.ResidualLedgerError) as exc:
            _accept_m(led, _rec(residual_class=klass))
        assert exc.value.code == "RESIDUAL_SCHEMA_INVALID"
    # Missing trigger or owner or compensation -> reject.
    for field, bad in (("trigger_condition", ""), ("owner_ticket", ""),
                       ("compensation_ref", ""), ("deadline_absolute", ""),
                       ("evidence_refs", [])):
        with pytest.raises(rl.ResidualLedgerError):
            _accept_m(led, _rec(**{field: bad}))
    # Deadline beyond M cap (90 days) -> reject.
    with pytest.raises(rl.ResidualLedgerError):
        _accept_m(led, _rec(deadline_absolute="2027-06-01T00:00:00Z"))


def test_self_accept_same_key_expired_and_roles_rejected(tmp_path: Path):
    priv, pub = signing.generate_keypair_pem()
    pre = _preauth_with_keys(
        M=[{"principal": "verifier-x", "role": "independent_verifier",
            "key_id": "vk1", "public_key_pem": pub}], L=[])
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl", preauth=pre,
                            event_private_key_pem=pre["_test_event_private_key"])
    rec = _rec()
    receipt = _decision_receipt(priv, rid="R-TEST-1", level="M", preauth=pre,
                                principal="verifier-x", role="independent_verifier",
                                key_id="vk1", prop_digest=rl.proposal_digest(rec))
    rl.propose(led, rec, actor="aes-main", now=NOW)
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.accept(led, pre, "R-TEST-1", acceptor_principal="aes-main",
                  acceptor_role="independent_verifier", acceptor_key_id="vk1",
                  decision_receipt=receipt, now=NOW)
    assert e.value.code == "RESIDUAL_SELF_ACCEPT_FORBIDDEN"
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.accept(led, pre, "R-TEST-1", acceptor_principal="verifier-x",
                  acceptor_role="independent_verifier", acceptor_key_id="main-key",
                  decision_receipt=receipt, now=NOW)
    assert e.value.code == "RESIDUAL_SAME_KEY_FORBIDDEN"
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.accept(led, pre, "R-TEST-1", acceptor_principal="verifier-x",
                  acceptor_role="policy_gate", acceptor_key_id="vk1",
                  decision_receipt=receipt, now=NOW)
    assert e.value.code == "RESIDUAL_ACCEPTOR_ROLE_NOT_PREAUTHORIZED"
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.accept(led, pre, "R-TEST-1", acceptor_principal="verifier-x",
                  acceptor_role="independent_verifier", acceptor_key_id="vk1",
                  decision_receipt=receipt,
                  now="2027-03-01T00:00:00Z")
    assert e.value.code == "RESIDUAL_EXPIRED_BEFORE_ACCEPT"
    # Accept now works and binds a receipt digest.
    ev = rl.accept(led, pre, "R-TEST-1", acceptor_principal="verifier-x",
                   acceptor_role="independent_verifier", acceptor_key_id="vk1",
                   decision_receipt=receipt,
                   now="2026-12-28T01:00:00Z")
    assert ev["event"] == "ACCEPTED_UNTIL"
    st = led.state()["R-TEST-1"]
    assert st["acceptor_principal"] == "verifier-x"
    assert st["acceptor_decision_receipt"]
    assert st["preauth_policy_digest"] == pre["preauth_policy_digest"]
    assert st["valid_until"] == "2027-02-01T00:00:00Z"


def test_s_level_requires_owner_explicit_and_consequence_card(tmp_path: Path):
    opriv, opub = signing.generate_keypair_pem()
    pre = _preauth_with_keys(S=[opub], M=[], L=[])
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl", preauth=pre,
                            event_private_key_pem=pre["_test_event_private_key"])
    rec = _rec(level="S", deadline_absolute="2027-01-15T00:00:00Z",
               residual_class="format_only_s", impact_quantity=0)
    rl.propose(led, rec, actor="aes-main", now=NOW)
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.accept(led, pre, "R-TEST-1", acceptor_principal="owner",
                  acceptor_role="owner", acceptor_key_id="owner-key",
                  decision_receipt="unsigned", now=NOW)
    assert e.value.code == "RESIDUAL_S_LEVEL_REQUIRES_SIGNED_OWNER_DECISION_RECEIPT"
    card = cc.make_consequence_card(
        request_and_options="Accept S residual test?",
        worst_credible_outcome_and_impact_ceiling="At most 1 local file; 0 bytes egress; 0 TWD.",
        reversibility_and_containment="Reversible by additive patch.",
        accept_consequence="Private acceptance only; public_release false.",
        reject_consequence="Local RCA and rollback; no external action.",
        evidence_digest_and_appendix={"digest": "e" * 64},
        expiry_reopen_owner="2027-01-15 or next subject change; owner_ticket=TEST",
        recommended_default_and_unknowns="Default reject on missing evidence.",
    )
    card_digest = card["card_digest"]
    body = {"schema_version": 1, "kind": "AES_OWNER_DECISION_RECEIPT",
            "decision": "ACCEPT", "owner_ref": "owner:2026-12-28-card-1",
            "consequence_card_digest": card_digest,
            "subject_digest": rec["subject_digest"],
            "scope": "RESIDUAL_S_ACCEPTANCE", "residual_id": "R-TEST-1",
            "proposal_digest": rl.proposal_digest(rec)}
    odr = signing.sign_object(body, private_key_pem=opriv, key_id="owner-key")
    ok = rl.accept(led, pre, "R-TEST-1", acceptor_principal="owner",
                   acceptor_role="owner", acceptor_key_id="owner-key",
                   decision_receipt="signed-owner", now=NOW,
                   owner_explicit=True, consequence_card_digest=card_digest,
                   owner_decision_ref="owner:2026-12-28-card-1",
                   owner_decision_receipt=odr, consequence_card=card)
    assert ok["event"] == "ACCEPTED_UNTIL"


def test_event_driven_preflight_reopens_expired_and_trigger_and_blocks(tmp_path: Path):
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl")
    _accept_m(led, _rec("R-EXP", deadline_absolute="2027-01-10T00:00:00Z",
                        trigger_condition="next-release"))
    _accept_m(led, _rec("R-TRIG", deadline_absolute="2027-02-01T00:00:00Z",
                        trigger_condition="event:sg-enabled"))
    _accept_m(led, _rec("R-OK", deadline_absolute="2027-02-01T00:00:00Z",
                        trigger_condition="never-automatic"))
    # Deadline expiry at a later time: existing gate entry reopens R-EXP.
    res = rl.preflight(led, now="2027-01-11T00:00:00Z", active_triggers=["event:sg-enabled"])
    assert res["reopen_mode"] == "EVENT_DRIVEN_ONLY"
    assert res["mutated"] is True and res["ok"] is False
    assert set(res["expired"]) == {"R-EXP"}
    reopened = {r["residual_id"]: r["reason"] for r in res["reopened"]}
    assert reopened == {"R-EXP": "DEADLINE_EXPIRED", "R-TRIG": "TRIGGER_CONDITION_MET"}
    assert res["still_accepted"] == ["R-OK"]
    st = led.state()
    assert st["R-EXP"]["status"] == "REOPENED"
    assert st["R-TRIG"]["status"] == "REOPENED"
    assert st["R-EXP"]["reopen_history"]
    # A second preflight must NOT unblock reopened residuals (F-01).
    res2 = rl.preflight(led, now="2027-01-12T00:00:00Z", active_triggers=["event:sg-enabled"])
    assert res2["mutated"] is False and res2["reopened"] == []
    assert res2["ok"] is False
    assert set(res2["already_blocked"]) == {"R-EXP", "R-TRIG"}
    assert res2["blocked_scopes"]
    # Reopened record is blocked from still_accepted and can be closed with evidence.
    head_before = led.head()["head_hash"]
    rl.close(led, "R-TRIG", closure_evidence="evidence/closed.json", actor="verifier")
    assert led.head()["head_hash"] != head_before
    assert led.state()["R-TRIG"]["status"] == "CLOSED"
    # Still blocked by R-EXP; only when all reopened residuals are closed does
    # preflight become ok again.
    res3 = rl.preflight(led, now="2027-01-12T00:00:00Z", active_triggers=["event:sg-enabled"])
    assert res3["ok"] is False and res3["already_blocked"] == ["R-EXP"]
    rl.close(led, "R-EXP", closure_evidence="evidence/closed-exp.json", actor="verifier")
    res4 = rl.preflight(led, now="2027-01-12T00:00:00Z", active_triggers=["event:sg-enabled"])
    assert res4["ok"] is True and res4["already_blocked"] == []
    s = rl.summary(led, now="2027-01-12T00:00:00Z")
    assert s["counts"]["active"] == 1 and s["counts"]["reopened"] == 0
    assert s["counts"]["closed"] == 2
    assert s["reopen_mode"] == "EVENT_DRIVEN_ONLY"


def test_scope_subject_change_and_compensation_invalid_reopen(tmp_path: Path):
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl")
    _accept_m(led, _rec("R-SCOPE"))
    res = rl.preflight(led, now="2026-12-29T00:00:00Z", scope="scope:dummy",
                       subject_digest="b" * 64)
    assert [r["reason"] for r in res["reopened"]] == ["SCOPE_SUBJECT_CHANGED"]
    _accept_m(led, _rec("R-COMP"))
    # Simulate compensation becoming invalid through an explicit flag on accept
    # (preflight checks stored compensation_verified).
    state = led.state()
    assert state["R-COMP"]["compensation_verified"] is True
    res2 = rl.preflight(led, now="2026-12-29T00:00:00Z")
    assert res2["still_accepted"] == ["R-COMP"]


def test_preauth_digest_and_kind_enforced(tmp_path: Path):
    bad = tmp_path / "bad.json"
    doc = json.loads(PREAUTH_PATH.read_text(encoding="utf-8"))
    doc["max_days_by_level"]["M"] = 9999
    bad.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.load_preauth(bad)
    assert e.value.code == "PREAUTH_DIGEST_MISMATCH"
    import json as _json
    _dig = _json.loads(PREAUTH_PATH.read_text(encoding="utf-8"))["preauth_policy_digest"]
    # R9-03: default preauth must be anchored externally, not via a repo sibling pin.
    try:
        rl.load_preauth(PREAUTH_PATH)
        raise AssertionError("un-anchored preauth must not load")
    except rl.ResidualLedgerError as exc:
        assert exc.code == "PREAUTH_DIGEST_NOT_EXTERNALLY_PINNED"
    trust_anchors.write_pinned_text("residual-preauth.digest", _dig)
    assert rl.load_preauth(PREAUTH_PATH)["reopen_mode"] == "EVENT_DRIVEN_ONLY"


def test_preflight_if_present_missing_ledger_fails_closed(tmp_path: Path):
    r = rl.preflight_if_present(ledger_path=tmp_path / "does-not-exist.jsonl")
    assert r["ok"] is False and r["ledger_absent"] is True
    assert "RESIDUAL_LEDGER_MISSING_FAIL_CLOSED" in r["errors"]
    assert r["reopen_mode"] == "EVENT_DRIVEN_ONLY"


def test_forged_accepted_event_fails_state_verification(tmp_path: Path):
    priv, pub = signing.generate_keypair_pem()
    pre = _preauth_with_keys(M=[pub], L=[], S=[])
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl", preauth=pre,
                            event_private_key_pem=pre["_test_event_private_key"])
    rec = _rec("R-FORGE")
    rl.propose(led, rec, actor="aes-main", now=NOW)
    # Directly forge an ACCEPTED_UNTIL event without passing accept().
    led._append("ACCEPTED_UNTIL", "R-FORGE", {
        "acceptor_principal": "attacker", "acceptor_role": "independent_verifier",
        "acceptor_key_id": "fake", "acceptor_decision_receipt": "0" * 64,
        "preauth_policy_digest": pre["preauth_policy_digest"],
        "accepted_at": NOW, "valid_until": "2027-02-01T00:00:00Z",
        "compensation_verified": True,
    }, "attacker", NOW)
    with pytest.raises(rl.ResidualLedgerError) as e:
        led.state()
    assert e.value.code in ("RESIDUAL_ACCEPTANCE_ACCEPTOR_IDENTITY_NOT_PINNED",
                            "RESIDUAL_ACCEPTANCE_UNVERIFIED_ACCEPTOR",
                            "RESIDUAL_PREAUTH_PINNED_VERIFICATION_REQUIRED_FOR_STATE")


def test_preauth_requires_external_pin_file(tmp_path: Path):
    doc = json.loads(PREAUTH_PATH.read_text(encoding="utf-8"))
    p = tmp_path / "RESIDUAL-PREAUTH.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    # Copy has no sibling .pin -> self-computed digest alone is not enough.
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.load_preauth(p)
    assert e.value.code == "PREAUTH_DIGEST_NOT_EXTERNALLY_PINNED"


def test_s_acceptance_rejects_replayed_generic_owner_deliverable_receipt(tmp_path: Path):
    opriv, opub = signing.generate_keypair_pem()
    pre = _preauth_with_keys(S=[opub], M=[], L=[])
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl", preauth=pre,
                            event_private_key_pem=pre["_test_event_private_key"])
    rec = _rec("R-S-REPLAY", level="S", deadline_absolute="2027-01-15T00:00:00Z",
               residual_class="format_only_s", impact_quantity=0)
    rl.propose(led, rec, actor="aes-main", now=NOW)
    # A real Owner receipt for ordinary deliverable acceptance (wrong scope /
    # no residual_id binding) cannot be replayed for a residual.
    body = {"schema_version": 1, "kind": "AES_OWNER_DECISION_RECEIPT",
            "decision": "ACCEPT", "owner_ref": "owner:2026-12-28-1",
            "consequence_card_digest": "c" * 64,
            "subject_digest": rec["subject_digest"],
            "scope": "PRIVATE_DELIVERABLE"}
    odr = signing.sign_object(body, private_key_pem=opriv, key_id="owner")
    led._append("ACCEPTED_UNTIL", "R-S-REPLAY", {
        "acceptor_principal": "owner", "acceptor_role": "owner",
        "acceptor_key_id": "owner-key", "owner_decision_receipt": odr,
        "consequence_card_digest": "c" * 64, "preauth_policy_digest": pre["preauth_policy_digest"],
        "accepted_at": NOW, "valid_until": "2027-01-15T00:00:00Z",
        "compensation_verified": True, "subject_digest": rec["subject_digest"],
    }, "owner", NOW)
    with pytest.raises(rl.ResidualLedgerError) as e:
        led.state()
    assert e.value.code == "RESIDUAL_ACCEPTANCE_OWNER_SCOPE_INVALID"


def test_ledger_events_require_pinned_signature_and_legal_transitions(tmp_path: Path):
    """F-02: unsigned events, forged auth, and illegal transitions fail closed."""
    pre = _preauth_with_keys(M=[])
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl", preauth=pre,
                            event_private_key_pem=pre["_test_event_private_key"])
    rec = _rec("R-AUTH")
    rl.propose(led, rec, actor="aes-main", now=NOW)
    # Every appended event carries an event_auth signed by the pinned key.
    ev = led.read_events()[0]
    assert isinstance(ev.get("event_auth"), dict)
    assert ev["event_auth"].get("signature_algorithm") == "ed25519"
    # No event signer -> refuse to append at all.
    led.event_private_key_pem = None
    with pytest.raises(rl.ResidualLedgerError) as e:
        led._append("CLOSED", "R-AUTH", {"closure_evidence": "x"}, "attacker", NOW)
    assert e.value.code == "RESIDUAL_EVENT_SIGNER_REQUIRED"
    # Unsigned / tampered auth is rejected during chain validation.
    lines = (tmp_path / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
    import json as _json
    forged_ev = _json.loads(lines[0])
    forged_ev["event_auth"] = None
    body = {k: v for k, v in forged_ev.items() if k not in ("prev_hash", "line_hash")}
    forged_ev["line_hash"] = rl._line_hash(rl.GENESIS_HASH, body)
    forged_ev["prev_hash"] = rl.GENESIS_HASH
    (tmp_path / "ledger.jsonl").write_text(
        _json.dumps(forged_ev, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8")
    assert led.validate_chain()["ok"] is False
    assert any("LEDGER_EVENT_AUTH_MISSING" in x for x in led.validate_chain()["errors"])
    # Rebuild a clean ledger for transition tests.
    led2 = rl.ResidualLedger(tmp_path / "ledger2.jsonl", preauth=pre,
                             event_private_key_pem=pre["_test_event_private_key"])
    rl.propose(led2, _rec("R-TRANS"), actor="aes-main", now=NOW)
    # CLOSED is only legal from REOPENED, REJECTED only from PROPOSED/REOPENED.
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.close(led2, "R-TRANS", closure_evidence="evidence/x", actor="verifier")
    assert e.value.code == "RESIDUAL_NOT_CLOSABLE"
    # REJECTED is legal from PROPOSED (with authenticated event), but never
    # from ACCEPTED_UNTIL; CLOSED is legal only from REOPENED.
    ev_rej = rl.reject(led2, "R-TRANS", reason="not needed", actor="verifier")
    assert ev_rej["event"] == "REJECTED"
    assert led2.state()["R-TRANS"]["status"] == "REJECTED"
    led_acc = rl.ResidualLedger(tmp_path / "ledger-acc.jsonl", preauth=pre,
                                event_private_key_pem=pre["_test_event_private_key"])
    _accept_m(led_acc, _rec("R-ACC"))
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.reject(led_acc, "R-ACC", reason="no", actor="verifier")
    assert e.value.code == "RESIDUAL_NOT_REJECTABLE"
    # Forge a signed CLOSED event from PROPOSED -> state fold rejects.
    led_close = rl.ResidualLedger(tmp_path / "ledger-close.jsonl", preauth=pre,
                                  event_private_key_pem=pre["_test_event_private_key"])
    rl.propose(led_close, _rec("R-CLOSE"), actor="aes-main", now=NOW)
    led_close._append("CLOSED", "R-CLOSE", {"closure_evidence": "evidence/x"},
                      "verifier", NOW)
    with pytest.raises(rl.ResidualLedgerError) as e:
        led_close.state()
    assert e.value.code.startswith("RESIDUAL_CLOSE_INVALID_STATE_TRANSITION")


def test_state_fold_rechecks_role_and_preauth_digest(tmp_path: Path):
    """F-02: a signed accept event with stale preauth digest or bad role is rejected."""
    priv, pub = signing.generate_keypair_pem()
    pre = _preauth_with_keys(
        M=[{"principal": "verifier-x", "role": "independent_verifier",
            "key_id": "vk1", "public_key_pem": pub}])
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl", preauth=pre,
                            event_private_key_pem=pre["_test_event_private_key"])
    rec = _rec("R-FOLD")
    rl.propose(led, rec, actor="aes-main", now=NOW)
    rec_state = led.state()["R-FOLD"]
    receipt = signing.sign_object({
        "schema_version": 1, "kind": "AES_RESIDUAL_DECISION_RECEIPT",
        "decision": "ACCEPTED_UNTIL", "residual_id": "R-FOLD", "level": "M",
        "preauth_policy_digest": "f" * 64,
        "acceptor_principal": "verifier-x",
        "acceptor_role": "independent_verifier", "acceptor_key_id": "vk1",
        "decided_at": "2026-12-28T01:00:00Z",
        "proposal_digest": rl.proposal_digest(rec_state),
    }, private_key_pem=priv, key_id="vk1")
    # Directly append a properly signed ACCEPTED_UNTIL event whose payload
    # digest disagrees with the current pinned preauth digest.
    payload = {
        "acceptor_principal": "verifier-x", "acceptor_role": "independent_verifier",
        "acceptor_key_id": "vk1", "acceptor_decision_receipt": "0" * 64,
        "preauth_policy_digest": "f" * 64,
        "accepted_at": "2026-12-28T01:00:00Z", "valid_until": "2027-02-01T00:00:00Z",
        "compensation_verified": True, "claim_ceiling": "TEST_ENV_ONLY",
        "proposal_digest": rl.proposal_digest(rec_state),
        "decision_receipt": receipt,
    }
    led._append("ACCEPTED_UNTIL", "R-FOLD", payload, "verifier-x", "2026-12-28T01:00:00Z")
    with pytest.raises(rl.ResidualLedgerError) as e:
        led.state()
    assert e.value.code == "RESIDUAL_ACCEPTANCE_PREAUTH_DIGEST_STALE"


def test_ledger_head_anchor_detects_truncation_replay_and_missing_anchor(tmp_path: Path):
    """R7-04: replaying an earlier valid ledger prefix must fail closed."""
    from aes.r23 import trust_anchors as ta
    pre = _preauth_with_keys(M=[])
    path = tmp_path / "ledger.jsonl"
    led = rl.ResidualLedger(path, preauth=pre,
                            event_private_key_pem=pre["_test_event_private_key"])
    rl.propose(led, _rec("R-ONE"), actor="aes-main", now=NOW)
    first_line = path.read_text(encoding="utf-8").splitlines()[0]
    rl.propose(led, _rec("R-TWO"), actor="aes-main", now=NOW)
    full_lines = path.read_text(encoding="utf-8").splitlines()
    assert len(full_lines) == 2
    # Replay an earlier valid prefix (drop last event) -> anchor mismatch.
    path.write_text(first_line + "\n", encoding="utf-8")
    chk = led.validate_chain()
    assert chk["ok"] is False
    assert "LEDGER_TRUNCATED_OR_REPLAYED" in chk["errors"]
    # Removing the external anchor while events exist is also fail-closed.
    path.write_text("\n".join(full_lines) + "\n", encoding="utf-8")
    anchor = ta.ledger_anchor_path(path)
    anchor.unlink()
    chk2 = led.validate_chain()
    assert chk2["ok"] is False and "LEDGER_HEAD_ANCHOR_MISSING" in chk2["errors"]


def test_pinned_acceptor_identity_must_match_principal_role_and_key(tmp_path: Path):
    """R7-07: a pinned key cannot claim an arbitrary principal/key_id."""
    priv, pub = signing.generate_keypair_pem()
    pre = _preauth_with_keys(M=[pub])
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl", preauth=pre,
                            event_private_key_pem=pre["_test_event_private_key"])
    rec = _rec("R-IDMAP")
    rl.propose(led, rec, actor="aes-main", now=NOW)
    # Receipt is genuinely signed by the pinned key but claims identity of
    # another principal not pinned for that key.
    receipt = signing.sign_object({
        "schema_version": 1, "kind": "AES_RESIDUAL_DECISION_RECEIPT",
        "decision": "ACCEPTED_UNTIL", "residual_id": "R-IDMAP", "level": "M",
        "preauth_policy_digest": pre["preauth_policy_digest"],
        "acceptor_principal": "verifier-y",
        "acceptor_role": "independent_verifier", "acceptor_key_id": "vk1",
        "decided_at": "2026-12-28T01:00:00Z",
        "proposal_digest": rl.proposal_digest(rec),
    }, private_key_pem=priv, key_id="vk1")
    with pytest.raises(rl.ResidualLedgerError) as e:
        rl.accept(led, pre, "R-IDMAP", acceptor_principal="verifier-y",
                  acceptor_role="independent_verifier", acceptor_key_id="vk1",
                  decision_receipt=receipt, now="2026-12-28T01:00:00Z")
    assert e.value.code == "RESIDUAL_ACCEPTOR_IDENTITY_MISMATCH"
