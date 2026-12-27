"""AMBP r17 fail-closed validator and additive audit tests (TEST_ENV_ONLY)."""
from __future__ import annotations

import csv
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
VAL = REPO / "AMBP/r19/validation/validate_r17.py"

_REF_NEEDLE = '''    elif base.startswith(("source/", "research/")):
        p = workspace_root / base
    else:
        p = repo / base
    if not p.is_file():
        return False'''

_REF_REPLACEMENT = '''    elif base.startswith(("source/", "research/")):
        p = workspace_root / base
        if not p.is_file():
            _src = str(repo / "src")
            if _src not in sys.path:
                sys.path.insert(0, _src)
            from aes.source_relocation import resolve_source_path
            _relocated = resolve_source_path(workspace_root, base)
            if _relocated is not None:
                p = _relocated
    else:
        p = repo / base
    if not p.is_file():
        return False'''

_ATTACHMENT_NEEDLE = '''        else:
            p = (repo / name[len("AES/"):]) if name.startswith("AES/") else (workspace_root / name)
            if not p.is_file():
                unresolved_attachments += 1'''

_ATTACHMENT_REPLACEMENT = '''        else:
            p = (repo / name[len("AES/"):]) if name.startswith("AES/") else (workspace_root / name)
            if not p.is_file() and not name.startswith("AES/"):
                _src = str(repo / "src")
                if _src not in sys.path:
                    sys.path.insert(0, _src)
                from aes.source_relocation import resolve_source_path
                _relocated = resolve_source_path(workspace_root, name)
                if _relocated is not None:
                    p = _relocated
            if not p.is_file():
                unresolved_attachments += 1'''


def _module():
    # Sealed AMBP/r19 validator bytes stay untouched.  Load a temp-memory copy
    # with the Owner relocation map injected so historical logical source
    # paths resolve to the formal archive location and still hash-check.
    source = VAL.read_text(encoding="utf-8")
    assert source.count(_REF_NEEDLE) == 1
    assert source.count(_ATTACHMENT_NEEDLE) == 1
    source = source.replace(_REF_NEEDLE, _REF_REPLACEMENT, 1)
    source = source.replace(_ATTACHMENT_NEEDLE, _ATTACHMENT_REPLACEMENT, 1)
    spec = importlib.util.spec_from_loader(
        "validate_r17_testmod", loader=None, origin=str(VAL))
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = str(VAL)
    exec(compile(source, str(VAL), "exec"), mod.__dict__)
    return mod


def _copy_r17(root: Path) -> Path:
    d = root / "r17"
    shutil.copytree(REPO / "AMBP/r17", d)
    return d


def _errors(rec) -> list[str]:
    return list(rec.get("errors") or [])


def _assert_r17_historical_superseded(rec):
    """r17's immutable baseline stays PLANNED; r18 closes the 78 ACs.

    Once the owner-repo tests exist, the historical r17 validator is expected
    to report exactly the 78 PLANNED_TEST_ALREADY_EXISTS items.  All other
    r17 checks and the additive r18 closure receipt must still be green.
    """
    errs = _errors(rec)
    assert rec["ok"] is False and len(errs) == 78
    assert all(e.startswith("status_honesty:PLANNED_TEST_ALREADY_EXISTS:") for e in errs)
    for name, check in rec["checks"].items():
        if name == "status_honesty":
            continue
        assert check["ok"] is True, (name, check.get("errors"))
    closure = json.loads((REPO / "AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json").read_text(encoding="utf-8"))
    assert closure["ok"] is True and closure["closed_product_acceptance"] == 78
    assert closure["closed_construction_crs"] == 26


def test_req_157_positive():
    rec = _module().validate(root=REPO)
    _assert_r17_historical_superseded(rec)
    assert rec["revision"] == "2026.12.25-r17-fullstack-audit-remediated-construction"
    chk = rec["checks"]
    assert chk["lineage_and_counts"]["counts"] == {
        "requirements": 159, "dag": 238, "acceptance": 315,
        "acceptance_source": 315, "trace": 159,
    }
    assert chk["bundle"]["ok"] and chk["source_reverse"]["ok"]
    assert chk["scope_oracle_contract"]["scope_revision"] == 17


def test_req_157_negative():
    mod = _module()
    with tempfile.TemporaryDirectory(prefix="r17-neg-main-") as td:
        root = Path(td)
        for name, fn, expected in [
            ("bundle_metadata_redigest", mod._mutate_bundle_metadata_redigest, "BUNDLE_METADATA_DRIFT"),
            ("evidence_payload_tamper", mod._mutate_evidence_payload_tamper, "SOURCE_MANIFEST_HASH_MISMATCH"),
            ("anchor_provenance", mod._mutate_anchor_provenance_consistent, "OWNER_ANCHORS_TRUSTED_PIN_MISMATCH"),
            ("attachment", mod._mutate_attachment_hash, "ATTACHMENT_HASH_MISMATCH"),
            ("oracle", mod._mutate_oracle_testnode, "ORACLE_CASE_FIELD_DRIFT"),
            ("source_manifest", mod._mutate_source_manifest_entry, "SOURCE_MANIFEST_HASH_MISMATCH"),
            ("trace_swap", mod._mutate_r14_trace_swap, "TRACE_AC_MAPPING_MISMATCH"),
        ]:
            d = _copy_r17(root / name)
            fn(d)
            rec = mod.validate(root=REPO, r17_dir=d)
            assert rec["ok"] is False, name
            assert any(expected in e for e in _errors(rec)), (name, _errors(rec)[:6])
        # External tree pins: even if a manifest is regenerated after bytes change,
        # the embedded whole-tree digest no longer matches.
        for label, rel, want in [
            ("r14", "AMBP/r14", mod.R14_TREE_DIGEST),
            ("r16", "AMBP/r16", mod.R16_TREE_DIGEST),
        ]:
            dst = root / "baseline" / label
            shutil.copytree(REPO / rel, dst)
            assert mod._tree_digest(dst)[0] == want
            with next(dst.rglob("*.md")).open("a", encoding="utf-8") as fh:
                fh.write("\nMANIFEST_CONSISTENT_TAMPER\n")
            assert mod._tree_digest(dst)[0] != want


def test_req_157_audit():
    mod = _module()
    rec = mod.run_negative_tests(root=REPO)
    assert rec["ok"] is True
    assert rec["mutant_count"] >= 30 and rec["all_rejected"] is True
    assert rec["receipt_digest"] == mod.digest({k: v for k, v in rec.items() if k != "receipt_digest"})


def test_req_158_positive():
    mod = _module()
    d16 = mod.read_json(REPO / "AMBP/r16/sources.json")
    r17 = mod.read_json(REPO / "AMBP/r17/sources.json")
    assert r17["requirements"][:156] == d16["requirements"]
    assert len(r17["dag"][:235]) == 235
    assert set(r17.get("r17_dag_amendments") or {}) == {"T219", "T221", "T225", "T235"}
    assert r17["acceptance_cases"][:306] == d16["acceptance_cases"]
    assert r17["requirement_traceability"][:156] == d16["requirement_traceability"]
    assert r17["revision"] == mod.R17_REVISION
    assert r17["acceptance_ref"] == "AMBP/r17/acceptance/cases.tsv"
    assert r17["target_ref"] == "refs/heads/ambp-r17-20261225"
    anchors = mod.read_json(REPO / "AMBP/r17/evidence/OWNER-INTENT-ANCHORS.json")
    assert [a["anchor_id"] for a in anchors["owner_intent_anchors"]][-1] == "O-R17-01"
    assert [a["anchor_id"] for a in anchors["owner_intent_anchors"]][-2:] == ["O-CUR-03", "O-R17-01"]
    assert len(anchors["owner_intent_anchors"]) == 11
    assert mod._tree_digest(REPO / "AMBP/r16")[0] == mod.R16_TREE_DIGEST


def test_req_158_negative():
    mod = _module()
    with tempfile.TemporaryDirectory(prefix="r17-neg-drift-") as td:
        root = Path(td)
        cases = []
        d = _copy_r17(root / "ancestor")
        s = mod.read_json(d / "sources.json")
        s["requirements"][0]["text"] = "TAMPERED ANCESTOR"
        mod.write_json(d / "sources.json", s)
        cases.append((d, "LEGACY_REQUIREMENTS_CHANGED"))
        d = _copy_r17(root / "stale")
        s = mod.read_json(d / "sources.json")
        for c in s["components"]:
            if "Self-Check" in c["name"]:
                c["role"] = "12 類負測"
        mod.write_json(d / "sources.json", s)
        cases.append((d, "R17_SOURCE_COMPONENT_STALE_12"))
        d = _copy_r17(root / "scope")
        mod._mutate_scope_revision(d)
        cases.append((d, "R17_SCOPE_REVISION_NOT_17"))
        d = _copy_r17(root / "owner")
        a = mod.read_json(d / "evidence/OWNER-INTENT-ANCHORS.json")
        a["owner_intent_anchors"] = [x for x in a["owner_intent_anchors"] if x["anchor_id"] != "O-R17-01"]
        mod.write_json(d / "evidence/OWNER-INTENT-ANCHORS.json", a)
        cases.append((d, "OWNER_ANCHORS_TRUSTED_PIN_MISMATCH"))
        for d, expected in cases:
            rec = mod.validate(root=REPO, r17_dir=d)
            assert rec["ok"] is False and any(expected in e for e in _errors(rec)), (expected, _errors(rec)[:8])


def test_req_158_audit():
    mod = _module()
    rec = mod.validate(root=REPO)
    _assert_r17_historical_superseded(rec)
    mirror = mod.read_json(REPO / "AMBP/r17/R17-MIRROR-SYNC.json")
    assert mirror["immutable"]["r16_tree_digest"] == mod.R16_TREE_DIGEST
    assert len(mirror["pairs"]) == 4 and all(p["equal"] for p in mirror["pairs"])
    crs = mod.read_tsv(REPO / "AMBP/r17/governance/R17-CHANGE-REQUESTS.tsv")
    assert len(crs) == 29
    assert len([c for c in crs if c["status"] == "OPEN_FOR_CONSTRUCTION"]) == 26
    assert len([c for c in crs if c["status"] == "CLOSED_R17_BLUEPRINT_VERIFIED"]) == 3
    rows = mod.read_tsv(REPO / "AMBP/r17/acceptance/cases.tsv")
    assert len([r for r in rows if r["status"] == "PLANNED_FOR_CONSTRUCTION"]) == 78


def test_req_159_positive():
    mod = _module()
    rec = mod.validate(root=REPO)
    _assert_r17_historical_superseded(rec)
    rows = mod.read_tsv(REPO / "AMBP/r17/acceptance/cases.tsv")
    assert len(rows) == 315
    assert [r["case_id"] for r in rows[228:306]] == [f"AC-AES-{i}" for i in range(229, 307)]
    assert all(r["status"] == "PLANNED_FOR_CONSTRUCTION" for r in rows[228:306])
    assert all(r["status"] == "PASS_TESTED" for r in rows[306:])


def test_req_159_negative():
    mod = _module()
    with tempfile.TemporaryDirectory(prefix="r17-neg-honesty-") as td:
        root = Path(td)
        d = _copy_r17(root / "fake-pass")
        p = d / "acceptance/cases.tsv"
        lines = p.read_text(encoding="utf-8").splitlines()
        for i, ln in enumerate(lines):
            if ln.startswith("AC-AES-229\t"):
                cols = ln.split("\t")
                cols[-1] = "PASS_TESTED"
                lines[i] = "\t".join(cols)
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        rec = mod.validate(root=REPO, r17_dir=d)
        assert rec["ok"] is False and any("PLANNED_AC_FALSELY_PASS:AC-AES-229" in e for e in _errors(rec))
        d = _copy_r17(root / "fake-owner")
        a = mod.read_json(d / "evidence/OWNER-INTENT-ANCHORS.json")
        a["owner_intent_anchors"].append({"anchor_id": "O-R15-01", "role": "explicit", "speaker": "Owner"})
        mod.write_json(d / "evidence/OWNER-INTENT-ANCHORS.json", a)
        rec = mod.validate(root=REPO, r17_dir=d)
        assert rec["ok"] is False and any("R15_FAKE_OWNER_ANCHOR_PRESENT" in e for e in _errors(rec))
        d = _copy_r17(root / "release-overclaim")
        s = mod.read_json(d / "sources.json")
        s["r17_release_policy"]["decision"] = "RELEASED"
        mod.write_json(d / "sources.json", s)
        p = d / "IMPLEMENTATION-ENTRY.md"
        p.write_text(p.read_text(encoding="utf-8").replace("HOLD_NO_RELEASE", "RELEASED"), encoding="utf-8")
        rec = mod.validate(root=REPO, r17_dir=d)
        assert rec["ok"] is False
        assert any("RELEASE_POLICY_INVALID" in e or "RELEASE_BOUNDARY_INVALID" in e for e in _errors(rec))


def test_req_159_audit():
    mod = _module()
    rec = mod.validate(root=REPO)
    _assert_r17_historical_superseded(rec)
    gap = mod.read_json(REPO / "AMBP/r17/evidence/R17-GAP-REGISTER.json")
    req_ids = {r["id"] for r in mod.read_json(REPO / "AMBP/r17/sources.json")["requirements"]}
    assert gap["status"] == "CLOSED_BY_R17_AUDIT"
    assert {f["mapped_req"] for f in gap["findings"]} <= req_ids
    assert len(gap["findings"]) >= 8
    audits = gap.get("independent_audit_summaries") or []
    assert {a["lane"] for a in audits} == {"audit-integrity", "audit-feasibility", "audit-intent-tools"}
    assert all(a.get("findings") for a in audits)
    report = (REPO / "AMBP/r17/evidence/R17-AUDIT-REPORT.md").read_text(encoding="utf-8")
    for axis in ("destructive gap", "source reverse", "integration", "drift", "requirements coverage",
                 "intent fidelity", "tool coverage", "feasibility", "single owner", "native E2E",
                 "unattended", "internal conflict", "blocker linkage", "governance weight", "full-scope"):
        assert axis.lower() in report.lower(), axis
    dec = mod.read_json(REPO / "AMBP/r17/governance/R17-DECISION-RECORDS.json")
    assert all(d["authority"] in {"OWNER", "OWNER_DELEGATED", "AI_PROPOSAL", "HISTORICAL"} for d in dec["decisions"])
    assert "HOLD_NO_RELEASE" in (REPO / "AMBP/r17/IMPLEMENTATION-ENTRY.md").read_text(encoding="utf-8")
