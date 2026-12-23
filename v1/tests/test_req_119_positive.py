"""REQ-AES-119 / AC-AES-202 positive: seven-duty exact-set JIT + prefab lifecycle."""

from __future__ import annotations

import copy
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AES_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AES_ROOT / "src"))

from aes import jit_v1, prefab_v1  # noqa: E402


NOW = "2026-12-23T00:00:00Z"
ENV = {
    "runtime": "codex-native",
    "model": "deepseek-v4.1-flash",
    "host": "local-test-env",
}


def _hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _valid_prefab() -> dict:
    prefab = {
        "kind": prefab_v1.PREFAB_KIND,
        "schema_version": 1,
        "prefab_id": "prefab-v1-verified-repair-lane",
        "version": "1.0.0",
        "maker": "aes_evolution",
        "environment": dict(ENV),
        "created_at": NOW,
        "expires_at": "2027-12-31T00:00:00Z",
        "workload": {
            "kind": "TEXT_REWRITE_V1", "pattern": "foo|bar", "replacement": "X",
            "required_pattern": "[a-z ]+", "max_length": 40,
        },
        "positive_replay": [
            {"case_id": "pos-1", "input_text": "foo bar", "expected_output": "X X"},
            {"case_id": "pos-2", "input_text": "alpha bar", "expected_output": "alpha X"},
            {"case_id": "pos-3", "input_text": "bar foo", "expected_output": "X X"},
        ],
        "negative_replay": [
            {"case_id": "neg-1", "input_text": "FOO", "expected": "REJECT"},
            {"case_id": "neg-2", "input_text": "a" * 50, "expected": "REJECT"},
        ],
        "bounds": {"bounded": True, "max_rounds": 2, "unbounded_self_rewrite": False},
        "rollback": {"strategy": "RESTORE_LAST_KNOWN_GOOD", "ref": "prefab://lkg"},
        "fallback": {"mode": "NATIVE_DIRECT", "ref": "native-codex"},
    }
    prefab["consumer_receipt"] = prefab_v1.make_consumption_receipt(
        prefab, consumer="fde_assure",
        effect="Reused verified repair prefab for bounded v1 repair lane",
        task_id="T-V1-PREFAB-REUSE", input_text="bar foo", consumed_at=NOW,
    )
    return prefab


def _assemble(task_id: str, features: list[str], mapping: dict) -> list[dict]:
    derived = jit_v1.derive_trigger_basis(features)
    decisions = []
    for duty in jit_v1.DUTIES:
        if duty in mapping:
            decisions.append(mapping[duty])
        else:
            assert duty not in derived, f"triggered duty {duty} missing from mapping"
            decisions.append(
                jit_v1.make_noninvoked_decision(
                    duty,
                    task_id,
                    task_features=features,
                    status="NOT_TRIGGERED",
                    reason="no trigger feature for this duty on this task",
                )
            )
    return decisions


def test_req_119_positive(tmp_path):
    # The seven duties are the exact named set.
    assert tuple(jit_v1.DUTIES) == (
        "Context",
        "Skill",
        "Harness",
        "Trajectory",
        "ToolRealization",
        "Verification",
        "Evolution",
    )
    assert "ALWAYS_ON" not in jit_v1.STATUSES

    # --- Verified prefab lifecycle: version, positive+negative replay, actual
    # consumer receipt, expiry and rollback/fallback -------------------------
    prefab = _valid_prefab()
    assert prefab["version"] == "1.0.0"
    assert len(prefab["positive_replay"]) >= 2
    assert len(prefab["negative_replay"]) >= 2
    qual = prefab_v1.qualify_prefab(
        prefab, now=NOW, expected_environment=ENV, consumer_receipt=prefab["consumer_receipt"]
    )
    assert qual["ok"] is True, qual["errors"]
    assert qual["status"] == "QUALIFIED"
    assert qual["lifecycle_state"] == "QUALIFIED"
    assert qual["positive_cases"] == 3 and qual["negative_cases"] == 2
    assert qual["claim_ceiling"] == "TEST_ENV_ONLY"
    assert qual["host_authenticity_verified"] is False
    qual_repeat = prefab_v1.qualify_prefab(
        prefab, now=NOW, expected_environment=ENV, consumer_receipt=prefab["consumer_receipt"]
    )
    assert qual_repeat["digest"] == qual["digest"], "qualification receipt must be deterministic"
    rollback = prefab_v1.rollback_prefab(prefab, reason="bounded repair complete", now=NOW)
    assert rollback["ok"] is True
    assert rollback["lifecycle_state"] == "ROLLED_BACK"
    assert rollback["fallback_mode"] == "NATIVE_DIRECT"
    lifecycle = prefab_v1.lifecycle_status(
        prefab, now=NOW, expected_environment=ENV, consumer_receipt=prefab["consumer_receipt"]
    )
    assert lifecycle["qualified"] is True
    assert lifecycle["lifecycle_state"] == "QUALIFIED"
    assert prefab_v1.is_expired(prefab, now="2028-01-01T00:00:00Z") is True
    assert prefab_v1.is_expired(prefab, now=NOW) is False

    base_dir = tmp_path / "jit"

    # Task A: Context, Skill, Verification invoked; Skill is progressive;
    # Context projects source/version/ACL/requirements/acceptance/budget.
    features_a = ["context_projection", "skill_needed", "verification_required"]
    task_a = "T-V1-FEATURE"
    ctx = jit_v1.make_invoked_decision(
        "Context",
        task_a,
        task_features=features_a,
        producer="aes_context_projection",
        consumer="plan_compiler",
        artifact_bytes="context projection for T-V1-FEATURE\n",
        effect="context projected into compiler plan task",
        base_dir=base_dir,
        extra={
            "context_projection": {
                "source": "AES/src/aes/jit_v1.py",
                "version": "1.0.0",
                "acl": {"scope": "workspace-write", "allowed": True},
                "requirements": ["REQ-AES-119"],
                "acceptance": ["AC-AES-202"],
                "budget": {"max_tokens": 4000, "max_wall_seconds": 60},
            }
        },
    )
    skill = jit_v1.make_invoked_decision(
        "Skill",
        task_a,
        task_features=features_a,
        producer="aes_skill_registry",
        consumer="fde_execute",
        artifact_bytes="skill instructions for verified change\n",
        effect="progressive skill instructions consumed by execute",
        base_dir=base_dir,
        extra={
            "skill_id": "aes.skill.verified-change",
            "progressive_disclosure": {
                "stages": ["metadata", "instructions", "reference"]
            },
        },
    )
    verification = jit_v1.make_invoked_decision(
        "Verification",
        task_a,
        task_features=features_a,
        producer="aes_verification_oracle",
        consumer="fde_assure",
        artifact_bytes="verification oracle result for T-V1-FEATURE\n",
        effect="fresh oracle evidence consumed by assure",
        base_dir=base_dir,
        extra={
            "verification": {
                "oracle_digest": _hex("oracle-T-V1-FEATURE"),
                "result": "PASS",
                "fresh": True,
            }
        },
    )
    a_map = {"Context": ctx, "Skill": skill, "Verification": verification}

    # Task B: Harness/Trajectory/ToolRealization invoked; Evolution BLOCKED.
    features_b = [
        "harness_needed",
        "trajectory_needed",
        "tool_realization_needed",
        "evolution_candidate",
    ]
    task_b = "T-V1-EXECUTION"
    harness = jit_v1.make_invoked_decision(
        "Harness",
        task_b,
        task_features=features_b,
        producer="aes_harness_adapter",
        consumer="fde_execute",
        artifact_bytes="harness sandbox binding for T-V1-EXECUTION\n",
        effect="harness binding consumed under Native scheduler",
        base_dir=base_dir,
        extra={
            "native_scheduler_preserved": True,
            "scheduler_owner": jit_v1.NATIVE_SCHEDULER_OWNER,
        },
    )
    trajectory = jit_v1.make_invoked_decision(
        "Trajectory",
        task_b,
        task_features=features_b,
        producer="aes_trajectory_adapter",
        consumer="fde_assure",
        artifact_bytes="trajectory resume checkpoint for T-V1-EXECUTION\n",
        effect="trajectory checkpoint consumed by assure",
        base_dir=base_dir,
        extra={
            "native_scheduler_preserved": True,
            "scheduler_owner": jit_v1.NATIVE_SCHEDULER_OWNER,
        },
    )
    tool_realization = jit_v1.make_invoked_decision(
        "ToolRealization",
        task_b,
        task_features=features_b,
        producer="aes_trc",
        consumer="fde_assure",
        artifact_bytes="tool realization receipt for pytest 9.1.1\n",
        effect="qualified tool realization consumed by assure",
        base_dir=base_dir,
        extra={
            "tool_realization": {
                "tool_id": "pytest",
                "version": "9.1.1",
                "selection": "Selected",
                "state": "CONSUMED",
                "consumer": "fde_assure",
            }
        },
    )
    blocked_evolution = jit_v1.make_noninvoked_decision(
        "Evolution",
        task_b,
        task_features=features_b,
        status="BLOCKED",
        reason="no qualified prefab for this environment yet",
        authorized=False,
    )
    b_map = {
        "Harness": harness,
        "Trajectory": trajectory,
        "ToolRealization": tool_realization,
        "Evolution": blocked_evolution,
    }

    # Task C: Evolution invoked with verified prefab; Context SKIPPED_BY_POLICY.
    features_c = ["context_projection", "prefab_reuse"]
    task_c = "T-V1-EVOLUTION"
    skipped_context = jit_v1.make_noninvoked_decision(
        "Context",
        task_c,
        task_features=features_c,
        status="SKIPPED_BY_POLICY",
        reason="minimal prefab reuse task exempted by named policy",
        authorized=False,
        policy_ref="policy:aes-v1:minimal-context-opt-out",
    )
    evolution = jit_v1.make_invoked_decision(
        "Evolution",
        task_c,
        task_features=features_c,
        producer="aes_evolution",
        consumer="fde_assure",
        artifact_bytes="verified prefab reuse for T-V1-EVOLUTION\n",
        effect="verified prefab reused for bounded repair",
        base_dir=base_dir,
        extra={
            "prefab": copy.deepcopy(prefab),
            "prefab_version": "1.0.0",
            "evolution_bounds": {"bounded": True, "max_rounds": 2},
            "environment": dict(ENV),
        },
    )
    c_map = {"Context": skipped_context, "Evolution": evolution}

    # Task D: no trigger features -> every duty considered and NOT_TRIGGERED.
    features_d: list[str] = []
    task_d = "T-V1-NULL"
    d_map: dict = {}

    task_decisions = {
        task_a: _assemble(task_a, features_a, a_map),
        task_b: _assemble(task_b, features_b, b_map),
        task_c: _assemble(task_c, features_c, c_map),
        task_d: _assemble(task_d, features_d, d_map),
    }
    features_map = {
        task_a: features_a,
        task_b: features_b,
        task_c: features_c,
        task_d: features_d,
    }
    result = jit_v1.evaluate_task_routing(
        task_decisions,
        task_features_by_task=features_map,
        base_dir=base_dir,
        now=NOW,
        expected_environment=ENV,
    )
    assert result["ok"] is True, result["errors"]
    assert result["status"] == "PASS_TESTED"
    assert result["errors"] == []
    assert result["tasks"] == 4
    assert result["exact_set"] is True
    assert result["claim_ceiling"] == "TEST_ENV_ONLY"
    assert result["host_authenticity_verified"] is False

    total = {status: 0 for status in jit_v1.STATUSES}
    for task_id, task_result in result["results"].items():
        assert task_result["ok"] is True, (task_id, task_result["errors"])
        assert task_result["considered"] == 7
        for status, count in task_result["counts"].items():
            total[status] += count
    assert sum(total.values()) == 28
    assert total["INVOKED"] == 7
    assert total["BLOCKED"] == 1
    assert total["SKIPPED_BY_POLICY"] == 1
    assert total["NOT_TRIGGERED"] == 19
    assert all(
        result["results"][task_id]["counts"]["NOT_TRIGGERED"] == 7
        for task_id in [task_d]
    )

    # Routing receipt is deterministic for identical inputs.
    result_repeat = jit_v1.evaluate_task_routing(
        task_decisions,
        task_features_by_task=features_map,
        base_dir=base_dir,
        now=NOW,
        expected_environment=ENV,
    )
    assert result_repeat["digest"] == result["digest"]

    # Trigger derivation is exact and deterministic.
    assert jit_v1.derive_trigger_basis(features_a) == {
        "Context": ["context_projection"],
        "Skill": ["skill_needed"],
        "Verification": ["verification_required"],
    }
    assert jit_v1.derive_trigger_basis([]) == {}

    # Duty-specific positive validators.
    assert jit_v1.validate_skill_disclosure(
        {"stages": ["metadata", "instructions", "reference"]}
    ) == []
    assert jit_v1.validate_skill_disclosure({"stages": ["metadata"]}) == []
    assert jit_v1.validate_context_projection(
        {
            "source": ["AES/AMBP/blueprint/02-domain-requirements.md"],
            "version": "2026.12.23-r14",
            "acl": ["workspace-write"],
            "requirements": ["REQ-AES-119"],
            "acceptance": ["AC-AES-202"],
            "budget": 4000,
        }
    ) == []
