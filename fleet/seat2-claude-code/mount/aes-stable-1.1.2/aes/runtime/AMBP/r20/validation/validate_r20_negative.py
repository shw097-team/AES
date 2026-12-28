#!/usr/bin/env python3
"""Destructive mutation harness for the AMBP r20 validator (TEST_ENV_ONLY)."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
R20 = REPO / "AMBP/r20"
OUT = R20 / "evidence/R20-NEGATIVE-TESTS.json"


def _load_validator():
    spec = importlib.util.spec_from_file_location(
        "aes_validate_r20", R20 / "validation/validate_r20.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def _write(p: Path, obj) -> None:
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8", newline="\n")


def _mutate_json(root: Path, rel: str, fn) -> None:
    p = root / "AES" / rel
    obj = _read(p)
    fn(obj)
    _write(p, obj)


def _tsv_edit(root: Path, rel: str, fn) -> None:
    p = root / "AES" / rel
    with p.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    fields = list(rows[0].keys()) if rows else []
    rows = fn(rows)
    with p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def _mutations():
    def del_sources(r): (r / "AES/AMBP/r20/sources.json").unlink()
    def bad_rev(r): _mutate_json(r, "AMBP/r20/sources.json",
                                 lambda d: d.update(revision="wrong"))
    def drop_req(r): _mutate_json(r, "AMBP/r20/sources.json",
                                  lambda d: d["requirements"].pop())
    def drop_src_dag(r): _mutate_json(r, "AMBP/r20/sources.json",
                                      lambda d: d["dag"].pop())
    def drop_case(r): _tsv_edit(r, "AMBP/r20/acceptance/cases.tsv", lambda x: x[:-1])
    def planned_case(r):
        def fn(rows):
            rows[0]["status"] = "PLANNED_FOR_CONSTRUCTION"
            return rows
        _tsv_edit(r, "AMBP/r20/acceptance/cases.tsv", fn)
    def phase_case(r):
        def fn(rows):
            rows[0]["phase"] = "R20-TAMPER"
            return rows
        _tsv_edit(r, "AMBP/r20/acceptance/cases.tsv", fn)
    def src_case_status(r): _mutate_json(
        r, "AMBP/r20/sources.json",
        lambda d: d["acceptance_cases"][0].update(status="PLANNED_FOR_CONSTRUCTION"))
    def drop_dag(r): _tsv_edit(r, "AMBP/r20/dag.tsv", lambda x: x[:-1])
    def src_dag_mismatch(r): _mutate_json(
        r, "AMBP/r20/sources.json",
        lambda d: d["dag"][0].update(expected="tampered"))
    def drop_trace(r): _tsv_edit(r, "AMBP/r20/TRACEABILITY.tsv", lambda x: x[:-1])
    def trace_id(r):
        def fn(rows):
            rows[0]["requirement"] = "REQ-AES-999"
            return rows
        _tsv_edit(r, "AMBP/r20/TRACEABILITY.tsv", fn)
    def cr_open(r):
        def fn(rows):
            rows[0]["status"] = "OPEN"
            return rows
        _tsv_edit(r, "AMBP/r20/governance/R16-CHANGE-REQUESTS.tsv", fn)
    def cr_drop(r):
        _tsv_edit(r, "AMBP/r20/governance/R16-CHANGE-REQUESTS.tsv", lambda x: x[:-1])
    def closure_ok(r): _mutate_json(
        r, "AMBP/r20/evidence/R20-CLOSURE-RECEIPT.json",
        lambda d: d.update(ok=False))
    def closure_rev(r): _mutate_json(
        r, "AMBP/r20/evidence/R20-CLOSURE-RECEIPT.json",
        lambda d: d.update(revision="wrong"))
    def closure_src(r): _mutate_json(
        r, "AMBP/r20/evidence/R20-CLOSURE-RECEIPT.json",
        lambda d: d.update(r20_sources_sha256="0" * 64))
    def closure_intent(r): _mutate_json(
        r, "AMBP/r20/evidence/R20-CLOSURE-RECEIPT.json",
        lambda d: d.update(intent_ledger_digest="0" * 64))
    def closure_bundle(r): _mutate_json(
        r, "AMBP/r20/evidence/R20-CLOSURE-RECEIPT.json",
        lambda d: d.update(bundle_digest="0" * 64))
    def mirror_tree(r): _mutate_json(
        r, "AMBP/r20/MIRROR-SYNC.json",
        lambda d: d.update(r20_tree_digest="0" * 64))
    def mirror_count(r): _mutate_json(
        r, "AMBP/r20/MIRROR-SYNC.json",
        lambda d: d.update(r20_tree_file_count=int(d.get("r20_tree_file_count", 0)) + 1))
    def r19_tamper(r): (r / "AES/AMBP/r19/TAMPER.txt").write_text("tamper\n", encoding="utf-8")
    def ledger_digest(r): _mutate_json(
        r, "AMBP/r20/evidence/INTENT-LEDGER.json",
        lambda d: d.update(ledger_digest="0" * 64))
    def ledger_anchor(r): _mutate_json(
        r, "AMBP/r20/evidence/INTENT-LEDGER.json",
        lambda d: d["owner_intent_anchors"][0].update(verbatim_text="tampered"))
    def bundle_digest(r): _mutate_json(
        r, "AMBP/r20/bundle/bundle.json",
        lambda d: d.update(bundle_digest="0" * 64))
    def bundle_member(r): _mutate_json(
        r, "AMBP/r20/bundle/bundle.json",
        lambda d: d["files"][0].update(sha256="0" * 64))
    def bundle_intent(r): _mutate_json(
        r, "AMBP/r20/bundle/bundle.json",
        lambda d: d.update(intent_ledger_digest="0" * 64))
    def scope_rev(r): _mutate_json(
        r, "AMBP/r20/full_scope/scope.json",
        lambda d: d.update(scope_revision=19))
    def scope_src(r): _mutate_json(
        r, "AMBP/r20/full_scope/scope.json",
        lambda d: d.update(source_manifest_sha256="0" * 64))
    def scope_intent(r): _mutate_json(
        r, "AMBP/r20/full_scope/scope.json",
        lambda d: d.update(intent_ledger_digest="0" * 64))
    def oracle_node(r): _mutate_json(
        r, "AMBP/r20/full_scope/oracle-lock.json",
        lambda d: d["cases"][0].update(test_node="v1/tests/x.py::y"))
    def lock_ckrs_version(r): _mutate_json(
        r, "core/AES.lock.json",
        lambda d: d["components"]["AES-CKRS"].update(product_version="0.8.1"))
    def lock_ckrs_sha(r): _mutate_json(
        r, "core/AES.lock.json",
        lambda d: d["components"]["AES-CKRS"].update(plugin_archive_sha256="0" * 64))
    def stale_label(r):
        p = r / "AES/AMBP/r20/README.md"
        p.write_text(p.read_text(encoding="utf-8") + "\nHOLD_NO_RELEASE\n",
                     encoding="utf-8", newline="\n")
    return [
        ("sources_missing", del_sources), ("sources_revision", bad_rev),
        ("requirements_drop", drop_req), ("sources_dag_drop", drop_src_dag),
        ("acceptance_drop", drop_case), ("acceptance_planned", planned_case),
        ("acceptance_phase", phase_case), ("source_case_status", src_case_status),
        ("dag_drop", drop_dag), ("dag_sources_mismatch", src_dag_mismatch),
        ("trace_drop", drop_trace), ("trace_requirement", trace_id),
        ("cr_open", cr_open), ("cr_drop", cr_drop),
        ("closure_ok", closure_ok), ("closure_revision", closure_rev),
        ("closure_sources_sha", closure_src), ("closure_intent_digest", closure_intent),
        ("closure_bundle_digest", closure_bundle), ("mirror_tree", mirror_tree),
        ("mirror_count", mirror_count), ("r19_tamper", r19_tamper),
        ("ledger_digest", ledger_digest), ("ledger_anchor", ledger_anchor),
        ("bundle_digest", bundle_digest), ("bundle_member_sha", bundle_member),
        ("bundle_intent_digest", bundle_intent), ("scope_revision", scope_rev),
        ("scope_source_sha", scope_src), ("scope_intent_digest", scope_intent),
        ("oracle_node", oracle_node), ("lock_ckrs_version", lock_ckrs_version),
        ("lock_ckrs_archive_sha", lock_ckrs_sha), ("stale_label", stale_label),
    ]


def main() -> int:
    sys.path.insert(0, str(REPO / "src"))
    sys.path.insert(0, str(REPO.parent / "AES-PA-ASES/src"))
    # Import once from the original repo so temp copies only need data files.
    import aes  # noqa: F401
    import aes.binding_v1  # noqa: F401
    import aes.full_scope  # noqa: F401
    import aes.intent_binding_v1  # noqa: F401
    import aes.paases_bridge  # noqa: F401
    import pa_ases.compiler_v1  # noqa: F401
    validator = _load_validator()
    tmp_root = REPO.parent / "tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="r20neg-", dir=str(tmp_root)))
    ignore_cache = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo")
    try:
        skeleton = base / "base"
        (skeleton / "AES").mkdir(parents=True)
        shutil.copytree(REPO / "AMBP/r20", skeleton / "AES/AMBP/r20",
                        ignore=ignore_cache)
        shutil.copytree(REPO / "AMBP/r19", skeleton / "AES/AMBP/r19",
                        ignore=ignore_cache)
        shutil.copytree(REPO / "core", skeleton / "AES/core", ignore=ignore_cache)
        (skeleton / "AES-CKRS/releases").mkdir(parents=True)
        shutil.copytree(REPO.parent / "AES-CKRS/plugin-dist/ckrs",
                        skeleton / "AES-CKRS/plugin-dist/ckrs",
                        ignore=ignore_cache)
        shutil.copyfile(REPO.parent / "AES-CKRS/releases/ckrs-0.9.0-skills-plugin.zip",
                        skeleton / "AES-CKRS/releases/ckrs-0.9.0-skills-plugin.zip")
        rows = []
        for name, fn in _mutations():
            work = base / name
            shutil.copytree(skeleton, work, ignore=ignore_cache)
            rejected = False
            detail = ""
            try:
                fn(work)
                res = validator.validate(work / "AES")
                rejected = res.get("ok") is not True and bool(res.get("errors"))
                detail = ",".join(res.get("errors") or [])[:300]
            except Exception as exc:  # noqa: BLE001
                rejected = True
                detail = f"EXCEPTION:{type(exc).__name__}:{exc}"[:300]
            rows.append({"mutation": name, "rejected": rejected, "detail": detail})
        ok = all(r["rejected"] for r in rows)
        doc = {
            "schema_version": 1, "kind": "AES_AMBP_R20_NEGATIVE_TESTS",
            "ok": ok, "all_rejected": ok, "mutant_count": len(rows),
            "mutants": rows, "claim_ceiling": "TEST_ENV_ONLY",
            "host_authenticity_verified": False,
        }
        doc["receipt_digest"] = hashlib.sha256(
            json.dumps(doc, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")).encode("utf-8")).hexdigest()
        _write(OUT, doc)
        print(json.dumps({"ok": ok, "mutant_count": len(rows),
                          "failed": [r for r in rows if not r["rejected"]]},
                         ensure_ascii=False, indent=2))
        return 0 if ok else 1
    finally:
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
