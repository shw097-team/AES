#!/usr/bin/env python3
"""Refresh AMBP r19 receipts, mirror pins, self-check and negative suites."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
REV = "2026.12.26-r19-fullstack-audit-remediation"
R19 = AES / "AMBP/r19"
EV = AES / "evidence/r19"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8", newline="\n")


def tree_digest(root: Path) -> tuple[str, int]:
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


def run(argv: list[str], *, allow: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
                "PYTHONPATH": str(AES / "src")})
    cp = subprocess.run(argv, cwd=str(AES), env=env, capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=600)
    if cp.returncode not in allow:
        print(cp.stdout)
        print(cp.stderr, file=sys.stderr)
        raise SystemExit(f"command failed rc={cp.returncode}: {argv}")
    return cp


def main() -> int:
    # 1) Closure receipt: bind current r19 bytes and remove the misleading
    #    historical r18_sources_sha256 key copied by an earlier draft.
    closure_p = R19 / "evidence/R19-CLOSURE-RECEIPT.json"
    closure = read(closure_p)
    closure.pop("r18_sources_sha256", None)
    closure["r19_sources_sha256"] = sha(R19 / "sources.json")
    closure["revision"] = REV
    bundle = read(R19 / "bundle/bundle.json")
    ledger = read(R19 / "evidence/INTENT-LEDGER.json")
    closure["bundle_digest"] = bundle["bundle_digest"]
    closure["bundle_content_digest"] = bundle["content_digest"]
    closure["intent_ledger_digest"] = ledger["ledger_digest"]
    closure["ok"] = True
    write(closure_p, closure)

    # 2) Source manifest hashes the exact core/evidence files it names.
    rels = [
        "sources.json", "dag.tsv", "acceptance/cases.tsv", "TRACEABILITY.tsv",
        "bundle/bundle.json", "bundle/packs/01-intent-outcomes.md",
        "bundle/packs/02-domain-requirements.md",
        "full_scope/scope.json", "full_scope/oracle-lock.json",
        "evidence/INTENT-LEDGER.json", "evidence/OWNER-INTENT-ANCHORS.json",
        "evidence/R19-CLOSURE-RECEIPT.json",
    ]
    files = []
    for rel in rels:
        p = R19 / rel
        if not p.is_file():
            raise SystemExit(f"missing r19 manifest source: {rel}")
        files.append({"path": rel, "sha256": sha(p), "bytes": p.stat().st_size})
    write(R19 / "evidence/R19-SOURCE-MANIFEST.json", {
        "schema_version": 1,
        "kind": "AMBP_R19_SOURCE_MANIFEST",
        "revision": REV,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "files": files,
    })

    # 3) Mirror pins for r19 and root sync references.
    tree, count = tree_digest(R19)
    sources_sha = sha(R19 / "sources.json")
    mirror = read(R19 / "MIRROR-SYNC.json")
    mirror["revision"] = REV
    mirror["r19_tree_digest"] = tree
    mirror["r19_tree_file_count"] = count
    mirror["r19_sources_sha256"] = sources_sha
    write(R19 / "MIRROR-SYNC.json", mirror)
    root_mirror_p = AES / "AMBP/MIRROR-SYNC.json"
    root_mirror = read(root_mirror_p)
    root_mirror["revision"] = REV
    root_mirror["r19_tree_digest"] = tree
    root_mirror["r19_tree_file_count"] = count
    root_mirror["r19_sources_sha256"] = sources_sha
    root_mirror["r19_tree_digest_ref"] = "AMBP/r19/MIRROR-SYNC.json"
    write(root_mirror_p, root_mirror)

    # 4) Validators / negative suites.  Generated receipts are excluded from
    #    the r19 tree digest by validate_r19._tree_digest.
    r19_self = run([sys.executable, "-B", "AMBP/r19/validation/validate_r19.py",
                    "--root", "."]).stdout
    self_doc = json.loads(r19_self)
    if not self_doc.get("ok"):
        print(r19_self)
        raise SystemExit("r19 self-check failed")
    write(R19 / "evidence/R19-SELF-CHECK.json", self_doc)
    replay = run([sys.executable, "-B", "AMBP/r19/validation/validate_r17.py",
                  "--root", ".", "--out",
                  "AMBP/r19/evidence/R19-HISTORICAL-R17-REPLAY.json"], allow=(0, 1))
    replay_doc = read(R19 / "evidence/R19-HISTORICAL-R17-REPLAY.json")
    neg = run([sys.executable, "-B", "AMBP/r19/validation/validate_r17.py",
               "--root", ".", "--negative-tests", "--out",
               "AMBP/r19/evidence/R19-NEGATIVE-TESTS.json"])
    neg_doc = read(R19 / "evidence/R19-NEGATIVE-TESTS.json")
    if not neg_doc.get("ok"):
        raise SystemExit("r19 negative tests not ok")
    out = {
        "ok": True,
        "r19_tree_digest": tree,
        "r19_tree_file_count": count,
        "r19_sources_sha256": sources_sha,
        "self_check_ok": self_doc.get("ok"),
        "replay_historical_errors": len(replay_doc.get("errors") or []),
        "negative_ok": neg_doc.get("ok"),
        "negative_mutants": neg_doc.get("mutant_count"),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
