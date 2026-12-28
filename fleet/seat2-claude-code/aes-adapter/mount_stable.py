#!/usr/bin/env python3
"""Extract the sealed AES 1.1.2 stable bundle into the seat-local mount.

Stdlib only.  Reads ``pins.json`` (single source of truth), verifies every
source ZIP sha256, extracts bytes verbatim with ``zipfile`` (never touches the
global Codex plugin cache), then re-computes each component tree's canonical
sha256 with the exact algorithm used by
``research/ckrs-0.9.0-aes-fullstack-promotion-2026-12-26/scripts/install_codex_aes112.py``:

    mapping = {relative POSIX path -> sha256(raw file bytes)}
    digest  = sha256(json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode())

Fail closed: any zip hash mismatch, unsafe member path, file count mismatch or
tree hash mismatch exits non-zero and reports the failure as JSON.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ADAPTER_DIR = Path(__file__).resolve().parent
SEAT_ROOT = ADAPTER_DIR.parent
PINS_PATH = ADAPTER_DIR / "pins.json"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_mapping(root: Path) -> dict[str, str]:
    """Mapping relative POSIX path -> sha256(raw bytes) for every file."""
    return {
        f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in sorted(root.rglob("*"))
        if f.is_file()
    }


def canonical_tree_hash(mapping: dict[str, str]) -> str:
    payload = json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def load_pins() -> dict:
    return json.loads(PINS_PATH.read_text(encoding="utf-8"))


def resolve_bundle_dir(pins: dict) -> Path:
    bundle = pins["source_bundle"]
    workspace = SEAT_ROOT.parents[1]
    candidate = (workspace / bundle["relative_to_workspace"]).resolve()
    if candidate.is_dir():
        return candidate
    fallback = Path(bundle["absolute_reference"])
    if fallback.is_dir():
        return fallback
    raise SystemExit(f"stable bundle directory not found: {candidate} / {fallback}")


def _safe_member_target(member_name: str, component: dict, mount_root: Path) -> Path:
    """Map a zip member name to a target path inside mount_root, fail closed."""
    if not member_name or member_name.startswith("/") or "\\" in member_name:
        raise ValueError(f"unsafe member name: {member_name!r}")
    parts = PurePosixPath(member_name).parts
    if any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"unsafe member path component: {member_name!r}")
    if ":" in parts[0]:
        raise ValueError(f"drive-qualified member: {member_name!r}")
    if component["zip_layout"] == "top_dir":
        if parts[0] != component["name"]:
            raise ValueError(
                f"unexpected top dir {parts[0]!r} (expected {component['name']!r}) in {member_name!r}"
            )
        rel_parts = parts
    elif component["zip_layout"] == "flat":
        rel_parts = (component["name"],) + parts
    else:
        raise ValueError(f"unknown zip_layout: {component['zip_layout']!r}")
    target = mount_root.joinpath(*rel_parts)
    resolved_root = mount_root.resolve()
    resolved_target = target.resolve()
    if resolved_root != resolved_target and resolved_root not in resolved_target.parents:
        raise ValueError(f"target escapes mount root: {target}")
    return target


def extract_component(pins: dict, component: dict, bundle_dir: Path, mount_root: Path) -> dict:
    zip_path = bundle_dir / component["source_zip"]
    if not zip_path.is_file():
        return {"component": component["name"], "ok": False, "error": f"source zip missing: {zip_path}"}
    zip_sha = _sha256_file(zip_path)
    if zip_sha != component["source_zip_sha256"]:
        return {
            "component": component["name"],
            "ok": False,
            "error": "source_zip_sha256 mismatch",
            "expected_source_zip_sha256": component["source_zip_sha256"],
            "observed_source_zip_sha256": zip_sha,
        }
    extracted = 0
    try:
        with zipfile.ZipFile(zip_path) as zf:
            infos = [i for i in zf.infolist() if not i.is_dir()]
            for info in infos:
                target = _safe_member_target(info.filename, component, mount_root)
                data = zf.read(info)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                extracted += 1
    except Exception as exc:  # noqa: BLE001
        return {"component": component["name"], "ok": False, "error": f"extract failed: {type(exc).__name__}: {exc}"}
    comp_root = mount_root / component["mount_relpath"]
    mapping = tree_mapping(comp_root) if comp_root.is_dir() else {}
    digest = canonical_tree_hash(mapping)
    ok = (
        extracted == component["files"]
        and len(mapping) == component["files"]
        and digest == component["tree_canonical_sha256"]
    )
    return {
        "component": component["name"],
        "ok": ok,
        "version": component["version"],
        "source_zip": component["source_zip"],
        "source_zip_sha256": zip_sha,
        "extracted_files": extracted,
        "files": len(mapping),
        "expected_files": component["files"],
        "tree_canonical_sha256": digest,
        "expected_tree_canonical_sha256": component["tree_canonical_sha256"],
        "mount_path": str(comp_root),
    }


def check_existing_mount(pins: dict, mount_root: Path) -> dict:
    """Verify mount layout without touching anything."""
    if not mount_root.is_dir():
        return {"ok": False, "status": "MOUNT_ABSENT", "components": []}
    rows = []
    ok = True
    expected_dirs = {c["name"] for c in pins["components"]}
    top_entries = sorted(p.name for p in mount_root.iterdir())
    unexpected_top = [n for n in top_entries if n not in expected_dirs]
    for comp in pins["components"]:
        comp_root = mount_root / comp["mount_relpath"]
        mapping = tree_mapping(comp_root) if comp_root.is_dir() else {}
        digest = canonical_tree_hash(mapping)
        match = (
            len(mapping) == comp["files"]
            and digest == comp["tree_canonical_sha256"]
            and comp_root.is_dir()
        )
        ok = ok and match
        rows.append(
            {
                "component": comp["name"],
                "ok": match,
                "files": len(mapping),
                "expected_files": comp["files"],
                "tree_canonical_sha256": digest,
                "expected_tree_canonical_sha256": comp["tree_canonical_sha256"],
                "mount_path": str(comp_root),
            }
        )
    if unexpected_top:
        ok = False
    return {
        "ok": ok,
        "status": "EXISTING_MOUNT_VERIFIED" if ok else "EXISTING_MOUNT_MISMATCH",
        "unexpected_top_level_entries": unexpected_top,
        "components": rows,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Extract the sealed AES 1.1.2 stable bundle into the seat-local mount.")
    ap.add_argument("--dry-run", action="store_true", help="only verify existing mount; never extract")
    ap.add_argument("--force", action="store_true", help="re-extract components even when the mount already verifies")
    args = ap.parse_args(argv)

    pins = load_pins()
    bundle_dir = resolve_bundle_dir(pins)
    mount_root = SEAT_ROOT / pins["mount"]["root_relative_to_seat"]

    existing = check_existing_mount(pins, mount_root)
    if existing["ok"] and not args.force:
        out = {
            "schema_version": 1,
            "kind": "AES_STABLE_MOUNT_EXTRACT",
            "created_at_utc": _utc_now(),
            "action": "ALREADY_MOUNTED_VERIFIED",
            "mount_root": str(mount_root),
            "source_bundle": str(bundle_dir),
            "ok": True,
            "components": existing["components"],
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    if args.dry_run:
        out = {
            "schema_version": 1,
            "kind": "AES_STABLE_MOUNT_EXTRACT",
            "created_at_utc": _utc_now(),
            "action": "DRY_RUN",
            "mount_root": str(mount_root),
            "ok": False,
            "existing": existing,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 1

    mount_root.mkdir(parents=True, exist_ok=True)
    rows = []
    ok = True
    for comp in pins["components"]:
        row = extract_component(pins, comp, bundle_dir, mount_root)
        rows.append(row)
        ok = ok and bool(row["ok"])

    # Final full re-verification of the mount layout (catches stray top-level files).
    final = check_existing_mount(pins, mount_root)
    ok = ok and final["ok"]
    out = {
        "schema_version": 1,
        "kind": "AES_STABLE_MOUNT_EXTRACT",
        "created_at_utc": _utc_now(),
        "action": "EXTRACTED",
        "mount_root": str(mount_root),
        "source_bundle": str(bundle_dir),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "ok": ok,
        "components": rows,
        "unexpected_top_level_entries": final.get("unexpected_top_level_entries", []),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
