#!/usr/bin/env python3
"""Fail-closed validator for the additive AMBP r21 construction baseline.

Read-only by default: it prints one JSON receipt to stdout and only writes when
an explicit --out path is supplied. It never mutates r14-r20 or r21 itself.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve()
DEFAULT_REPO = HERE.parents[3]
REV = "2026.12.27-r21-fullstack-convergence-owner-policy-construction"
PARENT_REV = "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
STATUS = "AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY"
CLAIM = "TEST_ENV_ONLY"
R20_TREE_PIN = "988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053"
R20_SOURCES_PIN = "2cba42baae6034b10ed6c1d4b30266b963f9ba7d6bcba6a7fd1d784ea1d10e2a"
R20_BUNDLE_PIN = "c9447bcb4943ce7139f943f8ab351e102b9de14b12c1f692ab04662f2a8b2f30"
R20_SCOPE_PIN = "c8507af1d6b7c14a52ae51612c1bb2c3b615334932589f7da54e83b0c396687c"
EXCLUDED_TREE = {
    "MIRROR-SYNC.json",
    "R21-SELF-CHECK.json",
    "R21-NEGATIVE-TESTS.json",
    "R21-INDEPENDENT-REVIEW.json",
}

CONV_WPS = [
    "WP-00A", "WP-00B", "WP-00C", "WP-00D",
    "WP-01A", "WP-01B", "WP-01C", "WP-01D", "WP-01E1", "WP-01E2",
    "WP-02A", "WP-02B", "WP-02C", "WP-02D",
    "WP-03A", "WP-03B", "WP-03C",
    "WP-04A", "WP-04B", "WP-04C", "WP-04D", "WP-04E",
    "WP-JH-01", "WP-JF-01", "WP-JS-01",
    "WP-05A", "WP-05B", "WP-06A", "WP-07A",
]
POLICY_WPS = [f"WP-PP-{i:02d}" for i in range(14)]
ALL_WPS = CONV_WPS + POLICY_WPS
GATE_IDS = ["GATE-G0", "GATE-G1", "GATE-G2", "GATE-G3", "GATE-G4", "GATE-G5"]
AUDIT_AXES = [
    "原意保真", "破壞性缺漏測試", "來源反向檢查", "整合/升級回歸", "飄移審查",
    "需求覆蓋", "工具/技術/選型/工作流/開源覆蓋具名防降級", "落地可行性",
    "單一單人 Owner", "Native E2E 自主閉環", "無人值守高自動化", "內部衝突",
    "各種阻斷", "鏈路問題", "治理過重",
]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _digest(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _tree_digest(root: Path, excluded_names: set[str]) -> tuple[str, int]:
    h = hashlib.sha256()
    files = [
        p for p in root.rglob("*") if p.is_file()
        and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts
        and p.name not in excluded_names
    ]
    for p in sorted(files):
        h.update(p.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
        h.update(b"\n")
    return h.hexdigest(), len(files)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ensure_paths(repo: Path) -> None:
    for p in (repo / "src", repo.parent / "AES-PA-ASES/src"):
        if p.is_dir() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


def validate(root: str | Path = DEFAULT_REPO) -> dict:
    repo = Path(root).resolve()
    r21 = repo / "AMBP/r21"
    r20 = repo / "AMBP/r20"
    errors: list[str] = []
    if not r21.is_dir():
        return {
            "schema_version": 1, "kind": "AES_AMBP_R21_SELF_CHECK",
            "ok": False, "status": "FAIL_CLOSED", "errors": ["R21_DIR_MISSING"],
            "claim_ceiling": CLAIM, "host_authenticity_verified": False,
        }
    _ensure_paths(repo)

    # Required payloads.
    required = [
        "README.md", "GOAL.md", "MASTER-BLUEPRINT.md", "IMPLEMENTATION-ENTRY.md",
        "FULL-IMPLEMENTATION-CONTRACT.md", "OWNER-AUTHORIZATION-2026-12-27.md",
        "sources.json", "dag.tsv", "acceptance/cases.tsv", "TRACEABILITY.tsv",
        "WORKSTREAMS.tsv", "WORKSTREAMS-EVIDENCE.tsv",
        "TOOLCHAIN-REGISTRY.json", "TOOL-COVERAGE.md",
        "REQUIREMENTS-COVERAGE.md", "CONFLICTS-AND-BLOCKERS.md",
        "CONVERGENCE-AND-LINK-OPTIMIZATION.md",
        "bundle/bundle.json", "bundle/dag.tsv", "bundle/discovery.json",
        "bundle/packs/01-intent-outcomes.md", "bundle/packs/02-domain-requirements.md",
        "bundle/packs/03-architecture-contracts.md",
        "bundle/packs/04-implementation-verification.md",
        "evidence/INTENT-LEDGER.json", "evidence/TRUSTED-PINS.json",
        "evidence/RAW-OWNER-TURN-2026-12-27.txt",
        "evidence/OWNER-INTENT-ANCHORS.json", "evidence/R21-SOURCE-MANIFEST.json",
        "evidence/R21-POLICY-ADMISSION.json", "evidence/R21-BUNDLE-RECEIPT.json",
        "evidence/R21-AUDIT-REPORT.md", "evidence/R21-GAP-REGISTER.json",
        "evidence/R21-CLOSURE-RECEIPT.json", "evidence/R21-TOOLCHAIN-PINS.json",
        "full_scope/scope.json", "full_scope/oracle-lock.json",
        "full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
        "governance/WP-COVERAGE.tsv", "governance/CR-REGISTER.tsv",
        "governance/GATE-TASKS.tsv", "governance/R21-DECISION-RECORDS.json",
        "governance/R21-DECISION-RECORDS.tsv",
        "policy/policy_pack.v1.0.admitted.json", "policy/policy_pack.schema.json",
        "policy/policy_pack.v0.2.draft.schema.json", "policy/POLICY-CROSSWALK.tsv",
        "policy/POLICY-PACK-ADMITTED.md", "policy/PDP-CONTRACT.md",
        "MIRROR-SYNC.json",
    ]
    for rel in required:
        if not (r21 / rel).is_file():
            errors.append(f"R21_REQUIRED_MISSING:{rel}")
    if errors:
        return {
            "schema_version": 1, "kind": "AES_AMBP_R21_SELF_CHECK",
            "ok": False, "status": "FAIL_CLOSED", "errors": sorted(set(errors)),
            "claim_ceiling": CLAIM, "host_authenticity_verified": False,
        }

    # 1. History preservation and r20 validator.
    try:
        r20_tree, r20_count = _tree_digest(
            r20, {"MIRROR-SYNC.json", "R20-SELF-CHECK.json", "R20-NEGATIVE-TESTS.json"}
        )
        if r20_tree != R20_TREE_PIN or r20_count != 59:
            errors.append("R21_R20_TREE_MUTATED")
        if _sha(r20 / "sources.json") != R20_SOURCES_PIN:
            errors.append("R21_R20_SOURCES_MUTATED")
        if _read(r20 / "bundle/bundle.json").get("bundle_digest") != R20_BUNDLE_PIN:
            errors.append("R21_R20_BUNDLE_PIN_MISMATCH")
        if _read(r20 / "full_scope/scope.json").get("contract_digest") != R20_SCOPE_PIN:
            errors.append("R21_R20_SCOPE_PIN_MISMATCH")
        v20 = _load_module("validate_r20_for_r21", r20 / "validation/validate_r20.py")
        r20_res = v20.validate(repo)
        if r20_res.get("ok") is not True:
            errors.extend("R21_R20_VALIDATOR:" + e for e in (r20_res.get("errors") or [])[:5])
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_R20_VALIDATION_EXCEPTION:{type(exc).__name__}:{exc}")

    # 2. Mirror sync digest and basic status.
    tree, count = _tree_digest(r21, EXCLUDED_TREE)
    mirror = {}
    try:
        mirror = _read(r21 / "MIRROR-SYNC.json")
        if mirror.get("r21_tree_digest") != tree or mirror.get("r21_tree_file_count") != count:
            errors.append("R21_MIRROR_TREE_MISMATCH")
        if mirror.get("revision") != REV or mirror.get("claim_ceiling") != CLAIM:
            errors.append("R21_MIRROR_REVISION_OR_CEILING_INVALID")
        if mirror.get("r21_revision_bumped") is True or mirror.get("runtime_version_bumped") is True:
            errors.append("R21_MIRROR_OVERCLAIM")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_MIRROR_INVALID:{type(exc).__name__}")

    # 3. Authority/raw turn and no pending Owner list.
    try:
        auth_text = (r21 / "OWNER-AUTHORIZATION-2026-12-27.md").read_text(encoding="utf-8")
        for token in ("Owner 預授權", "不建立待 Owner 裁決清單", "主用", "可執行施工", "TEST_ENV_ONLY"):
            if token not in auth_text:
                errors.append(f"R21_AUTHORITY_TOKEN_MISSING:{token}")
        raw_text = (r21 / "evidence/RAW-OWNER-TURN-2026-12-27.txt").read_text(encoding="utf-8")
        if "整合研究與報告" not in raw_text or "全量新版可執行 AMBP" not in raw_text:
            errors.append("R21_RAW_OWNER_TURN_INVALID")
    except Exception:  # noqa: BLE001
        errors.append("R21_AUTHORITY_OR_RAW_TURN_UNREADABLE")

    # 4. Sources and counts.
    try:
        src = _read(r21 / "sources.json")
    except Exception:
        return {
            "schema_version": 1, "kind": "AES_AMBP_R21_SELF_CHECK",
            "ok": False, "status": "FAIL_CLOSED",
            "errors": sorted(set(errors + ["R21_SOURCES_INVALID"])),
            "claim_ceiling": CLAIM, "host_authenticity_verified": False,
        }
    reqs = src.get("requirements") or []
    acs = src.get("acceptance_cases") or []
    dag_src = src.get("dag") or []
    if src.get("revision") != REV or src.get("mission_id") != "AES":
        errors.append("R21_REVISION_OR_MISSION_MISMATCH")
    if src.get("base_ref") != "bundle-digest:" + R20_BUNDLE_PIN:
        errors.append("R21_BASE_REF_MISMATCH")
    if src.get("acceptance_ref") != "AMBP/r21/acceptance/cases.tsv":
        errors.append("R21_ACCEPTANCE_REF_MISMATCH")
    if not (len(reqs) == 183 and len(acs) == 387 and len(dag_src) == 288):
        errors.append("R21_SOURCE_COUNT_MISMATCH")
    req_ids = [r.get("id") for r in reqs]
    expected_reqs = [f"REQ-AES-{i:03d}" for i in range(1, 184)]
    if req_ids != expected_reqs:
        errors.append("R21_REQUIREMENT_IDS_INVALID")
    ac_ids = [a.get("id") for a in acs]
    expected_acs = [f"AC-AES-{i:02d}" for i in range(1, 388)]
    if ac_ids != expected_acs:
        errors.append("R21_SOURCE_ACCEPTANCE_IDS_INVALID")
    task_ids_src = [t.get("task_id") for t in dag_src]
    if task_ids_src != [f"T{i:02d}" for i in range(1, 289)]:
        errors.append("R21_SOURCE_DAG_IDS_INVALID")
    # winner status of r20 carried cases and new cases.
    if any(a.get("status") != "PASS_TESTED" for a in acs[:315]):
        errors.append("R21_INHERITED_AC_NOT_PASS_TESTED")
    if any(a.get("status") != "ADMITTED_FOR_CONSTRUCTION" for a in acs[315:]):
        errors.append("R21_NEW_AC_NOT_ADMITTED_FOR_CONSTRUCTION")
    # new requirement -> 3 AC mapping.
    for i in range(160, 184):
        rid = f"REQ-AES-{i:03d}"
        linked = [a.get("id") for a in acs if a.get("requirement") == rid]
        if len(linked) != 3:
            errors.append(f"R21_REQUIREMENT_AC_COUNT_INVALID:{rid}")
            break
        if any(a.get("status") != "ADMITTED_FOR_CONSTRUCTION" for a in acs if a.get("requirement") == rid):
            errors.append(f"R21_REQUIREMENT_AC_STATUS_INVALID:{rid}")
            break

    # 5. TSV parity + DAG validity.
    try:
        dag_rows = _rows(r21 / "dag.tsv")
        if len(dag_rows) != 288 or [r.get("task_id") for r in dag_rows] != [f"T{i:02d}" for i in range(1, 289)]:
            errors.append("R21_DAG_TSV_COUNT_OR_IDS_INVALID")
        src_dag_by = {r.get("task_id"): r for r in dag_src}
        dag_by: dict[str, list[str]] = {}
        for row in dag_rows:
            tid = row.get("task_id")
            deps = [d for d in str(row.get("depends_on") or "").replace(",", ";").split(";") if d]
            dag_by[tid] = deps
            s = src_dag_by.get(tid) or {}
            for key in ("task_id", "depends_on", "owner_repo", "owner", "write_scope",
                        "expected", "acceptance", "rollback"):
                if str(row.get(key, "")) != str(s.get(key, "")):
                    errors.append(f"R21_DAG_SOURCE_MISMATCH:{tid}:{key}")
                    break
        for tid, deps in dag_by.items():
            if any(d not in dag_by for d in deps):
                errors.append(f"R21_DAG_UNKNOWN_DEP:{tid}")
        visiting, visited = set(), set()
        cycle = [False]

        def dfs(node: str) -> None:
            if node in visiting:
                cycle[0] = True
                return
            if node in visited:
                return
            visiting.add(node)
            for d in dag_by.get(node, []):
                dfs(d)
            visiting.remove(node)
            visited.add(node)

        for n in dag_by:
            dfs(n)
        if cycle[0]:
            errors.append("R21_DAG_CYCLE")
        expected_final_deps = [f"T{i}" for i in range(282, 288)]
        if dag_by.get("T288") != expected_final_deps:
            errors.append("R21_FINAL_TASK_GATE_DEPENDENCY_INVALID")
        gate_union: set[str] = set()
        for tid in expected_final_deps:
            gate_union.update(dag_by.get(tid, []))
        if not {f"T{i}" for i in range(239, 282)}.issubset(gate_union):
            errors.append("R21_NOT_ALL_WPS_GATED")
        # 43 source WP tasks must exist.
        if not {f"T{i}" for i in range(239, 282)}.issubset(set(dag_by)):
            errors.append("R21_WP_TASK_SET_INCOMPLETE")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_DAG_PARSE_EXCEPTION:{type(exc).__name__}")
        dag_rows, dag_by = [], {}

    # 6. Workstreams, traceability, acceptance.
    try:
        case_rows = _rows(r21 / "acceptance/cases.tsv")
        if len(case_rows) != 387 or [r.get("case_id") for r in case_rows] != expected_acs:
            errors.append("R21_CASES_TSV_INVALID")
        if any(r.get("status") != "PASS_TESTED" for r in case_rows[:315]):
            errors.append("R21_CASES_INHERITED_STATUS_INVALID")
        if any(r.get("status") != "ADMITTED_FOR_CONSTRUCTION" for r in case_rows[315:]):
            errors.append("R21_CASES_NEW_STATUS_INVALID")
        trace_rows = _rows(r21 / "TRACEABILITY.tsv")
        if len(trace_rows) != 183 or [r.get("requirement") for r in trace_rows] != expected_reqs:
            errors.append("R21_TRACEABILITY_INVALID")
        for row in trace_rows[159:]:
            rid = row.get("requirement")
            acs_for = [a.get("id") for a in acs if a.get("requirement") == rid]
            if set(str(row.get("acceptance_cases") or "").split(",")) != set(acs_for):
                errors.append(f"R21_TRACE_AC_MISMATCH:{rid}")
                break
        ws_rows = _rows(r21 / "WORKSTREAMS.tsv")
        if len(ws_rows) != 113 or [r.get("id") for r in ws_rows[89:]] != [f"R21-{i:02d}" for i in range(1, 25)]:
            errors.append("R21_WORKSTREAMS_INVALID")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_TSV_PARSE_EXCEPTION:{type(exc).__name__}")

    # 7. 43 WP/CR/gates coverage / no shrink.
    try:
        wp_rows = _rows(r21 / "governance/WP-COVERAGE.tsv")
        cr_rows = _rows(r21 / "governance/CR-REGISTER.tsv")
        gate_rows = _rows(r21 / "governance/GATE-TASKS.tsv")
        if len(wp_rows) != 43 or [r.get("source_wp") for r in wp_rows] != ALL_WPS:
            errors.append("R21_WP_COVERAGE_INVALID")
        if len(cr_rows) != 43 or [r.get("source_wp") for r in cr_rows] != ALL_WPS:
            errors.append("R21_CR_COVERAGE_INVALID")
        if [r.get("cr_id") for r in cr_rows] != [f"CR-R21-{i:03d}" for i in range(1, 44)]:
            errors.append("R21_CR_IDS_INVALID")
        for r in wp_rows:
            if r.get("status") != "ADMITTED_FOR_CONSTRUCTION" \
                    or r.get("implementation_status") != "NOT_STARTED" \
                    or r.get("owner_decision_required") != "false":
                errors.append(f"R21_WP_STATUS_OR_DECISION_INVALID:{r.get('source_wp')}")
                break
        for r in cr_rows:
            if r.get("status") != "ADMITTED_FOR_CONSTRUCTION" \
                    or r.get("implementation_status") != "NOT_STARTED" \
                    or r.get("owner_decision_required") != "false":
                errors.append(f"R21_CR_STATUS_OR_DECISION_INVALID:{r.get('cr_id')}")
                break
        if [r.get("task_id") for r in wp_rows] != [f"T{i}" for i in range(239, 282)]:
            errors.append("R21_WP_TASK_MAPPING_INVALID")
        if len(gate_rows) != 7:
            errors.append("R21_GATE_TASK_ROWS_INVALID")
        if [r.get("task_id") for r in gate_rows] != [f"T{i}" for i in range(282, 289)]:
            errors.append("R21_GATE_TASK_IDS_INVALID")
        if [r.get("kind") for r in gate_rows] != GATE_IDS + ["FINAL-FULL-CLOSE"]:
            errors.append("R21_GATE_KINDS_INVALID")
        if any(r.get("status") != "ADMITTED_FOR_CONSTRUCTION"
               or r.get("implementation_status") != "NOT_STARTED" for r in gate_rows):
            errors.append("R21_GATE_TASK_STATUS_INVALID")
        for r in wp_rows:
            if r.get("source_research") == "policy_pack":
                if "WP-PP" not in str(r.get("source_wp")):
                    errors.append("R21_POLICY_WP_LABEL_INVALID")
                    break
                if int(str(r.get("task_id"))[1:]) < 268:
                    errors.append("R21_POLICY_TASK_RANGE_INVALID")
                    break
        contract = _read(r21 / "full_scope/FULL-IMPLEMENTATION-CONTRACT.json")
        if contract.get("full_quantity_required") is not True \
                or contract.get("scope_reduction_allowed") is not False \
                or contract.get("partial_acceptance_allowed") is not False:
            errors.append("R21_FULL_IMPLEMENTATION_FLAGS_INVALID")
        if contract.get("required_wp_ids") != ALL_WPS:
            errors.append("R21_FULL_IMPLEMENTATION_WP_SET_INVALID")
        if contract.get("required_r21_task_ids") != [f"T{i}" for i in range(239, 282)]:
            errors.append("R21_FULL_IMPLEMENTATION_TASK_SET_INVALID")
        if contract.get("required_gate_task_ids") != [f"T{i}" for i in range(282, 288)]:
            errors.append("R21_FULL_IMPLEMENTATION_GATE_SET_INVALID")
        if contract.get("final_task_id") != "T288":
            errors.append("R21_FINAL_TASK_ID_INVALID")
        if contract.get("owner_decision_required") is not False \
                or contract.get("pending_owner_decisions") != []:
            errors.append("R21_PENDING_OWNER_DECISION_PRESENT")
        pred = contract.get("completion_predicate") or {}
        if pred.get("all_43_wps_status") != "IMPLEMENTED_TESTED" \
                or pred.get("all_six_gates_pass") is not True \
                or pred.get("fresh_independent_review_blocking") != 0:
            errors.append("R21_COMPLETION_PREDICATE_INVALID")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_GOVERNANCE_PARSE_EXCEPTION:{type(exc).__name__}")
        wp_rows, cr_rows = [], []

    # 8. Decision records / conflicts / no pending.
    try:
        decisions = _read(r21 / "governance/R21-DECISION-RECORDS.json")
        if decisions.get("pending_owner_decisions") != [] \
                or decisions.get("owner_decision_required_count") != 0:
            errors.append("R21_DECISION_PENDING_OWNER_INVALID")
        if set((decisions.get("d1_d6") or {})) != {f"D{i}" for i in range(1, 7)}:
            errors.append("R21_D1_D6_SET_INVALID")
        for row in (decisions.get("d1_d6") or {}).values():
            if not str(row.get("status") or "").startswith("ADOPTED_"):
                errors.append("R21_D1_D6_NOT_ADOPTED")
                break
        conflicts = decisions.get("conflicts") or []
        if [c.get("conflict_id") for c in conflicts] != [f"C-{i:02d}" for i in range(1, 17)]:
            errors.append("R21_CONFLICT_SET_INVALID")
        if any(c.get("status") != "ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION"
               or c.get("owner_contact_required") is not False for c in conflicts):
            errors.append("R21_CONFLICT_NOT_AI_ADOPTED")
        if decisions.get("errata_count") != 12 or decisions.get("root_cause_count") != 11:
            errors.append("R21_RCA_COUNTS_INVALID")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_DECISIONS_INVALID:{type(exc).__name__}")

    # 9. Policy pack schema/digest/counts/null thresholds.
    policy_digest = None
    try:
        pack = _read(r21 / "policy/policy_pack.v1.0.admitted.json")
        schema = _read(r21 / "policy/policy_pack.schema.json")
        try:
            import jsonschema  # type: ignore
            jsonschema.validate(pack, schema)
        except ImportError:
            errors.append("R21_POLICY_SCHEMA_VALIDATOR_MISSING")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"R21_POLICY_SCHEMA_INVALID:{type(exc).__name__}")
        if pack.get("status") != "ADMITTED_PRIMARY_POLICY_PACK_R21" \
                or pack.get("effective") is not True or pack.get("policy_version") != "1.0.0":
            errors.append("R21_POLICY_STATUS_OR_VERSION_INVALID")
        if len(pack.get("decision_classes") or []) != 14 \
                or len(pack.get("forbid_list") or []) != 14 \
                or len((pack.get("escalation") or {}).get("exception_classes") or {}) != 4 \
                or len(pack.get("terminology_map") or []) != 18:
            errors.append("R21_POLICY_COUNTS_INVALID")
        if set((pack.get("escalation") or {}).get("exception_classes") or {}) != {
                "INTENT_CONFLICT", "IRREVERSIBLE_ACTION", "BUDGET_OVERRUN", "POLICY_NOT_COVERED"}:
            errors.append("R21_POLICY_EXCEPTION_CLASSES_INVALID")
        if (pack.get("owner_model") or {}).get("owner_count") != 1:
            errors.append("R21_POLICY_OWNER_COUNT_INVALID")
        hard_caps = (pack.get("budget_model") or {}).get("hard_caps") or {}
        if not hard_caps or any(v is not None for pair in hard_caps.values()
                                if isinstance(pair, dict) for v in pair.values()):
            errors.append("R21_POLICY_HARD_CAPS_NOT_NULL")
        if (pack.get("budget_model") or {}).get("calibration", {}).get("values_adopted") is not False:
            errors.append("R21_POLICY_CALIBRATION_OVERCLAIM")
        policy_digest = _digest(pack)
        adm = _read(r21 / "evidence/R21-POLICY-ADMISSION.json")
        if adm.get("policy_pack_digest") != policy_digest \
                or adm.get("policy_raw_sha256") != _sha(r21 / "policy/policy_pack.v1.0.admitted.json"):
            errors.append("R21_POLICY_ADMISSION_DIGEST_MISMATCH")
        if adm.get("owner_decision_required") is not False \
                or adm.get("pending_owner_decisions") != []:
            errors.append("R21_POLICY_OWNER_DECISION_INVALID")
        cross = _rows(r21 / "policy/POLICY-CROSSWALK.tsv")
        if len(cross) != 14 or [r.get("policy_wp") for r in cross] != POLICY_WPS:
            errors.append("R21_POLICY_CROSSWALK_INVALID")
        for r in cross:
            if not set(str(r.get("convergence_wps") or "").split(";")).issubset(set(CONV_WPS)):
                errors.append(f"R21_POLICY_CROSSWALK_UNKNOWN_CONVERGENCE:{r.get('policy_wp')}")
                break
            if any(int(str(t)[1:]) not in range(239, 268)
                   for t in str(r.get("convergence_tasks") or "").split(";") if t):
                errors.append(f"R21_POLICY_CROSSWALK_TASK_INVALID:{r.get('policy_wp')}")
                break
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_POLICY_INVALID:{type(exc).__name__}")

    # 10. Tool registry coverage / anti-degradation.
    try:
        r20_reg = _read(r20 / "TOOLCHAIN-REGISTRY.json")
        r21_reg = _read(r21 / "TOOLCHAIN-REGISTRY.json")
        old_tools = r20_reg.get("tools") or []
        new_tools = r21_reg.get("tools") or []
        old_by = {t.get("id"): t for t in old_tools}
        new_by = {t.get("id"): t for t in new_tools}
        if len(old_tools) != 229 or r21_reg.get("tool_count") != len(new_tools) or len(new_tools) < 234:
            errors.append("R21_TOOL_COUNT_INVALID")
        if len(new_by) != len(new_tools) or len(old_by) != len(old_tools):
            errors.append("R21_TOOL_ID_DUPLICATE")
        for tid, old in old_by.items():
            cur = new_by.get(tid)
            if cur is None:
                errors.append(f"R21_TOOL_REMOVED:{tid}")
                break
            if cur.get("disposition") != old.get("disposition"):
                errors.append(f"R21_TOOL_DOWNGRADED_OR_CHANGED:{tid}")
                break
        for tid in ("policy-opa", "policy-cedar", "policy-cedarpy", "policy-openfga", "policy-gatekeeper"):
            if tid not in new_by:
                errors.append(f"R21_POLICY_TOOL_MISSING:{tid}")
        if new_by.get("policy-opa", {}).get("disposition") != "SUPPORT_ONLY" \
                or new_by.get("policy-cedar", {}).get("disposition") != "SUPPORT_ONLY" \
                or new_by.get("policy-cedarpy", {}).get("disposition") != "SUPPORT_ONLY" \
                or new_by.get("policy-openfga", {}).get("disposition") != "CANDIDATE_EVAL" \
                or new_by.get("policy-gatekeeper", {}).get("disposition") != "CANDIDATE_EVAL":
            errors.append("R21_POLICY_TOOL_DISPOSITION_INVALID")
        for t in new_tools:
            for k in ("id", "name", "category", "disposition", "consumer", "required_by",
                      "anti_degradation_rule"):
                if not str(t.get(k) or "").strip():
                    errors.append(f"R21_TOOL_FIELD_MISSING:{t.get('id')}:{k}")
                    break
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_TOOL_REGISTRY_INVALID:{type(exc).__name__}")
        new_tools, r21_reg = [], {}

    # 11. Intent ledger + bundle.
    ledger_digest = None
    bundle_digest = None
    try:
        from aes import intent_binding_v1
        from aes.paases_bridge import verify_bundle
        ledger_path = r21 / "evidence/INTENT-LEDGER.json"
        ledger = _read(ledger_path)
        pins, ev = intent_binding_v1.resolve_intent_trust_context(
            ledger_path=ledger_path, root=repo
        )
        ival = intent_binding_v1.validate_intent_ledger(
            ledger, trusted_pins=pins, evidence_root=ev
        )
        ledger_digest = ival["ledger_digest"]
        if ledger_digest != (src.get("intent_ledger") or {}).get("ledger_digest"):
            errors.append("R21_SOURCE_INTENT_LEDGER_DIGEST_MISMATCH")
        if ival.get("active_atom_ids") != ["A-R21-1"]:
            errors.append("R21_INTENT_ACTIVE_ATOM_SET_INVALID")
        brec = verify_bundle(r21 / "bundle", require_open=True)
        bundle_digest = brec.get("bundle_digest")
        from pa_ases import compiler_v1
        cv = compiler_v1.validate_bundle_v1(
            r21 / "bundle", require_intent=True, ledger=ledger,
            trusted_pins=pins, evidence_root=ev,
        )
        if cv.get("ok") is not True or cv.get("intent_status") != "VERIFIED_INTENT_BOUND":
            errors.append("R21_COMPILER_V1_INTENT_NOT_BOUND")
        if cv.get("dag_tasks") != 288 or cv.get("member_count") != 6:
            errors.append("R21_BUNDLE_COMPILER_COUNTS_INVALID")
        brep = _read(r21 / "evidence/R21-BUNDLE-RECEIPT.json")
        if brep.get("bundle_digest") != bundle_digest \
                or brep.get("intent_ledger_digest") != ledger_digest \
                or brep.get("bridge_ok") is not True or brep.get("compiler_ok") is not True:
            errors.append("R21_BUNDLE_RECEIPT_MISMATCH")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_BUNDLE_OR_INTENT_EXCEPTION:{type(exc).__name__}:{exc}")

    # 12. Scope/oracle.
    scope_digest = oracle_digest = None
    try:
        from aes import full_scope
        scope = _read(r21 / "full_scope/scope.json")
        oracle = _read(r21 / "full_scope/oracle-lock.json")
        serr = full_scope.validate_scope_contract(scope)
        oerr = full_scope.validate_oracle_lock(oracle, scope)
        errors.extend("R21_SCOPE:" + e for e in serr)
        errors.extend("R21_ORACLE:" + e for e in oerr)
        scope_digest = full_scope.scope_digest(scope)
        oracle_digest = full_scope.oracle_digest(oracle)
        if scope.get("scope_revision") != 21 or scope.get("committed_outcome_count") != 183:
            errors.append("R21_SCOPE_REVISION_OR_COUNT_INVALID")
        if len(scope.get("outcomes") or []) != 24 or len(scope.get("inherited_outcomes") or []) != 159:
            errors.append("R21_SCOPE_OUTCOME_SPLIT_INVALID")
        if scope.get("source_manifest_sha256") != _sha(r21 / "sources.json"):
            errors.append("R21_SCOPE_SOURCE_SHA_MISMATCH")
        if scope.get("owner_authority_sha256") != _sha(r21 / "OWNER-AUTHORIZATION-2026-12-27.md"):
            errors.append("R21_SCOPE_AUTHORITY_SHA_MISMATCH")
        if scope.get("intent_ledger_digest") != ledger_digest:
            errors.append("R21_SCOPE_INTENT_LEDGER_MISMATCH")
        if scope.get("intent_projection_id") != "P-R21-GOAL" \
                or scope.get("intent_active_atoms") != ["A-R21-1"]:
            errors.append("R21_SCOPE_INTENT_PROJECTION_INVALID")
        if len(oracle.get("cases") or []) != 72:
            errors.append("R21_ORACLE_CASE_COUNT_INVALID")
        if {c.get("id") for c in oracle.get("cases") or []} != {f"AC-AES-{i}" for i in range(316, 388)}:
            errors.append("R21_ORACLE_CASE_SET_INVALID")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_SCOPE_ORACLE_EXCEPTION:{type(exc).__name__}:{exc}")

    # 13. Source manifest.
    try:
        sm = _read(r21 / "evidence/R21-SOURCE-MANIFEST.json")
        sources_rows = sm.get("sources") or []
        if len(sources_rows) != 31 or sm.get("count") != 31:
            errors.append("R21_SOURCE_MANIFEST_COUNT_INVALID")
        for row in sources_rows:
            rel = str(row.get("path") or "")
            p = r21 / rel.removeprefix("AMBP/r21/")
            if not rel.startswith("AMBP/r21/") or not p.is_file() \
                    or _sha(p) != row.get("sha256") or p.stat().st_size != row.get("bytes") \
                    or not str(row.get("original_ref") or "").strip():
                errors.append(f"R21_SOURCE_MANIFEST_ROW_INVALID:{rel}")
                break
        # Reverse map: all 43 WPs and 24 new requirements appear in WP/CR/coverage.
        if len(wp_rows) != 43 or [r.get("source_wp") for r in wp_rows] != ALL_WPS:
            errors.append("R21_SOURCE_REVERSE_WP_MAP_INVALID")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_SOURCE_MANIFEST_INVALID:{type(exc).__name__}")

    # 14. Audit/gap register.
    try:
        audit = (r21 / "evidence/R21-AUDIT-REPORT.md").read_text(encoding="utf-8")
        for axis in AUDIT_AXES:
            if axis not in audit:
                errors.append(f"R21_AUDIT_AXIS_MISSING:{axis}")
        gap = _read(r21 / "evidence/R21-GAP-REGISTER.json")
        if gap.get("blocking_for_ambp") != []:
            errors.append("R21_GAP_BLOCKING_AMBP")
        if not gap.get("downstream_implementation_gaps"):
            errors.append("R21_GAP_DOWNSTREAM_MISSING")
        if not any(g.get("status") == "NOT_STARTED" for g in gap.get("downstream_implementation_gaps") or []):
            errors.append("R21_GAP_NOT_STARTED_NOT_RECORDED")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_AUDIT_OR_GAP_INVALID:{type(exc).__name__}")

    # 15. Runtime version/history claim boundary.
    try:
        init_text = (repo / "src/aes/__init__.py").read_text(encoding="utf-8")
        if '__version__ = "1.1.2"' not in init_text \
                or 'AMBP_REVISION = "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"' not in init_text:
            errors.append("R21_RUNTIME_VERSION_OR_AMBP_REVISION_BUMPED")
        lock = _read(repo / "core/AES.lock.json")
        if lock.get("host_authenticity_verified") is not False \
                or lock.get("claim_boundaries", {}).get("local_evidence_scope") != "TEST_ENV_ONLY":
            errors.append("R21_CLAIM_CEILING_MISMATCH")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_RUNTIME_CLAIM_CHECK_EXCEPTION:{type(exc).__name__}")

    # 16. Closure receipt match.
    try:
        closure = _read(r21 / "evidence/R21-CLOSURE-RECEIPT.json")
        expect = {
            "revision": REV, "parent_revision": PARENT_REV, "status": STATUS,
            "claim_ceiling": CLAIM, "host_authenticity_verified": False,
            "carried_requirements": 159, "carried_dag": 238, "carried_acceptance": 315,
            "new_requirements": 24, "new_dag": 50, "new_acceptance": 72,
            "requirements": 183, "dag": 288, "acceptance": 387,
            "source_wp_count": 43, "convergence_wp_count": 29, "policy_wp_count": 14,
            "all_wps_admitted_not_started": True, "full_quantity_required": True,
            "scope_reduction_allowed": False, "owner_decision_required_count": 0,
            "pending_owner_decisions": [], "r20_tree_digest": R20_TREE_PIN,
            "r20_sources_sha256": R20_SOURCES_PIN, "r20_bundle_digest": R20_BUNDLE_PIN,
            "r21_bundle_digest": bundle_digest, "intent_ledger_digest": ledger_digest,
            "policy_pack_digest": policy_digest, "scope_digest": scope_digest,
            "oracle_digest": oracle_digest, "tool_count": len(new_tools),
            "sources_sha256": _sha(r21 / "sources.json"),
            "runtime_version_bumped": False, "owner_count": 1,
            "canonical_writer": "Main", "new_runtimes": 0, "new_schedulers": 0,
            "new_daemons": 0, "new_registries": 0,
        }
        for key, expected in expect.items():
            if closure.get(key) != expected:
                errors.append(f"R21_CLOSURE_MISMATCH:{key}")
        if mirror.get("bundle_digest") != bundle_digest \
                or mirror.get("scope_digest") != scope_digest \
                or mirror.get("oracle_digest") != oracle_digest \
                or mirror.get("policy_pack_digest") != policy_digest:
            errors.append("R21_MIRROR_DIGEST_BINDING_MISMATCH")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_CLOSURE_PARSE_EXCEPTION:{type(exc).__name__}")

    errors = sorted(set(errors))
    out = {
        "schema_version": 1,
        "kind": "AES_AMBP_R21_SELF_CHECK",
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "revision": REV,
        "counts": {
            "requirements": len(reqs), "dag": len(dag_rows),
            "acceptance": len(acs), "trace": len(_rows(r21 / "TRACEABILITY.tsv"))
            if (r21 / "TRACEABILITY.tsv").is_file() else 0,
            "source_wps": len(ALL_WPS), "convergence_wps": len(CONV_WPS),
            "policy_wps": len(POLICY_WPS), "tools": len(new_tools),
            "new_requirements": 24, "new_dag": 50, "new_acceptance": 72,
        },
        "r21_tree_digest": tree,
        "r21_tree_file_count": count,
        "r20_tree_digest": R20_TREE_PIN,
        "r20_sources_sha256": R20_SOURCES_PIN,
        "r21_bundle_digest": bundle_digest,
        "intent_ledger_digest": ledger_digest,
        "policy_pack_digest": policy_digest,
        "scope_digest": scope_digest,
        "oracle_digest": oracle_digest,
        "errors": errors,
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "runtime_version_carried": "1.1.2",
        "runtime_version_bumped": False,
    }
    out["receipt_digest"] = _digest(out)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(DEFAULT_REPO))
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    res = validate(args.root)
    if args.out:
        p = Path(args.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                     encoding="utf-8", newline="\n")
    print(json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
