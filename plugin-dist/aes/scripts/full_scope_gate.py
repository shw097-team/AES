#!/usr/bin/env python3
"""FSOC/Oracle Lock gate: build, execute real test nodes, finalize and audit.

The runner captures actual pytest argv/exit/stdout/stderr into immutable raw
JSON files and records a VERIFIED_EXECUTION ledger.  Finalization still
requires a distinct AES_FULL_SCOPE_REVIEW; TEST_ENV_ONLY, no host attestation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aes import AMBP_REVISION, full_scope  # noqa: E402
from aes.control_ledger import canonical_digest  # noqa: E402


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def subject_digest(root: Path) -> tuple[str, int]:
    """Hash candidate source/test/AMBP tree; evidence and manifests excluded."""
    proc = subprocess.run(
        ["git", "-c", "core.quotepath=false", "ls-files", "-co", "--exclude-standard"],
        cwd=root, capture_output=True, text=True, encoding="utf-8", check=True)
    entries = []
    for rel in sorted(p for p in proc.stdout.splitlines() if p.strip()):
        rel = rel.replace("\\", "/")
        if rel.startswith(("evidence/", "release/", "plugin-dist/", "gpt-upgrade-")) \
                or rel in ("DELIVERY-MANIFEST.json",
                           "AMBP/r11/FULL-SCOPE-ACCEPTANCE.json",
                           "AMBP/r12/FULL-SCOPE-ACCEPTANCE.json",
                           "AMBP/r12/SELF-CHECK-REPORT.md",
                           "AMBP/r14/FULL-SCOPE-ACCEPTANCE.json",
                           "AMBP/r14/SELF-CHECK-REPORT.md",
                           "core/release-pin.json", "core/ledger-pin.json",
                           "MANIFEST.json", "REVIEW-BRIEF.json",
                           "snapshot-MANIFEST.json"):
            continue
        p = root / rel
        if p.is_file() and not p.name.endswith(".pyc") and "__pycache__" not in p.parts:
            entries.append({"path": rel, "bytes": p.stat().st_size, "sha256": _sha(p)})
    return canonical_digest(entries), len(entries)


def cmd_build(args) -> int:
    root = Path(args.root or ROOT).resolve()
    spec = _read(Path(args.spec))
    out_dir = Path(args.out_dir or (root / "AMBP" / "full_scope")).resolve()
    scope = {
        "schema_version": spec.get("schema_version", 1),
        "kind": "AES_FULL_SCOPE_CONTRACT",
        "mission_id": spec["mission_id"],
        "scope_revision": spec["scope_revision"],
        "source_manifest_ref": spec["source_manifest_ref"],
        "owner_authority_ref": spec["owner_authority_ref"],
        "claim_ceiling": spec.get("claim_ceiling", "TEST_ENV_ONLY"),
        "outcomes": spec["outcomes"],
        "authorized_exclusions": spec.get("authorized_exclusions", []),
    }
    for key in ("owner_authority_sha256", "source_manifest_sha256", "parent_scope_digest",
                "committed_outcome_count", "inherited_outcomes"):
        if key in spec:
            scope[key] = spec[key]
    if spec.get("parent_scope_digest"):
        scope["parent_scope_digest"] = spec["parent_scope_digest"]
    if spec.get("authorized_scope_changes"):
        scope["authorized_scope_changes"] = spec["authorized_scope_changes"]
    scope = full_scope.seal(scope, "contract_digest")
    oracle = {
        "schema_version": 1,
        "kind": "AES_ORACLE_LOCK",
        "mission_id": spec["mission_id"],
        "owner_authority_ref": spec["owner_authority_ref"],
        "scope_digest": full_scope.scope_digest(scope),
        "cases": spec["cases"],
    }
    oracle = full_scope.seal(oracle, "contract_digest")
    errors = full_scope.validate_scope_contract(scope) + full_scope.validate_oracle_lock(oracle, scope)
    if not errors:
        _write(out_dir / "scope.json", scope)
        _write(out_dir / "oracle-lock.json", oracle)
    print(json.dumps({"ok": not errors, "errors": errors,
                      "scope_digest": full_scope.scope_digest(scope),
                      "oracle_digest": full_scope.oracle_digest(oracle),
                      "outcomes": len([o for o in spec["outcomes"] if o.get("necessity") == "REQUIRED"]),
                      "cases": len(spec["cases"]), "out_dir": str(out_dir)},
                     ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def cmd_run(args) -> int:
    root = Path(args.root or ROOT).resolve()
    fs_dir = Path(args.fs_dir or (root / "AMBP" / "full_scope")).resolve()
    match = re.search(r"-(r\d+)-", AMBP_REVISION)
    rev_tag = match.group(1) if match else AMBP_REVISION.rsplit("-", 1)[-1]
    evidence = Path(args.evidence_dir or (root / "evidence" / rev_tag / "full-scope")).resolve()
    scope = _read(fs_dir / "scope.json")
    oracle = _read(fs_dir / "oracle-lock.json")
    errors = full_scope.validate_scope_contract(scope) + full_scope.validate_oracle_lock(oracle, scope)
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2))
        return 1
    subj, nfiles = subject_digest(root)
    plan_ref = scope.get("source_manifest_ref") or "AMBP/sources.json"
    plan_path = (root / plan_ref).resolve()
    try:
        plan_path.relative_to(root.resolve())
    except ValueError:
        print(json.dumps({"ok": False, "errors": ["PLAN_SOURCE_PATH_UNSAFE"]}, ensure_ascii=False))
        return 1
    if not plan_path.is_file():
        print(json.dumps({"ok": False, "errors": ["PLAN_SOURCE_MISSING"]}, ensure_ascii=False))
        return 1
    plan_digest = hashlib.sha256(plan_path.read_bytes()).hexdigest()
    plan_revision = (args.plan_revision if args.plan_revision is not None
                     else int(scope.get("scope_revision", 0) or 0))
    if plan_revision != int(scope.get("scope_revision", 0) or 0):
        print(json.dumps({"ok": False, "errors": ["PLAN_REVISION_SCOPE_MISMATCH"]},
                         ensure_ascii=False))
        return 1
    sd, od = full_scope.scope_digest(scope), full_scope.oracle_digest(oracle)
    raw_dir = evidence / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for case in oracle["cases"]:
        cid, node = case["id"], case.get("test_node")
        raw_path = raw_dir / f"{cid}.json"
        if case.get("kind") != "EXECUTION" or not node:
            rows.append({
                "case_id": cid, "outcome_id": case["outcome_id"], "kind": case["kind"],
                "assertion_id": case["assertion_id"], "status": "NOT_RUN",
                "producer_receipt_ref": "NOT_RUN", "raw_ref": "NOT_RUN", "raw_sha256": "0" * 64,
                "subject_digest": subj, "build_digest": subj, "oracle_digest": od,
                "scope_digest": sd, "plan_revision": plan_revision,
            })
            continue
        argv = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", node]
        env = dict(os.environ)
        env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
                    "PYTHONPATH": str(root / "src")})
        start = _utc()
        try:
            p = subprocess.run(argv, cwd=root, env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=args.timeout)
            rc, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as exc:
            rc, out, err = 124, str(exc.stdout or ""), f"TIMEOUT:{exc}"
        end = _utc()
        raw = {
            "schema_version": 1, "kind": "AES_VERIFIED_EXECUTION_RAW",
            "case_id": cid, "assertion_id": case["assertion_id"], "test_node": node,
            "argv": ["python", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", node],
            "cwd": str(root), "exit": rc, "stdout": out, "stderr": err,
            "started_at": start, "ended_at": end, "scope_digest": sd,
            "oracle_digest": od, "subject_digest": subj, "build_digest": subj,
            "claim_ceiling": "TEST_ENV_ONLY",
        }
        _write(raw_path, raw)
        raw_rel = raw_path.relative_to(root).as_posix()
        rows.append({
            "case_id": cid, "outcome_id": case["outcome_id"], "kind": "EXECUTION",
            "assertion_id": case["assertion_id"], "status": "PASS" if rc == 0 else "FAIL",
            "expected_assertion": case["assertion_id"],
            "producer_receipt_ref": raw_rel,
            "raw_ref": raw_rel, "raw_sha256": _sha(raw_path),
            "argv": ["python", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", node],
            "exit": rc, "subject_digest": subj, "build_digest": subj,
            "oracle_digest": od, "scope_digest": sd, "plan_revision": plan_revision,
        })
    ledger = {
        "schema_version": 1, "kind": "AES_VERIFIED_EXECUTION_LEDGER",
        "structural_projection": False, "mission_id": scope["mission_id"],
        "plan_revision": plan_revision, "scope_digest": sd, "oracle_digest": od,
        "subject_digest": subj, "build_digest": subj, "plan_digest": plan_digest,
        "cases": rows, "blocking_findings": [], "unknown_effects": [],
        "created_at": _utc(), "runner": "scripts/full_scope_gate.py",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }
    ledger = full_scope.seal(ledger, "ledger_digest")
    binding = {
        "schema_version": 1, "kind": "AES_FULL_SCOPE_BINDING",
        "mission_id": scope["mission_id"], "scope_digest": sd, "oracle_digest": od,
        "ledger_digest": ledger["ledger_digest"], "subject_digest": subj,
        "build_digest": subj, "plan_digest": plan_digest,
        "plan_revision": plan_revision, "maker_context_id": args.maker_context_id,
        "subject_files": nfiles, "created_at": _utc(),
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    binding = full_scope.seal(binding, "binding_digest")
    _write(evidence / "ledger.json", ledger)
    _write(evidence / "binding.json", binding)
    failed = [r["case_id"] for r in rows if r["status"] != "PASS"]
    result = {"ok": not failed, "cases": len(rows), "failed": failed,
              "subject_digest": subj, "subject_files": nfiles,
              "ledger_digest": ledger["ledger_digest"],
              "evidence_dir": str(evidence)}
    _write(evidence / "run-summary.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


def cmd_finalize(args) -> int:
    root = Path(args.root or ROOT).resolve()
    match = re.search(r"-(r\d+)-", AMBP_REVISION)
    rev_tag = match.group(1) if match else AMBP_REVISION.rsplit("-", 1)[-1]
    evidence = Path(args.evidence_dir or (root / "evidence" / rev_tag / "full-scope")).resolve()
    fs_dir = Path(args.fs_dir or (root / "AMBP" / "full_scope")).resolve()
    review = _read(Path(args.review)) if args.review else {}
    result = full_scope.evaluate_mission_files(
        fs_dir / "scope.json", fs_dir / "oracle-lock.json",
        evidence / "ledger.json", Path(args.review) if args.review else evidence / "fsar-review.json",
        evidence / "binding.json", root=root)
    out = Path(args.out or (evidence / "acceptance-result.json"))
    _write(out, result)
    if getattr(args, "state", None) and result.get("ok"):
        bundle = {
            "contract": _read(fs_dir / "scope.json"), "oracle": _read(fs_dir / "oracle-lock.json"),
            "ledger": _read(evidence / "ledger.json"),
            "review": _read(Path(args.review) if args.review else evidence / "fsar-review.json"),
            "binding": _read(evidence / "binding.json"),
        }
        reg = full_scope.register_evidence(
            args.state, bundle, runner_path=ROOT / "scripts" / "full_scope_gate.py", root=root)
        result["registered"] = {"bundle_digest": reg["bundle_digest"],
                                "runner_sha256": reg["runner_sha256"]}
        _write(out, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--spec", required=True)
    b.add_argument("--out-dir", default=None)
    b.add_argument("--root", default=None)
    r = sub.add_parser("run")
    r.add_argument("--root", default=None)
    r.add_argument("--fs-dir", default=None)
    r.add_argument("--evidence-dir", default=None)
    r.add_argument("--plan-revision", type=int, default=None,
                   help="Plan revision (defaults to scope.scope_revision)")
    r.add_argument("--maker-context-id", default="main-aes-v1")
    r.add_argument("--timeout", type=int, default=240)
    f = sub.add_parser("finalize")
    f.add_argument("--root", default=None)
    f.add_argument("--fs-dir", default=None)
    f.add_argument("--evidence-dir", default=None)
    f.add_argument("--review", default=None)
    f.add_argument("--out", default=None)
    f.add_argument("--state", default=None)
    args = ap.parse_args()
    return {"build": cmd_build, "run": cmd_run, "finalize": cmd_finalize}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
