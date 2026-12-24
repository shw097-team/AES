from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path


WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
CACHE = Path(r"C:\Users\user\.codex\plugins\cache")


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def tree_hashes(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): sha_file(p)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def zip_hashes(path: Path, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    with zipfile.ZipFile(path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            name = info.filename
            if prefix:
                if not name.startswith(prefix):
                    raise ValueError(f"unexpected prefix in {path}: {name}")
                name = name[len(prefix) :]
            out[name] = sha_bytes(zf.read(name if not prefix else prefix + name))
    return out


def compare(expected: dict[str, str], actual: dict[str, str]) -> dict:
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    mismatch = sorted(k for k in set(expected) & set(actual) if expected[k] != actual[k])
    return {
        "ok": not (missing or extra or mismatch),
        "expected_files": len(expected),
        "actual_files": len(actual),
        "missing": missing[:20],
        "missing_count": len(missing),
        "extra": extra[:20],
        "extra_count": len(extra),
        "mismatch": mismatch[:20],
        "mismatch_count": len(mismatch),
    }


def tree_summary(root: Path) -> dict:
    if not root.is_dir():
        return {"exists": False}
    hashes = tree_hashes(root)
    manifest = root / "plugin.json"
    version = None
    name = None
    if manifest.is_file():
        try:
            doc = json.loads(manifest.read_text(encoding="utf-8-sig"))
            version = doc.get("version")
            name = doc.get("name")
        except Exception as exc:  # noqa: BLE001
            version = f"ERROR:{exc}"
    tree_digest = sha_bytes(
        json.dumps(
            [{"path": k, "sha256": hashes[k]} for k in sorted(hashes)],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    )
    return {
        "exists": True,
        "files": len(hashes),
        "plugin_name": name,
        "version": version,
        "tree_sha256": tree_digest,
        "manifest_sha256": hashes.get("plugin.json"),
    }


PLUGINS = {
    "aes": {
        "dir": WS / "AES" / "plugin-dist" / "aes",
        "prefix": "aes/",
        "canonical_zip": WS / "AES" / "release" / "aes-1.0.0-plugin.zip",
        "gpt_zip": WS / "AES" / "gpt-upgrade-2026-12-23-v100" / "aes-1.0.0-plugin.zip",
        "local": [
            WS / "codex-local-plugins" / "fullstack-v100" / "aes",
            WS / "codex-local-plugins" / "current-v100-20261224" / "aes",
        ],
        "cache": [
            CACHE / "aes-current-v100-20261224" / "aes" / "1.0.0",
            CACHE / "aes-fullstack-v100" / "aes" / "1.0.0",
        ],
        "old_cache": [CACHE / "aes-local" / "aes" / "0.11.0"],
    },
    "ckrs": {
        "dir": WS / "AES-CKRS" / "plugin-dist" / "ckrs",
        "prefix": "",
        "canonical_zip": WS / "AES-CKRS" / "releases" / "ckrs-0.7.0-skills-plugin.zip",
        "gpt_zip": WS / "AES" / "gpt-upgrade-2026-12-23-v100" / "ckrs-0.7.0-skills-plugin.zip",
        "local": [
            WS / "codex-local-plugins" / "fullstack-v100" / "ckrs",
            WS / "codex-local-plugins" / "current-v100-20261224" / "ckrs",
        ],
        "cache": [
            CACHE / "aes-current-v100-20261224" / "ckrs" / "0.7.0",
            CACHE / "aes-fullstack-v100" / "ckrs" / "0.7.0",
        ],
        "old_cache": [CACHE / "ckrs-local" / "ckrs" / "0.6.0"],
    },
    "pa-ases-blueprint-compiler": {
        "dir": WS / "AES-PA-ASES" / "plugin-dist" / "pa-ases-blueprint-compiler",
        "prefix": "pa-ases-blueprint-compiler/",
        "canonical_zip": WS / "AES-PA-ASES" / "plugin-dist" / "pa-ases-blueprint-compiler.zip",
        "gpt_zip": WS / "AES" / "gpt-upgrade-2026-12-23-v100" / "pa-ases-blueprint-compiler-0.5.0.zip",
        "local": [
            WS / "codex-local-plugins" / "fullstack-v100" / "pa-ases-blueprint-compiler",
            WS / "codex-local-plugins" / "current-v100-20261224" / "pa-ases-blueprint-compiler",
        ],
        "cache": [
            CACHE / "aes-current-v100-20261224" / "pa-ases-blueprint-compiler" / "0.5.0",
            CACHE / "aes-fullstack-v100" / "pa-ases-blueprint-compiler" / "0.5.0",
        ],
        "old_cache": [CACHE / "pa-ases-aes-local" / "pa-ases-blueprint-compiler" / "0.4.0"],
    },
    "pa-ases-fde-stack": {
        "dir": WS / "AES-PA-ASES" / "plugin-dist" / "pa-ases-fde-stack",
        "prefix": "pa-ases-fde-stack/",
        "canonical_zip": WS / "AES-PA-ASES" / "plugin-dist" / "pa-ases-fde-stack.zip",
        "gpt_zip": WS / "AES" / "gpt-upgrade-2026-12-23-v100" / "pa-ases-fde-stack-0.4.0.zip",
        "local": [
            WS / "codex-local-plugins" / "fullstack-v100" / "pa-ases-fde-stack",
            WS / "codex-local-plugins" / "current-v100-20261224" / "pa-ases-fde-stack",
        ],
        "cache": [
            CACHE / "aes-current-v100-20261224" / "pa-ases-fde-stack" / "0.4.0",
            CACHE / "aes-fullstack-v100" / "pa-ases-fde-stack" / "0.4.0",
        ],
        "old_cache": [CACHE / "pa-ases-aes-local" / "pa-ases-fde-stack" / "0.2.0"],
    },
}


result: dict = {
    "workspace": str(WS),
    "cache": str(CACHE),
    "plugins": {},
}
for name, spec in PLUGINS.items():
    canon = tree_hashes(spec["dir"])
    czip = spec["canonical_zip"]
    gzip = spec["gpt_zip"]
    rec = {
        "canonical_dir": str(spec["dir"]),
        "canonical_dir_summary": tree_summary(spec["dir"]),
        "canonical_zip": str(czip),
        "canonical_zip_bytes": czip.stat().st_size,
        "canonical_zip_sha256": sha_file(czip),
        "canonical_zip_vs_dir": compare(canon, zip_hashes(czip, spec["prefix"])),
        "gpt_zip": str(gzip),
        "gpt_zip_bytes": gzip.stat().st_size,
        "gpt_zip_sha256": sha_file(gzip),
        "gpt_zip_bytes_equal_canonical": gzip.read_bytes() == czip.read_bytes(),
        "local": [],
        "cache": [],
        "old_cache": [],
    }
    for target in spec["local"]:
        rec["local"].append(
            {
                "path": str(target),
                "summary": tree_summary(target),
                "vs_canonical": compare(canon, tree_hashes(target)),
            }
        )
    for target in spec["cache"]:
        rec["cache"].append(
            {
                "path": str(target),
                "summary": tree_summary(target),
                "vs_canonical": compare(canon, tree_hashes(target)),
            }
        )
    for target in spec["old_cache"]:
        rec["old_cache"].append(
            {
                "path": str(target),
                "summary": tree_summary(target),
                "vs_current_canonical": compare(canon, tree_hashes(target)),
            }
        )
    result["plugins"][name] = rec

print(json.dumps(result, ensure_ascii=False, indent=2))
