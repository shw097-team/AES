#!/usr/bin/env python3
"""Post-final-seal refresh of public SWNF-GENIE without mutating sealed evidence files."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import build_public_repo as BPR  # noqa: E402
import public_export_scan as SCAN  # noqa: E402
import publish_public_repo as PP  # noqa: E402
import seal_remote as SR  # noqa: E402

REPO_URL = "https://github.com/shw097-team/SWNF-GENIE"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(argv: list[str], cwd: Path, *, env: dict[str, str] | None = None, timeout: float = 300.0) -> dict[str, Any]:
    t0 = time.perf_counter()
    p = subprocess.run(argv, cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return {
        "argv": argv, "cwd": str(cwd), "exit_code": p.returncode,
        "duration_s": round(time.perf_counter() - t0, 3),
        "stdout": p.stdout, "stderr": p.stderr,
    }


def g(args: list[str]) -> list[str]:
    return [SR.GIT, "-c", "safe.directory=*"] + args


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--token-file", required=True)
    args = ap.parse_args()
    token = PP.read_token_file(args.token_file)
    legal_tmp = (C.CONSTRUCTION / "tmp").resolve()
    stage = legal_tmp / "public-repo-final"
    gitdir = legal_tmp / "public-repo-final-git"
    rb = legal_tmp / "public-readback-final"
    build = BPR.build_public_repo(stage, token_file=args.token_file, actual_github_token=token)
    if not build.get("ok"):
        print(json.dumps({"ok": False, "stage": "build", "error": build}, ensure_ascii=False, indent=2))
        return 1
    scan = SCAN.scan_tree(stage, actual_github_token=token, actual_opencode_key=os.environ.get("OPENCODE_API_KEY"))
    if not scan["ok"]:
        print(json.dumps({"ok": False, "stage": "scan", "hits": len(scan["hits"])}, ensure_ascii=False, indent=2))
        return 1
    if gitdir.exists():
        shutil.rmtree(gitdir, onexc=lambda f, p, _e: (os.chmod(p, 0o700), f(p)))
    cl = run([SR.GIT, "-c", "safe.directory=*", "-c", "core.autocrlf=false", "clone", "--depth", "1", "--branch", "main", "--single-branch", REPO_URL, str(gitdir)], C.AES_ROOT, timeout=600)
    if cl["exit_code"] != 0:
        print(json.dumps({"ok": False, "stage": "clone_existing", "stderr": cl["stderr"][-800:]}, ensure_ascii=False, indent=2))
        return 1
    for child in list(gitdir.iterdir()):
        if child.name == ".git":
            continue
        if child.is_dir():
            shutil.rmtree(child, onexc=lambda f, p, _e: (os.chmod(p, 0o700), f(p)))
        else:
            child.unlink()
    for p in stage.rglob("*"):
        if p.is_file():
            dst = gitdir / p.relative_to(stage)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
    run(g(["config", "core.autocrlf", "false"]), gitdir)
    run(g(["add", "-A"]), gitdir)
    st = run(g(["status", "--porcelain"]), gitdir)
    if st["stdout"].strip():
        cm = run(g(["-c", "user.name=codex-main", "-c", "user.email=codex-main@local.invalid",
                    "commit", "-m", "docs(public): refresh sanitized export after final seal and review attestations (TEST_ENV_ONLY)"]), gitdir)
        if cm["exit_code"] != 0:
            print(json.dumps({"ok": False, "stage": "commit", "stderr": cm["stderr"][-800:]}, ensure_ascii=False, indent=2))
            return 1
    env_push = os.environ.copy()
    env_push.update(SR.make_git_auth_env(args.token_file))
    push = run([
        SR.GIT, "-c", "safe.directory=*", "-c", "credential.helper=",
        "-c", "credential.helper=" + SR.CREDENTIAL_HELPER_INLINE,
        "push", "origin", "HEAD:refs/heads/main",
    ], gitdir, env=env_push, timeout=600)
    if push["exit_code"] != 0:
        print(json.dumps({"ok": False, "stage": "push", "stderr": push["stderr"][-800:]}, ensure_ascii=False, indent=2))
        return 1
    head = run(g(["rev-parse", "HEAD"]), gitdir)["stdout"].strip()
    tree = run(g(["rev-parse", "HEAD^{tree}"]), gitdir)["stdout"].strip()
    if rb.exists():
        shutil.rmtree(rb, onexc=lambda f, p, _e: (os.chmod(p, 0o700), f(p)))
    rc = run([SR.GIT, "-c", "safe.directory=*", "-c", "core.autocrlf=false", "clone", "--depth", "1", "--branch", "main", "--single-branch", REPO_URL, str(rb)], C.AES_ROOT, timeout=600)
    if rc["exit_code"] != 0:
        return 1
    rb_head = run(g(["rev-parse", "HEAD"]), rb)["stdout"].strip()
    rb_tree = run(g(["rev-parse", "HEAD^{tree}"]), rb)["stdout"].strip()
    mcheck = PP.verify_manifest(rb)
    rb_scan = SCAN.scan_tree(rb, actual_github_token=token, actual_opencode_key=os.environ.get("OPENCODE_API_KEY"))
    test_specs = [
        ("l1l2_tests", "fleet/l1l2-lite/tests/test_l1l2.py", 14),
        ("checker_common", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_checker_common.py", 9),
        ("residual_append", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_residual_append_package.py", 10),
        ("t00_readback", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_t00_readback_consistency.py", 3),
        ("public_scanner", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_public_export_scanner.py", 4),
        ("seal_manifest_binding", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_seal_manifest_binding.py", 2),
        ("review_subject_zero_byte", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_review_subject_zero_byte.py", 2),
    ]
    runs: list[dict[str, Any]] = []
    env_test = os.environ.copy()
    env_test["PYTHONDONTWRITEBYTECODE"] = "1"
    for name, rel, expected in test_specs:
        tr = run([sys.executable, "-B", "-m", "unittest", "-v", rel], rb, env=env_test, timeout=180)
        comb = tr["stdout"] + "\n" + tr["stderr"]
        import re
        mm = re.search(r"Ran\s+(\d+)\s+tests?", comb)
        ran = int(mm.group(1)) if mm else None
        runs.append({"name": name, "test": rel, "exit_code": tr["exit_code"], "tests_ran": ran, "expected_tests": expected, "ok": tr["exit_code"] == 0 and ran == expected and "OK" in comb})
    ok = bool(rb_head == head and rb_tree == tree and mcheck["ok"] and rb_scan["ok"] and all(t["ok"] for t in runs))
    doc = {
        "schema": "SWNF_PUBLIC_REPO_FINAL_READBACK_V1",
        "created_at_utc": utc_now(),
        "repo_url": REPO_URL,
        "public_commit": head,
        "public_tree": tree,
        "readback_head": rb_head,
        "readback_tree": rb_tree,
        "commit_match": rb_head == head,
        "tree_match": rb_tree == tree,
        "manifest_check": mcheck,
        "secret_scan": {"ok": rb_scan["ok"], "files_scanned": rb_scan["files_scanned"], "hits": len(rb_scan["hits"]), "exclusion_hits": len(rb_scan["exclusion_hits"])},
        "tests": runs,
        "ok": ok,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "owner_acceptance": "ACCEPTED_BY_OWNER_2026-12-29",
        "owner_acceptance_date": "2026-12-29",
        "owner_acceptance_record": "control/OWNER-ACCEPTANCE-2026-12-29.json",
        "note": "Derived public repo refreshed after final seal; this readback receipt is post-push and stored under seal/ (outside the public manifest).",
    }
    out = C.CONSTRUCTION / "seal" / "PUBLIC-REPO-FINAL-READBACK.json"
    C.write_json(out, doc)
    print(json.dumps({"ok": ok, "public_commit": head, "checks": mcheck["ok"], "scan": rb_scan["ok"], "tests_ok": all(t["ok"] for t in runs), "receipt": str(out)}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
