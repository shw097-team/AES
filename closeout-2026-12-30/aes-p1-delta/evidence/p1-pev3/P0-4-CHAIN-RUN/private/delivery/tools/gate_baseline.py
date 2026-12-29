#!/usr/bin/env python3
"""SRC06:G-BASELINE evidence: the active AMBP, its approval and the repo spec.

Checks, all by reading bytes:
  1. ACTIVE-TARGET.revision names an existing revision directory
  2. that revision's governance/manifest.json sha256 equals the recorded
     candidate_manifest_sha256
  3. manifest.native_target_sha256 equals ACTIVE-TARGET.spec_sha256
  4. approval.subject_sha256 equals the same spec digest, decision is
     APPROVED_TARGET and the product stays on hold
  5. the revision carries a change-request file for its own adoption
  6. the working OpenSpec spec is byte-identical to the revision's copy
  7. every file the manifest lists still matches bytes+sha256

  python gate_baseline.py --ambp <R/PA-ASES_AMBP> --repo <checkout> --out EV.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

SPEC_REL = "openspec/changes/build-private-ase-stack/specs/private-engineering/spec.md"


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def evaluate(ambp: Path, repo: Path) -> dict:
    ambp, repo = Path(ambp), Path(repo)
    checks = []

    def add(name, ok, detail=None):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    target_path = ambp / "ACTIVE-TARGET.json"
    if not target_path.is_file():
        add("active_target_present", False, str(target_path))
        return {"schema_version": 1, "kind": "GATE_BASELINE_EVIDENCE",
                "verdict": "FAIL", "checks": checks}
    target = json.loads(target_path.read_text(encoding="utf-8"))
    rev_root = Path(target.get("local_root") or "")
    add("revision_dir_exists", rev_root.is_dir(), str(rev_root))
    if not rev_root.is_dir():
        return {"schema_version": 1, "kind": "GATE_BASELINE_EVIDENCE",
                "verdict": "FAIL", "checks": checks}
    add("revision_matches_dir", rev_root.name == target.get("revision"),
        {"dir": rev_root.name, "recorded": target.get("revision")})

    manifest_path = rev_root / "governance" / "manifest.json"
    manifest_ok = manifest_path.is_file()
    add("manifest_present", manifest_ok, str(manifest_path))
    manifest = {}
    if manifest_ok:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        got = sha(manifest_path)
        add("manifest_sha_matches_active_target",
            got == target.get("candidate_manifest_sha256"),
            {"computed": got, "recorded": target.get("candidate_manifest_sha256")})
        add("manifest_native_target_matches_spec",
            manifest.get("native_target_sha256") == target.get("spec_sha256"),
            {"manifest": manifest.get("native_target_sha256"),
             "active": target.get("spec_sha256")})

    approval_path = rev_root / "governance" / "approval.json"
    approval_ok = approval_path.is_file()
    add("approval_present", approval_ok, str(approval_path))
    if approval_ok:
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
        add("approval_subject_matches_spec",
            approval.get("subject_sha256") == target.get("spec_sha256"),
            {"approval": approval.get("subject_sha256"),
             "active": target.get("spec_sha256")})
        add("approval_decision_admits_target",
            approval.get("decision") == "APPROVED_TARGET",
            approval.get("decision"))
        add("product_still_on_hold",
            approval.get("product") == "PRODUCT_HOLD"
            and target.get("product") == "PRODUCT_HOLD",
            {"approval": approval.get("product"), "active": target.get("product")})

    crs = sorted((rev_root / "governance").glob("CR-*.md"))
    add("adoption_change_request_present", bool(crs), [c.name for c in crs])
    if crs:
        add("change_request_names_the_revision",
            any(target.get("revision") in c.read_text(encoding="utf-8")
                for c in crs),
            [c.name for c in crs])

    rev_spec = rev_root / SPEC_REL
    repo_spec = repo / SPEC_REL
    if rev_spec.is_file() and repo_spec.is_file():
        same = lf(rev_spec.read_bytes()) == lf(repo_spec.read_bytes())
        add("repo_spec_matches_revision_copy", same,
            {"revision_sha256": sha(rev_spec), "repo_sha256": sha(repo_spec)})
    else:
        add("repo_spec_matches_revision_copy", False,
            {"revision": str(rev_spec.is_file()), "repo": str(repo_spec.is_file())})

    listed = manifest.get("files") or []
    excluded = set(manifest.get("verification_excluded") or [])
    bad, missing, checked = [], [], 0
    for row in listed:
        rel = row.get("path")
        if not rel or rel in excluded:
            continue
        path = rev_root / rel
        if not path.is_file():
            missing.append(rel)
            continue
        data = path.read_bytes()
        if len(data) != row.get("bytes") or hashlib.sha256(data).hexdigest() != row.get("sha256"):
            bad.append(rel)
        checked += 1
    add("manifest_files_match_bytes_and_digest",
        checked > 0 and not bad and not missing,
        {"checked": checked, "mismatch": bad[:5], "missing": missing[:5],
         "listed": len(listed), "excluded": sorted(excluded)})

    ok = all(c["ok"] for c in checks)
    return {
        "schema_version": 1,
        "kind": "GATE_BASELINE_EVIDENCE",
        "formal": False,
        "ambp_active_target_sha256": sha(target_path),
        "revision": target.get("revision"),
        "spec_sha256": target.get("spec_sha256"),
        "checks": checks,
        "verdict": "PASS" if ok else "FAIL",
        "note": ("Evidence for SRC06:G-BASELINE. A trusted adjudicator still has to "
                 "sign the gate; this file is raw, not a verdict of record."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ambp", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = evaluate(Path(a.ambp), Path(a.repo))
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    failed = [c["check"] for c in out["checks"] if not c["ok"]]
    print(json.dumps({"verdict": out["verdict"], "failed": failed}, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
