#!/usr/bin/env python3
"""AMBP r19 additive audit-remediation validator (TEST_ENV_ONLY)."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
REV = "2026.12.26-r19-fullstack-audit-remediation"
CLAIM = "TEST_ENV_ONLY"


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


def _tree_digest(root: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    files = [p for p in root.rglob("*") if p.is_file()
             and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts
             and p.name not in {
                 "MIRROR-SYNC.json", "R19-SELF-CHECK.json",
                 "R19-NEGATIVE-TESTS.json", "R19-HISTORICAL-R17-REPLAY.json"}]
    for p in sorted(files):
        h.update(p.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
        h.update(b"\n")
    return h.hexdigest(), len(files)


def validate(root: str | Path) -> dict:
    repo = Path(root).resolve()
    r19 = repo / "AMBP/r19"
    errors: list[str] = []
    if not r19.is_dir():
        return {"ok": False, "errors": ["R19_DIR_MISSING"], "claim_ceiling": CLAIM,
                "host_authenticity_verified": False}
    src = _read(r19 / "sources.json")
    cases = _tsv(r19 / "acceptance/cases.tsv")
    dag = _tsv(r19 / "dag.tsv")
    trace = _tsv(r19 / "TRACEABILITY.tsv")
    src_cases = src.get("acceptance_cases") or []
    by_case_src = {c.get("id"): c for c in src_cases}
    by_case_tsv = {c.get("case_id"): c for c in cases}
    if src.get("revision") != REV:
        errors.append("R19_REVISION_MISMATCH")
    if len(src.get("requirements") or []) != 159 or len(dag) != 238 or len(cases) != 315:
        errors.append("R19_COUNT_MISMATCH")
    if len(trace) != 159:
        errors.append("R19_TRACE_COUNT_MISMATCH")
    if set(by_case_src) != set(by_case_tsv):
        errors.append("R19_ACCEPTANCE_IDS_MISMATCH")
    for cid, row in by_case_tsv.items():
        item = by_case_src.get(cid) or {}
        if row.get("status") != "PASS_TESTED" or item.get("status") != "PASS_TESTED":
            errors.append(f"R19_ACCEPTANCE_NOT_PASS:{cid}")
            break
        if row.get("phase") and item.get("phase") != row.get("phase"):
            errors.append(f"R19_ACCEPTANCE_PHASE_MISMATCH:{cid}")
            break
    if len(dag) != len(src.get("dag") or []):
        errors.append("R19_DAG_SOURCE_COUNT_MISMATCH")
    else:
        for row, srow in zip(dag, src.get("dag") or []):
            for key in ("task_id", "depends_on", "owner_repo", "owner", "write_scope",
                        "expected", "acceptance", "rollback"):
                if str(row.get(key, "")) != str(srow.get(key, "")):
                    errors.append(f"R19_DAG_SOURCES_MISMATCH:{row.get('task_id')}:{key}")
                    break
    req_ids = {r.get("id") for r in src.get("requirements") or []}
    trace_ids = {r.get("requirement") for r in trace}
    if req_ids != trace_ids:
        errors.append("R19_TRACE_REQUIREMENT_SET_MISMATCH")
    # CR closure vocabulary/counts.
    for name, expected in (("R16-CHANGE-REQUESTS.tsv", 26), ("R17-CHANGE-REQUESTS.tsv", 29)):
        p = r19 / "governance" / name
        if not p.is_file():
            errors.append(f"R19_CR_MISSING:{name}")
            continue
        rows = _tsv(p)
        if len(rows) != expected or any(
                r.get("status") != "CLOSED_R19_CONSTRUCTION_TESTED" for r in rows):
            errors.append(f"R19_CR_NOT_CLOSED:{name}")
    # Closure receipt and mirror binding.
    closure = _read(r19 / "evidence/R19-CLOSURE-RECEIPT.json")
    if closure.get("ok") is not True or closure.get("closed_product_acceptance") != 78 \
            or closure.get("closed_construction_crs") != 26:
        errors.append("R19_CLOSURE_RECEIPT_INVALID")
    if closure.get("r19_sources_sha256") != _sha(r19 / "sources.json"):
        errors.append("R19_CLOSURE_SOURCES_SHA_MISMATCH")
    if closure.get("revision") != REV:
        errors.append("R19_CLOSURE_REVISION_MISMATCH")
    mirror = _read(r19 / "MIRROR-SYNC.json")
    tree, count = _tree_digest(r19)
    if mirror.get("r19_tree_digest") != tree:
        errors.append("R19_MIRROR_TREE_DIGEST_MISMATCH")
    if mirror.get("r19_tree_file_count") != count:
        errors.append("R19_MIRROR_TREE_FILE_COUNT_MISMATCH")
    # Intent ledger + bundle + full-scope gate.
    ledger_path = r19 / "evidence/INTENT-LEDGER.json"
    ledger = _read(ledger_path) if ledger_path.is_file() else {}
    if str(repo / "src") not in sys.path:
        sys.path.insert(0, str(repo / "src"))
    pa_src = str((repo.parent / "AES-PA-ASES/src").resolve())
    if pa_src not in sys.path:
        sys.path.insert(0, pa_src)
    try:
        from aes import intent_binding_v1, full_scope
        from aes.paases_bridge import verify_bundle
        pins, ev_root = intent_binding_v1.resolve_intent_trust_context(
            ledger_path=ledger_path, root=repo)
        ival = intent_binding_v1.validate_intent_ledger(
            ledger, trusted_pins=pins, evidence_root=ev_root)
        if ival["ledger_digest"] != closure.get("intent_ledger_digest"):
            errors.append("R19_INTENT_LEDGER_DIGEST_MISMATCH")
        bundle = r19 / "bundle"
        brec = verify_bundle(bundle)
        if brec.get("bundle_digest") != closure.get("bundle_digest"):
            errors.append("R19_BUNDLE_DIGEST_MISMATCH")
        scope = _read(r19 / "full_scope/scope.json")
        oracle = _read(r19 / "full_scope/oracle-lock.json")
        errors.extend("R19_SCOPE:" + e for e in full_scope.validate_scope_contract(scope, root=repo))
        errors.extend("R19_ORACLE:" + e for e in full_scope.validate_oracle_lock(oracle, scope))
        if scope.get("scope_revision") != 19:
            errors.append("R19_SCOPE_REVISION_NOT_19")
        if scope.get("source_manifest_sha256") != _sha(r19 / "sources.json"):
            errors.append("R19_SCOPE_SOURCE_SHA_MISMATCH")
        if scope.get("intent_ledger_digest") != ival["ledger_digest"]:
            errors.append("R19_SCOPE_INTENT_LEDGER_MISMATCH")
        # PA-owned bundle semantic gate against the same ledger.
        from pa_ases import compiler_v1
        cv = compiler_v1.validate_bundle_v1(bundle, require_intent=True, ledger=ledger)
        if cv.get("ok") is not True:
            errors.append("R19_BUNDLE_INTENT_NOT_OK")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"R19_VALIDATE_EXCEPTION:{type(exc).__name__}:{exc}")
    # No unresolved placeholder lineage on active requirements.
    for req in src.get("requirements") or []:
        refs = str(req.get("source_refs") or "")
        if req.get("status") == "PASS_TESTED" and (
                "planned_owner_anchor://" in refs or "PLACEHOLDER_ONLY" in refs):
            errors.append(f"R19_PLACEHOLDER_SOURCE_REF:{req.get('id')}")
            break
    # No active historical HOLD/PLANNED labels in r19 governance/docs.
    for p in [r19 / "README.md", r19 / "IMPLEMENTATION-ENTRY.md",
              r19 / "governance/CR-INNER-CHAIN-CLOSURE-01.md"]:
        if p.is_file():
            txt = p.read_text(encoding="utf-8", errors="replace")
            if "HOLD_NO_RELEASE" in txt or "PLANNED_FOR_CONSTRUCTION" in txt:
                errors.append(f"R19_ACTIVE_STALE_LABEL:{p.name}")
    out = {
        "schema_version": 1,
        "kind": "AES_AMBP_R19_SELF_CHECK",
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "revision": REV,
        "counts": {"requirements": len(src.get("requirements") or []),
                   "dag": len(dag), "acceptance": len(cases), "trace": len(trace)},
        "r19_tree_digest": tree,
        "r19_tree_file_count": count,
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
