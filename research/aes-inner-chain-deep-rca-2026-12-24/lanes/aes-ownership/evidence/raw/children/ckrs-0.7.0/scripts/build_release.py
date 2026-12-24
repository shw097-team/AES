"""Deterministic CKRS skills-plugin release archive builder (stdlib only).

Layout follows the v0.6.0 release convention: plugin.json at archive root,
skills/, scripts/, config/, dependencies.json and README.md; tests, caches,
bytecode and VCS metadata are excluded. Text members are normalized to LF and
every ZIP member uses a fixed timestamp/attributes for byte reproducibility.
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin-dist" / "ckrs"
RELEASES = ROOT / "releases"
FIXED_ZIP_TIME = (1980, 1, 1, 0, 0, 0)
EXCLUDED_TOP = {"tests", "__pycache__", ".pytest_cache", ".git"}
TEXT_SUFFIXES = {".md", ".json", ".py", ".txt", ".yaml", ".yml", ".ps1", ".toml"}


def _member_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if path.suffix.lower() in TEXT_SUFFIXES:
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return data


def _included(path: Path) -> bool:
    rel = path.relative_to(PLUGIN)
    return (
        path.is_file()
        and not any(part in EXCLUDED_TOP for part in rel.parts)
        and path.suffix.lower() not in {".pyc", ".pyo"}
    )


def _tree_digest() -> str:
    rows = []
    for path in sorted(PLUGIN.rglob("*")):
        if not _included(path):
            continue
        rows.append(path.relative_to(PLUGIN).as_posix() + "\0"
                    + hashlib.sha256(path.read_bytes()).hexdigest() + "\n")
    return hashlib.sha256("".join(sorted(rows)).encode("utf-8")).hexdigest()


def main() -> int:
    manifest = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8-sig"))
    version = str(manifest["version"])
    RELEASES.mkdir(parents=True, exist_ok=True)
    archive = RELEASES / f"ckrs-{version}-skills-plugin.zip"
    members = sorted(
        (p for p in PLUGIN.rglob("*") if _included(p)),
        key=lambda p: p.relative_to(PLUGIN).as_posix().lower(),
    )
    rows = []
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in members:
            rel = path.relative_to(PLUGIN).as_posix()
            data = _member_bytes(path)
            info = zipfile.ZipInfo(rel, date_time=FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            info.create_system = 0
            zf.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            rows.append({
                "path": rel,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            })
    archive_bytes = archive.read_bytes()
    package_manifest = {
        "schema_version": 1,
        "kind": "CKRSReleasePackageManifest",
        "version": version,
        "archive": archive.relative_to(ROOT).as_posix(),
        "archive_sha256": hashlib.sha256(archive_bytes).hexdigest(),
        "archive_bytes": len(archive_bytes),
        "files": rows,
        "file_count": len(rows),
        "excluded_top_level": sorted(EXCLUDED_TOP),
        "text_normalization": "LF",
        "fixed_zip_time": list(FIXED_ZIP_TIME),
        "plugin_tree_sha256": _tree_digest(),
        "plugin_manifest_sha256": hashlib.sha256(
            (PLUGIN / "plugin.json").read_bytes()).hexdigest(),
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    (RELEASES / f"ckrs-{version}-package-manifest.json").write_text(
        json.dumps(package_manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    report = {
        "schema_version": 1,
        "kind": "CKRSReleasePackageReport",
        "version": version,
        "archive": package_manifest["archive"],
        "archive_sha256": package_manifest["archive_sha256"],
        "archive_bytes": package_manifest["archive_bytes"],
        "files": len(rows),
        "tests_included": any(r["path"].startswith("tests/") for r in rows),
        "crlf_in_zip_members": any(b"\r\n" in zipfile.ZipFile(archive).read(r["path"])
                                   for r in rows if r["path"].endswith(
                                       (".md", ".json", ".py", ".txt", ".yaml", ".yml", ".ps1", ".toml"))),
        "plugin_tree_sha256": package_manifest["plugin_tree_sha256"],
        "plugin_manifest_sha256": package_manifest["plugin_manifest_sha256"],
        "deterministic": True,
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    (RELEASES / f"ckrs-{version}-package-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
