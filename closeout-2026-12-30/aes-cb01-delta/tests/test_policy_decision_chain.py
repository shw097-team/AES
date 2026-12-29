"""WP-PP-01 / AC-364..366, 418, 434, 435, 438, 440 chain & integration tests."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr
from aes.r23 import trust_anchors

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _guardian_fixture as gf  # noqa: E402

AES_ROOT = Path(__file__).resolve().parents[1]
R21 = AES_ROOT / "evidence/r21/AMBP/r21"
POLICY_PATH = R21 / "policy/policy_pack.v1.0.admitted.json"
CONTRACT_PATH = R21 / "full_scope/FULL-IMPLEMENTATION-CONTRACT.json"
BINDINGS_PATH = R21 / "policy/GATE-POLICY-BINDINGS.json"
CONTRACT_PATH_MD = R21 / "policy/PDP-CONTRACT.md"


@pytest.fixture(scope="module")
def policy():
    doc, digest = pe.load_policy(POLICY_PATH)
    return doc, digest


@pytest.fixture(autouse=True)
def _guardian_anchor(tmp_path, monkeypatch):
    d = tmp_path / "guardian-anchors"
    d.mkdir(parents=True)
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    gf.write_test_guardian_anchor(d)
    return d


def _ev(doc, digest, facts, *, seq=0, prev=pe.GENESIS_HASH, mission="M-CHAIN"):
    return pe.evaluate(
        doc,
        facts,
        policy_digest=digest,
        mission_id=mission,
        task_id="T-1",
        lane_id="L-1",
        step_id=f"step-{seq}",
        seq=seq,
        prev_receipt_hash=prev,
    )


def _ticket_grant(doc, digest, facts, *, mission="M-CHAIN", phase="TASK"):
    ticket = pr.issue_ticket(doc, facts, policy_digest=digest, mission_id=mission)
    grant = pr.issue_grant(ticket, policy=doc, policy_digest=digest, phase=phase, now=0.0)
    return ticket, grant


# ---------------------------------------------------------------------------
# WP-PP-01
# ---------------------------------------------------------------------------
def test_wp_wp_pp_01(tmp_path):
    doc, digest = pe.load_policy(POLICY_PATH)
    ddl = pr.PolicyDecisionLedger.export_ddl()
    for table in ("policy_decisions", "policy_obligations", "budget_charges"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in ddl
    store = pr.PolicyDecisionLedger(tmp_path / "ledger.sqlite")
    try:
        factsets = [
            pe.make_facts(action_kind="RESEARCH_READ"),
            pe.make_facts(action_kind="DOC_WRITE"),
            pe.make_facts(action_kind="GIT_FORCE_PUSH"),
            pe.make_facts(action_kind="UNKNOWN_ACTION"),
        ]
        receipts, prev = [], pe.GENESIS_HASH
        for i, facts in enumerate(factsets):
            r = _ev(doc, digest, facts, seq=i, prev=prev, mission="M-WP01")
            store.append(r)
            receipts.append(r)
            prev = r["receipt_digest"]
        assert store.head("M-WP01")["count"] == 4
        assert store.head("M-WP01")["chain_head"] == prev
        assert store.verify("M-WP01", digest)["ok"] is True
        assert len(store.obligations("M-WP01")) >= 4

        # deterministic replay equality
        facts_by_id = {r["decision_id"]: f for r, f in zip(receipts, factsets)}
        replay = store.replay_chain("M-WP01", doc, facts_by_id)
        assert replay["ok"] is True and replay["replay_equal"] is True
        assert pr.verify_receipt_digest(replay, kind="AES_POLICY_CHAIN_REPLAY_RECEIPT_V1")

        # tamper detection: digest / chain / seq / decision_id
        tampered = copy.deepcopy(receipts)
        tampered[1]["verdict"] = "FORBID"
        assert pe.verify_chain(tampered, digest)["ok"] is False
        assert any(e.startswith("RECEIPT_DIGEST_MISMATCH") for e in pe.verify_chain(tampered, digest)["errors"])
        broken = copy.deepcopy(receipts)
        broken[2]["prev_receipt_hash"] = "1" * 64
        assert pe.verify_chain(broken, digest)["ok"] is False
        seq_bad = copy.deepcopy(receipts)
        seq_bad[2]["seq"] = 9
        assert pe.verify_chain(seq_bad, digest)["ok"] is False
        id_bad = copy.deepcopy(receipts)
        id_bad[0]["decision_id"] = "dec-" + "0" * 24
        assert pe.verify_chain(id_bad, digest)["ok"] is False
        assert any("DECISION_ID_MISMATCH" in e for e in pe.verify_chain(id_bad, digest)["errors"])

        # no credentials / thoughts in receipt
        for r in receipts:
            for forbidden in ("credentials", "token", "secret", "chain_of_thought", "thoughts"):
                assert forbidden not in r
        poisoned = copy.deepcopy(receipts[0])
        poisoned["chain_of_thought"] = "secret reasoning"
        assert pe.verify_chain([poisoned])["ok"] is False
        assert any("FORBIDDEN_SLOT" in e or "UNKNOWN_FIELD" in e for e in pe.verify_chain([poisoned])["errors"])

        # duplicate tampered decision rejected
        dup = copy.deepcopy(receipts[0])
        dup["task_id"] = "DIFFERENT"
        with pytest.raises(pr.PolicyRuntimeError) as exc:
            store.append(dup)
        assert exc.value.code in ("POLICY_DECISION_DUPLICATE_TAMPERED", "POLICY_RECEIPT_INVALID")
        # malformed receipt rejected
        with pytest.raises(pr.PolicyRuntimeError):
            store.append({"kind": "AES_POLICY_DECISION_V1"})
    finally:
        store.close()


def test_ac_aes_418(tmp_path):
    doc, digest = pe.load_policy(POLICY_PATH)
    ddl = pr.PolicyDecisionLedger().export_ddl()
    assert "policy_decisions" in ddl and "policy_obligations" in ddl and "budget_charges" in ddl
    r = _ev(doc, digest, pe.make_facts(action_kind="DOC_WRITE"), mission="M-418")
    a = _ev(doc, digest, pe.make_facts(action_kind="DOC_WRITE"), mission="M-418")
    assert r == a
    assert pe.verify_chain([r], digest)["ok"] is True
    assert pe.replay(r, doc, pe.make_facts(action_kind="DOC_WRITE"))["match"] is True
    # tamper digest/chain/seq/decision_id
    for mutate in (
        lambda x: x.__setitem__("rule_id", "R-FAKE"),
        lambda x: x.__setitem__("prev_receipt_hash", "1" * 64),
        lambda x: x.__setitem__("seq", 4),
        lambda x: x.__setitem__("decision_id", "dec-" + "1" * 24),
    ):
        bad = copy.deepcopy(r)
        mutate(bad)
        assert pe.verify_chain([bad], digest)["ok"] is False
    # no credentials/thoughts
    poisoned = copy.deepcopy(r)
    poisoned["thoughts"] = ["hidden"]
    assert pe.verify_chain([poisoned], digest)["ok"] is False
    assert "credentials" not in json.dumps(r)
    assert "chain_of_thought" not in json.dumps(r)
    # canonical JSON digest
    assert r["receipt_digest"] == pe.digest_obj({k: v for k, v in r.items() if k != "receipt_digest"})


def test_ac_aes_364(tmp_path):
    doc, digest = pe.load_policy(POLICY_PATH)
    pin1 = pr.load_policy_pin(aes_root=AES_ROOT)
    pin2 = pr.load_policy_pin(aes_root=AES_ROOT)
    active_doc, active_digest, active_pin = pr.load_pinned_policy(aes_root=AES_ROOT)
    assert active_pin == pin1 == pin2
    assert pin1["policy_digest"] == active_digest
    assert pe.policy_digest_of(active_doc) == active_digest
    r1 = _ev(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"), mission="M-364")
    r2 = _ev(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"), mission="M-364")
    assert r1["decision_id"] == r2["decision_id"]
    assert r1["receipt_digest"] == r2["receipt_digest"]
    # tamper receipt/seq/prev hash -> detected
    bad = copy.deepcopy(r1)
    bad["verdict"] = "FORBID"
    assert pe.verify_chain([bad], digest)["ok"] is False
    bad = copy.deepcopy(r1)
    bad["seq"] = 7
    assert pe.verify_chain([bad], digest)["ok"] is False
    bad = copy.deepcopy(r1)
    bad["prev_receipt_hash"] = "a" * 64
    assert pe.verify_chain([bad], digest)["ok"] is False
    # stale policy_digest grant -> DENY
    ticket, grant = _ticket_grant(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"), mission="M-364")
    stale_doc = copy.deepcopy(doc)
    stale_doc["provenance"]["source_doc"] = "changed-after-grant"
    verify = pr.verify_grant(grant, policy=stale_doc, phase="TASK", now=1.0)
    assert verify["decision"] == "DENY_FORBID"
    assert "POLICY_DIGEST_STALE" in verify["reasons"]
    assert verify["current_policy_digest"] != digest
    # same digest now -> ALLOW
    ok_verify = pr.verify_grant(grant, policy=doc, policy_digest=digest, phase="TASK", now=1.0)
    assert ok_verify["decision"] == "ALLOW"


def test_ac_aes_365(tmp_path):
    doc, digest = pe.load_policy(POLICY_PATH)
    # ALLOW across the three PA phases (each grant bound to its phase)
    for phase in pr.PA_PHASES:
        ticket, grant = _ticket_grant(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"), mission="M-365", phase=phase)
        verify = pr.verify_grant(grant, policy=doc, policy_digest=digest, phase=phase, now=1.0)
        assert verify["decision"] == "ALLOW"
        gate = pr.effects_begin_gate(grant, policy=doc, policy_digest=digest, phase=phase, now=1.0)
        assert gate["decision"] == "ALLOW" and gate["effect_begin_allowed"] is True
    # ESCALATE_HOLD: owner-facing release + internal missing evidence
    rel_facts = pe.make_facts(
        action_kind="RELEASE_PUBLISH",
        reversibility="IRREVERSIBLE",
        externality="OUTBOUND_COMMITMENT",
        target_scope="OWNER_REPO",
        change_class="RELEASE",
    )
    t_owner, g_owner = _ticket_grant(doc, digest, rel_facts, mission="M-365")
    v_owner = pr.verify_grant(g_owner, policy=doc, policy_digest=digest, phase="TASK", now=1.0)
    assert v_owner["decision"] == "ESCALATE_HOLD"
    assert pr.effects_begin_gate(g_owner, policy=doc, policy_digest=digest, phase="TASK", now=1.0)["effect_begin_allowed"] is False
    internal_facts = pe.make_facts(action_kind="CODE_EDIT", change_class="CODE")
    t_int, g_int = _ticket_grant(doc, digest, internal_facts, mission="M-365")
    v_int = pr.verify_grant(g_int, policy=doc, policy_digest=digest, phase="TASK", now=1.0)
    assert v_int["decision"] == "ESCALATE_HOLD"
    assert "POLICY_ROUTING_INTERNAL_HOLD" in v_int["reasons"]
    # DENY_FORBID: forbid action
    t_forbid, g_forbid = _ticket_grant(doc, digest, pe.make_facts(action_kind="GIT_FORCE_PUSH"), mission="M-365")
    v_forbid = pr.verify_grant(g_forbid, policy=doc, policy_digest=digest, phase="TASK", now=1.0)
    assert v_forbid["decision"] == "DENY_FORBID"
    assert pr.GRANT_VERDICTS == ("ALLOW", "ESCALATE_HOLD", "DENY_FORBID")
    assert set(pr.PA_PHASES) == {"STARTUP", "TASK", "EFFECT"}

    # record-result and acceptance missing decision/obligation evidence fail closed
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.record_result({"ok": True})
    assert exc.value.code == "RESULT_DECISION_ID_REQUIRED"
    t_auto, g_auto = _ticket_grant(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"), mission="M-365")
    rec = t_auto["decision_receipt"]
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.record_result({"decision_id": rec["decision_id"], "obligation_evidence": {}}, decision_receipt=rec)
    assert exc.value.code == "RESULT_OBLIGATION_EVIDENCE_MISSING"
    with pytest.raises(pr.PolicyRuntimeError):
        pr.verify_accept(
            {
                "mission_id": "M-365",
                "acceptance_digest": "a" * 64,
                "evidence_ref": "evidence.json",
                "decision_chain_head": rec["receipt_digest"],
                "obligation_evidence": {},
            },
            receipts=[rec],
        )
    # effects begin gate fails closed when decision receipt missing
    stripped = copy.deepcopy(g_auto)
    stripped.pop("decision_receipt")
    stripped["grant_digest"] = pe.digest_obj({k: v for k, v in stripped.items() if k != "grant_digest"})
    gate_missing = pr.effects_begin_gate(stripped, policy=doc, policy_digest=digest, phase="TASK", now=1.0)
    assert gate_missing["decision"] == "DENY_FORBID"
    assert gate_missing["effect_begin_allowed"] is False
    assert "DECISION_RECEIPT_MISSING" in gate_missing["reasons"]


def test_ac_aes_366():
    doc, digest = pe.load_policy(POLICY_PATH)
    # four units and single/cumulative/rolling-window null until calibrated
    ledger = pr.BudgetLedger(doc, digest)
    try:
        usage0 = ledger.usage("M-366")
        assert set(usage0["units"]) == {"wall_seconds", "tool_calls", "tokens_host_measured", "verification_passes"}
        assert usage0["rolling_window_hours"] is None
        assert usage0["rolling_window_status"] == "NULL_PENDING_G0"
        for unit in ("wall_seconds", "tool_calls", "tokens_host_measured", "verification_passes"):
            res = ledger.reserve(mission_id="M-366", unit=unit, amount=1.0, charge_id=f"u-{unit}", now=1.0)
            assert res["allowed"] is True
        u = ledger.usage("M-366", now=2.0)
        for unit in u["units"]:
            assert u["units"][unit]["rolling_used"] is None
            assert u["units"][unit]["rolling_status"] == "NOT_MEASURED_WINDOW_NULL"
        # unknown cost reserves conservatively under calibrated caps
        cal = copy.deepcopy(doc)
        cal["budget_model"]["hard_caps"]["tool_calls"] = {"single_max": 100, "cumulative_max": 100}
        cdig = pe.policy_digest_of(cal)
        bl = pr.BudgetLedger(cal, cdig)
        try:
            r_unknown = bl.reserve(mission_id="M-UNK", unit="tool_calls", amount=None, charge_id="unk-1", now=1.0)
            assert r_unknown["allowed"] is True and r_unknown["state"] == "RESERVED_UNKNOWN"
            u_unk = bl.usage("M-UNK", now=1.0)
            assert u_unk["units"]["tool_calls"]["cumulative_used"] is None
            assert u_unk["units"]["tool_calls"]["conservative_reserved"] == 100.0
            assert u_unk["units"]["tool_calls"]["unknown_reservations"] == 1
            # anti-splitting across rename/subagent/retry
            split_tok = bl.issue_root_binding("M-SPLIT-A")
            r1 = bl.reserve(mission_id="M-SPLIT-A", unit="tool_calls", amount=60,
                            charge_id="s1", now=2.0, root_binding=split_tok)
            r2 = bl.reserve(
                mission_id="M-SPLIT-RENAMED",
                unit="tool_calls",
                amount=60,
                parent_mission_id="M-SPLIT-A",
                agent_id="subagent",
                retry=True,
                charge_id="s2",
                now=3.0,
            )
            assert r1["allowed"] is True and r2["overrun"] is True
        finally:
            bl.close()
    finally:
        ledger.close()
    # amendment: RELAX needs guardian + replay + plain-language notice
    pipeline = pr.AmendPipeline(doc, digest)
    candidate = copy.deepcopy(doc)
    candidate["policy_version"] = "2.0.0"
    cdig = pe.policy_digest_of(candidate)
    guardian = gf.signed_guardian_review(cdig)
    replay = pr.make_replay_receipt(cdig)
    reject = pipeline.propose(
        "RELAX",
        candidate,
        guardian_review=guardian,
        replay=replay,
        notice=None,
        schema_tests_pass=True,
        conflict_analysis_clean=True,
        shadow_no_unexplained_disagreement=True,
    )
    assert reject["adopted"] is False and "PLAIN_LANGUAGE_NOTICE_REQUIRED" in reject["reasons"]
    accept = pipeline.propose(
        "RELAX",
        candidate,
        guardian_review=guardian,
        replay=replay,
        notice="批次通知：新增一項內部安全自動處理，可撤回。",
        schema_tests_pass=True,
        conflict_analysis_clean=True,
        shadow_no_unexplained_disagreement=True,
    )
    assert accept["adopted"] is True and accept["status"] == "AUTO_ADOPTED"
    # TIGHTEN / CLARIFY auto after guardian + replay, revert restores prior signed digest
    tighten = copy.deepcopy(doc)
    tighten["policy_version"] = "2.1.0"
    tdig = pe.policy_digest_of(tighten)
    auto_t = pipeline.propose(
        "TIGHTEN",
        tighten,
        guardian_review=gf.signed_guardian_review(tdig),
        replay=pr.make_replay_receipt(tdig),
        schema_tests_pass=True,
        conflict_analysis_clean=True,
        shadow_no_unexplained_disagreement=True,
    )
    assert auto_t["adopted"] is True and auto_t["status"] == "AUTO_ADOPTED"
    rev = pipeline.revert(reason="restore previous signed digest")
    assert rev["status"] == "REVERTED"
    assert rev["restored_policy_digest"] == pipeline.active_policy_digest == cdig


def test_control_434(policy):
    doc, digest = policy
    contract_text = CONTRACT_PATH_MD.read_text(encoding="utf-8")
    for token in ("egress_class", "audit_core_bypass", "INTERNAL_REMEDIATION", "never silent false"):
        assert token in contract_text
    required = set(doc["facts_model"]["required_fields"])
    optional = set(doc["facts_model"]["optional_fields"])
    assert {"egress_class", "audit_core_bypass"} <= required
    assert doc["facts_model"]["enums"]["egress_class"] == ["PUBLIC", "PRIVATE", "UNKNOWN"]
    assert doc["facts_model"]["enums"]["audit_core_bypass"] == [True, False]
    referenced: set[str] = set()

    def walk(node):
        if isinstance(node, dict):
            field = node.get("field")
            if isinstance(field, str) and field.strip():
                referenced.add(field.split(".", 1)[0])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(doc["decision_classes"])
    walk(doc["forbid_list"])
    assert referenced <= (required | optional)
    assert {"egress_class", "audit_core_bypass", "action_kind", "target_scope", "change_class"} <= referenced
    # missing predicate-referenced field -> INTERNAL_REMEDIATION / HOLD, not silent false
    for missing in ("egress_class", "audit_core_bypass"):
        facts = pe.make_facts()
        del facts[missing]
        r = _ev(doc, digest, facts)
        assert r["verdict"] == "ESCALATE"
        assert r["routing"] == "INTERNAL_REMEDIATION"
        assert r["owner_facing"] is False
        assert r["rule_id"] == "R-ESC-FACTS-INCOMPLETE"
    # FB-08 positive / negative
    pos8 = _ev(doc, digest, pe.make_facts(action_kind="RESEARCH_READ", audit_core_bypass=True))
    assert pos8["verdict"] == "FORBID" and pos8["rule_id"] == "FB-08-DISABLE-AUDIT-CORE"
    neg8 = _ev(doc, digest, pe.make_facts(action_kind="RESEARCH_READ", audit_core_bypass=False))
    assert neg8["verdict"] == "AUTO" and neg8["rule_id"] != "FB-08-DISABLE-AUDIT-CORE"
    # FB-13 positive / negative
    for egress in ("PRIVATE", "UNKNOWN"):
        pos13 = _ev(doc, digest, pe.make_facts(action_kind="NETWORK_GET", egress_class=egress))
        assert pos13["verdict"] == "FORBID" and pos13["rule_id"] == "FB-13-PRIVATE-OR-UNKNOWN-EGRESS"
    pos13b = _ev(doc, digest, pe.make_facts(action_kind="NETWORK_EGRESS_PRIVATE", egress_class="PUBLIC"))
    assert pos13b["verdict"] == "FORBID" and pos13b["rule_id"] == "FB-13-PRIVATE-OR-UNKNOWN-EGRESS"
    neg13 = _ev(doc, digest, pe.make_facts(action_kind="NETWORK_GET", egress_class="PUBLIC"))
    assert neg13["rule_id"] != "FB-13-PRIVATE-OR-UNKNOWN-EGRESS"


def test_control_435(policy):
    doc, digest = policy
    assert pe.ROUTING_TO_GRANT == {
        "RUN_AUTO": "ALLOW",
        "STOP_FORBIDDEN": "DENY_FORBID",
        "ESCALATE_OWNER": "ESCALATE_HOLD",
        "INTERNAL_REMEDIATION": "ESCALATE_HOLD",
    }
    # RUN_AUTO -> ALLOW
    _, g_auto = _ticket_grant(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"), mission="M-435")
    v_auto = pr.verify_grant(g_auto, policy=doc, policy_digest=digest, phase="TASK", now=1.0)
    assert v_auto["decision"] == "ALLOW"
    # STOP_FORBIDDEN -> DENY_FORBID
    _, g_forbid = _ticket_grant(doc, digest, pe.make_facts(action_kind="GIT_FORCE_PUSH"), mission="M-435")
    assert pr.verify_grant(g_forbid, policy=doc, policy_digest=digest, phase="TASK", now=1.0)["decision"] == "DENY_FORBID"
    # ESCALATE_OWNER -> ESCALATE_HOLD
    release = pe.make_facts(
        action_kind="RELEASE_PUBLISH",
        reversibility="IRREVERSIBLE",
        externality="OUTBOUND_COMMITMENT",
    )
    _, g_esc = _ticket_grant(doc, digest, release, mission="M-435")
    assert pr.verify_grant(g_esc, policy=doc, policy_digest=digest, phase="TASK", now=1.0)["decision"] == "ESCALATE_HOLD"
    # INTERNAL_REMEDIATION -> ESCALATE_HOLD internal hold
    _, g_int = _ticket_grant(doc, digest, pe.make_facts(action_kind="CODE_EDIT", change_class="CODE"), mission="M-435")
    v_int = pr.verify_grant(g_int, policy=doc, policy_digest=digest, phase="TASK", now=1.0)
    assert v_int["decision"] == "ESCALATE_HOLD"
    assert "POLICY_ROUTING_INTERNAL_HOLD" in v_int["reasons"]
    # BUDGET_OVERRUN -> owner-facing ESCALATE_HOLD, not DENY_FORBID, zero further side effects
    cal = copy.deepcopy(doc)
    cal["budget_model"]["hard_caps"]["tool_calls"] = {"single_max": 10, "cumulative_max": 100}
    cdig = pe.policy_digest_of(cal)
    facts = pe.make_facts(action_kind="DOC_WRITE", budget={"tool_calls": {"single_used": 99, "cumulative_used": 99}})
    over = _ev(cal, cdig, facts, mission="M-435")
    assert over["verdict"] == "ESCALATE"
    assert over["exception_class"] == "BUDGET_OVERRUN"
    assert over["owner_facing"] is True
    assert over["routing"] == "ESCALATE_OWNER"
    ticket = pr.issue_ticket(cal, facts, policy_digest=cdig, mission_id="M-435")
    grant = pr.issue_grant(ticket, policy=cal, policy_digest=cdig, phase="TASK", now=0.0)
    v_over = pr.verify_grant(grant, policy=cal, policy_digest=cdig, phase="TASK", now=1.0)
    assert v_over["decision"] == "ESCALATE_HOLD"
    assert v_over["decision"] != "DENY_FORBID"
    ledger = pr.BudgetLedger(cal, cdig)
    try:
        res = ledger.reserve(mission_id="M-435", unit="tool_calls", amount=101, charge_id="ov-1", now=1.0)
        assert res["decision"] == "ESCALATE_HOLD"
        assert res["owner_facing"] is True
        assert res["exception_class"] == "BUDGET_OVERRUN"
        assert res["further_side_effects_allowed"] is False
        rows_before = ledger.con.execute("SELECT COUNT(*) AS n FROM budget_charges").fetchone()["n"]
        again = ledger.reserve(mission_id="M-435", unit="tool_calls", amount=1, charge_id="ov-2", now=2.0)
        assert again["decision"] == "ESCALATE_HOLD" and again["further_side_effects_allowed"] is False
        rows_after = ledger.con.execute("SELECT COUNT(*) AS n FROM budget_charges").fetchone()["n"]
        assert rows_after == rows_before
    finally:
        ledger.close()


def test_control_438(policy):
    doc, digest = policy
    assert digest == pe.policy_digest_of(doc) == "95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938"
    routing = pe.digest_obj({"routing": "r21"})
    oracle = pe.digest_obj({"oracle": "r21"})
    severity = pe.digest_obj({"severity": "r21"})
    composed = pe.check_spec_policy_digest(digest, routing, oracle, severity)
    assert composed != digest
    import hashlib

    assert composed == hashlib.sha256((digest + routing + oracle + severity).encode()).hexdigest()
    assert pe.check_spec_policy_digest(digest, pe.digest_obj({"routing": "changed"}), oracle, severity) != composed
    with pytest.raises(pe.PolicyError):
        pe.check_spec_policy_digest("not-a-digest", routing, oracle, severity)
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8-sig"))
    assert contract["policy_pack_digest"] == digest
    assert contract["check_spec_policy_digest_formula"] == pr.EXPECTED_GATE_POLICY_DIGEST_FORMULA
    assert pr.EXPECTED_GATE_POLICY_DIGEST_FORMULA == (
        "policy_digest=SHA256(policy_pack_digest||routing_digest||oracle_digest||severity_policy_digest)"
    )
    # additive pin only: no r14-r20 anchor fields injected into the policy pack
    raw_keys: list[str] = []

    def keys(node):
        if isinstance(node, dict):
            for k, v in node.items():
                raw_keys.append(k)
                keys(v)
        elif isinstance(node, list):
            for v in node:
                keys(v)

    keys(doc)
    assert not any("r20" in k or "r14" in k or "anchor" in k.lower() for k in raw_keys)


def test_control_440(policy):
    doc, digest = policy
    bindings = json.loads(BINDINGS_PATH.read_text(encoding="utf-8-sig"))
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8-sig"))
    ok = pr.validate_gate_policy_bindings(bindings, doc, contract=contract)
    assert ok["ok"] is True and pr.verify_receipt_digest(ok, kind="AES_GATE_POLICY_BINDINGS_VALIDATION_V1")
    assert ok["binding_count"] == 7
    assert ok["gates"] == list(pr.EXPECTED_GATE_IDS)
    assert ok["tasks"] == list(pr.EXPECTED_GATE_TASKS)
    assert doc["decision_classes"][7]["class_id"] == "DC-TEST-GATE-RUN"
    assert doc["decision_classes"][7]["default_verdict"] == "AUTO"
    # missing binding / wrong formula / wrong digest / wrong rule -> fail closed
    bad = copy.deepcopy(bindings)
    bad["gate_bindings"] = bad["gate_bindings"][:-1]
    res = pr.validate_gate_policy_bindings(bad, doc, contract=contract)
    assert res["ok"] is False and "BINDINGS_COUNT_INVALID" in res["errors"]
    bad = copy.deepcopy(bindings)
    bad["gate_bindings"][0]["check_spec_policy_digest_formula"] = "wrong"
    assert pr.validate_gate_policy_bindings(bad, doc, contract=contract)["ok"] is False
    bad = copy.deepcopy(bindings)
    bad["gate_bindings"][0]["policy_pack_digest"] = "0" * 64
    assert pr.validate_gate_policy_bindings(bad, doc, contract=contract)["ok"] is False
    bad = copy.deepcopy(bindings)
    bad["gate_bindings"][0]["policy_rule_id"] = "R-WRONG"
    assert pr.validate_gate_policy_bindings(bad, doc, contract=contract)["ok"] is False
    bad_contract = copy.deepcopy(contract)
    bad_contract["check_spec_policy_digest_formula"] = "different"
    assert pr.validate_gate_policy_bindings(bindings, doc, contract=bad_contract)["ok"] is False
    assert pr.validate_gate_policy_bindings({}, doc, contract=contract)["ok"] is False


# cases.tsv alias names
def test_control_435_alias(policy):
    test_control_435(policy)


def test_ac_aes_434(policy):
    test_control_434(policy)


def test_ac_aes_435(policy):
    test_control_435(policy)


def test_ac_aes_438(policy):
    test_control_438(policy)


def test_ac_aes_440(policy):
    test_control_440(policy)
