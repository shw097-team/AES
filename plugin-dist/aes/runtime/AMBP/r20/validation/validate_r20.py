#!/usr/bin/env python3
"""AMBP r20 additive release-promotion validator (TEST_ENV_ONLY)."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
REV = "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
CLAIM = "TEST_ENV_ONLY"
R19_TREE_PIN = "a0dc2d0770b744e029c6d79f6ffdb5ff4f5009fdfea8d343181ac8d00a477f54"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _read(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def _tsv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _tree_digest(root: Path, excluded: set[str]) -> tuple[str, int]:
    h = hashlib.sha256()
    files = [p for p in root.rglob("*") if p.is_file()
             and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts
             and p.name not in excluded]
    for p in sorted(files):
        h.update(p.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
        h.update(b"\n")
    return h.hexdigest(), len(files)


def validate(root: str | Path) -> dict:
    repo = Path(root).resolve()
    r20 = repo / "AMBP/r20"
    errors: list[str] = []
    if not r20.is_dir():
        return {"ok": False, "errors": ["R20_DIR_MISSING"], "claim_ceiling": CLAIM,
                "host_authenticity_verified": False}
    src = _read(r20 / "sources.json")
    cases = _tsv(r20 / "acceptance/cases.tsv")
    dag = _tsv(r20 / "dag.tsv")
    trace = _tsv(r20 / "TRACEABILITY.tsv")
    src_cases = src.get("acceptance_cases") or []
    by_case_src = {c.get("id"): c for c in src_cases}
    by_case_tsv = {c.get("case_id"): c for c in cases}
    if src.get("revision") != REV:
        errors.append("R20_REVISION_MISMATCH")
    if len(src.get("requirements") or []) != 159 or len(dag) != 238 or len(cases) != 315:
        errors.append("R20_COUNT_MISMATCH")
    if len(trace) != 159:
        errors.append("R20_TRACE_COUNT_MISMATCH")
    if set(by_case_src) != set(by_case_tsv):
        errors.append("R20_ACCEPTANCE_IDS_MISMATCH")
    for cid, row in by_case_tsv.items():
        item = by_case_src.get(cid) or {}
        if row.get("status") != "PASS_TESTED" or item.get("status") != "PASS_TESTED":
            errors.append(f"R20_ACCEPTANCE_NOT_PASS:{cid}")
            break
        if row.get("phase") and item.get("phase") != row.get("phase"):
            errors.append(f"R20_ACCEPTANCE_PHASE_MISMATCH:{cid}")
            break
    if len(dag) != len(src.get("dag") or []):
        errors.append("R20_DAG_SOURCE_COUNT_MISMATCH")
    else:
        for row, srow in zip(dag, src.get("dag") or []):
            for key in ("task_id", "depends_on", "owner_repo", "owner", "write_scope",
                        "expected", "acceptance", "rollback"):
                if str(row.get(key, "")) != str(srow.get(key, "")):
                    errors.append(f"R20_DAG_SOURCES_MISMATCH:{row.get('task_id')}:{key}")
                    break
    if {r.get("id") for r in src.get("requirements") or []} != {
            r.get("requirement") for r in trace}:
        errors.append("R20_TRACE_REQUIREMENT_SET_MISMATCH")
    for name, expected in (("R16-CHANGE-REQUESTS.tsv", 26),
                           ("R17-CHANGE-REQUESTS.tsv", 29)):
        p = r20 / "governance" / name
        if not p.is_file():
            errors.append(f"R20_CR_MISSING:{name}")
            continue
        rows = _tsv(p)
        if len(rows) != expected or any(
                not str(r.get("status") or "").startswith("CLOSED") for r in rows):
            errors.append(f"R20_CR_NOT_CLOSED:{name}")
    closure = _read(r20 / "evidence/R20-CLOSURE-RECEIPT.json")
    if closure.get("ok") is not True or closure.get("revision") != REV \
            or closure.get("closure_of") != "AMBP/r19":
        errors.append("R20_CLOSURE_RECEIPT_INVALID")
    if closure.get("r20_sources_sha256") != _sha(r20 / "sources.json"):
        errors.append("R20_CLOSURE_SOURCES_SHA_MISMATCH")
    if closure.get("r19_tree_digest") != R19_TREE_PIN:
        errors.append("R20_R19_PIN_INVALID")
    r19_tree, _ = _tree_digest(
        repo / "AMBP/r19",
        {"MIRROR-SYNC.json", "R19-SELF-CHECK.json", "R19-NEGATIVE-TESTS.json",
         "R19-HISTORICAL-R17-REPLAY.json"})
    if r19_tree != R19_TREE_PIN:
        errors.append("R20_R19_TREE_MUTATED")
    mirror = _read(r20 / "MIRROR-SYNC.json")
    tree, count = _tree_digest(
        r20, {"MIRROR-SYNC.json", "R20-SELF-CHECK.json",
              "R20-NEGATIVE-TESTS.json"})
    if mirror.get("r20_tree_digest") != tree:
        errors.append("R20_MIRROR_TREE_DIGEST_MISMATCH")
    if mirror.get("r20_tree_file_count") != count:
        errors.append("R20_MIRROR_TREE_FILE_COUNT_MISMATCH")
    ledger_path = r20 / "evidence/INTENT-LEDGER.json"
    ledger = _read(ledger_path) if ledger_path.is_file() else {}
    if str(repo / "src") not in sys.path:
        sys.path.insert(0, str(repo / "src"))
    pa_src = str((repo.parent / "AES-PA-ASES/src").resolve())
    if pa_src not in sys.path:
        sys.path.insert(0, pa_src)
    try:
        from aes import intent_binding_v1, full_scope
        from aes.paases_bridge import verify_bundle
        from aes import binding_v1
        pins, ev_root = intent_binding_v1.resolve_intent_trust_context(
            ledger_path=ledger_path, root=repo)
        ival = intent_binding_v1.validate_intent_ledger(
            ledger, trusted_pins=pins, evidence_root=ev_root)
        if ival["ledger_digest"] != closure.get("intent_ledger_digest"):
            errors.append("R20_INTENT_LEDGER_DIGEST_MISMATCH")
        bundle = r20 / "bundle"
        brec = verify_bundle(bundle)
        if brec.get("bundle_digest") != closure.get("bundle_digest"):
            errors.append("R20_BUNDLE_DIGEST_MISMATCH")
        scope = _read(r20 / "full_scope/scope.json")
        oracle = _read(r20 / "full_scope/oracle-lock.json")
        errors.extend("R20_SCOPE:" + e for e in
                      full_scope.validate_scope_contract(scope, root=repo))
        errors.extend("R20_ORACLE:" + e for e in
                      full_scope.validate_oracle_lock(oracle, scope))
        if scope.get("scope_revision") != 20:
            errors.append("R20_SCOPE_REVISION_NOT_20")
        if scope.get("source_manifest_sha256") != _sha(r20 / "sources.json"):
            errors.append("R20_SCOPE_SOURCE_SHA_MISMATCH")
        if scope.get("intent_ledger_digest") != ival["ledger_digest"]:
            errors.append("R20_SCOPE_INTENT_LEDGER_MISMATCH")
        from pa_ases import compiler_v1
        cv = compiler_v1.validate_bundle_v1(bundle, require_intent=True, ledger=ledger)
        if cv.get("ok") is not True:
            errors.append("R20_BUNDLE_INTENT_NOT_OK")
        lock = _read(repo / "core/AES.lock.json")
        ck = (lock.get("components") or {}).get("AES-CKRS") or {}
        if ck.get("product_version") != "0.9.0":
            errors.append("R20_CKRS_VERSION_NOT_0_9_0")
        ck_zip = repo.parent / "AES-CKRS" / str(ck.get("plugin_archive") or "")
        if not ck_zip.is_file() or _sha(ck_zip) != ck.get("plugin_archive_sha256"):
            errors.append("R20_CKRS_ARCHIVE_PIN_MISMATCH")
        if binding_v1.ckrs_tree_digest(repo.parent / "AES-CKRS/plugin-dist/ckrs") \
                != ck.get("plugin_tree_sha256"):
            errors.append("R20_CKRS_TREE_PIN_MISMATCH")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R20_VALIDATE_EXCEPTION:{type(exc).__name__}:{exc}")
    for req in src.get("requirements") or []:
        refs = str(req.get("source_refs") or "")
        if req.get("status") == "PASS_TESTED" and (
                "planned_owner_anchor://" in refs or "PLACEHOLDER_ONLY" in refs):
            errors.append(f"R20_PLACEHOLDER_SOURCE_REF:{req.get('id')}")
            break
    for p in [r20 / "README.md", r20 / "IMPLEMENTATION-ENTRY.md",
              r20 / "governance/CR-INNER-CHAIN-CLOSURE-01.md"]:
        if p.is_file():
            txt = p.read_text(encoding="utf-8", errors="replace")
            if "HOLD_NO_RELEASE" in txt or "PLANNED_FOR_CONSTRUCTION" in txt:
                errors.append(f"R20_ACTIVE_STALE_LABEL:{p.name}")
    out = {
        "schema_version": 1,
        "kind": "AES_AMBP_R20_SELF_CHECK",
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "revision": REV,
        "counts": {"requirements": len(src.get("requirements") or []),
                   "dag": len(dag), "acceptance": len(cases), "trace": len(trace)},
        "r20_tree_digest": tree,
        "r20_tree_file_count": count,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = _digest(out)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(REPO))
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
