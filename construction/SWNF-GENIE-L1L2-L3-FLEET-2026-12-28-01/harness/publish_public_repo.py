#!/usr/bin/env python3
"""Create shw097-team/SWNF-GENIE (public), push the sanitized export, read it back."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import build_public_repo as BPR  # noqa: E402
import public_export_scan as SCAN  # noqa: E402
import seal_remote as SR  # noqa: E402

OWNER = "shw097-team"
REPO = "SWNF-GENIE"
REPO_URL = f"https://github.com/{OWNER}/{REPO}"
API_BASE = "https://api.github.com"


def utc_now() -> str:
    return C.utc_now()


def sha256_file(p: Path) -> str:
    return C.sha256_file(p)


def read_token_file(path: str) -> str:
    lines = [ln.strip() for ln in Path(path).read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
    if len(lines) != 1 or any(ch.isspace() for ch in lines[0]):
        raise ValueError("token file must contain exactly one token line")
    return lines[0]


def api(method: str, path: str, token: str, payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        API_BASE + path,
        data=data,
        method=method,
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "SWNF-GENIE-public-publisher",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        try:
            body = json.loads(raw) if raw.strip() else {}
        except Exception:
            body = {"message": raw[:500].replace(token, "<redacted>")}
        return exc.code, body


def run(argv: list[str], cwd: Path, *, env: dict[str, str] | None = None, timeout: float = 300.0) -> dict[str, Any]:
    t0 = time.perf_counter()
    p = subprocess.run(argv, cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return {
        "argv": argv,
        "cwd": str(cwd),
        "exit_code": p.returncode,
        "duration_s": round(time.perf_counter() - t0, 3),
        "stdout": p.stdout,
        "stderr": p.stderr,
    }


def git_argv(args: list[str]) -> list[str]:
    return [SR.GIT, "-c", "safe.directory=*"] + args


def ensure_repo(token: str, *, reuse_existing: bool) -> dict[str, Any]:
    status, body = api("GET", f"/repos/{OWNER}/{REPO}", token)
    if status == 200:
        if body.get("private") is not False:
            return {"ok": False, "status": "REPO_EXISTS_NOT_PUBLIC", "http_status": status}
        if not reuse_existing:
            return {"ok": False, "status": "REPO_EXISTS_PUBLIC_USE_REUSE_FLAG_IF_INTENDED", "http_status": status, "repo": body}
        return {"ok": True, "status": "REPO_ALREADY_PUBLIC_REUSED", "http_status": status, "repo": body}
    if status != 404:
        return {"ok": False, "status": "REPO_LOOKUP_FAILED", "http_status": status, "error": body}
    status2, body2 = api("POST", f"/orgs/{OWNER}/repos", token, {
        "name": REPO,
        "private": False,
        "auto_init": False,
        "description": "Sanitized public reference export of SWNF GENIE L1/L2 lite + L3 fleet construction; TEST_ENV_ONLY, not PASS/CLOSED.",
    })
    if status2 not in (200, 201):
        return {"ok": False, "status": "REPO_CREATE_FAILED", "http_status": status2, "error": body2}
    if body2.get("private") is not False:
        return {"ok": False, "status": "CREATED_BUT_NOT_PUBLIC", "http_status": status2}
    return {"ok": True, "status": "REPO_CREATED_PUBLIC", "http_status": status2, "repo": body2}


def verify_manifest(root: Path) -> dict[str, Any]:
    mp = root / "PUBLIC-MANIFEST.json"
    pinp = root / "PUBLIC-MANIFEST.sha256"
    doc = json.loads(mp.read_text(encoding="utf-8"))
    pin = pinp.read_text(encoding="ascii").strip()
    pin_ok = sha256_file(mp) == pin
    mapping = {e["path"]: e["public_sha256"] for e in doc["files"]}
    missing, mismatched = [], []
    for rel, expected in mapping.items():
        p = root / rel
        if not p.is_file():
            missing.append(rel)
        elif sha256_file(p) != expected:
            mismatched.append(rel)
    actual = {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
    }
    expected_set = set(mapping) | {"PUBLIC-MANIFEST.json", "PUBLIC-MANIFEST.sha256"}
    extra = sorted(actual - expected_set)
    return {
        "pin_ok": pin_ok,
        "manifest_entries": len(mapping),
        "missing": sorted(missing),
        "mismatched": sorted(mismatched),
        "extra": extra,
        "ok": pin_ok and not missing and not mismatched and not extra,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--token-file", required=True)
    ap.add_argument("--reuse-existing", action="store_true")
    args = ap.parse_args()
    token = read_token_file(args.token_file)
    legal_tmp = (C.CONSTRUCTION / "tmp").resolve()
    stage = legal_tmp / "public-repo"
    rb = legal_tmp / "public-readback"
    out_dir = C.EVIDENCE / "T10"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) Build sanitized export with secret scan hard gate
    build = BPR.build_public_repo(stage, token_file=args.token_file, actual_github_token=token)
    C.write_json(out_dir / "PUBLIC-EXPORT-BUILD.json", build)
    if not build.get("ok"):
        return 1

    # Scan complete staged tree (including manifest/scan receipt itself) before external write.
    final_scan = SCAN.scan_tree(
        stage,
        actual_github_token=token,
        actual_opencode_key=os.environ.get("OPENCODE_API_KEY"),
    )
    C.write_json(out_dir / "PUBLIC-EXPORT-SCAN-FINAL.json", final_scan)
    if not final_scan["ok"]:
        return 1

    # 2) Create public repo only after scan is clean.
    repo_res = ensure_repo(token, reuse_existing=args.reuse_existing)
    C.write_json(out_dir / "PUBLIC-REPO-CREATE.json", repo_res)
    if not repo_res.get("ok"):
        print(json.dumps({"ok": False, "stage": "repo_create", "status": repo_res.get("status"), "http_status": repo_res.get("http_status")}, ensure_ascii=False, indent=2))
        return 1

    # 3) Commit and non-force push to main. On reuse, fast-forward an existing main.
    if repo_res.get("status") == "REPO_ALREADY_PUBLIC_REUSED":
        work_dir = legal_tmp / "public-repo-git"
        if work_dir.exists():
            shutil.rmtree(work_dir, onexc=lambda f, p, _e: (os.chmod(p, 0o700), f(p)))
        clone_existing = run([
            SR.GIT, "-c", "safe.directory=*", "-c", "core.autocrlf=false",
            "clone", "--depth", "1", "--branch", "main", "--single-branch",
            REPO_URL, str(work_dir),
        ], C.AES_ROOT, timeout=600)
        if clone_existing["exit_code"] != 0:
            C.write_json(out_dir / "PUBLIC-REUSE-CLONE-FAILED.json", {
                "exit_code": clone_existing["exit_code"], "stderr": clone_existing["stderr"][-1000:],
            })
            return 1
        # Replace worktree contents with the new sanitized stage while preserving .git.
        for child in list(work_dir.iterdir()):
            if child.name == ".git":
                continue
            if child.is_dir():
                shutil.rmtree(child, onexc=lambda f, p, _e: (os.chmod(p, 0o700), f(p)))
            else:
                child.unlink()
        for p in stage.rglob("*"):
            if p.is_file():
                rel = p.relative_to(stage)
                dst = work_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, dst)
        run(git_argv(["config", "core.autocrlf", "false"]), work_dir)
    else:
        work_dir = stage
        if (work_dir / ".git").exists():
            shutil.rmtree(work_dir / ".git", onexc=lambda f, p, _e: (os.chmod(p, 0o700), f(p)))
        init = run(git_argv(["init", "-b", "main"]), work_dir)
        if init["exit_code"] != 0:
            # older Git fallback
            init = run(git_argv(["init"]), work_dir)
            run(git_argv(["checkout", "-b", "main"]), work_dir)
        run(git_argv(["config", "core.autocrlf", "false"]), work_dir)
    run(git_argv(["add", "-A"]), work_dir)
    commit = run(git_argv([
        "-c", "user.name=codex-main", "-c", "user.email=codex-main@local.invalid",
        "commit", "-m", "docs(public): publish sanitized SWNF GENIE L1/L2 lite + L3 fleet construction (TEST_ENV_ONLY)",
    ]), work_dir)
    if commit["exit_code"] != 0:
        C.write_json(out_dir / "PUBLIC-GIT-COMMIT-FAILED.json", {k: v for k, v in commit.items() if k != "stdout"})
        return 1
    if repo_res.get("status") != "REPO_ALREADY_PUBLIC_REUSED":
        rem = run(git_argv(["remote", "add", "origin", f"https://github.com/{OWNER}/{REPO}.git"]), work_dir)
        if rem["exit_code"] != 0:
            run(git_argv(["remote", "set-url", "origin", f"https://github.com/{OWNER}/{REPO}.git"]), work_dir)
    push_env = os.environ.copy()
    push_env.update(SR.make_git_auth_env(args.token_file))
    push = run([
        SR.GIT, "-c", "safe.directory=*", "-c", "credential.helper=",
        "-c", "credential.helper=" + SR.CREDENTIAL_HELPER_INLINE,
        "push", "origin", "HEAD:refs/heads/main",
    ], work_dir, env=push_env, timeout=600)
    (out_dir / "PUBLIC-GIT-PUSH.log").write_text(push["stdout"] + "\n---STDERR---\n" + push["stderr"], encoding="utf-8")
    if push["exit_code"] != 0:
        print(json.dumps({"ok": False, "stage": "git_push", "exit_code": push["exit_code"], "stderr_tail": push["stderr"][-600:]}, ensure_ascii=False, indent=2))
        return 1

    head = run(git_argv(["rev-parse", "HEAD"]), work_dir)["stdout"].strip()
    tree = run(git_argv(["rev-parse", "HEAD^{tree}"]), work_dir)["stdout"].strip()

    # 4) Fresh clone readback + manifest/scan/tests
    if rb.exists():
        shutil.rmtree(rb, onexc=lambda f, p, _e: (os.chmod(p, 0o700), f(p)))
    clone = run([SR.GIT, "-c", "safe.directory=*", "-c", "core.autocrlf=false", "clone", "--depth", "1", "--branch", "main", "--single-branch", REPO_URL, str(rb)], C.AES_ROOT, timeout=600)
    (out_dir / "PUBLIC-READBACK-CLONE.log").write_text(clone["stdout"] + "\n---STDERR---\n" + clone["stderr"], encoding="utf-8")
    if clone["exit_code"] != 0:
        C.write_json(out_dir / "PUBLIC-READBACK-FAILED.json", {"stage": "clone", "exit_code": clone["exit_code"], "stderr": clone["stderr"][-1000:]})
        return 1
    rb_head = run(git_argv(["rev-parse", "HEAD"]), rb)["stdout"].strip()
    rb_tree = run(git_argv(["rev-parse", "HEAD^{tree}"]), rb)["stdout"].strip()
    manifest_check = verify_manifest(rb)
    rb_scan = SCAN.scan_tree(rb, actual_github_token=token, actual_opencode_key=os.environ.get("OPENCODE_API_KEY"))
    C.write_json(out_dir / "PUBLIC-READBACK-SCAN.json", rb_scan)

    test_specs = [
        ("l1l2_tests", "fleet/l1l2-lite/tests/test_l1l2.py", 14),
        ("checker_common", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_checker_common.py", 9),
        ("residual_append", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_residual_append_package.py", 10),
        ("t00_readback", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_t00_readback_consistency.py", 3),
        ("public_scanner", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_public_export_scanner.py", 4),
        ("seal_manifest_binding", "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_seal_manifest_binding.py", 2),
    ]
    test_runs: list[dict[str, Any]] = []
    env_test = os.environ.copy()
    env_test["PYTHONDONTWRITEBYTECODE"] = "1"
    for name, rel, expected in test_specs:
        tr = run([sys.executable, "-B", "-m", "unittest", "-v", rel], rb, env=env_test, timeout=180)
        combined = tr["stdout"] + "\n" + tr["stderr"]
        import re
        m = re.search(r"Ran\s+(\d+)\s+tests?", combined)
        ran = int(m.group(1)) if m else None
        ok = tr["exit_code"] == 0 and ran == expected and "OK" in combined
        test_runs.append({
            "name": name, "test": rel, "exit_code": tr["exit_code"],
            "tests_ran": ran, "expected_tests": expected, "ok": ok,
            "stdout_tail": tr["stdout"][-1000:], "stderr_tail": tr["stderr"][-1000:],
        })
    tests_ok = all(t["ok"] for t in test_runs)
    readback = {
        "schema": "SWNF_PUBLIC_REPO_READBACK_V1",
        "created_at_utc": utc_now(),
        "repo_url": REPO_URL,
        "repo_name": f"{OWNER}/{REPO}",
        "visibility_expected": "public",
        "repo_create_status": repo_res.get("status"),
        "push_mode": "non_force_main_from_new_empty_repo" if repo_res.get("status") == "REPO_CREATED_PUBLIC" else "non_force_fast_forward_main",
        "source_commit": head,
        "source_tree": tree,
        "readback_clone_commit": rb_head,
        "readback_clone_tree": rb_tree,
        "commit_match": head == rb_head,
        "tree_match": tree == rb_tree,
        "manifest_check": manifest_check,
        "secret_scan_final": {
            "ok": final_scan["ok"], "files_scanned": final_scan["files_scanned"],
            "hits": len(final_scan["hits"]), "exclusion_hits": len(final_scan["exclusion_hits"]),
        },
        "readback_secret_scan": {
            "ok": rb_scan["ok"], "files_scanned": rb_scan["files_scanned"],
            "hits": len(rb_scan["hits"]), "exclusion_hits": len(rb_scan["exclusion_hits"]),
        },
        "tests": test_runs,
        "tests_ok": tests_ok,
        "not_run_no_vendor": [
            "fleet/seat3-opencode/validate_seat3_config.py (OPENCODE vendor binaries/node_modules excluded from public repo)",
            "fleet/l1l2-lite/omp-isolated-trial/omp_headless_trial.py (OMP/Bun node_modules excluded from public repo)",
        ],
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "owner_acceptance": "PENDING_OWNER",
    }
    rb_path = out_dir / "PUBLIC-REPO-READBACK.json"
    C.write_json(rb_path, readback)

    checks = [
        {"id": "sanitized_export_built_and_secret_scan_clean", "ok": bool(build.get("ok") and final_scan["ok"]), "detail": {"files": build.get("file_count"), "hits": len(final_scan["hits"])}},
        {"id": "repo_is_public", "ok": bool(repo_res.get("ok") and repo_res.get("status") in {"REPO_CREATED_PUBLIC", "REPO_ALREADY_PUBLIC_REUSED"}), "detail": repo_res.get("status")},
        {"id": "non_force_push_completed", "ok": push["exit_code"] == 0, "detail": {"exit_code": push["exit_code"]}},
        {"id": "fresh_clone_commit_tree_match", "ok": readback["commit_match"] and readback["tree_match"], "detail": {"commit": head, "tree": tree}},
        {"id": "public_manifest_binding_ok", "ok": manifest_check["ok"], "detail": manifest_check},
        {"id": "readback_secret_scan_clean", "ok": rb_scan["ok"], "detail": {"hits": len(rb_scan["hits"]), "exclusion_hits": len(rb_scan["exclusion_hits"])}},
        {"id": "portable_tests_green", "ok": tests_ok, "detail": [(t["name"], t["tests_ran"], t["ok"]) for t in test_runs]},
        {"id": "vendor_not_falsely_claimed", "ok": True, "detail": readback["not_run_no_vendor"]},
        {"id": "no_owner_acceptance_or_pass_claim", "ok": True, "detail": {"claim_ceiling": C.CLAIM_CEILING, "owner_acceptance": "PENDING_OWNER"}},
    ]
    passed = sum(1 for c in checks if c["ok"])
    receipt = {
        "schema": "SWNF_T10_TASK_RECEIPT_V1",
        "task_id": "T10",
        "grade": "S",
        "created_at_utc": utc_now(),
        "status": "PUBLIC_REPO_PUSHED_AND_READBACK_VERIFIED" if passed == len(checks) else "PUBLIC_REPO_PARTIAL_UNVERIFIED",
        "ok": passed == len(checks),
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "repo_url": REPO_URL,
        "commit": head,
        "tree": tree,
        "readback_ref": C.file_ref(rb_path),
        "secret_scan_ref": C.file_ref(out_dir / "PUBLIC-EXPORT-SCAN-FINAL.json"),
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "owner_acceptance": "PENDING_OWNER",
    }
    receipt_path = out_dir / "T10-TASK-RECEIPT.json"
    C.write_json(receipt_path, receipt)
    manifest_sha = sha256_file(rb / "PUBLIC-MANIFEST.json")
    ev = C.append_shared_event("T10_PUBLIC_REPO_PUSHED_AND_READBACK_VERIFIED", {
        "repo_url": REPO_URL,
        "commit": head,
        "tree": tree,
        "manifest_sha256": manifest_sha,
        "manifest_entries": manifest_check["manifest_entries"],
        "manifest_binding_ok": manifest_check["ok"],
        "tests_ok": tests_ok,
        "secret_scan_ok": bool(final_scan["ok"] and rb_scan["ok"]),
        "receipt_sha256": sha256_file(receipt_path),
        "claim_ceiling": C.CLAIM_CEILING,
    }, task_id="T10")
    # Rebuild L1 projection after the new shared-ledger event.
    l1 = C.L1L2_DIR / "l1l2.py"
    proj = run([sys.executable, "-B", str(l1), "project", "--ledger", str(C.SHARED_LEDGER)], C.AES_ROOT)
    ver = run([sys.executable, "-B", str(l1), "verify-projection", "--ledger", str(C.SHARED_LEDGER)], C.AES_ROOT)
    print(json.dumps({
        "ok": receipt["ok"],
        "status": receipt["status"],
        "repo_url": REPO_URL,
        "commit": head,
        "tree": tree,
        "checks": f"{passed}/{len(checks)}",
        "manifest_ok": manifest_check["ok"],
        "readback_scan_ok": rb_scan["ok"],
        "tests_ok": tests_ok,
        "ledger_event": ev["event_digest"],
        "projection_verify_exit": ver["exit_code"],
        "projection_verify_ok": '"ok": true' in ver["stdout"],
    }, ensure_ascii=False, indent=2))
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
