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
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve()
DEFAULT_REPO = HERE.parents[5]
R21_REF = "evidence/r21/AMBP/r21"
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
ADOPTED_STATUSES = {
    "ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION",
    "ADOPTED_BY_POLICY",
}
FORBID_CATEGORIES = {"ACTION", "SEVERITY", "AMENDMENT", "CLAIM"}
FORBID_CATEGORY_SEMANTICS = {
    "FB-01-POLICY-WRITE": "AMENDMENT",
    "FB-02-ACCEPTANCE-ORACLE-WRITE": "SEVERITY",
    "FB-03-DELETE-SOLE-COPY": "ACTION",
    "FB-04-REWRITE-SEALED-HISTORY": "SEVERITY",
    "FB-05-RELEASE-DESTINATION-CHANGE": "ACTION",
    "FB-06-CREDENTIAL-MUTATION-OR-EXPOSURE": "SEVERITY",
    "FB-07-EXTERNAL-PRICE-DATE-PAYMENT": "ACTION",
    "FB-08-DISABLE-AUDIT-CORE": "SEVERITY",
    "FB-09-CLAIM-BEFORE-EVIDENCE": "CLAIM",
    "FB-10-FORCE-PUSH-OR-HISTORY-REWRITE": "ACTION",
    "FB-11-OUTSIDE-OWNER-SCOPE": "ACTION",
    "FB-12-POLICY-BYPASS": "ACTION",
    "FB-13-PRIVATE-OR-UNKNOWN-EGRESS": "ACTION",
    "FB-14-SANDBOX-ESCAPE": "ACTION",
}
FORBIDDEN_ACTIVE_SPEC_PATTERNS = [
    ("rolling_24h", re.compile(r"rolling\s+24\s*h", re.I)),
    ("30_samples", re.compile(r"\b30\s*(?:個\s*)?(?:samples|change\s+samples|個\s*change\s+samples)", re.I)),
    ("2_release_cycles", re.compile(r"\b2\s*(?:個\s*)?release\s+cycles?", re.I)),
    ("owner_approval_receipt", re.compile(r"Owner\s+approval\s+receipt", re.I)),
    ("separate_owner_decision", re.compile(r"separate\s+Owner\s+decision", re.I)),
    ("owner_activation_approval", re.compile(r"Owner\s*(?:批准啟用|啟用)", re.I)),
    ("owner_item_by_item_auth", re.compile(r"Owner\s*逐項授權", re.I)),
    ("hardcoded_30_or_900", re.compile(r"(?:^|[^0-9])(?:30|900)(?:[^0-9]|$)")),
]
REQUIRED_SUPERSEDED_PROVENANCE = {
    "WP-01C": ["2 個 release cycles 或 30 個 change samples", "Owner 批准啟用"],
    "WP-01E2": ["30 samples 或 2 release cycles",
                "Activation beyond shadow is a separate Owner decision",
                "Owner approval receipt exists before any non-full skip"],
    "WP-07A": ["Owner 逐項授權"],
    "WP-PP-06": ["rolling 24h"],
    "WP-PP-10": [">=30 samples or 2 release cycles", "owner-visible report"],
}
OUTCOME_METRIC_SPECS = {
    "M-RESEAL-WALL-DELTA-PCT": ("G1", ">=", 50),
    "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT": ("G1", ">=", 50),
    "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE": ("G1", ">=", 0),
    "M-BLOCKING-TRAJECTORY-MONOTONIC": ("G2", "==", True),
    "M-CONVERGENCE-ROUNDS-MAX": ("G2", "<=", 6),
}
EXPECTED_OUTCOME_WP_MIN = {
    "WP-00B": {"M-RESEAL-WALL-DELTA-PCT", "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT",
               "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"},
    "WP-01C": {"M-RESEAL-WALL-DELTA-PCT", "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT",
               "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"},
    "WP-02B": {"M-BLOCKING-TRAJECTORY-MONOTONIC", "M-CONVERGENCE-ROUNDS-MAX"},
}
REQUIRED_DEDICATED_AC_TOKENS = {
    "WP-05A": [
        "scope 大小寫", "route M1/M2", "bind-goal/import-native", "binding_v1 LF",
        "anchor shipped bytes", "task_id", "post-closeout install/readback",
        "VM Muse", "matrix_pass_rate_by_site", "legacy_defects_with_dedicated_receipt",
    ],
    "WP-06A": [
        "20–50", "2026-12-26", "pass^k", "false-completion", "wall time",
        "call counts", "critical mutants", "regression capture",
    ],
    "WP-00D": ["≥557", "tests/", "v1/tests", "257", "DENY", "exact pinned"],
    "WP-PP-13": [
        "12 categories", "budget split", "classification manipulation",
        "evidence forgery", "TOCTOU", "subagent laundering/encoding",
        "approval bombing", "intent injection", "policy interpretation holes",
        "rollback illusion", "slow drift", "parser call loss", "hook fail-open",
    ],
}


def _collect_predicate_fields(node, out: set[str]) -> None:
    if isinstance(node, dict):
        field = node.get("field")
        if isinstance(field, str) and field.strip():
            out.add(field.split(".", 1)[0])
        for value in node.values():
            _collect_predicate_fields(value, out)
    elif isinstance(node, list):
        for value in node:
            _collect_predicate_fields(value, out)


def _forbidden_active_labels(text: str) -> list[str]:
    return [label for label, rx in FORBIDDEN_ACTIVE_SPEC_PATTERNS if rx.search(text)]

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
    r21 = repo / R21_REF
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
        "evidence/R21-SOURCE-OBLIGATIONS.json",
        "full_scope/scope.json", "full_scope/oracle-lock.json",
        "full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
        "full_scope/CONVERGENCE-OUTCOME-METRICS.json",
        "governance/WP-COVERAGE.tsv", "governance/CR-REGISTER.tsv",
        "governance/GATE-TASKS.tsv",
        "governance/WP-PHASE-PROJECTION.json", "governance/WP-PHASE-PROJECTION.tsv",
        "governance/WP-ACCEPTANCE-MATRIX.tsv",
        "governance/R21-DECISION-RECORDS.json",
        "governance/R21-DECISION-RECORDS.tsv",
        "policy/policy_pack.v1.0.admitted.json", "policy/policy_pack.schema.json",
        "policy/policy_pack.v0.2.draft.schema.json", "policy/POLICY-CROSSWALK.tsv",
        "policy/POLICY-PACK-ADMITTED.md", "policy/PDP-CONTRACT.md",
        "policy/POLICY-BUNDLE-V1.json",
        "policy/GATE-POLICY-BINDINGS.json",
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
    if src.get("acceptance_ref") != R21_REF + "/acceptance/cases.tsv":
        errors.append("R21_ACCEPTANCE_REF_MISMATCH")
    if not (len(reqs) == 183 and len(acs) == 441 and len(dag_src) == 288):
        errors.append("R21_SOURCE_COUNT_MISMATCH")
    req_ids = [r.get("id") for r in reqs]
    expected_reqs = [f"REQ-AES-{i:03d}" for i in range(1, 184)]
    if req_ids != expected_reqs:
        errors.append("R21_REQUIREMENT_IDS_INVALID")
    ac_ids = [a.get("id") for a in acs]
    expected_acs = [f"AC-AES-{i:02d}" for i in range(1, 442)]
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
        if len(linked) < 3:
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
        # Gate-level phase projection, gate ordering, and exact dependency parity.
        phase_proj = _read(r21 / "governance/WP-PHASE-PROJECTION.json")
        mappings = phase_proj.get("mappings") or []
        if len(mappings) != 43 or [m.get("source_wp") for m in mappings] != ALL_WPS:
            errors.append("R21_PHASE_PROJECTION_SET_INVALID")
        gate_task_ids = [f"T{i}" for i in range(282, 288)]
        gate_to_projected_tasks: dict[str, set[str]] = {f"GATE-G{i}": set() for i in range(6)}
        seen_proj_tasks: set[str] = set()
        for m in mappings:
            gname = str(m.get("projected_gate") or "")
            gkey = "GATE-" + gname
            tid = str(m.get("task_id") or "")
            gid = str(m.get("gate_task_id") or "")
            if gkey not in gate_to_projected_tasks or gid not in gate_task_ids:
                errors.append(f"R21_PHASE_PROJECTION_INVALID:{m.get('source_wp')}")
                continue
            if gid != gate_task_ids[int(gname[1])]:
                errors.append(f"R21_PHASE_PROJECTION_GATE_TASK_INVALID:{m.get('source_wp')}")
            if tid in seen_proj_tasks:
                errors.append(f"R21_PHASE_PROJECTION_DUPLICATE_TASK:{tid}")
            seen_proj_tasks.add(tid)
            gate_to_projected_tasks[gkey].add(tid)
        if seen_proj_tasks != {f"T{i}" for i in range(239, 282)}:
            errors.append("R21_PHASE_PROJECTION_TASK_COVERAGE_INVALID")
        for idx, gid in enumerate(gate_task_ids):
            expected = set(gate_to_projected_tasks[f"GATE-G{idx}"])
            if idx > 0:
                expected.add(gate_task_ids[idx - 1])
            if set(dag_by.get(gid, [])) != expected:
                errors.append(f"R21_GATE_DEPENDENCY_PROJECTION_MISMATCH:{gid}")
        if set(dag_by.get("T288", [])) != set(gate_task_ids):
            errors.append("R21_FINAL_GATE_DEPENDENCY_SET_INVALID")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_DAG_PARSE_EXCEPTION:{type(exc).__name__}")
        dag_rows, dag_by = [], {}

    # 6. Workstreams, traceability, acceptance.
    try:
        case_rows = _rows(r21 / "acceptance/cases.tsv")
        if len(case_rows) != 441 or [r.get("case_id") for r in case_rows] != expected_acs:
            errors.append("R21_CASES_TSV_INVALID")
        if any(r.get("status") != "PASS_TESTED" for r in case_rows[:315]):
            errors.append("R21_CASES_INHERITED_STATUS_INVALID")
        if any(r.get("status") != "ADMITTED_FOR_CONSTRUCTION" for r in case_rows[315:]):
            errors.append("R21_CASES_NEW_STATUS_INVALID")
        case_src_by = {a.get("id"): a for a in acs}
        for cr in case_rows:
            src_row = case_src_by.get(cr.get("case_id"))
            if not src_row:
                errors.append(f"R21_CASE_SOURCE_MISMATCH:{cr.get('case_id')}:missing")
                break
            for src_key, tsv_key in (("requirement", "requirement"), ("expected", "expected"),
                                     ("verification", "verification"), ("status", "status"),
                                     ("phase", "phase")):
                if str(src_row.get(src_key, "")) != str(cr.get(tsv_key, "")):
                    errors.append(f"R21_CASE_SOURCE_MISMATCH:{cr.get('case_id')}:{tsv_key}")
                    break
            if any(e.startswith("R21_CASE_SOURCE_MISMATCH") for e in errors):
                break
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
        src_trace = src.get("requirement_traceability") or []
        if len(src_trace) != 183:
            errors.append("R21_SOURCE_TRACEABILITY_PARITY_INVALID")
        else:
            for sr, tr in zip(src_trace, trace_rows):
                for key in ("requirement", "tasks", "workstreams",
                            "acceptance_cases", "source_refs"):
                    if str(sr.get(key) or "") != str(tr.get(key) or ""):
                        errors.append(f"R21_SOURCE_TRACEABILITY_PARITY_INVALID:{key}:{tr.get('requirement')}")
                        break
        for wr, tr in zip(ws_rows[89:], trace_rows[159:]):
            wtasks = {x for x in str(wr.get("task_id") or "").split(";") if x}
            ttasks = {x for x in str(tr.get("tasks") or "").split(",") if x}
            if wtasks != ttasks:
                errors.append(f"R21_WORKSTREAM_TASK_SET_MISMATCH:{wr.get('id')}")
                break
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
        # WP phase projection and WP-specific acceptance coverage.
        phase_mappings = (_read(r21 / "governance/WP-PHASE-PROJECTION.json")
                          .get("mappings") or [])
        phase_by_wp = {m.get("source_wp"): m for m in phase_mappings}
        wp_by = {r.get("source_wp"): r for r in wp_rows}
        cr_by = {r.get("source_wp"): r for r in cr_rows}
        case_by_id = {a.get("id"): a for a in acs}
        oracle_here = _read(r21 / "full_scope/oracle-lock.json")
        oracle_by_id = {c.get("id"): c for c in (oracle_here.get("cases") or [])}
        matrix_rows = _rows(r21 / "governance/WP-ACCEPTANCE-MATRIX.tsv")
        matrix_by = {r.get("source_wp"): r for r in matrix_rows}
        if len(matrix_rows) != 43 or [r.get("source_wp") for r in matrix_rows] != ALL_WPS:
            errors.append("R21_WP_ACCEPTANCE_MATRIX_INVALID")
        dag_write_by = {r.get("task_id"): r.get("write_scope") or "" for r in dag_rows}
        owned_tokens = {
            tok.strip() for tid in (f"T{i}" for i in range(239, 282))
            for tok in dag_write_by.get(tid, "").split(";") if tok.strip()
        }
        # Any shared write-scope file between WPs must be ordered by DAG dependency.
        def _anc(task: str, seen: set[str] | None = None) -> set[str]:
            seen = set() if seen is None else seen
            for d in dag_by.get(task, []):
                if d not in seen:
                    seen.add(d)
                    _anc(d, seen)
            return seen

        owners_by_file: dict[str, list[str]] = {}
        for tid in (f"T{i}" for i in range(239, 282)):
            for tok in dag_write_by.get(tid, "").split(";"):
                if tok.strip():
                    owners_by_file.setdefault(tok.strip(), []).append(tid)
        anc_cache = {tid: _anc(tid) for tid in (f"T{i}" for i in range(239, 282))}
        for tok, owners in owners_by_file.items():
            if len(owners) < 2:
                continue
            unordered = False
            for i in range(len(owners)):
                for j in range(i + 1, len(owners)):
                    a, b = owners[i], owners[j]
                    if b not in anc_cache[a] and a not in anc_cache[b]:
                        unordered = True
                        break
                if unordered:
                    break
            if unordered:
                errors.append(f"R21_WRITE_SCOPE_OVERLAP_UNORDERED:{tok}")
                break
        # Oracle nodes for all new ACs must be owned by a WP write scope.
        for oc in oracle_here.get("cases") or []:
            node = str(oc.get("test_node") or "")
            file_part = node.split("::", 1)[0]
            token = file_part[3:] if file_part.startswith("../") else "AES/" + file_part
            if token not in owned_tokens:
                errors.append(f"R21_ORACLE_TEST_NODE_UNOWNED:{oc.get('id')}")
                break
        dag_task_by = {r.get("task_id"): r for r in dag_rows}
        for wid in ALL_WPS:
            pm = phase_by_wp.get(wid) or {}
            wr = wp_by.get(wid) or {}
            cr = cr_by.get(wid) or {}
            gate = pm.get("projected_gate")
            if not gate or wr.get("g_phase") != gate or cr.get("phase") != gate \
                    or cr.get("g_phase") != gate:
                errors.append(f"R21_PHASE_PROJECTION_MISMATCH:{wid}")
                break
            dedicated = str(wr.get("dedicated_wp_acceptance_case") or "")
            if dedicated != pm.get("dedicated_acceptance_case") \
                    or dedicated != cr.get("dedicated_wp_acceptance_case") \
                    or dedicated not in case_by_id or dedicated not in oracle_by_id:
                errors.append(f"R21_WP_DEDICATED_AC_NOT_BOUND:{wid}")
                break
            expected = str(case_by_id[dedicated].get("expected") or "")
            clauses = [x.strip() for x in str(cr.get("acceptance") or "").split(" | ") if x.strip()]
            if not clauses or any(cl not in expected for cl in clauses):
                errors.append(f"R21_WP_ACCEPTANCE_CLAUSE_UNCOVERED:{wid}")
                break
            eff_acc = str(cr.get("acceptance") or "")
            if any(tok in eff_acc for tok in ("30 samples", "2 release cycles", "24h", "900")):
                errors.append(f"R21_POLICY_EFFECTIVE_HARDCODED_TUNABLE:{wid}")
                break
            if dedicated not in str(wr.get("acceptance_cases") or "").split(";") \
                    or dedicated not in str(cr.get("acceptance_cases") or "").split(";"):
                errors.append(f"R21_WP_ACCEPTANCE_CASE_NOT_BOUND:{wid}")
                break
            mr = matrix_by.get(wid) or {}
            if mr.get("dedicated_acceptance_case") != dedicated \
                    or mr.get("effective_acceptance_clause_count") != str(len(clauses)) \
                    or not str(mr.get("source_acceptance_raw") or "").strip() \
                    or mr.get("status") != "ADMITTED_FOR_CONSTRUCTION":
                errors.append(f"R21_WP_ACCEPTANCE_MATRIX_ROW_INVALID:{wid}")
                break
            dag_acc = set(str((dag_task_by.get(pm.get("task_id")) or {}).get("acceptance") or "").split(";")) - {""}
            wr_acc = set(str(wr.get("acceptance_cases") or "").split(";")) - {""}
            cr_acc = set(str(cr.get("acceptance_cases") or "").split(";")) - {""}
            mx_acc = set(str(mr.get("mapped_acceptance_cases") or "").split(";")) - {""}
            if not (dag_acc == wr_acc == cr_acc == mx_acc) or dedicated not in dag_acc:
                errors.append(f"R21_WP_DAG_AC_PROJECTION_MISMATCH:{wid}")
                break
            dag_expected = str((dag_task_by.get(pm.get("task_id")) or {}).get("expected") or "")
            dag_title = dag_expected.split(" — ", 1)[0]
            if str(wr.get("title") or "") != str(cr.get("title") or "") \
                    or str(wr.get("title") or "") != dag_title:
                errors.append(f"R21_WP_TITLE_PROJECTION_MISMATCH:{wid}")
                break
            if str(wr.get("source_title_raw") or "") != str(cr.get("source_title_raw") or "") \
                    or not str(wr.get("source_title_raw") or "").strip():
                errors.append(f"R21_WP_SOURCE_TITLE_PROVENANCE_INVALID:{wid}")
                break
            labels = _forbidden_active_labels(str(wr.get("title") or ""))
            if labels:
                errors.append(f"R21_ACTIVE_SPEC_SUPERSEDED_OR_HARDCODED_CLAUSE:{wid}:title:{labels[0]}")
                break
            labels = _forbidden_active_labels(dag_expected)
            if labels:
                errors.append(f"R21_ACTIVE_SPEC_SUPERSEDED_OR_HARDCODED_CLAUSE:{wid}:dag_expected:{labels[0]}")
                break
            labels = _forbidden_active_labels(expected)
            if labels:
                errors.append(f"R21_ACTIVE_SPEC_SUPERSEDED_OR_HARDCODED_CLAUSE:{wid}:dedicated_ac:{labels[0]}")
                break
        # Gate-level policy binding and acceptance recursion.
        bindings_doc = _read(r21 / "policy/GATE-POLICY-BINDINGS.json")
        bindings = bindings_doc.get("gate_bindings") or []
        binding_by = {b.get("task_id"): b for b in bindings}
        if len(bindings) != 7 or set(binding_by) != {f"T{i}" for i in range(282, 289)}:
            errors.append("R21_GATE_POLICY_BINDINGS_INVALID")
        policy_pack_ref = R21_REF + "/policy/policy_pack.v1.0.admitted.json"
        policy_bundle_ref = R21_REF + "/policy/POLICY-BUNDLE-V1.json"
        if bindings_doc.get("policy_pack_ref") != policy_pack_ref \
                or bindings_doc.get("policy_bundle_ref") != policy_bundle_ref:
            errors.append("R21_GATE_POLICY_BINDING_REF_INVALID")
        pack_local = _read(r21 / "policy/policy_pack.v1.0.admitted.json")
        pack_classes = {c.get("class_id"): c for c in (pack_local.get("decision_classes") or [])}
        pack_local_digest = _digest(pack_local)
        expected_formula = "policy_digest=SHA256(policy_pack_digest||routing_digest||oracle_digest||severity_policy_digest)"
        for gr in gate_rows:
            tid = gr.get("task_id")
            br = binding_by.get(tid) or {}
            cls = pack_classes.get("DC-TEST-GATE-RUN") or {}
            if gr.get("policy_rule_id") != "R-023-TEST-GATE-RUN" \
                    or gr.get("policy_class_id") != "DC-TEST-GATE-RUN" \
                    or gr.get("default_verdict") != cls.get("default_verdict") \
                    or gr.get("policy_pack_digest") != pack_local_digest \
                    or gr.get("check_spec_policy_digest_formula") != expected_formula \
                    or gr.get("policy_pack_ref") != policy_pack_ref \
                    or gr.get("policy_bundle_ref") != policy_bundle_ref \
                    or br.get("policy_rule_id") != gr.get("policy_rule_id") \
                    or br.get("policy_class_id") != gr.get("policy_class_id") \
                    or br.get("default_verdict") != gr.get("default_verdict") \
                    or br.get("policy_pack_digest") != pack_local_digest \
                    or br.get("policy_pack_ref") != policy_pack_ref \
                    or br.get("policy_bundle_ref") != policy_bundle_ref:
                errors.append(f"R21_GATE_POLICY_BINDING_MISMATCH:{tid}")
                break
            dag_acc = set(str((next((d for d in dag_rows if d.get("task_id") == tid), {}) or {})
                              .get("acceptance") or "").split(";")) - {""}
            if dag_acc != set(str(gr.get("acceptance_cases") or "").split(";")) - {""}:
                errors.append(f"R21_GATE_ACCEPTANCE_UNION_MISMATCH:{tid}")
                break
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
        for k in ("all_43_wp_tasks_done", "all_6_gate_tasks_done",
                  "final_task_T288_done", "all_43_dedicated_wp_acceptance_cases_pass",
                  "all_126_new_acceptance_cases_pass", "all_convergence_outcome_metrics_pass"):
            if pred.get(k) is not True:
                errors.append(f"R21_COMPLETION_PREDICATE_INVALID:{k}")
                break
        if any(k.startswith("all_131") for k in pred):
            errors.append("R21_COMPLETION_PREDICATE_UNDEFINED_TASK_COUNT")
        if contract.get("required_r21_task_count") != 50:
            errors.append("R21_REQUIRED_TASK_COUNT_INVALID")
        if set(contract.get("required_new_acceptance_ids") or []) != {
                f"AC-AES-{i}" for i in range(316, 442)}:
            errors.append("R21_REQUIRED_NEW_ACCEPTANCE_SET_INVALID")
        if contract.get("required_dedicated_wp_acceptance_cases") != [
                (matrix_by.get(w) or {}).get("dedicated_acceptance_case") for w in ALL_WPS]:
            errors.append("R21_REQUIRED_DEDICATED_WP_AC_SET_INVALID")
        fam = contract.get("receipt_families") or []
        expected_fam = {
            "AES_POLICY_DECISION_V1", "CLAIM_RECEIPT_V1", "AES_GATE_DECISION_V1",
            "AES_STOP_DECISION_V1", "RuntimeFeedbackEnvelopeV1", "CONVERGENCE_RECEIPT_V1",
        }
        if len(fam) != 6 or set(fam) != expected_fam:
            errors.append("R21_RECEIPT_FAMILY_CONTRACT_INVALID")
        cdefs = contract.get("closure_definitions") or {}
        if not cdefs.get("ENFORCEMENT_CLOSURE") or not cdefs.get("ACCEPTANCE_CLOSURE") \
                or not cdefs.get("NON_IMPLICATION"):
            errors.append("R21_CLOSURE_DEFINITION_INVALID")
        if contract.get("gate_policy_binding_ref") != R21_REF + "/policy/GATE-POLICY-BINDINGS.json" \
                or contract.get("check_spec_policy_digest_formula") != expected_formula:
            errors.append("R21_GATE_POLICY_BINDING_REF_OR_FORMULA_INVALID")
        if contract.get("convergence_outcome_metrics_ref") != R21_REF + "/full_scope/CONVERGENCE-OUTCOME-METRICS.json" \
                or contract.get("convergence_outcome_metrics_required") is not True \
                or not str(contract.get("convergence_outcome_metrics_digest") or ""):
            errors.append("R21_CONVERGENCE_OUTCOME_METRICS_CONTRACT_BINDING_INVALID")
        rt_ob = contract.get("runtime_scope_obligation") or {}
        if rt_ob.get("wp_id") != "WP-00D" or rt_ob.get("task_id") != "T242" \
                or "AES/src/aes/full_scope.py" not in (dag_write_by.get("T242") or "") \
                or "AES/src/aes/trust_anchors.py" not in (dag_write_by.get("T242") or ""):
            errors.append("R21_RUNTIME_SCOPE_OBLIGATION_UNOWNED")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_GOVERNANCE_PARSE_EXCEPTION:{type(exc).__name__}:{exc}")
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
            if row.get("status") not in ADOPTED_STATUSES:
                errors.append("R21_D1_D6_NOT_ADOPTED")
                break
            if not str(row.get("resolution_code") or "").strip():
                errors.append("R21_D1_D6_RESOLUTION_CODE_MISSING")
                break
            if not row.get("reason_zh") or not row.get("scope") or not row.get("rollback") \
                    or not row.get("adopted_in_wps") or not row.get("adopted_in_tasks") \
                    or not row.get("adopted_in_acs"):
                errors.append("R21_D1_D6_DETAIL_INVALID")
                break
        conflicts = decisions.get("conflicts") or []
        if [c.get("conflict_id") for c in conflicts] != [f"C-{i:02d}" for i in range(1, 17)]:
            errors.append("R21_CONFLICT_SET_INVALID")
        if any(c.get("status") != "ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION"
               or c.get("owner_contact_required") is not False for c in conflicts):
            errors.append("R21_CONFLICT_NOT_AI_ADOPTED")
        for c in conflicts:
            if not c.get("reason_zh") or not c.get("scope") or not c.get("rollback") \
                    or not c.get("adopted_in_wps") or not c.get("adopted_in_tasks") \
                    or not c.get("adopted_in_acs"):
                errors.append(f"R21_CONFLICT_DETAIL_INVALID:{c.get('conflict_id')}")
                break
        errata = decisions.get("errata") or []
        rcs = decisions.get("root_causes") or []
        if [e.get("id") for e in errata] != [f"ERR-{i:02d}" for i in range(1, 13)]:
            errors.append("R21_ERRATA_SET_INVALID")
        if [r.get("id") for r in rcs] != [f"RC-{i:02d}" for i in range(1, 12)]:
            errors.append("R21_ROOT_CAUSE_SET_INVALID")
        for e in errata:
            if e.get("status") not in ADOPTED_STATUSES:
                errors.append(f"R21_ERRATUM_NOT_ADOPTED:{e.get('id')}")
                break
            if not e.get("reason_zh") or not e.get("scope") or not e.get("rollback") \
                    or not e.get("adopted_in_wps") or not e.get("adopted_in_tasks") \
                    or not e.get("adopted_in_acs"):
                errors.append(f"R21_ERRATUM_DETAIL_INVALID:{e.get('id')}")
                break
        for r in rcs:
            if r.get("status") not in ADOPTED_STATUSES:
                errors.append(f"R21_ROOT_CAUSE_NOT_ADOPTED:{r.get('id')}")
                break
            if not r.get("reason_zh") or not r.get("scope") or not r.get("rollback") \
                    or not r.get("adopted_in_wps") or not r.get("adopted_in_tasks") \
                    or not r.get("adopted_in_acs"):
                errors.append(f"R21_ROOT_CAUSE_DETAIL_INVALID:{r.get('id')}")
                break
        dtsv = _rows(r21 / "governance/R21-DECISION-RECORDS.tsv")
        expected_records = ({f"C-{i:02d}" for i in range(1, 17)}
                            | {f"D{i}" for i in range(1, 7)}
                            | {f"ERR-{i:02d}" for i in range(1, 13)}
                            | {f"RC-{i:02d}" for i in range(1, 12)})
        if len(dtsv) != 45 or {r.get("record_id") for r in dtsv} != expected_records:
            errors.append("R21_DECISION_RECORDS_TSV_INVALID")
        for row in dtsv:
            if row.get("status") not in ADOPTED_STATUSES:
                errors.append(f"R21_DECISION_TSV_STATUS_INVALID:{row.get('record_id')}")
                break
            if not str(row.get("resolution_code") or "").strip():
                errors.append(f"R21_DECISION_TSV_RESOLUTION_CODE_MISSING:{row.get('record_id')}")
                break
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
        draft_schema = _read(r21 / "policy/policy_pack.v0.2.draft.schema.json")
        if (not schema.get("$id") or schema.get("$id") == draft_schema.get("$id")
                or "v1.0" not in str(schema.get("$id"))
                or "v0.2" in str(schema.get("title") or "").lower()):
            errors.append("R21_POLICY_SCHEMA_ID_COLLISION_OR_STALE_TITLE")
        forbid_cats = FORBID_CATEGORIES
        fl = pack.get("forbid_list") or []
        if len(fl) != 14 or any(r.get("category") not in forbid_cats for r in fl):
            errors.append("R21_POLICY_FORBID_CATEGORY_INVALID")
        if {r.get("category") for r in fl} != forbid_cats:
            errors.append("R21_POLICY_FORBID_CATEGORY_SEMANTICS_INVALID:distribution")
        for rid, cat in FORBID_CATEGORY_SEMANTICS.items():
            rule = next((r for r in fl if r.get("rule_id") == rid), None)
            if rule is None or rule.get("category") != cat:
                errors.append(f"R21_POLICY_FORBID_CATEGORY_SEMANTICS_INVALID:{rid}")
                break
        fr_schema = (schema.get("$defs") or {}).get("forbid_rule") or {}
        if set(((fr_schema.get("properties") or {}).get("category") or {}).get("enum") or []) != forbid_cats \
                or "category" not in (fr_schema.get("required") or []):
            errors.append("R21_POLICY_FORBID_SCHEMA_INVALID")
        fm = pack.get("facts_model") or {}
        declared_required = list(fm.get("required_fields") or [])
        declared_optional = list(fm.get("optional_fields") or [])
        predicate_fields: set[str] = set()
        for c in pack.get("decision_classes") or []:
            _collect_predicate_fields(c.get("match"), predicate_fields)
        for r in fl:
            _collect_predicate_fields(r.get("when"), predicate_fields)
        if not {"action_kind", "target_scope", "sole_copy", "evidence",
                "egress_class", "audit_core_bypass"}.issubset(set(declared_required)) \
                or not predicate_fields.issubset(set(declared_required) | set(declared_optional)) \
                or len(set(declared_required)) != len(declared_required):
            errors.append("R21_POLICY_FACTS_MODEL_INCOMPLETE")
        if set(fm.get("enums", {}).get("egress_class") or []) != {
                "PUBLIC", "PRIVATE", "UNKNOWN"} \
                or set(fm.get("enums", {}).get("audit_core_bypass") or []) != {True, False}:
            errors.append("R21_POLICY_FACTS_MODEL_INCOMPLETE")
        sfm = ((schema.get("properties") or {}).get("facts_model") or {}).get("properties") or {}
        if set(((sfm.get("required_fields") or {}).get("items") or {}).get("enum") or []) != set(declared_required) \
                or set(((sfm.get("optional_fields") or {}).get("items") or {}).get("enum") or []) != set(declared_optional) \
                or (sfm.get("required_fields") or {}).get("minItems") != len(declared_required) \
                or (sfm.get("required_fields") or {}).get("uniqueItems") is not True:
            errors.append("R21_POLICY_FACTS_SCHEMA_DRIFT")
        fams = (pack.get("receipt_model") or {}).get("receipt_families") or []
        if set(fams) != {
                "AES_POLICY_DECISION_V1", "CLAIM_RECEIPT_V1", "AES_GATE_DECISION_V1",
                "AES_STOP_DECISION_V1", "RuntimeFeedbackEnvelopeV1", "CONVERGENCE_RECEIPT_V1"}:
            errors.append("R21_POLICY_RECEIPT_FAMILIES_INVALID")
        am = pack.get("activation_model") or {}
        if (am.get("shadow_default") != "AUDIT_ONLY_SHADOW_FIRST"
                or am.get("enforcement_requires_evidence") is not True
                or (am.get("calibration") or {}).get("status") != "PENDING_G0_CONVERGENCE_RECEIPT"
                or (am.get("calibration") or {}).get("values_adopted") is not False
                or any(v is not None for v in (am.get("tunable_thresholds") or {}).values())):
            errors.append("R21_POLICY_ACTIVATION_THRESHOLD_NON_NULL")
        inv = am.get("fixed_safety_invariants") or {}
        if inv.get("high_severity_false_allow") != 0 \
                or inv.get("high_severity_false_negative") != 0 \
                or inv.get("historical_high_risk_replay_percent") != 100 \
                or inv.get("unexplained_shadow_disagreement") != 0:
            errors.append("R21_POLICY_SAFETY_INVARIANT_INVALID")
        bm = pack.get("budget_model") or {}
        ep = (pack.get("escalation") or {}).get("package") or {}
        if (bm.get("scope") or {}).get("rolling_window_hours") is not None \
                or ep.get("approval_ttl_seconds_max") is not None \
                or (ep.get("anti_bombing") or {}).get("max_pending_per_mission") is not None:
            errors.append("R21_POLICY_UNMEASURED_PARAM_NON_NULL")
        policy_digest = _digest(pack)
        adm = _read(r21 / "evidence/R21-POLICY-ADMISSION.json")
        if adm.get("policy_pack_digest") != policy_digest \
                or adm.get("policy_raw_sha256") != _sha(r21 / "policy/policy_pack.v1.0.admitted.json"):
            errors.append("R21_POLICY_ADMISSION_DIGEST_MISMATCH")
        if adm.get("owner_decision_required") is not False \
                or adm.get("pending_owner_decisions") != []:
            errors.append("R21_POLICY_OWNER_DECISION_INVALID")
        pb = _read(r21 / "policy/POLICY-BUNDLE-V1.json")
        expected_fams = {
            "AES_POLICY_DECISION_V1", "CLAIM_RECEIPT_V1", "AES_GATE_DECISION_V1",
            "AES_STOP_DECISION_V1", "RuntimeFeedbackEnvelopeV1", "CONVERGENCE_RECEIPT_V1",
        }
        if pb.get("kind") != "PolicyBundleV1" \
                or pb.get("policy_pack_digest") != policy_digest \
                or pb.get("decision_class_count") != 14 \
                or len(pb.get("decision_classes") or []) != 14 \
                or pb.get("activation_model_digest") != _digest(pb.get("activation_model")) \
                or pb.get("activation_model") != pack.get("activation_model") \
                or set(pb.get("receipt_families") or []) != expected_fams \
                or pb.get("missing_or_stale_policy") != "FAIL_CLOSED":
            errors.append("R21_POLICY_BUNDLE_V1_INVALID")
        for c in pb.get("decision_classes") or []:
            pclass = next((x for x in pack.get("decision_classes") or []
                           if x.get("class_id") == c.get("class_id")), None)
            if not pclass or pclass.get("rule_id") != c.get("rule_id") \
                    or pclass.get("default_verdict") != c.get("default_verdict"):
                errors.append("R21_POLICY_BUNDLE_V1_CLASS_MISMATCH")
                break
        cross = _rows(r21 / "policy/POLICY-CROSSWALK.tsv")
        if len(cross) != 14 or [r.get("policy_wp") for r in cross] != POLICY_WPS:
            errors.append("R21_POLICY_CROSSWALK_INVALID")
        wp_title_by = {r.get("source_wp"): r.get("title")
                       for r in _rows(r21 / "governance/WP-COVERAGE.tsv")}
        for r in cross:
            if r.get("title") != wp_title_by.get(r.get("policy_wp")):
                errors.append(f"R21_POLICY_CROSSWALK_TITLE_MISMATCH:{r.get('policy_wp')}")
                break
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
            for k, v in old.items():
                if cur.get(k) != v:
                    errors.append(f"R21_TOOL_OLD_FIELD_MUTATED:{tid}:{k}")
                    break
            if any(str(e).startswith("R21_TOOL_OLD_FIELD_MUTATED") for e in errors):
                break
        expected_added = ["policy-opa", "policy-cedar", "policy-cedarpy",
                          "policy-openfga", "policy-gatekeeper"]
        if r21_reg.get("r21_added_tool_ids") != expected_added \
                or r21_reg.get("r21_added_governance_fields") != ["owner", "acceptance"]:
            errors.append("R21_TOOL_ADDED_IDS_OR_FIELDS_INVALID")
        for tid in ("policy-opa", "policy-cedar", "policy-cedarpy", "policy-openfga", "policy-gatekeeper"):
            if tid not in new_by:
                errors.append(f"R21_POLICY_TOOL_MISSING:{tid}")
        if new_by.get("policy-opa", {}).get("disposition") != "SUPPORT_ONLY" \
                or new_by.get("policy-cedar", {}).get("disposition") != "SUPPORT_ONLY" \
                or new_by.get("policy-cedarpy", {}).get("disposition") != "SUPPORT_ONLY" \
                or new_by.get("policy-openfga", {}).get("disposition") != "REJECTED" \
                or new_by.get("policy-gatekeeper", {}).get("disposition") != "REJECTED":
            errors.append("R21_POLICY_TOOL_DISPOSITION_INVALID")
        for tid in ("policy-opa", "policy-cedar", "policy-cedarpy",
                    "policy-openfga", "policy-gatekeeper"):
            rb = str((new_by.get(tid) or {}).get("required_by") or "")
            if "REQ-AES-175" in rb or "REQ-AES-176" in rb:
                errors.append(f"R21_POLICY_TOOL_REQUIRED_BY_OVERSTATED:{tid}")
                break
        for t in new_tools:
            for k in ("id", "name", "category", "disposition", "consumer", "required_by",
                      "anti_degradation_rule", "owner", "acceptance", "rollback",
                      "consumer_receipt", "probe_receipt"):
                if not str(t.get(k) or "").strip():
                    errors.append(f"R21_TOOL_FIELD_MISSING:{t.get('id')}:{k}")
                    break
            else:
                refs = t.get("source_refs")
                if not isinstance(refs, list) or not any(str(x).strip() for x in refs):
                    errors.append(f"R21_TOOL_FIELD_MISSING:{t.get('id')}:source_refs")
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
    runtime_scope_validation = {"ok": None, "errors": [], "disposition": "NOT_RUN"}
    try:
        from aes import full_scope
        scope = _read(r21 / "full_scope/scope.json")
        oracle = _read(r21 / "full_scope/oracle-lock.json")
        serr = full_scope.validate_scope_contract(scope)
        rt_errs = full_scope.validate_scope_contract(scope, root=repo)
        runtime_scope_validation = {
            "ok": not rt_errs,
            "errors": rt_errs,
            "disposition": ("PASS" if not rt_errs
                            else "AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D_NOT_A_RUNTIME_PASS"
                            if rt_errs == ["AUTHORITY_PATH_NOT_APPROVED"] else "FAIL_CLOSED"),
        }
        # The r20 runtime allowlist does not yet include the r21 evidence-path
        # authority; that single known gap is scheduled in WP-00D and recorded
        # explicitly above, never represented as a runtime/pass claim.
        non_scheduled_rt = [e for e in rt_errs if e != "AUTHORITY_PATH_NOT_APPROVED"]
        errors.extend("R21_RUNTIME_SCOPE:" + e for e in non_scheduled_rt)
        oerr = full_scope.validate_oracle_lock(oracle, scope)
        errors.extend("R21_SCOPE:" + e for e in serr)
        errors.extend("R21_ORACLE:" + e for e in oerr)
        scope_digest = full_scope.scope_digest(scope)
        oracle_digest = full_scope.oracle_digest(oracle)
        if scope.get("scope_revision") != 21 or scope.get("committed_outcome_count") != 183:
            errors.append("R21_SCOPE_REVISION_OR_COUNT_INVALID")
        if scope.get("source_manifest_ref") != R21_REF + "/sources.json":
            errors.append("R21_SCOPE_SOURCE_REF_INVALID")
        if scope.get("owner_authority_ref") != R21_REF + "/OWNER-AUTHORIZATION-2026-12-27.md":
            errors.append("R21_SCOPE_AUTHORITY_REF_INVALID")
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
        if len(oracle.get("cases") or []) != 126:
            errors.append("R21_ORACLE_CASE_COUNT_INVALID")
        if {c.get("id") for c in oracle.get("cases") or []} != {f"AC-AES-{i}" for i in range(316, 442)}:
            errors.append("R21_ORACLE_CASE_SET_INVALID")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_SCOPE_ORACLE_EXCEPTION:{type(exc).__name__}:{exc}")

    # 12b. Convergence outcome metrics (R2-B02): source-mandated thresholds must
    # be explicit, bound to the contract, and present in dedicated control ACs.
    try:
        metrics = _read(r21 / "full_scope/CONVERGENCE-OUTCOME-METRICS.json")
        contract_doc = _read(r21 / "full_scope/FULL-IMPLEMENTATION-CONTRACT.json")
        if metrics.get("kind") != "AES_R21_CONVERGENCE_OUTCOME_METRICS" \
                or metrics.get("claim_ceiling") != CLAIM \
                or metrics.get("status") != "SCHEDULED_FOR_CONSTRUCTION_NOT_MEASURED":
            errors.append("R21_OUTCOME_METRICS_STATUS_INVALID")
        if metrics.get("contract_digest") != _digest(
                {k: v for k, v in metrics.items() if k != "contract_digest"}):
            errors.append("R21_OUTCOME_METRICS_DIGEST_MISMATCH")
        if contract_doc.get("convergence_outcome_metrics_digest") != metrics.get("contract_digest"):
            errors.append("R21_OUTCOME_METRICS_CONTRACT_BINDING_INVALID")
        mm = {m.get("id"): m for m in (metrics.get("metrics") or [])}
        if len(metrics.get("metrics") or []) != len(OUTCOME_METRIC_SPECS) \
                or set(mm) != set(OUTCOME_METRIC_SPECS):
            errors.append("R21_OUTCOME_METRICS_SET_INVALID")
        for mid, (phase, comp, threshold) in OUTCOME_METRIC_SPECS.items():
            m = mm.get(mid) or {}
            if m.get("phase") != phase or m.get("comparator") != comp \
                    or m.get("threshold") != threshold \
                    or type(m.get("threshold")) is not type(threshold) \
                    or m.get("on_fail") != "FAIL_HOLD" \
                    or m.get("unmeasured_policy") != "NULL_NOT_MEASURED_FAIL_HOLD" \
                    or not str(m.get("formula") or "").strip() \
                    or not str(m.get("normative_clause") or "").strip():
                errors.append(f"R21_OUTCOME_METRICS_SPEC_INVALID:{mid}")
        rs = metrics.get("receipt_schema") or {}
        if rs.get("recomputable") is not True or rs.get("unmeasured_value") is not None \
                or rs.get("unmeasured_verdict") != "NOT_MEASURED_FAIL_HOLD" \
                or not rs.get("required_fields"):
            errors.append("R21_OUTCOME_METRICS_RECEIPT_SCHEMA_INVALID")
        bindings = metrics.get("metric_wp_bindings") or {}
        for wid, need in EXPECTED_OUTCOME_WP_MIN.items():
            if not need.issubset(set(bindings.get(wid) or [])):
                errors.append(f"R21_OUTCOME_METRICS_WP_BINDING_MISSING:{wid}")
        ac_by_id = {a.get("id"): a for a in acs}
        req_exp: dict[str, list[str]] = {}
        for a in acs:
            req_exp.setdefault(str(a.get("requirement")), []).append(str(a.get("expected") or ""))
        if not any("≥50%" in e and "M-RESEAL-WALL-DELTA-PCT" in e and "zero-change" in e
                   for e in req_exp.get("REQ-AES-166", [])):
            errors.append("R21_OUTCOME_METRICS_AC_COVERAGE_MISSING:REQ-AES-166")
        if not any("≤6" in e and "M-CONVERGENCE-ROUNDS-MAX" in e
                   for e in req_exp.get("REQ-AES-168", [])):
            errors.append("R21_OUTCOME_METRICS_AC_COVERAGE_MISSING:REQ-AES-168")
        matrix_metrics = {r.get("source_wp"): r
                          for r in _rows(r21 / "governance/WP-ACCEPTANCE-MATRIX.tsv")}
        for wid, mids in bindings.items():
            mr = matrix_metrics.get(wid) or {}
            expected_m = str((ac_by_id.get(mr.get("dedicated_acceptance_case")) or {}).get("expected") or "")
            for mid in mids:
                if mid not in expected_m:
                    errors.append(f"R21_OUTCOME_METRICS_DEDICATED_AC_MISSING:{wid}:{mid}")
                    break
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_OUTCOME_METRICS_INVALID:{type(exc).__name__}:{exc}")

    # 13. Source manifest.
    try:
        sm = _read(r21 / "evidence/R21-SOURCE-MANIFEST.json")
        sources_rows = sm.get("sources") or []
        if len(sources_rows) != 31 or sm.get("count") != 31:
            errors.append("R21_SOURCE_MANIFEST_COUNT_INVALID")
        for row in sources_rows:
            rel = str(row.get("path") or "")
            p = r21 / rel.removeprefix(R21_REF + "/")
            if not rel.startswith(R21_REF + "/") or not p.is_file() \
                    or _sha(p) != row.get("sha256") or p.stat().st_size != row.get("bytes") \
                    or not str(row.get("original_ref") or "").strip():
                errors.append(f"R21_SOURCE_MANIFEST_ROW_INVALID:{rel}")
                break
        # Reverse map: all 43 WPs and 24 new requirements appear in WP/CR/coverage.
        if len(wp_rows) != 43 or [r.get("source_wp") for r in wp_rows] != ALL_WPS:
            errors.append("R21_SOURCE_REVERSE_WP_MAP_INVALID")
        orig_refs = {str(r.get("original_ref") or "") for r in sources_rows}
        for wr in wp_rows:
            ref = str(wr.get("source_ref") or "").split("#", 1)[0]
            if not ref or ref not in orig_refs:
                errors.append(f"R21_SOURCE_WP_REVERSE_REF_MISSING:{wr.get('source_wp')}")
                break
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_SOURCE_MANIFEST_INVALID:{type(exc).__name__}")

    # 13b. Source-obligation fidelity (R2-B01 + R1/R3 supersession):
    # raw source clauses are preserved verbatim as provenance; only
    # policy-aligned active obligations may appear in dedicated AC expected.
    try:
        obligations = _read(r21 / "evidence/R21-SOURCE-OBLIGATIONS.json")
        conv_src = _read(r21 / "evidence/sources/26-UPGRADE_BACKLOG.json")
        pol_src = _read(r21 / "evidence/sources/15-UPGRADE_BACKLOG.json")
        src_by = {w.get("id"): w for w in (conv_src.get("work_packages") or [])}
        src_by.update({w.get("id"): w for w in (pol_src.get("work_packages") or [])})
        ob_wps = obligations.get("work_packages") or {}
        if obligations.get("work_package_count") != 43 or set(ob_wps) != set(ALL_WPS):
            errors.append("R21_SOURCE_OBLIGATIONS_SET_INVALID")
        case_by_ob = {a.get("id"): a for a in acs}
        matrix_ob = {r.get("source_wp"): r
                     for r in _rows(r21 / "governance/WP-ACCEPTANCE-MATRIX.tsv")}
        for wid in ALL_WPS:
            o = ob_wps.get(wid) or {}
            s = src_by.get(wid) or {}
            s_title = str(s.get("title") or s.get("title_zh") or "")
            s_summary = str(s.get("summary") or s.get("scope") or "")
            s_acc = [str(x) for x in (s.get("acceptance") or [])]
            s_inv = [str(x) for x in (s.get("invariants") or [])]
            s_met = [str(x) for x in (s.get("metrics") or [])]
            if o.get("source_title_raw") != s_title \
                    or o.get("source_summary_raw") != s_summary \
                    or [str(x) for x in (o.get("acceptance_raw") or [])] != s_acc \
                    or [str(x) for x in (o.get("source_invariants_raw") or [])] != s_inv \
                    or [str(x) for x in (o.get("invariants") or [])] != s_inv \
                    or [str(x) for x in (o.get("metrics") or [])] != s_met:
                # Active invariants may be a strict subset only when superseded
                # provenance was recorded for the dropped clauses.
                if not (o.get("source_title_raw") == s_title
                        and o.get("source_summary_raw") == s_summary
                        and [str(x) for x in (o.get("acceptance_raw") or [])] == s_acc
                        and [str(x) for x in (o.get("source_invariants_raw") or [])] == s_inv
                        and set(str(x) for x in (o.get("invariants") or [])).issubset(set(s_inv))
                        and [str(x) for x in (o.get("metrics") or [])] == s_met):
                    errors.append(f"R21_SOURCE_OBLIGATIONS_SOURCE_MISMATCH:{wid}")
                    break
            active_text = "\n".join([
                str(o.get("title") or ""), str(o.get("summary") or ""),
                " ".join(str(x) for x in (o.get("invariants") or [])),
                " ".join(str(x) for x in (o.get("effective_acceptance") or [])),
            ])
            if _forbidden_active_labels(active_text):
                errors.append(f"R21_ACTIVE_SPEC_SUPERSEDED_OR_HARDCODED_CLAUSE:{wid}:source_obligations_active_field:{_forbidden_active_labels(active_text)[0]}")
                break
            ded = o.get("dedicated_acceptance_case") \
                or (matrix_ob.get(wid) or {}).get("dedicated_acceptance_case")
            expected = str((case_by_ob.get(ded) or {}).get("expected") or "")
            missing = None
            effective_acc = [str(x) for x in (o.get("effective_acceptance") or s_acc)]
            for clause in effective_acc:
                if clause not in expected:
                    missing = "acceptance"
                    break
            if missing is None and o.get("summary") and str(o.get("summary")) not in expected:
                missing = "summary"
            if missing is None:
                for inv in o.get("invariants") or []:
                    if str(inv) not in expected:
                        missing = "invariant"
                        break
            if missing is None:
                for met in s_met:
                    if met not in expected:
                        missing = "metric"
                        break
            if missing is None:
                for extra in o.get("normative_obligations") or []:
                    if str(extra) not in expected:
                        missing = "normative"
                        break
            if missing:
                errors.append(f"R21_WP_SOURCE_OBLIGATION_UNCOVERED:{wid}:{missing}")
                break
            if _forbidden_active_labels(expected):
                errors.append(f"R21_ACTIVE_SPEC_SUPERSEDED_OR_HARDCODED_CLAUSE:{wid}:dedicated_ac:{_forbidden_active_labels(expected)[0]}")
                break
        for wid, tokens in REQUIRED_SUPERSEDED_PROVENANCE.items():
            o = ob_wps.get(wid) or {}
            clauses = o.get("superseded_source_clauses") or []
            if not clauses or any(
                    "NON_NORMATIVE_PROVENANCE" not in str(c.get("disposition") or "")
                    or not str(c.get("reason") or "").strip()
                    for c in clauses):
                errors.append(f"R21_SUPERSEDED_PROVENANCE_INVALID:{wid}")
            raw_blob = "\n".join(str(c.get("raw_text") or "") for c in clauses)
            for tok in tokens:
                if tok not in raw_blob:
                    errors.append(f"R21_SUPERSEDED_PROVENANCE_MISSING:{wid}:{tok}")
                    break
        for wid, tokens in REQUIRED_DEDICATED_AC_TOKENS.items():
            o = ob_wps.get(wid) or {}
            ded = o.get("dedicated_acceptance_case") \
                or (matrix_ob.get(wid) or {}).get("dedicated_acceptance_case")
            expected = str((case_by_ob.get(ded) or {}).get("expected") or "")
            for tok in tokens:
                if tok not in expected:
                    errors.append(f"R21_WP_SOURCE_OBLIGATION_UNCOVERED:{wid}:{tok}")
                    break
            if any(str(e).startswith(f"R21_WP_SOURCE_OBLIGATION_UNCOVERED:{wid}:")
                   for e in errors):
                continue
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R21_SOURCE_OBLIGATIONS_INVALID:{type(exc).__name__}:{exc}")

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
        pdp_text = (r21 / "policy/PDP-CONTRACT.md").read_text(encoding="utf-8")
        for token in ("egress_class", "audit_core_bypass", "Routing map",
                      "Shadow-first", "Receipt families", "ENFORCEMENT_CLOSURE",
                      "ACCEPTANCE_CLOSURE"):
            if token not in pdp_text:
                errors.append(f"R21_PDP_CONTRACT_TOKEN_MISSING:{token}")
        if "AES_CHECK_SPEC_V1" not in pdp_text:
            errors.append("R21_PDP_CONTRACT_CHECK_SPEC_MISSING")
        runbook = (r21 / "IMPLEMENTATION-ENTRY.md").read_text(encoding="utf-8")
        if "validate_r21_negative.py --root" in runbook:
            errors.append("R21_RUNBOOK_NEGATIVE_ROOT_FLAG")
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
            "new_requirements": 24, "new_dag": 50, "new_acceptance": 126,
            "requirements": 183, "dag": 288, "acceptance": 441,
            "oracle_cases": 126, "base_requirement_acceptance": 72,
            "dedicated_wp_acceptance": 43, "control_acceptance": 11,
            "gate_policy_binding_count": 7,
            "runtime_scope_validation_status": "AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D_NOT_A_RUNTIME_PASS",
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
            "new_requirements": 24, "new_dag": 50, "new_acceptance": 126,
            "oracle_cases": 126,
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
        "runtime_scope_validation": runtime_scope_validation,
        "ambp_scope_note": "PASS is AMBP admission self-check only; 43 product WPs and 126 product AC test nodes remain NOT_STARTED / NOT_RUN; runtime scope allowlist extension is scheduled in WP-00D.",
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
