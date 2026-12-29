#!/usr/bin/env python3
"""One-shot scheduler target for T11/T12 watcher heartbeat (exits after one tick)."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from standing_watch import record_tick  # noqa: E402

WS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WS / "AES/src"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scheduled-for", required=True)
    ap.add_argument("--task-id", default="AES-Card21-T11T12-Watch")
    ap.add_argument("--mechanism", default="ONE_SHOT_TIMED_PROCESS")
    ap.add_argument("--wait", action="store_true",
                    help="sleep until scheduled-for then tick (used by one-shot fallback)")
    args = ap.parse_args()
    if args.wait:
        from datetime import datetime, timezone
        target = datetime.fromisoformat(args.scheduled_for.replace("Z", "+00:00"))
        delay = (target - datetime.now(timezone.utc)).total_seconds()
        if delay > 0:
            time.sleep(min(delay, 120))
    try:
        from aes import full_scope
        actual_subject, _count = full_scope._subject_from_root(WS / "AES")
    except Exception:
        actual_subject = "UNAVAILABLE"
    res = record_tick(
        scheduled_for=args.scheduled_for,
        task_id=args.task_id,
        mechanism=args.mechanism,
        subject_digest=actual_subject,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
