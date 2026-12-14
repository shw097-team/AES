#!/usr/bin/env python3
"""Read-only construction entry check: is the formal root ready for C01?

This is not an executor and never imports or runs product tasks. It binds the
machine gate, the formal import root, the approval subject and the DAG C01
node, so a stale or non-formal root cannot be mistaken for an authorized start.

  python support/construction_entry.py --root .
  python support/construction_entry.py --root . --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import verify_ambp


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path,
                        default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        verified = verify_ambp.run_checks(args.root, public=False,
                                          allow_hold=False)
        gate = verify_ambp.read_json(args.root / "construction-gate.json")
        if gate.get("status") != "READY" or gate.get("execute_allowed") is not True:
            raise verify_ambp.Violation("GATE_STATE", "施工閘門不是 READY")
        if gate.get("product_acceptance") == "PASS":
            raise verify_ambp.Violation("GATE_PRODUCT", "產品驗收不得標 PASS")
        ready = gate.get("ready_task")
        if ready != "C01":
            raise verify_ambp.Violation("READY_TASK", f"next ready 不是 C01: {ready}")
        dag = verify_ambp.read_tsv(args.root / "dag.tsv")
        row = next(r for r in dag if r["task_id"] == "C01")
        if row["depends_on"].strip():
            raise verify_ambp.Violation("READY_TASK", "C01 仍有依賴")
        formal = Path(gate["formal_root"])
        current = verify_ambp.read_json(formal / "current.json")
        result = {
            "state": "READY",
            "next_task": "C01",
            "scope": row["write_scope"],
            "formal_root": str(formal),
            "bundle_digest": verified["bundle_digest"],
            "subject_sha256": verified["target_ref"],
            "revision": current.get("revision"),
            "formal": current.get("formal"),
            "product_tasks": "NOT_RUN",
            "g05_g08": "NOT_RUN",
            "note": "read-only check; this tool does not execute C01",
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except verify_ambp.Violation as exc:
        print(f"FAIL-CLOSED: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL-CLOSED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
