from __future__ import annotations

import json
import os
from pathlib import Path


ROOT = Path(
    r"C:\Projects\Agent_Workspace\CKRS_Workspace\work"
    r"\ckrs-v05-upgrade-2026.12.19"
)
RESEARCH = (
    ROOT / "product" / "research"
    / "v0.5.0-outcome-closure-2026.12.19"
)
PROTOCOL = RESEARCH / "ab_rfc_pilot_2026-12-19"
RUN_ID = os.environ.get("CKRS_RFC_RUN_ID", "r3")
RUN_ROOT = ROOT / f"ab_rfc_pilot_2026-12-19_{RUN_ID}"

MARKERS = [
    "ckrs.py",
    "ckrs-local",
    "ckrs@ckrs-local",
    "ckrs:research",
    "ckrs:knowledge-search",
    "ckrs:technical-investigation",
    "ckrs\\0.5.0",
    "ckrs/0.5.0",
]


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main() -> None:
    mapping = read_json(RUN_ROOT / "control" / "rfc_mapping.json")["cases"]
    reverse_cells = {
        (info["task_id"], info["cell_id"]): case_id
        for case_id, info in mapping.items()
    }
    cases = {}
    for task_dir in sorted((RUN_ROOT / "tasks").iterdir()):
        if not task_dir.is_dir():
            continue
        task_id = task_dir.name
        out_root = task_dir / "out"
        if not out_root.is_dir():
            continue
        for cid in sorted((out_root / "cells").iterdir()):
            if not cid.is_dir():
                continue
            case_id = reverse_cells[(task_id, cid.name)]
            info = mapping[case_id]
            raw_path = cid / "raw" / "stdout.jsonl"
            text = raw_path.read_text(encoding="utf-8", errors="replace") \
                if raw_path.is_file() else ""
            events = 0
            commands = []
            for line in text.splitlines():
                if not line.strip():
                    continue
                events += 1
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                item = obj.get("item")
                if isinstance(item, dict) \
                        and item.get("type") == "command_execution":
                    cmd = item.get("command")
                    if isinstance(cmd, str):
                        commands.append(cmd)
            lowered = text.lower()
            marker_counts = {
                marker: lowered.count(marker.lower())
                for marker in MARKERS
            }
            command_marker_counts = {
                marker: sum(
                    1 for cmd in commands
                    if marker.lower() in cmd.lower())
                for marker in MARKERS
            }
            cases[case_id] = {
                "case_id": case_id,
                "task_id": task_id,
                "arm": info["arm"],
                "cell_id": cid.name,
                "event_count": events,
                "command_count": len(commands),
                "marker_counts_in_stdout": marker_counts,
                "marker_counts_in_commands": command_marker_counts,
                "any_marker_in_stdout": any(marker_counts.values()),
                "any_marker_in_commands": any(command_marker_counts.values()),
                "commands_sha256": None,
            }
    out = {
        "schema_version": 1,
        "kind": "RFCDevPilotUsageAudit",
        "note": (
            "Auxiliary diagnostic only: markers are CKRS-CLI/skill path "
            "signals, not a pre-registered gate."
        ),
        "ckrs_cells_with_command_marker": sum(
            1 for row in cases.values()
            if row["arm"] == "ckrs" and row["any_marker_in_commands"]),
        "native_cells_with_command_marker": sum(
            1 for row in cases.values()
            if row["arm"] == "native" and row["any_marker_in_commands"]),
        "ckrs_cells_with_any_marker": sum(
            1 for row in cases.values()
            if row["arm"] == "ckrs" and row["any_marker_in_stdout"]),
        "native_cells_with_any_marker": sum(
            1 for row in cases.values()
            if row["arm"] == "native" and row["any_marker_in_stdout"]),
        "cases": cases,
    }
    (RUN_ROOT / "usage-audit.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps({
        "ckrs_cells_with_command_marker": out[
            "ckrs_cells_with_command_marker"],
        "native_cells_with_command_marker": out[
            "native_cells_with_command_marker"],
        "ckrs_cells_with_any_marker": out["ckrs_cells_with_any_marker"],
        "native_cells_with_any_marker": out["native_cells_with_any_marker"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
