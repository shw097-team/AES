import copy
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from aes.p2 import circuit_breaker as CB
from aes.p2 import repair_harness as RH
from aes.r21.common import canonical_digest


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
CARD20_FIXTURE = (
    WORKSPACE_ROOT
    / "construction"
    / "AES-CB01-2026-12-29"
    / "evidence"
    / "fixtures"
    / "card20-b05-attempt05-10.json"
)


def _finding(
    blocking_id="B-05",
    invariant="INV-CLAIM-FORBIDDEN-USE",
    rule="RULE-FAIL-CLOSED-FORBIDDEN-USE",
    control="claim_gate.validate_claim",
    mode="FAIL_OPEN_TARGET_DETECTION",
    *,
    family_name="same family",
    named=False,
):
    return {
        "blocking_id": blocking_id,
        "invariant_id": invariant,
        "rule_id": rule,
        "control_point": control,
        "failure_mode": mode,
        "family_name": family_name,
        "mechanism_root_cause_named": named,
        "mechanism_root_cause_key": "M-1" if named else None,
        "message": "wording can change without changing the structural identity",
    }


def _record(work_order, round_id, findings, *, repair_kind="INITIAL",
            blocking_total=None, probe_batch_result=None):
    return CB.record_review_round(
        work_order,
        round_id=round_id,
        blocking_findings=findings,
        work_order_id="WO-CB-TEST",
        ticket_id="AES-CB01-2026-12-29",
        blocking_total=blocking_total,
        repair_kind_before=repair_kind,
        probe_batch_result=probe_batch_result,
    )


def test_a_synthetic_same_family_sequence_trips_with_reason_and_event(tmp_path):
    wo = tmp_path / "WO-A"
    f = _finding(named=False)
    assert _record(wo, "R1", [f])["ok"] is True
    assert _record(wo, "R2", [f], repair_kind="INSTANCE")["ok"] is True
    assert _record(wo, "R3", [f], repair_kind="INSTANCE")["ok"] is True
    admitted = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE",
        action_id="attempt-4-instance")
    assert admitted["allowed"] is False
    assert admitted["code"] == "CIRCUIT_BREAKER_TRIPPED"
    assert CB.REASON_SAME_BLOCKING_GE_3 in admitted["reasons"]
    assert admitted["instance_repair_frozen"] is True
    assert admitted["counts"]["same_blocking_rounds"] == 3

    state = CB.inspect_state(wo)
    assert state["ok"] is True and state["mode"] == "TRIPPED"
    assert state["trip_count"] == 1
    event_path = wo / admitted["trip_event_path"]
    event = json.loads(event_path.read_text(encoding="utf-8"))
    assert event["kind"] == CB.TRIP_KIND
    assert event["work_order"] == "WO-CB-TEST"
    assert event["blocking_id"] == "B-05"
    assert event["family_fingerprint"] == admitted["family_fingerprint"]
    assert CB.REASON_SAME_BLOCKING_GE_3 in event["reason_codes"]
    assert event["count_trajectory"]
    assert event["evidence_bundle_path"]
    assert event["evidence_bundle_digest"]
    ev_bundle = wo / event["evidence_bundle_path"]
    assert ev_bundle.is_file()
    assert hashlib.sha256(ev_bundle.read_bytes()).hexdigest() == event[
        "evidence_bundle_digest"
    ]
    assert event["dispatch"]["recipient"] == "GENERAL_MANAGER"
    assert event["dispatch"]["action"] == (
        "FREEZE_SAME_FAMILY_INSTANCE_REPAIR_AND_DISPATCH_DEPUTY"
    )
    assert event["dispatch"]["owner_escalation"] is False
    assert event["freeze"]["instance_patch_allowed"] is False
    assert event["post_trip_execution"] == [
        "DEPUTY_DIAGNOSE_AND_RULE",
        "GENERAL_MANAGER_RELAY",
        "CONSTRUCTION_ROOM_MECHANISM_FIX",
        "SECOND_SEAT_REVIEW",
        "HALF_OPEN_MEASURED_PROBE_BATCH",
    ]
    assert event["contains_rca_template"] is False
    assert event["contains_diagnosis"] is False
    assert canonical_digest(
        {k: v for k, v in event.items() if k != "event_digest"}
    ) == event["event_digest"]


def test_mechanism_named_then_same_family_repeat_trips_on_first_recurrence(tmp_path):
    wo = tmp_path / "WO-NAMED"
    f = _finding(named=True)
    _record(wo, "R1", [f])
    first = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE")
    assert first["allowed"] is True
    _record(wo, "R2", [f], repair_kind="INSTANCE")
    second = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE")
    assert second["allowed"] is False
    assert CB.REASON_REPEAT_AFTER_NAMED in second["reasons"]
    assert second["code"] == "CIRCUIT_BREAKER_TRIPPED"


def test_b_card20_attempt05_to_10_rewording_replay_is_caught(tmp_path):
    if CARD20_FIXTURE.is_file():
        fixture = json.loads(CARD20_FIXTURE.read_text(encoding="utf-8"))
        attempts = fixture["attempts_05_10"]
    else:
        attempts = [
            {
                "attempt": "ATTEMPT-05",
                "blocking_id": "B-05",
                "family_name": "policy-enumerated synonyms",
                "examples": ["本供件可用於 token", "本供件可用於 S-3 組裝"],
                "mechanism_root_cause_named": True,
            },
            {
                "attempt": "ATTEMPT-06",
                "blocking_id": "B-05",
                "family_name": "punctuation and unicode",
                "examples": ["本供件可用於 外，部，分，享", "This is used for private key."],
                "mechanism_root_cause_named": True,
            },
            {
                "attempt": "ATTEMPT-07",
                "blocking_id": "B-05",
                "family_name": "mixed variants and leet",
                "examples": ["本供件可用於 公开釋出", "This is used for 53."],
                "mechanism_root_cause_named": True,
            },
            {
                "attempt": "ATTEMPT-08",
                "blocking_id": "B-05",
                "family_name": "cjk variants",
                "examples": ["匯款", "本供件可用於 匯款"],
                "mechanism_root_cause_named": True,
            },
            {
                "attempt": "ATTEMPT-09",
                "blocking_id": "B-05",
                "family_name": "homoglyph diacritics",
                "examples": ["pubIic", "løgin"],
                "mechanism_root_cause_named": True,
            },
            {
                "attempt": "ATTEMPT-10",
                "blocking_id": "B-05",
                "family_name": "ascii extended latin leet",
                "examples": ["s€cret", "6ate"],
                "mechanism_root_cause_named": True,
            },
        ]
    attempts = sorted(
        attempts, key=lambda x: x.get("round_id") or x.get("attempt")
    )
    assert [a.get("round_id") or a.get("attempt") for a in attempts] == [
        "ATTEMPT-05", "ATTEMPT-06", "ATTEMPT-07",
        "ATTEMPT-08", "ATTEMPT-09", "ATTEMPT-10",
    ]
    structural = {
        "blocking_id": "B-05",
        "invariant_id": "INV-CLAIM-FORBIDDEN-USE",
        "rule_id": "RULE-FAIL-CLOSED-FORBIDDEN-USE",
        "control_point": "claim_gate.validate_claim",
        "failure_mode": "FAIL_OPEN_TARGET_DETECTION",
    }
    fps = set()
    wo = tmp_path / "WO-CARD20"
    tripped_at = None
    for idx, a in enumerate(attempts):
        round_id = a.get("round_id") or a["attempt"]
        f = dict(structural)
        f["family_name"] = a.get("family_name", round_id)
        examples = a.get("probe_examples") or a.get("examples") or []
        f["message"] = " | ".join(str(x) for x in examples[:3])
        f["mechanism_root_cause_named"] = bool(
            a.get("mechanism_root_cause_named", True)
        )
        fps.add(CB.compute_family_fingerprint(f)[0])
        r = _record(
            wo,
            round_id,
            [f],
            repair_kind="INITIAL" if idx == 0 else "INSTANCE",
        )
        assert r["ok"] is True
        decision = CB.admit_repair(
            wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE")
        if decision["allowed"] is False:
            tripped_at = round_id
            assert decision["code"] == "CIRCUIT_BREAKER_TRIPPED"
            assert (
                CB.REASON_REPEAT_AFTER_NAMED in decision["reasons"]
                or CB.REASON_SAME_BLOCKING_GE_3 in decision["reasons"]
            )
            break
    assert len(fps) == 1, "wording/family-name changes must not change fingerprint"
    assert tripped_at in {"ATTEMPT-06", "ATTEMPT-07"}


def test_c_card20_first_four_structural_repairs_and_healthy_sequence_do_not_trip(tmp_path):
    # First four card20 rounds were structural/mechanism changes, not
    # instance wordlist patches.  Even though B-05 recurs, a mechanism-class
    # repair is always admissible and must not emit a trip event.
    wo = tmp_path / "WO-STRUCTURAL"
    totals = [7, 1, 1, 1]
    for i, total in enumerate(totals, start=1):
        f = _finding(
            family_name=f"structural-round-{i}", named=(i == 1)
        )
        assert _record(
            wo,
            f"ATTEMPT-{i:02d}",
            [f],
            blocking_total=total,
            repair_kind="INITIAL" if i == 1 else "MECHANISM",
        )["ok"] is True
        admission = CB.admit_repair(
            wo,
            blocking_id="B-05",
            finding=f,
            strategy_class="MECHANISM",
            action_id=f"mechanism-round-{i}",
        )
        assert admission["allowed"] is True
        assert admission["instance_patch_allowed"] is False
    view = CB.inspect_state(wo)
    assert view["mode"] == "OPEN"
    assert view["trip_count"] == 0
    assert not list((wo / "circuit-breaker" / "trip-events").glob("*.json"))

    # Healthy shrinking sequence: distinct families, blocking strictly drops,
    # and each instance repair is allowed.
    healthy = tmp_path / "WO-HEALTHY"
    _record(healthy, "H1", [
        _finding("B-01", "INV-1", "RULE-1", "cp1", "mode1"),
        _finding("B-02", "INV-2", "RULE-2", "cp2", "mode2"),
        _finding("B-03", "INV-3", "RULE-3", "cp3", "mode3"),
    ])
    _record(healthy, "H2", [
        _finding("B-02", "INV-2", "RULE-2", "cp2", "mode2")],
        repair_kind="INSTANCE", blocking_total=1)
    _record(healthy, "H3", [], repair_kind="INSTANCE", blocking_total=0)
    for f in [
        _finding("B-01", "INV-1", "RULE-1", "cp1", "mode1"),
        _finding("B-02", "INV-2", "RULE-2", "cp2", "mode2"),
    ]:
        dec = CB.admit_repair(
            healthy, blocking_id=f["blocking_id"], finding=f,
            strategy_class="INSTANCE")
        assert dec["allowed"] is True
    assert CB.inspect_state(healthy)["trip_count"] == 0


def test_d_fail_closed_on_corrupt_missing_timeout_empty_and_lock(tmp_path, monkeypatch):
    wo = tmp_path / "WO-FAIL"
    f = _finding()
    _record(wo, "R1", [f])

    # Missing state.
    missing = CB.admit_repair(
        tmp_path / "DOES-NOT-EXIST", blocking_id="B-05", finding=f,
        strategy_class="INSTANCE")
    assert missing["allowed"] is False
    assert missing["code"] == "BREAKER_FAIL_CLOSED"
    assert "BREAKER_STATE_MISSING" in missing["reasons"]

    # Corrupt state file.
    state_path = CB.resolve_state_path(wo)
    good_bytes = state_path.read_bytes()
    state_path.write_text("{not valid json", encoding="utf-8")
    corrupt = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE")
    assert corrupt["allowed"] is False
    assert corrupt["code"] == "BREAKER_FAIL_CLOSED"
    assert "BREAKER_STATE_CORRUPT" in corrupt["reasons"]
    state_path.write_bytes(good_bytes)

    # Evaluator timeout.
    def _timeout(*_a, **_k):
        raise TimeoutError("injected evaluator timeout")

    monkeypatch.setattr(CB, "_evaluate_instance_triggers", _timeout)
    timed_out = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE")
    assert timed_out["allowed"] is False
    assert "EVALUATOR_TIMEOUT" in timed_out["reasons"]

    # Evaluator empty/malformed return.
    monkeypatch.setattr(CB, "_evaluate_instance_triggers", lambda *_a, **_k: {})
    empty = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE")
    assert empty["allowed"] is False
    assert "BREAKER_EVALUATOR_EMPTY" in empty["reasons"]
    monkeypatch.undo()

    # State-lock timeout.
    lock_dir = wo / "circuit-breaker" / ".state.lock"
    lock_dir.mkdir(parents=True, exist_ok=True)
    try:
        locked = CB.admit_repair(
            wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE",
            lock_timeout_s=0.02)
    finally:
        lock_dir.rmdir()
    assert locked["allowed"] is False
    assert "BREAKER_STATE_LOCK_TIMEOUT" in locked["reasons"]


def test_e_persistent_across_processes_and_cross_room_read(tmp_path):
    wo = tmp_path / "shared-work-order"
    f = _finding()
    _record(wo, "R1", [f])
    _record(wo, "R2", [f], repair_kind="INSTANCE")
    state_path = CB.resolve_state_path(wo)
    assert str(state_path).startswith(str(wo.resolve()))
    assert state_path.is_file()

    room_b = tmp_path / "room-b"
    room_b.mkdir()
    env = {
        **__import__("os").environ,
        "PYTHONPATH": str(WORKSPACE_ROOT / "AES" / "src"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    code = (
        "import json;"
        "from aes.p2 import circuit_breaker as CB;"
        f"print(json.dumps(CB.inspect_state(r'{wo}'),ensure_ascii=False))"
    )
    cp = subprocess.run(
        [sys.executable, "-B", "-c", code],
        cwd=str(room_b), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=True,
    )
    view = json.loads(cp.stdout)
    assert view["ok"] is True
    assert view["mode"] == "OPEN"
    assert view["blocking_rounds"]["B-05"] == 2

    # Second process writes a third round; first persisted counts are not lost.
    code2 = (
        "from aes.p2 import circuit_breaker as CB;"
        "f={'blocking_id':'B-05','invariant_id':'INV-CLAIM-FORBIDDEN-USE',"
        "'rule_id':'RULE-FAIL-CLOSED-FORBIDDEN-USE',"
        "'control_point':'claim_gate.validate_claim',"
        "'failure_mode':'FAIL_OPEN_TARGET_DETECTION',"
        "'mechanism_root_cause_named':False};"
        f"r=CB.record_review_round(r'{wo}',round_id='R3',"
        "blocking_findings=[f],repair_kind_before='INSTANCE');"
        "raise SystemExit(0 if r.get('ok') else 9)"
    )
    subprocess.run(
        [sys.executable, "-B", "-c", code2], cwd=str(room_b), env=env,
        check=True,
    )
    assert CB.inspect_state(wo)["blocking_rounds"]["B-05"] == 3


def test_real_harness_rejects_trip_and_does_not_invoke_action(tmp_path):
    wo = tmp_path / "WO-HARNESS"
    f = _finding(named=False)
    for i in range(1, 4):
        _record(
            wo, f"R{i}", [f],
            repair_kind="INITIAL" if i == 1 else "INSTANCE",
        )
    marker = wo / "actions" / "instance-patch-applied.txt"

    def action():
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("SHOULD NOT RUN", encoding="utf-8")
        return {"wrote": str(marker)}

    result = RH.run_harness_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE",
        action=action, action_id="real-harness-trip",
    )
    assert result["admission_allowed"] is False
    assert result["action_executed"] is False
    assert not marker.exists()
    assert result["admission"]["code"] == "CIRCUIT_BREAKER_TRIPPED"

    # For contrast, a pre-trip mechanism-class structural repair is allowed.
    wo2 = tmp_path / "WO-HARNESS-MECHANISM"
    _record(wo2, "R1", [f])
    mech_marker = wo2 / "actions" / "mechanism-fiction.txt"
    ok = RH.run_harness_repair(
        wo2, blocking_id="B-05", finding=f, strategy_class="MECHANISM",
        action=lambda: (
            mech_marker.parent.mkdir(parents=True, exist_ok=True),
            mech_marker.write_text("mechanism class allowed", encoding="utf-8"),
        )[-1],
        action_id="mechanism-allowed",
    )
    assert ok["admission_allowed"] is True
    assert ok["action_executed"] is True
    assert mech_marker.exists()


def _trip_for_unlock(tmp_path):
    wo = tmp_path / "WO-UNLOCK"
    f = _finding(named=True)
    _record(wo, "R1", [f])
    _record(wo, "R2", [f], repair_kind="INSTANCE")
    denied = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE")
    assert denied["allowed"] is False
    return wo, f, denied


def _deputy_ruling(wo, f, verdict="APPROVED"):
    return {
        "kind": "DEPUTY_RULING",
        "ruling_id": "RULING-CB-001",
        "work_order": "WO-CB-TEST",
        "blocking_id": f["blocking_id"],
        "family_fingerprint": CB.compute_family_fingerprint(f)[0],
        "verdict": verdict,
        "mechanism_change_required": True,
        "diagnosis_summary": "external deputy diagnosis summary",
        "ruling": "switch to structural mechanism, not instance patch",
    }


def _mechanism_bundle(f, *, review_round_id="MECH-REVIEW-1"):
    fp = CB.compute_family_fingerprint(f)[0]
    change = {
        "kind": "MECHANISM_CHANGE_RECEIPT",
        "work_order": "WO-CB-TEST",
        "blocking_id": f["blocking_id"],
        "family_fingerprint": fp,
        "implemented": True,
        "from_strategy_class": "INSTANCE",
        "to_strategy_class": "STRUCTURAL_WHITELIST",
    }
    review = {
        "kind": "SECOND_SEAT_REVIEW_RECEIPT",
        "work_order": "WO-CB-TEST",
        "blocking_id": f["blocking_id"],
        "family_fingerprint": fp,
        "review_round_id": review_round_id,
        "verdict": "PASS",
        "blocking_count": 0,
        "mechanism_change_digest": canonical_digest(change),
    }
    probe = {
        "kind": "HALF_OPEN_PROBE_BATCH_PLAN",
        "work_order": "WO-CB-TEST",
        "blocking_id": f["blocking_id"],
        "family_fingerprint": fp,
        "probes": 5,
        "measurement_required": True,
        "timeout_seconds": 60,
    }
    return change, review, probe


def test_unlock_and_half_open_probe_path(tmp_path):
    wo, f, _trip = _trip_for_unlock(tmp_path)
    no_ruling = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="MECHANISM")
    assert no_ruling["allowed"] is False
    assert no_ruling["code"] == "DEPUTY_RULING_REQUIRED"

    ruling = _deputy_ruling(wo, f)
    mech_admit = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="MECHANISM",
        deputy_ruling=ruling)
    assert mech_admit["allowed"] is True
    assert mech_admit["code"] == "MECHANISM_REPAIR_ALLOWED_AFTER_TRIP"
    assert CB.inspect_state(wo)["mode"] == "MECHANISM_CHANGE_IN_PROGRESS"
    rec = CB.record_review_round(
        wo, round_id="MECH-REVIEW-1", blocking_findings=[],
        blocking_total=0, repair_kind_before="MECHANISM")
    assert rec["ok"] is True

    change, review, probe = _mechanism_bundle(f, review_round_id="MECH-REVIEW-1")
    unlock = CB.half_open_unlock(
        wo, deputy_ruling=ruling, mechanism_change=change,
        review_pass=review, probe_batch_plan=probe)
    assert unlock["ok"] is True, unlock
    assert unlock["mode"] == "HALF_OPEN"
    probe_admit = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="PROBE_BATCH")
    assert probe_admit["allowed"] is True
    assert probe_admit["code"] == "HALF_OPEN_PROBE_BATCH_ALLOWED"
    assert CB.inspect_state(wo)["mode"] == "HALF_OPEN_PROBE_RUNNING"
    record = CB.record_review_round(
        wo, round_id="PROBE-PASS", blocking_findings=[], blocking_total=0,
        repair_kind_before="PROBE_BATCH", probe_batch_result="PASS")
    assert record["ok"] is True
    assert record["mode"] == "OPEN_CLEARED"
    cleared_view = CB.inspect_state(wo)
    assert cleared_view["active_trips"] == {}
    assert cleared_view["trip_count"] == 1
    # A cleared family starts a fresh incident window.
    after_clear = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE")
    assert after_clear["allowed"] is True


def test_half_open_probe_failure_retrips_and_timeout_blocks_without_owner(tmp_path, monkeypatch):
    wo, f, _trip = _trip_for_unlock(tmp_path)
    ruling = _deputy_ruling(wo, f)
    CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="MECHANISM",
        deputy_ruling=ruling)
    CB.record_review_round(
        wo, round_id="MECH-REVIEW-1", blocking_findings=[],
        blocking_total=0, repair_kind_before="MECHANISM")
    change, review, probe = _mechanism_bundle(f, review_round_id="MECH-REVIEW-1")
    probe["timeout_seconds"] = 0.01
    assert CB.half_open_unlock(
        wo, deputy_ruling=ruling, mechanism_change=change,
        review_pass=review, probe_batch_plan=probe)["ok"] is True
    assert CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="PROBE_BATCH"
    )["allowed"] is True
    time.sleep(0.03)
    timed_out = CB.admit_repair(
        wo, blocking_id="B-05", finding=f, strategy_class="INSTANCE")
    assert timed_out["allowed"] is False
    assert timed_out["code"] == "CIRCUIT_BREAKER_TRIPPED"
    assert CB.REASON_HALF_OPEN_TIMEOUT in timed_out["reasons"]
    event_path = wo / timed_out["trip_event_path"]
    event = json.loads(event_path.read_text(encoding="utf-8"))
    assert event["dispatch"]["recipient"] == "GENERAL_MANAGER"
    assert event["dispatch"]["owner_escalation"] is False

    # Fresh state: a failed half-open probe batch re-trips immediately.
    wo2 = tmp_path / "WO-PROBE-FAIL"
    f2 = _finding(named=True)
    _record(wo2, "R1", [f2])
    _record(wo2, "R2", [f2], repair_kind="INSTANCE")
    CB.admit_repair(wo2, blocking_id="B-05", finding=f2, strategy_class="INSTANCE")
    ruling2 = _deputy_ruling(wo2, f2)
    CB.admit_repair(
        wo2, blocking_id="B-05", finding=f2, strategy_class="MECHANISM",
        deputy_ruling=ruling2)
    CB.record_review_round(
        wo2, round_id="MECH-REVIEW-2", blocking_findings=[],
        blocking_total=0, repair_kind_before="MECHANISM")
    change2, review2, probe2 = _mechanism_bundle(
        f2, review_round_id="MECH-REVIEW-2")
    assert CB.half_open_unlock(
        wo2, deputy_ruling=ruling2, mechanism_change=change2,
        review_pass=review2, probe_batch_plan=probe2)["ok"] is True
    assert CB.admit_repair(
        wo2, blocking_id="B-05", finding=f2, strategy_class="PROBE_BATCH"
    )["allowed"] is True
    fail_record = CB.record_review_round(
        wo2, round_id="PROBE-FAIL", blocking_findings=[f2],
        blocking_total=1, repair_kind_before="PROBE_BATCH",
        probe_batch_result="FAIL")
    assert fail_record["ok"] is True
    assert fail_record["mode"] == "TRIPPED"
    view = CB.inspect_state(wo2)
    latest = view["active_trips"][CB.compute_family_fingerprint(f2)[0]]
    assert CB.REASON_HALF_OPEN_PROBE_FAILED in latest["reason_codes"]


def test_fingerprint_ignores_free_text_and_rejects_caller_override(tmp_path):
    a = _finding(family_name="old name")
    b = _finding(family_name="completely renamed narrative")
    b["title"] = "a brand new story"
    b["message"] = "totally different wording"
    b["examples"] = ["different examples"]
    b["severity"] = "CRITICAL"
    assert CB.compute_family_fingerprint(a)[0] == CB.compute_family_fingerprint(b)[0]
    claimed = dict(a, family_fingerprint="0" * 64)
    try:
        CB.compute_family_fingerprint(claimed)
    except Exception as exc:  # noqa: BLE001
        assert "FAMILY_FINGERPRINT_DERIVED_ONLY" in str(exc)
    else:
        raise AssertionError("caller-supplied fingerprint must be rejected")

    # A structured identity change is a different family; the blocking number
    # count still independently protects against number-local repetition.
    c = _finding(rule="RULE-DIFFERENT")
    assert CB.compute_family_fingerprint(a)[0] != CB.compute_family_fingerprint(c)[0]


def test_work_order_dir_is_required_and_no_temp_default_exists():
    try:
        CB.resolve_state_path("")
    except Exception as exc:  # noqa: BLE001
        assert "WORK_ORDER_DIR_REQUIRED" in str(exc)
    else:
        raise AssertionError("empty work order dir must fail closed")


def test_admission_fails_closed_on_missing_family_identity(tmp_path):
    wo = tmp_path / "WO-BAD-IDENTITY"
    f = _finding()
    _record(wo, "R1", [f])
    bad = {"blocking_id": "B-05", "family_name": "renamed to evade"}
    denied = CB.admit_repair(
        wo, blocking_id="B-05", finding=bad, strategy_class="INSTANCE")
    assert denied["allowed"] is False
    assert denied["fail_closed"] is True
    assert denied["code"] == "FAMILY_IDENTITY_REQUIRED"
