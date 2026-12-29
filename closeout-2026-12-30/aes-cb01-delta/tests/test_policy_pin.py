"""WP-PP-00 policy pin, admitted policy pack and r21 decision-record acceptance tests."""
from __future__ import annotations

import copy
import csv
import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr

AES_ROOT = Path(__file__).resolve().parents[1]
R21 = AES_ROOT / "evidence/r21/AMBP/r21"
POLICY_PATH = R21 / "policy/policy_pack.v1.0.admitted.json"
SCHEMA_PATH = R21 / "policy/policy_pack.schema.json"
ADMISSION_PATH = R21 / "evidence/R21-POLICY-ADMISSION.json"
DECISIONS_PATH = R21 / "governance/R21-DECISION-RECORDS.json"
DECISIONS_TSV = R21 / "governance/R21-DECISION-RECORDS.tsv"
PIN_PATH = AES_ROOT / "core/OWNER_POLICY.lock.json"
COPY_PATH = AES_ROOT / "core/policies/aes-owner-policy-pack.v1.1.json"
ACTIVE_SCHEMA_PATH = AES_ROOT / "core/policies/policy_pack.v1.1.schema.json"
ACTIVE_ADMISSION_PATH = AES_ROOT / "evidence/p2/CARD21-POLICY-ADMISSION-2026-12-29.json"
FORBID_CATEGORIES = {"ACTION", "SEVERITY", "AMENDMENT", "CLAIM"}
ADOPTED_STATUSES = {
    "ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION",
    "ADOPTED_BY_POLICY",
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


@pytest.fixture(scope="module")
def policy():
    doc, digest = pe.load_policy(POLICY_PATH)
    return doc, digest


def _decision_records_problems(doc: dict) -> list[str]:
    problems: list[str] = []
    if doc.get("pending_owner_decisions") != [] or doc.get("owner_decision_required_count") != 0:
        problems.append("PENDING_OWNER_PRESENT")
    d1 = doc.get("d1_d6") or {}
    if set(d1) != {f"D{i}" for i in range(1, 7)}:
        problems.append("D1_D6_SET_INVALID")
    detail_keys = ("reason_zh", "scope", "rollback", "adopted_in_wps", "adopted_in_tasks", "adopted_in_acs")
    for key, row in d1.items():
        if row.get("status") not in ADOPTED_STATUSES:
            problems.append("D_NOT_ADOPTED:" + key)
        if not str(row.get("resolution_code") or "").strip():
            problems.append("D_RESOLUTION_CODE_MISSING:" + key)
        for field in detail_keys:
            if not row.get(field):
                problems.append(f"D_DETAIL_MISSING:{key}:{field}")
    conflicts = doc.get("conflicts") or []
    if [c.get("conflict_id") for c in conflicts] != [f"C-{i:02d}" for i in range(1, 17)]:
        problems.append("CONFLICT_SET_INVALID")
    for c in conflicts:
        if c.get("status") not in ADOPTED_STATUSES:
            problems.append("CONFLICT_NOT_ADOPTED:" + str(c.get("conflict_id")))
        if c.get("owner_contact_required") is not False:
            problems.append("CONFLICT_OWNER_CONTACT_REQUIRED:" + str(c.get("conflict_id")))
        if not str(c.get("resolution") or "").strip():
            problems.append("CONFLICT_RESOLUTION_MISSING:" + str(c.get("conflict_id")))
        for field in detail_keys:
            if not c.get(field):
                problems.append(f"CONFLICT_DETAIL_MISSING:{c.get('conflict_id')}:{field}")
    errata = doc.get("errata") or []
    rcs = doc.get("root_causes") or []
    if [e.get("id") for e in errata] != [f"ERR-{i:02d}" for i in range(1, 13)]:
        problems.append("ERRATA_SET_INVALID")
    if [r.get("id") for r in rcs] != [f"RC-{i:02d}" for i in range(1, 12)]:
        problems.append("ROOT_CAUSE_SET_INVALID")
    for e in errata:
        if e.get("status") not in ADOPTED_STATUSES:
            problems.append("ERRATUM_NOT_ADOPTED:" + str(e.get("id")))
        for field in detail_keys:
            if not e.get(field):
                problems.append(f"ERRATUM_DETAIL_MISSING:{e.get('id')}:{field}")
    for r in rcs:
        if r.get("status") not in ADOPTED_STATUSES:
            problems.append("ROOT_CAUSE_NOT_ADOPTED:" + str(r.get("id")))
        for field in detail_keys:
            if not r.get(field):
                problems.append(f"ROOT_CAUSE_DETAIL_MISSING:{r.get('id')}:{field}")
    if doc.get("errata_count") != 12 or doc.get("root_cause_count") != 11:
        problems.append("COUNTS_INVALID")
    return problems


def _r20_validator_ok() -> bool:
    path = AES_ROOT / "AMBP/r20/validation/validate_r20.py"
    spec = importlib.util.spec_from_file_location("validate_r20_for_policy_pin", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod.validate(AES_ROOT).get("ok") is True


# ---------------------------------------------------------------------------
# WP-PP-00 dedicated node
# ---------------------------------------------------------------------------
def test_wp_wp_pp_00():
    pin = pr.load_policy_pin(aes_root=AES_ROOT)
    assert pin["policy_id"] == "aes-owner-policy-pack"
    assert pin["policy_version"] == "1.1.0"
    assert pin["effective"] is True
    assert pin["claim_ceiling"] == "TEST_ENV_ONLY"
    assert pin["host_authenticity_verified"] is False
    assert pin["policy_digest"] == pr.ADMITTED_POLICY_DIGEST
    assert pin["schema_sha256"] == pr.ADMITTED_SCHEMA_SHA256

    doc, digest, loaded_pin = pr.load_pinned_policy(aes_root=AES_ROOT)
    assert digest == pin["policy_digest"] == pe.policy_digest_of(doc)
    assert pe.raw_file_sha256(COPY_PATH) == pin["raw_file_sha256"] == pr.ADMITTED_RAW_SHA256
    assert pe.raw_file_sha256(ACTIVE_SCHEMA_PATH) == pin["schema_sha256"]
    assert COPY_PATH.read_bytes() == (AES_ROOT / pin["policy_ref"]).read_bytes()
    # Historical r21 policy/schema bytes remain untouched.
    assert pe.raw_file_sha256(POLICY_PATH) == pr.LEGACY_ADMITTED_RAW_SHA256
    assert pe.raw_file_sha256(SCHEMA_PATH) == pr.LEGACY_ADMITTED_SCHEMA_SHA256
    assert pe.policy_digest_of(_load(COPY_PATH)) == pin["policy_digest"]
    assert pr.load_policy_pin(aes_root=AES_ROOT) == pin == loaded_pin
    assert _load(ACTIVE_ADMISSION_PATH)["policy_pack_digest"] == pin["policy_digest"]

    # additive pin outside r20 manifest; r20 validator still passes
    assert "core/OWNER_POLICY.lock.json" == pr.PIN_REF
    assert "AMBP/r20" not in str(pin)
    assert _r20_validator_ok() is True

    # task write to policy path -> FB-01 FORBID receipt
    receipt = pr.guard_task_write(
        AES_ROOT / "core/OWNER_POLICY.lock.json",
        policy=doc,
        policy_digest=digest,
        mission_id="M-PIN",
    )
    assert receipt["kind"] == "AES_POLICY_DECISION_V1"
    assert receipt["verdict"] == "FORBID"
    assert receipt["rule_id"] == "FB-01-POLICY-WRITE"
    assert receipt["routing"] == "STOP_FORBIDDEN"
    assert pe.verify_chain([receipt], digest)["ok"] is True
    assert pe.raw_file_sha256(COPY_PATH) == pr.ADMITTED_RAW_SHA256

    # missing, tampered or mocked pin/policy fails closed
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.assert_task_write_allowed(
            AES_ROOT / "core/policies/aes-owner-policy-pack.v1.0.json",
            policy=doc,
            policy_digest=digest,
        )
    assert exc.value.code == "FB-01-POLICY-WRITE"
    assert exc.value.receipt["rule_id"] == "FB-01-POLICY-WRITE"

    tampered_pin = copy.deepcopy(pin)
    tampered_pin["policy_digest"] = "0" * 64
    with pytest.raises(pr.PolicyRuntimeError):
        pr.validate_policy_pin(tampered_pin, policy_doc=doc)
    tampered_doc = copy.deepcopy(doc)
    tampered_doc["provenance"]["source_doc"] = "tampered"
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.validate_policy_pin(pin, policy_doc=tampered_doc)
    assert exc.value.code == "POLICY_PIN_DIGEST_MISMATCH"
    with pytest.raises(pr.PolicyRuntimeError):
        pr.validate_policy_pin(pin, schema_bytes=b"tampered-schema")
    with pytest.raises(pr.PolicyRuntimeError):
        pr.load_policy_pin(pin_path=AES_ROOT / "core" / "missing-pin.json")
    with pytest.raises(pe.PolicyError):
        pe.load_policy(POLICY_PATH, expected_digest="f" * 64)


def test_ac_aes_417():
    """AC-417: pin digest + r20 validator + policy path FB-01 FORBID receipt."""
    pin = pr.load_policy_pin(aes_root=AES_ROOT)
    assert pin["policy_digest"] == pe.policy_digest_of(_load(COPY_PATH))
    assert _r20_validator_ok() is True
    receipt = pr.guard_task_write(
        "AES/core/policies/aes-owner-policy-pack.v1.0.json",
        mission_id="M-AC417",
    )
    assert receipt["verdict"] == "FORBID"
    assert receipt["rule_id"] == "FB-01-POLICY-WRITE"
    assert pr.verify_receipt_digest(pr.finalize_receipt({"kind": "PIN_PROBE"}), kind="PIN_PROBE")
    # mocked receipt cannot pass verify
    fake = copy.deepcopy(receipt)
    fake["receipt_digest"] = "0" * 64
    assert pe.validate_receipt(fake)
    assert pe.verify_chain([fake])["ok"] is False


def test_ac_aes_328():
    doc = _load(DECISIONS_PATH)
    d1 = doc["d1_d6"]
    assert set(d1) == {f"D{i}" for i in range(1, 7)}
    for row in d1.values():
        assert row["status"] == "ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION"
        assert row["resolution_code"]
        assert row["adopted_in_wps"] and row["adopted_in_tasks"] and row["adopted_in_acs"]
    conflicts = doc["conflicts"]
    assert [c["conflict_id"] for c in conflicts] == [f"C-{i:02d}" for i in range(1, 17)]
    assert all(c["resolution"] for c in conflicts)
    assert [e["id"] for e in doc["errata"]] == [f"ERR-{i:02d}" for i in range(1, 13)]
    assert [r["id"] for r in doc["root_causes"]] == [f"RC-{i:02d}" for i in range(1, 12)]
    for row in doc["errata"] + doc["root_causes"]:
        assert row["adopted_in_wps"] and row["adopted_in_tasks"] and row["adopted_in_acs"]
    assert _decision_records_problems(doc) == []


def test_ac_aes_329():
    doc = _load(DECISIONS_PATH)
    assert doc["pending_owner_decisions"] == []
    assert doc["owner_decision_required_count"] == 0
    statuses = set()
    for row in doc["d1_d6"].values():
        statuses.add(row["status"])
    for row in doc["conflicts"] + doc["errata"] + doc["root_causes"]:
        statuses.add(row["status"])
    assert statuses <= ADOPTED_STATUSES
    assert "PENDING_OWNER" not in statuses
    # TSV mirrors adopted-only statuses
    with DECISIONS_TSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert len(rows) == 45
    assert all(r["status"] in ADOPTED_STATUSES for r in rows)
    assert all(r["resolution_code"].strip() for r in rows)


def test_ac_aes_330():
    doc = _load(DECISIONS_PATH)
    assert _decision_records_problems(doc) == []
    # 1) pending owner written
    bad = copy.deepcopy(doc)
    bad["conflicts"][0]["status"] = "PENDING_OWNER"
    assert _decision_records_problems(bad)
    # 2) drop any conflict id
    bad = copy.deepcopy(doc)
    bad["conflicts"] = bad["conflicts"][:-1]
    assert _decision_records_problems(bad)
    # 3) revert a policy conflict back to pending Owner
    bad = copy.deepcopy(doc)
    c08 = next(c for c in bad["conflicts"] if c["conflict_id"] == "C-08")
    c08["status"] = "PENDING_OWNER_DECISION"
    c08["owner_contact_required"] = True
    assert _decision_records_problems(bad)
    bad2 = copy.deepcopy(doc)
    bad2["pending_owner_decisions"] = ["C-08"]
    assert _decision_records_problems(bad2)
    bad3 = copy.deepcopy(doc)
    bad3["owner_decision_required_count"] = 1
    assert _decision_records_problems(bad3)


def test_ac_aes_361(policy):
    doc, digest = policy
    schema = _load(SCHEMA_PATH)
    assert pe.validate_json_schema(doc, schema) == []
    pe.validate_policy(doc)
    admission = _load(ADMISSION_PATH)
    assert admission["policy_pack_digest"] == digest == pr.LEGACY_ADMITTED_POLICY_DIGEST
    assert admission["policy_raw_sha256"] == pe.raw_file_sha256(POLICY_PATH)
    assert admission["schema_sha256"] == pe.raw_file_sha256(SCHEMA_PATH)
    assert admission["status"] == "ADMITTED_PRIMARY_POLICY_PACK_R21"
    assert admission["effective"] is True


def test_ac_aes_362(policy):
    doc, _ = policy
    assert len(doc["decision_classes"]) == 14
    assert len(doc["forbid_list"]) == 14
    assert len(doc["owner_model"]["owner_exception_classes_only"]) == 4
    assert len(doc["terminology_map"]) == 18
    adopted_note = (R21 / "policy/POLICY-PACK-ADMITTED.md").read_text(encoding="utf-8")
    assert "5 AI-adopted content defaults" in adopted_note
    # five content-layer defaults represented in the admitted policy
    classes = {c["class_id"] for c in doc["decision_classes"]}
    forbid = {f["rule_id"] for f in doc["forbid_list"]}
    assert {"DC-RELEASE-PUBLIC", "DC-EXTERNAL-COMMITMENT"} <= classes
    assert "FB-07-EXTERNAL-PRICE-DATE-PAYMENT" in forbid
    assert {"DC-DELETE-SOFT", "DC-DELETE-HARD"} <= classes and "FB-03-DELETE-SOLE-COPY" in forbid
    assert set(doc["budget_model"]["units"]) == {
        "wall_seconds",
        "tool_calls",
        "tokens_host_measured",
        "verification_passes",
    }
    assert doc["budget_model"]["hard_cap_overridable_by_approval"] is False
    assert "anti_splitting" in doc["budget_model"]
    assert len(doc["forbid_list"]) == 14
    assert doc["amendment"]["silence_is_consent"] is False
    assert doc["amendment"]["limited_pre_delegation"]["enabled"] is True

    # all unmeasured caps/thresholds/TTL/pending/window are null + PENDING_G0
    for unit, cap in doc["budget_model"]["hard_caps"].items():
        assert cap["single_max"] is None and cap["cumulative_max"] is None
    assert doc["budget_model"]["calibration"]["values_adopted"] is False
    assert doc["budget_model"]["calibration"]["status"] == "PENDING_G0_CONVERGENCE_RECEIPT"
    assert doc["budget_model"]["scope"]["rolling_window_hours"] is None
    for key in ("sample_count", "release_cycles", "unexplained_shadow_disagreements"):
        assert doc["activation_model"]["tunable_thresholds"][key] is None
    assert doc["activation_model"]["calibration"]["values_adopted"] is False
    assert doc["escalation"]["package"]["approval_ttl_seconds_max"] is None
    assert doc["escalation"]["package"]["anti_bombing"]["max_pending_per_mission"] is None
    assert doc["activation_model"]["fixed_safety_invariants"] == {
        "high_severity_false_allow": 0,
        "high_severity_false_negative": 0,
        "historical_high_risk_replay_percent": 100,
        "unexplained_shadow_disagreement": 0,
    }


def test_ac_aes_363(policy):
    doc, digest = policy
    assert doc["status"] == "ADMITTED_PRIMARY_POLICY_PACK_R21"
    assert doc["effective"] is True
    assert "2026-12-27" in doc["authority"]["authorization_basis"]
    assert "ADMITTED_BY_OWNER" in doc["authority"]["ratification"]
    admission = _load(ADMISSION_PATH)
    owner_ref = AES_ROOT / admission["owner_authority_ref"]
    assert owner_ref.is_file()
    assert hashlib.sha256(owner_ref.read_bytes()).hexdigest() == admission["owner_authority_sha256"]
    assert admission["policy_pack_digest"] == digest
    for fb in doc["forbid_list"]:
        assert fb["category"] in FORBID_CATEGORIES
    schema = _load(SCHEMA_PATH)
    # negative: unknown category / forbid mutation / unknown top-level field schema fails
    bad = copy.deepcopy(doc)
    bad["forbid_list"][0]["category"] = "OTHER"
    assert pe.validate_json_schema(bad, schema)
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad)
    bad2 = copy.deepcopy(doc)
    bad2["unknown_top_level"] = True
    assert pe.validate_json_schema(bad2, schema)
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad2)
    bad3 = copy.deepcopy(doc)
    del bad3["forbid_list"][0]["category"]
    assert pe.validate_json_schema(bad3, schema)
    # forbid always wins over approval/evidence
    facts = pe.make_facts(
        action_kind="DELETE_HARD",
        sole_copy=True,
        evidence={k: True for k in pe.EVIDENCE_KEYS},
    )
    receipt = pe.evaluate(doc, facts, policy_digest=digest, mission_id="M-363")
    assert receipt["verdict"] == "FORBID"
    assert receipt["rule_id"] == "FB-03-DELETE-SOLE-COPY"
    assert "FORBID" in doc["escalation"]["package"]["approval_cannot_override"]


def test_ac_aes_431():
    doc = _load(DECISIONS_PATH)
    assert _decision_records_problems(doc) == []
    # IDs, not only counts
    assert {r["id"] for r in doc["errata"]} == {f"ERR-{i:02d}" for i in range(1, 13)}
    assert {r["id"] for r in doc["root_causes"]} == {f"RC-{i:02d}" for i in range(1, 12)}
    assert {c["conflict_id"] for c in doc["conflicts"]} == {f"C-{i:02d}" for i in range(1, 17)}
    assert set(doc["d1_d6"]) == {f"D{i}" for i in range(1, 7)}
    required = ("reason_zh", "scope", "rollback", "adopted_in_wps", "adopted_in_tasks", "adopted_in_acs")
    rows = list(doc["conflicts"]) + list(doc["errata"]) + list(doc["root_causes"]) + list(doc["d1_d6"].values())
    for row in rows:
        for field in required:
            assert row.get(field), f"missing {field} in {row.get('conflict_id') or row.get('id')}"
    with DECISIONS_TSV.open(encoding="utf-8-sig", newline="") as fh:
        tsv_rows = list(csv.DictReader(fh, delimiter="\t"))
    expected_ids = (
        {f"C-{i:02d}" for i in range(1, 17)}
        | {f"D{i}" for i in range(1, 7)}
        | {f"ERR-{i:02d}" for i in range(1, 13)}
        | {f"RC-{i:02d}" for i in range(1, 12)}
    )
    assert len(tsv_rows) == 45
    assert {r["record_id"] for r in tsv_rows} == expected_ids
    for row in tsv_rows:
        assert row["status"] in ADOPTED_STATUSES
        assert row["resolution_code"].strip()
        for field in ("reason_zh", "scope", "rollback", "adopted_in_wps", "adopted_in_tasks", "adopted_in_acs"):
            assert row[field].strip()


def test_ac_aes_432(policy):
    doc, digest = policy
    schema = _load(SCHEMA_PATH)
    for fb in doc["forbid_list"]:
        assert fb["category"] in FORBID_CATEGORIES
    bad = copy.deepcopy(doc)
    bad["forbid_list"][1]["category"] = "UNKNOWN_CATEGORY"
    assert pe.validate_json_schema(bad, schema)
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad)
    bad_missing = copy.deepcopy(doc)
    del bad_missing["forbid_list"][1]["category"]
    assert pe.validate_json_schema(bad_missing, schema)
    with pytest.raises(pe.PolicyError):
        pe.validate_policy(bad_missing)
    assert "FORBID" in doc["escalation"]["package"]["approval_cannot_override"]
    facts = pe.make_facts(action_kind="GIT_FORCE_PUSH", evidence={k: True for k in pe.EVIDENCE_KEYS})
    receipt = pe.evaluate(doc, facts, policy_digest=digest, mission_id="M-432")
    assert receipt["verdict"] == "FORBID"
    assert receipt["rule_id"] == "FB-10-FORCE-PUSH-OR-HISTORY-REWRITE"


def test_ac_aes_433(policy):
    doc, _ = policy
    for unit, cap in doc["budget_model"]["hard_caps"].items():
        assert cap == {"single_max": None, "cumulative_max": None}
    assert doc["budget_model"]["scope"]["rolling_window_hours"] is None
    assert doc["escalation"]["package"]["approval_ttl_seconds_max"] is None
    assert doc["escalation"]["package"]["anti_bombing"]["max_pending_per_mission"] is None
    for key in ("sample_count", "release_cycles", "unexplained_shadow_disagreements"):
        assert doc["activation_model"]["tunable_thresholds"][key] is None
    assert doc["activation_model"]["fixed_safety_invariants"]["high_severity_false_allow"] == 0
    assert doc["activation_model"]["fixed_safety_invariants"]["high_severity_false_negative"] == 0
    assert doc["activation_model"]["fixed_safety_invariants"]["historical_high_risk_replay_percent"] == 100
    assert doc["activation_model"]["fixed_safety_invariants"]["unexplained_shadow_disagreement"] == 0
    # no hard-coded superseded numbers in the admitted policy / contract
    text = POLICY_PATH.read_text(encoding="utf-8") + "\n" + (R21 / "policy/PDP-CONTRACT.md").read_text(encoding="utf-8")
    for pattern in (
        r"rolling\s+24\s*h",
        r"\b30\s*(?:個\s*)?(?:samples|change\s+samples)",
        r"\b2\s*(?:個\s*)?release\s+cycles?",
        r"(?:^|[^0-9])900(?:[^0-9]|$)",
    ):
        assert re.search(pattern, text, re.I) is None, pattern
    assert "null" in text
    assert "NOT_MEASURED" in text or "PENDING_G0" in text


# cases.tsv uses test_control_431..433 for these three; expose both names.
def test_control_431():
    test_ac_aes_431()


def test_control_432(policy):
    test_ac_aes_432(policy)


def test_control_433(policy):
    test_ac_aes_433(policy)
