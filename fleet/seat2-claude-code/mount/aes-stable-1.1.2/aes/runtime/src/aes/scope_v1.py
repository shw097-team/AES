"""Full-scope no-shrink invariants for AMBP r14 / v1.0.0 (REQ-AES-124)."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from .control_ledger import canonical_digest

EXPECTED_COUNTS = {
    "requirements": 130,
    "dag": 208,
    "acceptance": 228,
    "workstream_rows": 89,
    "named_workstreams": 78,
    "gates": 11,
    "tools": 229,
    "adr": 30,
    "cr": 20,
}
FAMILIES = {
    "R0": 18, "E": 12, "K": 12, "BC": 12, "FDE": 12, "CORE": 12,
}
CLAIM_CEILING = "TEST_ENV_ONLY"


def validate_scope_counts(ambp_dir: str | Path) -> dict:
    root = Path(ambp_dir).resolve()
    errors = []
    src = json.loads((root / "sources.json").read_text(encoding="utf-8-sig"))
    with (root / "acceptance/cases.tsv").open(encoding="utf-8") as fh:
        cases = list(csv.DictReader(fh, delimiter="\t"))
    with (root / "WORKSTREAMS.tsv").open(encoding="utf-8") as fh:
        ws_rows = list(csv.DictReader(fh, delimiter="\t"))
    tools_doc = json.loads((root / "TOOLCHAIN-REGISTRY.json").read_text(encoding="utf-8-sig"))
    tools = tools_doc.get("tools") if isinstance(tools_doc, dict) else []
    crs = []
    cr_path = root / "governance/CR-REGISTER.tsv"
    if cr_path.is_file():
        with cr_path.open(encoding="utf-8") as fh:
            crs = list(csv.DictReader(fh, delimiter="\t"))
    adr_ids = {
        x.get("id") for x in (tools_doc.get("anti_degradation_rules") or [])
        if isinstance(x, dict) and x.get("id")
    }
    counts = {
        "requirements": len(src.get("requirements", [])),
        "dag": len(src.get("dag", [])),
        "acceptance": len(cases),
        "workstream_rows": len(ws_rows),
        "named_workstreams": sum(1 for x in ws_rows
                                 if x.get("kind") in ("engineering", "research", "blueprint", "fde", "core")
                                 or x.get("family") in FAMILIES),
        "gates": sum(1 for x in ws_rows if str(x.get("family", "")).upper() == "GATE"
                     or str(x.get("kind", "")).lower() == "gate"),
        "tools": len(tools),
        "cr": len(crs),
        "adr": len(adr_ids),
    }
    for key, want in EXPECTED_COUNTS.items():
        if key in counts and counts[key] != want:
            errors.append(f"COUNT_MISMATCH:{key}:{counts[key]}!={want}")
    # family coverage from workstream ids
    ws_ids = [x.get("workstream_id") or x.get("id") or "" for x in ws_rows]
    for fam, want in FAMILIES.items():
        got = sum(1 for wid in ws_ids if wid.startswith(fam))
        if got != want:
            errors.append(f"FAMILY_COUNT_MISMATCH:{fam}:{got}!={want}")
    if len({r.get("id") for r in src.get("requirements", [])}) != len(src.get("requirements", [])):
        errors.append("DUPLICATE_REQUIREMENT_IDS")
    if len({d.get("task_id") for d in src.get("dag", [])}) != len(src.get("dag", [])):
        errors.append("DUPLICATE_DAG_IDS")
    return {
        "schema_version": 1,
        "kind": "AES_V1_SCOPE_NO_SHRINK_RECEIPT",
        "ok": not errors,
        "counts": counts,
        "expected_counts": EXPECTED_COUNTS,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
    }


def verify_lineage(r12_sources: dict, r14_sources: dict, *,
                   r12_dag_count: int = 119, r12_ac_count: int = 177) -> dict:
    """Verify r12 106 REQ / 119 DAG / 177 AC remain textually preserved."""
    errors = []
    old_reqs = {r["id"]: r.get("text") for r in r12_sources.get("requirements", [])}
    new_reqs = {r["id"]: r.get("text") for r in r14_sources.get("requirements", [])}
    if len(old_reqs) != 106 or len(r12_sources.get("dag", [])) != r12_dag_count \
            or len(r12_sources.get("acceptance_cases", [])) != r12_ac_count:
        errors.append("R12_BASE_COUNTS_INVALID")
    for rid, text in old_reqs.items():
        if new_reqs.get(rid) != text:
            errors.append(f"R12_REQUIREMENT_TEXT_CHANGED:{rid}")
    if len(r14_sources.get("requirements", [])) != 130:
        errors.append("R14_REQUIREMENT_COUNT_INVALID")
    new_ids = set(new_reqs) - set(old_reqs)
    if len(new_ids) != 24 or not all(
        rid.startswith("REQ-AES-") and 107 <= int(rid.split("-")[-1]) <= 130 for rid in new_ids
    ):
        errors.append("R14_ADDITIVE_IDS_INVALID")
    return {
        "schema_version": 1,
        "kind": "AES_V1_LINEAGE_PRESERVATION",
        "ok": not errors,
        "r12_requirement_count": len(old_reqs),
        "r12_dag_count": len(r12_sources.get("dag", [])),
        "r12_acceptance_count": len(r12_sources.get("acceptance_cases", [])),
        "r14_requirement_count": len(new_reqs),
        "r14_new_ids": sorted(new_ids),
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
    }


def reject_slice_substitute(claim: str) -> dict:
    low = str(claim or "").lower()
    bad = [w for w in ("mvp", "sample only", "p0-only", "later patch", "optional substitute", "slice only") if w in low]
    return {"ok": not bad, "code": "NO_SHRINK_VIOLATION" if bad else "FULL_SCOPE_CLAIM",
            "hits": bad, "claim_ceiling": CLAIM_CEILING}


def validate_thin_control_plane(profile: dict, lock: dict) -> dict:
    """Reject a fourth plugin/runtime, second planner/writer/scheduler."""
    errors = []
    if not isinstance(profile, dict) or not isinstance(lock, dict):
        return {"ok": False, "errors": ["PROFILE_OR_LOCK_INVALID"]}
    bindings = profile.get("plugin_bindings") or {}
    if set(bindings) != {"pa-ases-blueprint-compiler", "pa-ases-fde-stack", "ckrs"}:
        errors.append("PLUGIN_SET_NOT_THREE")
    if profile.get("canonical_writer") != "main" or lock.get("canonical_writer") != "Main":
        errors.append("SECOND_CANONICAL_WRITER")
    if lock.get("new_schedulers") not in (0, None) or lock.get("new_runtimes") not in (0, None):
        errors.append("FOURTH_RUNTIME_OR_SCHEDULER")
    if lock.get("owner_count") != 1:
        errors.append("OWNER_COUNT_NOT_ONE")
    if profile.get("lanes", {}).get("shared_max_active_children") != 3:
        errors.append("ACTIVE_CHILDREN_CAP")
    return {
        "schema_version": 1,
        "kind": "AES_V1_THIN_CONTROL_PLANE_RECEIPT",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
    }
