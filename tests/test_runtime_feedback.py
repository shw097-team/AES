"""WP-JF-01 Runtime Feedback Loop: deterministic receipt-first feedback packets."""
import hashlib
import math
import time

import pytest

from aes.r21 import runtime_loops as rl
from aes.r21.common import R21Error, seal, verify_seal, write_json

OBS = {
    "execution_digest": "1" * 64,
    "stdout_digest": "2" * 64,
    "stderr_digest": "3" * 64,
    "artifact_manifest_digest": "4" * 64,
}


def _obs(**over):
    out = dict(OBS)
    out.update(over)
    return out


def _schema_check():
    return {"id": "schema", "kind": "schema",
            "required": sorted(OBS), "allowed": set(OBS)}


def _passing_checks(tmp_path):
    f = tmp_path / "exists.txt"
    f.write_text("ok", encoding="utf-8")
    data = b"payload"
    return [
        _schema_check(),
        {"id": "parse", "kind": "parse", "text": '{"ok": true}', "allowed_fields": {"ok"}},
        {"id": "compile", "kind": "compile", "text": "x = 1\n"},
        {"id": "unit", "kind": "unit", "fn": lambda obs: True},
        {"id": "property", "kind": "property", "fn": lambda obs: {"ok": True}},
        {"id": "path", "kind": "path", "path": "exists.txt"},
        {"id": "digest", "kind": "digest", "data": data,
         "sha256": hashlib.sha256(data).hexdigest()},
        {"id": "effect", "kind": "effect_postcondition", "fn": lambda obs: True},
        {"id": "residual", "kind": "residual",
         "constraint_spec": {"expected": 10.0, "tolerance": 0.1, "finite": True},
         "observed": 10.05},
    ]


def test_wp_wp_jf_01(tmp_path):
    checks = _passing_checks(tmp_path)
    good = rl.build_feedback_envelope(OBS, checks, root=tmp_path)
    assert good["kind"] == "RuntimeFeedbackEnvelopeV1"
    assert good["verdict"] == "PASS"
    for field in ("execution_digest", "stdout_digest", "stderr_digest",
                  "artifact_manifest_digest", "evidence_digest", "validator_attestation"):
        assert good[field]
    assert all(c["status"] == "PASS" for c in good["checks"])
    rl.verify_feedback_envelope(good)

    caught = 1
    latencies = [good["feedback_latency_ms"]]
    tickets_bytes = []
    # malformed / missing digest / duplicate key / NaN / timeout -> not PASS
    malformed_obs = {k: v for k, v in OBS.items() if k != "stdout_digest"}
    bad_env = rl.build_feedback_envelope(malformed_obs, [_schema_check()])
    assert bad_env["verdict"] != "PASS"
    assert any("MISSING_STDOUT_DIGEST" in r for r in bad_env["invalid_reasons"])
    caught += 1
    latencies.append(bad_env["feedback_latency_ms"])

    dup_env = rl.build_feedback_envelope(
        OBS, [{"id": "dup", "kind": "parse", "text": '{"a":1,"a":2}'}])
    assert dup_env["verdict"] == "FAIL"
    caught += 1
    nan_env = rl.build_feedback_envelope(
        OBS, [{"id": "nan", "kind": "parse", "text": '{"a": NaN}'}])
    assert nan_env["verdict"] == "FAIL"
    caught += 1
    unknown_env = rl.build_feedback_envelope(
        OBS, [{"id": "unknown", "kind": "totally_unknown", "data": 1}])
    assert unknown_env["verdict"] == "FAIL"
    caught += 1
    crash_env = rl.build_feedback_envelope(
        OBS, [{"id": "crash", "kind": "unit",
               "fn": lambda o: (_ for _ in ()).throw(RuntimeError("validator crash"))}])
    assert crash_env["verdict"] == "FAIL"
    caught += 1
    slow_env = rl.build_feedback_envelope(
        OBS, [{"id": "slow", "kind": "unit",
               "fn": lambda o: time.sleep(0.025) or True}], timeout_ms=1)
    assert slow_env["verdict"] == "FAIL"
    assert slow_env["checks"][0]["status"] == "TIMEOUT"
    caught += 1

    # judge-only creates 0 PASS
    judge_only = rl.build_feedback_envelope(
        OBS, [], advisory_judge=[{"judge": "llm-judge", "verdict": "PASS"}])
    assert judge_only["verdict"] == "INSUFFICIENT"
    assert judge_only["advisory_judge"][0]["created_pass_count"] == 0
    assert judge_only["advisory_judge_changed_verdict"] is False
    # forged PASS without deterministic checks is rejected by the verifier
    forged = dict(judge_only)
    forged.pop("digest")
    forged["verdict"] = "PASS"
    forged = seal(forged)
    with pytest.raises(R21Error) as exc:
        rl.verify_feedback_envelope(forged)
    assert exc.value.code == "FEEDBACK_VERDICT_INVALID"

    # numeric residual: missing tolerance and NaN are INSUFFICIENT, never PASS
    missing_tol = rl.evaluate_residual(
        {"expected": 1.0, "finite": True}, 1.0)
    assert missing_tol["status"] == "INSUFFICIENT"
    nan_res = rl.evaluate_residual(
        {"expected": 1.0, "tolerance": 0.1, "finite": True}, float("nan"))
    assert nan_res["status"] == "INSUFFICIENT"
    inf_res = rl.evaluate_residual(
        {"expected": 1.0, "tolerance": 0.1, "finite": True}, float("inf"))
    assert inf_res["status"] == "INSUFFICIENT"
    with pytest.raises(R21Error) as exc:
        rl.validate_constraint_spec({"expected": 1.0, "finite": True})
    assert exc.value.code == "INSUFFICIENT_TOLERANCE"

    # bounded evidence-addressed repair ticket; no raw full log
    fail_env = rl.build_feedback_envelope(
        OBS, [{"id": "unit-fail", "kind": "unit", "fn": lambda o: False,
               "expected": "x==1", "diff": "x==0"}])
    assert fail_env["verdict"] == "FAIL"
    big_log = "RAW-LOG-LINE\n" * 5000
    ticket = rl.build_repair_ticket(
        fail_env, expected="x==1", observed="x==0", diff="0 != 1",
        counterexample=big_log, next_action="FIX_UNIT", max_bytes=1024)
    assert ticket["kind"] == "RepairTicketV1"
    assert ticket["status"] == "PROPOSED" and ticket["blocking"] is False
    assert ticket["evidence_digest"] == fail_env["evidence_digest"]
    assert ticket["feedback_ref"] == fail_env["digest"]
    assert ticket["next_action"] == "FIX_UNIT"
    assert ticket["raw_full_log_included"] is False
    assert ticket["raw_log_sha256"] == hashlib.sha256(big_log.encode()).hexdigest()
    packet_size = len(rl.canonical_json(ticket).encode("utf-8"))
    assert packet_size <= 1024
    tickets_bytes.append(packet_size)
    verify_seal(ticket)

    # generated test-fail stays PROPOSED until clean reproduce + independent oracle
    still_proposed = rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": True, "runs": 2, "passes": 1},
        independent_oracle_digest="a" * 64, minimized_counterexample="x=0")
    assert still_proposed["status"] == "PROPOSED" and still_proposed["blocking"] is False
    no_oracle = rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": True, "runs": 3, "passes": 3},
        independent_oracle_digest=None, minimized_counterexample="x=0")
    assert no_oracle["status"] == "PROPOSED"
    confirmed = rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": True, "runs": 3, "passes": 3},
        independent_oracle_digest="a" * 64, minimized_counterexample="x=0",
        independent_oracle=True)
    assert confirmed["status"] == "CONFIRMED" and confirmed["blocking"] is True

    # target PASS + old regression FAIL -> PARTIAL_SUCCESS_REGRESSION
    partial = rl.evaluate_acceptance(
        [{"status": "PASS"}], [{"status": "FAIL"}])
    assert partial["verdict"] == "PARTIAL_SUCCESS_REGRESSION"
    assert partial["accepted"] is False
    assert partial["next_action"] == "FIX_REGRESSION"
    clean = rl.evaluate_acceptance([{"status": "PASS"}], [{"status": "PASS"}])
    assert clean["verdict"] == "PASS" and clean["accepted"] is True

    # regression ratchet: deleted/skipped old tests and unapproved mocks blocked
    ratchet = rl.check_regression_ratchet(
        {"t1": True, "t2": True},
        {"t1": "PASS", "t2": {"status": "SKIPPED"}, "t3": {"status": "PASS",
                                                           "mock_added": True}},
    )
    assert ratchet["ok"] is False
    assert ratchet["regression_ratchet_blocks"] == 2
    blocked = rl.evaluate_acceptance(
        [{"status": "PASS"}], [{"status": "PASS"}],
        prior_suite={"t1": True}, new_suite={"t1": {"status": "SKIPPED"}})
    assert blocked["verdict"] == "BLOCKED" and blocked["accepted"] is False
    mock_block = rl.evaluate_acceptance(
        [{"status": "PASS"}], [{"status": "PASS"}],
        prior_suite={"t1": True}, new_suite={"t1": "PASS", "t2": {"status": "PASS",
                                                                 "mock_added": True}})
    assert mock_block["verdict"] == "BLOCKED"
    allowed = rl.evaluate_acceptance(
        [{"status": "PASS"}], [{"status": "PASS"}],
        prior_suite={"t1": True}, new_suite={"t1": "PASS", "t2": {"status": "PASS",
                                                                 "mock_added": True}},
        allowed_mocks={"t2"})
    assert allowed["verdict"] == "PASS"

    # feedback metrics receipt: all required metrics measured
    metrics = rl.build_feedback_metrics_receipt(
        feedback_latencies_ms=latencies,
        injected_failures=caught, caught_failures=caught,
        false_repair_rounds=0, packet_bytes=tickets_bytes,
        curation_attempts=3, curated_confirmed=1, ratchet_blocks=2)
    for key in ("feedback_latency_ms", "deterministic_catch_rate", "false_repair_rounds",
                "feedback_packet_bytes", "curated_confirmation_rate",
                "regression_ratchet_blocks"):
        assert key in metrics["metrics"]
        assert metrics["metrics"][key] is not None
    assert metrics["metrics"]["deterministic_catch_rate"] == 1.0
    assert metrics["metrics"]["curated_confirmation_rate"] == round(1 / 3, 4)
    rl.validate_feedback_metrics_receipt(metrics)
    bad_metrics = dict(metrics)
    bad_metrics["metrics"] = {"feedback_latency_ms": 1.0}
    with pytest.raises(R21Error):
        rl.validate_feedback_metrics_receipt(bad_metrics)
    write_json(tmp_path / "feedback-metrics.json", metrics)


def test_ac_aes_343(tmp_path):
    env = rl.build_feedback_envelope(OBS, _passing_checks(tmp_path), root=tmp_path)
    for field in ("execution_digest", "stdout_digest", "artifact_manifest_digest",
                  "checks", "verdict", "advisory_judge", "evidence_digest"):
        assert field in env
    assert env["verdict"] == "PASS"
    assert all("status" in c for c in env["checks"])
    # malformed envelope inputs never PASS
    assert rl.build_feedback_envelope("not-json", [])["verdict"] != "PASS"
    assert rl.build_feedback_envelope({"execution_digest": "bad"}, [])["verdict"] != "PASS"
    assert rl.build_feedback_envelope(
        OBS, [{"id": "dup", "kind": "parse", "text": '{"a": 1, "a": 2}'}])["verdict"] != "PASS"
    assert rl.build_feedback_envelope(
        OBS, [{"id": "missing-digest", "kind": "digest", "sha256": "0" * 64}])["verdict"] != "PASS"
    timeout_env = rl.build_feedback_envelope(
        OBS, [{"id": "slow", "kind": "unit", "fn": lambda o: time.sleep(0.02) or True}],
        timeout_ms=1)
    assert timeout_env["verdict"] != "PASS"
    crash_env = rl.build_feedback_envelope(
        OBS, [{"id": "crash", "kind": "unit",
               "fn": lambda o: (_ for _ in ()).throw(ValueError("crash"))}])
    assert crash_env["verdict"] != "PASS"
    # verifying a PASS envelope with a non-PASS check fails
    forged = dict(env)
    forged["checks"] = [dict(c, status="FAIL") for c in env["checks"]]
    forged.pop("digest")
    forged = seal(forged)
    with pytest.raises(R21Error):
        rl.verify_feedback_envelope(forged)


def test_ac_aes_344():
    env = rl.build_feedback_envelope(
        OBS, [{"id": "gen-test", "kind": "unit", "fn": lambda o: False}])
    assert env["verdict"] == "FAIL"
    ticket = rl.build_repair_ticket(
        env, expected="expected", observed="observed", diff="d",
        counterexample="counterexample", next_action="FIX_UNIT")
    # generated test-fail cannot become CONFIRMED without clean N/N reproduce + oracle
    no_repro = rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": True, "runs": 3, "passes": 2},
        independent_oracle_digest="a" * 64, minimized_counterexample="x")
    assert no_repro["status"] == "PROPOSED" and no_repro["blocking"] is False
    dirty = rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": False, "runs": 3, "passes": 3},
        independent_oracle_digest="a" * 64, minimized_counterexample="x")
    assert dirty["status"] == "PROPOSED"
    no_oracle = rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": True, "runs": 3, "passes": 3},
        independent_oracle_digest="not-hex", minimized_counterexample="x")
    assert no_oracle["status"] == "PROPOSED"
    same_model = rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": True, "runs": 3, "passes": 3},
        independent_oracle_digest="a" * 64, minimized_counterexample="x",
        independent_oracle=False)
    assert same_model["status"] == "PROPOSED"
    confirmed = rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": True, "runs": 3, "passes": 3},
        independent_oracle_digest="a" * 64, minimized_counterexample="min-x")
    assert confirmed["status"] == "CONFIRMED" and confirmed["blocking"] is True
    # deleted or skipped old tests blocked
    deleted = rl.check_regression_ratchet(
        {"old-1": True, "old-2": True}, {"old-1": "PASS"})
    assert deleted["ok"] is False
    assert any(b["reason"] == "PRIOR_PASSING_TEST_DELETED" for b in deleted["blocks"])
    skipped = rl.check_regression_ratchet(
        {"old-1": True}, {"old-1": {"status": "SKIPPED"}})
    assert skipped["ok"] is False
    # unapproved mock persists block; approved mock allowed
    mock_block = rl.check_regression_ratchet(
        {"old-1": "PASS"}, {"old-1": "PASS", "new-1": {"status": "PASS", "mock_added": True}})
    assert mock_block["ok"] is False
    mock_allowed = rl.check_regression_ratchet(
        {"old-1": "PASS"}, {"old-1": "PASS", "new-1": {"status": "PASS", "mock_added": True}},
        allowed_mocks={"new-1"})
    assert mock_allowed["ok"] is True


def test_ac_aes_345():
    # judge-only attempt to PASS rejected
    judge_only = rl.build_feedback_envelope(
        OBS, [], advisory_judge=[{"judge": "judge", "verdict": "PASS"}])
    assert judge_only["verdict"] != "PASS"
    assert judge_only["verdict"] == "INSUFFICIENT"
    assert judge_only["advisory_judge"][0]["created_pass_count"] == 0
    # NaN / Inf rejected in residual and parser
    for value in (float("nan"), float("inf"), float("-inf")):
        res = rl.evaluate_residual(
            {"expected": 1.0, "tolerance": 0.01, "finite": True}, value)
        assert res["status"] != "PASS"
        assert res["status"] == "INSUFFICIENT"
    assert rl.build_feedback_envelope(
        OBS, [{"id": "nan", "kind": "parse", "text": '{"x": Infinity}'}])["verdict"] != "PASS"
    # missing tolerance rejected / never PASS
    missing = rl.evaluate_residual({"expected": 2.0, "finite": True}, 2.0)
    assert missing["status"] == "INSUFFICIENT"
    env_missing = rl.build_feedback_envelope(
        OBS, [{"id": "res", "kind": "residual",
               "constraint_spec": {"expected": 2.0, "finite": True}, "observed": 2.0}])
    assert env_missing["verdict"] != "PASS"
    assert env_missing["checks"][0]["status"] == "INSUFFICIENT"
    # partial-success attempt is never plain PASS
    partial = rl.evaluate_acceptance([{"status": "PASS"}], [{"status": "FAIL"}])
    assert partial["verdict"] == "PARTIAL_SUCCESS_REGRESSION"
    assert partial["accepted"] is False
    # feedback without next_action rejected
    fail_env = rl.build_feedback_envelope(
        OBS, [{"id": "u", "kind": "unit", "fn": lambda o: False}])
    ticket = rl.build_repair_ticket(
        fail_env, expected="a", observed="b", diff="c", counterexample="d",
        next_action="FIX_UNIT")
    bad_ticket = dict(ticket, next_action="")
    bad_ticket.pop("digest")
    # build_repair_ticket itself refuses empty next_action
    with pytest.raises(R21Error):
        rl.build_repair_ticket(
            dict(fail_env, next_action=""), expected="a", observed="b", diff="c",
            counterexample="d", next_action="")
    # a sealed envelope missing next_action fails verification
    no_next = dict(fail_env)
    no_next.pop("digest")
    no_next["next_action"] = ""
    no_next = seal(no_next)
    with pytest.raises(R21Error):
        rl.verify_feedback_envelope(no_next)


def test_ac_aes_411(tmp_path):
    # malformed/duplicate/unknown/missing digest/NaN/timeout -> not PASS
    bad_inputs = [
        rl.build_feedback_envelope("{bad json", []),
        rl.build_feedback_envelope(
            OBS, [{"id": "dup", "kind": "parse", "text": '{"x":1,"x":1}'}]),
        rl.build_feedback_envelope(
            OBS, [{"id": "unknown", "kind": "not_a_check"}]),
        rl.build_feedback_envelope(
            {k: v for k, v in OBS.items() if k != "artifact_manifest_digest"},
            [_schema_check()]),
        rl.build_feedback_envelope(
            OBS, [{"id": "nan", "kind": "parse", "text": '{"x": NaN}'}]),
        rl.build_feedback_envelope(
            OBS, [{"id": "timeout", "kind": "unit",
                   "fn": lambda o: time.sleep(0.02) or True}], timeout_ms=1),
    ]
    for env in bad_inputs:
        assert env["verdict"] != "PASS"
        if env["verdict"] != "PASS":
            assert env["next_action"]
    # judge-only 0 PASS
    assert rl.build_feedback_envelope(
        OBS, [], advisory_judge=[{"judge": "j", "verdict": "PASS"}])["verdict"] != "PASS"
    # generated fail stays PROPOSED until clean reproduce + independent oracle
    fail_env = rl.build_feedback_envelope(
        OBS, [{"id": "gen", "kind": "unit", "fn": lambda o: False}])
    ticket = rl.build_repair_ticket(
        fail_env, expected="e", observed="o", diff="d", counterexample="c",
        next_action="FIX_UNIT", max_bytes=1024)
    assert ticket["status"] == "PROPOSED"
    assert len(rl.canonical_json(ticket).encode()) <= 1024
    assert rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": True, "runs": 3, "passes": 2},
        independent_oracle_digest="f" * 64, minimized_counterexample="m")["status"] == "PROPOSED"
    confirmed = rl.curate_repair_ticket(
        ticket, sandbox_runs={"clean": True, "runs": 3, "passes": 3},
        independent_oracle_digest="f" * 64, minimized_counterexample="m")
    assert confirmed["status"] == "CONFIRMED"
    # target PASS + old regression FAIL -> PARTIAL_SUCCESS_REGRESSION
    res = rl.evaluate_acceptance(
        [{"status": "PASS"}], [{"status": "FAIL"}])
    assert res["verdict"] == "PARTIAL_SUCCESS_REGRESSION"
    assert res["accepted"] is False
    # residual missing tolerance rejected
    env = rl.build_feedback_envelope(
        OBS, [{"id": "r", "kind": "residual",
               "constraint_spec": {"expected": 1, "finite": True}, "observed": 1}])
    assert env["verdict"] != "PASS"
    # feedback packet references verified digest and next action, bounded
    assert ticket["evidence_digest"] == fail_env["evidence_digest"]
    assert ticket["next_action"]
    assert len(rl.canonical_json(ticket).encode()) <= 1024
    verify_seal(ticket)
    write_json(tmp_path / "ticket.json", ticket)
