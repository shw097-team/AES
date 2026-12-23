#!/usr/bin/env python3
"""Push the r14 AMBP delivery to a dedicated research branch, then record a reproducible readback.

Credential is read into memory only and passed to git via a temporary askpass helper env var;
never printed, committed, or placed in argv.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = Path(__file__).resolve().parents[3]
AES = WS / "AES"
BRANCH = "research/aes-v1.0.0-ambp-r14-2026-12-23"
CRED = Path(r"C:/Projects/Agent_Workspace/API KEY/GITHUB-REPO_SHW097-4.txt")
REPO = "shw097-team/AES"
SCANNER_VERSION = "aes-r14-secret-scan-1"
PATTERNS = [
    ("github_pat", r"github_pat_[A-Za-z0-9_]{20,}"),
    ("ghp", r"ghp_[A-Za-z0-9]{20,}"),
    ("gh_oauth", r"gh[os]_[A-Za-z0-9]{20,}"),
    ("aws_akid", r"AKIA[0-9A-Z]{16}"),
    ("private_key", r"-----BEGIN [A-Z ]{0,20}PRIVATE KEY-----"),
]


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(p: Path) -> str:
    return sha_bytes(p.read_bytes())


def run(cmd, cwd=None, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode != 0:
        raise RuntimeError(f"command failed ({p.returncode}): {cmd[0]} ...\n{p.stdout[-2000:]}")
    return p.stdout.strip()


def api_get(url: str, token: str, accept: str = "application/vnd.github+json"):
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + token, "Accept": accept, "User-Agent": "aes-ambp-r14-delivery"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def raw_get(path: str, sha: str, token: str) -> bytes:
    url = f"https://raw.githubusercontent.com/{REPO}/{sha}/{urllib.parse.quote(path, safe='/')}"
    return api_get(url, token, accept="*/*")


def secret_scan(token: str) -> dict:
    findings = []
    files = [p for p in sorted(ROOT.rglob("*")) if p.is_file() and "__pycache__" not in p.parts
             and "readback-verification.json" not in p.name]
    digest_inputs = hashlib.sha256()
    scanned = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        try:
            b = p.read_bytes()
        except Exception:
            continue
        txt = b.decode("utf-8", errors="ignore")
        digest_inputs.update(rel.encode("utf-8")); digest_inputs.update(b"\0"); digest_inputs.update(b)
        scanned.append(rel)
        if token and token in txt:
            findings.append(rel + ":token")
        for name, pat in PATTERNS:
            if re.search(pat, txt):
                findings.append(rel + ":" + name)
    return {
        "schema_version": 1, "kind": "AES_V1_SECRET_SCAN_R14", "scanned_at": datetime.now(timezone.utc).isoformat(),
        "scanner_version": SCANNER_VERSION, "patterns": [n for n, _ in PATTERNS],
        "files_scanned": len(scanned), "files": scanned,
        "receipt_sha256_inputs": digest_inputs.hexdigest(),
        "token_in_artifact": bool(token and any(f.endswith(":token") for f in findings)),
        "findings": sorted(set(findings)), "ok": not findings,
    }


def main():
    prepare_only = "--prepare-only" in sys.argv[1:]
    raw = CRED.read_text(encoding="utf-8", errors="ignore").strip()
    cands = re.findall(r"(?:github_pat_[A-Za-z0-9_]+|ghp_[A-Za-z0-9]+|[A-Za-z0-9_]{30,})", raw)
    token = max(cands, key=len) if cands else raw
    DELIVERY = ROOT / "delivery"; DELIVERY.mkdir(parents=True, exist_ok=True)
    scan = secret_scan(token)
    (DELIVERY / "secret-scan.json").write_text(json.dumps(scan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not scan["ok"]:
        raise SystemExit("SECRET_SCAN_FAILED")
    run(["python", "-B", str(ROOT / "scripts/build_delivery.py")])
    if prepare_only:
        print(json.dumps({"prepare_only": True, "secret_scan_ok": scan["ok"],
                          "files_scanned": scan["files_scanned"], "manifest": str(DELIVERY / "delivery-manifest.json")},
                         ensure_ascii=False))
        return
    tmp = Path(tempfile.mkdtemp(prefix="r14d_", dir=str(WS)))
    wt = tmp / "wt"
    env = os.environ.copy(); env["AES_GIT_TOKEN"] = token; env["GIT_TERMINAL_PROMPT"] = "0"
    cred_helper = '!f() { echo username=x-access-token; echo "password=$AES_GIT_TOKEN"; }; f'
    url = f"https://github.com/{REPO}.git"
    try:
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
        shutil.copytree(ROOT, dest, ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc", "remote-readback.json", "readback-verification.json"))
        for p in dest.rglob("*"):
            if p.is_file():
                try:
                    if token in p.read_text(encoding="utf-8", errors="ignore"):
                        raise RuntimeError("token would be committed: " + str(p))
                except UnicodeDecodeError:
                    pass
        run(["git", "-C", str(wt), "add", "research/" + ROOT.name])
        run(["git", "-C", str(wt), "-c", "user.name=AES Main", "-c", "user.email=aes-main@users.noreply.github.com",
             "commit", "-m", "Add AES v1.0.0 full-stack AMBP r14 review/repair delivery (130 REQ/208 DAG/228 AC; no scope shrink; checker hardening)"])
        commit = run(["git", "-C", str(wt), "rev-parse", "HEAD"])
        push_out = run(["git", "-C", str(wt), "-c", "credential.helper=", "-c", "credential.helper=" + cred_helper,
                        "push", url, f"HEAD:refs/heads/{BRANCH}"], cwd=wt, env=env)
        br = json.loads(api_get(f"https://api.github.com/repos/{REPO}/branches/{urllib.parse.quote(BRANCH, safe='')}", token))
        remote_sha = br["commit"]["sha"]
        tree = json.loads(api_get(f"https://api.github.com/repos/{REPO}/git/trees/{br['commit']['commit']['tree']['sha']}?recursive=1", token))
        prefix = "research/" + ROOT.name + "/"
        remote_files = [x for x in tree.get("tree", []) if x.get("type") == "blob" and x["path"].startswith(prefix)]
        bundle_digest = json.loads((ROOT / "deliverable/AMBP/bundle/bundle.json").read_text(encoding="utf-8"))["bundle_digest"]
        readback = {
            "schema_version": 1, "kind": "AES_V1_AMBP_REMOTE_READBACK_R14",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "repo": f"https://github.com/{REPO}", "branch": BRANCH,
            "package_root": prefix.rstrip("/"),
            "commit": commit, "remote_branch_sha": remote_sha, "branch_head_matches": remote_sha == commit,
            "remote_commit_matches_local_package": remote_sha == commit,
            "remote_files_under_package": len(remote_files),
            "bundle_digest": bundle_digest,
            "tree_has_package_root": any(x["path"] == prefix.rstrip("/") for x in tree.get("tree", [])) or bool(remote_files),
            "secret_scan_ok": scan["ok"], "scanner_version": SCANNER_VERSION,
            "push_output_tail": push_out.splitlines()[-3:],
        }
        if remote_sha != commit:
            raise RuntimeError("remote branch head != pushed commit after package push")
        (DELIVERY / "remote-readback.json").write_text(json.dumps(readback, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        shutil.copy2(DELIVERY / "remote-readback.json", dest / "delivery/remote-readback.json")
        run(["git", "-C", str(wt), "add", "research/" + ROOT.name + "/delivery/remote-readback.json"])
        run(["git", "-C", str(wt), "-c", "user.name=AES Main", "-c", "user.email=aes-main@users.noreply.github.com",
             "commit", "-m", "Record AMBP r14 delivery remote readback"])
        run(["git", "-C", str(wt), "-c", "credential.helper=", "-c", "credential.helper=" + cred_helper,
             "push", url, f"HEAD:refs/heads/{BRANCH}"], cwd=wt, env=env)
        final_sha = run(["git", "-C", str(wt), "rev-parse", "HEAD"])
        br2 = json.loads(api_get(f"https://api.github.com/repos/{REPO}/branches/{urllib.parse.quote(BRANCH, safe='')}", token))
        remote_final = br2["commit"]["sha"]
        # Verify remote readback file bytes and key files via raw GitHub; local readback file is never changed after push.
        key_paths = ["deliverable/AMBP/bundle/bundle.json", "deliverable/AMBP/sources.json",
                     "deliverable/AMBP/TOOLCHAIN-REGISTRY.json", "deliverable/AMBP/README.md",
                     "checks/independent-review.json", "checks/summary.json", "delivery/delivery-manifest.json"]
        remote_verify = {}
        for kp in key_paths:
            full = prefix + kp
            try:
                rb_bytes = raw_get(full, remote_final, token)
                remote_verify[kp] = {"exists": True, "sha256": sha_bytes(rb_bytes),
                                     "matches_local": sha_bytes(rb_bytes) == sha_file(ROOT / kp),
                                     "bytes": len(rb_bytes)}
            except Exception as e:
                remote_verify[kp] = {"exists": False, "error": repr(e)[:120]}
        rb_local = (DELIVERY / "remote-readback.json").read_bytes()
        rb_remote = raw_get(prefix + "delivery/remote-readback.json", remote_final, token)
        verification = {
            "schema_version": 1, "kind": "AES_V1_AMBP_REMOTE_VERIFICATION_R14",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "repo": f"https://github.com/{REPO}", "branch": BRANCH,
            "package_commit": commit, "readback_commit": final_sha,
            "remote_branch_head": remote_final, "branch_head_matches_readback_commit": remote_final == final_sha,
            "remote_files_under_package": len(remote_files),
            "readback_file": {"sha256_local": sha_bytes(rb_local), "sha256_remote": sha_bytes(rb_remote),
                              "matches_local": rb_local == rb_remote, "bytes": len(rb_local)},
            "files": remote_verify,
            "all_key_files_match_local": all(v.get("matches_local") for v in remote_verify.values()),
            "status": "PASS" if (remote_final == final_sha and rb_local == rb_remote
                                 and all(v.get("matches_local") for v in remote_verify.values())) else "FAIL_CLOSED",
        }
        (DELIVERY / "readback-verification.json").write_text(json.dumps(verification, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"branch": BRANCH, "package_commit": commit, "branch_head": final_sha,
                          "remote_files": len(remote_files), "bundle_digest": bundle_digest,
                          "verification": verification["status"]}, ensure_ascii=False))
    finally:
        try:
            run(["git", "-C", str(AES), "worktree", "remove", "--force", str(wt)])
        except Exception:
            pass
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
