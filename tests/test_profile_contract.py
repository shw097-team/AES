import ast
import copy
import json
import sys
from pathlib import Path

import pytest

from aes.orchestration import AESError, load_profile

ROOT = Path(__file__).resolve().parents[1]


def test_profile_values_and_modes():
    p = load_profile(ROOT)
    assert p["kind"] == "AES_JOINT_PROFILE"
    assert p["profile"] == "aes-joint"
    assert p["product_version"] == "1.1.0"
    assert p["ambp_revision"] == "2026.12.25-r18-fullstack-construction-closure"
    assert p["plugin_bindings"]["ckrs"] == "0.8.0"
    assert p["max_delivery_rounds"] == 3
    assert p["early_stop_on_acceptance"] is True
    assert p["reset_rounds_on_resume"] is False
    assert p["max_same_root_cause_strategies"] == 2
    l = p["lanes"]
    assert l["shared_max_active_children"] == 3
    assert l["ckrs_full_min_readonly_lanes"] == 2
    assert l["ckrs_full_max_readonly_lanes"] == 4
    assert l["require_disjoint_write_scope"] is True
    assert l["require_worktree_isolation_for_multi_lane"] is True
    assert l["python_threads_never_count_as_lanes"] is True
    assert p["unknown_effect_policy"] == "BLOCK_RECONCILE"
    assert p["budget"]["tokens"] == "NOT_MEASURED_UNLESS_HOST_RECEIPT"
    assert set(p["modes"]) == {"M0", "M1", "M2", "M3", "M4"}
    assert set(p["claim_status"]) == {"native_plan_e2e", "formal_release"}
    assert p["claim_status"]["formal_release"] == "RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY"
    assert p["claim_status"]["native_plan_e2e"] == "LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION"
    act = p["activation"]
    assert act["require_goal_card_for_modes"] == ["M2", "M3", "M4"]
    assert act["require_host_receipt_for_modes"] == ["M2", "M3", "M4"]
    assert act["require_lane_matrix_for_modes"] == ["M1", "M2", "M3", "M4"]


def _write_profile(tmp_path, data):
    p = tmp_path / "core" / "profiles" / "aes-joint.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_load_profile_rejects_tampered_contract_fields(tmp_path):
    base = json.loads((ROOT / "core" / "profiles" / "aes-joint.json").read_text(encoding="utf-8"))

    def bad(mutate, name):
        d = copy.deepcopy(base)
        mutate(d)
        root = tmp_path / name
        _write_profile(root, d)
        with pytest.raises(AESError) as e:
            load_profile(root)
        assert e.value.code == "PROFILE_INVALID", name

    def setkey(d, k, v):
        d[k] = v

    bad(lambda d: setkey(d, "max_delivery_rounds", 5), "rounds")
    bad(lambda d: setkey(d, "reset_rounds_on_resume", True), "reset")
    bad(lambda d: setkey(d, "early_stop_on_acceptance", False), "early")
    bad(lambda d: d["lanes"].__setitem__("shared_max_active_children", 9), "active")
    bad(lambda d: d["lanes"].__setitem__("ckrs_full_max_readonly_lanes", 9), "maxlanes")
    bad(lambda d: d["lanes"].__setitem__("require_worktree_isolation_for_multi_lane", False), "worktree")
    bad(lambda d: d["lanes"].__setitem__("allowed_roles", ["admin"]), "roles")
    bad(lambda d: setkey(d, "activation", {}), "activation")
    bad(lambda d: d["activation"].__setitem__("require_lane_matrix_for_modes", ["M1"]), "lanemodes")
    bad(lambda d: d["modes"].pop("M4"), "modes")
    bad(lambda d: d["modes"]["M0"].__setitem__("ckrs_full_allowed", "yes"), "modebool")
    bad(lambda d: d["budget"].__setitem__("tokens", "0"), "tokens")
    bad(lambda d: d["budget"].__setitem__("tasks_max", 0), "tasksmax")
    bad(lambda d: setkey(d, "unknown_effect_policy", "RETRY"), "unknown")
    bad(lambda d: d["claim_status"].__setitem__("retired_claim", "ANY_VALUE"), "claim")
    bad(lambda d: d["claim_status"].__setitem__("native_plan_e2e", "PROVEN"), "nativeplan")
    bad(lambda d: d["claim_status"].__setitem__("formal_release", "AUTHORIZED"), "release")
    bad(lambda d: setkey(d, "plugin_bindings", {}), "bindings")
    bad(lambda d: setkey(d, "status", "HOLD"), "status")
    bad(lambda d: setkey(d, "product_version", "9.9.9"), "prodver")
    bad(lambda d: setkey(d, "ambp_revision", "2099.01.01-r9"), "ambprev")
    bad(lambda d: d["plugin_bindings"].__setitem__("ckrs", "9.9.9"), "ckrsver")
    bad(lambda d: d.pop("ckrs_plugin_tree_sha256"), "ckrstree")
    bad(lambda d: d.__setitem__("ckrs_plugin_tree_sha256", "0" * 64), "ckrstreeval")
    bad(lambda d: d.pop("ckrs_plugin_tree_lf_sha256"), "ckrslf")
    bad(lambda d: d.__setitem__("ckrs_plugin_tree_lf_sha256", "0" * 64), "ckrslfval")
    bad(lambda d: d["plugin_bindings"].__setitem__("pa-ases-fde-stack", "9.9.9"), "fdever")


def test_schema_defs_and_digest_validation():
    schema = json.loads((ROOT / "core" / "contracts" / "aes-orchestration.schema.json").read_text(encoding="utf-8"))
    defs = set(schema["$defs"].keys())
    expected = {"GoalCard", "ExecPlan", "LaneMatrix", "HostCapabilityReceipt", "ActivationReceipt",
                "DelegationReceipt", "CKRSBindingReceipt", "CKRSV050BindingReceipt",
                "OrchestrationState", "CEEStudy"}
    assert expected <= defs
    assert schema["$defs"]["sha256"]["pattern"] == "^[0-9a-f]{64}$"
    assert schema["$defs"]["GoalCard"]["required"]
    task2 = json.loads((ROOT / "core" / "contracts" / "task.v2.schema.json").read_text(encoding="utf-8"))
    assert "IN_FLIGHT" in task2["properties"]["status"]["enum"]
    assert "goal_id" in task2["properties"] and "effect_id" in task2["properties"]
    for p in (ROOT / "core" / "contracts").glob("*.json"):
        json.loads(p.read_text(encoding="utf-8"))


def test_governance_readonly_and_stdlib_only():
    cr = (ROOT / "AMBP" / "governance" / "CR-REGISTER.md").read_text(encoding="utf-8")
    for i in range(1, 21):
        assert f"CR-AES-{i:03d}" in cr, i
    assert "authorized by user task 2026-12-19" in cr
    assert "SIGNED_BY" not in cr
    stdlib = set(sys.stdlib_module_names) | {"aes"}
    for p in sorted((ROOT / "src" / "aes").glob("*.py")):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] in stdlib, f"{p.name} imports {alias.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    assert node.module.split(".")[0] in stdlib, f"{p.name} imports {node.module}"
    for p in (ROOT / "src" / "aes").glob("*.py"):
        txt = p.read_text(encoding="utf-8")
        assert "PA-ASES_Workspace" not in txt and "CKRS_Workspace" not in txt
