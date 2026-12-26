#!/usr/bin/env python3
"""Build deterministic AES 1.1.1 / AMBP r19 local candidate bundle.

Owner remediation authorization for AES 1.1.1/AMBP r19 main-use promotion:
outputs are TEST_ENV_ONLY local-test-env release; no historical tag/ZIP bytes
are overwritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
VERSION = "1.1.1"
REV = "r19-20261226"
UPGRADE_DIR = ROOT / "gpt-upgrade-2026-12-26-v111"
ZIP_PATH = ROOT / "release/aes-1.1.1-plugin.zip"
CLAIM = "TEST_ENV_ONLY"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
TEXT_SUFFIXES = {".md", ".json", ".py", ".txt", ".yaml", ".yml", ".toml", ".ps1", ".tsv", ".csv"}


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


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sync_plugin_dist() -> Path:
    plugin = ROOT / "plugin-dist/aes"
    runtime = plugin / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    _copy_clean(ROOT / "src/aes", runtime / "src/aes")
    _copy_clean(ROOT / "core", runtime / "core")
    # Self-referential / host-only pins are never embedded in the archive:
    # their hashes cannot be recomputed from inside the archive they describe.
    for rel in ("release-pin.json", "ledger-pin.json"):
        pin_file = runtime / "core" / rel
        if pin_file.is_file():
            pin_file.unlink()
    _copy_clean(ROOT / "AMBP", runtime / "AMBP")
    _copy_clean(ROOT / "scripts", runtime / "scripts")
    _copy_clean(ROOT / "scripts", plugin / "scripts")
    shutil.copyfile(ROOT / "README.md", plugin / "README.md")
    meta = json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))
    meta["version"] = VERSION
    meta["buildRevision"] = REV
    meta["description"] = ("AES — thin native-first control plane for "
                           "PA-ASES × CKRS full inner-chain closure.")
    interface = meta.setdefault("extensions", {}).setdefault("com.openai", {}).setdefault("interface", {})
    interface["displayName"] = "AES_1.1"
    interface["longDescription"] = (
        "AES 1.1.1 orchestrates PA-ASES and CKRS canonical runtimes with "
        "intent-binding, evidence, release gates and fail-closed audits. "
        "Local evidence is TEST_ENV_ONLY; Owner release status RELEASED_V1_1_1_AMBP_R19_MAIN_LOCAL_TEST_ENV_ONLY."
    )
    _write(plugin / "plugin.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    dot_meta = {
        "interface": interface,
        "name": "aes",
        "version": VERSION,
        "description": meta["description"],
        "author": {"name": "AES Owner"},
        "keywords": meta.get("keywords", []),
        "skills": "./skills",
        "extensions": {"com.openai": {"interface": {"displayName": "AES_1.1"}}},
        "buildRevision": REV,
    }
    _write(plugin / ".codex-plugin/plugin.json",
           json.dumps(dot_meta, ensure_ascii=False, indent=2) + "\n")
    return plugin


def _members(root: Path) -> list[Path]:
    files = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in ("__pycache__", ".pytest_cache", ".git") for part in rel.parts):
            continue
        if p.suffix in (".pyc", ".pyo"):
            continue
        files.append(p)
    return sorted(files, key=lambda p: p.relative_to(root).as_posix().lower())


def build_zip() -> dict:
    plugin = ROOT / "plugin-dist/aes"
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in _members(plugin):
            rel = path.relative_to(plugin).as_posix()
            data = path.read_bytes()
            info = zipfile.ZipInfo(f"aes/{rel}", date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            info.create_system = 0
            zf.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return {
        "version": VERSION,
        "build_revision": REV,
        "release_zip": ZIP_PATH.relative_to(ROOT).as_posix(),
        "sha256": _sha(ZIP_PATH),
        "bytes": ZIP_PATH.stat().st_size,
        "file_count": sum(1 for info in zipfile.ZipFile(ZIP_PATH).infolist() if not info.is_dir()),
        "claim_ceiling": CLAIM,
        "release_status": "RELEASED_V1_1_1_AMBP_R19_MAIN_LOCAL_TEST_ENV_ONLY",
    }


def stage_upgrade_dir() -> dict:
    UPGRADE_DIR.mkdir(parents=True, exist_ok=True)
    # Clean only generated names listed here; historical ZIPs are untouched.
    for p in list(UPGRADE_DIR.glob("*")):
        if p.is_file():
            p.unlink()
    shutil.copyfile(ZIP_PATH, UPGRADE_DIR / ZIP_PATH.name)
    child_files = [
        (WORKSPACE / "AES-CKRS/releases/ckrs-0.8.1-skills-plugin.zip",
         "ckrs-0.8.1-skills-plugin.zip"),
        (WORKSPACE / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler-0.6.1-r19-20261226.zip",
         "pa-ases-blueprint-compiler-0.6.1-r19-20261226.zip"),
        (WORKSPACE / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack-0.5.1-r19-20261226.zip",
         "pa-ases-fde-stack-0.5.1-r19-20261226.zip"),
    ]
    entries = [ZIP_PATH]
    for src, name in child_files:
        if not src.is_file():
            raise FileNotFoundError(f"missing child artifact: {src}")
        dst = UPGRADE_DIR / name
        shutil.copyfile(src, dst)
        entries.append(dst)
    sums = []
    for p in sorted(entries, key=lambda x: x.name):
        sums.append(f"{_sha(p)}  {p.name}")
    _write(UPGRADE_DIR / "SHA256SUMS.txt", "\n".join(sums) + "\n")
    _write(UPGRADE_DIR / "README.md",
           "# AES full-stack local upgrade bundle (AMBP r19)\n\n"
           "- AES `1.1.1` / CKRS `0.8.1` / PA Compiler `0.6.1` / FDE `0.5.1`\n"
           "- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`\n"
           "- Release status: `RELEASED_V1_1_1_AMBP_R19_MAIN_LOCAL_TEST_ENV_ONLY` (remediation authorization 2026-12-26)\n"
           "- Historical ZIP/tag bytes are preserved; this directory is additive.\n")
    return {"upgrade_dir": UPGRADE_DIR.relative_to(ROOT).as_posix(),
            "assets": sums}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ZIP_PATH))
    args = ap.parse_args(argv)
    del args
    sync_plugin_dist()
    pin = build_zip()
    _write(ROOT / "core/release-pin.json",
           json.dumps({"schema_version": 1, "kind": "AES_RELEASE_PIN", **pin},
                      ensure_ascii=False, indent=2) + "\n")
    staged = stage_upgrade_dir()
    result = {"ok": True, "pin": pin, "staged": staged,
              "claim_ceiling": CLAIM, "host_authenticity_verified": False,
              "release_status": "RELEASED_V1_1_1_AMBP_R19_MAIN_LOCAL_TEST_ENV_ONLY"}
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
