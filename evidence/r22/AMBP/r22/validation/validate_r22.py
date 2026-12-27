#!/usr/bin/env python3
"""Fail-closed validator for the additive AMBP r22 construction closure.

Read-only by default; writes only when --out is explicitly supplied.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
DEFAULT_REPO = HERE.parents[5]
R22_REL = "evidence/r22/AMBP/r22"
R21_REL = "evidence/r21/AMBP/r21"
REV = "2026.12.27-r22-full-construction-closure"
CLAIM = "TEST_ENV_ONLY"
R21_TREE_PIN = "cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a"
R21_TREE_COUNT = 89
POLICY_DIGEST_PIN = "95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938"
IMPL_MODULES_DIGEST_PIN = "8b4ecaf945be204cf1c049e78d1c53f42f112876678fa36e480d02498c3ddf52"
R21_EXCLUDED = {
    "MIRROR-SYNC.json", "R21-SELF-CHECK.json", "R21-NEGATIVE-TESTS.json",
    "R21-INDEPENDENT-REVIEW.json",
}
R22_AUTH_REF = "evidence/r22/AMBP/r22/OWNER-AUTHORIZATION-2026-12-27.md"
R21_SOURCE_MANIFEST_REF = "evidence/r21/AMBP/r21/sources.json"
R22_RECEIPT_REF = "evidence/r22/AMBP/r22/evidence/R22-CONSTRUCTION-RECEIPT.json"
INHERITED_RECEIPT_REF = "AMBP/r20/evidence/R20-SELF-CHECK.json"
FORBIDDEN_ACTIVE_STATUS_TOKENS = (
    "NOT_STARTED", "PLANNED", "PENDING", "CANDIDATE", "TODO", "TBD", "UNIMPLEMENTED",
)
FORBIDDEN_GAP_TOKENS = (
    "OPEN", "UNRESOLVED", "PENDING", "PLANNED", "CANDIDATE", "TODO", "TBD",
    "UNIMPLEMENTED",
)
ALLOWED_GAP_STATUSES = frozenset({
    "CLOSED",
    "CLOSED_WITH_HONEST_ENFORCEMENT_LABEL",
    "CLOSED_WITH_HONEST_UNMEASURED_NULLS",
    "CLOSED_OPTIONAL_INTERFACE",
    "DECLARED_NON_BLOCKING_CLAIM_CEILING",
})
EXPECTED_GAP_IDS = (
    "GAP-R21-001", "GAP-R21-002", "GAP-R21-003",
    "GAP-R21-004", "GAP-R21-005", "GAP-R21-006",
)
ALLOWED_IMPL_EXACT = frozenset({
    "src/aes/cli.py",
    "src/aes/control_ledger.py",
    "src/aes/effects_v2.py",
    "src/aes/full_scope.py",
    "src/aes/loop_audit.py",
})
ALLOWED_IMPL_PREFIX = "src/aes/r21/"
REQUIRED_FILES = (
    "README.md", "OWNER-AUTHORIZATION-2026-12-27.md", "MASTER-BLUEPRINT.md",
    "CONSTRUCTION-CLOSURE.md", "IMPLEMENTATION-ENTRY.md",
    "governance/WP-COVERAGE.tsv", "governance/CR-REGISTER.tsv",
    "governance/WP-ACCEPTANCE-MATRIX.tsv", "governance/GATE-TASKS.tsv",
    "acceptance/cases.tsv", "acceptance/r22-new-acs.tsv", "dag.tsv",
    "full_scope/scope.json", "full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
    "evidence/R22-CONSTRUCTION-RECEIPT.json",
    "evidence/R22-WP-IMPLEMENTATION-MAP.json",
    "evidence/R22-GAP-CLOSURE.json", "evidence/R22-POLICY-PIN.json",
    "evidence/R22-PYTEST-RESULTS.json",
    "evidence/R22-PRIVATE-EVAL-RECEIPT.json",
    "evidence/R22-PA-BINDING.json",
)


def _canonical(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(obj) -> str:
    return hashlib.sha256(_canonical(obj)).hexdigest()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _headers(path: Path) -> list[str]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.reader(fh, delimiter="\t").__next__())


def _duplicate_headers(path: Path) -> list[str]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        first = fh.readline().rstrip("\r\n")
    seen: set[str] = set()
    dup: list[str] = []
    for name in first.split("\t"):
        if name in seen and name not in dup:
            dup.append(name)
        seen.add(name)
    return dup


def _duplicate_ids(rows: list[dict], key: str) -> list[str]:
    seen: set[str] = set()
    dup: list[str] = []
    for row in rows:
        value = str(row.get(key) or "")
        if value in seen and value not in dup:
            dup.append(value)
        seen.add(value)
    return dup


def _tree_digest(root: Path, excluded_names: set[str] = frozenset()) -> tuple[str, int]:
    h = hashlib.sha256()
    files = [
        p for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
        and ".pytest_cache" not in p.parts and p.name not in excluded_names
    ]
    for p in sorted(files):
        h.update(p.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
        h.update(b"\n")
    return h.hexdigest(), len(files)


def _check_active_status(value: str, label: str, errors: list[str]) -> None:
    upper = str(value or "").upper()
    for token in FORBIDDEN_ACTIVE_STATUS_TOKENS:
        if token in upper:
            errors.append(f"FORBIDDEN_ACTIVE_STATUS:{label}:{token}")


def _norm_node(value: str) -> str:
    text = str(value or "")
    return text.removeprefix("../AES-PA-ASES/") if text.startswith("../AES-PA-ASES/") else text


def _allowed_impl_ref(ref, root: Path) -> bool:
    if not isinstance(ref, str) or not ref or "\\" in ref:
        return False
    parts = Path(ref).parts
    if ".." in parts or ref.startswith("/"):
        return False
    allowed = ref in ALLOWED_IMPL_EXACT
    if ref.startswith(ALLOWED_IMPL_PREFIX) and ref.endswith(".py"):
        rest = ref[len(ALLOWED_IMPL_PREFIX):]
        allowed = bool(rest) and "/" not in rest and rest != ".py"
    return bool(allowed and (root / ref).is_file())


def _failure_result(errors: list[str]) -> dict:
    result = {
        "schema_version": 1,
        "kind": "AES_AMBP_R22_SELF_CHECK",
        "revision": REV,
        "ok": False,
        "status": "FAIL",
        "errors": sorted(set(errors)),
        "counts": {
            "wps_done": 0,
            "new_acs_passed": 0,
            "inherited_acs": 0,
            "gates_done": 0,
            "dag_done": 0,
            "test_nodes": 0,
        },
        "r21_sealed_tree_digest": None,
        "r21_sealed_file_count": 0,
        "r21_validator_ok": False,
        "r22_receipt_digest": None,
        "r22_scope_digest": None,
        "r22_contract_digest": None,
        "implementation_map_digest": None,
        "private_eval_receipt_digest": None,
        "pa_policy_gate_sha256": None,
        "policy_digest": None,
        "candidate_subject_digest": None,
        "candidate_subject_file_count": 0,
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "runtime_version_carried": "1.1.2",
    }
    result["receipt_digest"] = _digest(result)
    return result


def _validate(root: Path) -> dict:
    r22 = root / R22_REL
    r21 = root / R21_REL
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        if not (r22 / rel).is_file():
            errors.append(f"MISSING_R22_FILE:{rel}")
    if errors:
        return _failure_result(errors)

    # 1) r21 sealed baseline must remain byte-identical.
    r21_tree, r21_count = _tree_digest(r21, R21_EXCLUDED)
    if r21_tree != R21_TREE_PIN or r21_count != R21_TREE_COUNT:
        errors.append("R21_SEALED_TREE_DRIFT")

    # 2) r21 validator must still pass at repo root (includes r20 pin/validator).
    proc = subprocess.run(
        [sys.executable, "-B", str(r21 / "validation/validate_r21.py"), "--root", str(root)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    try:
        r21_receipt = json.loads(proc.stdout)
    except Exception:
        r21_receipt = None
    if proc.returncode != 0 or not isinstance(r21_receipt, dict) or r21_receipt.get("ok") is not True:
        errors.append("R21_VALIDATOR_NOT_PASS")
    elif not (r21_receipt.get("runtime_scope_validation") or {}).get("ok"):
        errors.append("R21_RUNTIME_SCOPE_NOT_PASS")

    # 3) Frozen r21 tables are the source of truth for expected mappings.
    r21_wps = _rows(r21 / "governance/WP-COVERAGE.tsv")
    r21_cases = _rows(r21 / "acceptance/cases.tsv")
    r21_case_by_id = {row["case_id"]: row for row in r21_cases}
    r21_wp_ids = [row["source_wp"] for row in r21_wps]
    r21_new_cases = [
        row for row in r21_cases if int(row["case_id"].split("-")[-1]) >= 316
    ]
    r21_new_ids = [row["case_id"] for row in r21_new_cases]
    if len(r21_wps) != 43 or len(set(r21_wp_ids)) != 43:
        errors.append("R21_WP_BASELINE_INVALID")
    if len(r21_new_ids) != 126 or len(set(r21_new_ids)) != 126:
        errors.append("R21_NEW_AC_BASELINE_INVALID")

    wps = _rows(r22 / "governance/WP-COVERAGE.tsv")
    crs = _rows(r22 / "governance/CR-REGISTER.tsv")
    gates = _rows(r22 / "governance/GATE-TASKS.tsv")
    matrix = _rows(r22 / "governance/WP-ACCEPTANCE-MATRIX.tsv")
    cases = _rows(r22 / "acceptance/cases.tsv")
    new_cases = _rows(r22 / "acceptance/r22-new-acs.tsv")
    dag = _rows(r22 / "dag.tsv")
    tests = _read(r22 / "evidence/R22-PYTEST-RESULTS.json")
    impl_map = _read(r22 / "evidence/R22-WP-IMPLEMENTATION-MAP.json")
    contract = _read(r22 / "full_scope/FULL-IMPLEMENTATION-CONTRACT.json")
    gaps = _read(r22 / "evidence/R22-GAP-CLOSURE.json")
    policy_ref = _read(r22 / "evidence/R22-POLICY-PIN.json")
    receipt = _read(r22 / "evidence/R22-CONSTRUCTION-RECEIPT.json")
    private_eval = _read(r22 / "evidence/R22-PRIVATE-EVAL-RECEIPT.json")
    pa_binding = _read(r22 / "evidence/R22-PA-BINDING.json")
    scope = _read(r22 / "full_scope/scope.json")
    tests_digest = _digest(tests)
    impl_map_digest = _digest(impl_map)
    if _digest(impl_map.get("wp_modules") or {}) != IMPL_MODULES_DIGEST_PIN:
        errors.append("R22_IMPLEMENTATION_MODULES_PIN_MISMATCH")

    by_node = {r["nodeid"]: r["outcome"] for r in tests.get("results", [])}
    for rel in (
        "governance/WP-COVERAGE.tsv", "governance/CR-REGISTER.tsv",
        "governance/WP-ACCEPTANCE-MATRIX.tsv", "governance/GATE-TASKS.tsv",
        "acceptance/cases.tsv", "acceptance/r22-new-acs.tsv", "dag.tsv",
    ):
        dups = _duplicate_headers(r22 / rel)
        if dups:
            errors.append(f"DUPLICATE_TSV_HEADER:{rel}:{','.join(dups)}")

    # 4) Test receipt completeness, uniqueness and claim boundary.
    if tests.get("kind") != "AES_R21_CONSTRUCTION_TEST_RECEIPT":
        errors.append("TEST_RECEIPT_KIND_INVALID")
    if tests.get("ok") is not True or tests.get("status") != "PASS":
        errors.append("TEST_RECEIPT_NOT_PASS")
    if tests.get("claim_ceiling") != CLAIM or tests.get("host_authenticity_verified") is not False:
        errors.append("TEST_RECEIPT_CLAIM_BOUNDARY_INVALID")
    if tests.get("result_count") != len(tests.get("results", [])):
        errors.append("TEST_RECEIPT_RESULT_COUNT_MISMATCH")
    if _duplicate_ids(tests.get("results", []), "nodeid"):
        errors.append("TEST_RECEIPT_DUPLICATE_NODE_IDS")
    if any(r.get("outcome") != "PASSED" for r in tests.get("results", [])):
        errors.append("TEST_RECEIPT_HAS_NON_PASSED_NODE")
    if tests.get("wp_nodes_expected") != 43 or tests.get("wp_nodes_missing") or tests.get("wp_nodes_not_passed"):
        errors.append("TEST_RECEIPT_WP_SET_INVALID")
    if tests.get("ac_nodes_expected") != 126 or tests.get("ac_nodes_missing") or tests.get("ac_nodes_not_passed"):
        errors.append("TEST_RECEIPT_AC_SET_INVALID")
    if tests.get("aes_exit_code") != 0 or tests.get("pa_exit_code") != 0:
        errors.append("TEST_RECEIPT_EXIT_NONZERO")

    # 5) Implementation map is closed over allowed runtime paths and bound to tests.
    map_modules = impl_map.get("wp_modules")
    if impl_map.get("kind") != "AES_R22_WP_IMPLEMENTATION_MAP" or impl_map.get("revision") != REV:
        errors.append("R22_IMPLEMENTATION_MAP_HEADER_INVALID")
    if impl_map.get("wp_count") != 43 or not isinstance(map_modules, dict) \
            or set(map_modules) != set(r21_wp_ids):
        errors.append("R22_IMPLEMENTATION_MAP_INVALID")
    if impl_map.get("test_receipt_digest") != tests_digest:
        errors.append("R22_IMPLEMENTATION_MAP_PYTEST_BINDING_MISMATCH")
    if impl_map.get("claim_ceiling") != CLAIM or impl_map.get("host_authenticity_verified") is not False:
        errors.append("R22_IMPLEMENTATION_MAP_CLAIM_BOUNDARY_INVALID")
    if isinstance(map_modules, dict):
        for wp, refs in map_modules.items():
            if not isinstance(refs, list) or not refs:
                errors.append(f"R22_IMPL_REFS_INVALID:{wp}")
                continue
            if len(set(refs)) != len(refs):
                errors.append(f"R22_IMPL_REFS_DUPLICATE:{wp}")
            for ref in refs:
                if not _allowed_impl_ref(ref, root):
                    errors.append(f"R22_IMPL_REF_NOT_ALLOWED_OR_MISSING:{wp}:{ref}")

    # 6) WP closure counts/statuses/node results/implementation refs.
    if [r["source_wp"] for r in wps] != r21_wp_ids:
        errors.append("WP_IDS_OR_ORDER_INVALID")
    if _duplicate_ids(wps, "source_wp"):
        errors.append("WP_DUPLICATE_IDS")
    if len(wps) != 43:
        errors.append(f"WP_COUNT_INVALID:{len(wps)}")
    if _duplicate_ids(crs, "cr_id"):
        errors.append("CR_DUPLICATE_IDS")
    if len(crs) != 43:
        errors.append(f"CR_COUNT_INVALID:{len(crs)}")
    if _duplicate_ids(gates, "task_id"):
        errors.append("GATE_DUPLICATE_IDS")
    if len(gates) != 7:
        errors.append(f"GATE_COUNT_INVALID:{len(gates)}")
    if _duplicate_ids(matrix, "source_wp"):
        errors.append("MATRIX_DUPLICATE_WP_IDS")
    if len(matrix) != 43:
        errors.append(f"MATRIX_COUNT_INVALID:{len(matrix)}")
    if _duplicate_ids(cases, "case_id"):
        errors.append("AC_DUPLICATE_IDS")
    if len(cases) != 441:
        errors.append(f"AC_COUNT_INVALID:{len(cases)}")
    if _duplicate_ids(new_cases, "case_id"):
        errors.append("NEW_AC_DUPLICATE_IDS")
    if len(new_cases) != 126:
        errors.append(f"NEW_AC_COUNT_INVALID:{len(new_cases)}")
    if _duplicate_ids(dag, "task_id"):
        errors.append("DAG_DUPLICATE_IDS")
    if len(dag) != 288:
        errors.append(f"DAG_COUNT_INVALID:{len(dag)}")

    r21_wp_by_id = {row["source_wp"]: row for row in r21_wps}
    for row in wps:
        wp = row["source_wp"]
        base_wp = r21_wp_by_id.get(wp)
        if row.get("status") != "IMPLEMENTED_TESTED_DONE":
            errors.append(f"WP_STATUS_NOT_DONE:{wp}")
        if row.get("implementation_status") != "DONE":
            errors.append(f"WP_IMPL_NOT_DONE:{wp}")
        if row.get("owner_decision_required") not in ("false", "False", False):
            errors.append(f"WP_OWNER_DECISION_REQUIRED:{wp}")
        expected_node = ""
        if base_wp is not None:
            if row.get("dedicated_wp_acceptance_case") != base_wp.get("dedicated_wp_acceptance_case"):
                errors.append(f"WP_DEDICATED_AC_MISMATCH:{wp}")
            dedicated = r21_case_by_id.get(base_wp.get("dedicated_wp_acceptance_case"))
            if dedicated is not None:
                expected_node = _norm_node(dedicated.get("verification"))
        node = row.get("verification_node")
        if node != expected_node:
            errors.append(f"WP_VERIFICATION_NODE_MISMATCH:{wp}:{node}")
        if not node or by_node.get(node) != "PASSED":
            errors.append(f"WP_NODE_NOT_PASSED:{wp}:{node}")
        refs = (map_modules or {}).get(wp) if isinstance(map_modules, dict) else None
        expected_refs = ",".join(refs) if isinstance(refs, list) else ""
        if row.get("implementation_refs") != expected_refs:
            errors.append(f"WP_IMPLEMENTATION_REFS_MISMATCH:{wp}")
        if row.get("test_receipt_ref") != R22_RECEIPT_REF:
            errors.append(f"WP_TEST_RECEIPT_REF_INVALID:{wp}")
        if row.get("test_receipt_digest") != tests_digest:
            errors.append(f"WP_TEST_RECEIPT_DIGEST_MISMATCH:{wp}")
        for ref in str(row.get("implementation_refs") or "").split(","):
            if not ref or not _allowed_impl_ref(ref, root):
                errors.append(f"WP_IMPL_REF_INVALID:{wp}:{ref}")
        _check_active_status(row.get("status", ""), f"wp:{wp}", errors)
        _check_active_status(row.get("implementation_status", ""), f"wp_impl:{wp}", errors)

    for row in crs:
        cr = row["cr_id"]
        if row.get("status") != "CLOSED_IMPLEMENTED_TESTED" or row.get("implementation_status") != "DONE":
            errors.append(f"CR_NOT_CLOSED_DONE:{cr}")
        _check_active_status(row.get("status", ""), f"cr:{cr}", errors)
        _check_active_status(row.get("implementation_status", ""), f"cr_impl:{cr}", errors)
    for row in gates:
        if row.get("status") != "GATE_PASSED" or row.get("implementation_status") != "DONE":
            errors.append(f"GATE_NOT_PASSED:{row.get('task_id')}")
        _check_active_status(row.get("status", ""), f"gate:{row.get('task_id')}", errors)
    for row in matrix:
        if row.get("status") != "VERIFIED_DONE":
            errors.append(f"MATRIX_NOT_DONE:{row.get('source_wp')}")
        _check_active_status(row.get("status", ""), f"matrix:{row.get('source_wp')}", errors)
    for row in dag:
        if row.get("completion_status") != "DONE":
            errors.append(f"DAG_TASK_NOT_DONE:{row.get('task_id')}")
        _check_active_status(row.get("completion_status", ""), f"dag:{row.get('task_id')}", errors)

    # 7) Acceptance rows are exact carried content; new AC nodes match sealed r21
    # case -> verification mappings rather than an arbitrary PASS node.
    inherited = 0
    r22_case_ids = [row["case_id"] for row in cases]
    if set(r22_case_ids) != set(r21_case_by_id):
        errors.append("R22_AC_ID_SET_MISMATCH")
    for row in cases:
        cid = row["case_id"]
        source_case = r21_case_by_id.get(cid)
        if source_case is None:
            errors.append(f"R22_AC_UNKNOWN:{cid}")
            continue
        for field in ("phase", "requirement", "expected", "verification"):
            if row.get(field) != source_case.get(field):
                errors.append(f"R22_AC_CONTENT_TAMPER:{cid}:{field}")
        num = int(cid.split("-")[-1])
        if num >= 316:
            expected_node = _norm_node(source_case.get("verification"))
            if row.get("status") != "PASS":
                errors.append(f"NEW_AC_NOT_PASS:{cid}")
            node = row.get("r22_verification_node")
            if node != expected_node:
                errors.append(f"NEW_AC_NODE_MISMATCH:{cid}:{node}")
            if not node or by_node.get(node) != "PASSED":
                errors.append(f"NEW_AC_NODE_NOT_PASSED:{cid}:{node}")
            if row.get("r22_receipt_ref") != R22_RECEIPT_REF:
                errors.append(f"NEW_AC_RECEIPT_REF_INVALID:{cid}")
        else:
            if row.get("status") != "INHERITED_PASS_TESTED_FROM_R20":
                errors.append(f"INHERITED_AC_INVALID:{cid}")
            if row.get("r22_verification_node") != "":
                errors.append(f"INHERITED_AC_NODE_MUST_BE_EMPTY:{cid}")
            if row.get("r22_receipt_ref") != INHERITED_RECEIPT_REF:
                errors.append(f"INHERITED_AC_RECEIPT_REF_INVALID:{cid}")
            inherited += 1
        _check_active_status(row.get("status", ""), f"ac:{cid}", errors)
    if inherited != 315:
        errors.append(f"INHERITED_AC_COUNT_INVALID:{inherited}")
    filtered_new = [
        row for row in cases if int(row["case_id"].split("-")[-1]) >= 316
    ]
    if _headers(r22 / "acceptance/r22-new-acs.tsv") != _headers(r22 / "acceptance/cases.tsv"):
        errors.append("NEW_AC_HEADER_MISMATCH")
    if new_cases != filtered_new:
        errors.append("NEW_AC_ROWS_DIFFER_FROM_CASES")
    if [row.get("case_id") for row in new_cases] != r21_new_ids:
        errors.append("NEW_AC_IDS_OR_ORDER_INVALID")
    for row in new_cases:
        if row.get("status") != "PASS":
            errors.append(f"NEW_AC_FILE_NOT_PASS:{row.get('case_id')}")
        _check_active_status(row.get("status", ""), f"new_ac:{row.get('case_id')}", errors)

    # 8) Scope / authority / source validation through the AES allowlist and
    # explicit r22 identity binding (r21 authority is not interchangeable).
    sys.path.insert(0, str(root / "src"))
    from aes.full_scope import validate_scope_contract, _subject_from_root
    scope_errors = validate_scope_contract(scope, root=root)
    if scope_errors:
        errors.extend(f"R22_SCOPE_ERROR:{e}" for e in scope_errors)
    r21_scope = _read(r21 / "full_scope/scope.json")
    expected_parent_scope = _digest({k: v for k, v in r21_scope.items() if k != "contract_digest"})
    scope_contract_digest = scope.get("contract_digest")
    actual_scope_digest = _digest({k: v for k, v in scope.items() if k != "contract_digest"})
    if scope_contract_digest != actual_scope_digest:
        errors.append("R22_SCOPE_CONTRACT_DIGEST_MISMATCH")
    if scope.get("scope_revision") != 22 or scope.get("mission_id") != "aes-r21-full-construction-20261227":
        errors.append("R22_SCOPE_MISSION_OR_REVISION_INVALID")
    if scope.get("parent_scope_digest") != expected_parent_scope:
        errors.append("R22_SCOPE_PARENT_DIGEST_INVALID")
    if scope.get("owner_authority_ref") != R22_AUTH_REF:
        errors.append("R22_SCOPE_AUTHORITY_REF_INVALID")
    elif (root / R22_AUTH_REF).is_file() and scope.get("owner_authority_sha256") != _sha(root / R22_AUTH_REF):
        errors.append("R22_SCOPE_AUTHORITY_SHA_MISMATCH")
    if scope.get("source_manifest_ref") != R21_SOURCE_MANIFEST_REF:
        errors.append("R22_SCOPE_SOURCE_MANIFEST_REF_INVALID")
    elif (root / R21_SOURCE_MANIFEST_REF).is_file() and scope.get("source_manifest_sha256") != _sha(
            root / R21_SOURCE_MANIFEST_REF):
        errors.append("R22_SCOPE_SOURCE_MANIFEST_SHA_MISMATCH")
    actual_subject_digest, actual_subject_count = _subject_from_root(root)

    # 9) Full implementation contract is recomputed and semantically enforced.
    contract_digest = contract.get("contract_digest")
    if contract_digest != _digest({k: v for k, v in contract.items() if k != "contract_digest"}):
        errors.append("R22_IMPLEMENTATION_CONTRACT_DIGEST_MISMATCH")
    r21_contract_path = r21 / "full_scope/FULL-IMPLEMENTATION-CONTRACT.json"
    if contract.get("schema_version") != 1 \
            or contract.get("kind") != "AES_R22_FULL_IMPLEMENTATION_CLOSURE_CONTRACT" \
            or contract.get("revision") != REV:
        errors.append("R22_IMPLEMENTATION_CONTRACT_HEADER_INVALID")
    if contract.get("goal_id") != "G-AES-R21-FULL-CONSTRUCTION-20261227" \
            or contract.get("plan_id") != "P-AES-R21-CONSTRUCTION-R1":
        errors.append("R22_IMPLEMENTATION_CONTRACT_GOAL_OR_PLAN_INVALID")
    if contract.get("parent_contract_ref") != "evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json":
        errors.append("R22_IMPLEMENTATION_CONTRACT_PARENT_REF_INVALID")
    if contract.get("parent_contract_sha256") != _sha(r21_contract_path):
        errors.append("R22_IMPLEMENTATION_CONTRACT_PARENT_SHA_MISMATCH")
    if contract.get("parent_r21_tree_digest") != R21_TREE_PIN:
        errors.append("R22_IMPLEMENTATION_CONTRACT_PARENT_TREE_INVALID")
    if contract.get("r22_scope_digest") != scope_contract_digest:
        errors.append("R22_IMPLEMENTATION_CONTRACT_SCOPE_BINDING_MISMATCH")
    if contract.get("required_wp_count") != 43 or contract.get("required_wp_ids") != r21_wp_ids:
        errors.append("R22_IMPLEMENTATION_CONTRACT_WP_SET_INVALID")
    if contract.get("required_ac_count") != 126 or contract.get("required_ac_ids") != r21_new_ids:
        errors.append("R22_IMPLEMENTATION_CONTRACT_AC_SET_INVALID")
    for key in ("full_quantity_required", "all_wps_done", "all_new_acs_passed"):
        if contract.get(key) is not True:
            errors.append(f"R22_IMPLEMENTATION_CONTRACT_FALSE:{key}")
    for key in ("scope_reduction_allowed", "partial_acceptance_allowed"):
        if contract.get(key) is not False:
            errors.append(f"R22_IMPLEMENTATION_CONTRACT_MUST_BE_FALSE:{key}")
    if contract.get("candidate_subject_digest") != actual_subject_digest \
            or contract.get("candidate_subject_file_count") != actual_subject_count:
        errors.append("R22_IMPLEMENTATION_CONTRACT_SUBJECT_DRIFT")
    if contract.get("pytest_receipt_digest") != tests_digest:
        errors.append("R22_IMPLEMENTATION_CONTRACT_PYTEST_BINDING_MISMATCH")
    pa_gate_path = root.parent / "AES-PA-ASES/src/pa_ases/policy_gate.py"
    actual_pa_gate_sha = _sha(pa_gate_path) if pa_gate_path.is_file() else None
    if actual_pa_gate_sha is None:
        errors.append("PA_POLICY_GATE_MISSING")
    elif pa_binding.get("policy_gate_sha256") != actual_pa_gate_sha:
        errors.append("PA_POLICY_GATE_SHA_MISMATCH")
    if pa_binding.get("kind") != "AES_R22_PA_GATE_BINDING" \
            or pa_binding.get("revision") != REV \
            or pa_binding.get("policy_gate_ref") != "AES-PA-ASES/src/pa_ases/policy_gate.py":
        errors.append("PA_BINDING_HEADER_INVALID")
    if pa_binding.get("claim_ceiling") != CLAIM \
            or pa_binding.get("host_authenticity_verified") is not False:
        errors.append("PA_BINDING_CLAIM_BOUNDARY_INVALID")
    aes_lock = _read(root / "core/AES.lock.json")
    pa_lock = (aes_lock.get("components") or {}).get("AES-PA-ASES") or {}
    for key, lock_key in (
        ("pa_source_commit", "source_commit"),
        ("pa_source_tree", "source_tree"),
        ("pa_runtime_payload_sha256", "runtime_payload_sha256"),
    ):
        if not pa_binding.get(key) or pa_binding.get(key) != pa_lock.get(lock_key):
            errors.append(f"PA_BINDING_LOCK_MISMATCH:{key}")
    if contract.get("pa_policy_gate_sha256") != actual_pa_gate_sha:
        errors.append("R22_IMPLEMENTATION_CONTRACT_PA_BINDING_MISMATCH")
    if contract.get("private_eval_receipt_digest") != private_eval.get("digest"):
        errors.append("R22_IMPLEMENTATION_CONTRACT_PRIVATE_EVAL_BINDING_MISMATCH")
    if contract.get("claim_ceiling") != CLAIM or contract.get("host_authenticity_verified") is not False:
        errors.append("R22_IMPLEMENTATION_CONTRACT_CLAIM_BOUNDARY_INVALID")

    # 10) Gap closure: row-level statuses, not only the aggregate counter.
    if gaps.get("kind") != "AES_R22_GAP_CLOSURE" or gaps.get("revision") != REV:
        errors.append("R22_GAP_CLOSURE_HEADER_INVALID")
    if gaps.get("engineering_gaps_open") != 0:
        errors.append("R22_ENGINEERING_GAPS_OPEN")
    gap_rows = gaps.get("gaps")
    if not isinstance(gap_rows, list) or len(gap_rows) != len(EXPECTED_GAP_IDS):
        errors.append("R22_GAP_ROWS_INVALID")
    else:
        if [g.get("id") for g in gap_rows if isinstance(g, dict)] != list(EXPECTED_GAP_IDS):
            errors.append("R22_GAP_IDS_INVALID")
        for gap in gap_rows:
            if not isinstance(gap, dict):
                errors.append("R22_GAP_ROW_NOT_OBJECT")
                continue
            status = str(gap.get("status") or "").upper()
            if status not in ALLOWED_GAP_STATUSES:
                errors.append(f"R22_GAP_STATUS_NOT_CLOSED:{gap.get('id')}:{status}")
            for token in FORBIDDEN_GAP_TOKENS:
                if token in status:
                    errors.append(f"R22_GAP_STATUS_ACTIVE_TOKEN:{gap.get('id')}:{token}")
            if not str(gap.get("resolution") or "").strip():
                errors.append(f"R22_GAP_RESOLUTION_MISSING:{gap.get('id')}")
    if gaps.get("claim_ceiling") != CLAIM or gaps.get("host_authenticity_verified") is not False \
            or gaps.get("production_release") is not False:
        errors.append("R22_GAP_CLOSURE_CLAIM_BOUNDARY_INVALID")

    # 11) Policy pin lock/copy/evidence equality.
    pin_path = root / "core/OWNER_POLICY.lock.json"
    pin = _read(pin_path)
    policy_copy_path = root / str(pin.get("policy_copy_ref") or "")
    policy = _read(policy_copy_path)
    actual_policy_digest = _digest(policy)
    if actual_policy_digest != POLICY_DIGEST_PIN or pin.get("policy_digest") != actual_policy_digest:
        errors.append("POLICY_PIN_DIGEST_MISMATCH")
    if pin.get("claim_ceiling") != CLAIM or pin.get("host_authenticity_verified") is not False:
        errors.append("POLICY_PIN_CLAIM_BOUNDARY_INVALID")
    sealed_policy_path = root / str(pin.get("policy_ref") or "")
    schema_path = root / str(pin.get("schema_ref") or "")
    if not sealed_policy_path.is_file() or pin.get("raw_file_sha256") != _sha(sealed_policy_path):
        errors.append("POLICY_PIN_RAW_FILE_SHA_MISMATCH")
    if not schema_path.is_file() or pin.get("schema_sha256") != _sha(schema_path):
        errors.append("POLICY_PIN_SCHEMA_SHA_MISMATCH")
    if policy_ref.get("kind") != "AES_R22_POLICY_PIN_REFERENCE" \
            or policy_ref.get("revision") != REV:
        errors.append("R22_POLICY_PIN_REFERENCE_HEADER_INVALID")
    if policy_ref.get("policy_pin_ref") != "core/OWNER_POLICY.lock.json":
        errors.append("R22_POLICY_PIN_REF_PATH_INVALID")
    if policy_ref.get("policy_pin_sha256") != _sha(pin_path):
        errors.append("R22_POLICY_PIN_REF_SHA_MISMATCH")
    if policy_ref.get("policy_digest") != actual_policy_digest \
            or policy_ref.get("policy_id") != pin.get("policy_id") \
            or policy_ref.get("policy_version") != pin.get("policy_version"):
        errors.append("R22_POLICY_PIN_REF_BINDING_MISMATCH")
    if policy_ref.get("claim_ceiling") != CLAIM \
            or policy_ref.get("host_authenticity_verified") is not False:
        errors.append("R22_POLICY_PIN_REF_CLAIM_BOUNDARY_INVALID")

    # 12) Private evaluation receipt is sealed, bound to real corpus sources
    # and backed by executed attempt/mutant receipts (not caller labels).
    private_eval_digest = private_eval.get("digest")
    try:
        from aes.r21 import evaluation
        evaluation.validate_private_eval_receipt(private_eval)
        if private_eval.get("claim_ceiling") != CLAIM \
                or private_eval.get("host_authenticity_verified") is not False:
            errors.append("PRIVATE_EVAL_CLAIM_BOUNDARY_INVALID")
        if private_eval.get("k") != 2 or private_eval.get("identical_frozen_tasks") is not True:
            errors.append("PRIVATE_EVAL_K_OR_FREEZE_INVALID")
        tasks = evaluation.build_real_private_eval_tasks(root.parent)
        oracle_specs = {
            t["task_id"]: {
                "probe": t["probe"],
                "expected_verdict": t["expected_verdict"],
                "expected_code": t["expected_code"],
                "oracle_version": 1,
            } for t in tasks
        }
        mutants = evaluation.default_critical_mutants(tasks)
        corpus = evaluation.freeze_eval_corpus(
            tasks, oracle_specs=oracle_specs, critical_mutants=mutants)
        if private_eval.get("corpus_digest") != corpus.get("digest") \
                or private_eval.get("tasks_digest") != corpus.get("tasks_digest") \
                or private_eval.get("oracle_digest") != corpus.get("oracle_digest") \
                or private_eval.get("critical_mutant_digest") != corpus.get("critical_mutant_digest"):
            errors.append("PRIVATE_EVAL_CORPUS_BINDING_MISMATCH")
        # Recompute summaries/metrics from raw attempts, enforce exact
        # arm x task x attempt coverage, and re-execute every attempt and
        # semantic mutant against the real frozen corpus.
        evaluation.verify_private_eval_receipt_consistency(
            private_eval, tasks=tasks, reexecute=True, mutant_specs=mutants)
        metrics = private_eval.get("metrics") or {}
        if metrics.get("pass_pow_k") != 1.0 or metrics.get("false_completion_rate") != 0.0 \
                or metrics.get("critical_mutant_kill_rate") != 1.0:
            errors.append("PRIVATE_EVAL_METRICS_NOT_EXECUTED_PASS")
        baseline = private_eval.get("baseline") or {}
        candidate = private_eval.get("candidate") or {}
        if baseline.get("tasks_measured") != len(tasks) \
                or candidate.get("tasks_measured") != len(tasks):
            errors.append("PRIVATE_EVAL_TASK_COVERAGE_INVALID")
    except Exception as exc:  # noqa: BLE001 - any eval binding failure is a FAIL
        code = getattr(exc, "code", type(exc).__name__)
        errors.append(f"PRIVATE_EVAL_BINDING_INVALID:{code}")

    # 13) Construction receipt binds every semantic digest and the candidate.
    stored = receipt.get("receipt_digest")
    if stored != _digest({k: v for k, v in receipt.items() if k != "receipt_digest"}):
        errors.append("R22_RECEIPT_DIGEST_MISMATCH")
    if receipt.get("kind") != "AES_R22_CONSTRUCTION_RECEIPT" or receipt.get("revision") != REV:
        errors.append("R22_RECEIPT_HEADER_INVALID")
    if receipt.get("status") != "ALL_43_WPS_IMPLEMENTED_AND_TESTED" or receipt.get("wp_count") != 43:
        errors.append("R22_RECEIPT_STATUS_INVALID")
    if receipt.get("wp_nodes_expected") != 43 or receipt.get("wp_nodes_missing") \
            or receipt.get("wp_nodes_not_passed"):
        errors.append("R22_RECEIPT_WP_NODES_INVALID")
    if receipt.get("ac_nodes_expected") != 126 or receipt.get("ac_nodes_missing") \
            or receipt.get("ac_nodes_not_passed"):
        errors.append("R22_RECEIPT_AC_NODES_INVALID")
    if receipt.get("pytest_receipt_digest") != tests_digest:
        errors.append("R22_RECEIPT_PYTEST_BINDING_MISMATCH")
    if receipt.get("pytest_aes_exit_code") != 0 or receipt.get("pytest_pa_exit_code") != 0:
        errors.append("R22_RECEIPT_PYTEST_EXIT_INVALID")
    if receipt.get("r21_parent_tree_digest") != R21_TREE_PIN:
        errors.append("R22_RECEIPT_R21_PARENT_TREE_INVALID")
    if receipt.get("r22_scope_digest") != scope_contract_digest:
        errors.append("R22_RECEIPT_SCOPE_DIGEST_MISMATCH")
    if receipt.get("implementation_map_digest") != impl_map_digest:
        errors.append("R22_RECEIPT_IMPLEMENTATION_MAP_DIGEST_MISMATCH")
    if receipt.get("private_eval_receipt_digest") != private_eval_digest:
        errors.append("R22_RECEIPT_PRIVATE_EVAL_BINDING_MISMATCH")
    if receipt.get("pa_policy_gate_sha256") != actual_pa_gate_sha:
        errors.append("R22_RECEIPT_PA_BINDING_MISMATCH")
    if receipt.get("candidate_subject_digest") != actual_subject_digest \
            or receipt.get("candidate_subject_file_count") != actual_subject_count:
        errors.append("R22_CANDIDATE_SUBJECT_DRIFT")
    if receipt.get("claim_ceiling") != CLAIM or receipt.get("host_authenticity_verified") is not False \
            or receipt.get("formal_qualification") is not False \
            or receipt.get("production_release") is not False:
        errors.append("R22_RECEIPT_CLAIM_BOUNDARY_INVALID")

    # 14) Claim ceiling scan on active JSON flags.
    for path in (r22 / "evidence").glob("*.json"):
        try:
            doc = _read(path)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(doc, dict):
            if doc.get("host_authenticity_verified") not in (None, False):
                errors.append(f"OVERCLAIM_HOST_AUTH:{path.name}")
            if doc.get("claim_ceiling") not in (None, CLAIM):
                errors.append(f"OVERCLAIM_CEILING:{path.name}")

    result = {
        "schema_version": 1,
        "kind": "AES_AMBP_R22_SELF_CHECK",
        "revision": REV,
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL",
        "errors": sorted(set(errors)),
        "counts": {
            "wps_done": sum(1 for r in wps if r.get("implementation_status") == "DONE"),
            "new_acs_passed": sum(1 for r in cases if int(r["case_id"].split("-")[-1]) >= 316 and r.get("status") == "PASS"),
            "inherited_acs": inherited,
            "gates_done": sum(1 for r in gates if r.get("status") == "GATE_PASSED"),
            "dag_done": sum(1 for r in dag if r.get("completion_status") == "DONE"),
            "test_nodes": len(tests.get("results", [])),
        },
        "r21_sealed_tree_digest": r21_tree,
        "r21_sealed_file_count": r21_count,
        "r21_validator_ok": bool(isinstance(r21_receipt, dict) and r21_receipt.get("ok") is True),
        "r22_receipt_digest": stored,
        "r22_scope_digest": scope_contract_digest,
        "r22_contract_digest": contract_digest,
        "implementation_map_digest": impl_map_digest,
        "private_eval_receipt_digest": private_eval_digest,
        "pa_policy_gate_sha256": actual_pa_gate_sha,
        "policy_digest": actual_policy_digest,
        "candidate_subject_digest": actual_subject_digest,
        "candidate_subject_file_count": actual_subject_count,
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "runtime_version_carried": "1.1.2",
    }
    result["receipt_digest"] = _digest(result)
    return result


def validate(root: Path) -> dict:
    root = Path(root).resolve()
    try:
        return _validate(root)
    except Exception as exc:  # noqa: BLE001 - malformed evidence fails closed
        return _failure_result([f"VALIDATOR_EXCEPTION:{type(exc).__name__}:{exc}"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(DEFAULT_REPO))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    result = validate(Path(args.root))
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
