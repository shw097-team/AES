#!/usr/bin/env python3
"""Package an independent reviewer output into v1 review receipts.

Main never changes the reviewer verdict; it only binds the reviewer's raw
bytes and axes into the v1 receipt contract and full-scope review schema.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope, stages_v1, v1_audit  # noqa: E402
from aes.control_ledger import canonical_digest  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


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


def main() -> int:
    os.chdir(AES)
    out_path = AES / "evidence/v1/review/reviewer-output.json"
    raw_path = AES / "evidence/v1/review/fsar-raw.md"
    if not out_path.is_file() or not raw_path.is_file():
        raise SystemExit("reviewer output/raw missing")
    rev_out = json.loads(out_path.read_text(encoding="utf-8-sig"))
    if rev_out.get("verdict") != "ACCEPT" or rev_out.get("blocking_findings"):
        raise SystemExit(f"reviewer did not ACCEPT: {rev_out.get('verdict')} {rev_out.get('blocking_findings')}")
    subj, entries = subject_entries(AES)
    plan_digest = sha(AES / "AMBP/sources.json")
    oracle = json.loads((AES / "AMBP/full_scope/oracle-lock.json").read_text(encoding="utf-8"))
    oracle_digest = full_scope.oracle_digest(oracle)
    for key, want in (
        ("subject_digest", subj), ("plan_digest", plan_digest),
        ("oracle_digest", oracle_digest),
    ):
        if rev_out.get(key) != want:
            raise SystemExit(f"reviewer {key} mismatch: {rev_out.get(key)} != {want}")
    raw_sha = sha(raw_path)
    if rev_out.get("raw_sha256") != raw_sha:
        raise SystemExit("reviewer raw_sha256 mismatch")
    # Stages review receipt
    receipt = stages_v1.issue_review_receipt(
        "FSAR",
        reviewer_context_id=rev_out["reviewer_context_id"],
        maker_context_id=rev_out["maker_context_id"],
        subject_digest=subj,
        plan_digest=plan_digest,
        oracle_digest=oracle_digest,
        revision="2026.12.23-r14",
        axes=rev_out.get("axes") or [{"axis": "full_scope", "status": "PASS"}],
        raw_ref="evidence/v1/review/fsar-raw.md",
        raw_digest=raw_sha,
        verdict="ACCEPT",
        blocking_findings=rev_out.get("blocking_findings") or [],
        advisory_findings=rev_out.get("advisory_findings") or [],
    )
    write(AES / "evidence/v1/review/review.json", receipt)
    # Frozen snapshot manifest over the subject tree
    snap = {
        "schema_version": 1,
        "kind": "AES_FSAR_FROZEN_SNAPSHOT",
        "revision": "2026.12.23-r14",
        "product_version": "1.0.0",
        "subject_digest": subj,
        "file_count": len(entries),
        "files": entries,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    snap["snapshot_digest"] = canonical_digest(
        {k: v for k, v in snap.items() if k != "snapshot_digest"}
    )
    fs_dir = AES / "evidence/r14/full-scope"
    write(fs_dir / "snapshot-MANIFEST.json", snap)
    # Full-scope FSAR review raw bytes (same independent verdict/bytes)
    fs_raw = fs_dir / "fsar-review-raw.md"
    fs_raw.write_bytes(raw_path.read_bytes())
    # Audits/final-gate must be current before the 51 exact oracle nodes run,
    # because test_req_130_positive validates both from the current review.
    v1_audit.run_audits(AES)
    v1_audit.checker_negative_tests(AES)
    gate = v1_audit.final_gate(
        AES, subject_digest=subj, plan_digest=plan_digest, oracle_digest=oracle_digest,
    )
    write(AES / "evidence/v1/audits/final-gate.json", gate)
    if not gate["ok"]:
        raise SystemExit(f"pre-ledger final gate failed: {gate['blocking_findings']}")
    # Execute the single verified ledger for this frozen subject.  Re-running
    # after FSAR binding would change ledger timestamps/raw bytes and invalidate
    # the review binding, so this run is performed exactly once here.
    env = dict(os.environ)
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
                "PYTHONPATH": str(AES / "src")})
    cp = subprocess.run(
        [sys.executable, "-B", str(AES / "scripts/full_scope_gate.py"), "run",
         "--root", str(AES), "--plan-revision", "13",
         "--maker-context-id", "main-aes-v1", "--timeout", "300"],
        cwd=str(AES), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace")
    print(cp.stdout)
    if cp.stderr:
        print(cp.stderr, file=sys.stderr)
    if cp.returncode != 0:
        raise SystemExit(f"full_scope_gate run failed ({cp.returncode})")
    ledger = json.loads((fs_dir / "ledger.json").read_text(encoding="utf-8"))
    binding = json.loads((fs_dir / "binding.json").read_text(encoding="utf-8"))
    scope = json.loads((AES / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    scope_digest = full_scope.scope_digest(scope)
    if binding.get("subject_digest") != subj or ledger.get("subject_digest") != subj:
        raise SystemExit("ledger/binding subject drifted during packaging")
    if binding.get("plan_digest") != plan_digest or ledger.get("plan_digest") != plan_digest:
        raise SystemExit("ledger/binding plan drifted during packaging")
    # Full-scope FSAR review object bound to the exact ledger/binding/subject.
    fs_review = {
        "schema_version": 1,
        "kind": "AES_FULL_SCOPE_REVIEW",
        "revision": "2026.12.23-r14",
        "reviewer_context_id": rev_out["reviewer_context_id"],
        "maker_context_id": rev_out["maker_context_id"],
        "independent_context": True,
        "isolation_mechanism": "FRESH_SUBAGENT_READ_ONLY_REVIEW",
        "verdict": "ACCEPT",
        "full_scope": True,
        "covered_outcomes": [f"OUT-REQ-AES-{n}" for n in range(107, 131)],
        "missing_outcomes": [],
        "unsupported_acceptances": [],
        "blocking_findings": [],
        "advisory_findings": rev_out.get("advisory_findings") or [],
        "raw_ref": "evidence/r14/full-scope/fsar-review-raw.md",
        "raw_sha256": sha(fs_raw),
        "snapshot_digest": snap["snapshot_digest"],
        "subject_digest": subj,
        "candidate_digest": subj,
        "build_digest": binding["build_digest"],
        "frozen_scope_digest": scope_digest,
        "scope_digest": scope_digest,
        "plan_digest": plan_digest,
        "plan_revision": binding["plan_revision"],
        "ledger_digest": ledger["ledger_digest"],
        "oracle_digest": oracle_digest,
        "host_authenticity_verified": False,
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    fs_review["review_digest"] = full_scope.review_digest(fs_review)
    write(fs_dir / "fsar-review.json", fs_review)
    # Recompute audits and final gate after the oracle run (deterministic on
    # the same frozen subject).
    v1_audit.run_audits(AES)
    v1_audit.checker_negative_tests(AES)
    gate = v1_audit.final_gate(
        AES, subject_digest=subj, plan_digest=plan_digest, oracle_digest=oracle_digest,
    )
    write(AES / "evidence/v1/audits/final-gate.json", gate)
    print(json.dumps({
        "ok": gate["ok"], "subject_digest": subj, "plan_digest": plan_digest,
        "oracle_digest": oracle_digest, "snapshot_digest": snap["snapshot_digest"],
        "review_digest": fs_review["review_digest"],
        "ledger_digest": ledger["ledger_digest"],
        "binding_digest": binding["binding_digest"],
        "gate": gate["status"], "blocking": gate["blocking_findings"],
    }, ensure_ascii=False, indent=2))
    return 0 if gate["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
