import json
import time
from pathlib import Path

import pytest

from aes import host_adapter, plan_registry, orchestrator, delegation, effects_v2
from aes.orchestration import AESError, canonical_digest, probe_host, validate_goal_card

ROOT = Path(__file__).resolve().parents[1]


def goal_card(mission="m-vnext", goal_id="goal-vnext", objective="implement vNext"):
    return {
        "goal_id": goal_id, "mission_id": mission, "objective": objective,
        "constraints": ["TEST_ENV_ONLY"], "verification": ["pytest"],
        "stop_conditions": ["3 rounds"], "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:vnext", "source": "PORTABLE_GOAL",
    }


def task(tid, lane, scope, deps=None, input_digest="1" * 64):
    return {
        "task_id": tid, "depends_on": deps or [], "lane_id": lane,
        "write_scope": scope, "expected": f"done-{tid}",
        "input_digest": input_digest, "acceptance_ref": "AC-AES-52",
        "rollback_ref": "git-revert",
    }


def plan_doc(tasks, plan_id="plan-vnext", goal_id="goal-vnext"):
    return {"plan_id": plan_id, "goal_id": goal_id, "change_reason": "initial", "tasks": tasks}


def host_receipt():
    return probe_host([
        "goals__get_goal", "multi_agent_v1__spawn_agent",
        "multi_agent_v1__send_input", "multi_agent_v1__wait_agent",
        "multi_agent_v1__close_agent", "update_plan",
    ])


def lanes_two(base="a" * 40):
    return [
        {"lane_id": "lane-1", "role": "implementer", "write_scope": ["src/a"],
         "read_only": True, "canonical_writer": False, "worktree": "../wt-1",
         "base_commit": base},
        {"lane_id": "lane-2", "role": "implementer", "write_scope": ["src/b"],
         "read_only": True, "canonical_writer": False, "worktree": "../wt-2",
         "base_commit": base},
    ]


def write_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def raw_export(goal_digest, plan_digest, *, observed_at=None, source_interface=None):
    now = observed_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return {
        "schema_version": 1,
        "kind": "CODEX_NATIVE_GOAL_PLAN_RAW_EXPORT",
        "source_interface": source_interface or "codex.native.goal_plan.export.v1",
        "host_family": "codex", "host_version": "0.164.0",
        "observed_at": now, "exported_at": now,
        "raw_payload": {
            "goal": {"goal_id": "goal-vnext", "goal_digest": goal_digest, "ref": "native-goal-1"},
            "plan": {"plan_id": "plan-vnext", "plan_digest": plan_digest, "ref": "native-plan-1"},
            "tool_calls": [{"name": "update_plan", "observed": True}],
        },
    }


def raw_event(event, *, host_version="0.164.0"):
    return {
        "schema_version": 1, "kind": "CODEX_NATIVE_EVENT_RAW_EXPORT",
        "source_interface": "codex.native.event.export.v1",
        "host_family": "codex", "host_version": host_version,
        "observed_at": event["observed_at"],
        "event_id": event["event_id"], "ticket_id": event["ticket_id"],
        "event_type": event["event_type"],
        "payload": event,
    }


def setup_mission(tmp_path, *, tasks=None, mission="m-vnext"):
    state = tmp_path / "state.db"
    gc = validate_goal_card(goal_card(mission=mission))
    pd = plan_doc(tasks or [task("t1", "lane-1", ["src/a/file.py"]),
                            task("t2", "lane-2", ["src/b/file.py"])])
    res = plan_registry.import_native_plan(state, mission, gc, pd)
    assert res["ok"] is True
    act = orchestrator.activate(
        state, mission, "M2", goal_binding=res["goal_binding"],
        plan=res["plan_revision"], lanes=lanes_two(), host_receipt=host_receipt())
    assert act["ok"] is True
    return state, gc, res, act["activation"]


def test_host_adapter_raw_binding_and_negative(tmp_path):
    gc = validate_goal_card(goal_card())
    # a placeholder plan digest accepted as a caller-provided plan binding
    plan_digest = "b" * 64
    raw = raw_export(gc["canonical_digest"], plan_digest)
    rp = write_json(tmp_path / "raw-native.json", raw)
    receipt = host_adapter.build_native_binding(raw, rp, goal_card=gc,
                                                plan={"digest": plan_digest})
    assert receipt["evidence_class"] == "HOST_RAW_VERIFIED_LOCAL"
    assert receipt["goal_digest"] == gc["canonical_digest"]
    assert receipt["host_authenticity_verified"] is False
    host_adapter.verify_native_binding(receipt, expected_goal_digest=gc["canonical_digest"],
                                       expected_plan_digest=plan_digest)
    # no raw file cannot be strict; cooperative path remains explicitly cooperative
    with pytest.raises(AESError) as e:
        host_adapter.build_native_binding(raw, None, goal_card=gc)
    assert e.value.code == "NATIVE_BINDING_UNAVAILABLE"
    coop = host_adapter.build_native_binding(raw, None, goal_card=gc, require_raw=False)
    assert coop["evidence_class"] == "COOPERATIVE_OBSERVATION"
    assert host_adapter.is_strict_native(coop) is False
    # unpinned source interface rejected
    bad = dict(raw, source_interface="caller.self.report")
    with pytest.raises(AESError) as e:
        host_adapter.build_native_binding(bad, write_json(tmp_path / "bad.json", bad),
                                          goal_card=gc)
    assert e.value.code == "RAW_EXPORT_INVALID"
    # stale export rejected
    stale = raw_export(gc["canonical_digest"], plan_digest,
                       observed_at="2020-01-01T00:00:00Z")
    with pytest.raises(AESError) as e:
        host_adapter.build_native_binding(stale, write_json(tmp_path / "stale.json", stale),
                                          goal_card=gc)
    assert e.value.code == "HOST_RAW_STALE"
    # tampering the raw file after receipt invalidates raw binding verification
    raw["raw_payload"]["tool_calls"].append({"name": "tamper"})
    rp.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(AESError) as e:
        host_adapter.verify_native_binding(receipt)
    assert e.value.code == "NATIVE_BINDING_INVALID"


def test_vnext_contract_schema_definitions_present():
    schema = json.loads((ROOT / "core" / "contracts" / "aes-vnext.schema.json").read_text(encoding="utf-8"))
    defs = set(schema["$defs"])
    required = {
        "GoalBinding", "TaskSpec", "PlanRevision", "NativeBindingReceipt",
        "ActivationReceipt", "DispatchTicket", "HostEventEnvelope",
        "HostEventVerificationReceipt", "ExecutionGrant",
        "GrantVerificationReceipt", "LaneLease", "DelegationReceipt",
        "EffectAttempt", "AcceptanceReceipt", "ReviewerReceipt",
        "CKRSResearchRequest", "CKRSResearchHandoff",
        "AESIntegrationEvidenceManifest",
    }
    assert required <= defs


def test_plan_binding_cas_invalidation_and_tamper(tmp_path):
    state = tmp_path / "state.db"
    gc = goal_card()
    first = plan_registry.import_native_plan(
        state, "m-vnext", gc,
        plan_doc([
            task("t1", "lane-1", ["src/a/file.py"], input_digest="1" * 64),
            task("t2", "lane-2", ["src/b/file.py"], ["t1"], input_digest="2" * 64),
            task("t3", "lane-2", ["src/b/other.py"], ["t2"], input_digest="3" * 64),
        ]))
    rev1 = first["plan_revision"]
    assert rev1["revision"] == 1
    assert plan_registry.get_current_plan(state, "m-vnext")["digest"] == rev1["digest"]
    revise_doc = plan_doc([
        task("t1", "lane-1", ["src/a/file.py"], input_digest="9" * 64),
        task("t2", "lane-2", ["src/b/file.py"], ["t1"], input_digest="2" * 64),
        task("t3", "lane-2", ["src/b/other.py"], ["t2"], input_digest="3" * 64),
    ])
    # stale base/expected are refused
    with pytest.raises(AESError) as e:
        plan_registry.revise_plan(state, "plan-vnext", 1, "0" * 64, revise_doc)
    assert e.value.code == "PLAN_CAS_CONFLICT"
    res = plan_registry.revise_plan(state, "plan-vnext", 1, rev1["digest"], revise_doc)
    assert res["revision"] == 2
    assert res["invalidated_tasks"] == ["t1", "t2", "t3"]
    revs = plan_registry.list_plan_revisions(state, "plan-vnext")["revisions"]
    assert [r["status"] for r in revs] == ["SUPERSEDED", "ACTIVE"]
    # old revision immutable and current is new
    old = plan_registry.get_plan_revision(state, "plan-vnext", 1)
    assert old["status"] == "SUPERSEDED"
    assert plan_registry.get_current_plan(state, "m-vnext")["revision"] == 2
    # tampered revision rejected
    bad = dict(res["plan_revision"], change_reason="tampered")
    with pytest.raises(AESError) as e:
        plan_registry.verify_plan_revision(bad)
    assert e.value.code == "PLAN_REVISION_INVALID"
    # duplicate active plan in mission rejected
    with pytest.raises(AESError) as e:
        plan_registry.import_plan(state, "m-vnext", plan_doc([task("tx", "lane-1", ["src/x"])],
                                                              plan_id="plan-2"))
    assert e.value.code == "PLAN_ACTIVE_EXISTS"
    # goal key alias conflict
    other = goal_card(mission="m-other", goal_id="goal-other")
    with pytest.raises(AESError) as e:
        plan_registry.bind_goal(state, other, goal_key=first["goal_binding"]["goal_key"])
    assert e.value.code == "GOAL_KEY_CONFLICT"


def test_orchestrator_grant_events_delegation_result_merge_accept(tmp_path):
    state, gc, imp, act = setup_mission(tmp_path)
    # issue ticket for t1
    t1 = orchestrator.issue_ticket(state, "m-vnext", act)
    assert t1["ok"] and t1["ticket"]["task_id"] == "t1"
    ticket = t1["ticket"]
    # grant creates active lease and grant
    gr = orchestrator.issue_grant(state, ticket)
    grant, lease = gr["grant"], gr["lease"]
    assert grant["state"] == "ACTIVE" and lease["state"] == "ACTIVE"
    # verify ALLOW fresh each time
    ok = orchestrator.verify_grant(state, grant, "t1", "lane-1", ticket["write_scope"])
    assert ok["decision"] == "ALLOW" and ok["exit_code"] == 0
    ok2 = orchestrator.verify_grant(state, grant, "t1", "lane-1", ticket["write_scope"])
    assert ok2["verification_id"] != ok["verification_id"]
    # wrong scope / wrong task are DENY exit 2
    wrong = orchestrator.verify_grant(state, grant, "t1", "lane-1", ["src/evil"])
    assert wrong["decision"] == "DENY" and wrong["exit_code"] == 2
    assert "WRONG_WRITE_SCOPE" in wrong["reasons"]
    # events with raw files, times overlapping for two delegations later
    base = "a" * 40
    evs = []
    child = "child-agent-1"
    ev_spawn = {
        "schema_version": 1, "event_id": "ev-spawn-1", "ticket_id": ticket["ticket_id"],
        "event_type": "SPAWNED", "observed_at": "2026-12-20T01:00:00Z",
        "started_at": "2026-12-20T01:00:00Z", "parent_agent_id": "main-host",
        "child_agent_id": child, "source_interface": "codex.native.event.export.v1",
    }
    ev_wt = {
        "schema_version": 1, "event_id": "ev-wt-1", "ticket_id": ticket["ticket_id"],
        "event_type": "WORKTREE_READY", "observed_at": "2026-12-20T01:00:02Z",
        "parent_agent_id": "main-host", "child_agent_id": child,
        "worktree_path": "../wt-1", "base_commit": base, "head_commit": base,
        "source_interface": "codex.native.event.export.v1",
    }
    ev_res = {
        "schema_version": 1, "event_id": "ev-res-1", "ticket_id": ticket["ticket_id"],
        "event_type": "RESULT", "observed_at": "2026-12-20T01:00:05Z",
        "parent_agent_id": "main-host", "child_agent_id": child,
        "output_digest": "c" * 64, "source_interface": "codex.native.event.export.v1",
    }
    ev_fin = {
        "schema_version": 1, "event_id": "ev-fin-1", "ticket_id": ticket["ticket_id"],
        "event_type": "FINISHED", "observed_at": "2026-12-20T01:00:07Z",
        "finished_at": "2026-12-20T01:00:07Z", "parent_agent_id": "main-host",
        "child_agent_id": child, "source_interface": "codex.native.event.export.v1",
    }
    for i, ev in enumerate((ev_spawn, ev_wt, ev_res, ev_fin)):
        ep = write_json(tmp_path / f"ev{i}.json", ev)
        rp = write_json(tmp_path / f"raw-ev{i}.json", raw_event(ev))
        rec = orchestrator.record_event(state, ticket, ep, rp)
        assert rec["verification"]["evidence_class"] == "HOST_RAW_VERIFIED_LOCAL"
        evs.append(rec)
    # replay same event digest is idempotent
    rep = orchestrator.record_event(state, ticket, tmp_path / "ev0.json", tmp_path / "raw-ev0.json")
    assert rep["reused"] is True
    # tamper replay same event id with changed field is conflict
    bad_ev = dict(ev_spawn, observed_at="2026-12-20T01:00:01Z")
    with pytest.raises(AESError) as e:
        orchestrator.record_event(state, ticket, write_json(tmp_path / "bad-ev.json", bad_ev),
                                  write_json(tmp_path / "raw-bad-ev.json", raw_event(bad_ev)))
    assert e.value.code == "EVENT_DIGEST_CONFLICT"
    effect = orchestrator.execute_effect(
        state, ticket,
        logical_operation="write-task-result", target="src/a/file.py",
        semantic_input_digest="2" * 64, action_kind="DOC_WRITE",
    )
    assert effect["ok"] and effect["effect"]["state"] == "APPLIED"
    result_file = write_json(tmp_path / "result-t1.json", {"ok": True, "task": "t1"})
    rr = orchestrator.record_result(state, ticket, result_file)
    assert rr["ok"] and rr["kind"] == "AES_RESULT_RECEIPT"
    delg = delegation.build_delegation_from_events(state, ticket)
    assert delg["ok"] and delg["delegation"]["evidence_class"] == "HOST_RAW_VERIFIED_LOCAL"
    merged = orchestrator.merge(state, delg["delegation"], "d" * 40)
    assert merged["ok"] and merged["delegation"]["status"] == "MERGED"
    # next ticket is t2
    t2 = orchestrator.issue_ticket(state, "m-vnext", act)
    assert t2["ticket"] and t2["ticket"]["task_id"] == "t2"
    t2_grant = orchestrator.issue_grant(state, t2["ticket"])["grant"]
    # acceptance receipt with fresh reviewer
    test_raw = write_json(tmp_path / "test-raw.json", {"ok": True})
    reviewer_raw = write_json(tmp_path / "review-raw.md", "# raw review\naccept\n")
    candidate_digest = "f" * 64
    oracle_digest = "e" * 64
    reviewer = {
        "schema_version": 1, "kind": "REVIEWER_RECEIPT", "receipt_id": "rev-1",
        "reviewer_context_id": "reviewer-ctx-2", "maker_context_id": "maker-ctx-1",
        "fresh_context": True, "read_only": True, "no_repair": True,
        "candidate_digest": candidate_digest, "plan_digest": imp["plan_revision"]["digest"],
        "oracle_digest": oracle_digest, "verdict": "ACCEPT",
        "raw_ref": reviewer_raw.name, "created_at": "2026-12-20T01:10:00Z",
    }
    import hashlib
    reviewer["raw_digest"] = hashlib.sha256(reviewer_raw.read_bytes()).hexdigest()
    reviewer["digest"] = canonical_digest(reviewer)
    acc = {
        "schema_version": 1, "kind": "ACCEPTANCE_RECEIPT", "mission_id": "m-vnext",
        "activation_id": act["activation_id"], "plan_id": act["plan_id"],
        "plan_revision": act["plan_revision"], "plan_digest": act["plan_digest"],
        "goal_digest": gc["canonical_digest"], "subject_digest": candidate_digest,
        "exact_cases": ["AC-AES-52"], "oracle_digest": oracle_digest,
        "test_raw_ref": test_raw.name, "fresh_review_ref": reviewer_raw.name,
        "test_raw_sha256": hashlib.sha256(test_raw.read_bytes()).hexdigest(),
        "round_no": 1, "verdict": "ACCEPTED", "maker_context_id": "maker-ctx-1",
        "reviewer_receipt": reviewer,
    }
    acc["digest"] = canonical_digest(acc)
    acceptance_path = write_json(tmp_path / "acceptance.json", acc)
    verified = orchestrator.verify_accept(state, acceptance_path)
    assert verified["ok"] and verified["accepted"]
    # reviewer same context rejected
    acc_bad = dict(acc)
    rr_bad = dict(reviewer)
    rr_bad["reviewer_context_id"] = "maker-ctx-1"
    rr_bad.pop("digest")
    rr_bad["digest"] = canonical_digest(rr_bad)
    acc_bad["reviewer_receipt"] = rr_bad
    acc_bad.pop("digest")
    acc_bad["digest"] = canonical_digest(acc_bad)
    with pytest.raises(AESError) as e:
        orchestrator.verify_accept(state, write_json(tmp_path / "acceptance-bad.json", acc_bad))
    assert e.value.code == "REVIEWER_RECEIPT_INVALID"
    # stop revokes grant: verify DENY
    stop = orchestrator.stop(state, "m-vnext", "test stop")
    assert stop["state"] == "STOPPED"
    denied = orchestrator.verify_grant(state, t2_grant, "t2", "lane-2", t2["ticket"]["write_scope"])
    assert denied["decision"] == "DENY" and denied["exit_code"] == 2
    assert "GRANT_NOT_ACTIVE" in denied["reasons"] or "MISSION_STOPPED" in denied["reasons"]


def test_effects_telemetry_and_no_progress(tmp_path):
    state, gc, imp, act = setup_mission(tmp_path)
    goal_digest = gc["canonical_digest"]
    t1 = orchestrator.issue_ticket(state, "m-vnext", act)
    g1 = orchestrator.issue_grant(state, t1["ticket"])
    grant_id, lease_id = g1["grant"]["grant_id"], g1["lease"]["lease_id"]
    kwargs = dict(mission_id="m-vnext", scope="src/a/file.py", goal_digest=goal_digest,
                  logical_operation="write-file", target="src/a/file.py",
                  semantic_input_digest="1" * 64, plan_revision=1, round_no=1,
                  lane_id="lane-1", nonce=t1["ticket"]["single_use_nonce"],
                  grant_id=grant_id, lease_id=lease_id)
    a = effects_v2.begin_effect(state, **kwargs)
    assert a["state"] == "IN_FLIGHT"
    # idempotent APPLIED
    c = effects_v2.complete_effect(state, a["effect_id"], a["attempt_id"], "m-vnext")
    assert c["state"] == "APPLIED"
    again = effects_v2.begin_effect(state, **{**kwargs, "nonce": "n-2"})
    assert again["reused"] is True and again["state"] == "APPLIED"
    # UNKNOWN blocks and reconcile NOT_APPLIED permits exactly one retry
    k2 = dict(kwargs, logical_operation="write-other")
    b = effects_v2.begin_effect(state, **k2)
    effects_v2.mark_unknown_effect(state, b["effect_id"], b["attempt_id"], "m-vnext", "crash")
    with pytest.raises(AESError) as e:
        effects_v2.begin_effect(state, **{**k2, "nonce": "n-3"})
    assert e.value.code == "UNKNOWN_BLOCKS_RECONCILE"
    effects_v2.reconcile_effect(state, b["effect_id"], "NOT_APPLIED", "receiver readback", "m-vnext")
    retry = effects_v2.begin_effect(state, **{**k2, "nonce": "n-3"})
    assert retry["retried"] is True
    effects_v2.mark_unknown_effect(state, retry["effect_id"], retry["attempt_id"], "m-vnext", "crash2")
    effects_v2.reconcile_effect(state, retry["effect_id"], "NOT_APPLIED", "second readback", "m-vnext")
    with pytest.raises(AESError) as e:
        effects_v2.begin_effect(state, **{**k2, "nonce": "n-4"})
    assert e.value.code == "RETRY_EXHAUSTED"
    # formula determinism
    assert effects_v2.effect_id_for("src/a/file.py", goal_digest, "write-file", "src/a/file.py", "1" * 64) == a["effect_id"]
    assert effects_v2.attempt_id_for(1, 1, "lane-1", t1["ticket"]["single_use_nonce"]) == a["attempt_id"]
    # telemetry missing becomes null/UNKNOWN not zero
    t = effects_v2.normalize_telemetry({"tokens": 10})
    assert t["tokens"] == 10 and t["cost"] is None and t["status"] == "UNKNOWN"
    t2 = effects_v2.normalize_telemetry({"tokens": 10, "cost": 0, "wall_seconds": 1,
                                         "tool_turns": 2, "spawns": 0})
    assert t2["status"] == "KNOWN"
    # no progress guard
    assert effects_v2.no_progress_guard(["a", "a", "a"])["stopped"] is True
    assert effects_v2.no_progress_guard(["a", "a", "b"])["stopped"] is False
