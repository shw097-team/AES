#!/usr/bin/env python3
"""Build shared watcher registry from actual OS task setup/readback."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from standing_watch import build_registry  # noqa: E402

CARD = Path(__file__).resolve().parents[1]


def main() -> int:
    setup = json.loads((CARD / "watcher/TASK-SETUP.json").read_text(encoding="utf-8-sig"))
    doc = build_registry(
        mechanism=setup.get("mechanism") or "WINDOWS_TASK_SCHEDULER_ONE_SHOT",
        task_id=setup["task_name"],
        enabled=bool(setup.get("enabled")),
        scheduler_evidence={
            "ref": "CARD21-B-LEDGER-2026-12-29/watcher/TASK-SETUP.json",
            "query_ref": setup.get("query_path"),
            "task_xml_sha256": setup.get("task_xml_sha256"),
            "state": setup.get("state"),
            "next_run_local": setup.get("next_run_local"),
            "last_task_result": setup.get("last_task_result"),
            "readback_source": "Get-ScheduledTask + schtasks /Query /V /FO LIST",
        },
        interval_s=60,
    )
    # The scheduled-for time is specific to this one-shot evidence task.
    doc["watchers"][0]["first_tick_scheduled_for_utc"] = setup.get("scheduled_for_utc")
    from ledger_lib import write_json
    write_json(CARD / "watcher/WATCHER-REGISTRY.json", doc)
    write_json(Path(__file__).resolve().parents[2] /
               "AES/AMBP/governance/WATCHER-REGISTRY.json", doc)
    print(json.dumps({
        "ok": doc["watchers"][0]["enabled"],
        "task_id": doc["watchers"][0]["task_id"],
        "first_tick_scheduled_for_utc": doc["watchers"][0]["first_tick_scheduled_for_utc"],
        "enabled_readback": doc["watchers"][0]["enabled_readback"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
