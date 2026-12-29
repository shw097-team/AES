#!/usr/bin/env python3
"""Read-only installed-surface fingerprint and drift disclosure."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"
OUT = ROOM / "evidence" / "install"
sys.path.insert(0, str(AES / "src"))

from aes.p2 import installed as inst  # noqa: E402


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pin = json.loads(
        (AES / "core" / "p2-delivery-pin.json").read_text(encoding="utf-8")
    )
    cache_aes = Path(
        r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v112-20261226\aes\1.1.2"
    )
    seat2 = WS / "fleet/seat2-claude-code/mount/aes-stable-1.1.2/aes"
    cache_info = None
    if cache_aes.is_dir():
        mapping = inst.installed_tree_mapping(cache_aes)
        meta = json.loads(
            (cache_aes / "plugin.json").read_text(encoding="utf-8-sig")
        )
        cache_info = {
            "path": str(cache_aes),
            "exists": True,
            "file_count": len(mapping),
            "tree_sha256": inst.tree_digest_files(mapping),
            "version": meta.get("version"),
            "build_revision": meta.get("buildRevision"),
            "matches_workspace_pin": (
                inst.tree_digest_files(mapping) == pin.get("plugin_tree_sha256")
                and len(mapping) == pin.get("file_count")
                and str(meta.get("buildRevision")) == str(pin.get("build_revision"))
            ),
        }
    seat2_info = None
    if seat2.is_dir():
        mapping = inst.installed_tree_mapping(seat2)
        meta = json.loads(
            (seat2 / "plugin.json").read_text(encoding="utf-8-sig")
        )
        seat2_info = {
            "path": str(seat2.relative_to(WS).as_posix()),
            "exists": True,
            "file_count": len(mapping),
            "tree_sha256": inst.tree_digest_files(mapping),
            "version": meta.get("version"),
            "build_revision": meta.get("buildRevision"),
            "matches_workspace_pin": (
                inst.tree_digest_files(mapping) == pin.get("plugin_tree_sha256")
                and len(mapping) == pin.get("file_count")
                and str(meta.get("buildRevision")) == str(pin.get("build_revision"))
            ),
        }
    disposition = inst.three_site_version_disposition(WS, AES)
    out = {
        "schema_version": 1,
        "kind": "AES_CB01_INSTALL_DISPOSITION",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ticket": "AES-CB01-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "workspace_pin": {
            "build_revision": pin.get("build_revision"),
            "file_count": pin.get("file_count"),
            "plugin_tree_sha256": pin.get("plugin_tree_sha256"),
            "release_zip": pin.get("release_zip"),
            "zip_sha256": pin.get("zip_sha256"),
        },
        "installed_refresh_executed": False,
        "installed_refresh_status": "NOT_RUN_IN_THIS_TICKET",
        "codex_cache_aes": cache_info,
        "seat2_stable_mount": seat2_info,
        "vm_muse": disposition["sites"]["vm_muse"],
        "parity_claimed": False,
        "drift_disclosed": True,
        "disposition": disposition,
        "note": (
            "No installed cache/mount was refreshed by this ticket. Workspace "
            "build is p2-20261229-cb01; observed installed copies remain at "
            "their prior build revisions and are explicitly disclosed as drift."
        ),
    }
    out["receipt_digest"] = hashlib.sha256(
        json.dumps(
            out, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()
    (OUT / "INSTALL-DISPOSITION.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    (OUT / "INSTALL-REFRESH-NOT-RUN.txt").write_text(
        "installed_refresh_executed=false\n"
        "reason=CB01 local baseline patch; existing install/cache flow not triggered by this ticket\n"
        "claim_ceiling=TEST_ENV_ONLY\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
