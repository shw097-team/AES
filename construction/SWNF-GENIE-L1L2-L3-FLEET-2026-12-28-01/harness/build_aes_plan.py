#!/usr/bin/env python3
"""Convert AES-EXECPLAN.json into the stable AES PlanRevision input shape."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def main() -> int:
    src = C.read_json(C.CONTROL / "AES-EXECPLAN.json")
    tasks = []
    for t in src["tasks"]:
        tid = t["id"]
        basis = C.sha256_text(C.canonical_json(t))
        tasks.append({
            "task_id": tid,
            "lane_id": t.get("lane", "main"),
            "depends_on": t.get("depends_on", []),
            "write_scope": t["write_scope"],
            "expected": t["expected"],
            "input_digest": basis,
            "acceptance_ref": f"construction/{C.COMMISSION_ID}/TASKS.tsv#{tid}",
            "rollback_ref": f"construction/{C.COMMISSION_ID}/PLAN.md#boundary-{tid}",
        })
    doc = dict(src)
    doc["tasks"] = tasks
    out = C.CONTROL / "AES-PLAN-REVISION-INPUT.json"
    C.write_json(out, doc)
    print(json.dumps({"out": str(out), "sha256": C.sha256_file(out), "tasks": len(tasks)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
