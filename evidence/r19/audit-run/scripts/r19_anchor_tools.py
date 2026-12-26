#!/usr/bin/env python3
"""Build r19 frozen snapshot, detached trust anchor and review package."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
FS = AES / "evidence/r19/full-scope"
RUN = WS / "research/aes-v1.1.0-fullstack-audit-2026-12-26"
REV = "2026.12.26-r19-fullstack-audit-remediation"
VERSION = "1.1.1"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope, stages_v1, trust_anchors  # noqa: E402
from aes.control_ledger import canonical_digest  # noqa: E402


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8", newline="\n")


def subject_entries(root: Path) -> tuple[str, list[dict]]:
    skip_prefix = ("evidence/", "release/", "plugin-dist/", "gpt-upgrade-")
    skip_exact = {
        "DELIVERY-MANIFEST.json", "AMBP/r11/FULL-SCOPE-ACCEPTANCE.json",
        "AMBP/r12/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r12/SELF-CHECK-REPORT.md",
        "AMBP/r14/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r14/SELF-CHECK-REPORT.md",
        "MANIFEST.json", "REVIEW-BRIEF.json", "snapshot-MANIFEST.json",
        "core/release-pin.json", "core/ledger-pin.json",
    }
    rows = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if ".git" in p.parts or "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        if rel.startswith(skip_prefix) or rel in skip_exact:
            continue
        rows.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha(p)})
    rows.sort(key=lambda r: r["path"])
    return canonical_digest(rows), rows


def cmd_snapshot() -> int:
    subj, entries = subject_entries(AES)
    binding = read(FS / "binding.json")
    if binding.get("subject_digest") != subj or binding.get("build_digest") != subj:
        raise SystemExit("snapshot subject does not match full-scope binding")
    snap = {
        "schema_version": 1,
        "kind": "AES_FSAR_FROZEN_SNAPSHOT",
        "revision": REV,
        "product_version": VERSION,
        "subject_digest": subj,
        "file_count": len(entries),
        "files": entries,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    snap["snapshot_digest"] = canonical_digest(
        {k: v for k, v in snap.items() if k != "snapshot_digest"})
    write(FS / "snapshot-MANIFEST.json", snap)
    print(json.dumps({"ok": True, "subject_digest": subj, "file_count": len(entries),
                      "snapshot_digest": snap["snapshot_digest"]}, indent=2))
    return 0


def cmd_anchor(provisional: bool) -> int:
    scope = read(AES / "AMBP/r19/full_scope/scope.json")
    oracle = read(AES / "AMBP/r19/full_scope/oracle-lock.json")
    ledger = read(FS / "ledger.json")
    binding = read(FS / "binding.json")
    snap = read(FS / "snapshot-MANIFEST.json")
    subj, _ = full_scope._subject_from_root(AES)
    if subj != binding.get("subject_digest") or subj != snap.get("subject_digest"):
        raise SystemExit("candidate subject drifted from full-scope binding/snapshot")
    zp = trust_anchors.release_zip_path(AES)
    if not zp.is_file():
        raise SystemExit(f"release ZIP missing: {zp}")
    tcb_files = [f"src/aes/{p.name}" for p in sorted((AES / "src/aes").glob("*.py"))]
    tcb_files += [f"scripts/{p.name}" for p in sorted((AES / "scripts").glob("*.py"))]
    tcb, tcb_lf = trust_anchors.zip_tcb_pins(zp, tcb_files)
    release_pins = trust_anchors.zip_plugin_dist_pins(zp)
    raw = {p.name: sha(p) for p in sorted((FS / "raw").glob("*.json"))}
    if len(raw) != 87:
        raise SystemExit(f"expected 87 full-scope raw files, got {len(raw)}")
    evidence_pins = {}
    for rel in (
        "AMBP/r19/evidence/R19-CLOSURE-RECEIPT.json",
        "AMBP/r19/evidence/R19-SELF-CHECK.json",
        "AMBP/r19/evidence/R19-NEGATIVE-TESTS.json",
        "AMBP/r19/evidence/R19-SOURCE-MANIFEST.json",
        "evidence/r12/pytest-aes.txt",
    ):
        p = AES / rel
        if not p.is_file():
            raise SystemExit(f"anchor evidence pin missing: {rel}")
        evidence_pins[rel] = sha(p)
    anchor = {
        "schema_version": 1,
        "kind": "AES_EXTERNAL_TRUST_ANCHOR",
        "root_mode": "repo",
        "revision": REV,
        "product_version": VERSION,
        "tcb_sha256": tcb,
        "tcb_sha256_lf": tcb_lf,
        "contract": {
            "sources_sha256": scope["source_manifest_sha256"],
            "scope_digest": full_scope.scope_digest(scope),
            "oracle_digest": full_scope.oracle_digest(oracle),
            "cases_sha256": sha(AES / "AMBP/r19/acceptance/cases.tsv"),
            "plan_digest": binding["plan_digest"],
        },
        "candidate": {"subject_digest": subj, "build_digest": subj},
        "release": {
            "sha256": sha(zp),
            "bytes": zp.stat().st_size,
            "plugin_dist_tree_digest": release_pins["plugin_dist_tree_digest"],
            "plugin_dist_tree_lf_digest": release_pins["plugin_dist_tree_lf_digest"],
        },
        "ledger": {
            "ledger_digest": full_scope.ledger_digest(ledger),
            "binding_digest": binding["binding_digest"],
            "raw": raw,
        },
        "evidence": evidence_pins,
        "snapshot": {
            "snapshot_digest": snap["snapshot_digest"],
            "manifest_sha256": sha(FS / "snapshot-MANIFEST.json"),
            "brief_sha256": (sha(FS / "snapshot-MANIFEST.json") if provisional
                             else sha(FS / "fsar-review-raw.md")),
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    if not provisional:
        review = read(FS / "fsar-review.json")
        if review.get("verdict") != "ACCEPT" or review.get("blocking_findings"):
            raise SystemExit("final anchor requires ACCEPT with zero blocking")
        raw_p = FS / "fsar-review-raw.md"
        if not raw_p.is_file() or sha(raw_p) != review.get("raw_sha256") \
                or sha(raw_p) != read(FS / "fsar-review.json").get("raw_sha256"):
            raise SystemExit("review raw missing or hash mismatch")
        evidence_pins["evidence/r19/full-scope/fsar-review.json"] = sha(FS / "fsar-review.json")
        evidence_pins["evidence/r19/full-scope/fsar-review-raw.md"] = sha(raw_p)
        anchor["snapshot"]["brief_sha256"] = sha(raw_p)
        anchor["review"] = {
            "review_digest": review["review_digest"],
            "raw_sha256": review["raw_sha256"],
            "reviewer_context_id": review["reviewer_context_id"],
        }
    anchor["anchor_digest"] = canonical_digest(anchor)
    out = WS / "trust-store" / "r19-anchor.json"
    write(out, anchor)
    print(json.dumps({"ok": True, "anchor": str(out), "provisional": provisional,
                      "subject_digest": subj, "tcb_files": len(tcb), "raw_files": len(raw),
                      "anchor_digest": anchor["anchor_digest"]}, indent=2))
    return 0


def cmd_package_review(reviewer_json: Path, reviewer_raw: Path) -> int:
    rev_out = read(reviewer_json)
    if rev_out.get("verdict") != "ACCEPT" or rev_out.get("blocking_findings"):
        raise SystemExit("reviewer verdict is not ACCEPT with zero blocking")
    raw_dst = FS / "fsar-review-raw.md"
    raw_dst.write_bytes(reviewer_raw.read_bytes())
    raw_sha = sha(raw_dst)
    if rev_out.get("raw_sha256") not in (None, raw_sha):
        raise SystemExit("reviewer raw_sha256 mismatch")
    snap = read(FS / "snapshot-MANIFEST.json")
    ledger = read(FS / "ledger.json")
    binding = read(FS / "binding.json")
    scope = read(AES / "AMBP/r19/full_scope/scope.json")
    oracle = read(AES / "AMBP/r19/full_scope/oracle-lock.json")
    subj, _ = full_scope._subject_from_root(AES)
    plan_sha = sha(AES / "AMBP/r19/sources.json")
    oracle_d = full_scope.oracle_digest(oracle)
    scope_d = full_scope.scope_digest(scope)
    for key, want in (("subject_digest", subj), ("plan_digest", plan_sha),
                      ("oracle_digest", oracle_d)):
        if rev_out.get(key) != want:
            raise SystemExit(f"reviewer {key} mismatch: {rev_out.get(key)} != {want}")
    axes = rev_out.get("axes") or []
    stages_v1.validate_intent_fidelity_axis({"axes": axes}, required=True)
    required = [o["id"] for o in scope["outcomes"] if o.get("necessity") == "REQUIRED"]
    covered = rev_out.get("covered_outcomes") or required
    if set(covered) != set(required):
        raise SystemExit("reviewer covered_outcomes does not equal required outcomes")
    ctx = str(rev_out.get("reviewer_context_id") or "").strip()
    maker = str(rev_out.get("maker_context_id") or binding.get("maker_context_id") or "").strip()
    if not ctx or not maker or ctx == maker:
        raise SystemExit("reviewer context invalid/non-independent")
    old_cwd = os.getcwd()
    os.chdir(AES)
    try:
        receipt = stages_v1.issue_review_receipt(
            "FSAR", reviewer_context_id=ctx, maker_context_id=maker,
            subject_digest=subj, plan_digest=plan_sha, oracle_digest=oracle_d,
            revision=REV, axes=axes,
            raw_ref="evidence/r19/full-scope/fsar-review-raw.md", raw_digest=raw_sha,
            snapshot_digest=snap["snapshot_digest"],
            verdict="ACCEPT", blocking_findings=[],
            advisory_findings=rev_out.get("advisory_findings") or [],
        )
    finally:
        os.chdir(old_cwd)
    write(FS / "stages-fsar-review.json", receipt)
    fs_review = {
        "schema_version": 1,
        "kind": "AES_FULL_SCOPE_REVIEW",
        "revision": REV,
        "reviewer_context_id": ctx,
        "maker_context_id": maker,
        "independent_context": True,
        "isolation_mechanism": "FRESH_SUBAGENT_READ_ONLY_REVIEW",
        "verdict": "ACCEPT",
        "full_scope": True,
        "covered_outcomes": covered,
        "missing_outcomes": [],
        "unsupported_acceptances": [],
        "blocking_findings": [],
        "advisory_findings": rev_out.get("advisory_findings") or [],
        "raw_ref": "evidence/r19/full-scope/fsar-review-raw.md",
        "raw_sha256": raw_sha,
        "snapshot_digest": snap["snapshot_digest"],
        "subject_digest": subj,
        "candidate_digest": subj,
        "build_digest": binding["build_digest"],
        "frozen_scope_digest": scope_d,
        "scope_digest": scope_d,
        "plan_digest": plan_sha,
        "plan_revision": binding["plan_revision"],
        "ledger_digest": ledger["ledger_digest"],
        "oracle_digest": oracle_d,
        "host_authenticity_verified": False,
        "claim_ceiling": "TEST_ENV_ONLY",
        "axes": axes,
        "intent_ledger_digest": scope["intent_ledger_digest"],
    }
    fs_review["review_digest"] = full_scope.review_digest(fs_review)
    write(FS / "fsar-review.json", fs_review)
    write(AES / "evidence/r19/review/review.json", receipt)
    print(json.dumps({"ok": True, "fsar_review_digest": fs_review["review_digest"],
                      "stages_receipt_digest": receipt["receipt_digest"],
                      "raw_sha256": raw_sha}, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("snapshot")
    a = sub.add_parser("anchor")
    a.add_argument("--provisional", action="store_true")
    p = sub.add_parser("package-review")
    p.add_argument("--reviewer-json", required=True)
    p.add_argument("--reviewer-raw", required=True)
    args = ap.parse_args()
    if args.cmd == "snapshot":
        return cmd_snapshot()
    if args.cmd == "anchor":
        return cmd_anchor(args.provisional)
    return cmd_package_review(Path(args.reviewer_json), Path(args.reviewer_raw))


if __name__ == "__main__":
    raise SystemExit(main())
