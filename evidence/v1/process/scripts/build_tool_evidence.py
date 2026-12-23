#!/usr/bin/env python3
"""Build deterministic AES v1.0.0 evidence for REQ-AES-111 / 120 / 121.

Outputs (write scope):
  AES/evidence/v1/tools/**
  AES/evidence/v1/sbb/**
  AES/evidence/v1/governance/**

All outputs are UTF-8, sorted-key deterministic JSON.  No timestamps are
invented with the wall clock; a fixed ``2026-12-23`` evaluation instant is
used for freshness/expiry checks.  Synthetic SBB TRC receipts are explicitly
marked TEST_ENV_ONLY and never claim a host installation.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
AES_ROOT = REPO_ROOT / "AES"
EVID = AES_ROOT / "evidence" / "v1"
R14_REL = "research/aes-v1.0.0-ambp-r14-review-2026-12-23/deliverable/AMBP"
R14 = REPO_ROOT / R14_REL

sys.path.insert(0, str(AES_ROOT / "src"))

from aes import governance_v1, sbb_v1, tools_v1  # noqa: E402

AS_OF = "2026-12-23T00:00:00Z"
AS_OF_DATE = "2026-12-23"
CLAIM = "TEST_ENV_ONLY"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, obj) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return sha256_file(path)


def rel_posix(path: Path) -> str:
    return path.resolve().relative_to(REPO_ROOT).as_posix()


def case_row(name: str, mutation: str, expected: str, errors: list[str],
             invariant: bool = False) -> dict:
    matched = (not errors) if invariant else any(
        e == expected or e.startswith(expected) for e in errors)
    return {
        "case": name,
        "mutation": mutation,
        "expected_error_prefix": expected,
        "errors": sorted(set(errors))[:12],
        "passed": bool(matched),
    }


# ---------------------------------------------------------------------------
# REQ-AES-120 — tool registry / anti-degradation evidence
# ---------------------------------------------------------------------------

def build_tools(registry: dict, req_ids: list[str]) -> dict:
    registry_path = tools_v1.resolve_registry_path(REPO_ROOT)
    registry_rel = rel_posix(registry_path)
    errors = tools_v1.validate_registry(registry, required_req_ids=req_ids)
    if errors:
        raise SystemExit(f"tool registry validation failed: {errors}")

    tc_path = AES_ROOT / "core/toolchains/r14-toolchain.json"
    live_toolchain = None
    if tc_path.is_file():
        live_toolchain = json.loads(tc_path.read_text(encoding="utf-8-sig"))
    coverage = tools_v1.build_coverage_receipt(
        registry, required_req_ids=req_ids, as_of=AS_OF_DATE,
        registry_source=registry_rel, qualified_toolchain=live_toolchain,
        toolchain_base_dir=AES_ROOT)
    coverage["registry_sha256"] = sha256_file(registry_path)
    if live_toolchain is not None:
        coverage["qualified_toolchain_source"] = "core/toolchains/r14-toolchain.json"
        coverage["qualified_toolchain_sha256"] = sha256_file(tc_path)
    negatives = tools_v1.run_anti_degradation_negatives(
        registry, required_req_ids=req_ids)
    if not negatives["all_rejected"]:
        failing = [c["case"] for c in negatives["cases"] if not c["passed"]]
        raise SystemExit(f"tool anti-degradation negatives failed: {failing}")

    validation = {
        "schema_version": 1,
        "kind": "AES_V1_TOOL_REGISTRY_VALIDATION",
        "registry_source": registry_rel,
        "registry_sha256": sha256_file(registry_path),
        "canonical_target": "AES/AMBP/TOOLCHAIN-REGISTRY.json",
        "input_mode": ("CANONICAL_AMBP" if registry_rel.startswith("AES/AMBP/")
                       else "R14_RESEARCH_FALLBACK_MAIN_WILL_COPY_TO_AMBP"),
        "tool_count": len(registry.get("tools", [])),
        "mandatory_toolchain_count": coverage["mandatory_toolchain_count"],
        "errors": errors,
        "valid": not errors,
        "claim_ceiling": CLAIM,
    }
    write_json(EVID / "tools" / "tool-coverage-receipt.json", coverage)
    write_json(EVID / "tools" / "anti-degradation-negatives.json", negatives)
    write_json(EVID / "tools" / "registry-validation.json", validation)
    return {"coverage": coverage, "negatives": negatives, "validation": validation}


# ---------------------------------------------------------------------------
# REQ-AES-111 — shared SBB decision registry + dual-consumer evidence
# ---------------------------------------------------------------------------

def build_sbb_record() -> dict:
    source_files = (
        "bundle/packs/03-architecture-contracts.md",
        "bundle/packs/04-implementation-verification.md",
        "governance/CR-REGISTER.tsv",
        "sources.json",
    )
    source_refs = [f"{R14_REL}/{name}" for name in source_files]
    source_sha256 = {ref: sha256_file(REPO_ROOT / ref) for ref in source_refs}
    scope = [
        "REQ-AES-111",
        "REQ-AES-119",
        "REQ-AES-120",
        "REQ-AES-121",
    ]
    record = {
        "kind": "SBB_DECISION_RECORD",
        "schema_version": 1,
        "record_version": "v1",
        "decision_id": "DSBB-V1-111",
        "mission_id": "AES",
        "outcome_id": "OUT-REQ-AES-111",
        "trigger_basis": "architecture_change/new_capability",
        "source_refs": source_refs,
        "source_sha256": source_sha256,
        "candidates": [
            {
                "name": "Existing shared SBB decision-record capability (registry id: sbb) + v1 dual-consumer adapter",
                "disposition": "REUSE_WITH_ADAPTER",
                "fit_gap": (
                    "Compiler PACK03/PACK04 and FDE TRC must read one immutable "
                    "decision_id/output_digest; add shared sbb_v1 registry and "
                    "consumer receipt readback without a second registry"
                ),
                "why_or_reject": (
                    "reuses existing AES control-plane capability and native/Main "
                    "authority; no fourth runtime, no second SBB registry"
                ),
            },
            {
                "name": "Second FDE-local SBB registry / independent FDE re-selection",
                "disposition": "REJECT",
                "fit_gap": (
                    "would duplicate decision authority and split decision_id/digest "
                    "lineage between Compiler PACK03/PACK04 and FDE TRC"
                ),
                "why_or_reject": "ADR-12 forbids a second SBB registry and FDE re-selection",
            },
            {
                "name": "External policy/decision service",
                "disposition": "DEFER",
                "fit_gap": (
                    "no v1 trigger/grant and no named consumer beyond the existing "
                    "control plane; would add a daemon/runtime"
                ),
                "why_or_reject": "ADR-03/ADR-21: no fourth runtime or new daemon without SBB + grant",
            },
        ],
        "decision": "REUSE_WITH_ADAPTER",
        "fit_gap": (
            "Compiler PACK03/PACK04 and FDE TRC each need the same immutable "
            "decision_id/output_digest readback; SBB stays design-only and TRC "
            "installation requires a bound grant"
        ),
        "evidence_kind": "DESIGN_CONTRACT_TESTED",
        "pin": "AES 1.0.0 / AMBP 2026.12.23-r14",
        "authority": f"{R14_REL}/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md",
        "consumer_phase": "DESIGN_COMPILE",
        "consumer_task_id": "T05",
        "owner": "Main",
        "consumers": ["PACK03", "PACK04", "FDE_TRC"],
        "selected_tool_id": "sbb",
        "required_tool_ids": ["python", "pytest", "openspec"],
        "selection_ladder": ["NAMED", "SELECTED", "QUALIFIED", "ACTIVE", "CONSUMED"],
        "current_stage": "SELECTED",
        "reuse_validity": {
            "reusable": True,
            "scope": scope,
            "scope_digest": sbb_v1.canonical_digest(scope),
            "source_version": "AMBP-2026.12.23-r14",
            "valid_from": AS_OF,
            "expires_at": "2026-12-30T00:00:00Z",
            "revalidate_on": [
                "scope_digest_change",
                "source_digest_change",
                "tool_version_change",
                "owner_change",
                "ambp_revision_change",
            ],
        },
        "freshness": {
            "evaluated_at": AS_OF,
            "source_digest": "",
            "max_age_days": 7,
        },
        "expires_at": "2026-12-30T00:00:00Z",
        "install_authorized": False,
        "rollback": (
            "revert src/aes/sbb_v1.py and AES/evidence/v1/sbb artifacts; keep "
            "AMBP/r12/SBB-DECISIONS.json and historical bundle bytes unchanged"
        ),
        "supersedes": [],
    }
    record["freshness"]["source_digest"] = sbb_v1.source_fingerprint(record)
    return sbb_v1.seal_record(record)


def build_sbb(registry_path: Path) -> dict:
    record = build_sbb_record()
    registry_doc = {
        "schema_version": 1,
        "kind": sbb_v1.REGISTRY_KIND,
        "registry_id": sbb_v1.REGISTRY_ID,
        "claim_ceiling": CLAIM,
        "source_bundle": "AMBP-2026.12.23-r14",
        "single_registry_policy": (
            "ONE shared SBB decision-record registry; consumed by Compiler "
            "PACK03/PACK04 and FDE TRC with the same decision_id/output_digest"
        ),
        "consumers": ["PACK03", "PACK04", "FDE_TRC"],
        "decisions": [record],
    }
    registry_errors = sbb_v1.validate_registry(registry_doc, now=AS_OF, root=REPO_ROOT)
    if registry_errors:
        raise SystemExit(f"SBB registry validation failed: {registry_errors}")

    pack3_rel = f"{R14_REL}/bundle/packs/03-architecture-contracts.md"
    pack4_rel = f"{R14_REL}/bundle/packs/04-implementation-verification.md"

    def compiler_receipt(receipt_id: str, consumer: str, pack_rel: str,
                         effect: str) -> dict:
        return {
            "kind": sbb_v1.RECEIPT_KIND,
            "schema_version": 1,
            "receipt_id": receipt_id,
            "consumer": consumer,
            "consumer_stage": "DESIGN_COMPILE",
            "decision_id": record["decision_id"],
            "output_digest": record["output_digest"],
            "registry_ref": "evidence/v1/sbb/SBB-DECISION-REGISTRY.v1.json",
            "consumed_at": AS_OF,
            "effect": effect,
            "pack_ref": pack_rel,
            "pack_sha256": sha256_file(REPO_ROOT / pack_rel),
            "claim_ceiling": CLAIM,
            "host_authenticity_verified": False,
            "synthetic": False,
            "consumer_ref": f"evidence/v1/sbb/consumer-receipts/{receipt_id}.json",
        }

    p3 = compiler_receipt(
        "SBB-RCPT-COMPILER-PACK03", "PACK03", pack3_rel,
        "Compiler PACK03 architecture contracts consume shared SBB decision "
        "DSBB-V1-111 by the same decision_id/output_digest")
    p4 = compiler_receipt(
        "SBB-RCPT-COMPILER-PACK04", "PACK04", pack4_rel,
        "Compiler PACK04 implementation verification consumes shared SBB "
        "decision DSBB-V1-111 by the same decision_id/output_digest")
    trc = {
        "kind": sbb_v1.RECEIPT_KIND,
        "schema_version": 1,
        "receipt_id": "SBB-RCPT-FDE-TRC",
        "consumer": "FDE_TRC",
        "consumer_stage": "EXECUTE_TRC",
        "decision_id": record["decision_id"],
        "output_digest": record["output_digest"],
        "registry_ref": "evidence/v1/sbb/SBB-DECISION-REGISTRY.v1.json",
        "consumed_at": AS_OF,
        "effect": (
            "Synthetic local TRC consumer receipt (TEST_ENV_ONLY) proving the same "
            "decision_id/output_digest readback as Compiler PACK03/PACK04; "
            "consumer readback only, no host install performed"),
        "grant_id": "GRANT-V1-TRC-TEST-ENV-ONLY",
        "installed": False,
        "activated": False,
        "install_attempted": False,
        "simulation": "CONSUMER_READBACK_ONLY_NO_INSTALL",
        "rollback": "no install performed; synthetic TEST_ENV_ONLY receipt only",
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "synthetic": True,
        "receipt_origin": "SYNTHETIC_LOCAL_TEST_ENV_ONLY",
        "consumer_ref": "evidence/v1/sbb/consumer-receipts/SBB-RCPT-FDE-TRC.json",
    }
    grant = {
        "kind": sbb_v1.GRANT_KIND,
        "schema_version": 1,
        "grant_id": "GRANT-V1-TRC-TEST-ENV-ONLY",
        "decision_id": record["decision_id"],
        "output_digest": record["output_digest"],
        "tool_id": "sbb",
        "owner": "Main",
        "scope": "TEST_ENV_ONLY",
        "authorized_actions": ["CONSUME_DECISION", "READBACK_DECISION"],
        "status": "ACTIVE",
        "issued_at": AS_OF,
        "expires_at": "2026-12-30T00:00:00Z",
        "claim_ceiling": CLAIM,
        "synthetic": True,
        "note": (
            "synthetic local TEST_ENV_ONLY consumer grant; it does not "
            "authorize host installation (INSTALL action absent)"),
    }

    receipts = [p3, p4, trc]
    dual_errors = sbb_v1.verify_dual_consumption(
        record, receipts, now=AS_OF, root=REPO_ROOT)
    if dual_errors:
        raise SystemExit(f"SBB dual consumption verification failed: {dual_errors}")
    trc_gate_errors = sbb_v1.validate_trc_install(
        record, grant=grant, receipt=trc, now=AS_OF, root=REPO_ROOT)
    if trc_gate_errors:
        raise SystemExit(f"SBB TRC install gate failed: {trc_gate_errors}")

    dual_readback = {
        "schema_version": 1,
        "kind": "AES_V1_SBB_DUAL_CONSUMPTION_READBACK",
        "decision_id": record["decision_id"],
        "output_digest": record["output_digest"],
        "compiler_consumers": ["PACK03", "PACK04"],
        "fde_trc_consumer": "FDE_TRC",
        "same_decision_id": True,
        "same_output_digest": True,
        "consumer_receipts": [r["consumer_ref"] for r in receipts],
        "errors": dual_errors,
        "verified": not dual_errors,
        "evaluated_at": AS_OF,
        "trc_receipt_origin": "SYNTHETIC_LOCAL_TEST_ENV_ONLY",
        "synthetic_trc_receipt": True,
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "boundary": (
            "PACK03/PACK04 receipts bind real r14 bundle pack sha256; the FDE "
            "TRC consumer receipt is synthetic TEST_ENV_ONLY and performs no install"),
    }
    install_gate_check = {
        "schema_version": 1,
        "kind": "AES_V1_TRC_INSTALL_GATE_CHECK",
        "decision_id": record["decision_id"],
        "output_digest": record["output_digest"],
        "grant_id": grant["grant_id"],
        "grant_actions": grant["authorized_actions"],
        "install_authorized": False,
        "valid_grant_consumer_errors": trc_gate_errors,
        "valid_grant_consumer_ok": not trc_gate_errors,
        "no_grant_errors": sbb_v1.validate_trc_install(
            record, grant=None, receipt=trc, now=AS_OF, root=REPO_ROOT),
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "note": "no tool was installed; synthetic TEST_ENV_ONLY consumer readback only",
    }

    # Negative cases on the real generated artifacts (in-memory mutations).
    neg: list[dict] = []
    neg.append(case_row(
        "second_registry", "two SBB registries in collection",
        "SBB_SECOND_REGISTRY",
        sbb_v1.validate_registry_collection([registry_doc, copy.deepcopy(registry_doc)])))

    dup_record = copy.deepcopy(record)
    dup_record["decision"] = "REUSE_AS_IS"
    dup_record = sbb_v1.seal_record(dup_record)
    dup_registry = copy.deepcopy(registry_doc)
    dup_registry["decisions"].append(dup_record)
    neg.append(case_row(
        "duplicate_concept_conflict",
        "same outcome_id with different decision/digest in one registry",
        "SBB_CONCEPT_CONFLICT:OUT-REQ-AES-111",
        sbb_v1.validate_registry(dup_registry, now=AS_OF, root=REPO_ROOT)))

    neg.append(case_row(
        "missing_consumer_receipt", "remove FDE TRC receipt from dual readback",
        "SBB_CONSUMER_RECEIPT_MISSING:FDE_TRC",
        sbb_v1.verify_dual_consumption(record, [p3, p4], now=AS_OF, root=REPO_ROOT)))

    bad_digest = copy.deepcopy(p4)
    bad_digest["output_digest"] = "0" * 64
    neg.append(case_row(
        "digest_mismatch", "PACK04 receipt output_digest -> 0*64",
        "SBB_CONSUMER_DIGEST_MISMATCH:PACK04",
        sbb_v1.verify_dual_consumption(
            record, [p3, bad_digest, trc], now=AS_OF, root=REPO_ROOT)))

    neg.append(case_row(
        "install_without_grant", "TRC consumer receipt without grant",
        "SBB_INSTALL_WITHOUT_GRANT",
        sbb_v1.validate_trc_install(
            record, grant=None, receipt=trc, now=AS_OF, root=REPO_ROOT)))

    bad_install = copy.deepcopy(trc)
    bad_install["installed"] = True
    neg.append(case_row(
        "install_action_not_granted", "receipt installed=true with consumer-only grant",
        "SBB_INSTALL_WITHOUT_GRANT:ACTION_NOT_GRANTED",
        sbb_v1.validate_trc_install(
            record, grant=grant, receipt=bad_install, now=AS_OF, root=REPO_ROOT)))

    neg.append(case_row(
        "stale_decision_expired", "evaluate after expiry 2026-12-30",
        "SBB_STALE_DECISION:EXPIRED",
        sbb_v1.verify_dual_consumption(
            record, receipts, now="2026-12-31T00:00:00Z", root=REPO_ROOT)))

    stale_fresh = copy.deepcopy(record)
    stale_fresh["freshness"]["max_age_days"] = 1
    stale_fresh = sbb_v1.seal_record(stale_fresh)
    neg.append(case_row(
        "stale_decision_freshness", "freshness max_age_days=1 evaluated 2026-12-25",
        "SBB_STALE_DECISION:FRESHNESS_MAX_AGE",
        sbb_v1.validate_decision(
            stale_fresh, now="2026-12-25T00:00:00Z", root=REPO_ROOT)))

    neg.append(case_row(
        "expired_grant", "grant evaluated after 2026-12-30",
        "SBB_GRANT_EXPIRED",
        sbb_v1.validate_install_grant(record, grant, now="2026-12-31T00:00:00Z")))

    no_rollback = copy.deepcopy(record)
    no_rollback.pop("rollback", None)
    no_rollback = sbb_v1.seal_record(no_rollback)
    neg.append(case_row(
        "rollback_missing", "remove rollback then re-seal digest",
        "SBB_ROLLBACK_MISSING",
        sbb_v1.validate_decision(no_rollback, now=AS_OF, root=REPO_ROOT)))

    pending_rec = copy.deepcopy(p4)
    pending_rec["pending"] = True
    neg.append(case_row(
        "pending_consumer_receipt", "PACK04 receipt marked pending",
        "SBB_CONSUMER_RECEIPT_PENDING:PACK04",
        sbb_v1.verify_dual_consumption(
            record, [p3, pending_rec, trc], now=AS_OF, root=REPO_ROOT)))

    no_fitgap = copy.deepcopy(record)
    no_fitgap["candidates"][0].pop("fit_gap", None)
    no_fitgap = sbb_v1.seal_record(no_fitgap)
    neg.append(case_row(
        "candidate_fit_gap_missing", "candidate[0].fit_gap removed",
        "SBB_CANDIDATE_FIT_GAP_MISSING:0",
        sbb_v1.validate_decision(no_fitgap, now=AS_OF, root=REPO_ROOT)))

    negative_doc = {
        "schema_version": 1,
        "kind": "AES_V1_SBB_NEGATIVE_RESULTS",
        "case_count": len(neg),
        "passed_count": sum(1 for c in neg if c["passed"]),
        "all_rejected": all(c["passed"] for c in neg),
        "cases": neg,
        "claim_ceiling": CLAIM,
    }
    if not negative_doc["all_rejected"]:
        raise SystemExit("SBB negative cases failed")

    write_json(EVID / "sbb" / "SBB-DECISION-REGISTRY.v1.json", registry_doc)
    write_json(EVID / "sbb" / "consumer-receipts" / "SBB-RCPT-COMPILER-PACK03.json", p3)
    write_json(EVID / "sbb" / "consumer-receipts" / "SBB-RCPT-COMPILER-PACK04.json", p4)
    write_json(EVID / "sbb" / "consumer-receipts" / "SBB-RCPT-FDE-TRC.json", trc)
    write_json(EVID / "sbb" / "grants" / "GRANT-V1-TRC-TEST-ENV-ONLY.json", grant)
    write_json(EVID / "sbb" / "dual-consumption-readback.json", dual_readback)
    write_json(EVID / "sbb" / "trc-install-gate-check.json", install_gate_check)
    write_json(EVID / "sbb" / "negative-results.json", negative_doc)
    return {"record": record, "registry": registry_doc, "receipts": receipts,
            "grant": grant, "negative": negative_doc}


# ---------------------------------------------------------------------------
# REQ-AES-121 — governance / CR crosswalk / CEE / overhead evidence
# ---------------------------------------------------------------------------

def build_governance(req_ids: list[str], coverage: dict) -> dict:
    cr_path = governance_v1.resolve_cr_register_path(REPO_ROOT)
    crs = governance_v1.load_cr_register(cr_path)
    cr_errors = governance_v1.validate_cr_register(crs, known_req_ids=req_ids)
    if cr_errors:
        raise SystemExit(f"CR register validation failed: {cr_errors}")
    cr_ids = [cr["cr_id"] for cr in crs]

    ns_errors = governance_v1.validate_single_cr_namespace(
        [{"namespace": governance_v1.CR_NAMESPACE, "entries": crs}])
    if ns_errors:
        raise SystemExit(f"CR namespace validation failed: {ns_errors}")

    crosswalk = governance_v1.build_cr_crosswalk(crs, source=rel_posix(cr_path),
                                                 known_req_ids=req_ids)
    owner_inputs = governance_v1.build_owner_decision_inputs(
        crs, source=rel_posix(cr_path))
    abar_grant = governance_v1.build_abar_grant_inputs(
        crs, source=rel_posix(cr_path))

    # Synthetic valid Owner-decision probe (TEST_ENV_ONLY, not an Owner approval).
    first = crs[0]
    valid_decision = {
        "cr_id": first["cr_id"],
        "owner": "Main",
        "decision": "ADDRESSED_BY_V1_SCOPE",
        "rationale": (
            "synthetic TEST_ENV_ONLY probe of Owner-decision field validation; "
            "not a real Owner decision or closure claim"),
        "impact_analysis": {
            "affected_reqs": list(first["linked_req_ids"]),
            "affected_gates": list(first["closure_gates"]),
            "affected_workstreams": ["CORE", "BC", "FDE"],
            "summary": "synthetic impact probe for schema validation",
        },
        "abar_input": "ABAR-INPUT-PROBE-CR-V1-01",
        "grant_input": "GRANT-INPUT-PROBE-CR-V1-01",
    }
    valid_decision_errors = governance_v1.validate_owner_decision(
        valid_decision, cr_ids=cr_ids)
    if valid_decision_errors:
        raise SystemExit(f"owner decision probe failed: {valid_decision_errors}")

    valid_exception = {
        "cr_id": first["cr_id"],
        "scope": "TEST_ENV_ONLY bounded probe",
        "expires_at": "2026-12-30T00:00:00Z",
        "rollback": "remove probe record; no runtime change",
    }
    valid_exception_errors = governance_v1.validate_exceptions(
        [valid_exception], cr_ids=cr_ids, now=AS_OF)
    if valid_exception_errors:
        raise SystemExit(f"exception probe failed: {valid_exception_errors}")

    profile = json.loads(
        (AES_ROOT / "core" / "profiles" / "aes-joint.json").read_text(encoding="utf-8"))
    cee_check = governance_v1.build_cee_policy_check(profile)
    if cee_check["errors"]:
        raise SystemExit(f"CEE policy failed: {cee_check['errors']}")
    optional_check = governance_v1.build_nonblocking_optional_check(profile)
    if optional_check["errors"]:
        raise SystemExit(f"nonblocking optional failed: {optional_check['errors']}")

    # Governance weight from real input counts.
    ws_candidates = (
        AES_ROOT / "AMBP" / "WORKSTREAMS.tsv",
        R14 / "WORKSTREAMS.tsv",
    )
    ws_path = next(p for p in ws_candidates if p.is_file())
    with ws_path.open(encoding="utf-8", newline="") as handle:
        ws_rows = list(csv.DictReader(handle, delimiter="\t"))
    named_workstreams = sum(1 for r in ws_rows if r.get("family") != "GATE")
    gates = sum(1 for r in ws_rows if r.get("family") == "GATE")
    weight = governance_v1.compute_governance_overhead(
        requirement_count=len(req_ids),
        cr_count=len(crs),
        named_workstreams=named_workstreams,
        tool_count=coverage["tool_count"],
        gate_count=gates,
        new_runtime_active_tools=0,
        new_scheduler=0,
        new_planner=0,
        new_daemon=0,
        shared_reviewer_capability=1,
        alias_disposition_conflicts=coverage["alias_collisions"],
        tools_missing_adr=coverage["tools_missing_adr"],
    )
    weight["inputs"] = {
        "sources_json": rel_posix(tools_v1.resolve_sources_path(REPO_ROOT)),
        "cr_register": rel_posix(cr_path),
        "workstreams_tsv": rel_posix(ws_path),
        "aes_joint_profile": "AES/core/profiles/aes-joint.json",
    }

    claims = {
        "schema_version": 1,
        "kind": "AES_V1_GOVERNANCE_CLAIMS",
        "claims": {
            "single_sbb_registry": True,
            "single_plan_registry": True,
            "single_requirements_ssot": True,
            "single_cr_namespace": "CR-V1",
            "ruleset_modified": False,
            "required_check_identity_changed": False,
            "new_runtime": False,
            "new_scheduler": False,
            "new_planner": False,
            "new_daemon": False,
            "new_resident_role": False,
            "second_ssot": False,
            "second_sbb_registry": False,
            "second_plan_registry": False,
            "second_requirement_ssot": False,
            "second_scheduler": False,
            "second_ruleset": False,
        },
        "ruleset": {
            "modified": False,
            "required_check_identity_changed": False,
            "before_sha256": None,
            "after_sha256": None,
            "remote_readback": "NOT_RUN_IN_THIS_SCOPE",
        },
        "claim_ceiling": CLAIM,
        "note": "rulesets are not modified; no remote ruleset readback is claimed in this bounded scope",
    }
    claims_errors = governance_v1.validate_governance_claims(claims)
    if claims_errors:
        raise SystemExit(f"governance claims failed: {claims_errors}")

    # Negative cases.
    neg: list[dict] = []
    neg.append(case_row(
        "duplicate_cr_namespace", "two sources both namespace CR-V1",
        "CR_NAMESPACE_DUPLICATE:CR-V1",
        governance_v1.validate_single_cr_namespace([
            {"namespace": "CR-V1", "entries": crs},
            {"namespace": "CR-V1", "entries": copy.deepcopy(crs)},
        ])))
    foreign_entry = copy.deepcopy(crs[0])
    foreign_entry["cr_id"] = "CR-V2-01"
    neg.append(case_row(
        "foreign_cr_namespace", "second namespace CR-V2 duplicating obligation",
        "CR_NAMESPACE_FOREIGN:CR-V2",
        governance_v1.validate_single_cr_namespace([
            {"namespace": "CR-V1", "entries": crs},
            {"namespace": "CR-V2", "entries": [foreign_entry]},
        ])))
    dup_crs = copy.deepcopy(crs) + [copy.deepcopy(crs[0])]
    neg.append(case_row(
        "duplicate_cr_id", "append duplicate CR-V1-01 row",
        "CR_ID_DUPLICATE:CR-V1-01",
        governance_v1.validate_cr_register(dup_crs, known_req_ids=req_ids,
                                           strict_count=False)))

    d_no_impact = copy.deepcopy(valid_decision)
    d_no_impact.pop("impact_analysis")
    neg.append(case_row(
        "owner_decision_missing_impact", "drop impact_analysis",
        "OWNER_IMPACT_MISSING",
        governance_v1.validate_owner_decision(d_no_impact, cr_ids=cr_ids)))
    d_no_owner = copy.deepcopy(valid_decision)
    d_no_owner.pop("owner")
    neg.append(case_row(
        "owner_decision_missing_owner", "drop owner",
        "OWNER_DECISION_FIELD_MISSING:owner",
        governance_v1.validate_owner_decision(d_no_owner, cr_ids=cr_ids)))
    d_bad = copy.deepcopy(valid_decision)
    d_bad["decision"] = "FORCE_CLOSE"
    neg.append(case_row(
        "owner_decision_invalid_value", "decision -> FORCE_CLOSE",
        "OWNER_DECISION_INVALID",
        governance_v1.validate_owner_decision(d_bad, cr_ids=cr_ids)))

    neg.append(case_row(
        "cee_mode_changed", "cee_claim -> RELATIVE_ADVANTAGE",
        "CEE_MODE_INVALID",
        governance_v1.validate_cee_policy(
            {"cee_claim": "RELATIVE_ADVANTAGE", "mode": "RELATIVE_ADVANTAGE"})))
    neg.append(case_row(
        "cee_superiority_gate", "superiority_gate=true",
        "CEE_SUPERIORITY_GATE_FORBIDDEN:superiority_gate",
        governance_v1.validate_cee_policy(
            {"cee_claim": "DESCRIPTIVE_ONLY", "superiority_gate": True})))
    neg.append(case_row(
        "cee_missing_telemetry_zero", "budget.missing_telemetry_value=0",
        "CEE_MISSING_TELEMETRY_MUST_BE_NULL",
        governance_v1.validate_cee_policy(
            {"cee_claim": "DESCRIPTIVE_ONLY",
             "budget": {"missing_telemetry_value": 0}})))

    profile_bad_optional = copy.deepcopy(profile)
    profile_bad_optional["optional_items"] = {
        "EXTERNAL_INDEPENDENT_EVALUATION": {"blocking": True}}
    neg.append(case_row(
        "optional_item_marked_blocking",
        "EXTERNAL_INDEPENDENT_EVALUATION.blocking=true",
        "OPTIONAL_ITEM_BLOCKING:EXTERNAL_INDEPENDENT_EVALUATION",
        governance_v1.validate_nonblocking_optional(profile_bad_optional)))

    for name, claim, expected in (
        ("second_ssot_claim", {"second_ssot": True}, "SECOND_SSOT_CLAIM"),
        ("second_sbb_registry_claim", {"claims": {"second_sbb_registry": True}},
         "SECOND_SBB_REGISTRY_CLAIM"),
        ("second_plan_registry_claim", {"second_plan_registry": True},
         "SECOND_PLAN_REGISTRY_CLAIM"),
        ("second_requirements_ssot_claim", {"second_requirement_ssot": True},
         "SECOND_REQUIREMENTS_SSOT_CLAIM"),
        ("new_scheduler_claim", {"new_scheduler": True}, "SECOND_SCHEDULER_CLAIM"),
        ("new_daemon_claim", {"new_daemon": True}, "NEW_DAEMON_CLAIM"),
        ("new_resident_role_claim", {"new_resident_role": True},
         "NEW_RESIDENT_ROLE_CLAIM"),
        ("ruleset_modified_claim", {"ruleset_modified": True},
         "RULESET_MODIFICATION_CLAIM"),
        ("ruleset_digest_changed",
         {"ruleset": {"before_sha256": "a" * 64, "after_sha256": "b" * 64}},
         "RULESET_MODIFICATION_CLAIM"),
        ("required_check_identity_changed",
         {"required_check_identity_changed": True},
         "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM"),
        ("required_check_renamed",
         {"ruleset": {"required_checks_before": ["validate"],
                      "required_checks_after": ["validate-v2"]}},
         "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM"),
    ):
        neg.append(case_row(
            name, f"claim {claim}", expected,
            governance_v1.validate_governance_claims(claim)))

    neg.append(case_row(
        "exception_missing_cr", "exception without cr_id",
        "EXCEPTION_FIELD_MISSING",
        governance_v1.validate_exception(
            {"scope": "local", "expires_at": "2026-12-30T00:00:00Z",
             "rollback": "revert"}, cr_ids=cr_ids, now=AS_OF)))
    neg.append(case_row(
        "exception_unknown_cr", "exception CR-V1-99 not in register",
        "EXCEPTION_CR_UNKNOWN:CR-V1-99",
        governance_v1.validate_exception(
            {"cr_id": "CR-V1-99", "scope": "local",
             "expires_at": "2026-12-30T00:00:00Z", "rollback": "revert"},
            cr_ids=cr_ids, now=AS_OF)))
    neg.append(case_row(
        "exception_missing_expiry", "exception without expires_at",
        "EXCEPTION_EXPIRY_INVALID:CR-V1-01",
        governance_v1.validate_exception(
            {"cr_id": "CR-V1-01", "scope": "local", "rollback": "revert"},
            cr_ids=cr_ids, now=AS_OF)))
    neg.append(case_row(
        "exception_missing_rollback", "exception without rollback",
        "EXCEPTION_FIELD_MISSING:CR-V1-01:rollback",
        governance_v1.validate_exception(
            {"cr_id": "CR-V1-01", "scope": "local",
             "expires_at": "2026-12-30T00:00:00Z"},
            cr_ids=cr_ids, now=AS_OF)))
    neg.append(case_row(
        "exception_expired", "exception expires_at 2026-12-20 at as_of 2026-12-23",
        "EXCEPTION_EXPIRED:CR-V1-01",
        governance_v1.validate_exception(
            {"cr_id": "CR-V1-01", "scope": "local",
             "expires_at": "2026-12-20T00:00:00Z", "rollback": "revert"},
            cr_ids=cr_ids, now=AS_OF)))

    bloated = governance_v1.compute_governance_overhead(
        requirement_count=len(req_ids), cr_count=len(crs),
        named_workstreams=named_workstreams, new_daemon=1, new_scheduler=1)
    neg.append(case_row(
        "governance_bloat_flags", "new_daemon=1 and new_scheduler=1",
        "NEW_DAEMON",
        sorted(bloated.get("governance_bloat_flags", []))))

    negative_doc = {
        "schema_version": 1,
        "kind": "AES_V1_GOVERNANCE_NEGATIVE_RESULTS",
        "case_count": len(neg),
        "passed_count": sum(1 for c in neg if c["passed"]),
        "all_rejected": all(c["passed"] for c in neg),
        "cases": neg,
        "claim_ceiling": CLAIM,
    }
    if not negative_doc["all_rejected"]:
        failing = [c["case"] for c in neg if not c["passed"]]
        raise SystemExit(f"governance negative cases failed: {failing}")

    write_json(EVID / "governance" / "cr-crosswalk.v1.json", crosswalk)
    write_json(EVID / "governance" / "owner-decision-inputs.json", owner_inputs)
    write_json(EVID / "governance" / "abar-grant-inputs.json", abar_grant)
    write_json(EVID / "governance" / "cee-policy-check.json", cee_check)
    write_json(EVID / "governance" / "nonblocking-optional-check.json", optional_check)
    write_json(EVID / "governance" / "governance-weight.json", weight)
    write_json(EVID / "governance" / "governance-claims.json", claims)
    write_json(EVID / "governance" / "negative-results.json", negative_doc)
    return {"crs": crs, "crosswalk": crosswalk, "weight": weight,
            "negative": negative_doc, "cee": cee_check, "optional": optional_check}


def main() -> int:
    registry_path = tools_v1.resolve_registry_path(REPO_ROOT)
    registry = tools_v1.load_registry(registry_path)
    sources = tools_v1.load_json(tools_v1.resolve_sources_path(REPO_ROOT))
    req_ids = [str(r["id"]) for r in sources.get("requirements", [])
               if isinstance(r, dict) and r.get("id")]

    tools_out = build_tools(registry, req_ids)
    sbb_out = build_sbb(registry_path)
    gov_out = build_governance(req_ids, tools_out["coverage"])

    summary = {
        "schema_version": 1,
        "kind": "AES_V1_TOOL_SBB_GOVERNANCE_BUILD_SUMMARY",
        "built": [
            "evidence/v1/tools/tool-coverage-receipt.json",
            "evidence/v1/tools/anti-degradation-negatives.json",
            "evidence/v1/tools/registry-validation.json",
            "evidence/v1/sbb/SBB-DECISION-REGISTRY.v1.json",
            "evidence/v1/sbb/consumer-receipts/SBB-RCPT-COMPILER-PACK03.json",
            "evidence/v1/sbb/consumer-receipts/SBB-RCPT-COMPILER-PACK04.json",
            "evidence/v1/sbb/consumer-receipts/SBB-RCPT-FDE-TRC.json",
            "evidence/v1/sbb/grants/GRANT-V1-TRC-TEST-ENV-ONLY.json",
            "evidence/v1/sbb/dual-consumption-readback.json",
            "evidence/v1/sbb/trc-install-gate-check.json",
            "evidence/v1/sbb/negative-results.json",
            "evidence/v1/governance/cr-crosswalk.v1.json",
            "evidence/v1/governance/owner-decision-inputs.json",
            "evidence/v1/governance/abar-grant-inputs.json",
            "evidence/v1/governance/cee-policy-check.json",
            "evidence/v1/governance/nonblocking-optional-check.json",
            "evidence/v1/governance/governance-weight.json",
            "evidence/v1/governance/governance-claims.json",
            "evidence/v1/governance/negative-results.json",
        ],
        "tool_count": tools_out["coverage"]["tool_count"],
        "mandatory_qualified_consumed": tools_out["coverage"]["mandatory_qualified_consumed"],
        "sbb_decision_id": sbb_out["record"]["decision_id"],
        "sbb_output_digest": sbb_out["record"]["output_digest"],
        "cr_count": len(gov_out["crs"]),
        "overhead_ratio": gov_out["weight"]["metrics"]["overhead_ratio"],
        "claim_ceiling": CLAIM,
    }
    write_json(EVID / "tools" / "build-summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
