import ast
import json
import sys
from pathlib import Path

from aes.orchestration import load_profile

ROOT = Path(__file__).resolve().parents[1]


def test_profile_values_and_modes():
    p = load_profile(ROOT)
    assert p["kind"] == "AES_JOINT_PROFILE"
    assert p["profile"] == "aes-joint"
    assert p["product_version"] == "0.1.0"
    assert p["max_delivery_rounds"] == 3
    assert p["early_stop_on_acceptance"] is True
    assert p["reset_rounds_on_resume"] is False
    assert p["max_same_root_cause_strategies"] == 2
    l = p["lanes"]
    assert l["shared_max_active_children"] == 3
    assert l["ckrs_full_min_readonly_lanes"] == 2
    assert l["ckrs_full_max_readonly_lanes"] == 4
    assert l["require_disjoint_write_scope"] is True
    assert l["python_threads_never_count_as_lanes"] is True
    assert p["unknown_effect_policy"] == "BLOCK_RECONCILE"
    assert p["budget"]["tokens"] == "NOT_MEASURED_UNLESS_HOST_RECEIPT"
    assert set(p["modes"]) == {"M0", "M1", "M2", "M3", "M4"}
    assert p["claim_status"]["synergy_1plus1_gt_2"] == "NOT_PROVEN"
    assert p["claim_status"]["formal_release"] == "NOT_AUTHORIZED"


def test_schema_defs_and_digest_validation():
    schema = json.loads((ROOT / "core" / "contracts" / "aes-orchestration.schema.json").read_text(encoding="utf-8"))
    defs = set(schema["$defs"].keys())
    expected = {"GoalCard", "ExecPlan", "LaneMatrix", "HostCapabilityReceipt", "ActivationReceipt",
                "DelegationReceipt", "CKRSBindingReceipt", "OrchestrationState", "CEEStudy"}
    assert expected <= defs
    assert schema["$defs"]["sha256"]["pattern"] == "^[0-9a-f]{64}$"
    assert schema["$defs"]["GoalCard"]["required"]
    task2 = json.loads((ROOT / "core" / "contracts" / "task.v2.schema.json").read_text(encoding="utf-8"))
    assert "IN_FLIGHT" in task2["properties"]["status"]["enum"]
    assert "goal_id" in task2["properties"] and "effect_id" in task2["properties"]
    # every JSON file in core/contracts must parse
    for p in (ROOT / "core" / "contracts").glob("*.json"):
        json.loads(p.read_text(encoding="utf-8"))


def test_governance_readonly_and_stdlib_only():
    cr = (ROOT / "AMBP" / "governance" / "CR-REGISTER.md").read_text(encoding="utf-8")
    for i in range(1, 6):
        assert f"CR-AES-00{i}" in cr
    assert "authorized by user task 2026-12-19" in cr
    # no invented signature keywords for AES scope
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
