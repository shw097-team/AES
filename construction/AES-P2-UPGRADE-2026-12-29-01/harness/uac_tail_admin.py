"""One-shot elevated tail worker for Owner 2026-12-29 UAC tail.

Only executed after the Owner presses the single UAC prompt.  Refuses unless
actually elevated, applies the preverified package operations to
C:/ProgramData/AES/p2, records an admin receipt + ACL readback, and runs a
negative phase0 check on a tampered copy.  Always TEST_ENV_ONLY.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    out = Path(args.out).resolve()
    report = json.loads(Path(args.report).read_text(encoding="utf-8-sig"))
    pkg = report.get("package") or {}
    result: dict = {
        "schema_version": 1,
        "kind": "AES_P2_UAC_TAIL_ADMIN_RECEIPT",
        "created_at": now(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "elevated": is_admin(),
        "operations": [],
        "errors": [],
        "ok": False,
    }
    if not result["elevated"]:
        result["errors"].append("NOT_ELEVATED_OWNER_UAC_NOT_APPROVED")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 2
    # Verify every source hash before writing anything.
    ops = pkg.get("operations") or []
    pre_ok = True
    for op in ops:
        src = root / "AES" / str(op.get("source"))
        actual = sha(src) if src.is_file() else None
        ok = actual is not None and actual == op.get("source_sha256")
        result["operations"].append({"op_id": op.get("op_id"), "source": op.get("source"),
                                     "source_sha256_actual": actual,
                                     "source_sha256_expected": op.get("source_sha256"),
                                     "source_verified": ok})
        pre_ok = pre_ok and ok
    if not pre_ok:
        result["errors"].append("SOURCE_PRE_HASH_MISMATCH")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 3
    # Apply operations with backups and post-hash verification.
    for op, rec in zip(ops, [r for r in result["operations"] if r.get("source_verified")]):
        src = root / "AES" / str(op["source"])
        target = Path(str(op["target"]))
        backup = Path(str(op["backup_target"]))
        target.parent.mkdir(parents=True, exist_ok=True)
        backup.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file():
            shutil.copyfile(target, backup)
            rec["backup_created"] = True
            rec["backup_sha256"] = sha(backup)
        else:
            rec["backup_created"] = False
        shutil.copyfile(src, target)
        rec["target"] = str(target)
        rec["target_sha256"] = sha(target)
        rec["post_hash_ok"] = rec["target_sha256"] == op.get("expected_post_hash")
        if not rec["post_hash_ok"]:
            result["errors"].append("POST_HASH_MISMATCH:" + str(op.get("op_id")))
        # ACL hardening + readback via icacls on the target file.
        subprocess.run(
            ["icacls", str(target), "/inheritance:r",
             "/grant:r", "NT AUTHORITY\\SYSTEM:(F)",
             "/grant:r", "BUILTIN\\Administrators:(F)"],
            capture_output=True, text=True, timeout=60)
        cp = subprocess.run(["icacls", str(target)], capture_output=True, text=True, timeout=60)
        rec["acl_readback"] = cp.stdout.strip())
        rec["acl_readback_ok"] = cp.returncode == 0 and "SYSTEM" in cp.stdout
    # Negative test: tampered package source hash must fail phase0.
    neg_ok = False
    try:
        sys.path.insert(0, str(root / "AES/src"))
        from aes.r23 import trust_root_slice as trs
        tampered = json.loads(json.dumps(pkg))
        if tampered.get("operations"):
            tampered["operations"][0]["source_sha256"] = "0" * 64
        neg = trs.phase0_check(tampered, root / "AES")
        neg_ok = neg.get("ok") is False
        result["negative_phase0_tampered"] = neg
    except Exception as exc:  # noqa: BLE001
        result["negative_phase0_error"] = f"{type(exc).__name__}:{exc}"
    result["phase0_original"] = pkg.get("phase0")
    result["acl_readback_summary"] = [
        {"op_id": r.get("op_id"), "ok": r.get("acl_readback_ok")}
        for r in result["operations"] if r.get("target")
    ]
    result["negative_tampered_rejected"] = neg_ok
    result["ok"] = bool(pre_ok and neg_ok and not result["errors"]
                        and all(r.get("post_hash_ok") for r in result["operations"]
                                if r.get("target")))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if result["ok"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
