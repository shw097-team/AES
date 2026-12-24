"""REQ-AES-120 positive (AC-AES-204): single tool registry + coverage."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

AES_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = AES_ROOT.parent
sys.path.insert(0, str(AES_ROOT / "src"))

from aes import tools_v1  # noqa: E402

EVID = AES_ROOT / "evidence" / "v1" / "tools"


def test_req_120_positive():
    registry_path = tools_v1.resolve_registry_path(REPO_ROOT)
    assert registry_path.is_file()
    assert registry_path.name == "TOOLCHAIN-REGISTRY.json"
    registry = tools_v1.load_registry(registry_path)
    sources = tools_v1.load_json(tools_v1.resolve_sources_path(REPO_ROOT))
    req_ids = [r["id"] for r in sources["requirements"]]
    assert len(req_ids) == 130

    # Single registry validates cleanly.
    errors = tools_v1.validate_registry(registry, required_req_ids=req_ids)
    assert errors == [], errors
    assert registry["kind"] == tools_v1.REGISTRY_KIND
    assert registry["tool_count"] == len(registry["tools"]) == 229
    assert registry["mandatory_toolchain_count"] == 8

    tools = registry["tools"]
    by_id = {t["id"]: t for t in tools}
    assert len(by_id) == len(tools)

    # Every named item has disposition in the allowed set + required fields.
    counts = {d: 0 for d in tools_v1.DISPOSITIONS}
    for tool in tools:
        assert tool["disposition"] in tools_v1.DISPOSITIONS
        counts[tool["disposition"]] += 1
        for field in ("id", "name", "category", "disposition", "purpose",
                      "consumer", "required_by", "anti_degradation_rule",
                      "authorization", "rollback", "version_pin", "sha256",
                      "probe", "probe_receipt", "consumer_receipt", "trigger",
                      "expiry", "license"):
            assert isinstance(tool.get(field), str) and tool[field].strip(), (
                tool["id"], field)
        tokens = [x.strip() for x in tool["required_by"].split(",") if x.strip()]
        assert tokens and len(tokens) == len(set(tokens))
        assert all(tok in req_ids for tok in tokens), tool["id"]
        assert tool.get("preinstalled") is not True

    # 8 mandatory tools remain ACTIVE_REQUIRED with pins.
    assert set(by_id[tid]["category"] for tid in by_id
               if by_id[tid]["category"] == "mandatory_toolchain") == {"mandatory_toolchain"}
    mandatory_ids = [t["id"] for t in tools if t["category"] == "mandatory_toolchain"]
    assert len(mandatory_ids) == 8
    for req_id in tools_v1.MANDATORY_TOOL_IDS:
        actual = tools_v1.MANDATORY_REGISTRY_ID.get(req_id, req_id)
        tool = by_id[actual]
        assert tool["disposition"] == "ACTIVE_REQUIRED"
        assert tool["category"] == "mandatory_toolchain"
        assert tool["trigger"] == "MANDATORY_SCOPE"
        assert tools_v1.MANDATORY_VERSION_PINS[req_id] in (
            tool["version_pin"] + " " + tool["name"])
        assert tool["consumer"].strip()

    # 30 ADR bindings: every tool bound, every ADR referenced.
    adr_defs = registry["anti_degradation_rules"]
    assert len(adr_defs) == 30
    assert sorted(d["id"] for d in adr_defs) == tools_v1.expected_adr_ids()
    referenced = set()
    for tool in tools:
        refs = set(re.findall(r"ADR-\d{2}", tool["anti_degradation_rule"]))
        assert refs, tool["id"]
        assert refs <= set(tools_v1.expected_adr_ids())
        referenced |= refs
    assert referenced == set(tools_v1.expected_adr_ids())

    # Alias collision check (independent of validator).
    token_owner = {}
    for tool in tools:
        toks = {re.sub(r"\s+", " ", tool["id"].strip()).casefold(),
                re.sub(r"\s+", " ", tool["name"].strip()).casefold()}
        toks |= {re.sub(r"\s+", " ", a.strip()).casefold()
                 for a in tool.get("aliases", [])}
        for tok in toks:
            assert tok not in token_owner or token_owner[tok] == tool["id"], tok
            token_owner[tok] = tool["id"]

    # r12 rejected frameworks stay rejected; anti-patterns rejected.
    for rid in tools_v1.R12_REJECTED_FRAMEWORKS:
        assert rid in by_id and by_id[rid]["disposition"] == "REJECTED", rid
    for aid in tools_v1.ANTI_PATTERN_IDS:
        assert by_id[aid]["disposition"] == "REJECTED"

    # r10/r12 named union fully covered.
    missing_union = [label for label, ids in tools_v1.R12_NAMED_UNION.items()
                     if not any(i in by_id for i in ids)]
    assert missing_union == []

    # Pending receipts are NOT verified; no faked verified receipts.
    for req_id in tools_v1.MANDATORY_TOOL_IDS:
        actual = tools_v1.MANDATORY_REGISTRY_ID.get(req_id, req_id)
        tool = by_id[actual]
        assert tools_v1.is_pending_placeholder(tool["probe_receipt"])
        assert tools_v1.is_pending_placeholder(tool["consumer_receipt"])
        assert tools_v1.is_verified_receipt(tool["probe_receipt"]) is False
        assert tools_v1.is_verified_receipt(tool["consumer_receipt"]) is False
    assert tools_v1.is_verified_receipt("PENDING_V1_EXECUTION") is False
    assert tools_v1.is_verified_receipt("VERIFIED") is False
    assert tools_v1.is_verified_receipt({
        "kind": "AES_TOOL_PROBE_RECEIPT", "executed": True, "exit": 0,
        "receipt_ref": "PENDING_V1_EXECUTION"}) is False
    assert tools_v1.is_verified_receipt({
        "kind": "AES_TOOL_PROBE_RECEIPT", "executed": True, "exit": 0,
        "receipt_ref": "evidence/v1/tools/some-probe.json"}) is True

    # Coverage receipt artifact matches computation exactly.
    artifact = json.loads(
        (EVID / "tool-coverage-receipt.json").read_text(encoding="utf-8"))
    live_tc = json.loads(
        (AES_ROOT / "core/toolchains/r14-toolchain.json").read_text(encoding="utf-8"))
    assert len(tools_v1.qualified_realizations(live_tc, base_dir=AES_ROOT)) == 8
    computed = tools_v1.build_coverage_receipt(
        registry, required_req_ids=req_ids, as_of="2026-12-23",
        registry_source=artifact["registry_source"],
        qualified_toolchain=live_tc, toolchain_base_dir=AES_ROOT)
    computed["registry_sha256"] = artifact["registry_sha256"]
    computed["qualified_toolchain_source"] = "core/toolchains/r14-toolchain.json"
    computed["qualified_toolchain_sha256"] = hashlib.sha256(
        (AES_ROOT / "core/toolchains/r14-toolchain.json").read_bytes()).hexdigest()
    assert artifact == computed
    assert artifact["kind"] == tools_v1.COVERAGE_KIND
    assert artifact["tool_count"] == 229
    assert artifact["disposition_counts"] == counts
    assert artifact["mandatory_qualified_consumed"] == 8
    assert artifact["mandatory_qualified_consumed_display"] == "8/8"
    assert artifact["qualified_toolchain"]["qualified_consumed"] == 8
    assert all(r["qualification_source"] == "R14_LIVE_TOOLCHAIN_RECEIPT"
               for r in artifact["mandatory_tools"])
    assert artifact["pending_receipt_placeholders"] == 820
    assert artifact["pending_placeholder_by_field"] == {
        "consumer_receipt": 164, "license": 164, "probe": 164,
        "probe_receipt": 164, "sha256": 164}
    assert artifact["verified_receipt_fields"]["total"] == 0
    assert artifact["verified_claim"] is False
    assert artifact["adr_definitions_count"] == 30
    assert artifact["adr_bound_tool_count"] == 229
    assert artifact["tools_missing_adr"] == 0
    assert artifact["alias_collisions"] == 0
    assert artifact["r12_rejected_preserved"] is True
    assert artifact["r12_named_union_covered"] == artifact["r12_named_union_total"] == 29
    assert artifact["r12_named_union_missing"] == []
    assert artifact["anti_patterns_rejected"] == 8
    assert artifact["not_covered_count"] == 10
    assert artifact["claim_ceiling"] == "TEST_ENV_ONLY"
    assert artifact["host_authenticity_verified"] is False
    assert artifact["registry_digest"] == tools_v1.canonical_digest(registry)

    # Registry validation artifact + anti-degradation negatives artifact.
    validation = json.loads(
        (EVID / "registry-validation.json").read_text(encoding="utf-8"))
    assert validation["valid"] is True and validation["errors"] == []
    assert validation["tool_count"] == 229
    assert validation["mandatory_toolchain_count"] == 8
    assert validation["claim_ceiling"] == "TEST_ENV_ONLY"

    negatives = json.loads(
        (EVID / "anti-degradation-negatives.json").read_text(encoding="utf-8"))
    assert negatives["all_rejected"] is True
    assert negatives["case_count"] == negatives["passed_count"]
    assert negatives["case_count"] >= 14
    cases = {c["case"]: c for c in negatives["cases"]}
    assert cases["pending_not_verified_invariant"]["passed"] is True
    assert cases["mandatory_downgrade"]["passed"] is True
    assert cases["r12_rejected_revived"]["passed"] is True
    assert cases["candidate_preinstalled"]["passed"] is True
