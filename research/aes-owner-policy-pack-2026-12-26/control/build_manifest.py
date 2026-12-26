"""Build SUBJECT.json / MANIFEST.json / RUN-MANIFEST.json for the policy-pack deliverable.

Usage:
  python -B build_manifest.py subject
  python -B build_manifest.py manifest
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
WS = RUN.parents[1]
DELIV = WS / "deliverables" / "aes-owner-policy-pack-2026-12-26"
TZ = timezone(timedelta(hours=8))
NOW = datetime.now(TZ).isoformat(timespec="seconds")

# Receipts/metadata excluded from the reviewed subject digest.
SUBJECT_EXCLUDE_PREFIXES = ("evidence/review/",)
SUBJECT_EXCLUDE_EXACT = {"MANIFEST.json", "SECRET-SCAN.json", "REMOTE-READBACK.json", "CLOSEOUT.md", "HANDOFF.md", "SUBJECT.json"}


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def listing(root: Path, excludes=()) -> list[dict]:
    out = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if any(rel.startswith(x) for x in excludes):
            continue
        out.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    return out


def subject() -> None:
    files = []
    for p in sorted(DELIV.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(DELIV).as_posix()
        if rel in SUBJECT_EXCLUDE_EXACT or any(rel.startswith(x) for x in SUBJECT_EXCLUDE_PREFIXES):
            continue
        if "__pycache__" in rel or rel.endswith(".pyc"):
            continue
        files.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    agg = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    doc = {"schema_version": 1, "kind": "AES_POLICY_PACK_REVIEW_SUBJECT", "generated_at": NOW, "file_count": len(files), "subject_digest": agg, "files": files}
    (DELIV / "SUBJECT.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"subject_digest": agg, "file_count": len(files)}))


def manifest() -> None:
    files = listing(DELIV, excludes=("SUBJECT.json", "MANIFEST.json", "__pycache__"))
    subj = json.loads((DELIV / "SUBJECT.json").read_text(encoding="utf-8"))
    doc = {
        "schema_version": 1,
        "kind": "AES_POLICY_PACK_DELIVERABLE_MANIFEST",
        "generated_at": NOW,
        "status": "RESEARCH_AND_PLANNING_ONLY",
        "claim_ceiling": "TEST_ENV_ONLY",
        "deliverable_root": "deliverables/aes-owner-policy-pack-2026-12-26",
        "subject_digest": subj["subject_digest"],
        "file_count": len(files),
        "files": files,
    }
    (DELIV / "MANIFEST.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run_files = listing(RUN, excludes=("staging/", "__pycache__"))
    rdoc = {
        "schema_version": 1,
        "kind": "AES_POLICY_PACK_RUN_MANIFEST",
        "generated_at": NOW,
        "run_root": "research/aes-owner-policy-pack-2026-12-26",
        "file_count": len(run_files),
        "files": run_files,
    }
    (RUN / "RUN-MANIFEST.json").write_text(json.dumps(rdoc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"manifest_files": len(files), "run_files": len(run_files)}))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "subject"
    {"subject": subject, "manifest": manifest}[mode]()
