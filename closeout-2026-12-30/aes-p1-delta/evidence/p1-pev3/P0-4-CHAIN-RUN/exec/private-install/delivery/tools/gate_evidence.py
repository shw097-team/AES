#!/usr/bin/env python3
"""SRC06:G-EVIDENCE raw evidence: closure, artifact drift and subject existence.

Three questions, all answered by reading bytes:

  A. package drift - do the private package manifests still describe the
     sources they list?  A drifted skill/config makes its old evidence unusable.
  B. declared closure - do the artifacts that other records point at exist with
     the digest those records claim?
  C. subject existence - does every evidence file that declares a subject/tree
     name a commit that exists here, with that tree?

  python gate_evidence.py --repo <checkout> --evidence-root <M/evidence> --out EV.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(repo: Path, *args) -> tuple[int, str]:
    proc = subprocess.run(["git", "-C", str(repo)] + list(args),
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip()


def package_drift(repo: Path) -> dict:
    rows, bad = [], []
    for manifest_path in sorted((repo / "packages").glob("*/manifest.json")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        body = {k: v for k, v in manifest.items() if k != "package_digest"}
        digest_ok = hashlib.sha256(
            json.dumps(body, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")).encode("utf-8")).hexdigest() == manifest.get("package_digest")
        mismatched = []
        for item in manifest.get("files") or []:
            target = repo / item.get("path", "")
            if not target.is_file() or sha(target) != item.get("sha256"):
                mismatched.append(item.get("path"))
        rows.append({"package": manifest_path.parent.name, "digest_ok": digest_ok,
                     "mismatched": mismatched})
        if not digest_ok or mismatched:
            bad.append(manifest_path.parent.name)
    return {"ok": not bad, "packages": rows, "failed": bad}


CLAIM_KEYS = {"artifacts", "files", "refs", "evidence", "closure"}


def declared_closure(evidence_root: Path, files, repo: Path | None = None) -> dict:
    """For an explicit closure set: every sha256 it claims must match a real file.

    A claim list may not silently degrade to prose: a ref inside an
    ``artifacts``/``files``/``refs`` list, or any ref that declares a digest or
    a root, must carry a full SHA-256.  Before this, a missing or abbreviated
    digest was skipped, so a closure set could check nothing and still PASS.
    """
    checked, bad, missing_set = 0, [], []
    for name in files:
        path = Path(evidence_root) / name
        if not path.is_file():
            missing_set.append(name)
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            bad.append({"file": name, "why": "UNPARSEABLE"})
            continue

        def check_ref(node):
            nonlocal checked
            rel = node.get("path")
            if not isinstance(rel, str):
                return
            digest = node.get("sha256")
            if not isinstance(digest, str) or not HEX64.match(digest):
                bad.append({"file": name, "ref": rel, "why": "NO_DIGEST"})
                return
            # A record may name a file of the repository instead of the
            # evidence store; it must say so, or the ref is not checkable.
            root_kind = node.get("root", "evidence")
            if root_kind == "repo" and repo is not None:
                target = Path(repo) / rel
            elif root_kind == "evidence":
                target = Path(evidence_root) / rel
            else:
                bad.append({"file": name, "ref": rel, "why": "UNKNOWN_ROOT"})
                return
            checked += 1
            if not target.is_file() or sha(target) != digest:
                bad.append({"file": name, "ref": rel,
                            "why": "MISSING" if not target.is_file() else "DIGEST"})

        def walk(node, in_claim=False):
            if isinstance(node, dict):
                if isinstance(node.get("path"), str) and (
                        "sha256" in node or "root" in node or in_claim):
                    check_ref(node)
                for key, value in node.items():
                    walk(value, in_claim=(key in CLAIM_KEYS
                                          and isinstance(value, list)))
            elif isinstance(node, list):
                for item in node:
                    walk(item, in_claim=in_claim)

        walk(doc)
    return {"ok": not bad and not missing_set, "set": len(files),
            "refs_checked": checked, "missing_from_set": missing_set,
            "bad": bad[:10], "bad_count": len(bad)}


def subject_existence(repo: Path, evidence_root: Path, files) -> dict:
    declared, bad, no_subject = 0, [], []
    for name in files:
        path = Path(evidence_root) / name
        if not path.is_file():
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(doc, dict):
            continue
        subject, tree = doc.get("subject"), doc.get("tree")
        if subject is None:
            no_subject.append(name)
            continue
        if not isinstance(subject, str) or not HEX40.match(subject):
            bad.append({"file": name, "subject": str(subject)[:60], "why": "MALFORMED"})
            continue
        declared += 1
        rc, _ = git(repo, "cat-file", "-e", f"{subject}^{{commit}}")
        if rc != 0:
            bad.append({"file": name, "subject": subject, "why": "NO_SUCH_COMMIT"})
            continue
        if isinstance(tree, str) and HEX40.match(tree):
            rc2, actual = git(repo, "rev-parse", f"{subject}^{{tree}}")
            if rc2 != 0 or actual != tree:
                bad.append({"file": name, "subject": subject, "why": "TREE_MISMATCH"})
    return {"ok": not bad, "subjects_declared": declared,
            "no_subject_declared": no_subject, "bad": bad[:10],
            "bad_count": len(bad)}


def evaluate(repo: Path, evidence_root: Path, files) -> dict:
    repo, evidence_root = Path(repo), Path(evidence_root)
    drift = package_drift(repo)
    closure = declared_closure(evidence_root, files, repo)
    subjects = subject_existence(repo, evidence_root, files)
    ok = drift["ok"] and closure["ok"] and subjects["ok"]
    return {
        "schema_version": 1,
        "kind": "GATE_EVIDENCE_RAW",
        "formal": False,
        "package_drift": drift,
        "declared_closure": closure,
        "subject_existence": subjects,
        "verdict": "PASS" if ok else "FAIL",
        "note": ("Raw evidence for SRC06 G-EVIDENCE. Findings closure still needs the "
                 "register itself and an independent reader; this file never signs."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--evidence-root", required=True)
    ap.add_argument("--closure-set", required=True,
                    help='JSON {"files": ["A.json", ...]} naming the artifacts to assert')
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    files = json.loads(Path(a.closure_set).read_text(encoding="utf-8")).get("files") or []
    out = evaluate(Path(a.repo), Path(a.evidence_root), files)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": out["verdict"],
                      "drift_failed": out["package_drift"]["failed"],
                      "closure_bad": out["declared_closure"]["bad_count"],
                      "subject_bad": out["subject_existence"]["bad_count"]},
                     ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
