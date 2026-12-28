#!/usr/bin/env python3
"""Packaged CLI bridge for reviewer-gate readiness.

Used by ``03_readiness_and_isolation.ps1`` (elevated build) and available for
manual local checks.  It imports the AES runtime from ``--aes-src`` so the
same code backs both the protected receipt and ``aes doctor``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--aes-src", required=True)
    b.add_argument("--program-root", required=True)
    b.add_argument("--workspace", required=True)
    b.add_argument("--inputs", required=True)
    b.add_argument("--out", required=True)
    c = sub.add_parser("check")
    c.add_argument("--aes-src", required=True)
    c.add_argument("--program-root", default=None)
    c.add_argument("--offline", action="store_true")
    args = ap.parse_args()
    sys.path.insert(0, str(Path(args.aes_src).resolve()))
    from aes.r23 import readiness  # noqa: E402

    if args.cmd == "build":
        inputs = json.loads(Path(args.inputs).read_text(encoding="utf-8-sig"))
        rec = readiness.build_readiness_receipt(
            args.program_root, workspace=args.workspace, inputs=inputs)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8", newline="\n")
        print(json.dumps({"ok": rec["ok"], "errors": rec["errors"],
                          "receipt_digest": rec["receipt_digest"]}))
        return 0 if rec["ok"] else 2
    res = readiness.check_reviewer_gate(args.program_root, live=not args.offline)
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
