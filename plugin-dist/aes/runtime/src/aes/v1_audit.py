"""Thirteen required v1 audits and fail-closed final gate (REQ-AES-130)."""
from __future__ import annotations

import csv
import hashlib
import json
import posixpath
import re
import shutil
import tempfile
from pathlib import Path

from . import (binding_v1, compiler_v1, full_scope, governance_v1, host_v1,
               oirp_v1, scope_v1, security_v1, stages_v1, tools_v1, trust_anchors)
from .control_ledger import canonical_digest
from .source_relocation import resolve_source_path

CLAIM_CEILING = "TEST_ENV_ONLY"
REQUIRED_AUDITS = (
    "destructive-gap-tests",
    "source-reverse",
    "integration-regression",
    "drift",
    "requirements-coverage",
    "tool-coverage-anti-degradation",
    "feasibility",
    "single-owner",
    "native-e2e-autonomy",
    "unattended-resume",
    "internal-conflict",
    "blocker-linkage",
    "governance-weight",
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def audit_subject_binding(root: Path) -> dict:
    """Current candidate/plan/oracle identity all audit receipts must bind."""
    subj, _ = full_scope._subject_from_root(root)
    plan_p = root / "AMBP/sources.json"
    plan = hashlib.sha256(plan_p.read_bytes()).hexdigest() if plan_p.is_file() else ""
    oracle_p = root / "AMBP/full_scope/oracle-lock.json"
    if oracle_p.is_file():
        try:
            oracle_d = full_scope.oracle_digest(
                json.loads(oracle_p.read_text(encoding="utf-8-sig")))
        except Exception:  # noqa: BLE001
            oracle_d = ""
    else:
        oracle_d = ""
    return {"subject_digest": subj, "plan_digest": plan, "oracle_digest": oracle_d}


def _receipt(check: str, errors: list[str], metrics: dict | None = None,
             binding: dict | None = None) -> dict:
    out = {
        "schema_version": 1,
        "kind": "AES_V1_AUDIT_RECEIPT",
        "check": check,
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "blocking_findings": sorted(set(errors)),
        "severity": "BLOCKING" if errors else "NONE",
        "metrics": metrics or {},
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    if binding is not None:
        out["binding"] = dict(binding)
    out["receipt_digest"] = canonical_digest(out)
    return out


def audit_destructive_gap(root: Path) -> dict:
    errors = []
    facts = {}
    with tempfile.TemporaryDirectory(prefix="aes-v1-negative-") as td:
        td = Path(td)
        # 1 bundle extra member
        d = td / "bundle"; shutil.copytree(root / "AMBP/bundle", d)
        (d / "extra.txt").write_text("x", encoding="utf-8")
        try:
            compiler_v1.validate_bundle_v1(d)
            errors.append("NEG_EXTRA_MEMBER_NOT_REJECTED")
        except compiler_v1.CompilerV1Error:
            facts["extra_member"] = "REJECTED"
        # 2 member tamper
        d2 = td / "bundle2"; shutil.copytree(root / "AMBP/bundle", d2)
        (d2 / "packs/01-intent-outcomes.md").write_text("tampered", encoding="utf-8")
        try:
            compiler_v1.validate_bundle_v1(d2)
            errors.append("NEG_TAMPER_NOT_REJECTED")
        except compiler_v1.CompilerV1Error:
            facts["member_tamper"] = "REJECTED"
        # 3 A1 trailing prose
        if trust_anchors.pytest_summary_allowed(
                "1 passed in 0.1s\ntrailing", ["1 passed"]):
            errors.append("NEG_A1_TRAILING_NOT_REJECTED")
        else:
            facts["a1_trailing"] = "REJECTED"
        # 4 self-review
        raw = td / "raw.md"; raw.write_text("review", encoding="utf-8")
        try:
            stages_v1.issue_review_receipt(
                "RRR", reviewer_context_id="same", maker_context_id="same",
                subject_digest="a" * 64, plan_digest="b" * 64, oracle_digest="c" * 64,
                revision="r14", axes=[{"axis": "full", "status": "PASS"}],
                raw_ref=str(raw),
            )
            errors.append("NEG_SELF_REVIEW_NOT_REJECTED")
        except Exception:  # noqa: BLE001
            facts["self_review"] = "REJECTED"
        # 5 slice substitute
        if scope_v1.reject_slice_substitute("MVP only")["ok"]:
            errors.append("NEG_MVP_NOT_REJECTED")
        else:
            facts["mvp_substitute"] = "REJECTED"
        # 6 secret token
        fake = "ghp_" + "B" * 30
        if security_v1.scan_text(fake):
            facts["secret_token"] = "REJECTED"
        else:
            errors.append("NEG_SECRET_NOT_DETECTED")
    facts["negative_cases_rejected"] = len(facts)
    return _receipt("destructive-gap-tests", errors, facts)


def audit_source_reverse(root: Path) -> dict:
    errors = []
    src = _read(root / "AMBP/sources.json")
    cases = {c["id"] for c in src["acceptance_cases"]}
    req_ids = {r["id"] for r in src["requirements"]}
    traces = src["requirement_traceability"]
    trace_by_req = {r["requirement"]: r for r in traces}
    if len(traces) != 130 or set(trace_by_req) != req_ids:
        errors.append("TRACE_REQUIREMENT_COVERAGE_MISMATCH")
    task_union = set()
    missing_cases = []
    unresolved_refs = []
    attachments = {
        str(row.get("name")): row
        for row in (src.get("attachments") or [])
        if isinstance(row, dict) and row.get("name")
    }
    for row in traces:
        for tid in str(row.get("tasks") or "").split(","):
            if tid.strip():
                task_union.add(tid.strip())
        for cid in str(row.get("acceptance_cases") or "").split(","):
            if cid.strip() and cid.strip() not in cases:
                missing_cases.append(cid.strip())
        for ref in str(row.get("source_refs") or "").split(";"):
            p = ref.strip().split("#")[0]
            if not p or not p.startswith(("AMBP/", "source/", "research/", "AES/")):
                continue
            if (root / p).exists() or (root.parent / p).exists():
                continue
            resolved = resolve_source_path(root.parent, p)
            if resolved is None:
                unresolved_refs.append(p)
                continue
            pin = attachments.get(p)
            if pin is not None and (
                    resolved.stat().st_size != pin.get("bytes")
                    or hashlib.sha256(resolved.read_bytes()).hexdigest() != pin.get("sha256")):
                errors.append(f"RELOCATED_SOURCE_HASH_MISMATCH:{p}")
    if task_union != {d["task_id"] for d in src["dag"]}:
        errors.append("TRACE_TASK_COVERAGE_MISMATCH")
    if missing_cases:
        errors.append("TRACE_CASES_MISSING:" + ",".join(sorted(set(missing_cases))[:5]))
    if unresolved_refs:
        errors.append("TRACE_SOURCE_REFS_UNRESOLVED:" + ",".join(sorted(set(unresolved_refs))[:5]))
    return _receipt("source-reverse", errors, {
        "trace_rows": len(traces), "requirements": len(req_ids),
        "tasks_covered": len(task_union), "cases": len(cases),
        "unresolved_file_refs": len(set(unresolved_refs)),
    })


def audit_integration_regression(root: Path) -> dict:
    errors = []
    r12 = _read(root / "AMBP/r12/history/sources.json")
    r14 = _read(root / "AMBP/sources.json")
    lineage = scope_v1.verify_lineage(r12, r14)
    if not lineage["ok"]:
        errors.extend(lineage["errors"])
    bundle = compiler_v1.validate_bundle_v1(root / "AMBP/bundle")
    if bundle["bundle_digest"] != "4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b":
        errors.append("BUNDLE_DIGEST_CHANGED")
    hist_zip = root / "release/aes-0.11.0-plugin.zip"
    if not hist_zip.is_file() or _sha(hist_zip) != "abf8318a1c7c5e1aac5017834f83d22b78d2ae82b86abbdacc3af292edd856ee":
        errors.append("HISTORICAL_RELEASE_BYTES_CHANGED")
    return _receipt("integration-regression", errors, {
        "r12_requirements": lineage["r12_requirement_count"],
        "r14_requirements": lineage["r14_requirement_count"],
        "r12_dag": lineage["r12_dag_count"], "r12_ac": lineage["r12_acceptance_count"],
        "bundle_digest": bundle["bundle_digest"],
    })


def audit_drift(root: Path) -> dict:
    errors = []
    bind = binding_v1.check_live_bindings(root, root.parent, require_release_zip=True)
    errors.extend(bind["errors"])
    return _receipt("drift", errors, {
        "version": bind["matrix"]["aes"]["version"],
        "ambp_revision": bind["matrix"]["aes"]["ambp_revision"],
        "matrix_digest": bind["matrix"]["matrix_digest"],
        "release_zip_sha256": bind["matrix"]["aes"]["release_zip_sha256"],
    })


def audit_requirements_coverage(root: Path) -> dict:
    errors = []
    src = _read(root / "AMBP/sources.json")
    reqs = {r["id"] for r in src["requirements"]}
    with (root / "AMBP/acceptance/cases.tsv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    case_reqs = set()
    for row in rows:
        case_reqs.update(
            x.strip() for x in str(row.get("requirement") or "").split(",") if x.strip()
        )
    missing = sorted(reqs - case_reqs)
    extra = sorted(case_reqs - reqs)
    if missing:
        errors.append("REQUIREMENT_WITHOUT_ACCEPTANCE:" + ",".join(missing[:5]))
    if extra:
        errors.append("ACCEPTANCE_UNKNOWN_REQUIREMENT:" + ",".join(x or "None" for x in extra[:5]))
    bad_status = [r.get("case_id") for r in rows
                  if r.get("status") not in ("PASS_TESTED", "DOC_CONTRACT_TESTED", "TESTED")]
    if bad_status:
        errors.append("ACCEPTANCE_NOT_PASS:" + ",".join(bad_status[:5]))
    evidence_rows = []
    we_path = root / "AMBP/WORKSTREAMS-EVIDENCE.tsv"
    if not we_path.is_file():
        errors.append("WORKSTREAM_EVIDENCE_MISSING")
    else:
        with we_path.open(encoding="utf-8") as fh:
            evidence_rows = list(csv.DictReader(fh, delimiter="\t"))
        with (root / "AMBP/WORKSTREAMS.tsv").open(encoding="utf-8") as fh:
            want_ids = {r["id"] for r in csv.DictReader(fh, delimiter="\t")}
        got_ids = {r.get("workstream_id") for r in evidence_rows}
        if got_ids != want_ids:
            errors.append("WORKSTREAM_EVIDENCE_COVERAGE_MISMATCH")
        for row in evidence_rows:
            wid = row.get("workstream_id") or "?"
            if row.get("status") != "IMPLEMENTED_LOCAL_TESTED":
                errors.append(f"WORKSTREAM_NOT_IMPLEMENTED:{wid}")
            for node in (row.get("test_node") or "").split(";"):
                path = node.split("::", 1)[0].strip()
                if path and not (root / path).is_file():
                    errors.append(f"WORKSTREAM_TEST_MISSING:{wid}:{path}")
            for ref in (row.get("evidence_ref") or "").split(";"):
                ref = ref.strip()
                if ref and not ((root / ref).exists() or (root.parent / ref).exists()):
                    errors.append(f"WORKSTREAM_EVIDENCE_REF_MISSING:{wid}:{ref}")
    return _receipt("requirements-coverage", errors, {
        "requirements": len(reqs), "acceptance_rows": len(rows),
        "requirements_without_acceptance": len(missing),
        "acceptance_not_pass": len(bad_status),
        "workstream_evidence_rows": len(evidence_rows),
        "workstreams_covered": len({r.get("workstream_id") for r in evidence_rows}),
    })


def audit_tool_coverage(root: Path) -> dict:
    errors = []
    reg = tools_v1.load_registry(root / "AMBP/TOOLCHAIN-REGISTRY.json")
    verrs = tools_v1.validate_registry(reg)
    errors.extend(verrs[:20])
    tc_path = root / "core/toolchains/r14-toolchain.json"
    tc_ok = tc_path.is_file()
    tc_tools = 0
    live_tc = None
    if tc_ok:
        live_tc = _read(tc_path)
        tc_tools = len(live_tc.get("obligations") or {})
        if live_tc.get("errors") or tc_tools != 8:
            errors.append("TOOLCHAIN_QUALIFICATION_INCOMPLETE")
        if len(tools_v1.qualified_realizations(live_tc, base_dir=root)) != 8:
            errors.append("TOOLCHAIN_QUALIFICATION_INCOMPLETE")
    else:
        errors.append("TOOLCHAIN_REGISTRY_MISSING")
    cov = tools_v1.build_coverage_receipt(
        reg, qualified_toolchain=live_tc, toolchain_base_dir=root)
    if cov.get("r12_named_union_missing"):
        errors.append("NAMED_UNION_UNCOVERED")
    if cov.get("tools_missing_adr"):
        errors.append("TOOLS_MISSING_ADR")
    if cov.get("alias_collisions"):
        errors.append("ALIAS_COLLISIONS")
    if cov.get("r12_rejected_preserved") is not True:
        errors.append("REJECTED_FRAMEWORK_REVIVED")
    if cov.get("mandatory_qualified_consumed") != 8:
        errors.append("TOOLCHAIN_NOT_QUALIFIED_CONSUMED")
    return _receipt("tool-coverage-anti-degradation", errors, {
        "tool_count": cov.get("tool_count"), "mandatory_required": cov.get("mandatory_required_count"),
        "mandatory_qualified_consumed": cov.get("mandatory_qualified_consumed"),
        "r12_named_union_covered": cov.get("r12_named_union_covered"),
        "adr_definitions": cov.get("adr_definitions_count"),
        "anti_degradation_rules": cov.get("anti_degradation_rule_count"),
        "pending_placeholder_fields": cov.get("pending_receipt_placeholders"),
        "verified_claim": cov.get("verified_claim"),
        "qualified_toolchain_records": tc_tools,
    })


def audit_feasibility(root: Path) -> dict:
    errors = []
    oracle = _read(root / "AMBP/full_scope/oracle-lock.json")
    missing_nodes = []
    for case in oracle["cases"]:
        node = case["test_node"]
        file_part, _, func_part = node.partition("::")
        p = root / file_part
        if not p.is_file():
            missing_nodes.append(node)
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        if f"def {func_part}" not in text:
            missing_nodes.append(node)
    if missing_nodes:
        errors.append("MISSING_ORACLE_NODE:" + ",".join(missing_nodes[:5]))
    try:
        from .orchestration import load_profile
        load_profile(root)
    except Exception as exc:  # noqa: BLE001
        errors.append("PROFILE_INFEASIBLE:" + str(exc))
    return _receipt("feasibility", errors, {
        "oracle_cases": len(oracle["cases"]),
        "missing_oracle_nodes": len(missing_nodes),
    })


_BROAD_V1_SCOPE_TOKENS = {
    "AMBP", "core", "tests", "v1/tests", "scripts", "release", "plugin-dist",
    "AES-CKRS", "AES-PA-ASES", "evidence", "evidence/v1", "checks", "delivery",
    "input corpus",
}

# Only these output/packaging directories are legitimate directory-valued v1
# write scopes.  Source, test and child-runtime directories must be named by
# exact file tokens.
_ALLOWED_V1_DIR_SCOPES = {
    "evidence/v1/knowledge",
    "evidence/v1/sbb",
    "evidence/v1/prefab",
    "evidence/v1/audits",
    "evidence/r14/full-scope",
    "evidence/v1/delivery",
    "evidence/v1/security",
    "evidence/v1/process",
    "plugin-dist/aes",
    "gpt-upgrade-2026-12-24-v100-loop1",
}

_REQUIRED_ADAPTER_CAPS = (
    "knowledge_v1", "oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "delivery_v1",
)
_REQUIRED_CHILD_CRS = {
    "CR-V1-07", "CR-V1-08", "CR-V1-09", "CR-V1-10",
    "CR-V1-11", "CR-V1-12", "CR-V1-15",
}


def _scope_path_exists(root: Path, token: str) -> bool:
    return (root / token).exists() or (root.parent / token).exists()


def _scope_path_is_dir(root: Path, token: str) -> bool:
    return (root / token).is_dir() or (root.parent / token).is_dir()


def _dag_signature(rows: list[dict]) -> list[tuple[str, str, str]]:
    """Order-independent DAG signature that preserves duplicate rows."""
    return sorted(
        (str(r.get("task_id") or ""), str(r.get("depends_on") or ""),
         str(r.get("write_scope") or ""))
        for r in rows if isinstance(r, dict)
    )


def validate_v1_write_scopes(root: Path, rows: list[dict]) -> list[str]:
    """Validate every v1 DAG row and write-scope token fail-closed.

    Duplicate or malformed task IDs are errors and every row is validated (no
    dict-collapse). Scope tokens must be canonical relative POSIX paths with no
    trailing dot/space aliases, must resolve to existing paths, may not use
    broad/placeholder tokens, must include an existing regular ``v1/tests/...``
    file, must not authorize both child repositories, and must name the
    canonical owner for the child-domain/control families.
    """
    errors: list[str] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            errors.append("OWNERSHIP_DAG_ROW_INVALID")
            continue
        tid = row.get("task_id")
        if not isinstance(tid, str) or not re.fullmatch(r"T\d+", tid):
            errors.append(f"OWNERSHIP_DAG_TASK_ID_INVALID:{tid!r}")
            continue
        if tid in seen:
            errors.append(f"OWNERSHIP_DAG_DUPLICATE_TASK:{tid}")
        seen.add(tid)
        num = int(tid[1:])
        if num < 138:
            continue
        raw_tokens = [x.strip() for x in str(row.get("write_scope") or "").split(";")
                      if x.strip()]
        if not raw_tokens:
            errors.append(f"OWNERSHIP_WRITE_SCOPE_EMPTY:{tid}")
            continue
        if len(raw_tokens) != len(set(raw_tokens)):
            errors.append(f"OWNERSHIP_WRITE_SCOPE_DUPLICATE:{tid}")
        tokens: list[str] = []
        for raw in raw_tokens:
            norm = posixpath.normpath(raw.replace("\\", "/")) if raw else ""
            segments = raw.replace("\\", "/").split("/") if raw else []
            canonical = (
                raw not in (".", "..")
                and "\\" not in raw
                and not raw.startswith(("/", "./", "../"))
                and ":" not in raw.split("/")[0]
                and norm == raw
                and not any(seg.endswith((" ", ".")) for seg in segments)
                and "//" not in raw
            )
            if not canonical:
                errors.append(f"OWNERSHIP_WRITE_SCOPE_NON_CANONICAL:{tid}:{raw}")
            if (not norm or norm in (".", "..") or norm.startswith(("/", "../"))
                    or ".." in norm.split("/") or ":" in norm.split("/")[0]):
                errors.append(f"OWNERSHIP_WRITE_SCOPE_UNSAFE_PATH:{tid}:{raw}")
                continue
            if raw in _BROAD_V1_SCOPE_TOKENS or norm in _BROAD_V1_SCOPE_TOKENS:
                errors.append(f"OWNERSHIP_WRITE_SCOPE_TOO_BROAD:{tid}:{raw}")
            if not _scope_path_exists(root, norm):
                errors.append(f"OWNERSHIP_WRITE_SCOPE_PATH_MISSING:{tid}:{raw}")
            elif _scope_path_is_dir(root, norm):
                if norm not in _ALLOWED_V1_DIR_SCOPES:
                    errors.append(
                        f"OWNERSHIP_WRITE_SCOPE_DIRECTORY_NOT_ALLOWED:{tid}:{raw}")
            tokens.append(norm)
        if len(tokens) != len(set(tokens)):
            errors.append(f"OWNERSHIP_WRITE_SCOPE_DUPLICATE_NORMALIZED:{tid}")
        has_v1_test = any(
            t.startswith("v1/tests/") and (root / t).is_file()
            for t in tokens
        )
        if not has_v1_test:
            errors.append(f"OWNERSHIP_V1_TEST_SCOPE_MISSING:{tid}")
        has_ckrs = any(t == "AES-CKRS" or t.startswith("AES-CKRS/") for t in tokens)
        has_pa = any(t == "AES-PA-ASES" or t.startswith("AES-PA-ASES/") for t in tokens)
        if has_ckrs and has_pa:
            errors.append(f"OWNERSHIP_DUAL_CHILD_SCOPE:{tid}")
        if 150 <= num <= 161 and not any(
                t.startswith("AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/")
                for t in tokens):
            errors.append(f"OWNERSHIP_CHILD_CANONICAL_SCOPE_MISSING:{tid}:AES-CKRS")
        if 162 <= num <= 185 and not any(
                t.startswith("AES-PA-ASES/src/pa_ases/") for t in tokens):
            errors.append(f"OWNERSHIP_CHILD_CANONICAL_SCOPE_MISSING:{tid}:AES-PA-ASES")
        if 186 <= num <= 197 and not any(t.startswith("src/aes/") for t in tokens):
            errors.append(f"OWNERSHIP_CONTROL_SCOPE_MISSING:{tid}")
    return errors


def validate_ownership_map(root: Path, ownership_map) -> list[str]:
    """Fail-closed schema + enforcement checks for the ownership map."""
    errors: list[str] = []
    if not isinstance(ownership_map, dict):
        return ["OWNERSHIP_ENFORCEMENT_NOT_OBJECT"]
    if not ownership_map:
        errors.append("OWNERSHIP_ENFORCEMENT_EMPTY")
    if ownership_map.get("kind") != "AES_OWNERSHIP_ENFORCEMENT":
        errors.append("OWNERSHIP_ENFORCEMENT_KIND_INVALID")
    if ownership_map.get("authority_owner") != "Owner":
        errors.append("OWNERSHIP_AUTHORITY_OWNER_INVALID")
    if ownership_map.get("canonical_state_writer") != "Main":
        errors.append("OWNERSHIP_CANONICAL_WRITER_INVALID")
    for section in ("authority_order", "single_owner_scope", "owners",
                    "capability_owners", "aes_adapters", "child_domain_crs",
                    "shared_harness", "effective_scope_policy"):
        if section not in ownership_map:
            errors.append(f"OWNERSHIP_SECTION_MISSING:{section}")
    if not isinstance(ownership_map.get("authority_order"), list) \
            or not ownership_map.get("authority_order"):
        errors.append("OWNERSHIP_SECTION_INVALID:authority_order")
    if not isinstance(ownership_map.get("single_owner_scope"), str) \
            or not ownership_map.get("single_owner_scope", "").strip():
        errors.append("OWNERSHIP_SECTION_INVALID:single_owner_scope")
    for section in ("shared_harness", "effective_scope_policy"):
        if not isinstance(ownership_map.get(section), dict) \
                or not ownership_map.get(section):
            errors.append(f"OWNERSHIP_SECTION_INVALID:{section}")

    owners = ownership_map.get("owners")
    if not isinstance(owners, dict) or not owners:
        errors.append("OWNERSHIP_SECTION_INVALID:owners")
        owners = {}
    child_caps: set[str] = set()
    for owner_name in ("AES", "AES-CKRS", "AES-PA-ASES"):
        if owner_name not in owners:
            errors.append(f"OWNERSHIP_OWNER_MISSING:{owner_name}")
            continue
        info = owners.get(owner_name)
        if not isinstance(info, dict) or not info:
            errors.append(f"OWNERSHIP_OWNER_INVALID:{owner_name}")
            continue
        for field in ("role", "root"):
            if not isinstance(info.get(field), str) or not info.get(field, "").strip():
                errors.append(f"OWNERSHIP_OWNER_FIELD_MISSING:{owner_name}:{field}")
        if owner_name == "AES":
            prefixes = info.get("allowed_prefixes")
            if not isinstance(prefixes, list) or not prefixes \
                    or not all(isinstance(x, str) and x for x in prefixes):
                errors.append("OWNERSHIP_OWNER_FIELD_MISSING:AES:allowed_prefixes")
            continue
        if not isinstance(info.get("runtime_root"), str) \
                or not info.get("runtime_root", "").strip():
            errors.append(f"OWNERSHIP_OWNER_FIELD_MISSING:{owner_name}:runtime_root")
        mods = info.get("canonical_modules")
        if not isinstance(mods, dict) or not mods:
            errors.append(f"OWNERSHIP_CHILD_MODULES_MISSING:{owner_name}")
            continue
        for cap, rel in mods.items():
            if not isinstance(rel, str) or not rel.strip():
                errors.append(f"OWNERSHIP_CANONICAL_MODULE_PATH_INVALID:{cap}")
                continue
            if not (root / rel).resolve().is_file():
                errors.append(f"OWNERSHIP_CANONICAL_MODULE_MISSING:{cap}:{rel}")
            child_caps.add(str(cap))

    cap_owners = ownership_map.get("capability_owners")
    if not isinstance(cap_owners, dict) or not cap_owners:
        errors.append("OWNERSHIP_SECTION_INVALID:capability_owners")
        cap_owners = {}
    for cap, owner_name in cap_owners.items():
        if not isinstance(owner_name, str) or owner_name not in owners:
            errors.append(f"OWNERSHIP_CAPABILITY_OWNER_INVALID:{cap}")
    for cap in sorted((child_caps | set(_REQUIRED_ADAPTER_CAPS)) - set(cap_owners)):
        errors.append(f"OWNERSHIP_CAPABILITY_OWNER_MISSING:{cap}")

    adapters = ownership_map.get("aes_adapters")
    if not isinstance(adapters, dict) or not adapters:
        errors.append("OWNERSHIP_SECTION_INVALID:aes_adapters")
        adapters = {}
    for cap in _REQUIRED_ADAPTER_CAPS:
        if cap not in adapters:
            errors.append(f"OWNERSHIP_ADAPTER_DEFINITION_MISSING:{cap}")
    for cap, spec in adapters.items():
        if not isinstance(spec, dict):
            errors.append(f"OWNERSHIP_ADAPTER_DEFINITION_INVALID:{cap}")
            continue
        path = spec.get("path")
        forbidden = spec.get("forbidden_tokens")
        if not isinstance(forbidden, list) or not forbidden \
                or not all(isinstance(t, str) and t for t in forbidden):
            errors.append(f"OWNERSHIP_ADAPTER_FORBIDDEN_TOKENS_INVALID:{cap}")
            forbidden = []
        if not isinstance(path, str) or not path:
            errors.append(f"OWNERSHIP_ADAPTER_PATH_INVALID:{cap}")
            continue
        adapter = root / path
        if not adapter.is_file():
            errors.append(f"OWNERSHIP_ADAPTER_MISSING:{cap}")
            continue
        text = adapter.read_text(encoding="utf-8", errors="replace")
        for token in forbidden:
            if token in text:
                errors.append(f"OWNERSHIP_ADAPTER_HAS_DOMAIN_IMPLEMENTATION:{cap}:{token}")

    child_crs = ownership_map.get("child_domain_crs")
    if not isinstance(child_crs, dict) or not child_crs:
        errors.append("OWNERSHIP_SECTION_INVALID:child_domain_crs")
        child_crs = {}
    for cid in sorted(_REQUIRED_CHILD_CRS - set(child_crs)):
        errors.append(f"OWNERSHIP_CHILD_CR_DEFINITION_MISSING:{cid}")
    try:
        crs = governance_v1.load_cr_register(root / "AMBP/governance/CR-REGISTER.tsv")
    except Exception:  # noqa: BLE001
        crs = []
        errors.append("OWNERSHIP_CR_REGISTER_INVALID")
    cr_by_id = {c.get("cr_id"): c for c in crs if isinstance(c, dict)}
    for cid, child_rel in child_crs.items():
        if not isinstance(child_rel, str) or not child_rel.strip():
            errors.append(f"OWNERSHIP_CHILD_CR_PATH_INVALID:{cid}")
            continue
        if not (root / child_rel).resolve().is_file():
            errors.append(f"OWNERSHIP_CHILD_CR_PATH_MISSING:{cid}:{child_rel}")
        cr = cr_by_id.get(cid)
        if cr is None:
            errors.append(f"OWNERSHIP_CHILD_CR_MISSING:{cid}")
            continue
        if child_rel not in (cr.get("closure_evidence") or []):
            errors.append(f"OWNERSHIP_CHILD_CR_EVIDENCE_MISSING:{cid}")
    return errors


def audit_single_owner(root: Path) -> dict:
    errors = []
    prof = _read(root / "core/profiles/aes-joint.json")
    lock = _read(root / "core/AES.lock.json")
    thin = scope_v1.validate_thin_control_plane(prof, lock)
    if not thin["ok"]:
        errors.extend(thin["errors"])
    src = _read(root / "AMBP/sources.json")
    scope = _read(root / "AMBP/full_scope/scope.json")
    if scope.get("owner_authority_ref") != "AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md":
        errors.append("OWNER_AUTHORITY_REF_MISMATCH")
    ap = root / scope.get("owner_authority_ref", "")
    if not ap.is_file() or _sha(ap) != scope.get("owner_authority_sha256"):
        errors.append("OWNER_AUTHORITY_SHA_MISMATCH")
    if len(prof.get("plugin_bindings") or {}) != 3:
        errors.append("PLUGIN_COUNT_NOT_THREE")

    own_p = root / "AMBP/governance/OWNERSHIP-ENFORCEMENT.json"
    ownership_map = {}
    if not own_p.is_file():
        errors.append("OWNERSHIP_ENFORCEMENT_MISSING")
    else:
        try:
            raw_map = _read(own_p)
        except Exception:  # noqa: BLE001
            raw_map = {}
            errors.append("OWNERSHIP_ENFORCEMENT_INVALID")
        if isinstance(raw_map, dict):
            ownership_map = raw_map
        else:
            errors.append("OWNERSHIP_ENFORCEMENT_JSON_TYPE_INVALID")
    errors.extend(validate_ownership_map(root, ownership_map))

    # Multi-repo write scopes must not re-authorize AES domain absorption.
    dag_p = root / "AMBP/dag.tsv"
    if not dag_p.is_file():
        errors.append("OWNERSHIP_DAG_MISSING")
    else:
        with dag_p.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh, delimiter="\t"))
        errors.extend(validate_v1_write_scopes(root, rows))
        root_sig = _dag_signature(rows)
        for rel in ("AMBP/bundle/dag.tsv", "AMBP/r14/dag.tsv"):
            p = root / rel
            if not p.is_file():
                errors.append(f"OWNERSHIP_DAG_COPY_MISSING:{rel}")
                continue
            with p.open(encoding="utf-8") as fh:
                copy_rows = list(csv.DictReader(fh, delimiter="\t"))
            if _dag_signature(copy_rows) != root_sig:
                errors.append(f"OWNERSHIP_DAG_COPY_DRIFT:{rel}")
        src_dag = src.get("dag") if isinstance(src, dict) else None
        if isinstance(src_dag, list):
            if _dag_signature(src_dag) != root_sig:
                errors.append("OWNERSHIP_DAG_SOURCES_DRIFT")
        else:
            errors.append("OWNERSHIP_DAG_SOURCES_MISSING")

    return _receipt("single-owner", errors, {
        "canonical_writer": prof.get("canonical_writer"),
        "owner_count": lock.get("owner_count"),
        "plugins": sorted(prof.get("plugin_bindings") or {}),
        "authority_sha256": scope.get("owner_authority_sha256"),
        "ownership_enforcement_digest": (
            canonical_digest(ownership_map) if ownership_map else None),
        "capability_placements": len(ownership_map.get("capability_owners") or {})
        if isinstance(ownership_map.get("capability_owners"), dict) else 0,
    })


def audit_native_e2e_autonomy(root: Path) -> dict:
    errors = []
    matrix = host_v1.build_host_matrix()
    if matrix.get("host_authenticity_verified") is not False:
        errors.append("HOST_ATTESTATION_OVERCLAIM")
    if set(matrix.get("capabilities") or {}) != set(host_v1.REQUIRED_CAPABILITIES):
        errors.append("HOST_CAPABILITY_SET_INCOMPLETE")
    lock = _read(root / "core/AES.lock.json")
    if lock.get("max_delivery_rounds") != 3 or lock.get("max_active_children") != 3:
        errors.append("LOOP_BOUNDS_MISMATCH")
    for kind in host_v1.FAILURE_ROUTES:
        if host_v1.route_failure(kind).get("automatic") is not True:
            errors.append("FAILURE_ROUTE_NOT_AUTOMATIC:" + kind)
    return _receipt("native-e2e-autonomy", errors, {
        "host_claim": matrix.get("claim"),
        "capabilities": len(matrix.get("capabilities") or {}),
        "failure_routes": len(host_v1.FAILURE_ROUTES),
        "host_authenticity_verified": matrix.get("host_authenticity_verified"),
    })


def audit_unattended_resume(root: Path) -> dict:
    errors = []
    prof = _read(root / "core/profiles/aes-joint.json")
    if prof.get("reset_rounds_on_resume") is not False:
        errors.append("RESUME_RESETS_ROUNDS")
    if prof.get("max_delivery_rounds") != 3 or prof.get("max_same_root_cause_strategies") != 2:
        errors.append("LOOP_LIMIT_INVALID")
    try:
        b = host_v1.resume_budget(
            {"rounds_used": 2, "strategies_by_root": {"r": ["s1"]}, "unknown_effects": ["e1"]},
            rounds_used=1, strategies_by_root={"r": ["s2"]}, unknown_effects=["e2"])
        if b["rounds_used"] != 2 or b["rounds_remaining"] != 1 \
                or b["strategies_by_root"]["r"] != ["s1", "s2"] \
                or not b["unknown_blocks_progress"] or b["reset"] is not False:
            errors.append("RESUME_STATE_NOT_PRESERVED")
    except Exception as exc:  # noqa: BLE001
        errors.append("RESUME_BUDGET_ERROR:" + str(exc))
    return _receipt("unattended-resume", errors, {
        "reset_rounds_on_resume": prof.get("reset_rounds_on_resume"),
        "max_delivery_rounds": prof.get("max_delivery_rounds"),
        "max_same_root_cause_strategies": prof.get("max_same_root_cause_strategies"),
    })


def audit_internal_conflict(root: Path) -> dict:
    errors = []
    src = _read(root / "AMBP/sources.json")
    conf = [t for t in src.get("turns", []) if t.get("role") == "conflict"]
    if not conf or not all(t.get("supersedes") for t in conf):
        errors.append("CONFLICT_LOG_MISSING_SUPERSEDES")
    ledger = oirp_v1.ingest_sources(src, source_root=root.parent)
    if not ledger.get("ok"):
        errors.extend("OIRP:" + e for e in ledger.get("errors", [])[:5])
    crs = governance_v1.load_cr_register(root / "AMBP/governance/CR-REGISTER.tsv")
    if governance_v1.validate_cr_register(crs):
        errors.append("CR_INTERNAL_CONFLICT")
    return _receipt("internal-conflict", errors, {
        "conflict_turns": len(conf),
        "owner_explicit_turns": ledger.get("owner_explicit_count"),
        "inferred_turns": ledger.get("inferred_count"),
        "cr_rows": len(crs),
    })


def audit_blocker_linkage(root: Path) -> dict:
    errors = []
    crs = governance_v1.load_cr_register(root / "AMBP/governance/CR-REGISTER.tsv")
    errors.extend(governance_v1.validate_cr_register(crs))
    src = _read(root / "AMBP/sources.json")
    req_nums = {int(r["id"].split("-")[-1]) for r in src["requirements"]}
    bad_links = []
    for cr in crs:
        for n in cr.get("linked_reqs") or []:
            if n not in req_nums:
                bad_links.append(f"{cr['cr_id']}:{n}")
    if bad_links:
        errors.append("CR_LINK_UNKNOWN_REQ:" + ",".join(bad_links[:5]))
    if len(crs) != 20:
        errors.append("CR_COUNT_NOT_20")
    for cr in crs:
        if not cr.get("closure_gate") or not cr.get("owner"):
            errors.append("CR_CLOSURE_OR_OWNER_MISSING:" + cr.get("cr_id", "?"))
        if not str(cr.get("status") or "").startswith("CLOSED_"):
            errors.append("CR_NOT_CLOSED:" + str(cr.get("cr_id")))
        ref = str(cr.get("owner_decision_ref") or "")
        if not ref or not (root / ref).is_file():
            errors.append("CR_OWNER_DECISION_MISSING:" + str(cr.get("cr_id")))
        if cr.get("owner_decision_status") != "OWNER_DECISION_RECORDED":
            errors.append("CR_OWNER_DECISION_NOT_RECORDED:" + str(cr.get("cr_id")))
        ev = cr.get("closure_evidence") or []
        if not ev:
            errors.append("CR_CLOSURE_EVIDENCE_MISSING:" + str(cr.get("cr_id")))
        for item in ev:
            if not isinstance(item, str) or not (root / item).is_file():
                errors.append(
                    f"CR_CLOSURE_EVIDENCE_REF_MISSING:{cr.get('cr_id')}:{item}")
    # aggregate closure receipt must agree with the register
    closure_p = root / "evidence/v1/cr-closure/CR-CLOSURE.json"
    if not closure_p.is_file():
        errors.append("CR_CLOSURE_RECEIPT_MISSING")
    else:
        closure = _read(closure_p)
        if closure.get("status") != "ALL_20_CR_CLOSED_LOCAL_TESTED" \
                or len(closure.get("crs") or {}) != 20:
            errors.append("CR_CLOSURE_RECEIPT_INVALID")
    return _receipt("blocker-linkage", errors, {
        "cr_count": len(crs), "cr_ids": [c.get("cr_id") for c in crs],
        "closed_count": sum(1 for c in crs if str(c.get("status") or "").startswith("CLOSED_")),
    })


def audit_governance_weight(root: Path) -> dict:
    errors = []
    prof = _read(root / "core/profiles/aes-joint.json")
    crs = governance_v1.load_cr_register(root / "AMBP/governance/CR-REGISTER.tsv")
    reg = tools_v1.load_registry(root / "AMBP/TOOLCHAIN-REGISTRY.json")
    cov = tools_v1.build_coverage_receipt(reg)
    weight = governance_v1.compute_governance_overhead(
        requirement_count=130, cr_count=len(crs), named_workstreams=78,
        tool_count=cov.get("tool_count"), gate_count=11,
        alias_disposition_conflicts=cov.get("alias_collisions") or 0,
        tools_missing_adr=cov.get("tools_missing_adr") or 0,
    )
    if weight.get("flags"):
        errors.extend(weight["flags"])
    if prof.get("nonblocking") != ["OWNER_WORK_LICENSE_SELECTION",
                                  "EXTERNAL_INDEPENDENT_EVALUATION",
                                  "J5_HOST_SIGNATURE"]:
        errors.append("NONBLOCKING_PROFILE_MISMATCH")
    return _receipt("governance-weight", errors, {
        "overhead_ratio": weight.get("metrics", {}).get("overhead_ratio"),
        "threshold": weight.get("metrics", {}).get("threshold"),
        "flags": weight.get("flags", []),
        "cr_count": len(crs), "named_workstreams": 78,
    })


AUDIT_FUNCTIONS = {
    "destructive-gap-tests": audit_destructive_gap,
    "source-reverse": audit_source_reverse,
    "integration-regression": audit_integration_regression,
    "drift": audit_drift,
    "requirements-coverage": audit_requirements_coverage,
    "tool-coverage-anti-degradation": audit_tool_coverage,
    "feasibility": audit_feasibility,
    "single-owner": audit_single_owner,
    "native-e2e-autonomy": audit_native_e2e_autonomy,
    "unattended-resume": audit_unattended_resume,
    "internal-conflict": audit_internal_conflict,
    "blocker-linkage": audit_blocker_linkage,
    "governance-weight": audit_governance_weight,
}


def run_audits(root: str | Path, out_dir: str | Path | None = None) -> dict:
    rootp = Path(root).resolve()
    out = Path(out_dir).resolve() if out_dir else rootp / "evidence/v1/audits"
    out.mkdir(parents=True, exist_ok=True)
    binding = audit_subject_binding(rootp)
    results = {}
    for name in REQUIRED_AUDITS:
        try:
            rec = AUDIT_FUNCTIONS[name](rootp)
        except Exception as exc:  # noqa: BLE001
            rec = _receipt(name, [f"AUDIT_EXCEPTION:{type(exc).__name__}:{exc}"])
        rec = dict(rec)
        rec.pop("receipt_digest", None)
        rec["binding"] = dict(binding)
        rec["receipt_digest"] = canonical_digest(rec)
        _write(out / f"{name}.json", rec)
        results[name] = rec
    summary = {
        "schema_version": 1,
        "kind": "AES_V1_AUDIT_SUMMARY",
        "ok": all(r["ok"] for r in results.values()),
        "checks": {k: {"ok": v["ok"], "status": v["status"],
                       "blocking": len(v["blocking_findings"])}
                   for k, v in results.items()},
        "blocking_findings": [
            {"check": k, "findings": v["blocking_findings"]}
            for k, v in results.items() if v["blocking_findings"]
        ],
        "claim_ceiling": CLAIM_CEILING,
        "binding": dict(binding),
    }
    summary["summary_digest"] = canonical_digest(summary)
    _write(out / "summary.json", summary)
    return summary


def checker_negative_tests(root: str | Path, out_path: str | Path | None = None) -> dict:
    """Mutate gate inputs in memory/temp and prove final_gate fails closed."""
    rootp = Path(root).resolve()
    cases = {}
    with tempfile.TemporaryDirectory(prefix="aes-v1-checker-neg-") as td:
        td = Path(td)
        # Synthetic, non-empty identity for the isolated negative fixtures.
        # The real root binding is attached to the persisted receipt below.
        binding = {
            "subject_digest": "a" * 64,
            "plan_digest": "b" * 64,
            "oracle_digest": "c" * 64,
        }
        audits = td / "evidence/v1/audits"
        audits.mkdir(parents=True)
        for name in REQUIRED_AUDITS:
            _write(audits / f"{name}.json", _receipt(name, [], binding=binding))
        synthetic_summary = {
            "schema_version": 1, "kind": "AES_V1_AUDIT_SUMMARY", "ok": True,
            "checks": {n: {"ok": True, "status": "PASS", "blocking": 0}
                       for n in REQUIRED_AUDITS},
            "blocking_findings": [], "claim_ceiling": CLAIM_CEILING,
            "binding": binding,
        }
        synthetic_summary["summary_digest"] = canonical_digest(synthetic_summary)
        _write(audits / "summary.json", synthetic_summary)
        checker_receipt = {
            "schema_version": 1, "kind": "AES_V1_CHECKER_NEGATIVE_TESTS",
            "ok": True, "status": "PASS", "blocking_findings": [],
            "binding": dict(binding), "claim_ceiling": CLAIM_CEILING,
        }
        checker_receipt["receipt_digest"] = canonical_digest(checker_receipt)
        _write(audits / "checker-negative-tests.json", checker_receipt)
        _write(td / "evidence/v1/checker-negative-tests.json", checker_receipt)
        raw = td / "fsar-raw.md"
        raw.write_text("fresh synthetic FSAR raw for negative checker\n", encoding="utf-8")
        review = td / "review.json"
        valid_review = stages_v1.issue_review_receipt(
            "FSAR", reviewer_context_id="fresh", maker_context_id="main",
            subject_digest=binding["subject_digest"],
            plan_digest=binding["plan_digest"],
            oracle_digest=binding["oracle_digest"],
            revision="r14",
            axes=[{"axis": "identity_and_digests", "status": "PASS"}],
            raw_ref=str(raw),
        )
        _write(review, valid_review)
        def _gate(review_path):
            return final_gate(
                td, audits_dir=audits, review_path=review_path,
                subject_digest=binding["subject_digest"],
                plan_digest=binding["plan_digest"],
                oracle_digest=binding["oracle_digest"],
            )
        baseline = _gate(review)
        cases["baseline_pass"] = {"ok": baseline["ok"] is True}
        # missing audit
        (audits / "drift.json").unlink()
        cases["missing_audit"] = {"rejected": _gate(review)["ok"] is False}
        _write(audits / "drift.json", _receipt("drift", [], binding=binding))
        # stale binding receipt
        stale_b = dict(binding)
        stale_b["subject_digest"] = "0" * 64
        _write(audits / "drift.json", _receipt("drift", [], binding=stale_b))
        cases["stale_binding"] = {"rejected": _gate(review)["ok"] is False}
        # blocking audit
        _write(audits / "drift.json", _receipt("drift", ["FORCED_BLOCKER"], binding=binding))
        cases["blocking_audit"] = {"rejected": _gate(review)["ok"] is False}
        _write(audits / "drift.json", _receipt("drift", [], binding=binding))
        # review reject
        bad_review = td / "review_bad.json"
        rejected = json.loads(json.dumps(valid_review))
        rejected["verdict"] = "REJECT"
        rejected["blocking_findings"] = ["FORCED"]
        rejected.pop("receipt_digest", None)
        rejected["receipt_digest"] = canonical_digest(rejected)
        _write(bad_review, rejected)
        cases["reject_review"] = {"rejected": _gate(bad_review)["ok"] is False}
        # fake self review
        self_review = td / "review_self.json"
        self_doc = json.loads(json.dumps(valid_review))
        self_doc["reviewer_context_id"] = "same"
        self_doc["maker_context_id"] = "same"
        self_doc.pop("receipt_digest", None)
        self_doc["receipt_digest"] = canonical_digest(self_doc)
        _write(self_review, self_doc)
        cases["self_review"] = {"rejected": _gate(self_review)["ok"] is False}
        # unsealed review must be rejected
        unsealed = td / "review_unsealed.json"
        unsealed_doc = json.loads(json.dumps(valid_review))
        unsealed_doc.pop("receipt_digest", None)
        _write(unsealed, unsealed_doc)
        cases["unsealed_review"] = {"rejected": _gate(unsealed)["ok"] is False}
        # RRR/ABAR profile must not satisfy final FSAR gate
        rrr = td / "review_rrr.json"
        rrr_doc = stages_v1.issue_review_receipt(
            "RRR", reviewer_context_id="fresh2", maker_context_id="main",
            subject_digest=binding["subject_digest"],
            plan_digest=binding["plan_digest"],
            oracle_digest=binding["oracle_digest"],
            revision="r14", axes=[{"axis": "full", "status": "PASS"}],
            raw_ref=str(raw),
        )
        _write(rrr, rrr_doc)
        cases["wrong_profile"] = {"rejected": _gate(rrr)["ok"] is False}
    ok_all = cases["baseline_pass"]["ok"] is True and all(
        v["rejected"] is True for k, v in cases.items() if k != "baseline_pass"
    )
    out = {
        "schema_version": 1,
        "kind": "AES_V1_CHECKER_NEGATIVE_TESTS",
        "ok": ok_all,
        "status": "PASS" if ok_all else "FAIL_CLOSED",
        "cases": cases,
        "blocking_findings": [] if ok_all else ["NEGATIVE_CASE_NOT_REJECTED"],
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = canonical_digest(out)
    body = dict(out)
    binding = audit_subject_binding(rootp)
    body["binding"] = binding
    body.pop("receipt_digest", None)
    body["receipt_digest"] = canonical_digest(body)
    out = Path(out_path).resolve() if out_path is not None \
        else rootp / "evidence/v1/checker-negative-tests.json"
    _write(out, body)
    return body


def final_gate(root: str | Path, *, audits_dir: str | Path | None = None,
               review_path: str | Path | None = None,
               checker_negative_path: str | Path | None = None,
               subject_digest: str | None = None,
               plan_digest: str | None = None,
               oracle_digest: str | None = None) -> dict:
    rootp = Path(root).resolve()
    adir = Path(audits_dir).resolve() if audits_dir else rootp / "evidence/v1/audits"
    rpath = Path(review_path).resolve() if review_path else rootp / "evidence/v1/review/review.json"
    errors = []
    derived = audit_subject_binding(rootp)
    expected_subject = subject_digest if subject_digest is not None else derived["subject_digest"]
    expected_plan = plan_digest if plan_digest is not None else derived["plan_digest"]
    expected_oracle = oracle_digest if oracle_digest is not None else derived["oracle_digest"]
    expected_binding = {
        "subject_digest": expected_subject,
        "plan_digest": expected_plan,
        "oracle_digest": expected_oracle,
    }
    summary_p = adir / "summary.json"
    if not summary_p.is_file():
        errors.append("AUDIT_SUMMARY_MISSING")
    else:
        summary = _read(summary_p)
        if summary.get("ok") is not True or summary.get("binding") != expected_binding:
            errors.append("AUDIT_SUMMARY_STALE_OR_FAILED")
        body = {k: v for k, v in summary.items() if k != "summary_digest"}
        if summary.get("summary_digest") != canonical_digest(body):
            errors.append("AUDIT_SUMMARY_DIGEST_INVALID")
    for name in REQUIRED_AUDITS:
        p = adir / f"{name}.json"
        if not p.is_file():
            errors.append(f"MISSING_AUDIT:{name}")
            continue
        rec = _read(p)
        if rec.get("ok") is not True or rec.get("blocking_findings"):
            errors.append(f"AUDIT_FAILED:{name}")
        body = {k: v for k, v in rec.items() if k != "receipt_digest"}
        if rec.get("receipt_digest") != canonical_digest(body):
            errors.append(f"AUDIT_RECEIPT_DIGEST_INVALID:{name}")
        if rec.get("binding") != expected_binding:
            errors.append(f"AUDIT_STALE_BINDING:{name}")
    neg_p = Path(checker_negative_path).resolve() if checker_negative_path is not None \
        else rootp / "evidence/v1/checker-negative-tests.json"
    if not neg_p.is_file():
        errors.append("CHECKER_NEGATIVE_MISSING")
    else:
        neg = _read(neg_p)
        if neg.get("ok") is not True:
            errors.append("CHECKER_NEGATIVE_FAILED")
        neg_body = {k: v for k, v in neg.items() if k != "receipt_digest"}
        if not neg.get("receipt_digest") or neg.get("receipt_digest") != canonical_digest(neg_body):
            errors.append("CHECKER_NEGATIVE_RECEIPT_INVALID")
        if neg.get("binding") != expected_binding:
            errors.append("CHECKER_NEGATIVE_BINDING_STALE")
    review = None
    if not rpath.is_file():
        errors.append("FRESH_REVIEW_MISSING")
    else:
        review = _read(rpath)
        if review.get("verdict") != "ACCEPT":
            errors.append("FRESH_REVIEW_NOT_ACCEPT")
        if review.get("blocking_findings"):
            errors.append("FRESH_REVIEW_HAS_BLOCKING")
        if not review.get("reviewer_context_id") or not review.get("maker_context_id") \
                or review.get("reviewer_context_id") == review.get("maker_context_id"):
            errors.append("REVIEW_NOT_INDEPENDENT")
        if review.get("profile") != "FSAR":
            errors.append("FRESH_REVIEW_NOT_FSAR")
        if review.get("subject_digest") != expected_subject:
            errors.append("REVIEW_SUBJECT_MISMATCH")
        if review.get("plan_digest") != expected_plan:
            errors.append("REVIEW_PLAN_MISMATCH")
        if review.get("oracle_digest") != expected_oracle:
            errors.append("REVIEW_ORACLE_MISMATCH")
        # The final gate must never skip sealed receipt validation.
        try:
            stages_v1.verify_review_receipt(
                review, expected_profile="FSAR",
                expected_subject_digest=expected_subject,
                expected_plan_digest=expected_plan,
                expected_oracle_digest=expected_oracle,
                base_dir=rootp,
            )
        except Exception as exc:  # noqa: BLE001
            errors.append("REVIEW_RECEIPT_INVALID:" + str(exc))
    out = {
        "schema_version": 1,
        "kind": "AES_V1_FINAL_GATE",
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "blocking_findings": errors,
        "audits_checked": len(REQUIRED_AUDITS),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = canonical_digest(out)
    return out
