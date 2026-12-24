"""Consolidate lane artifacts into one machine-readable remediation plan."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\research\aes-inner-chain-remediation-plan-2026-12-24")
LANES = BASE / "lanes"
HANDOFF = BASE / "handoff"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_tsv(path: Path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main() -> int:
    gaps = read_json(LANES / "baseline-review/gap-register.json")
    reqs = read_json(LANES / "ambp-spec/additive-requirements.json")
    tasks = read_tsv(LANES / "ambp-spec/dag-additive.tsv")
    acs = read_tsv(LANES / "ambp-spec/acceptance-additive.tsv")
    trace = read_tsv(LANES / "ambp-spec/traceability-additive.tsv")
    oracle = read_json(LANES / "validation-harness/oracle-remediation.json")
    cus = read_json(LANES / "implementation-blueprint/change-units.json")
    cu_req_map = {
        "CU-01": ["REQ-AES-131", "REQ-AES-140", "REQ-AES-143"],
        "CU-02": ["REQ-AES-131", "REQ-AES-140", "REQ-AES-145"],
        "CU-03": ["REQ-AES-131", "REQ-AES-140", "REQ-AES-142", "REQ-AES-145"],
        "CU-04": ["REQ-AES-132", "REQ-AES-139"],
        "CU-05": ["REQ-AES-133"],
        "CU-06": ["REQ-AES-133", "REQ-AES-140"],
        "CU-07": ["REQ-AES-134"],
        "CU-08": ["REQ-AES-134", "REQ-AES-143"],
        "CU-09": ["REQ-AES-138", "REQ-AES-145"],
        "CU-10": ["REQ-AES-138", "REQ-AES-139"],
        "CU-11": ["REQ-AES-135", "REQ-AES-144"],
        "CU-12": ["REQ-AES-136", "REQ-AES-137"],
        "CU-13": ["REQ-AES-139", "REQ-AES-142", "REQ-AES-143"],
        "CU-14": ["REQ-AES-144"],
        "CU-15": ["REQ-AES-141"],
        "CU-16": ["REQ-AES-139", "REQ-AES-145"],
    }
    for cu in cus["change_units"]:
        cu["related_reqs"] = cu_req_map.get(cu["id"], [])

    trace_map = {row["requirement"]: row for row in trace}
    task_map = {row["task_id"]: row for row in tasks}
    plan = {
        "schema_version": 1,
        "kind": "AES_INNER_CHAIN_EXECUTABLE_REMEDIATION_PLAN",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "status": "READY_FOR_NEW_SESSION_SUBJECT_TO_OWNER_AUTH_AND_CLEAN_PREFLIGHT",
        "predecessor_reports": [
            "research/aes-ckrs-loop-rca-2026-12-24/deliverable/AES_CKRS_LOOP_RCA.md",
            "research/aes-inner-chain-deep-rca-2026-12-24/deliverable/AES_INNER_CHAIN_DEEP_RCA.md",
        ],
        "pinned_baseline": gaps["pinned_construction_baseline"],
        "live_observation": gaps["live_observation"],
        "counts": {
            "gaps": len(gaps["gaps"]),
            "requirements": len(reqs["requirements"]),
            "tasks": len(tasks),
            "acceptance_cases": len(acs),
            "oracle_cases": len(oracle["cases"]),
            "change_units": len(cus["change_units"]),
            "total_ambp_requirements": reqs["total_counts"]["requirements"],
            "total_ambp_dag": reqs["total_counts"]["dag"],
            "total_ambp_acceptance": reqs["total_counts"]["acceptance_cases"],
        },
        "gaps": gaps["gaps"],
        "requirements": reqs["requirements"],
        "requirements_with_links": [
            {
                **r,
                "tasks": trace_map.get(r["id"], {}).get("tasks", ""),
                "acceptance_cases": trace_map.get(r["id"], {}).get("acceptance_cases", ""),
                "source_refs": trace_map.get(r["id"], {}).get("source_refs", ""),
            }
            for r in reqs["requirements"]
        ],
        "tasks": tasks,
        "acceptance_cases": acs,
        "oracle": {
            "required_case_ids": oracle["required_case_ids"],
            "cases": oracle["cases"],
            "negative_mutants": oracle.get("negative_mutants", []),
        },
        "change_units": cus["change_units"],
        "execution_phases": [
            {"phase": 0, "name": "OWNER_AUTH_AND_CLEAN_BASELINE_PIN", "tasks": ["T209"], "exit": "Owner auth recorded; clean worktree at an explicitly pinned baseline; preflight exit 0"},
            {"phase": 1, "name": "CHILD_OWNER_RUNTIME_AND_PACKAGE", "tasks": ["T210", "T211", "T212", "T213", "T214"], "exit": "PA runtime packaged, CKRS/PA CLI consume v1, deterministic child packages/receipts"},
            {"phase": 2, "name": "AES_RESOLVER_BINDING_AND_GOVERNANCE", "tasks": ["T216", "T217", "T218", "219", "T220"], "exit": "pinned resolver/binding, exclusive scopes, CR/mirror/shared ownership fixed"},
            {"phase": 3, "name": "GATES_AND_INSTALLED_E2E", "tasks": ["T215", "T221", "T222", "T223", "T224"], "exit": "installed-only E2E + anti-regression + release gate + docs/remote readback"},
            {"phase": 4, "name": "FINAL_ACCEPTANCE_AND_RELEASE", "tasks": ["T225"], "exit": "fresh review ACCEPT, exact-set receipts, rollback/LKG, final release grant only"},
        ],
        "stop_conditions": [
            "dirty worktree or HEAD not pinned",
            "required Owner authorization missing/unpinned",
            "oracle/exact-set hash mismatch",
            "any required R-01..R-25 fail or skipped",
            "release grant missing for child remote push",
            "3 rounds / 2 strategies same root cause exhausted",
        ],
    }
    # Correct T219 typo in phase 2 if present (tasks ids are strings; ensure T219).
    plan["execution_phases"][2]["tasks"] = ["T216", "T217", "T218", "T219", "T220"]
    out = HANDOFF / "remediation-plan.json"
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "counts": plan["counts"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
