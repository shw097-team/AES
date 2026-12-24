#!/usr/bin/env python3
"""Create an explicit clean-baseline preflight lock for a new construction session.

This does not modify repositories, Oracle, or exact set. It records the chosen
clean HEADs/tags and Owner authorization hash for preflight.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def git(repo: Path, *args: str) -> str:
    cp = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    if cp.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {cp.stderr.strip()}")
    return cp.stdout.strip()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--authorization-rel", required=True,
                    help="Owner-approved authorization path relative to workspace")
    ap.add_argument("--out", required=True)
    ap.add_argument("--aes-tag", default="v1.0.0")
    ap.add_argument("--ckrs-tag", default="v0.7.0")
    ap.add_argument("--pa-compiler-tag", default="pa-ases-blueprint-compiler-v0.5.0")
    ap.add_argument("--pa-fde-tag", default="pa-ases-fde-stack-v0.4.0")
    args = ap.parse_args()

    workspace = Path(args.workspace).resolve()
    repos = ("AES", "AES-CKRS", "AES-PA-ASES")
    heads = {}
    dirty = {}
    for name in repos:
        repo = workspace / name
        if not repo.is_dir():
            raise SystemExit(f"REPO_MISSING:{name}")
        status = git(repo, "status", "--porcelain=v1", "--untracked-files=all")
        dirty[name] = [x for x in status.splitlines() if x.strip()]
        heads[name] = git(repo, "rev-parse", "HEAD")
    if any(dirty.values()):
        raise SystemExit("DIRTY_WORKTREE:" + json.dumps({k: len(v) for k, v in dirty.items() if v}))

    auth = workspace / args.authorization_rel
    if not auth.is_file():
        raise SystemExit(f"OWNER_AUTH_MISSING:{auth}")
    auth_text = auth.read_text(encoding="utf-8", errors="replace")
    if "DRAFT_PENDING_OWNER_SIGNATURE" in auth_text:
        raise SystemExit(f"OWNER_AUTH_DRAFT_NOT_SIGNED:{auth}")
    if not any(tok in auth_text for tok in (
            "OWNER_AUTHORIZED", "AMBP_AUTHORIZED_FOR_CONSTRUCTION",
            "OWNER_DECISION_RECORDED", "Owner authorization")):
        raise SystemExit(f"OWNER_AUTH_TOKEN_MISSING:{auth}")

    def tag_commit(repo_name: str, tag: str) -> dict:
        if not tag:
            return {"tag": "", "tag_commit": ""}
        repo = workspace / repo_name
        out = git(repo, "rev-parse", f"{tag}^{{commit}}")
        return {"tag": tag, "tag_commit": out}

    aes_t = tag_commit("AES", args.aes_tag)
    ckrs_t = tag_commit("AES-CKRS", args.ckrs_tag)
    pa_t = tag_commit("AES-PA-ASES", args.pa_compiler_tag)
    fde_t = tag_commit("AES-PA-ASES", args.pa_fde_tag)

    val_dir = Path(__file__).resolve().parent.parent
    oracle = val_dir / "oracle-remediation.json"
    exact = val_dir / "exact-set.txt"
    if not oracle.is_file() or not exact.is_file():
        raise SystemExit("ORACLE_OR_EXACT_SET_MISSING")

    payload = {
        "schema_version": 1,
        "kind": "AES_REMEDIATION_PREFLIGHT_LOCK",
        "created_for": "AES inner-chain remediation validation harness",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "repos": {
            "AES": {"head": heads["AES"], **aes_t},
            "AES-CKRS": {"head": heads["AES-CKRS"], **ckrs_t},
            "AES-PA-ASES": {
                "head": heads["AES-PA-ASES"],
                **pa_t,
                "extra_tags": [pa_t["tag"], fde_t["tag"]] if fde_t["tag"] else [],
            },
        },
        "commits": heads,
        "oracle": {
            "path": oracle.name,
            "sha256": sha256(oracle),
            "exact_set_path": exact.name,
            "exact_set_sha256": sha256(exact),
        },
        "owner_authorization": [
            {"path": args.authorization_rel.replace("\\", "/"), "sha256": sha256(auth)}
        ],
    }
    out = Path(args.out)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "out": str(out), "heads": heads}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
