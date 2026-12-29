#!/usr/bin/env python3
"""Build additive P1 AES plugin-dist, deterministic ZIP and pin.

Historical r23 and earlier release ZIPs/tags/pins are never overwritten.  The
current-delivery pin is advanced additively (r23-delivery-pin.json is the
existing current pin consumed by tests; its historical target ZIP stays on
disk untouched), and a separate p1-delivery-pin.json is written.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.1.2"
BUILD_REVISION = "p1-20261228"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
ZIP_REL = f"release/aes-{VERSION}-{BUILD_REVISION}-plugin.zip"
PLUGIN = ROOT / "plugin-dist/aes"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _copy_clean(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)

    def ignore(_d, names):
        return [n for n in names if n in ("__pycache__", ".pytest_cache")
                or n.endswith((".pyc", ".pyo"))]

    shutil.copytree(src, dst, ignore=ignore)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sync_plugin_dist() -> None:
    PLUGIN.mkdir(parents=True, exist_ok=True)
    runtime = PLUGIN / "runtime"
    for sub in ("src/aes", "core", "AMBP", "scripts"):
        src = ROOT / sub
        dst = runtime / sub
        if src.is_dir():
            _copy_clean(src, dst)
    if (ROOT / "bootstrap").is_dir():
        _copy_clean(ROOT / "bootstrap", runtime / "bootstrap")
    _copy_clean(ROOT / "scripts", PLUGIN / "scripts")
    shutil.copyfile(ROOT / "README.md", PLUGIN / "README.md")
    shutil.copyfile(ROOT / "GLOSSARY.md", PLUGIN / "GLOSSARY.md")
    for rel in ("core/release-pin.json", "core/ledger-pin.json",
                "core/r23-delivery-pin.json", "core/p1-delivery-pin.json"):
        p = runtime / rel
        if p.is_file():
            p.unlink()
    meta = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    meta["version"] = VERSION
    meta["buildRevision"] = BUILD_REVISION
    meta["description"] = ("AES — thin native-first control plane for "
                           "PA-ASES × CKRS full inner-chain closure (P1 v3).")
    interface = meta.setdefault("extensions", {}).setdefault(
        "com.openai", {}).setdefault("interface", {})
    interface["displayName"] = "AES_1.1"
    interface["longDescription"] = (
        "AES 1.1.2 P1 private-enough v3: touch-surface fail-up, four gates, "
        "residual ledger, release facts, acceptance split, AMBP r23. Local "
        "evidence is TEST_ENV_ONLY; host_authenticity_verified=false.")
    _write(PLUGIN / "plugin.json",
           json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    dot_meta = {
        "interface": interface, "name": "aes", "version": VERSION,
        "description": meta["description"], "author": {"name": "AES Owner"},
        "keywords": meta.get("keywords", []), "skills": "./skills",
        "extensions": {"com.openai": {"interface": {"displayName": "AES_1.1"}}},
        "buildRevision": BUILD_REVISION,
    }
    _write(PLUGIN / ".codex-plugin/plugin.json",
           json.dumps(dot_meta, ensure_ascii=False, indent=2) + "\n")


def build_zip() -> dict:
    members = []
    for p in PLUGIN.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(PLUGIN)
        if any(part in ("__pycache__", ".pytest_cache", ".git") for part in rel.parts):
            continue
        if p.suffix.lower() in (".pyc", ".pyo"):
            continue
        members.append((rel.as_posix(), p))
    members.sort(key=lambda item: item[0].lower())
    zip_path = ROOT / ZIP_REL
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel, p in members:
            info = zipfile.ZipInfo("aes/" + rel, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            info.create_system = 0
            zf.writestr(info, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED,
                        compresslevel=9)
    tree = hashlib.sha256()
    for rel, p in sorted(members):
        tree.update(rel.encode("utf-8"))
        tree.update(b"\0")
        tree.update(_sha(p).encode("ascii"))
        tree.update(b"\n")
    return {
        "version": VERSION, "build_revision": BUILD_REVISION,
        "plugin_tree_sha256": tree.hexdigest(),
        "release_zip": ZIP_REL, "zip_sha256": _sha(zip_path),
        "zip_bytes": zip_path.stat().st_size, "file_count": len(members),
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "formal_qualification": False, "production_release": False,
    }


def main() -> int:
    sync_plugin_dist()
    pin = build_zip()
    p1 = {"schema_version": 1, "kind": "AES_P1_DELIVERY_PIN", **pin}
    _write(ROOT / "core/p1-delivery-pin.json",
           json.dumps(p1, ensure_ascii=False, indent=2) + "\n")
    # Current-delivery pin consumed by existing tooling/tests (additive bump;
    # the historical r23 ZIP/file bytes remain untouched on disk).
    r23 = {"schema_version": 1, "kind": "AES_R23_DELIVERY_PIN", **pin,
           "note": "advanced additively to P1 build; historical r23 zip bytes preserved"}
    _write(ROOT / "core/r23-delivery-pin.json",
           json.dumps(r23, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"ok": True, "pin": pin}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
