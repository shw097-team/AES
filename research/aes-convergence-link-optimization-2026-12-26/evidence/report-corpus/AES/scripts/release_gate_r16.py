#!/usr/bin/env python3
"""CLI wrapper for the fail-closed r16 release gate (TEST_ENV_ONLY)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aes.release_gate_r16 import evaluate_release_gate


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--workspace-root", default=None)
    ap.add_argument("--release-grant", default=None)
    ap.add_argument("--claim-release", action="store_true")
    ap.add_argument("--no-require-closure", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    grant = json.loads(Path(args.release_grant).read_text(encoding="utf-8-sig")) \
        if args.release_grant else None
    result = evaluate_release_gate(
        args.root, args.workspace_root, release_grant=grant,
        claim_release=args.claim_release,
        require_closure=not args.no_require_closure,
    )
    text = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.write(text)
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
