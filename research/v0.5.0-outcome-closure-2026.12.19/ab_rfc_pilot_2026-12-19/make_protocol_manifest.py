from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: make_protocol_manifest.py <protocol-dir>")
    root = Path(sys.argv[1]).resolve()
    files = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel == "protocol-manifest.json":
            continue
        if "__pycache__" in rel.split("/"):
            continue
        files[rel] = sha256_file(path)
    manifest = {
        "schema_version": 1,
        "kind": "RFCDevPilotProtocolManifest",
        "frozen_at": datetime.now(timezone.utc).isoformat(),
        "plugin_version": "0.5.0",
        "files": files,
    }
    (root / "protocol-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    print("wrote protocol-manifest.json with", len(files), "files")


if __name__ == "__main__":
    main()
