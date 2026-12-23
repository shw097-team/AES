#!/usr/bin/env python3
"""Build deterministic delivery manifest and SHA256SUMS for the research package."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELIVERY = ROOT / "delivery"
DELIVERY.mkdir(parents=True, exist_ok=True)
EXCLUDE = {
    "delivery/delivery-manifest.json",
    "delivery/SHA256SUMS.txt",
    "delivery/remote-readback.json",
    "delivery/readback-verification.json",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    files = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel in EXCLUDE:
            continue
        files.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha(p)})
    manifest = {
        "schema_version": 1,
        "kind": "AES_V1_AMBP_DELIVERY_MANIFEST",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "root_ref": ".",
        "excluded_dynamic_files": sorted(EXCLUDE),
        "file_count": len(files),
        "total_bytes": sum(x["bytes"] for x in files),
        "files": files,
    }
    mp = DELIVERY / "delivery-manifest.json"
    mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sums = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel in ("delivery/SHA256SUMS.txt", "delivery/remote-readback.json"):
            continue
        sums.append(f"{sha(p)}  {rel}")
    (DELIVERY / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    print(json.dumps({"file_count": len(files), "total_bytes": manifest["total_bytes"],
                      "manifest": str(mp), "sha_entries": len(sums)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
