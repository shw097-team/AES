#!/usr/bin/env python3
"""Pre-start validation-harness preflight (clean worktree/base/toolchain/oracle/auth)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from verify_remediation import CLAIM_CEILING, sha256_file, validate_exact_set, CHECKS


def run(argv: list[str], cwd: Path | None = None, timeout: int = 30) -> dict:
    try:
        cp = subprocess.run([str(x) for x in argv], cwd=str(cwd) if cwd else None,
                            capture_output=True, text=True, timeout=timeout)
        return {"argv": [str(x) for x in argv], "returncode": cp.returncode,
                "stdout": cp.stdout.strip(), "stderr": cp.stderr.strip()}
    except Exception as exc:  # noqa: BLE001
        return {"argv": [str(x) for x in argv], "returncode": 127,
                "stdout": "", "stderr": f"{type(exc).__name__}: {exc}"}


def git(repo: Path, *args: str) -> dict:
    return run(["git", "-C", str(repo), *args])


def git_out(repo: Path, *args: str) -> str:
    r = git(repo, *args)
    return r["stdout"].strip() if r["returncode"] == 0 else ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--worktree", default=None, help="Explicit clean worktree/workspace root to use instead of --workspace")
    ap.add_argument("--lock", default=str(Path(__file__).resolve().parent.parent / "baseline-lock.json"))
    ap.add_argument("--profile", choices=("harness", "full"), default="harness")
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args(argv)

    lane_dir = Path(__file__).resolve().parent.parent
    lock_path = Path(args.lock).resolve()
    lock = {}
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        lock_error = f"LOCK_UNREADABLE:{type(exc).__name__}"
    else:
        lock_error = None
    workspace = Path(args.worktree or args.workspace).resolve()
    stops: list[str] = []
    checks: dict = {}

    if lock_error:
        stops.append(lock_error)

    repos = ("AES", "AES-CKRS", "AES-PA-ASES")
    expected = lock.get("repos") or {}
    repo_checks = {}
    for name in repos:
        repo = workspace / name
        info = {"path": str(repo), "exists": repo.is_dir(), "git": (repo / ".git").exists()}
        if not info["exists"]:
            stops.append(f"REPO_MISSING:{name}")
            repo_checks[name] = info
            continue
        if not info["git"]:
            stops.append(f"NOT_A_GIT_REPO:{name}")
            repo_checks[name] = info
            continue
        status = git(repo, "status", "--porcelain=v1", "--untracked-files=all")
        dirty = [ln for ln in status["stdout"].splitlines() if ln.strip()]
        head = git_out(repo, "rev-parse", "HEAD")
        info.update({"head": head, "dirty_lines": dirty, "dirty_count": len(dirty)})
        if dirty:
            stops.append(f"DIRTY_WORKTREE:{name}:{len(dirty)}")
        pin = expected.get(name) or {}
        base_head = str(pin.get("head") or "")
        if base_head:
            info["expected_head"] = base_head
            exists = git(repo, "cat-file", "-e", f"{base_head}^{{commit}}")
            info["base_commit_exists"] = exists["returncode"] == 0
            if exists["returncode"] != 0:
                stops.append(f"BASE_COMMIT_MISSING:{name}:{base_head[:12]}")
            if head != base_head:
                stops.append(f"HEAD_NOT_BASE_COMMIT:{name}:{head[:12]}!={base_head[:12]}")
        tag = str(pin.get("tag") or "")
        if tag:
            info["tag"] = tag
            tag_commit = git_out(repo, "rev-parse", f"{tag}^{{commit}}")
            info["tag_commit"] = tag_commit
            want_tag_commit = str(pin.get("tag_commit") or "")
            if not tag_commit:
                stops.append(f"BASE_TAG_MISSING:{name}:{tag}")
            elif want_tag_commit and tag_commit != want_tag_commit:
                stops.append(f"BASE_TAG_MISMATCH:{name}:{tag}")
        for extra_tag in pin.get("extra_tags") or []:
            tc = git_out(repo, "rev-parse", f"{extra_tag}^{{commit}}")
            info.setdefault("extra_tags", {})[extra_tag] = tc
            if not tc:
                stops.append(f"BASE_TAG_MISSING:{name}:{extra_tag}")
        repo_checks[name] = info
    checks["repos"] = repo_checks

    # Toolchain
    tc = {
        "python": platform.python_version(),
        "python_ok": tuple(sys.version_info[:2]) >= (3, 11),
        "git": git_out(workspace, "--version") if (workspace / ".git").exists() else "",
    }
    gv = run(["git", "--version"])
    tc["git"] = gv["stdout"] if gv["returncode"] == 0 else ""
    tc["git_ok"] = gv["returncode"] == 0
    pt = run([sys.executable, "-m", "pytest", "--version"])
    tc["pytest"] = pt["stdout"] if pt["returncode"] == 0 else (pt["stderr"] or "missing")
    tc["pytest_ok"] = pt["returncode"] == 0
    optional = {}
    for name in ("node", "openspec", "mise", "rea", "zizmor"):
        path = shutil.which(name)
        optional[name] = path
        if args.profile == "full" and not path:
            stops.append(f"TOOLCHAIN_MISSING:{name}")
    tc["optional"] = optional
    if not tc["python_ok"]:
        stops.append(f"PYTHON_TOO_OLD:{tc['python']}")
    if not tc["git_ok"]:
        stops.append("GIT_MISSING")
    if not tc["pytest_ok"]:
        stops.append("PYTEST_MISSING")
    checks["toolchain"] = tc

    # Oracle hash + exact set / runner registry
    oracle_info = lock.get("oracle") or {}
    or_rel = str(oracle_info.get("path") or "oracle-remediation.json")
    ex_rel = str(oracle_info.get("exact_set_path") or "exact-set.txt")
    oracle_path = Path(or_rel) if Path(or_rel).is_absolute() else lane_dir / or_rel
    exact_path = Path(ex_rel) if Path(ex_rel).is_absolute() else lane_dir / ex_rel
    oracle_check = {"oracle": str(oracle_path), "exact_set": str(exact_path)}
    if not oracle_path.is_file():
        stops.append("ORACLE_MISSING")
    else:
        osha = sha256_file(oracle_path)
        oracle_check["oracle_sha256"] = osha
        want = str(oracle_info.get("sha256") or "")
        if want and osha != want:
            stops.append("ORACLE_HASH_MISMATCH")
    if not exact_path.is_file():
        stops.append("EXACT_SET_MISSING")
    else:
        esha = sha256_file(exact_path)
        oracle_check["exact_set_sha256"] = esha
        want = str(oracle_info.get("exact_set_sha256") or "")
        if want and esha != want:
            stops.append("EXACT_SET_HASH_MISMATCH")
    if oracle_path.is_file() and exact_path.is_file():
        try:
            oracle, _pa_oracle = validate_exact_set(oracle_path, exact_path, set(CHECKS))
            oracle_check["case_count"] = len(oracle.get("cases") or [])
        except Exception as exc:  # noqa: BLE001
            oracle_check["validation_error"] = str(exc)
            stops.append("ORACLE_EXACT_SET_INVALID")
    checks["oracle"] = oracle_check

    # Owner authorization
    auth_checks = {}
    authorizations = lock.get("owner_authorization") or []
    if not authorizations:
        stops.append("OWNER_AUTH_PIN_MISSING")
    for entry in authorizations:
        rel = str(entry.get("path") or "")
        p = workspace / rel
        rec = {"path": str(p), "exists": p.is_file()}
        if not p.is_file():
            stops.append(f"OWNER_AUTH_MISSING:{rel}")
            auth_checks[rel] = rec
            continue
        sha = sha256_file(p)
        rec["sha256"] = sha
        want = str(entry.get("sha256") or "")
        if want and sha != want:
            stops.append(f"OWNER_AUTH_HASH_MISMATCH:{rel}")
        text = p.read_text(encoding="utf-8", errors="replace")
        is_draft = "DRAFT_PENDING_OWNER_SIGNATURE" in text
        rec["is_draft"] = is_draft
        if is_draft:
            stops.append(f"OWNER_AUTH_DRAFT_NOT_SIGNED:{rel}")
        authority_token = any(tok in text for tok in (
            "OWNER_AUTHORIZED", "AMBP_AUTHORIZED_FOR_CONSTRUCTION",
            "OWNER_DECISION_RECORDED", "Owner authorization",
        ))
        rec["authority_token"] = authority_token
        if not authority_token and not is_draft:
            stops.append(f"OWNER_AUTH_TOKEN_MISSING:{rel}")
        elif not authority_token:
            stops.append(f"OWNER_AUTH_TOKEN_MISSING:{rel}")
        auth_checks[rel] = rec
    checks["owner_authorization"] = auth_checks

    checks["stop_conditions"] = stops
    result = {
        "schema_version": 1,
        "kind": "AES_REMEDIATION_PREFLIGHT",
        "workspace": str(workspace),
        "worktree_override": args.worktree,
        "lock": str(lock_path),
        "profile": args.profile,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "ok": not stops,
        "verdict": "READY" if not stops else "STOP",
        "stop_conditions": stops,
        "checks": checks,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    if args.json_out:
        out = Path(args.json_out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": result["verdict"], "ok": result["ok"],
        "stop_conditions": stops, "workspace": str(workspace),
        "out": str(Path(args.json_out).resolve()) if args.json_out else None,
    }, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
