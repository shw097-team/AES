#!/usr/bin/env python3
"""Verify local ZIP/SHA256SUMS and optional remote readback receipt."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--readback", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    pin = json.loads((root / "core/release-pin.json").read_text(encoding="utf-8"))
    zip_path = root / pin["release_zip"]
    errors = []
    if not zip_path.is_file():
        errors.append("RELEASE_ZIP_MISSING")
    elif sha(zip_path) != pin["sha256"] or zip_path.stat().st_size != pin["bytes"]:
        errors.append("RELEASE_PIN_MISMATCH")
    upgrade = root / "gpt-upgrade-2026-12-24-v110"
    sums_path = upgrade / "SHA256SUMS.txt"
    if not sums_path.is_file():
        errors.append("SHA256SUMS_MISSING")
    else:
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            digest, name = line.split("  ", 1)
            p = upgrade / name
            if not p.is_file() or sha(p) != digest:
                errors.append(f"SHA256SUM_MISMATCH:{name}")
    readback = None
    if args.readback:
        p = Path(args.readback)
        if not p.is_file():
            errors.append("READBACK_MISSING")
        else:
            readback = json.loads(p.read_text(encoding="utf-8"))
            if readback.get("ok") is not True:
                errors.append("READBACK_NOT_OK")
            if readback.get("status") not in ("HOLD_NO_RELEASE", "PUBLISHED_READBACK_MATCH"):
                errors.append("READBACK_STATUS_INVALID")
            if readback.get("claim_ceiling") != "TEST_ENV_ONLY":
                errors.append("READBACK_CLAIM_CEILING_INVALID")
    result = {
        "schema_version": 1,
        "kind": "AES_RELEASE_READBACK_VERIFICATION",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "release_zip": pin["release_zip"],
        "release_zip_sha256": pin["sha256"],
        "release_zip_bytes": pin["bytes"],
        "release_status": pin.get("release_status", "HOLD_NO_RELEASE"),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "remote_readback": readback,
    }
    result["receipt_digest"] = hashlib.sha256(
        json.dumps({k: v for k, v in result.items() if k != "receipt_digest"},
                   ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
