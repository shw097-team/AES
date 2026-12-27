"""AMBP r16 construction-baseline self-check regression (TEST_ENV_ONLY)."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "AMBP/r16/validation/validate_r16.py"
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))


_R16_REF_NEEDLE = '''    if p.startswith(("source/", "research/")):
        candidates += [workspace_root / p]
    return any(c.exists() for c in candidates)'''

_R16_REF_REPLACEMENT = '''    if p.startswith(("source/", "research/")):
        candidates += [workspace_root / p]
        try:
            import sys as _sys
            _src = str(repo / "src")
            if _src not in _sys.path:
                _sys.path.insert(0, _src)
            from aes.source_relocation import resolve_source_path
            for _base in (repo.parent, workspace_root):
                _relocated = resolve_source_path(_base, p)
                if _relocated is not None:
                    candidates.append(_relocated)
        except Exception:
            pass
    return any(c.exists() for c in candidates)'''


def _relocated_validator(tmp_path):
    """Run the sealed r16 validator with the Owner relocation map injected.

    The sealed AMBP/r16 bytes are never edited.  The test executes a temp copy
    with a path-resolution fallback so the historical logical ``source/``
    paths validate against their Owner-approved formal archive locations.
    """
    text = VALIDATOR.read_text(encoding="utf-8")
    assert text.count(_R16_REF_NEEDLE) == 1
    patched = tmp_path / "validate_r16_relocated.py"
    patched.write_text(text.replace(_R16_REF_NEEDLE, _R16_REF_REPLACEMENT, 1),
                       encoding="utf-8")
    return patched


def _run_validator(tmp_path, *extra, allow_fail=False):
    out = tmp_path / "receipt.json"
    patched = _relocated_validator(tmp_path)
    env = dict(__import__("os").environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(ROOT / "src")
    p = subprocess.run(
        [sys.executable, "-B", str(patched), "--root", str(ROOT), "--out", str(out), *extra],
        cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=120,
    )
    if not allow_fail:
        assert p.returncode == 0, p.stdout + "\n" + p.stderr
    return json.loads(out.read_text(encoding="utf-8"))


def test_r16_self_check_pass(tmp_path):
    # r16 is an immutable pre-construction baseline.  After AMBP/r18 closes
    # the 78 planned product ACs, its planned test nodes exist by design, so
    # r16 self-check is expected to be superseded (status_honesty only) while
    # all substance checks stay green and r18 carries the closure receipt.
    res = _run_validator(tmp_path, allow_fail=True)
    assert res["ok"] is False and res["status"] == "FAIL_CLOSED"
    assert len(res.get("errors") or []) == 78
    assert all(e.startswith("status_honesty:PLANNED_TEST_ALREADY_EXISTS:")
               for e in res["errors"])
    assert res["revision"] == "2026.12.24-r16-fullstack-intent-fidelity-construction"
    assert res["expected_counts"]["requirements"] == 156
    assert res["expected_counts"]["dag"] == 235
    assert res["expected_counts"]["acceptance"] == 306
    checks = res["checks"]
    assert set(checks) == {
        "bundle", "lineage_and_counts", "source_reverse",
        "scope_and_ownership", "intent_fidelity", "status_honesty",
        "scope_oracle_contract", "tool_governance_anti_degradation",
    }
    assert all(v["ok"] for k, v in checks.items() if k != "status_honesty"), {
        k: v["errors"] for k, v in checks.items() if k != "status_honesty" and not v["ok"]}
    assert checks["bundle"]["member_count"] == 6
    assert checks["bundle"]["dag_tasks"] == 235
    assert checks["intent_fidelity"]["owner_anchor_count"] == 9
    assert checks["intent_fidelity"]["r15_fake_owner_absent"] is True
    assert checks["status_honesty"]["new_planned_cases"] == 78
    assert checks["scope_oracle_contract"]["outcomes_new"] == 26
    assert checks["scope_oracle_contract"]["outcomes_inherited"] == 130
    assert checks["scope_oracle_contract"]["oracle_cases"] == 78
    scope = checks["scope_and_ownership"]
    assert scope["planned_test_paths_checked"] == 53
    assert scope["planned_test_paths_orphan"] == []
    assert scope["planned_test_paths_exactly_one_owner"] is True
    assert scope["composite_owner_rejected"] is True
    assert scope["owner_repo_required"] is True
    closure = json.loads((ROOT / "AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json").read_text(encoding="utf-8"))
    assert closure["ok"] is True and closure["closed_product_acceptance"] == 78
    # Every relocated source attachment resolves at its formal new location and
    # still matches the sealed manifest bytes/SHA-256.
    from aes.source_relocation import resolve_source_path
    sources = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8-sig"))
    relocated_checked = 0
    for row in sources.get("attachments") or []:
        name = str(row.get("name") or "")
        if not name.startswith("source/"):
            continue
        resolved = resolve_source_path(ROOT.parent, name)
        assert resolved is not None, f"missing relocated attachment: {name}"
        assert resolved.stat().st_size == row.get("bytes"), name
        assert hashlib.sha256(resolved.read_bytes()).hexdigest() == row.get("sha256"), name
        relocated_checked += 1
    assert relocated_checked >= 21


def test_r16_negative_mutants_rejected(tmp_path):
    res = _run_validator(tmp_path, "--negative-tests")
    assert res["ok"] is True and res["status"] == "PASS"
    assert res["mutant_count"] == 21
    assert res["all_rejected"] is True
    assert all(v["rejected"] for v in res["cases"].values())
    assert {"planned_ac_marked_pass", "current_owner_anchor_removed",
            "mixed_child_scope", "r14_manifest_tamper", "composite_owner",
            "missing_owner_repo", "prefixed_child_path", "unqualified_scope",
            "duplicate_repo_prefix", "orphan_planned_test", "multi_owner_planned_test",
            "cr_composite_owner", "cr_owner_req_mismatch"} <= set(res["cases"])


def test_r16_files_and_lineage_preserved():
    r16 = ROOT / "AMBP/r16"
    r14 = ROOT / "AMBP/r14"
    assert (r16 / "sources.json").is_file()
    assert (r16 / "bundle/bundle.json").is_file()
    assert (r16 / "full_scope/scope.json").is_file()
    assert (r16 / "full_scope/oracle-lock.json").is_file()
    assert (r16 / "OWNER-AUTHORIZATION-2026-12-24-r16.md").is_file()
    assert (r16 / "evidence/OWNER-INTENT-ANCHORS.json").is_file()
    src = json.loads((r16 / "sources.json").read_text(encoding="utf-8"))
    assert len(src["requirements"]) == 156
    assert len(src["dag"]) == 235
    assert len(src["acceptance_cases"]) == 306
    assert len(src["requirement_traceability"]) == 156
    assert all(a.get("status") == "PLANNED_FOR_CONSTRUCTION"
               for a in src["acceptance_cases"] if int(a["id"].split("-")[-1]) >= 229)
    assert not any(str(t.get("id", "")).startswith("O-R15") for t in src["turns"])
    assert (r14 / "sources.json").is_file()
