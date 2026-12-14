#!/usr/bin/env python3
"""Authorized construction entry: gate first, then delegate to native execute.

This is deliberately not an executor. It refuses anything except a READY gate,
a formal subject-matched root, a CKRS product checkout (never PA-ASES), and an
explicit project registry, then calls ``python -m pa_ases execute``.

  python support/construction_execute.py --product-root ..\\product\\CKRS-c01 \\
      --registry support/ckrs_registry.py --max-tasks 1
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import verify_ambp


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path,
                        default=Path(__file__).resolve().parents[1])
    parser.add_argument("--product-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--max-tasks", type=int, default=1)
    parser.add_argument("--max-seconds", type=float, default=3600)
    parser.add_argument("--stop-after", type=int)
    args = parser.parse_args(argv)
    try:
        verified = verify_ambp.run_checks(args.root, public=False,
                                          allow_hold=False)
        gate = verify_ambp.read_json(args.root / "construction-gate.json")
        if gate.get("status") != "READY" or gate.get("execute_allowed") is not True:
            raise verify_ambp.Violation("GATE_STATE", "gate 不是 READY")
        if gate.get("product_acceptance") == "PASS":
            raise verify_ambp.Violation("GATE_PRODUCT", "產品驗收不得標 PASS")
        formal = Path(gate["formal_root"])
        product = args.product_root.resolve()
        if not (product / ".git").exists():
            raise verify_ambp.Violation("PRODUCT_ROOT", "product root 不是 git checkout")
        declared = Path(gate["product_checkout"]).resolve()
        if product != declared:
            raise verify_ambp.Violation("PRODUCT_ROOT", "product root 與 gate 不一致")
        if "PA-ASES private" in str(product).upper():
            raise verify_ambp.Violation("PRODUCT_ROOT", "不得以 PA-ASES 作產品根")
        if not args.registry.is_file():
            raise verify_ambp.Violation("REGISTRY", "缺 project registry")
        env = dict(os.environ)
        env.setdefault("PYTHONPATH",
                       r"<pa-ases-private>/src")
        env["CKRS_PRODUCT_ROOT"] = str(product)
        command = [sys.executable, "-m", "pa_ases", "execute",
                   "--root", str(formal),
                   "--sources", str(args.root / "sources" / "sources.json"),
                   "--bundle", str(args.root / "bundle"),
                   "--registry", str(args.registry),
                   "--max-tasks", str(args.max_tasks),
                   "--max-seconds", str(args.max_seconds)]
        if args.stop_after is not None:
            command += ["--stop-after", str(args.stop_after)]
        completed = subprocess.run(command, env=env, capture_output=True,
                                   text=True, check=False)
        if completed.stdout:
            print(completed.stdout.rstrip())
        if completed.stderr:
            print(completed.stderr.rstrip(), file=sys.stderr)
        if completed.returncode != 0:
            return completed.returncode
        print(json.dumps({"state": "EXECUTED_BY_NATIVE",
                          "bundle_digest": verified["bundle_digest"],
                          "product_root": str(product),
                          "note": "product results are whatever the registry returned"},
                         ensure_ascii=False, indent=2))
        return 0
    except verify_ambp.Violation as exc:
        print(f"FAIL-CLOSED: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL-CLOSED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
