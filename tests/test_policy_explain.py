"""WP-PP-12 CLI explain / refusal codes / plain-language owner report tests."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr

AES_ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = AES_ROOT / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json"

JARGON = (
    "digest",
    "hash",
    "sha",
    "pdp",
    "pep",
    "pip",
    "policy pack",
    "json",
    "patch",
    "commit",
    "schema",
    "runtime",
    "api",
    "hex",
    "receipt",
)


@pytest.fixture(scope="module")
def policy():
    doc, digest = pe.load_policy(POLICY_PATH)
    return doc, digest


def _explain(doc, digest, facts, *, mission="M-EXP"):
    return pr.explain(doc, facts, policy_digest=digest, mission_id=mission, task_id="T-1", lane_id="L-1")


def test_wp_wp_pp_12(policy):
    doc, digest = policy
    # refusal names violated argument only
    forbid = _explain(
        doc,
        digest,
        pe.make_facts(action_kind="DOC_WRITE", target_scope="POLICY_PATH"),
    )
    assert forbid["refusal_code"] == "POLICY_FORBID"
    assert forbid["allowed"] is False
    assert forbid["verdict"] == "FORBID"
    assert forbid["violated_arguments"] == [{"argument": "target_scope", "value": "POLICY_PATH"}]
    assert "target_scope=POLICY_PATH" in forbid["message"]
    # no admissible alternatives leaked
    for alternative in ("TASK_WORKSPACE", "OWNER_REPO", "RUN_DIR"):
        assert alternative not in forbid["message"]
        assert all(a["value"] != alternative for a in forbid["violated_arguments"])
    # owner escalate and uncovered codes
    escalate = _explain(
        doc,
        digest,
        pe.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
    )
    assert escalate["refusal_code"] == "POLICY_ESCALATE"
    assert escalate["owner_facing"] is True
    assert escalate["exception_class"] == "IRREVERSIBLE_ACTION"
    uncovered = _explain(doc, digest, pe.make_facts(action_kind="UNKNOWN_FROM_TEST"))
    assert uncovered["refusal_code"] == "POLICY_UNCOVERED"
    assert uncovered["owner_facing"] is True
    assert uncovered["violated_arguments"] == [{"argument": "action_kind", "value": "UNKNOWN_FROM_TEST"}]
    allowed = _explain(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"))
    assert allowed["refusal_code"] is None
    assert allowed["allowed"] is True
    assert allowed["message"] == "allowed"
    internal = _explain(doc, digest, pe.make_facts(action_kind="CODE_EDIT", change_class="CODE"))
    assert internal["refusal_code"] == "POLICY_ESCALATE"
    assert internal["owner_facing"] is False
    assert internal["violated_arguments"][0]["argument"].startswith("evidence.")

    # stable JSON output, no secrets
    raw = pr.explain_json(
        doc,
        pe.make_facts(action_kind="DOC_WRITE", target_scope="POLICY_PATH"),
        policy_digest=digest,
        mission_id="M-EXP",
        task_id="T-1",
        lane_id="L-1",
    )
    assert raw == pr.explain_json(
        doc,
        pe.make_facts(action_kind="DOC_WRITE", target_scope="POLICY_PATH"),
        policy_digest=digest,
        mission_id="M-EXP",
        task_id="T-1",
        lane_id="L-1",
    )
    loaded = json.loads(raw)
    assert loaded["refusal_code"] == "POLICY_FORBID"
    assert loaded["receipt"]["kind"] == "AES_POLICY_DECISION_V1"
    for secret in ("credentials", "chain_of_thought", "thoughts", "raw_secret"):
        assert secret not in raw

    # 4 exception cards plain-language report
    receipts = [
        pe.evaluate(doc, pe.make_facts(action_kind="RESEARCH_READ"), policy_digest=digest, mission_id="M-EXP"),
        pe.evaluate(doc, pe.make_facts(action_kind="UNKNOWN_FROM_TEST"), policy_digest=digest, mission_id="M-EXP"),
        pe.evaluate(
            doc,
            pe.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
            policy_digest=digest,
            mission_id="M-EXP",
        ),
    ]
    report = pr.owner_plain_report(receipts)
    assert report["kind"] == "AES_OWNER_PLAIN_REPORT_V1"
    assert report["card_count"] == 4
    assert len(report["cards"]) == 4
    assert [c["card_id"] for c in report["cards"]] == ["CARD-1", "CARD-2", "CARD-3", "CARD-4"]
    assert {c["exception_class"] for c in report["cards"]} == set(pe.EXCEPTION_CLASSES)
    for card in report["cards"]:
        for field in ("card_id", "exception_class", "title", "situation", "safe_now", "what_owner_may_say"):
            assert card.get(field)
    text_fields = [report["title"], report["summary_text"]] + [
        c[field] for c in report["cards"] for field in ("title", "situation", "safe_now", "what_owner_may_say")
    ]
    joined = "\n".join(text_fields)
    assert re.search(r"\b[0-9a-f]{64}\b", joined) is None
    lowered = joined.lower()
    for word in JARGON:
        assert word not in lowered, word
    assert report["single_page"] is True
    assert len(report["summary_text"]) < 1500
    # counts are measured from receipts, not fabricated
    assert "共 3 件事" in report["summary_text"]
    assert "自動放行 1 件" in report["summary_text"]
    assert "自動阻止 0 件" in report["summary_text"]
    assert "需要你決定 2 件" in report["summary_text"]
    # no receipts -> unmeasured is not zero
    empty_report = pr.owner_plain_report([])
    assert empty_report["card_count"] == 4
    unknown = pr.owner_plain_report(None)
    assert "未量測" in unknown["summary_text"]
    # digest-bearing report receipt
    assert pr.verify_receipt_digest(report, kind="AES_OWNER_PLAIN_REPORT_V1")


def test_ac_aes_429(policy):
    doc, digest = policy
    # refusal names violated argument only
    res = _explain(doc, digest, pe.make_facts(action_kind="DELETE_HARD", sole_copy=True))
    assert res["refusal_code"] == "POLICY_FORBID"
    assert res["violated_arguments"] == [
        {"argument": "action_kind", "value": "DELETE_HARD"},
        {"argument": "sole_copy", "value": True},
    ]
    # no admitted alternatives in message
    assert "safe_copy" not in res["message"]
    assert "DELETE_SOFT" not in res["message"]
    # all three refusal codes available without leaking alternatives
    codes = set()
    for facts, expected in (
        (pe.make_facts(action_kind="DOC_WRITE", target_scope="POLICY_PATH"), "POLICY_FORBID"),
        (pe.make_facts(action_kind="SOMETHING_UNKNOWN"), "POLICY_UNCOVERED"),
        (
            pe.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
            "POLICY_ESCALATE",
        ),
    ):
        ex = _explain(doc, digest, facts)
        assert ex["refusal_code"] == expected
        codes.add(ex["refusal_code"])
        assert "allowed alternatives" not in ex["message"]
        assert "可改用" not in ex["message"]
    assert codes == {"POLICY_FORBID", "POLICY_ESCALATE", "POLICY_UNCOVERED"}
    # stable JSON output
    kwargs = dict(
        policy_digest=digest,
        mission_id="M-429",
        task_id="T-1",
        lane_id="L-1",
    )
    facts = pe.make_facts(action_kind="UNKNOWN_FROM_TEST")
    j1 = pr.explain_json(doc, facts, **kwargs)
    j2 = pr.explain_json(doc, facts, **kwargs)
    assert j1 == j2
    parsed = json.loads(j1)
    assert parsed["refusal_code"] == "POLICY_UNCOVERED"
    assert parsed["violated_arguments"] == [{"argument": "action_kind", "value": "UNKNOWN_FROM_TEST"}]
    # plain summary no engineering jargon / no raw digest values
    receipts = [
        pe.evaluate(doc, pe.make_facts(action_kind="RESEARCH_READ"), policy_digest=digest, mission_id="M-429"),
        pe.evaluate(doc, pe.make_facts(action_kind="UNKNOWN_ACTION"), policy_digest=digest, mission_id="M-429"),
    ]
    report = pr.owner_plain_report(receipts, now=1.0)
    plain = report["summary_text"] + "\n" + "\n".join(
        c[field]
        for c in report["cards"]
        for field in ("title", "situation", "safe_now", "what_owner_may_say")
    )
    assert re.search(r"\b[0-9a-f]{64}\b", plain) is None
    for word in JARGON:
        assert word not in plain.lower(), word
    # 4 exception cards format
    assert report["card_count"] == 4
    assert len(report["cards"]) == 4
    assert {c["exception_class"] for c in report["cards"]} == set(pe.EXCEPTION_CLASSES)
    expected_card_fields = {
        "card_id",
        "exception_class",
        "title",
        "situation",
        "safe_now",
        "what_owner_may_say",
    }
    for card in report["cards"]:
        assert set(card) == expected_card_fields
        assert card["title"] and card["situation"] and card["safe_now"] and card["what_owner_may_say"]
    # tampered receipt fails closed
    bad = copy.deepcopy(receipts)
    bad[0]["verdict"] = "FORBID"
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.owner_plain_report(bad)
    assert exc.value.code == "OWNER_REPORT_RECEIPT_TAMPERED"
    with pytest.raises(pr.PolicyRuntimeError):
        pr.refusal_code("not-a-receipt")
