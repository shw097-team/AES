#!/usr/bin/env python3
"""Push the AMBP v1 delivery to a dedicated research branch, then record remote readback.

Credential is read into memory and exposed to git only via a temporary askpass helper
environment variable; it is never printed, committed, or placed in argv.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = Path(__file__).resolve().parents[3]
AES = WS / "AES"
BRANCH = "research/aes-v1.0.0-ambp-r13-2026-12-23"
CRED = Path(r"C:/Projects/Agent_Workspace/API KEY/GITHUB-REPO_SHW097-4.txt")


def run(cmd, cwd=None, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode != 0:
        raise RuntimeError(f"command failed ({p.returncode}): {cmd[0]} ...\n{p.stdout[-2000:]}")
    return p.stdout.strip()


def main():
    raw = CRED.read_text(encoding="utf-8", errors="ignore").strip()
    cands = re.findall(r"(?:github_pat_[A-Za-z0-9_]+|ghp_[A-Za-z0-9]+|[A-Za-z0-9_]{30,})", raw)
    token = max(cands, key=len) if cands else raw
    # secret scan of package bytes: known token + high-risk prefixes
    findings = []
    files = [p for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    for p in files:
        try:
            txt = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if token in txt or re.search(r"(github_pat_[A-Za-z0-9_]{20,}|ghp_[A-Za-z0-9]{20,})", txt):
            findings.append(str(p.relative_to(ROOT)))
    scan = {
        "schema_version": 1, "kind": "AES_V1_SECRET_SCAN", "scanned_at": datetime.now(timezone.utc).isoformat(),
        "files_scanned": len(files), "token_in_artifact": bool(findings), "findings": findings, "ok": not findings,
    }
    (ROOT / "delivery").mkdir(parents=True, exist_ok=True)
    (ROOT / "delivery/secret-scan.json").write_text(json.dumps(scan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if findings:
        raise SystemExit("SECRET_SCAN_FAILED")
    run(["python", "-B", str(ROOT / "scripts/build_delivery.py")])
    # copy package into a clean worktree/branch based on main
    tmp = Path(tempfile.mkdtemp(prefix="aes_v1_ambp_"))
    wt = tmp / "wt"
    env = os.environ.copy(); env["AES_GIT_TOKEN"] = token; env["GIT_TERMINAL_PROMPT"] = "0"
    cred_helper = '!f() { echo username=x-access-token; echo "password=$AES_GIT_TOKEN"; }; f'
    url = "https://github.com/shw097-team/AES.git"
    try:
        # Existing delivery branch: fast-forward from remote head, then add a new fix commit.
        branches = run(["git", "-C", str(AES), "branch", "--list", BRANCH])
        if branches.strip():
            run(["git", "-C", str(AES), "-c", "credential.helper=", "-c", "credential.helper=" + cred_helper,
                 "fetch", url, f"refs/heads/{BRANCH}"], env=env)
            run(["git", "-C", str(AES), "branch", "-f", BRANCH, "FETCH_HEAD"])
            run(["git", "-C", str(AES), "worktree", "add", str(wt), BRANCH])
        else:
            run(["git", "-C", str(AES), "worktree", "add", "-b", BRANCH, str(wt), "main"])
        dest = wt / "research" / ROOT.name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(ROOT, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "remote-readback.json"))
        # ensure no token string in copied files
        for p in dest.rglob("*"):
            if p.is_file():
                try:
                    if token in p.read_text(encoding="utf-8", errors="ignore"):
                        raise RuntimeError("token would be committed: " + str(p))
                except UnicodeDecodeError:
                    pass
        run(["git", "-C", str(wt), "add", "research/" + ROOT.name])
        run(["git", "-C", str(wt), "-c", "user.name=AES Main", "-c", "user.email=aes-main@users.noreply.github.com",
             "commit", "-m", "Add AES v1.0.0 full-stack AMBP r13 micro-refactor delivery (130 REQ/208 DAG/228 AC; no scope shrink)"])
        commit = run(["git", "-C", str(wt), "rev-parse", "HEAD"])
        push_out = run(["git", "-C", str(wt), "-c", "credential.helper=", "-c", "credential.helper=" + cred_helper,
                        "push", url, f"HEAD:refs/heads/{BRANCH}"], cwd=wt, env=env)
        # remote API readback
        req = urllib.request.Request(
            "https://api.github.com/repos/shw097-team/AES/branches/" + urllib.parse.quote(BRANCH, safe=""),
            headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                     "User-Agent": "aes-ambp-v1-delivery"})
        with urllib.request.urlopen(req, timeout=30) as r:
            br = json.load(r)
        remote_sha = br["commit"]["sha"]
        tree_req = urllib.request.Request(
            "https://api.github.com/repos/shw097-team/AES/git/trees/" + br["commit"]["commit"]["tree"]["sha"] + "?recursive=1",
            headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                     "User-Agent": "aes-ambp-v1-delivery"})
        with urllib.request.urlopen(tree_req, timeout=30) as r:
            tree = json.load(r)
        prefix = "research/" + ROOT.name + "/"
        remote_files = [x for x in tree.get("tree", []) if x.get("type") == "blob" and x["path"].startswith(prefix)]
        bundle_digest = json.loads((ROOT / "deliverable/AMBP/bundle/bundle.json").read_text(encoding="utf-8"))["bundle_digest"]
        readback = {
            "schema_version": 1, "kind": "AES_V1_AMBP_REMOTE_READBACK",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "repo": "https://github.com/shw097-team/AES", "branch": BRANCH,
            "commit": commit, "remote_branch_sha": remote_sha, "branch_head_matches": remote_sha == commit,
            "remote_files_under_package": len(remote_files),
            "bundle_digest": bundle_digest,
            "tree_has_package_root": any(x["path"] == prefix.rstrip("/") for x in tree.get("tree", [])) or bool(remote_files),
            "secret_scan_ok": scan["ok"],
            "push_output_tail": push_out.splitlines()[-3:],
        }
        (ROOT / "delivery/remote-readback.json").write_text(json.dumps(readback, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # add readback file in a small follow-up commit (manifest/SHA exclude it as dynamic by design)
        shutil.copy2(ROOT / "delivery/remote-readback.json", dest / "delivery/remote-readback.json")
        run(["git", "-C", str(wt), "add", "research/" + ROOT.name + "/delivery/remote-readback.json"])
        run(["git", "-C", str(wt), "-c", "user.name=AES Main", "-c", "user.email=aes-main@users.noreply.github.com",
             "commit", "-m", "Record AMBP v1 delivery remote readback"])
        run(["git", "-C", str(wt), "-c", "credential.helper=", "-c", "credential.helper=" + cred_helper,
             "push", url, f"HEAD:refs/heads/{BRANCH}"], cwd=wt, env=env)
        final_sha = run(["git", "-C", str(wt), "rev-parse", "HEAD"])
        readback["branch_head_after_readback_commit"] = final_sha
        readback["verified_package_commit"] = commit
        (ROOT / "delivery/remote-readback.json").write_text(json.dumps(readback, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"branch": BRANCH, "package_commit": commit, "branch_head": final_sha,
                          "remote_branch_sha": remote_sha, "remote_files": len(remote_files),
                          "bundle_digest": bundle_digest}, ensure_ascii=False))
    finally:
        try:
            run(["git", "-C", str(AES), "worktree", "remove", "--force", str(wt)])
        except Exception:
            pass
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
