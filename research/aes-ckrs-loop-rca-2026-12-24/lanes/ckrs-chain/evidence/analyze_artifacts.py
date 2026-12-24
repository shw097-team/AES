from __future__ import annotations

import hashlib
import json
import os
import shutil
import tarfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
LANE = WS / "research/aes-ckrs-loop-rca-2026-12-24/lanes/ckrs-chain"
EVIDENCE = LANE / "evidence"
EXTRACTED = EVIDENCE / "extracted"

DIST = WS / "AES-CKRS/plugin-dist/ckrs"
ZIP_070 = WS / "AES-CKRS/releases/ckrs-0.7.0-skills-plugin.zip"
ZIP_060 = WS / "AES-CKRS/releases/ckrs-0.6.0-skills-plugin.zip"
TAR_060 = EVIDENCE / "v060-git-archive.tar"
CACHE_070 = Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v100\ckrs\0.7.0")
CACHE_060 = Path(r"C:\Users\user\.codex\plugins\cache\ckrs-local\ckrs\0.6.0")
AES_GPT_ZIP = WS / "AES/gpt-upgrade-2026-12-23-v100/ckrs-0.7.0-skills-plugin.zip"
MARKET_CKRS = WS / "codex-local-plugins/fullstack-v100/ckrs"


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mtime_utc(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()


def safe_zip_extract(zf_path: Path, dest: Path) -> dict:
    if dest.exists():
        resolved = dest.resolve()
        if not resolved.is_relative_to(EXTRACTED.resolve()):
            raise RuntimeError(f"refusing to remove outside lane: {resolved}")
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with zipfile.ZipFile(zf_path) as zf:
        infos = zf.infolist()
        names = [i.filename for i in infos]
        unsafe = []
        for info in infos:
            p = PurePosixPath(info.filename)
            if (
                info.is_dir()
                or p.is_absolute()
                or ".." in p.parts
                or ":" in info.filename
                or "\\" in info.filename
            ):
                unsafe.append(info.filename)
        if unsafe:
            raise RuntimeError(f"unsafe zip entries: {unsafe}")
        for info in infos:
            target = dest / Path(*PurePosixPath(info.filename).parts)
            if not target.resolve().is_relative_to(dest.resolve()):
                raise RuntimeError(f"zip path escapes: {info.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))
        return {
            "zip_path": str(zf_path),
            "sha256": sha_file(zf_path),
            "bytes": zf_path.stat().st_size,
            "mtime_utc": mtime_utc(zf_path),
            "entries": len(infos),
            "files": sum(1 for i in infos if not i.is_dir()),
            "dirs": sum(1 for i in infos if i.is_dir()),
            "duplicate_names": len(names) - len(set(names)),
            "comment_present": bool(zf.comment),
            "member_mtime_min": min(i.date_time for i in infos),
            "member_mtime_max": max(i.date_time for i in infos),
            "unsafe_entries": unsafe,
        }


def safe_tar_extract(tar_path: Path, dest: Path, prefix: str) -> Path:
    if dest.exists():
        resolved = dest.resolve()
        if not resolved.is_relative_to(EXTRACTED.resolve()):
            raise RuntimeError(f"refusing to remove outside lane: {resolved}")
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with tarfile.open(tar_path, "r:") as tf:
        for member in tf.getmembers():
            name = PurePosixPath(member.name)
            if name.is_absolute() or ".." in name.parts or not member.isfile():
                if member.isdir():
                    continue
                raise RuntimeError(f"unsafe tar member: {member.name}")
            target = dest / Path(*name.parts)
            if not target.resolve().is_relative_to(dest.resolve()):
                raise RuntimeError(f"tar path escapes: {member.name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(member)
            if src is None:
                raise RuntimeError(f"cannot read tar member: {member.name}")
            target.write_bytes(src.read())
    return dest / prefix


def files_map(root: Path) -> dict[str, str]:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[p.relative_to(root).as_posix()] = sha_file(p)
    return out


def ckrs_tree_digest(root: Path) -> str:
    skip_parts = {"tests", "__pycache__", ".pytest_cache", ".git"}
    rows = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in skip_parts for part in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + sha_file(p) + "\n")
    return hashlib.sha256("".join(sorted(rows)).encode("utf-8")).hexdigest()


def aes_generic_tree_digest(root: Path) -> str:
    # Mirrors AES binding_v1.tree_digest exactly for ordinary files (no symlinks).
    exclude = (".git", "__pycache__")
    entries = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in exclude for part in rel.parts):
            continue
        if p.suffix in (".pyc", ".pyo"):
            continue
        entries.append({"path": rel.as_posix(), "sha256": sha_file(p)})
    return hashlib.sha256(
        json.dumps(
            entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()


def describe(root: Path) -> dict:
    fm = files_map(root)
    plugin = json.loads((root / "plugin.json").read_text(encoding="utf-8-sig"))
    init_text = (root / "scripts/ckrs_runtime/__init__.py").read_text(encoding="utf-8-sig")
    return {
        "root": str(root),
        "file_count": len(fm),
        "paths_by_top": {
            top: sum(1 for p in fm if p == top or p.startswith(top + "/"))
            for top in sorted({p.split("/", 1)[0] for p in fm})
        },
        "plugin_version": plugin.get("version"),
        "manifest_sha256": sha_file(root / "plugin.json"),
        "runtime_init_version_line": next(
            (line for line in init_text.splitlines() if line.startswith("__version__")), ""
        ),
        "ckrs_tree_sha256": ckrs_tree_digest(root),
        "aes_binding_tree_digest": aes_generic_tree_digest(root),
        "files": fm,
    }


def compare(left: dict, right: dict) -> dict:
    lm, rm = left["files"], right["files"]
    only_left = sorted(set(lm) - set(rm))
    only_right = sorted(set(rm) - set(lm))
    changed = sorted(p for p in set(lm) & set(rm) if lm[p] != rm[p])
    return {
        "only_left": only_left,
        "only_right": only_right,
        "changed": changed,
        "equal": not only_left and not only_right and not changed,
    }


def main() -> None:
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    zip070_meta = safe_zip_extract(ZIP_070, EXTRACTED / "zip-0.7.0")
    zip060_meta = safe_zip_extract(ZIP_060, EXTRACTED / "zip-0.6.0")
    v060_root = safe_tar_extract(TAR_060, EXTRACTED / "v0.6.0-git", "plugin-dist/ckrs")

    roots = {
        "dist_working_tree": DIST,
        "zip_0_7_0_extracted": EXTRACTED / "zip-0.7.0",
        "cache_v100_0_7_0": CACHE_070,
        "cache_ckrslocal_0_6_0": CACHE_060,
        "zip_0_6_0_extracted": EXTRACTED / "zip-0.6.0",
        "git_tag_v0_6_0": v060_root,
        "marketplace_source_ckrs": MARKET_CKRS,
    }
    desc = {name: describe(root) for name, root in roots.items()}

    pairs = [
        ("dist_working_tree", "zip_0_7_0_extracted"),
        ("dist_working_tree", "cache_v100_0_7_0"),
        ("zip_0_7_0_extracted", "cache_v100_0_7_0"),
        ("dist_working_tree", "marketplace_source_ckrs"),
        ("git_tag_v0_6_0", "cache_ckrslocal_0_6_0"),
        ("git_tag_v0_6_0", "zip_0_6_0_extracted"),
        ("git_tag_v0_6_0", "dist_working_tree"),
        ("git_tag_v0_6_0", "zip_0_7_0_extracted"),
        ("zip_0_6_0_extracted", "zip_0_7_0_extracted"),
    ]
    comparisons = {
        f"{a}__vs__{b}": compare(desc[a], desc[b]) for a, b in pairs
    }

    copies = {}
    for label, p in [
        ("aes_ckrs_release_zip", ZIP_070),
        ("aes_v100_gpt_upgrade_copy", AES_GPT_ZIP),
    ]:
        copies[label] = {
            "path": str(p),
            "exists": p.is_file(),
            "sha256": sha_file(p) if p.is_file() else None,
            "bytes": p.stat().st_size if p.is_file() else None,
            "mtime_utc": mtime_utc(p) if p.is_file() else None,
        }

    tracked_paths = [
        DIST / "plugin.json",
        DIST / "skills/research/references/handoff/ckrs_module.py",
        DIST / "scripts/ckrs_runtime/__init__.py",
        ZIP_070,
        CACHE_070 / "plugin.json",
        CACHE_070 / "skills/research/references/handoff/ckrs_module.py",
        MARKET_CKRS / "plugin.json",
        MARKET_CKRS / "skills/research/references/handoff/ckrs_module.py",
    ]
    mtimes = {
        str(p): {
            "exists": p.is_file(),
            "mtime_utc": mtime_utc(p) if p.is_file() else None,
            "bytes": p.stat().st_size if p.is_file() else None,
            "sha256": sha_file(p) if p.is_file() else None,
        }
        for p in tracked_paths
    }

    out = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "method": {
            "ckrs_tree_sha256": "sha256(concat(sorted(rel_posix + NUL + file_sha256 + LF))); skip parts tests,__pycache__,.pytest_cache,.git",
            "aes_binding_tree_digest": "sha256(json.dumps([{path,sha256}], sort_keys=True, separators=(',',':'), ensure_ascii=False)); excludes only .git/__pycache__ and .pyc/.pyo (includes tests)",
            "claim_scope": "LOCAL_FILE_READBACK_TEST_ENV_ONLY",
        },
        "zip_metadata": {
            "zip_0_7_0": zip070_meta,
            "zip_0_6_0": zip060_meta,
            "v0_6_0_git_archive_tar": {
                "path": str(TAR_060),
                "sha256": sha_file(TAR_060),
                "bytes": TAR_060.stat().st_size,
                "mtime_utc": mtime_utc(TAR_060),
            },
        },
        "summaries": {
            name: {k: v for k, v in row.items() if k != "files"}
            for name, row in desc.items()
        },
        "comparisons": comparisons,
        "zip_copies": copies,
        "mtimes_and_hashes": mtimes,
    }
    out_path = EVIDENCE / "artifact-analysis.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("summaries", "comparisons", "zip_copies", "zip_metadata")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
