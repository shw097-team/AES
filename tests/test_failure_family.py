"""WP-02B failure-family registry and circuit breaker (AC-AES-399)."""

import ast
from pathlib import Path

from aes.r21 import controls as ctrl
from aes.r21.common import R21Error


def _expect_error(code, fn):
    try:
        fn()
    except R21Error as exc:
        assert exc.code == code, (exc.code, exc.message)
        return exc
    raise AssertionError(f"expected R21Error({code}) but call succeeded")


def _obs(inv=None, rule=None, *, blocking=True, message="failure", **extra):
    item = {
        "invariant_id": inv,
        "rule_id": rule,
        "blocking": blocking,
        "message": message,
    }
    item.update(extra)
    return item


def test_wp_wp_02b(tmp_path):
    # Family id is derived from invariant/rule identity, never message text.
    fam_a = ctrl.derive_family_id(invariant_id="INV-001", rule_id="RULE-7")
    same = ctrl.observation_family_id(_obs("INV-001", "RULE-7", message="one wording"))
    other = ctrl.observation_family_id(_obs("INV-001", "RULE-7", message="another wording"))
    assert same == other == fam_a
    different = ctrl.derive_family_id(invariant_id="INV-002", rule_id="RULE-7")
    assert different != fam_a
    _expect_error(
        "FAMILY_ID_REQUIRED",
        lambda: ctrl.derive_family_id(),
    )
    _expect_error(
        "FAMILY_ID_DERIVED_ONLY",
        lambda: ctrl.observation_family_id(
            _obs("INV-001", "RULE-7", family_id="message-hash-123")
        ),
    )
    # Correctly derived family_id in the observation is accepted.
    assert (
        ctrl.observation_family_id(_obs("INV-001", "RULE-7", family_id=fam_a))
        == fam_a
    )

    # Two consecutive blocking observations of the same family escalate.
    registry = ctrl.FailureFamilyRegistry()
    r1 = registry.observe(_obs("INV-001", "RULE-7", message="round-1 wording"))
    assert r1["escalated"] is False and r1["consecutive_blocking"] == 1
    r2 = registry.observe(_obs("INV-001", "RULE-7", message="round-2 wording"))
    assert r2["escalated"] is True
    assert r2["consecutive_blocking"] == 2
    assert r2["action"] == "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"
    assert r2["patch_allowed"] is False

    # Unrelated family keeps its own independent counter.
    fam_b = ctrl.derive_family_id(invariant_id="INV-999", rule_id="RULE-7")
    rb = registry.observe(_obs("INV-999", "RULE-7"))
    assert rb["family_id"] == fam_b
    assert rb["consecutive_blocking"] == 1
    assert rb["escalated"] is False
    assert rb["action"] == "BLOCKING_OBSERVED"

    # Silence / non-blocking observation does not clear an escalated family.
    silent = registry.observe(_obs("INV-001", "RULE-7", blocking=False))
    assert silent["escalated"] is True
    assert silent["action"] == "ESCALATION_ACTIVE_NO_CLEAR"
    assert registry.family_state(fam_a)["escalated"] is True

    # Family clear requires passing replay AND strategy-change receipt.
    replay = ctrl.make_replay_receipt(fam_a, verdict="PASS", cases=3)
    strategy = ctrl.make_strategy_change_receipt(
        fam_a, from_strategy="single-patch", to_strategy="rca-class-fix"
    )
    _expect_error(
        "FAMILY_CLEAR_REJECTED",
        lambda: registry.clear_family(
            fam_a, replay_receipt=replay, strategy_change_receipt=None
        ),
    )
    _expect_error(
        "FAMILY_CLEAR_REJECTED",
        lambda: registry.clear_family(
            fam_a, replay_receipt=None, strategy_change_receipt=strategy
        ),
    )
    failing_replay = ctrl.make_replay_receipt(fam_a, verdict="FAIL", cases=3)
    _expect_error(
        "FAMILY_CLEAR_REJECTED",
        lambda: registry.clear_family(
            fam_a, replay_receipt=failing_replay, strategy_change_receipt=strategy
        ),
    )
    tampered = dict(strategy)
    tampered["to_strategy"] = "renamed"
    _expect_error(
        "FAMILY_CLEAR_REJECTED",
        lambda: registry.clear_family(
            fam_a, replay_receipt=replay, strategy_change_receipt=tampered
        ),
    )
    same_strategy = ctrl.make_strategy_change_receipt(
        fam_a, from_strategy="same", to_strategy="same"
    )
    _expect_error(
        "FAMILY_CLEAR_REJECTED",
        lambda: registry.clear_family(
            fam_a, replay_receipt=replay, strategy_change_receipt=same_strategy
        ),
    )
    cleared = registry.clear_family(
        fam_a, replay_receipt=replay, strategy_change_receipt=strategy
    )
    assert cleared["ok"] is True
    assert registry.family_state(fam_a)["escalated"] is False
    assert registry.family_state(fam_a)["consecutive_blocking"] == 0
    # After a valid clear, a new blocking observation starts at 1 again.
    after_clear = registry.observe(_obs("INV-001", "RULE-7"))
    assert after_clear["consecutive_blocking"] == 1
    assert after_clear["escalated"] is False

    # Third patch attempt on the same instance is blocked.
    patch_reg = ctrl.FailureFamilyRegistry()
    patch_family = ctrl.derive_family_id(rule_id="RULE-PATCH")
    patch_reg.observe(_obs(rule="RULE-PATCH"))
    assert patch_reg.request_patch(patch_family, "inst-9")["allowed"] is True
    assert patch_reg.request_patch(patch_family, "inst-9")["allowed"] is True
    third = patch_reg.request_patch(patch_family, "inst-9")
    assert third["allowed"] is False
    assert third["code"] == "THIRD_PATCH_BLOCKED"
    assert patch_reg.metrics()["third_patch_attempts_blocked"] == 1

    # Metrics are measured or explicitly null/NOT_MEASURED.
    empty = ctrl.FailureFamilyRegistry()
    empty_metrics = empty.metrics()
    assert empty_metrics["family_repeat_rate"] is None
    assert empty_metrics["escalations_per_10_findings"] is None
    assert "family_repeat_rate" in empty_metrics["unmeasured"]
    assert "escalations_per_10_findings" in empty_metrics["unmeasured"]
    measured = registry.metrics()
    assert isinstance(measured["family_repeat_rate"], float)
    assert isinstance(measured["escalations_per_10_findings"], float)
    assert measured["third_patch_attempts_blocked"] == 0
    assert measured["unmeasured"] == []

    # State persists to a local JSON file in tmp_path (existing state, no daemon).
    state_path = tmp_path / "family-breaker-state.json"
    registry.save(state_path)
    reloaded = ctrl.FailureFamilyRegistry.load(state_path)
    assert reloaded.family_state(fam_a)["consecutive_blocking"] == 1
    assert reloaded.metrics()["escalations"] == registry.metrics()["escalations"]

    # No scheduler/daemon/threading/network modules are imported.
    assert ctrl.RUNTIME_MODEL == "SYNCHRONOUS_IN_PROCESS_NO_SCHEDULER"
    source_text = Path(ctrl.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source_text)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])
    forbidden = {"threading", "sched", "asyncio", "multiprocessing", "subprocess", "socket"}
    assert not (imported & forbidden), imported & forbidden

    # Outcome metrics: monotonic blocking trajectory and convergence rounds <= 6.
    trajectory = ctrl.evaluate_convergence_trajectory([4, 2, 1, 0])
    assert trajectory["status"] == "PASS"
    assert trajectory["rounds_to_close"] == 3
    assert ctrl.evaluate_convergence_trajectory([1, 3, 0])["status"] == "FAIL"
    assert ctrl.evaluate_convergence_trajectory([9, 8, 7, 6, 5, 4, 3, 0])["status"] == "FAIL"
    assert ctrl.evaluate_convergence_trajectory([])["status"] == "HOLD"


def test_ac_aes_399(tmp_path):
    # Two consecutive blocking observations of the same family trigger escalate.
    registry = ctrl.FailureFamilyRegistry()
    family = ctrl.derive_family_id(invariant_id="INV-FAMILY", rule_id="RULE-1")
    first = registry.observe(_obs("INV-FAMILY", "RULE-1", message="first"))
    assert first["escalated"] is False
    second = registry.observe(_obs("INV-FAMILY", "RULE-1", message="second wording"))
    assert second["escalated"] is True
    assert second["action"] == "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"
    assert registry.family_state(family)["status"] == "ESCALATED"

    # Unrelated family does not inherit the count or escalation.
    unrelated = ctrl.derive_family_id(invariant_id="INV-OTHER", rule_id="RULE-2")
    other_first = registry.observe(_obs("INV-OTHER", "RULE-2"))
    other_second = registry.observe(_obs("INV-OTHER", "RULE-2"))
    assert other_first["family_id"] == unrelated != family
    assert other_first["consecutive_blocking"] == 1
    assert other_second["consecutive_blocking"] == 2
    assert other_second["family_id"] == unrelated
    # Escalation of the first family did not change its own count.
    assert registry.family_state(family)["consecutive_blocking"] == 2

    # Resolved family resets only with a regression (replay) receipt and
    # strategy-change receipt; silence does not reset.
    still = registry.observe(_obs("INV-FAMILY", "RULE-1", blocking=False))
    assert still["escalated"] is True
    replay = ctrl.make_replay_receipt(
        family,
        verdict="PASS",
        cases=2,
        regression_digest="a" * 64,
    )
    assert replay["regression_digest"] == "a" * 64
    strategy = ctrl.make_strategy_change_receipt(
        family, from_strategy="retry", to_strategy="independent-reviewer"
    )
    # Replay without strategy change fails closed.
    _expect_error(
        "FAMILY_CLEAR_REJECTED",
        lambda: registry.clear_family(
            family, replay_receipt=replay, strategy_change_receipt={}
        ),
    )
    # A tampered replay receipt cannot clear the family.
    tampered_replay = dict(replay)
    tampered_replay["verdict"] = "FAIL"
    _expect_error(
        "FAMILY_CLEAR_REJECTED",
        lambda: registry.clear_family(
            family,
            replay_receipt=tampered_replay,
            strategy_change_receipt=strategy,
        ),
    )
    assert registry.family_state(family)["escalated"] is True
    clear = registry.clear_family(
        family, replay_receipt=replay, strategy_change_receipt=strategy
    )
    assert clear["ok"] is True
    assert registry.family_state(family)["status"] == "CLEARED"
    assert registry.family_state(family)["escalated"] is False
    # After reset, same family needs two fresh blocking observations again.
    post_one = registry.observe(_obs("INV-FAMILY", "RULE-1"))
    post_two = registry.observe(_obs("INV-FAMILY", "RULE-1"))
    assert post_one["escalated"] is False
    assert post_two["escalated"] is True

    # Transition is persisted in existing loop state file (no scheduler/daemon).
    state_file = tmp_path / "loop-state.json"
    registry.save(state_file)
    loaded = ctrl.FailureFamilyRegistry.load(state_file)
    assert loaded.family_state(family)["escalated"] is True
    assert loaded.family_state(family)["consecutive_blocking"] == 2
    assert loaded.family_state(unrelated)["consecutive_blocking"] == 2
    # Third same-instance patch is blocked after reload as well.
    patch_family = ctrl.derive_family_id(rule_id="RULE-PATCH-399")
    patch_reg = ctrl.FailureFamilyRegistry()
    patch_reg.observe(_obs(rule="RULE-PATCH-399"))
    for _ in range(2):
        assert patch_reg.request_patch(patch_family, "same-instance")["allowed"] is True
    blocked = patch_reg.request_patch(patch_family, "same-instance")
    assert blocked["allowed"] is False
    assert blocked["code"] == "THIRD_PATCH_BLOCKED"
    assert patch_reg.metrics()["third_patch_attempts_blocked"] == 1
