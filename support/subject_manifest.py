#!/usr/bin/env python3
"""Compute the frozen construction subject SHA-256 used as bundle target_ref.

The subject is exactly the frozen behaviour spec, tasks, cases and DAG.
It intentionally excludes the bundle, VERSION, approvals, snapshots and this
manifest, so the digest cannot reference itself or later delivery commits.

  python support/subject_manifest.py --write evidence/subject-manifest.json
  python support/subject_manifest.py --check evidence/subject-manifest.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def subject_paths(root: Path) -> list[Path]:
    base = root / "openspec" / "changes" / "build-ckrs"
    paths = [base / "proposal.md", base / "design.md", base / "tasks.md"]
    paths += sorted((base / "specs").rglob("spec.md"))
    paths += [root / "cases" / "cases.tsv",
              root / "cases" / "expected-case-ids.json",
              root / "dag.tsv"]
    missing = [p for p in paths if not p.is_file()]
    if missing:
        raise SystemExit("FAIL-CLOSED: missing subject member " + ", ".join(
            str(p) for p in missing))
    return paths


def build(root: Path) -> dict:
    files = []
    for path in subject_paths(root):
        rel = path.relative_to(root).as_posix()
        files.append({"path": rel, "bytes": path.stat().st_size,
                      "sha256": sha_file(path)})
    digest = hashlib.sha256(canonical(
        {item["path"]: item["sha256"] for item in files})).hexdigest()
    return {
        "schema_version": 1,
        "algorithm": "sha256(canonical_json({relative_path: sha256}/sorted))",
        "excludes": ["bundle/", "VERSION.json", "construction-gate.json",
                     "approvals/", "snapshots/", "evidence/", "support/"],
        "files": files,
        "subject_sha256": digest,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path,
                        default=Path(__file__).resolve().parents[1])
    parser.add_argument("--write", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args(argv)
    manifest = build(args.root)
    if args.write:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(json.dumps(manifest, ensure_ascii=False,
                                         indent=2) + "\n", encoding="utf-8")
    if args.check:
        declared = json.loads(args.check.read_text(encoding="utf-8"))
        if declared.get("subject_sha256") != manifest["subject_sha256"]:
            print("FAIL-CLOSED: subject digest mismatch", file=sys.stderr)
            return 1
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
