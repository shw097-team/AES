"""Record post-cutoff concurrent drift without modifying product repos."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
OUT = (
    ROOT
    / "research"
    / "aes-ckrs-loop-rca-2026-12-24"
    / "evidence"
    / "snapshot-boundary.json"
)


def git(repo: Path, *args: str) -> dict:
    proc = subprocess.run(
        ["git", "-C", str(repo), "--no-optional-locks", "--no-pager", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    return {
        "argv": ["git", "-C", str(repo), *args],
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def main() -> int:
    payload = {
        "schema_version": 1,
        "kind": "AES_CKRS_LOOP_RCA_SNAPSHOT_BOUNDARY",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "delivery_snapshot": "T01 mount-and-baseline.json, 2026-12-24 around 01:15Z",
        "session_corpus_cutoff_utc": "2026-12-24T01:33:00Z",
        "note": (
            "A separate active Codex session 01a2a379-81fe-78e3-a254-c21002732e9f "
            "continued modifying AES/AES-CKRS/AES-PA-ASES after the T01 delivery snapshot. "
            "Those changes are in-flight remediation, not evidence that the original v1.0.0 "
            "delivery had already completed independent child upgrades. This RCA freezes "
            "product truth at T01 + T03 cutoff and does not commit product changes."
        ),
        "repos": {
            "AES": {
                "status": git(ROOT / "AES", "status", "--short", "--untracked-files=all"),
                "head": git(ROOT / "AES", "rev-parse", "HEAD"),
            },
            "AES-CKRS": {
                "status": git(ROOT / "AES-CKRS", "status", "--short", "--untracked-files=all"),
                "head": git(ROOT / "AES-CKRS", "rev-parse", "HEAD"),
            },
            "AES-PA-ASES": {
                "status": git(ROOT / "AES-PA-ASES", "status", "--short", "--untracked-files=all"),
                "head": git(ROOT / "AES-PA-ASES", "rev-parse", "HEAD"),
            },
        },
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "captured_at_utc": payload["captured_at_utc"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
