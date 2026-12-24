"""REQ-AES-120 negative (AC-AES-205): anti-degradation fail-closed checks."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

AES_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = AES_ROOT.parent
sys.path.insert(0, str(AES_ROOT / "src"))

from aes import tools_v1  # noqa: E402

EVID = AES_ROOT / "evidence" / "v1" / "tools"


def _load():
    registry = tools_v1.load_registry(tools_v1.resolve_registry_path(REPO_ROOT))
    sources = tools_v1.load_json(tools_v1.resolve_sources_path(REPO_ROOT))
    req_ids = [r["id"] for r in sources["requirements"]]
    return registry, req_ids


def _find(registry, tool_id):
    return next(t for t in registry["tools"] if t["id"] == tool_id)


def _has(errors, prefix):
    return any(e == prefix or e.startswith(prefix) for e in errors)


def test_req_120_negative():
    registry, req_ids = _load()
    assert tools_v1.validate_registry(registry, required_req_ids=req_ids) == []

    # 1. mandatory tools downgraded to optional/disposition -> rejected.
    for req_id, actual, bad_disp in (
        ("openspec", "openspec", "JIT_ON_DEMAND"),
        ("python", "python", "SUPPORT_ONLY"),
        ("git", "git", "NOT_APPLICABLE"),
        ("node", "nodejs", "CANDIDATE_EVAL"),
    ):
        mutated = copy.deepcopy(registry)
        _find(mutated, actual)["disposition"] = bad_disp
        errors = tools_v1.validate_registry(mutated, required_req_ids=req_ids)
        assert _has(errors, f"MANDATORY_TOOL_DOWNGRADED:{req_id}"), (req_id, errors)

    # 2. mandatory tool missing / silently renamed / pin changed / trigger changed.
    for actual, req_id in (("git", "git"), ("nodejs", "node")):
        mutated = copy.deepcopy(registry)
        mutated["tools"] = [t for t in mutated["tools"] if t["id"] != actual]
        mutated["tool_count"] = len(mutated["tools"])
        assert _has(
            tools_v1.validate_registry(mutated, required_req_ids=req_ids),
            f"MANDATORY_TOOL_MISSING:{req_id}")
    mutated = copy.deepcopy(registry)
    _find(mutated, "openspec")["id"] = "openspec-renamed"
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        "MANDATORY_TOOL_MISSING:openspec")
    mutated = copy.deepcopy(registry)
    _find(mutated, "openspec")["version_pin"] = "OpenSpec 2.0.0"
    _find(mutated, "openspec")["name"] = "OpenSpec 2.0.0"
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        "MANDATORY_VERSION_PIN_MISMATCH:openspec")
    mutated = copy.deepcopy(registry)
    _find(mutated, "rea")["trigger"] = "EVIDENCE_ONLY"
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        "MANDATORY_TRIGGER_INVALID:rea")

    # 3. silent alias / rename collisions.
    mutated = copy.deepcopy(registry)
    _find(mutated, "git")["aliases"] = list(_find(mutated, "git").get("aliases", [])) + ["T-mise"]
    errors = tools_v1.validate_registry(mutated, required_req_ids=req_ids)
    assert _has(errors, "ALIAS_COLLISION:t-mise")

    mutated = copy.deepcopy(registry)
    _find(mutated, "git")["aliases"] = list(_find(mutated, "git").get("aliases", [])) + ["temporal"]
    errors = tools_v1.validate_registry(mutated, required_req_ids=req_ids)
    assert _has(errors, "ALIAS_COLLISION:temporal")
    assert _has(errors, "ALIAS_DISPOSITION_CONFLICT:temporal")

    mutated = copy.deepcopy(registry)
    _find(mutated, "git")["name"] = _find(mutated, "python")["name"]
    errors = tools_v1.validate_registry(mutated, required_req_ids=req_ids)
    assert _has(errors, "TOOL_NAME_DUPLICATE")

    mutated = copy.deepcopy(registry)
    _find(mutated, "git")["id"] = "python"
    errors = tools_v1.validate_registry(mutated, required_req_ids=req_ids)
    assert _has(errors, "TOOL_ID_DUPLICATE:python")

    # 4. candidate preinstall without SBB/grant -> rejected.
    candidate_id = next(t["id"] for t in registry["tools"]
                        if t["disposition"] == "CANDIDATE_EVAL")
    mutated = copy.deepcopy(registry)
    _find(mutated, candidate_id)["preinstalled"] = True
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        f"PREINSTALLED_WITHOUT_GATE:{candidate_id}")

    jit_id = next(t["id"] for t in registry["tools"]
                  if t["disposition"] == "JIT_ON_DEMAND")
    mutated = copy.deepcopy(registry)
    _find(mutated, jit_id)["install_state"] = "INSTALLED"
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        f"PREINSTALLED_WITHOUT_GATE:{jit_id}")

    # 5. unknown / empty / duplicate / malformed required_by.
    for value, expected in (
        ("REQ-AES-999", "REQUIRED_BY_UNKNOWN"),
        ("", "REQUIRED_BY_EMPTY"),
        (" , ", "REQUIRED_BY_EMPTY"),
        ("REQ-AES-111,REQ-AES-111", "REQUIRED_BY_DUPLICATE"),
        ("NOT-A-REQ", "REQUIRED_BY_REF_INVALID"),
    ):
        mutated = copy.deepcopy(registry)
        mutated["tools"][0]["required_by"] = value
        errors = tools_v1.validate_registry(mutated, required_req_ids=req_ids)
        assert _has(errors, expected), (value, errors)

    # 6. ADR binding missing / unknown / definitions broken.
    mutated = copy.deepcopy(registry)
    mutated["tools"][0]["anti_degradation_rule"] = "no adr here"
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        f"ADR_BINDING_MISSING:{mutated['tools'][0]['id']}")

    mutated = copy.deepcopy(registry)
    mutated["tools"][0]["anti_degradation_rule"] = "ADR-99"
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        f"ADR_REF_UNKNOWN:{mutated['tools'][0]['id']}:ADR-99")

    mutated = copy.deepcopy(registry)
    mutated["anti_degradation_rules"] = mutated["anti_degradation_rules"][:-1]
    errors = tools_v1.validate_registry(mutated, required_req_ids=req_ids)
    assert "ADR_DEFINITIONS_COUNT_INVALID" in errors

    # 7. r12 REJECTED frameworks cannot be revived or dropped.
    for rid, revived_disp in (("temporal", "JIT_ON_DEMAND"),
                              ("langgraph", "CANDIDATE_EVAL"),
                              ("graphrag", "SUPPORT_ONLY")):
        mutated = copy.deepcopy(registry)
        _find(mutated, rid)["disposition"] = revived_disp
        errors = tools_v1.validate_registry(mutated, required_req_ids=req_ids)
        assert _has(errors, f"R12_REJECTED_REVIVED:{rid}"), (rid, errors)
    mutated = copy.deepcopy(registry)
    mutated["tools"] = [t for t in mutated["tools"] if t["id"] != "temporal"]
    mutated["tool_count"] = len(mutated["tools"])
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        "R12_REJECTED_MISSING:temporal")

    mutated = copy.deepcopy(registry)
    _find(mutated, "X-Runtime4")["disposition"] = "SUPPORT_ONLY"
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        "ANTI_PATTERN_NOT_REJECTED:X-Runtime4")

    mutated = copy.deepcopy(registry)
    mutated["tools"][0]["disposition"] = "OPTIONAL"
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        f"TOOL_DISPOSITION_INVALID:{mutated['tools'][0]['id']}:OPTIONAL")

    # 8. pending receipts claimed verified -> rejected; bare "VERIFIED" not counted.
    mutated = copy.deepcopy(registry)
    _find(mutated, "openspec")["receipt_verified"] = True
    assert _has(
        tools_v1.validate_registry(mutated, required_req_ids=req_ids),
        "RECEIPT_PENDING_CLAIMED_VERIFIED:openspec")

    mutated = copy.deepcopy(registry)
    _find(mutated, "openspec")["consumer_receipt"] = "VERIFIED"
    _find(mutated, "openspec")["sha256"] = "a" * 64
    receipt = tools_v1.build_coverage_receipt(
        mutated, required_req_ids=req_ids)
    assert receipt["verified_receipt_fields"]["consumer_receipt"] == 0
    assert receipt["verified_receipt_fields"]["total"] == 0
    assert receipt["mandatory_qualified_consumed"] == 0
    # A malformed/empty toolchain realization cannot upgrade the count.
    receipt_live_empty = tools_v1.build_coverage_receipt(
        registry, required_req_ids=req_ids,
        qualified_toolchain={"kind": "AES_TOOLCHAIN_REALIZATION",
                             "errors": [], "realizations": {}})
    assert receipt_live_empty["mandatory_qualified_consumed"] == 0
    assert receipt_live_empty["qualified_toolchain"]["qualified_consumed"] == 0
    live_tc = json.loads((AES_ROOT / "core/toolchains/r14-toolchain.json").read_text(encoding="utf-8"))
    assert len(tools_v1.qualified_realizations(live_tc, base_dir=AES_ROOT)) == 8
    forged_tc = copy.deepcopy(live_tc)
    forged_tc["realizations"]["openspec"]["consumption_ref"] = "evidence/r14/toolchain/missing.json"
    assert len(tools_v1.qualified_realizations(forged_tc, base_dir=AES_ROOT)) == 7
    assert tools_v1.is_verified_receipt("VERIFIED") is False

    # 9. Generated anti-degradation negative artifact.
    artifact = json.loads(
        (EVID / "anti-degradation-negatives.json").read_text(encoding="utf-8"))
    assert artifact["all_rejected"] is True
    assert artifact["case_count"] == artifact["passed_count"] == 15
    cases = {c["case"]: c for c in artifact["cases"]}
    assert cases["pending_not_verified_invariant"]["passed"] is True
    assert cases["pending_not_verified_invariant"]["errors"] == []
    assert cases["mandatory_downgrade"]["passed"] is True
    assert cases["candidate_preinstalled"]["passed"] is True
    assert cases["r12_rejected_revived"]["passed"] is True
