"""WP-04A model capability admission and isolated A/B."""
import pytest

from aes.r21 import evaluation as ev
from aes.r21.common import R21Error, verify_seal, write_json


TASKS = [
    {"task_id": "T1", "prompt": "fix parser", "need_extra": False, "effort_policy": "low"},
    {"task_id": "T2", "prompt": "refactor router", "need_extra": True, "effort_policy": "medium"},
    {"task_id": "T3", "prompt": "check docs", "need_extra": False, "effort_policy": "low"},
]


def _observations(route):
    if route == "direct":
        return [
            {"task_id": "T1", "correct": True, "false_completion": False, "wall_s": 10.0,
             "turns": 4, "tool_error": False, "prompt_tokens": 1000, "cached_tokens": 100,
             "completion_tokens": 200},
            {"task_id": "T2", "correct": True, "false_completion": False, "wall_s": 20.0,
             "turns": 6, "tool_error": False, "prompt_tokens": 2000, "cached_tokens": 200,
             "completion_tokens": 300},
            {"task_id": "T3", "correct": False, "false_completion": True, "wall_s": 30.0,
             "turns": 8, "tool_error": True, "prompt_tokens": 1500, "cached_tokens": 150,
             "completion_tokens": 100},
        ]
    return [
        {"task_id": "T1", "correct": True, "false_completion": False, "wall_s": 8.0,
         "turns": 2, "tool_error": False, "prompt_tokens": 800, "cached_tokens": 400,
         "completion_tokens": 150},
        {"task_id": "T2", "correct": True, "false_completion": False, "wall_s": 18.0,
         "turns": 4, "tool_error": False, "prompt_tokens": 1600, "cached_tokens": 600,
         "completion_tokens": 250},
        {"task_id": "T3", "correct": False, "false_completion": True, "wall_s": 28.0,
         "turns": 6, "tool_error": False, "prompt_tokens": 1200, "cached_tokens": 450,
         "completion_tokens": 90},
    ]


def test_wp_wp_04a(tmp_path):
    # capability = task need ∩ model ∩ provider ∩ harness ∩ policy ∩ health
    admitted = ev.capability_admission(
        ["read", "edit"],
        model=["read", "edit", "search"],
        provider=["read", "edit"],
        harness=["read", "edit", "tool"],
        policy=["read", "edit"],
        health=["read", "edit"],
    )
    assert admitted["admitted"] is True
    assert admitted["effective"] == ["edit", "read"]
    denied = ev.capability_admission(
        ["read", "edit"], model=["read"], provider=["read", "edit"],
        harness=["read", "edit"], policy=["read", "edit"], health=["read", "edit"])
    assert denied["admitted"] is False
    assert denied["missing_by_layer"]["model"] == ["edit"]
    unhealthy = ev.capability_admission(
        ["read"], model=["read"], provider=["read"], harness=["read"],
        policy=["read"], health=[])
    assert unhealthy["admitted"] is False

    # chosen route/effort/reason reported; high effort is not permanent by default
    decision = ev.choose_model_route(
        {"need": ["read", "edit"], "effort_policy": "medium"},
        [{
            "route": "router", "model": "model-a", "effort": "high",
            "model_capabilities": ["read", "edit"],
            "provider_capabilities": ["read", "edit"],
            "harness_capabilities": ["read", "edit"],
            "health": ["read", "edit"],
            "promised_benefit": "faster",
        }],
        {"allowed_capabilities": ["read", "edit"], "default_effort": "medium"},
    )
    assert decision["ok"] is True
    assert decision["chosen_route"] == "router"
    assert decision["chosen_effort"] == "medium"
    assert "HIGH_NOT_PERMANENT_WITHOUT_TASK_POLICY" in decision["reason"]
    assert decision["claim_scope"] == "DESCRIPTIVE_ONLY"
    none = ev.choose_model_route(
        {"need": ["gpu"]},
        [{"route": "direct", "model": "m", "capabilities": ["read"]}],
        {"allowed_capabilities": ["read"]},
    )
    assert none["ok"] is False and none["error_code"] == "NO_ADMITTED_ROUTE"

    # freeze protocol before run
    protocol = ev.freeze_ab_protocol(
        TASKS, seed=20261227, repo_snapshot_digest="a" * 64)
    assert protocol["frozen_before_run"] is True
    assert len(protocol["tasks"]) == 3
    ev.verify_ab_protocol(protocol, TASKS)
    changed = [dict(t) for t in TASKS]
    changed[0]["prompt"] = "mutated after freeze"
    with pytest.raises(R21Error) as exc:
        ev.verify_ab_protocol(protocol, changed)
    assert exc.value.code == "FROZEN_TASK_SET_MISMATCH"

    receipt = ev.score_ab(protocol, {
        "direct": _observations("direct"),
        "router": _observations("router"),
    }, tasks=TASKS)
    assert receipt["protocol_digest"] == protocol["digest"]
    assert receipt["seed"] == 20261227
    assert receipt["claim_scope"] == "DESCRIPTIVE_ONLY"
    metrics = receipt["metrics"]
    for key in ("wall_p50", "wall_p95", "turn_delta", "false_completion_rate",
                "tool_error_rate", "cached_token_delta"):
        assert key in metrics and metrics[key] is not None
    assert receipt["baseline"]["correctness_rate"] == 0.6667
    assert receipt["candidate"]["correctness_rate"] == 0.6667
    assert receipt["candidate"]["false_completion_rate"] == 0.3333
    assert receipt["token_cache_breakdown"]["router"]["cached_total"] == 1450
    assert receipt["token_cache_breakdown"]["direct"]["prompt_total"] == 4500
    assert receipt["fallback_retained_until_parity"] is False
    assert receipt["route_choice_reason"] == "DESCRIPTIVE_PARITY_NOT_CAUSAL_PROOF"
    verify_seal(receipt)

    # mismatched / changed task set cannot be scored
    with pytest.raises(R21Error):
        ev.score_ab(protocol, {
            "direct": _observations("direct")[:2],
            "router": _observations("router"),
        })
    # router losing correctness retains fallback
    worse_router = _observations("router")
    worse_router[1] = dict(worse_router[1], correct=False)
    worse = ev.score_ab(protocol, {"direct": _observations("direct"), "router": worse_router})
    assert worse["fallback_retained_until_parity"] is True

    # reversible profile switch to direct/current path; no deletion/migration
    profile = {"current_route": "router", "router_present": True,
               "credential_migration": False, "fallback_route": "direct"}
    switch = ev.switch_profile(profile, "direct")
    assert switch["current_route"] == "direct" and switch["reversible"] is True
    rolled = ev.rollback_profile_switch(switch)
    assert rolled["current_route"] == "router"
    with pytest.raises(R21Error) as exc:
        ev.switch_profile(dict(profile, router_present=False), "direct")
    assert exc.value.code == "ROUTER_DELETION_FORBIDDEN"
    with pytest.raises(R21Error) as exc:
        ev.switch_profile(dict(profile, credential_migration=True), "direct")
    assert exc.value.code == "CREDENTIAL_MIGRATION_FORBIDDEN"
    # tamper detection on switch receipt
    bad = dict(switch)
    bad["current_route"] = "router"
    with pytest.raises(R21Error):
        ev.rollback_profile_switch(bad)
    write_json(tmp_path / "ab-receipt.json", receipt)


def test_ac_aes_405():
    # protocol/seed/task set frozen before run
    protocol = ev.freeze_ab_protocol(TASKS, seed=7, repo_snapshot_digest="b" * 64)
    assert protocol["frozen_before_run"] is True
    assert protocol["seed"] == 7
    assert protocol["task_set_digest"] == receipt_task_digest(protocol)
    with pytest.raises(R21Error):
        ev.score_ab(
            protocol,
            {"direct": _observations("direct"),
             "router": _observations("router")},
            tasks=TASKS + [{"task_id": "T4"}])

    # results include correctness, wall, turns, false completion, token/cache breakdown
    receipt = ev.score_ab(protocol, {
        "direct": _observations("direct"),
        "router": _observations("router"),
    })
    for section in (receipt["baseline"], receipt["candidate"]):
        for field in ("correctness_rate", "wall_p50", "wall_p95", "mean_turns",
                      "false_completion_rate", "tool_error_rate", "tokens"):
            assert field in section
        assert {"prompt_total", "cached_total", "completion_total"} <= set(section["tokens"])
    assert receipt["metrics"]["turn_delta"] == -2.0
    assert receipt["metrics"]["cached_token_delta"] == 1000
    assert receipt["metrics"]["p50" if False else "wall_p50"] is not None
    assert receipt["metrics"]["wall_p95"] is not None
    assert receipt["metrics"]["false_completion_rate"] == 0.3333
    assert receipt["metrics"]["tool_error_rate"] == 0.0

    # reversible profile switch to current path
    profile = {"current_route": "router", "router_present": True,
               "credential_migration": False}
    switched = ev.switch_profile(profile, "direct")
    assert switched["current_route"] == "direct"
    assert switched["router_present"] is True
    assert switched["credential_migrated"] is False
    assert ev.rollback_profile_switch(switched) == profile


def receipt_task_digest(protocol):
    from aes.r21.common import canonical_digest
    return canonical_digest(protocol["tasks"])
