#!/usr/bin/env python3
"""Extract the sealed CB01 ZIP and verify pin/tree/zip/readback equality."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"
OUT = ROOM / "evidence" / "seal"
sys.path.insert(0, str(AES / "src"))

from aes.p2 import installed as inst  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pin_doc = json.loads(
        (AES / "core" / "p2-delivery-pin.json").read_text(encoding="utf-8")
    )
    zip_path = AES / pin_doc["release_zip"]
    extract_root = OUT / "_extract"
    if extract_root.exists():
        shutil.rmtree(extract_root)
    extract_root.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as zf:
        bad = zf.testzip()
        if bad is not None:
            raise SystemExit("ZIP_CRC_BAD:" + bad)
        zf.extractall(extract_root)
    zip_mapping = inst.zip_tree_mapping(zip_path)
    zip_tree = inst.tree_digest_files(zip_mapping)
    extracted_root = extract_root / "aes"
    extracted_mapping = inst.installed_tree_mapping(extracted_root)
    extracted_tree = inst.tree_digest_files(extracted_mapping)
    plugin_dist_mapping = inst.installed_tree_mapping(AES / "plugin-dist" / "aes")
    plugin_dist_tree = inst.tree_digest_files(plugin_dist_mapping)
    pj = json.loads(
        (extracted_root / "plugin.json").read_text(encoding="utf-8-sig")
    )
    checks = {
        "zip_sha256_matches_pin": sha(zip_path) == pin_doc.get("zip_sha256"),
        "zip_bytes_matches_pin": zip_path.stat().st_size == pin_doc.get("zip_bytes"),
        "zip_tree_matches_pin": zip_tree == pin_doc.get("plugin_tree_sha256"),
        "extracted_tree_matches_pin": extracted_tree == pin_doc.get("plugin_tree_sha256"),
        "plugin_dist_tree_matches_pin": plugin_dist_tree == pin_doc.get("plugin_tree_sha256"),
        "zip_file_count_matches_pin": len(zip_mapping) == pin_doc.get("file_count"),
        "extracted_file_count_matches_pin": len(extracted_mapping) == pin_doc.get("file_count"),
        "version_matches_pin": str(pj.get("version")) == str(pin_doc.get("version")),
        "build_revision_matches_pin": str(pj.get("buildRevision")) == str(pin_doc.get("build_revision")),
        "zip_and_extracted_mappings_equal": zip_mapping == extracted_mapping,
    }
    result = {
        "schema_version": 1,
        "kind": "AES_CB01_SEALED_READBACK",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ticket": "AES-CB01-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "release_zip": pin_doc["release_zip"],
        "zip_sha256": sha(zip_path),
        "zip_bytes": zip_path.stat().st_size,
        "zip_tree_sha256": zip_tree,
        "extracted_tree_sha256": extracted_tree,
        "plugin_dist_tree_sha256": plugin_dist_tree,
        "expected_tree_sha256": pin_doc.get("plugin_tree_sha256"),
        "file_count": len(extracted_mapping),
        "expected_file_count": pin_doc.get("file_count"),
        "version": pj.get("version"),
        "build_revision": pj.get("buildRevision"),
        "checks": checks,
        "ok": all(checks.values()),
        "readback_method": "fresh extraction of sealed ZIP into temporary evidence dir; tree recomputed from bytes; plugin-dist tree and pin recomputed",
    }
    result["readback_digest"] = hashlib.sha256(
        json.dumps(
            result, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()
    (OUT / "LOCAL-SEALED-READBACK.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    shutil.rmtree(extract_root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
