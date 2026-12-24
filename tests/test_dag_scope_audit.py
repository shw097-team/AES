import csv
import copy
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aes import v1_audit


def test_validate_v1_write_scopes_current_dag_and_rejects_invalid_tokens():
    with (ROOT / "AMBP/dag.tsv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert v1_audit.validate_v1_write_scopes(ROOT, rows) == []

    broad = [{"task_id": "T150",
              "write_scope": "AES-CKRS;input corpus;v1/tests"}]
    errs = v1_audit.validate_v1_write_scopes(ROOT, broad)
    assert "OWNERSHIP_WRITE_SCOPE_TOO_BROAD:T150:AES-CKRS" in errs
    assert "OWNERSHIP_WRITE_SCOPE_TOO_BROAD:T150:input corpus" in errs
    assert "OWNERSHIP_V1_TEST_SCOPE_MISSING:T150" in errs
    assert "OWNERSHIP_CHILD_CANONICAL_SCOPE_MISSING:T150:AES-CKRS" in errs

    missing = [{"task_id": "T150",
                "write_scope": "v1/tests/test_req_107_positive.py;"
                               "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/does_not_exist.py"}]
    errs = v1_audit.validate_v1_write_scopes(ROOT, missing)
    assert any("OWNERSHIP_WRITE_SCOPE_PATH_MISSING:T150:" in e for e in errs)

    dual = [{"task_id": "T162",
             "write_scope": "v1/tests/test_req_109_positive.py;"
                            "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py;"
                            "AES-PA-ASES/src/pa_ases/compiler_v1.py"}]
    errs = v1_audit.validate_v1_write_scopes(ROOT, dual)
    assert "OWNERSHIP_DUAL_CHILD_SCOPE:T162" in errs


def test_validate_v1_write_scopes_rejects_normalization_bypasses():
    probes = [
        ("T198", "v1/tests/"),
        ("T150", "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/;v1/tests/"),
        ("T162", "AES-PA-ASES/src/pa_ases/;v1/tests/"),
        ("T186", "src/aes/;v1/tests/"),
        ("T138", "./AMBP;v1/tests/"),
        ("T138", "v1/tests\\test_req_107_positive.py"),
        ("T198", "v1/tests/test_req_107_positive.py."),
        ("T186", "src/aes/v1_audit.py.;v1/tests/test_req_107_positive.py"),
    ]
    for tid, scope in probes:
        errs = v1_audit.validate_v1_write_scopes(
            ROOT, [{"task_id": tid, "write_scope": scope}])
        assert errs, (tid, scope)


def test_validate_v1_write_scopes_rejects_duplicate_and_malformed_rows():
    with (ROOT / "AMBP/dag.tsv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    bad_dup = dict(next(r for r in rows if r["task_id"] == "T150"))
    bad_dup["write_scope"] = "AES-CKRS;v1/tests"
    errs = v1_audit.validate_v1_write_scopes(ROOT, [bad_dup] + rows)
    assert "OWNERSHIP_DAG_DUPLICATE_TASK:T150" in errs
    assert any("OWNERSHIP_WRITE_SCOPE_TOO_BROAD:T150" in e for e in errs)
    bad_id = v1_audit.validate_v1_write_scopes(
        ROOT, [{"task_id": "BAD", "write_scope": "v1/tests/test_req_107_positive.py"}])
    assert any(e.startswith("OWNERSHIP_DAG_TASK_ID_INVALID") for e in bad_id)


def test_validate_ownership_map_requires_all_mandatory_sections():
    base = json.loads((ROOT / "AMBP/governance/OWNERSHIP-ENFORCEMENT.json").read_text(
        encoding="utf-8"))
    assert v1_audit.validate_ownership_map(ROOT, base) == []
    assert "OWNERSHIP_ENFORCEMENT_EMPTY" in v1_audit.validate_ownership_map(ROOT, {})
    assert "OWNERSHIP_ENFORCEMENT_NOT_OBJECT" in v1_audit.validate_ownership_map(ROOT, [])
    for section in ("aes_adapters", "capability_owners", "child_domain_crs"):
        changed = copy.deepcopy(base)
        changed[section] = {}
        errs = v1_audit.validate_ownership_map(ROOT, changed)
        assert errs and any(section in e for e in errs), (section, errs)
    changed = copy.deepcopy(base)
    changed["owners"]["AES"] = {}
    assert any("AES" in e for e in v1_audit.validate_ownership_map(ROOT, changed))
    changed = copy.deepcopy(base)
    changed["aes_adapters"].pop("knowledge_v1")
    assert "OWNERSHIP_ADAPTER_DEFINITION_MISSING:knowledge_v1" in (
        v1_audit.validate_ownership_map(ROOT, changed))


def test_audit_single_owner_fails_closed_on_empty_ownership_map(tmp_path):
    root = tmp_path / "AES"
    for rel in (
        "core/profiles/aes-joint.json",
        "core/AES.lock.json",
        "AMBP/sources.json",
        "AMBP/dag.tsv",
        "AMBP/bundle/dag.tsv",
        "AMBP/r14/dag.tsv",
        "AMBP/full_scope/scope.json",
        "AMBP/governance/CR-REGISTER.tsv",
        "AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md",
    ):
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst)
    (root / "AMBP/governance/OWNERSHIP-ENFORCEMENT.json").write_text(
        "{}\n", encoding="utf-8")
    res = v1_audit.audit_single_owner(root)
    assert res["ok"] is False and res["status"] == "FAIL_CLOSED"
    assert "OWNERSHIP_ENFORCEMENT_EMPTY" in res["blocking_findings"]
    assert "OWNERSHIP_ENFORCEMENT_KIND_INVALID" in res["blocking_findings"]
