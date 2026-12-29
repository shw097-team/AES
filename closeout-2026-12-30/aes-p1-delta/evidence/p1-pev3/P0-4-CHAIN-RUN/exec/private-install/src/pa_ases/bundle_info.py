"""Read-only bundle summary used by the self-update vN+1."""
from __future__ import annotations
from pathlib import Path
from .bundle import validate_bundle


def summary(bundle_dir: Path) -> dict:
    bundle = validate_bundle(Path(bundle_dir))
    return {
        "mission_id": bundle["mission_id"],
        "revision": bundle["revision"],
        "bundle_digest": bundle["bundle_digest"],
        "file_count": len(bundle["files"]),
    }
