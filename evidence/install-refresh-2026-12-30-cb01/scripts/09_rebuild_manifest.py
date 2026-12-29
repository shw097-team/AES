"""Ticket 60: rebuild RAW-RECEIPTS-MANIFEST.json after all logs are closed and verify it."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOM, read_json, sha256_file, utc_now, write_json  # noqa: E402


def main() -> int:
    files = []
    for f in sorted(ROOM.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(ROOM).as_posix()
        if rel == "RAW-RECEIPTS-MANIFEST.json":
            continue
        files.append({"path": rel, "bytes": f.stat().st_size, "sha256": sha256_file(f)})
    manifest = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_RAW_RECEIPTS_MANIFEST",
        "ticket": "AES-INSTALL-REFRESH-2026-12-30-CB01",
        "created_at_utc": utc_now(),
        "file_count": len(files),
        "files": files,
    }
    write_json(ROOM / "RAW-RECEIPTS-MANIFEST.json", manifest)
    # verify every entry against disk
    disk = read_json(ROOM / "RAW-RECEIPTS-MANIFEST.json")
    bad = []
    for row in disk["files"]:
        p = ROOM / row["path"]
        if (not p.is_file()) or p.stat().st_size != row["bytes"] or sha256_file(p) != row["sha256"]:
            bad.append(row["path"])
    print(f"MANIFEST files={disk['file_count']} mismatch={len(bad)}")
    if bad:
        print("BAD=" + ",".join(bad[:20]))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
