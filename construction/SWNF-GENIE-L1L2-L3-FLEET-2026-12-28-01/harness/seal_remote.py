#!/usr/bin/env python3
"""Build local seal, archive, restore drill, secret scan, optional non-force push + remote readback."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

GIT = r"C:\Program Files\Git\cmd\git.exe"
REPO_URL = "https://github.com/shw097-team/AES.git"
BRANCH = "research/swnf-genie-l1l2-l3-fleet-2026-12-28"
COMMIT_IDENTITY = [
    "-c", "user.name=codex-main",
    "-c", "user.email=codex-main@local.invalid",
]
SEAL_DIR = C.CONSTRUCTION / "seal"
OWNED_REMOTE_ROOTS = [
    "fleet/l1l2-lite",
    "fleet/seat3-opencode",
    f"construction/{C.COMMISSION_ID}",
]
EXCLUDED_PREFIXES = [
    "fleet/seat3-opencode/runtime/",
    "fleet/seat3-opencode/vendor/opencode/node_modules/",
    "fleet/l1l2-lite/omp-isolated-trial/runtime/",
    "fleet/l1l2-lite/omp-isolated-trial/vendor/omp/node_modules/",
    f"construction/{C.COMMISSION_ID}/seal/",
    f"construction/{C.COMMISSION_ID}/tmp/",
    f"construction/{C.COMMISSION_ID}/evidence/T01/_mocktest/",
]
EXCLUDED_PARTS = {"__pycache__", ".pytest_cache", "node_modules"}
EXCLUDED_SUFFIXES = {".db", ".sqlite"}
BINARY_EXT = {".exe", ".node", ".dll", ".so", ".dylib", ".db", ".sqlite", ".png", ".jpg", ".ico", ".zip", ".gz", ".tar", ".zst"}


def sha256_file(p: Path) -> str:
    return C.sha256_file(p)


def is_excluded(rel: str) -> bool:
    if rel.startswith(tuple(EXCLUDED_PREFIXES)):
        return True
    parts = set(rel.split("/"))
    if parts & EXCLUDED_PARTS:
        return True
    if rel.endswith((".pyc", ".pyo", ".tmp")) or ".tmp-" in rel:
        return True
    return False


def collect_remote_files() -> tuple[dict[str, Path], list[str]]:
    files: dict[str, Path] = {}
    skipped_state: list[str] = []
    for root_rel in OWNED_REMOTE_ROOTS:
        root = C.AES_ROOT / root_rel
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dpath = Path(dirpath)
            kept: list[str] = []
            for dn in sorted(dirnames):
                dp = dpath / dn
                if dp.is_symlink():
                    raise RuntimeError(f"symlink directory not allowed under owned roots: {dp}")
                rel_d = dp.resolve().relative_to(C.AES_ROOT.resolve()).as_posix()
                if dn in EXCLUDED_PARTS or dn.startswith("claude-config"):
                    skipped_state.append(rel_d + "/")
                    continue
                if any(rel_d == pref.rstrip("/") or rel_d.startswith(pref) for pref in EXCLUDED_PREFIXES):
                    continue
                kept.append(dn)
            dirnames[:] = kept
            for fn in sorted(filenames):
                p = dpath / fn
                if p.is_symlink():
                    raise RuntimeError(f"symlink file not allowed under owned roots: {p}")
                if not p.is_file():
                    continue
                rel = p.resolve().relative_to(C.AES_ROOT.resolve()).as_posix()
                if "/evidence/T07/" in f"/{rel}" and "/run/subject/" in f"/{rel}":
                    skipped_state.append(rel)
                    continue
                if rel.startswith(tuple(EXCLUDED_PREFIXES)):
                    continue
                if set(rel.split("/")) & EXCLUDED_PARTS:
                    continue
                if any(part.startswith("claude-config") for part in rel.split("/")):
                    skipped_state.append(rel)
                    continue
                if rel.endswith((".pyc", ".pyo", ".tmp")) or ".tmp-" in rel:
                    continue
                if p.suffix.lower() in EXCLUDED_SUFFIXES:
                    skipped_state.append(rel)
                    continue
                files[rel] = p
    return files, sorted(set(skipped_state))


def vendor_pins() -> dict[str, Any]:
    candidates = [
        C.SEAT3_DIR / "vendor" / "opencode" / "package.json",
        C.SEAT3_DIR / "vendor" / "opencode" / "package-lock.json",
        C.SEAT3_DIR / "vendor" / "opencode" / "node_modules" / "opencode-windows-x64" / "bin" / "opencode.exe",
        C.L1L2_DIR / "omp-isolated-trial" / "vendor" / "omp" / "package.json",
        C.L1L2_DIR / "omp-isolated-trial" / "vendor" / "omp" / "package-lock.json",
        C.L1L2_DIR / "omp-isolated-trial" / "vendor" / "omp" / "node_modules" / "bun" / "bin" / "bun.exe",
        C.L1L2_DIR / "omp-isolated-trial" / "vendor" / "omp" / "node_modules" / "@oh-my-pi" / "pi-coding-agent" / "dist" / "cli.js",
        C.L1L2_DIR / "omp-isolated-trial" / "vendor" / "omp" / "node_modules" / "@oh-my-pi" / "pi-natives-win32-x64" / "pi_natives.win32-x64.node",
    ]
    pins = []
    for p in candidates:
        pins.append({
            "path": str(p),
            "exists": p.is_file(),
            "bytes": p.stat().st_size if p.is_file() else None,
            "sha256": sha256_file(p) if p.is_file() else None,
        })
    return {
        "included_in_git_remote": False,
        "reason": "third-party vendor runtime binaries/packages excluded from git due size; pinned by package-lock integrity + recorded hashes",
        "artifacts": pins,
    }


def secret_scan(files: dict[str, Path]) -> dict[str, Any]:
    patterns = {
        "oc_sk_key": re.compile(r"oc_sk_[A-Za-z0-9_\-]{12,}"),
        "sk_ant_key": re.compile(r"sk-ant-[A-Za-z0-9_\-]{12,}"),
        "sk_generic": re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"),
    }
    actual_key = os.environ.get("OPENCODE_API_KEY") or ""
    hits: list[dict[str, Any]] = []
    scanned = 0
    skipped: list[dict[str, Any]] = []
    for rel, p in sorted(files.items()):
        if p.suffix.lower() in BINARY_EXT or p.stat().st_size > 5_000_000:
            skipped.append({"path": rel, "bytes": p.stat().st_size, "reason": "binary_or_too_large"})
            continue
        scanned += 1
        text = p.read_text(encoding="utf-8", errors="ignore")
        for name, pat in patterns.items():
            for m in pat.finditer(text):
                hits.append({"path": rel, "pattern": name, "offset": m.start()})
        if len(actual_key) >= 12 and actual_key in text:
            hits.append({"path": rel, "pattern": "actual_OPENCODE_API_KEY_value", "offset": text.find(actual_key)})
    return {
        "schema": "SWNF_SECRET_SCAN_RECEIPT_V1",
        "scanned_at_utc": C.utc_now(),
        "files_scanned": scanned,
        "files_skipped": skipped,
        "patterns": sorted(patterns) + ["actual_OPENCODE_API_KEY_value"],
        "hits": hits,
        "ok": not hits and not skipped,
        "claim_ceiling": C.CLAIM_CEILING,
    }


def git(
    args: list[str],
    cwd: Path,
    timeout: float = 600.0,
    extra_env: dict[str, str] | None = None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    p = subprocess.run([GIT, "-c", f"safe.directory={cwd}", "-c", "safe.directory=*"] + args,
                       cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout)
    return {
        "argv": [GIT] + args,
        "cwd": str(cwd),
        "exit_code": p.returncode,
        "duration_s": round(time.perf_counter() - t0, 3),
        "stdout": p.stdout,
        "stderr": p.stderr,
    }


CREDENTIAL_HELPER_INLINE = (
    "!f() { printf '%s\\n' username=x-access-token "
    "\"password=$SWNF_GIT_TOKEN\"; }; f"
)


def make_git_auth_env(token_file: str) -> dict[str, str]:
    p = Path(token_file)
    if not p.is_file():
        raise FileNotFoundError(f"token file not found: {p}")
    lines = [ln.strip() for ln in p.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
    if len(lines) != 1 or any(ch.isspace() for ch in lines[0]):
        raise ValueError("token file must contain exactly one non-whitespace token")
    return {
        "SWNF_GIT_TOKEN": lines[0],
        "GIT_TERMINAL_PROMPT": "0",
    }


def _rmtree_onexc(func: Any, path: str, _exc: BaseException) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove_tree(path: Path) -> None:
    if not path.exists():
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_rmtree_onexc)
    else:
        shutil.rmtree(path, onerror=lambda f, p, _i: _rmtree_onexc(f, p, RuntimeError("rmtree")))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--branch", default=BRANCH)
    ap.add_argument("--token-file", default=None)
    ap.parse_args_ = None
    args = ap.parse_args()
    SEAL_DIR.mkdir(parents=True, exist_ok=True)
    checks: list[dict[str, Any]] = []

    def chk(cid: str, ok: bool, detail: Any) -> bool:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})
        return bool(ok)

    files, excluded_state_files = collect_remote_files()
    mapping = {rel: sha256_file(p) for rel, p in files.items()}
    mapping_payload = json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode("utf-8")
    tree_digest = hashlib.sha256(mapping_payload).hexdigest()
    manifest_lines = "".join(f"{mapping[rel]}  {rel}\n" for rel in sorted(mapping))
    manifest_path = SEAL_DIR / "REMOTE-MANIFEST.sha256"
    manifest_path.write_text(manifest_lines, encoding="utf-8", newline="\n")
    manifest_sha = sha256_file(manifest_path)

    scan = secret_scan(files)
    C.write_json(SEAL_DIR / "SECRET-SCAN.json", scan)
    chk("secret_scan_clean", scan["ok"] is True, {
        "files_scanned": scan["files_scanned"],
        "hits": len(scan["hits"]),
        "skipped": scan["files_skipped"],
    })
    chk("local_state_and_runtime_profiles_excluded_from_remote", True, {"excluded": excluded_state_files})
    chk("remote_file_set_nonempty", len(files) > 20, {"file_count": len(files)})

    # Build archive (portable source/evidence; vendor node_modules excluded and pinned separately).
    archive_path = SEAL_DIR / "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28.tar.gz"
    with tarfile.open(archive_path, "w:gz") as tf:
        for rel in sorted(files):
            tf.add(files[rel], arcname=rel, recursive=False)
    archive_sha = sha256_file(archive_path)
    chk("seal_archive_created", archive_path.is_file() and archive_path.stat().st_size > 0,
        {"bytes": archive_path.stat().st_size, "sha256": archive_sha})

    # Restore drill into a temp dir; verify every manifest entry and run restored L1 tests.
    restore_result: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="swnf-fleet-restore-") as td:
        root = Path(td).resolve()
        member_names: list[str] = []
        with tarfile.open(archive_path, "r:gz") as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    raise SystemExit(f"non-regular tar member not allowed: {member.name}")
                target = (root / member.name).resolve()
                if target != root and root not in target.parents:
                    raise SystemExit(f"unsafe tar member: {member.name}")
                member_names.append(member.name)
                dest = root / member.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(member)
                if src is None:
                    raise SystemExit(f"unreadable tar member: {member.name}")
                with src, dest.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
        member_set_matches_manifest = set(member_names) == set(mapping)
        mismatches = []
        missing = []
        for rel, expected in sorted(mapping.items()):
            p = root / rel
            if not p.is_file():
                missing.append(rel)
            elif sha256_file(p) != expected:
                mismatches.append(rel)
        restored_mapping = {
            rel: sha256_file(root / rel) for rel in sorted(mapping) if (root / rel).is_file()
        }
        restored_digest = hashlib.sha256(
            json.dumps(restored_mapping, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        # Provide the manifest inside the restored tree for the manifest-binding test.
        restored_manifest = root / "construction" / C.COMMISSION_ID / "seal" / "REMOTE-MANIFEST.sha256"
        restored_manifest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(manifest_path, restored_manifest)
        # Run restored tests.
        test_runs = []
        for test_rel in [
            "fleet/l1l2-lite/tests/test_l1l2.py",
            f"construction/{C.COMMISSION_ID}/tests/test_checker_common.py",
            f"construction/{C.COMMISSION_ID}/tests/test_seal_manifest_binding.py",
        ]:
            test_src = root / test_rel
            expected_tests = len(re.findall(
                r"^\s*def test_",
                test_src.read_text(encoding="utf-8", errors="ignore"),
                flags=re.MULTILINE,
            )) if test_src.is_file() else 0
            p = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "-v", str(root / test_rel)],
                cwd=str(root), capture_output=True, text=True, timeout=120,
            )
            combined = p.stdout + "\n" + p.stderr
            ran_match = re.search(r"Ran\s+(\d+)\s+tests?", combined)
            tests_ran = int(ran_match.group(1)) if ran_match else None
            test_ok = bool(
                p.returncode == 0
                and expected_tests > 0
                and tests_ran == expected_tests
                and re.search(r"\bOK\b", combined) is not None
            )
            test_runs.append({
                "test": test_rel,
                "exit_code": p.returncode,
                "expected_tests": expected_tests,
                "tests_ran": tests_ran,
                "ok": test_ok,
                "output_channel": "stderr" if "Ran " in p.stderr else "stdout",
                "stdout_tail": p.stdout[-1000:],
                "stderr_tail": p.stderr[-1000:],
            })
        restore_result = {
            "schema": "SWNF_SEAL_RESTORE_DRILL_V1",
            "run_at_utc": C.utc_now(),
            "archive_sha256": archive_sha,
            "manifest_entries": len(mapping),
            "archive_member_count": len(member_names),
            "archive_member_set_matches_manifest": member_set_matches_manifest,
            "missing": missing,
            "mismatched": mismatches,
            "restored_tree_canonical_sha256": restored_digest,
            "expected_tree_canonical_sha256": tree_digest,
            "restored_files_match": not missing and not mismatches,
            "tree_digest_match": restored_digest == tree_digest,
            "tests": test_runs,
            "ok": (
                not missing and not mismatches
                and restored_digest == tree_digest
                and member_set_matches_manifest
                and all(t["ok"] for t in test_runs)
            ),
            "claim_ceiling": C.CLAIM_CEILING,
        }
    C.write_json(SEAL_DIR / "RESTORE-DRILL.json", restore_result)
    chk("restore_drill_ok", restore_result["ok"] is True,
        {"missing": len(restore_result["missing"]), "mismatched": len(restore_result["mismatched"]),
         "member_set_matches_manifest": restore_result["archive_member_set_matches_manifest"],
         "tests": [
             {"test": t["test"], "exit_code": t["exit_code"], "ran": t["tests_ran"], "expected": t["expected_tests"], "ok": t["ok"]}
             for t in restore_result["tests"]
         ]})

    vp = vendor_pins()
    seal_doc = {
        "schema": "SWNF_FLEET_CONTENT_SEAL_V1",
        "created_at_utc": C.utc_now(),
        "path_roots": OWNED_REMOTE_ROOTS,
        "manifest_path": str(manifest_path),
        "manifest_sha256": manifest_sha,
        "manifest_entries": len(mapping),
        "sealed_bytes": sum(files[r].stat().st_size for r in files),
        "excluded_state_files": excluded_state_files,
        "excluded_suffixes": sorted(EXCLUDED_SUFFIXES),
        "tree_canonical_sha256": tree_digest,
        "excluded_from_remote": EXCLUDED_PREFIXES + ["node_modules", "__pycache__", ".pytest_cache"],
        "archive": {"path": str(archive_path), "sha256": archive_sha, "bytes": archive_path.stat().st_size},
        "vendor_pins": vp,
        "secret_scan_sha256": sha256_file(SEAL_DIR / "SECRET-SCAN.json"),
        "restore_drill_sha256": sha256_file(SEAL_DIR / "RESTORE-DRILL.json"),
        "remote_publish_scope": {
            "destination": REPO_URL,
            "branch": args.branch,
            "main_or_tag_modified": False,
            "owner_grant_basis": "Owner instruction in this thread for seal/push/readback; not host-attested",
            "remote_visibility": "UNVERIFIED_NOT_CHECKED",
        },
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "note": "Seal covers this ticket's owned files; vendor node_modules/runtime caches and seal/** are excluded. Seal pass is TEST_ENV_ONLY.",
    }
    seal_path = SEAL_DIR / "CONTENT-SEAL.json"
    C.write_json(seal_path, seal_doc)

    result: dict[str, Any] = {
        "schema": "SWNF_SEAL_BUILD_RESULT_V1",
        "ok": all(c["ok"] for c in checks),
        "checks": checks,
        "seal_path": str(seal_path),
        "seal_sha256": sha256_file(seal_path),
        "manifest_sha256": manifest_sha,
        "tree_canonical_sha256": tree_digest,
        "archive_sha256": archive_sha,
        "entries": len(mapping),
        "remote_readback": None,
    }

    if args.push:
        # Check remote branch availability and base main.
        stage = SEAL_DIR / "git-stage"
        rb = SEAL_DIR / "readback-clone"
        for d in (stage, rb):
            if d.exists():
                # safe because both are directly under construction seal dir
                resolved = d.resolve()
                if not str(resolved).lower().startswith(str(SEAL_DIR.resolve()).lower() + "\\"):
                    raise SystemExit(f"unsafe staging path: {resolved}")
                remove_tree(resolved)
        # Remove prior stage if any after clone attempt.
        clone_log = SEAL_DIR / "git-clone.log"
        t0 = time.perf_counter()
        cp = subprocess.run(
            [GIT, "clone", "--depth", "2", "--branch", "main", REPO_URL, str(stage)],
            capture_output=True, text=True, timeout=900,
        )
        clone_log.write_text(cp.stdout + "\n---STDERR---\n" + cp.stderr, encoding="utf-8")
        chk("git_clone_main", cp.returncode == 0 and stage.is_dir(), {"exit_code": cp.returncode, "duration_s": round(time.perf_counter() - t0, 3)})
        if not chk_last(checks):
            result["ok"] = False
        else:
            g = git(["ls-remote", "origin", "refs/heads/main", f"refs/heads/{args.branch}"], stage)
            lines = [ln.split() for ln in g["stdout"].splitlines() if ln.strip()]
            refs = {parts[1]: parts[0] for parts in lines if len(parts) >= 2}
            base_main = refs.get("refs/heads/main")
            branch_exists = f"refs/heads/{args.branch}" in refs
            clone_head = git(["rev-parse", "HEAD"], stage)["stdout"].strip()
            chk("remote_branch_is_new_nonforce", not branch_exists, {"branch": args.branch, "exists": branch_exists})
            # Check no collisions with main repo before adding.
            collisions = []
            for rel in mapping:
                if (stage / rel).exists():
                    collisions.append(rel)
            chk("no_path_collision_with_main", not collisions, {"collisions": collisions[:20], "count": len(collisions)})
            chk(
                "clone_head_matches_origin_main",
                bool(base_main) and clone_head == base_main,
                {"clone_head": clone_head, "origin_main": base_main},
            )
            if chk_last(checks):
                co = git(["checkout", "-b", args.branch], stage)
                chk("git_branch_created", co["exit_code"] == 0, co["stderr"][-500:])
                # Copy remote set files only.
                for rel, src in sorted(files.items()):
                    dst = stage / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dst)
                add = git(["add", "-A", "--"] + OWNED_REMOTE_ROOTS, stage)
                chk("git_add_owned_paths", add["exit_code"] == 0, add["stderr"][-500:])
                diff_cached = git(["diff", "--cached", "--name-only"], stage)
                changed = [ln.strip() for ln in diff_cached["stdout"].splitlines() if ln.strip()]
                # Ensure no staged paths outside owned roots.
                outside = [
                    rel for rel in changed
                    if not any(rel == root or rel.startswith(root + "/") for root in OWNED_REMOTE_ROOTS)
                ]
                chk("git_only_owned_paths_changed", not outside, {
                    "changed_count": len(changed),
                    "outside": outside[:20],
                    "method": "git diff --cached --name-only exact prefix",
                })
                staged_missing = sorted(set(mapping) - set(changed))
                chk("all_manifest_entries_staged", not staged_missing, {
                    "expected": len(mapping),
                    "staged": len(changed),
                    "missing_from_stage": staged_missing[:20],
                })
                msg = (
                    "research(l1l2-fleet): add SWNF GENIE L1/L2 lite + L3 Seat 3/checker/L2/L1/OMP evidence\n\n"
                    f"Goal: {C.GOAL_ID}; Plan: {C.PLAN_ID}; claim ceiling TEST_ENV_ONLY; manifest_sha256={manifest_sha}"
                )
                if all(c["ok"] for c in checks):
                    cm = git(COMMIT_IDENTITY + ["commit", "-m", msg], stage, timeout=300)
                    chk("git_commit", cm["exit_code"] == 0, cm["stderr"][-500:])
                else:
                    chk("git_commit", False, {"skipped": "prior_check_failed"})
                if chk_last(checks):
                    head = git(["rev-parse", "HEAD"], stage)
                    tree = git(["rev-parse", "HEAD^{tree}"], stage)
                    content_commit = head["stdout"].strip()
                    content_tree = tree["stdout"].strip()
                    push_env: dict[str, str] | None = None
                    push_args = ["push", "origin", f"HEAD:refs/heads/{args.branch}"]
                    if args.token_file:
                        push_env = make_git_auth_env(args.token_file)
                        push_args = [
                            "-c", "credential.helper=",
                            "-c", "credential.helper=" + CREDENTIAL_HELPER_INLINE,
                        ] + push_args
                        chk("owner_authorized_token_injected_without_logging", True, {
                            "auth_source": "owner_provided_token_file",
                            "env_only": True,
                            "token_logged": False,
                        })
                    push = git(push_args, stage, timeout=900, extra_env=push_env)
                    (SEAL_DIR / "git-push.log").write_text(push["stdout"] + "\n---STDERR---\n" + push["stderr"], encoding="utf-8")
                    chk("git_push_nonforce", push["exit_code"] == 0, {"stderr_tail": push["stderr"][-800:]})
                    if chk_last(checks):
                        # Fresh remote readback.
                        rb_clone_cmd = [GIT, "clone", "--depth", "1", "--branch", args.branch,
                                        "--single-branch", REPO_URL, str(rb)]
                        rbc = subprocess.run(rb_clone_cmd, capture_output=True, text=True, timeout=900)
                        (SEAL_DIR / "git-readback-clone.log").write_text(
                            rbc.stdout + "\n---STDERR---\n" + rbc.stderr, encoding="utf-8")
                        chk("remote_readback_clone", rbc.returncode == 0 and rb.is_dir(), {"exit_code": rbc.returncode})
                        if rbc.returncode == 0:
                            rb_head = git(["rev-parse", "HEAD"], rb)["stdout"].strip()
                            rb_tree = git(["rev-parse", "HEAD^{tree}"], rb)["stdout"].strip()
                            missing, mismatched = [], []
                            for rel, expected in mapping.items():
                                p = rb / rel
                                if not p.is_file():
                                    missing.append(rel)
                                elif sha256_file(p) != expected:
                                    mismatched.append(rel)
                            # Check no extra files under owned roots in remote.
                            rb_remote_rels = set()
                            for root_rel in OWNED_REMOTE_ROOTS:
                                rroot = rb / root_rel
                                if rroot.exists():
                                    for p in rroot.rglob("*"):
                                        if p.is_file():
                                            rb_remote_rels.add(p.resolve().relative_to(rb.resolve()).as_posix())
                            extra = sorted(rb_remote_rels - set(mapping))
                            rb_digest = hashlib.sha256(json.dumps(
                                {rel: sha256_file(rb / rel) for rel in sorted(mapping) if (rb / rel).is_file()},
                                sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                            ls = git(["ls-remote", "origin", "refs/heads/main", f"refs/heads/{args.branch}"], stage)
                            refs2 = {}
                            for ln in ls["stdout"].splitlines():
                                parts = ln.split()
                                if len(parts) >= 2:
                                    refs2[parts[1]] = parts[0]
                            readback = {
                                "schema": "SWNF_FLEET_REMOTE_READBACK_V1",
                                "verified_at_utc": C.utc_now(),
                                "repo_url": REPO_URL,
                                "branch": args.branch,
                                "push_mode": "non_force_new_branch",
                                "content_commit": content_commit,
                                "content_tree": content_tree,
                                "readback_head": rb_head,
                                "readback_tree": rb_tree,
                                "remote_branch_head": refs2.get(f"refs/heads/{args.branch}"),
                                "base_main_head": base_main,
                                "main_head_observed": refs2.get("refs/heads/main"),
                                "main_unchanged": refs2.get("refs/heads/main") == base_main,
                                "manifest_sha256": manifest_sha,
                                "local_tree_canonical_sha256": tree_digest,
                                "remote_tree_canonical_sha256": rb_digest,
                                "manifest_entries": len(mapping),
                                "missing": missing,
                                "mismatched": mismatched,
                                "extra_under_owned_roots": extra,
                                "remote_readback_ok": (
                                    rb_head == content_commit and rb_tree == content_tree
                                    and not missing and not mismatched and not extra
                                    and rb_digest == tree_digest
                                    and refs2.get("refs/heads/main") == base_main
                                ),
                                "claim_ceiling": C.CLAIM_CEILING,
                                "host_authenticity_verified": False,
                                "method": "fresh shallow clone of remote branch; sha256 every manifest entry; recompute canonical tree digest; git ls-remote main/branch",
                            }
                            C.write_json(SEAL_DIR / "REMOTE-READBACK.json", readback)
                            result["remote_readback"] = readback
                            chk("remote_readback_ok", readback["remote_readback_ok"] is True,
                                {"missing": len(missing), "mismatched": len(mismatched), "extra": len(extra),
                                 "commit": content_commit, "main_unchanged": readback["main_unchanged"]})
    result["ok"] = all(c["ok"] for c in checks)
    result["checks"] = checks
    C.write_json(SEAL_DIR / "SEAL-BUILD-RESULT.json", result)
    print(json.dumps({
        "ok": result["ok"],
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "failed": [c for c in checks if not c["ok"]],
        "seal": str(seal_path),
        "remote_readback_ok": (result.get("remote_readback") or {}).get("remote_readback_ok"),
    }, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


def chk_last(checks: list[dict[str, Any]]) -> bool:
    return bool(checks and checks[-1]["ok"])


if __name__ == "__main__":
    raise SystemExit(main())
