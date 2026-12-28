#!/usr/bin/env python3
"""Build MANIFEST.sha256 for the sealed Seat 2 deliverable tree.

Covers every content file under the seat directory, including review/ and
HANDOFF.md. Excludes only MANIFEST.sha256 itself and seal/** (post-seal
evidence receipts such as CONTENT-SEAL.json and REMOTE-READBACK.json), because
those seal receipts record the manifest digest and cannot be self-referential.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

SEAT = Path(__file__).resolve().parents[1]
OUT = SEAT / "MANIFEST.sha256"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    rows: list[str] = []
    for p in sorted(SEAT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(SEAT).as_posix()
        if rel == "MANIFEST.sha256" or rel.startswith("seal/"):
            continue
        rows.append(f"{sha256(p)}  {rel}")
    OUT.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT} with {len(rows)} entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
