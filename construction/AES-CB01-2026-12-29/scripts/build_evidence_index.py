#!/usr/bin/env python3
"""Hash the CB01 evidence set into a stable reviewer/closeout index."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    patterns = [
        "GOAL.md", "PLAN.md", "TASKS.tsv", "TASK-LIST.md", "LOOP-LOG.md",
        "HANDOFF.md", "CLOSEOUT-REPORT.md", "OWNER-TICKET-CARD48*.md",
        "NINE-DIM-BASELINE.md", "SOURCE-RECONCILIATION.tsv",
        "DESIGN-THREE-QUESTIONS.md", "MAKER-QUEUE-REGISTRATION.*",
        "CARD21-RECONCILIATION.json", "BASELINE-PATCH-GATE-PLAN.json",
        "evidence/**/*",
        "work-orders/**/WORK-ORDER.json",
        "work-orders/**/circuit-breaker/state.json",
        "work-orders/**/circuit-breaker/trip-events/*.json",
        "work-orders/**/circuit-breaker/evidence/*.json",
        "work-orders/**/circuit-breaker/admissions/*.json",
    ]
    files: set[Path] = set()
    for pat in patterns:
        for p in ROOM.glob(pat):
            if p.is_file() and "__pycache__" not in p.parts:
                files.add(p)
    extra = [
        AES / "evidence/p2/CB01-CLOSURE.json",
        AES / "evidence/p2/CB01-FREEZE-VERIFY.json",
        AES / "evidence/p2/CB01-FREEZE-SELF-CHECK.json",
        WS / "CURRENT-STATUS.json",
    ]
    files.update(p for p in extra if p.is_file())
    rows = []
    for p in sorted(files, key=lambda x: str(x).lower()):
        rows.append({
            "path": p.relative_to(WS).as_posix(),
            "bytes": p.stat().st_size,
            "sha256": sha(p),
        })
    doc = {
        "schema_version": 1,
        "kind": "AES_CB01_EVIDENCE_INDEX",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ticket": "AES-CB01-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "file_count": len(rows),
        "files": rows,
    }
    (ROOM / "EVIDENCE-INDEX.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    lines = [
        "# EVIDENCE INDEX｜AES-CB01-2026-12-29",
        "",
        f"- files: {len(rows)}",
        "- claim ceiling: `TEST_ENV_ONLY`",
        "",
        "| path | bytes | sha256 |",
        "|---|---:|---|",
    ]
    for row in rows:
        lines.append(f"| `{row['path']}` | {row['bytes']} | `{row['sha256']}` |")
    (ROOM / "EVIDENCE-INDEX.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({"ok": True, "files": len(rows)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
