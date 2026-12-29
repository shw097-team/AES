"""WP-PEV3-03: real effect facts, no hardcoded grant/rollback, validate_gaps ledger."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from aes.r23 import effect_policy, residual_ledger as rl, run_facade, validator
from aes.r23 import signing
from aes.r23 import trust_anchors

PREAUTH_PATH = Path(__file__).resolve().parents[1] / "AMBP" / "governance" / "RESIDUAL-PREAUTH.json"
NOW = "2026-12-28T00:00:00Z"


@pytest.fixture(autouse=True)
def _anchors(tmp_path, monkeypatch):
    d = tmp_path / "anchors"
    d.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    return d


def _make_state_db(path: Path, *, active: bool = True, rollback_ref: str | None = "tag:prev") -> None:
    con = sqlite3.connect(path)
    con.executescript(
        """
        CREATE TABLE execution_grants(
          grant_id TEXT, mission_id TEXT, task_id TEXT, lane_id TEXT, state TEXT,
          expires_at REAL, lease_id TEXT, fencing_token TEXT, activation_id TEXT,
          plan_id TEXT, plan_revision INTEGER, plan_digest TEXT);
        CREATE TABLE lane_leases(
          lease_id TEXT, state TEXT, grant_id TEXT, mission_id TEXT, lane_id TEXT,
          fencing_token TEXT, expiry REAL);
        CREATE TABLE activations(mission_id TEXT, state TEXT, activation_id TEXT);
        CREATE TABLE plan_revisions(
          mission_id TEXT, status TEXT, plan_id TEXT, revision INTEGER,
          digest TEXT, plan_json TEXT);
        """
    )
    plan = {"tasks": [{"task_id": "T1", "rollback_ref": rollback_ref}]}
    plan_json = json.dumps(plan)
    future = 4102444800.0  # 2100
    state = "ACTIVE" if active else "REVOKED"
    con.execute("INSERT INTO execution_grants VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                ("G1", "M1", "T1", "L1", state, future, "L1", "F1", "A1",
                 "P1", 3, "digest-1"))
    con.execute("INSERT INTO lane_leases VALUES (?,?,?,?,?,?,?)",
                ("L1", state, "G1", "M1", "L1", "F1", future))
    con.execute("INSERT INTO activations VALUES (?,?,?)", ("M1", state, "A1"))
    con.execute("INSERT INTO plan_revisions VALUES (?,?,?,?,?,?)",
                ("M1", "ACTIVE", "P1", 3, "digest-1", plan_json))
    con.commit()
    con.close()


def test_hardcoded_rollback_and_grant_removed_fail_closed(tmp_path: Path):
    # No state path -> probe fail-closed, never ROLLBACK_TESTED/AUTO.
    res = run_facade._policy_precheck({"src/mod.py": {}, "docs/a.md": {}})
    assert res["ok"] is False
    assert res["facts_source"] == "missing_state_fail_closed"
    assert res["caller_facts_trusted"] is False
    for chk in res["checks"]:
        assert chk["verdict"] != "AUTO"
        assert chk["reversibility"] != "ROLLBACK_TESTED"
        assert chk["facts_source"] == "missing_state_fail_closed"
    # Caller self-reported evidence cannot override an authoritative false probe.
    facts = effect_policy.build_effect_facts(
        target="src/mod.py", logical_operation="edit", action_kind="CODE_EDIT",
        evidence={"grant_valid": True, "rollback_path_recorded": True},
        probe={"grant_valid": False, "rollback_path_recorded": False,
               "reason": "GRANT_NOT_FOUND"},
        authoritative_probe=True,
    )
    assert facts["evidence"]["grant_valid"] is False
    assert facts["evidence"]["rollback_path_recorded"] is False
    assert facts["reversibility"] != "ROLLBACK_TESTED"


def test_real_state_probe_and_verified_rollback_drill_required(tmp_path: Path):
    db = tmp_path / "state.sqlite"
    _make_state_db(db)
    probe = effect_policy.probe_effect_context(
        db, mission_id="M1", grant_id="G1", lease_id="L1", now=100.0)
    assert probe["grant_valid"] is True
    assert probe["rollback_path_recorded"] is True
    assert probe["reason"] == "OK"
    # Path recorded but no same-subject drill receipt -> NOT ROLLBACK_TESTED.
    facts_no_drill = effect_policy.build_effect_facts(
        target="src/mod.py", logical_operation="edit", action_kind="CODE_EDIT",
        evidence={"grant_valid": True, "rollback_path_recorded": True},
        probe=probe, authoritative_probe=True,
    )
    assert facts_no_drill["reversibility"] == "THEORETICALLY_REVERSIBLE"
    # Verified drill needs ok + readback_ok + subject digest (probe lacks digest
    # so any non-empty digest is accepted only when ok/readback_ok are true).
    drill = {"ok": True, "readback_ok": True, "subject_digest": "s" * 64}
    facts_drill = effect_policy.build_effect_facts(
        target="src/mod.py", logical_operation="edit", action_kind="CODE_EDIT",
        evidence={}, probe=probe, authoritative_probe=True,
        rollback_drill_receipt=drill,
    )
    assert facts_drill["reversibility"] == "ROLLBACK_TESTED"
    # Full precheck with real probe + verified drill -> AUTO for code edit.
    ok = run_facade._policy_precheck(
        {"src/mod.py": {}}, state_path=db, mission_id="M1",
        grant_id="G1", lease_id="L1", now=100.0,
        rollback_drill_receipt=drill,
    )
    assert ok["ok"] is True, ok
    assert ok["checks"][0]["verdict"] == "AUTO"
    assert ok["checks"][0]["reversibility"] == "ROLLBACK_TESTED"
    # Without drill -> policy escalates (no AUTO).
    no_drill = run_facade._policy_precheck(
        {"src/mod.py": {}}, state_path=db, mission_id="M1",
        grant_id="G1", lease_id="L1", now=100.0)
    assert no_drill["ok"] is False
    assert no_drill["checks"][0]["verdict"] != "AUTO"
    # Revoked grant -> probe false.
    db2 = tmp_path / "state2.sqlite"
    _make_state_db(db2, active=False)
    p2 = effect_policy.probe_effect_context(db2, mission_id="M1", grant_id="G1",
                                            lease_id="L1", now=100.0)
    assert p2["grant_valid"] is False
    # Wrong lease/mission -> false.
    p3 = effect_policy.probe_effect_context(db2, mission_id="M2", grant_id="G1",
                                            lease_id="L1", now=100.0)
    assert p3["grant_valid"] is False


def _gap_doc_with_residual(tmp_path: Path, ledger_path: str | None = None) -> tuple[Path, Path]:
    root = tmp_path / "repo"
    ev = root / "evidence" / "closed.json"
    ev.parent.mkdir(parents=True)
    ev.write_text("{}\n", encoding="utf-8")
    doc = {
        "kind": "AES_R23_GAP_CLOSURE",
        "gaps": [{"id": "GAP-1", "status": "CLOSED",
                  "closure_condition": "done", "evidence_ref": "evidence/closed.json"}],
        "residual_unverified": [{"id": "RES-1", "status": "UNVERIFIED"}],
    }
    if ledger_path is not None:
        doc["residual_ledger_path"] = ledger_path
    p = root / "gaps.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    return root, p


def _accepted_ledger(path: Path, *, deadline: str = "2027-02-01T00:00:00Z"):
    priv, pub = signing.generate_keypair_pem()
    ev_priv, ev_pub = signing.generate_keypair_pem()
    pre = json.loads(PREAUTH_PATH.read_text(encoding="utf-8"))
    pre.pop("preauth_policy_digest", None)
    pre["acceptor_public_keys"] = {"M": [pub], "L": [], "S": []}
    pre["acceptor_identities"] = {
        "M": [{"principal": "independent-verifier-1",
               "role": "independent_verifier", "key_id": "vk1",
               "public_key_pem": pub}],
        "L": [], "S": [],
    }
    pre["ledger_event_public_keys"] = [ev_pub]
    pre["preauth_policy_digest"] = rl.canonical_digest(pre)
    pre["_pinned_digest_verified"] = True
    trust_anchors.write_pinned_text("residual-preauth.digest",
                                    pre["preauth_policy_digest"])
    pre_path = path.parent / "RESIDUAL-PREAUTH.json"
    pre_path.parent.mkdir(parents=True, exist_ok=True)
    pre_disk = {k: v for k, v in pre.items() if k != "_pinned_digest_verified"}
    pre_path.write_bytes((json.dumps(pre_disk, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
    (path.parent / "RESIDUAL-PREAUTH.json.pin").write_text(
        pre["preauth_policy_digest"] + "\n", encoding="ascii")
    led = rl.ResidualLedger(path, preauth=pre, event_private_key_pem=ev_priv)
    rec = rl.make_record(
        residual_id="RES-1", scope="scope:test", subject_digest="a" * 64,
        source_event="unit", created_at=NOW, level="M",
        residual_class="documentation_format", reason="non-blocking residual",
        impact_quantity=1, impact_unit="file", impact_worst="one doc note",
        reversibility_window="reversible", trigger_condition="next release",
        deadline_absolute=deadline, owner_ticket="WP-TEST",
        compensation_ref="comp:note", compensation_verified=True,
        evidence_refs=["evidence/closed.json"], proposer_principal="aes-main",
        proposer_key_id="main-key",
    )
    rl.propose(led, rec, actor="aes-main", now=NOW)
    body = {"schema_version": 1, "kind": "AES_RESIDUAL_DECISION_RECEIPT",
            "decision": "ACCEPTED_UNTIL", "residual_id": "RES-1", "level": "M",
            "preauth_policy_digest": pre["preauth_policy_digest"],
            "acceptor_principal": "independent-verifier-1",
            "acceptor_role": "independent_verifier",
            "acceptor_key_id": "vk1", "decided_at": "2026-12-28T01:00:00Z"}
    body["proposal_digest"] = rl.proposal_digest(rec)
    receipt = signing.sign_object(body, private_key_pem=priv, key_id="vk1")
    rl.accept(led, pre, "RES-1", acceptor_principal="independent-verifier-1",
              acceptor_role="independent_verifier", acceptor_key_id="vk1",
              decision_receipt=receipt, now="2026-12-28T01:00:00Z")
    return led


def test_validate_gaps_reads_residual_unverified_and_ledger(tmp_path: Path):
    # Unbound residual_unverified is rejected.
    root, gaps = _gap_doc_with_residual(tmp_path)
    r0 = validator.validate_gaps(gaps, root, now=NOW)
    assert r0["ok"] is False and "RESIDUAL_LEDGER_NOT_BOUND" in r0["errors"]
    # Bound to valid active accepted ledger record -> ok.
    root2, gaps2 = _gap_doc_with_residual(tmp_path / "b", "residual.jsonl")
    _accepted_ledger(root2 / "residual.jsonl")
    r1 = validator.validate_gaps(gaps2, root2, now=NOW)
    assert r1["ok"] is True, r1["errors"]
    assert r1["residual_unverified"]["count"] == 1
    assert r1["residual_unverified"]["bound_to_ledger"] is True
    # Expired residual at later time -> red and not accepted.
    r2 = validator.validate_gaps(gaps2, root2, now="2027-03-01T00:00:00Z")
    assert r2["ok"] is False
    assert "RESIDUAL_EXPIRED:RES-1" in r2["errors"]
    # Residual missing from ledger -> red.
    led = rl.ResidualLedger(root2 / "residual.jsonl")
    # remove? use a fresh ledger without that id
    root3, gaps3 = _gap_doc_with_residual(tmp_path / "c", "empty.jsonl")
    ev_priv3, ev_pub3 = signing.generate_keypair_pem()
    pre3 = json.loads(PREAUTH_PATH.read_text(encoding="utf-8"))
    pre3.pop("preauth_policy_digest", None)
    pre3["ledger_event_public_keys"] = [ev_pub3]
    pre3["preauth_policy_digest"] = rl.canonical_digest(pre3)
    pre3["_pinned_digest_verified"] = True
    trust_anchors.write_pinned_text("residual-preauth.digest",
                                    pre3["preauth_policy_digest"])
    pre3_path = root3 / "RESIDUAL-PREAUTH.json"
    pre3_disk = {k: v for k, v in pre3.items() if k != "_pinned_digest_verified"}
    pre3_path.write_bytes((json.dumps(pre3_disk, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
    (root3 / "RESIDUAL-PREAUTH.json.pin").write_text(
        pre3["preauth_policy_digest"] + "\n", encoding="ascii")
    led3 = rl.ResidualLedger(root3 / "empty.jsonl", preauth=pre3,
                            event_private_key_pem=ev_priv3)
    rl.propose(led3, _rec_for_other(), actor="aes-main")
    r3 = validator.validate_gaps(gaps3, root3, now=NOW)
    assert r3["ok"] is False
    assert "RESIDUAL_UNVERIFIED_NOT_IN_LEDGER:RES-1" in r3["errors"]


def _rec_for_other() -> dict:
    return rl.make_record(
        residual_id="OTHER-1", scope="scope:other", subject_digest="b" * 64,
        source_event="unit", created_at=NOW, level="L",
        residual_class="documentation_format", reason="other residual",
        impact_quantity=1, impact_unit="file", impact_worst="one doc note",
        reversibility_window="reversible", trigger_condition="never",
        deadline_absolute="2027-02-01T00:00:00Z", owner_ticket="WP-TEST",
        compensation_ref="comp:note", compensation_verified=True,
        evidence_refs=["evidence/closed.json"], proposer_principal="aes-main",
        proposer_key_id="main-key",
    )
