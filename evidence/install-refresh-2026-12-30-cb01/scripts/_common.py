"""Shared helpers for ticket 60 (AES install refresh to cb01). Stdlib only."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
ROOM = WS / "evidence" / "install-refresh-2026-12-30-cb01"
CACHE = Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v112-20261226")
STAGING = WS / "codex-local-plugins" / "fullstack-v112-20261226"
MOUNT = WS / "fleet" / "seat2-claude-code" / "mount" / "aes-stable-1.1.2"
SEAT2 = WS / "fleet" / "seat2-claude-code"
PINS = SEAT2 / "aes-adapter" / "pins.json"
CONFIG = Path(r"C:\Users\user\.codex\config.toml")
ZIP_CB01 = WS / "AES" / "release" / "aes-1.1.2-p2-20261229-cb01-plugin.zip"

CLAIM_CEILING = "TEST_ENV_ONLY"
HOST_AUTHENTICITY_VERIFIED = False

CB01 = {
    "name": "aes",
    "version": "1.1.2",
    "build_revision": "p2-20261229-cb01",
    "files": 911,
    "sealed_tree_sha256": "5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6",
    "zip_sha256": "77036bef70549846a2c599da952fec54b3cf3a3d8ee50ead978992011e621119",
    "zip_bytes": 6786255,
    "zip_relpath": "AES/release/aes-1.1.2-p2-20261229-cb01-plugin.zip",
}

# Existing pins for the other three components (from CURRENT-STATUS.json / card 28 pins).
OTHER_PINS = [
    {
        "name": "ckrs", "version": "0.9.0", "build_revision": "p1-20261228",
        "files": 59, "tree_digest_files": "656278032f96737084e482d6beb7125b9865e663371d252d5a2c99f9d0c32ed3",
        "canonical_tree_sha256": "a9f208eeece0cf5dd06f19081c8c202fa92bfc0ce55b538649d5aea20ee63fca",
        "zip": "AES-CKRS/releases/p1-20261228/ckrs-0.9.0-skills-plugin.zip",
        "zip_sha256": "58d98e19376e05ddc47d32c02be5b7105b7a91d48418a728d19ee46aebd591f3",
    },
    {
        "name": "pa-ases-blueprint-compiler", "version": "0.6.1", "build_revision": "r23-20261227",
        "files": 62, "tree_digest_files": "dee0b7609436f6887766d2b2b3a7d5e567bc8727538a425a3d9803bb6d4d726a",
        "canonical_tree_sha256": "d5b94f2544d91d169b973a659813732a068042f6e0bffc98fdc4c222f90086fc",
        "zip": "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler-0.6.1-r23-20261227.zip",
        "zip_sha256": "cf7d494ed5fdc88509a2f4aea2a0e87b3edd0f42eece253dab70315174eaf4a8",
    },
    {
        "name": "pa-ases-fde-stack", "version": "0.5.1", "build_revision": "r23-20261227",
        "files": 64, "tree_digest_files": "4ad4f9ba3ad3786e88e442e8511a7a02373ddb5df4f3532f170c5a6ec6022594",
        "canonical_tree_sha256": "43b7d012765d0e5ff984a841d7a7a5f9efb672579d93ef66d4bea2b4f2216c9f",
        "zip": "AES-PA-ASES/plugin-dist/pa-ases-fde-stack-0.5.1-r23-20261227.zip",
        "zip_sha256": "7c7b8f9a2cb2401b3dd5fa7983e114cb218fda91707fff61e096752a54cc29b7",
    },
]

PRE_P2_AES_PIN = {
    "name": "aes", "version": "1.1.2", "build_revision": "p2-20261229", "files": 901,
    "tree_digest_files": "99b3255015e1de47f113c4da814b4fefbdad720c64a69305f021732ea980c74f",
    "canonical_tree_sha256": "d567b3df1005f94605835da2d12ad78102a8d96e3121ac80de40c034ade5d883",
    "zip_relpath": "AES/release/aes-1.1.2-p2-20261229-plugin.zip",
    "zip_sha256": "0ea19c24dbee0d881d888fbdbb94656a85497ab9a6009f7ccb045652408ad5c2",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_mapping(root: Path, *, skip_pycache: bool = False) -> dict[str, str]:
    out: dict[str, str] = {}
    for f in sorted(root.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(root).as_posix()
        if skip_pycache:
            parts = rel.split("/")
            if "__pycache__" in parts or ".pytest_cache" in parts or rel.endswith((".pyc", ".pyo")):
                continue
        out[rel] = sha256_file(f)
    return out


def tree_digest_files(mapping: dict[str, str]) -> str:
    t = hashlib.sha256()
    for rel in sorted(mapping):
        t.update(rel.encode("utf-8"))
        t.update(b"\0")
        t.update(mapping[rel].encode("ascii"))
        t.update(b"\n")
    return t.hexdigest()


def canonical_tree_hash(mapping: dict[str, str]) -> str:
    payload = json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def canonical_digest(obj) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def zip_mapping(zip_path: Path, strip_prefix: str = "aes/") -> dict[str, str]:
    import zipfile
    out: dict[str, str] = {}
    with zipfile.ZipFile(zip_path) as zf:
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


def component_fingerprint(root: Path) -> dict:
    mapping = tree_mapping(root)
    plugin_json = root / "plugin.json"
    meta = read_json(plugin_json) if plugin_json.is_file() else {}
    dot_plugin = root / ".codex-plugin" / "plugin.json"
    dot_meta = read_json(dot_plugin) if dot_plugin.is_file() else {}
    return {
        "path": str(root),
        "files": len(mapping),
        "tree_digest_files": tree_digest_files(mapping),
        "canonical_tree_hash": canonical_tree_hash(mapping),
        "plugin_json_name": meta.get("name"),
        "plugin_json_version": meta.get("version"),
        "plugin_json_buildRevision": meta.get("buildRevision"),
        "dot_codex_plugin_buildRevision": dot_meta.get("buildRevision"),
        "has_bytecode_or_cache": any(
            ("__pycache__" in r.split("/")) or r.endswith((".pyc", ".pyo"))
            for r in mapping
        ),
    }


def root_fingerprint(root: Path) -> dict:
    mapping = tree_mapping(root)
    return {
        "root": str(root),
        "total_files": len(mapping),
        "total_bytes": sum(f.stat().st_size for f in root.rglob("*") if f.is_file()),
        "full_file_map_sha256": canonical_tree_hash(mapping),
        "full_tree_digest_files": tree_digest_files(mapping),
    }


def component_dirs(root: Path) -> dict[str, Path]:
    """Map component name+version -> path for cache/mount layouts (name/version or name)."""
    out: dict[str, Path] = {}
    for name in ("aes", "ckrs", "pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        base = root / name
        if not base.is_dir():
            continue
        if name == "aes":
            # cache layout: aes/1.1.2 ; mount layout: aes
            sub = base / "1.1.2"
            out[name] = sub if sub.is_dir() else base
        elif name == "ckrs":
            sub = base / "0.9.0"
            out[name] = sub if sub.is_dir() else base
        elif name == "pa-ases-blueprint-compiler":
            sub = base / "0.6.1"
            out[name] = sub if sub.is_dir() else base
        elif name == "pa-ases-fde-stack":
            sub = base / "0.5.1"
            out[name] = sub if sub.is_dir() else base
    return out
