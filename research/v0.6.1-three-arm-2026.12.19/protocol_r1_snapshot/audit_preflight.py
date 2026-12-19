#!/usr/bin/env python3
"""Audit the 3-cell preflight before allowing measured cells."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import aggregate_three_arm_results as agg


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-root", type=Path, required=True)
    args = parser.parse_args(argv)
    out = args.out_root
    mapping = agg.read_json(out / "control" / "mapping.json")
    cells = []
    reasons = []
    treatments = {}
    for cid, info in sorted(mapping.items()):
        cell = agg.read_json(out / "cells" / cid / "cell.json")
        cell["_delivery_path"] = str(out / "cells" / cid / "delivery")
        cells.append(cell)
        if not cell.get("valid"):
            reasons.append(f"{cid}: invalid cell")
        rec = agg.cell_treatment(cell, cell["arm"])
        treatments[cid] = rec
        if not rec["ok"]:
            reasons.append(f"{cid}/{cell['arm']}: treatment failed {rec.get('reasons')}")
    probe = agg.read_json(out / "preflight" / "runtime_probe.json")
    if probe.get("ok") is not True:
        reasons.append("runtime probe failed")
    arms = sorted(c["arm"] for c in cells)
    if arms != ["ckrs050", "ckrs061", "native"]:
        reasons.append(f"unexpected arms {arms}")
    result = {
        "schema_version": 1,
        "kind": "ThreeArmPreflightAudit",
        "pass": not reasons,
        "reasons": reasons,
        "runtime_probe_ok": probe.get("ok") is True,
        "arms": arms,
        "cells": {
            c["cell_id"]: {
                "task_id": c.get("task_id"),
                "arm": c.get("arm"),
                "valid": c.get("valid"),
                "activity_seconds": (c.get("main_rollout") or {}).get("activity_seconds"),
                "total_tokens": (c.get("main_rollout") or {}).get("total_tokens"),
                "aggregate_total_tokens": c.get("aggregate_total_tokens"),
                "tool_call_names": c.get("tool_call_names"),
                "ckrs_cli_invocation_count": c.get("ckrs_cli_invocation_count"),
                "ckrs_skill_read_count": c.get("ckrs_skill_read_count"),
                "orchestration_tool_call_count": c.get("orchestration_tool_call_count"),
            }
            for c in cells
        },
        "treatment": treatments,
    }
    write_json(out / "preflight-audit.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
