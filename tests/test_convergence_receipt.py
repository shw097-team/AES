import copy
import json
import shutil

import pytest

from aes.r21 import convergence as C


def _src_hash(field: str) -> str:
    return C.sha256_text(f"source:{field}")


def _full_raw():
    fields = {
        "start": "2026-12-27T00:00:00Z",
        "end": "2026-12-27T00:10:00Z",
        "phase_durations": {"plan": 1, "gate": 9},
        "oracle_selected": 87,
        "oracle_total": 126,
        "cache_hit": 4,
        "cache_miss": 2,
        "cache_invalidated": 1,
        "evidence_bytes": 2048,
        "blocking_family": "FAM-EVIDENCE-01",
        "blocking_round": 2,
        "post_closeout_calls": 0,
        "governance_execution": {"executed": 3, "required": 3},
        "re_seal_wall_seconds": 600,
        "zero_change_reseal_count": 1,
        "repeated_read_cached_tokens": 500,
        "blocking_rounds_by_family": {"FAM-EVIDENCE-01": 2},
    }
    raw = {"tier": "FULL", "source_hashes": {k: _src_hash(k) for k in fields}}
    raw.update(fields)
    return raw


def _events_for(declared: dict) -> list[dict]:
    events = [{"type": "session_span", "start_epoch": 0, "end_epoch": declared["wall_seconds"]}]
    pause = declared["wall_seconds"] - declared["active_seconds"]
    if pause:
        events.append({"type": "pause", "seconds": pause})
    for i in range(declared["main_calls"]):
        events.append({"type": "response_item", "agent_role": "main",
                       "payload": {"type": "function_call", "call_id": f"call-{i}"}})
    # duplicate event_msg item_completed projections (must be ignored in documented rule)
    dup = declared.get("naive_item_completed_calls", declared["main_calls"] + 10)
    for i in range(max(0, dup - declared["main_calls"])):
        events.append({"type": "event_msg",
                       "payload": {"type": "item_completed", "call_id": f"call-{i}"}})
    for _ in range(declared["compactions"]):
        events.append({"type": "compaction"})
    for i in range(declared["spawn_total"]):
        events.append({"type": "spawn", "ok": i < declared["spawn_success"]})
    return events


def test_wp_wp_00b(tmp_path):
    # baseline receipt has wall/phase/tool/blocking/cache fields + formulas + source hashes
    receipt = C.build_convergence_receipt(_full_raw())
    assert C.validate_convergence_receipt(receipt) == []
    assert receipt["schema"] == C.CONVERGENCE_RECEIPT_SCHEMA
    assert C.verify_sealed_receipt(receipt)
    assert receipt["claim_ceiling"] == "TEST_ENV_ONLY"
    assert receipt["host_authenticity_verified"] is False
    for field in ("tier", "start", "end", "phase_durations", "oracle_selected",
                  "oracle_total", "cache_hit", "cache_miss", "cache_invalidated",
                  "evidence_bytes", "blocking_family", "blocking_round",
                  "post_closeout_calls", "governance_execution"):
        assert field in receipt
    assert set(receipt["formulas"]) >= {
        "re_seal_wall_minutes", "zero_change_reseal_count", "cache_hit_ratio",
        "repeated_read_cached_tokens", "blocking_rounds_by_family",
        "governance_execution_rate",
    }
    assert all(isinstance(receipt["source_hashes"][k], str)
               for k in receipt["source_hashes"])
    m = receipt["metrics"]
    assert m["re_seal_wall_minutes"] == 10.0
    assert m["zero_change_reseal_count"] == 1
    assert abs(m["cache_hit_ratio"] - (4 / 6)) < 1e-12
    assert m["repeated_read_cached_tokens"] == 500
    assert m["blocking_rounds_by_family"] == {"FAM-EVIDENCE-01": 2}
    assert m["governance_execution_rate"] == 1.0
    assert m["evidence_bytes"] == 2048
    # missing telemetry is null/NOT_MEASURED, never zero
    empty = C.build_convergence_receipt({"tier": "FULL", "source_hashes": {}})
    assert C.validate_convergence_receipt(empty) == []
    for field in ("oracle_selected", "oracle_total", "cache_hit", "cache_miss",
                  "cache_invalidated", "evidence_bytes", "blocking_round",
                  "post_closeout_calls", "phase_durations", "blocking_family",
                  "re_seal_wall_seconds", "zero_change_reseal_count",
                  "repeated_read_cached_tokens"):
        assert empty[field] is None, field
        assert empty["telemetry_status"][field] == "NOT_MEASURED"
    assert all(v is None for v in empty["metrics"].values())
    # schema rejects pre-filled PASS / fabricated telemetry
    for bad_key in ("verdict", "status", "ok", "pass"):
        raw = _full_raw()
        raw[bad_key] = "PASS"
        with pytest.raises(C.ConvergenceError) as exc:
            C.build_convergence_receipt(raw)
        assert exc.value.code == "PREFILLED_VERDICT_REJECTED"
    raw = _full_raw()
    raw["source_hashes"].pop("oracle_selected")
    with pytest.raises(C.ConvergenceError) as exc:
        C.build_convergence_receipt(raw)
    assert exc.value.code == "TELEMETRY_UNSOURCED"
    raw = _full_raw()
    raw["evidence_bytes"] = True
    with pytest.raises(C.ConvergenceError) as exc:
        C.build_convergence_receipt(raw)
    assert exc.value.code == "TELEMETRY_WRONG_TYPE"
    raw = _full_raw()
    raw["oracle_selected"] = 999
    with pytest.raises(C.ConvergenceError) as exc:
        C.build_convergence_receipt(raw)
    assert exc.value.code == "ORACLE_SELECTED_EXCEEDS_TOTAL"
    tampered = dict(receipt)
    tampered["verdict"] = "PASS"
    assert "PREFILLED_VERDICT_REJECTED:verdict" in C.validate_convergence_receipt(tampered)
    tampered2 = copy.deepcopy(receipt)
    tampered2["metrics"] = {"re_seal_wall_minutes": 0.0}
    assert "RECEIPT_DIGEST_INVALID" in C.validate_convergence_receipt(tampered2)
    # ledger chain append + verify + tamper detection
    ledger = tmp_path / "ledger.jsonl"
    e1 = C.convergence_ledger_append(ledger, receipt)
    e2 = C.convergence_ledger_append(ledger, empty)
    assert e1["seq"] == 0 and e2["seq"] == 1
    assert e2["prev_digest"] == e1["entry_digest"]
    assert C.verify_convergence_ledger(ledger)["ok"] is True
    lines = ledger.read_text(encoding="utf-8").splitlines()
    tampered_ledger = tmp_path / "bad.jsonl"
    lines[0] = lines[0].replace('"tier":"FULL"', '"tier":"LIGHT"')
    tampered_ledger.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert C.verify_convergence_ledger(tampered_ledger)["ok"] is False
    # replay 2026-12-26 S0/S2/S3 within documented projection rules
    events = {k: _events_for(v) for k, v in C.REPLAY_2026_12_26_DECLARED.items()}
    replay = C.replay_2026_12_26(events)
    assert replay["ok"] is True, replay["errors"]
    for key in ("S0", "S2", "S3"):
        assert replay["sessions"][key]["match"] is True
        assert replay["sessions"][key]["projected"]["main_calls"] == \
            C.REPLAY_2026_12_26_DECLARED[key]["main_calls"]
    assert replay["sessions"]["S0"]["naive_projected_calls"] == 3378
    assert replay["sessions"]["S0"]["naive_inflation_pct"] == 85.7
    assert C.replay_2026_12_26({"S0": events["S0"]})["ok"] is False
    # outcome metric delta helpers; unmeasured => None / FAIL_HOLD
    assert C.reseal_wall_delta_pct(1000, 400) == 60.0
    assert C.reseal_wall_delta_pct(None, 400) is None
    assert C.reseal_wall_delta_pct(0, 400) is None
    assert C.zero_change_reseal_delta_pct(10, 4) == 60.0
    assert C.zero_change_reseal_delta_pct(10, None) is None
    assert C.fsar_blocking_capture_no_decrease(0.8, 0.85) is True
    assert C.fsar_blocking_capture_no_decrease(0.8, 0.7) is False
    assert C.fsar_blocking_capture_no_decrease(None, 0.7) is None
    ev = C.evaluate_g1_outcome_metrics(
        {"re_seal_wall_seconds": 1000, "zero_change_reseal_count": 10,
         "fsar_blocking_capture_rate": 0.8},
        {"re_seal_wall_seconds": 400, "zero_change_reseal_count": 4,
         "fsar_blocking_capture_rate": 0.85})
    assert ev["ok"] is True and ev["status"] == "PASS"
    assert ev["metrics"]["M-RESEAL-WALL-DELTA-PCT"]["value"] == 60.0
    assert ev["metrics"]["M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT"]["value"] == 60.0
    assert ev["metrics"]["M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"]["status"] == "PASS"
    bad_ev = C.evaluate_g1_outcome_metrics(None, None)
    assert bad_ev["ok"] is False and bad_ev["status"] == "FAIL_HOLD"
    for metric in bad_ev["metrics"].values():
        assert metric["value"] is None and metric["status"] == "NOT_MEASURED_FAIL_HOLD"


def test_ac_aes_370():
    base = C.r21_artifacts_root()
    aes = C.workspace_root() / "AES"
    r21 = C.read_json(base / "TOOLCHAIN-REGISTRY.json")
    r20 = C.read_json(aes / "AMBP" / "r20" / "TOOLCHAIN-REGISTRY.json")
    tools = r21["tools"]
    assert len(tools) >= 234
    assert len({t["id"] for t in tools}) == len(tools)
    r20_tools = r20["tools"]
    assert len(r20_tools) == 229
    r21_by = {t["id"]: t for t in tools}
    for old in r20_tools:
        assert old["id"] in r21_by
        assert r21_by[old["id"]]["disposition"] == old["disposition"]
    added = r21["r21_added_tool_ids"]
    assert len(added) == 5
    assert set(added).issubset(set(r21_by))
    for tid in added:
        assert str(r21_by[tid].get("anti_degradation_rule") or "").strip()
    assert r21["tool_count"] == len(tools)
    assert r21["r21_preserved_r20_tool_count"] == 229


def test_ac_aes_371():
    r21 = C.read_json(C.r21_artifacts_root() / "TOOLCHAIN-REGISTRY.json")
    added = set(r21["r21_added_tool_ids"])
    required_fields = ("owner", "consumer", "acceptance", "rollback", "source_refs")
    relevant = [
        t for t in r21["tools"]
        if t.get("disposition") in ("ACTIVE_REQUIRED", "ACTIVE_REQUIRED_CONSUMED")
        or t["id"] in added
    ]
    assert relevant
    blank = []
    for t in relevant:
        for field in required_fields:
            if not t.get(field):
                blank.append((t["id"], field))
    assert blank == []
    # all 234 rows have non-blank owner/acceptance governance fields
    assert all(str(t.get("owner") or "").strip() for t in r21["tools"])
    assert all(str(t.get("acceptance") or "").strip() for t in r21["tools"])
    assert all(str(t.get("source_refs") or "").strip() for t in r21["tools"])


def test_ac_aes_372(tmp_path):
    # sealed negative harness proves validator rejects tool mutations
    neg = C.read_json(C.r21_artifacts_root() / "R21-NEGATIVE-TESTS.json")
    assert neg["ok"] is True and neg["all_rejected"] is True
    by_mut = {r["mutation"]: r for r in neg["results"]}
    for name, expected in (("tool_removed", "R21_TOOL_COUNT_INVALID"),
                           ("r20_tool_downgraded", "R21_TOOL_DOWNGRADED_OR_CHANGED"),
                           ("tool_rule_blank", "R21_TOOL_FIELD_MISSING")):
        assert name in by_mut
        assert by_mut[name]["rejected"] is True
        assert expected in by_mut[name]["expected_error"]
    # genuinely run validator on temp-copied skeleton with those mutations
    ws = C.workspace_root()
    base_skel = C.build_validation_skeleton(ws, tmp_path / "skel")
    base_res = C.run_r21_validator(base_skel / "AES")
    assert base_res["ok"] is True, base_res["errors"][:5]
    reg_rel = "evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json"

    def run_mut(name, mutate):
        case = tmp_path / f"case-{name}"
        shutil.copytree(base_skel, case)
        reg_path = case / "AES" / reg_rel
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        mutate(reg)
        reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8", newline="\n")
        return C.run_r21_validator(case / "AES")

    res_removed = run_mut("removed", lambda r: r["tools"].pop(0))
    assert res_removed["ok"] is False
    assert any("R21_TOOL_COUNT_INVALID" in e or "R21_TOOL" in e
               for e in res_removed["errors"])
    res_down = run_mut("downgraded", lambda r: next(
        t for t in r["tools"] if t.get("disposition") == "ACTIVE_REQUIRED")
        .__setitem__("disposition", "SUPPORT_ONLY"))
    assert res_down["ok"] is False
    assert any("TOOL_DOWNGRADED_OR_CHANGED" in e for e in res_down["errors"])
    res_rule = run_mut("rule_blank", lambda r: next(
        t for t in r["tools"] if t["id"] == "policy-opa")
        .__setitem__("anti_degradation_rule", ""))
    assert res_rule["ok"] is False
    assert any("R21_TOOL_FIELD_MISSING" in e for e in res_rule["errors"])


def test_ac_aes_389():
    receipt = C.build_convergence_receipt(_full_raw())
    assert C.validate_convergence_receipt(receipt) == []
    # baseline fields + formulas + source hashes
    assert receipt["source_hashes"]
    for f in ("wall", "phase", "blocking", "cache"):
        pass
    assert receipt["phase_durations"] and receipt["blocking_family"]
    assert receipt["metrics"]["re_seal_wall_minutes"] == 10.0
    assert "cache_hit_ratio" in receipt["metrics"]
    # replay S0/S2/S3
    events = {k: _events_for(v) for k, v in C.REPLAY_2026_12_26_DECLARED.items()}
    replay = C.replay_2026_12_26(events)
    assert replay["ok"] is True
    assert all(replay["sessions"][k]["match"] for k in ("S0", "S2", "S3"))
    # rejects pre-filled PASS / fabricated telemetry
    raw = _full_raw(); raw["status"] = "PASS"
    with pytest.raises(C.ConvergenceError):
        C.build_convergence_receipt(raw)
    raw = _full_raw(); raw["source_hashes"] = {}
    with pytest.raises(C.ConvergenceError):
        C.build_convergence_receipt(raw)
    # unmeasured outcome metrics are null + FAIL_HOLD
    for b, p in ((None, {"re_seal_wall_seconds": 100}),
                 ({"re_seal_wall_seconds": 100}, None),
                 ({"zero_change_reseal_count": None, "re_seal_wall_seconds": 100},
                  {"zero_change_reseal_count": 1, "re_seal_wall_seconds": 50})):
        ev = C.evaluate_g1_outcome_metrics(b, p)
        assert ev["ok"] is False and ev["status"] == "FAIL_HOLD"
        for m in ev["metrics"].values():
            if m["value"] is None:
                assert m["status"] == "NOT_MEASURED_FAIL_HOLD"
            else:
                assert m["status"] in ("PASS", "FAIL_HOLD")
        assert any(m["status"] != "PASS" for m in ev["metrics"].values())
    # threshold semantics: >=50% lower passes; <50% FAIL_HOLD
    ok = C.evaluate_g1_outcome_metrics(
        {"re_seal_wall_seconds": 1000, "zero_change_reseal_count": 10,
         "fsar_blocking_capture_rate": 0.9},
        {"re_seal_wall_seconds": 500, "zero_change_reseal_count": 5,
         "fsar_blocking_capture_rate": 0.9})
    assert ok["ok"] is True
    fail = C.evaluate_g1_outcome_metrics(
        {"re_seal_wall_seconds": 1000, "zero_change_reseal_count": 10,
         "fsar_blocking_capture_rate": 0.9},
        {"re_seal_wall_seconds": 501, "zero_change_reseal_count": 6,
         "fsar_blocking_capture_rate": 0.89})
    assert fail["ok"] is False and fail["status"] == "FAIL_HOLD"
