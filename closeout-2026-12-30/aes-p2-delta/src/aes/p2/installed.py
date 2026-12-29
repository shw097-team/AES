"""Installed fingerprint equality, restore helpers and three-site drift disposition."""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any

from ..r21.common import CLAIM_CEILING, canonical_digest, sha256_file


def tree_digest_files(mapping: dict[str, str]) -> str:
    """Case-sensitive release tree digest used by the AES release builders."""
    tree = hashlib.sha256()
    for rel in sorted(mapping):
        tree.update(rel.encode("utf-8"))
        tree.update(b"\0")
        tree.update(mapping[rel].encode("ascii"))
        tree.update(b"\n")
    return tree.hexdigest()


def zip_tree_mapping(zip_path: str | Path, *, strip_prefix: str = "aes/") -> dict[str, str]:
    zp = Path(zip_path)
    out: dict[str, str] = {}
    with zipfile.ZipFile(zp) as zf:
        bad = zf.testzip()
        if bad:
            raise ValueError("ZIP_CRC_BAD:" + str(bad))
        for info in zf.infolist():
            if info.is_dir():
                continue
            name = info.filename
            rel = name[len(strip_prefix):] if name.startswith(strip_prefix) else name
            out[rel] = hashlib.sha256(zf.read(name)).hexdigest()
    return out


def installed_tree_mapping(plugin_root: str | Path) -> dict[str, str]:
    rootp = Path(plugin_root)
    out: dict[str, str] = {}
    for p in sorted(rootp.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(rootp).as_posix()
        if any(part in ("__pycache__", ".pytest_cache", ".git") for part in p.parts):
            continue
        if p.suffix in (".pyc", ".pyo"):
            continue
        out[rel] = sha256_file(p)
    return out


def verify_installed_tree(plugin_root: str | Path, pin: dict[str, Any]) -> dict[str, Any]:
    mapping = installed_tree_mapping(plugin_root)
    digest = tree_digest_files(mapping)
    errors: list[str] = []
    if digest != pin.get("plugin_tree_sha256"):
        errors.append("INSTALLED_PLUGIN_TREE_MISMATCH")
    if len(mapping) != pin.get("file_count"):
        errors.append("INSTALLED_FILE_COUNT_MISMATCH")
    pj = Path(plugin_root) / "plugin.json"
    meta = {}
    if pj.is_file():
        meta = json.loads(pj.read_text(encoding="utf-8-sig"))
    if str(meta.get("version")) != str(pin.get("version")):
        errors.append("INSTALLED_VERSION_MISMATCH")
    if str(meta.get("buildRevision")) != str(pin.get("build_revision")):
        errors.append("INSTALLED_BUILD_REVISION_MISMATCH")
    out = {
        "schema_version": 1,
        "kind": "AES_P2_INSTALLED_TREE_VERIFY",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "installed_tree_sha256": digest,
        "expected_tree_sha256": pin.get("plugin_tree_sha256"),
        "file_count": len(mapping),
        "expected_file_count": pin.get("file_count"),
        "version": meta.get("version"),
        "build_revision": meta.get("buildRevision"),
        "claim_ceiling": CLAIM_CEILING,
    }
    out["receipt_digest"] = canonical_digest(out)
    return out


def three_site_version_disposition(workspace: str | Path, aes_root: str | Path) -> dict[str, Any]:
    ws = Path(workspace).resolve()
    aes = Path(aes_root).resolve()
    rev = json.loads((aes / "core/r23-revision.json").read_text(encoding="utf-8"))
    p2pin_path = aes / "core/p2-delivery-pin.json"
    p2pin = json.loads(p2pin_path.read_text(encoding="utf-8")) if p2pin_path.is_file() else {}
    seat2_pj = ws / "fleet/seat2-claude-code/mount/aes-stable-1.1.2/aes/plugin.json"
    seat2 = {}
    if seat2_pj.is_file():
        s = json.loads(seat2_pj.read_text(encoding="utf-8"))
        seat2 = {"version": s.get("version"), "build_revision": s.get("buildRevision"),
                 "source": seat2_pj.relative_to(ws).as_posix()}
    # VM Muse is a remote site and is not reachable without an Owner-provided
    # remote channel; never claim parity without readback.
    vm_muse = {
        "status": "UNREACHABLE_UNVERIFIED",
        "version": None, "build_revision": None,
        "reason": "no authorized remote channel/readback in this private local run",
    }
    pc_version = p2pin.get("version") or rev.get("carried_product_version")
    pc_build = p2pin.get("build_revision") or rev.get("revision")
    drift = []
    if seat2 and (seat2.get("build_revision") != pc_build or str(seat2.get("version")) != str(pc_version)):
        drift.append({
            "site": "seat2_stable_mount",
            "observed": seat2,
            "expected_pc": {"version": pc_version, "build_revision": pc_build},
            "disposition": "DRIFT_RECORDED_NOT_SILENTLY_UPDATED",
            "action": "owner-authorized mount refresh required before claiming parity",
        })
    drift.append({
        "site": "vm_muse",
        "observed": vm_muse,
        "expected_pc": {"version": pc_version, "build_revision": pc_build},
        "disposition": "UNVERIFIED_REMOTE_SITE",
        "action": "event-driven recheck when an authorized remote channel exists",
    })
    out = {
        "schema_version": 1,
        "kind": "AES_P2_THREE_SITE_VERSION_DISPOSITION",
        "sites": {
            "pc_workspace": {"version": pc_version, "build_revision": pc_build,
                             "source": str(p2pin_path.relative_to(aes).as_posix())
                             if p2pin_path.is_file() else "core/r23-revision.json"},
            "seat2_stable_mount": seat2 or {"status": "NOT_FOUND"},
            "vm_muse": vm_muse,
        },
        "all_three_same_version": False,
        "parity_claimed": False,
        "drift": drift,
        "disposition": "LOCAL_AND_SEAT2_PINNED_REMOTE_UNVERIFIED_NO_PARITY_CLAIM",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = canonical_digest(out)
    return out


__all__ = [
    "installed_tree_mapping", "three_site_version_disposition",
    "tree_digest_files", "verify_installed_tree", "zip_tree_mapping",
]
