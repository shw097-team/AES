#!/usr/bin/env python3
"""Read-only P1 clean-handoff gate for the residual append package.

This module never writes to P1 or AES. It only reads documents and computes the
current AES subject snapshot for comparison with the P1 closure.
"""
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

CLAIM_CEILING = "TEST_ENV_ONLY"
SKIP_PREFIXES = ("evidence/", "release/", "plugin-dist/", "gpt-upgrade-")
SKIP_EXACT = {
    "DELIVERY-MANIFEST.json", "AMBP/r11/FULL-SCOPE-ACCEPTANCE.json",
    "AMBP/r12/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r12/SELF-CHECK-REPORT.md",
    "AMBP/r14/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r14/SELF-CHECK-REPORT.md",
    "MANIFEST.json", "REVIEW-BRIEF.json", "snapshot-MANIFEST.json",
    "core/release-pin.json", "core/ledger-pin.json",
}
ACCEPTABLE_REVIEW_VERDICTS = {"PASS", "ACCEPT", "ACCEPTED", "APPROVED"}
SEVERE_STATE_WORDS = ("HOLD", "BLOCK", "REJECT", "PENDING", "FAIL")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def aes_subject_snapshot(aes_root: Path) -> dict[str, Any]:
    base = aes_root.resolve()
    entries: list[dict[str, Any]] = []
    if base.is_dir():
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(base).as_posix()
            if ".git" in p.parts or "__pycache__" in p.parts or p.suffix == ".pyc":
                continue
            if rel.startswith(SKIP_PREFIXES) or rel in SKIP_EXACT:
                continue
            entries.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    entries.sort(key=lambda e: e["path"])
    digest = hashlib.sha256(canonical_json(entries).encode("utf-8")).hexdigest()
    return {"subject_digest": digest, "file_count": len(entries), "computed_at_utc": utc_now()}


def git_state(aes_root: Path) -> dict[str, Any]:
    git = os.environ.get("GIT_EXE") or shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
    if not Path(git).is_file():
        return {"available": False, "clean": False, "head": None, "dirty": None, "error": "GIT_UNAVAILABLE"}
    try:
        head = subprocess.run(
            [git, "-c", "safe.directory=*", "-C", str(aes_root), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=30,
        )
        status = subprocess.run(
            [git, "-c", "safe.directory=*", "-C", str(aes_root), "status", "--porcelain"],
            capture_output=True, text=True, timeout=60,
        )
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "clean": False, "head": None, "dirty": None, "error": type(exc).__name__}
    dirty = [ln for ln in status.stdout.splitlines() if ln.strip()]
    return {
        "available": head.returncode == 0 and status.returncode == 0,
        "clean": head.returncode == 0 and status.returncode == 0 and not dirty,
        "head": head.stdout.strip() or None,
        "dirty": dirty,
        "dirty_count": len(dirty),
        "error": None if head.returncode == 0 and status.returncode == 0 else status.stderr.strip(),
    }


def derive_gates(
    *,
    closure: dict[str, Any] | None,
    freeze: dict[str, Any] | None,
    recon: dict[str, Any] | None,
    observed_subject: str,
    observed_file_count: int,
    closure_sha256: str | None,
    closeout_texts: list[str],
    git_clean: bool,
) -> dict[str, Any]:
    closure = closure if isinstance(closure, dict) else {}
    freeze = freeze if isinstance(freeze, dict) else {}
    recon = recon if isinstance(recon, dict) else {}
    closure_subject = closure.get("subject_digest")
    closure_files = closure.get("file_count")
    closure_digest = closure.get("closure_digest")
    freeze_self_sha = freeze.get("self_check_sha256")
    recon_closure_digest = recon.get("closure_digest")
    ext = recon.get("external_review") if isinstance(recon.get("external_review"), dict) else {}
    ambp = recon.get("ambp_r23_validation") if isinstance(recon.get("ambp_r23_validation"), dict) else {}
    state = str(recon.get("overall_state") or "")
    holds = recon.get("open_holds") if isinstance(recon.get("open_holds"), list) else []
    all_text = "\n".join(closeout_texts)
    hold_token = "HOLD_" in all_text
    severe_state = any(w in state.upper() for w in SEVERE_STATE_WORDS)
    gates = {
        "G1_closure_valid": (
            bool(closure)
            and closure.get("kind") == "AES_P1_CLOSURE"
            and closure.get("ok") is True
            and closure.get("claim_ceiling") == CLAIM_CEILING
        ),
        "G2_delta_subject_and_count": (
            closure_subject == observed_subject and closure_files == observed_file_count
        ),
        "G3_freeze_binds_closure": (
            freeze.get("kind") == "AES_PEV3_FREEZE_BEFORE_REVIEW"
            and freeze.get("subject_digest") == closure_subject
            and freeze.get("file_count") == closure_files
            and bool(closure_sha256)
            and freeze_self_sha == closure_sha256
        ),
        "G4_recon_binds_current_closure": (
            bool(recon)
            and recon_closure_digest == closure_digest
            and recon.get("subject_digest") == closure_subject
            and recon.get("file_count") == closure_files
        ),
        "G5_all_five_and_technical_pass": (
            recon.get("all_five_conditions_fully_met") is True
            and recon.get("technical_pass") is True
        ),
        "G6_ambp_gate_a_pass": ambp.get("gate_a_pass") is True,
        "G7_external_review_clean": str(ext.get("final_verdict") or "").upper() in ACCEPTABLE_REVIEW_VERDICTS,
        "G8_no_open_holds_or_hold_tokens": (
            len(holds) == 0
            and bool(state)
            and not severe_state
            and not hold_token
        ),
        "G10_aes_worktree_clean": bool(git_clean),
    }
    clean = all(gates.values())
    return {
        "gates": gates,
        "clean": clean,
        "closure_digest": closure_digest,
        "closure_sha256": closure_sha256,
        "closure_subject": closure_subject,
        "closure_file_count": closure_files,
        "observed_subject": observed_subject,
        "observed_file_count": observed_file_count,
        "recon_closure_digest": recon_closure_digest,
        "recon_state": state,
        "recon_open_holds_count": len(holds),
        "external_review_verdict": ext.get("final_verdict"),
        "ambp_gate_a_pass": ambp.get("gate_a_pass"),
        "hold_token_in_closeout_text": hold_token,
    }


def read_once(aes_root: Path, p1_root: Path) -> dict[str, Any]:
    evidence = aes_root / "evidence" / "p1-pev3"
    closure_path = evidence / "P1-CLOSURE.json"
    freeze_path = evidence / "P1-FREEZE-BEFORE-REVIEW.json"
    recon_path = evidence / "FIVE-CONDITIONS-RECONCILIATION.json"
    closure = read_json(closure_path) if closure_path.is_file() else None
    freeze = read_json(freeze_path) if freeze_path.is_file() else None
    recon = read_json(recon_path) if recon_path.is_file() else None
    obs = aes_subject_snapshot(aes_root)
    texts: list[str] = []
    for p in (
        p1_root / "CLOSEOUT-REPORT.md",
        p1_root / "HANDOFF.md",
        aes_root / "HANDOFF.md",
        aes_root / "CLOSEOUT.md",
    ):
        if p.is_file():
            texts.append(p.read_text(encoding="utf-8", errors="ignore"))
    gs = git_state(aes_root)
    gate = derive_gates(
        closure=closure,
        freeze=freeze,
        recon=recon,
        observed_subject=obs["subject_digest"],
        observed_file_count=obs["file_count"],
        closure_sha256=sha256_file(closure_path) if closure_path.is_file() else None,
        closeout_texts=texts,
        git_clean=bool(gs.get("clean")),
    )
    return {
        "checked_at_utc": utc_now(),
        "observed": obs,
        "git": gs,
        "closure_sha256": gate["closure_sha256"],
        "freeze_sha256": sha256_file(freeze_path) if freeze_path.is_file() else None,
        "recon_sha256": sha256_file(recon_path) if recon_path.is_file() else None,
        **gate,
    }


def evaluate(aes_root: Path, p1_root: Path, *, double_read: bool = True) -> dict[str, Any]:
    first = read_once(aes_root, p1_root)
    if double_read:
        time.sleep(0.15)
        second = read_once(aes_root, p1_root)
        stable = (
            first["closure_sha256"] == second["closure_sha256"]
            and first["freeze_sha256"] == second["freeze_sha256"]
            and first["recon_sha256"] == second["recon_sha256"]
            and first["observed"]["subject_digest"] == second["observed"]["subject_digest"]
            and first["observed"]["file_count"] == second["observed"]["file_count"]
            and first["git"]["head"] == second["git"]["head"]
            and first["git"]["clean"] == second["git"]["clean"]
        )
        first["gates"]["G11_two_reads_stable"] = stable
        first["clean"] = bool(first["clean"] and stable)
        first["second_read"] = {
            "checked_at_utc": second["checked_at_utc"],
            "closure_sha256": second["closure_sha256"],
            "observed": second["observed"],
        }
    first["schema"] = "SWNF_P1_CLEAN_HANDOFF_GATE_V1"
    first["claim_ceiling"] = CLAIM_CEILING
    first["host_authenticity_verified"] = False
    first["aes_root"] = str(aes_root)
    first["p1_root"] = str(p1_root)
    return first


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aes-root", default=None)
    ap.add_argument("--p1-root", default=None)
    ap.add_argument("--no-double-read", action="store_true")
    args = ap.parse_args()
    here = Path(__file__).resolve()
    workspace = here.parents[4]
    aes_root = Path(args.aes_root).resolve() if args.aes_root else (workspace / "AES")
    p1_root = Path(args.p1_root).resolve() if args.p1_root else (workspace / "construction" / "AES-P1-UPGRADE-2026-12-28-01")
    result = evaluate(aes_root, p1_root, double_read=not args.no_double_read)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["clean"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
