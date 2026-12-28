#!/usr/bin/env python3
"""Write first-show MANIFEST.sha256 covering first-show + countersigns."""
from __future__ import annotations

import hashlib
from pathlib import Path

SEAT = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code")
FIRST = SEAT / "first-show-2026-12-28"
COUNTERSIGNS = SEAT / "countersigns"
OUT = FIRST / "MANIFEST.sha256"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    files = []
    for root in (FIRST, COUNTERSIGNS):
        for p in root.rglob("*"):
            if p.is_file() and p.resolve() != OUT.resolve():
                files.append(p)
    lines = []
    for p in sorted(files, key=lambda x: x.relative_to(SEAT).as_posix()):
        rel = p.relative_to(SEAT).as_posix()
        lines.append(f"{sha(p)}  {rel}")
    OUT.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    print(f"wrote {OUT} entries={len(lines)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
