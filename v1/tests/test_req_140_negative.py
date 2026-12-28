"""AC-AES-257 negative: tampered ZIP / digest / extracted tree mismatch rejected."""
from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CKRS = ROOT.parent / "AES-CKRS"
TEXT_SUFFIXES = {".md", ".json", ".py", ".txt", ".yaml", ".yml", ".ps1", ".toml"}


def _member_bytes(data: bytes, rel: str) -> bytes:
    """CKRS r23 archives LF-normalize text members (L10 policy)."""
    if Path(rel).suffix.lower() in TEXT_SUFFIXES:
        return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return data


def _check_archive(plugin_dir: Path, archive: Path, manifest: dict, receipt: dict) -> list[str]:
    errors = []
    if not archive.is_file():
        return ["ARCHIVE_MISSING"]
    actual_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual_sha != receipt.get("release_artifact", {}).get("sha256"):
        errors.append("RECEIPT_ARCHIVE_SHA_MISMATCH")
    if actual_sha != manifest.get("archive_sha256"):
        errors.append("MANIFEST_ARCHIVE_SHA_MISMATCH")
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
        if "plugin.json" in names:
            root = ""
        else:
            root = next((n.split("/")[0] for n in names if n.endswith("/plugin.json")), None)
        if root is None:
            errors.append("ARCHIVE_PLUGIN_JSON_MISSING")
            return errors
        for name in names:
            if name.endswith("/"):
                continue
            rel = name[len(root) + 1:] if root else name
            src = plugin_dir / rel
            if not src.is_file():
                errors.append(f"EXTRACT_TREE_FILE_MISSING:{rel}")
            elif _member_bytes(zf.read(name), rel) != _member_bytes(
                    src.read_bytes(), rel):
                errors.append(f"EXTRACT_TREE_BYTE_MISMATCH:{rel}")
    return errors


def test_req_140_negative_tamper_and_wrong_extract_tree(tmp_path):
    plugin = CKRS / "plugin-dist/ckrs"
    ck_meta = json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))
    rel_dir = CKRS / "releases" / str(ck_meta.get("buildRevision") or "")
    if not rel_dir.is_dir():
        rel_dir = CKRS / "releases"
    version = ck_meta["version"]
    archive = rel_dir / f"ckrs-{version}-skills-plugin.zip"
    manifest = json.loads((rel_dir / f"ckrs-{version}-package-manifest.json").read_text(encoding="utf-8"))
    receipt = json.loads((rel_dir / f"ckrs-{version}-release-receipt.json").read_text(encoding="utf-8"))
    assert _check_archive(plugin, archive, manifest, receipt) == []
    badzip = tmp_path / "bad.zip"
    data = bytearray(archive.read_bytes())
    data[-1] ^= 0xFF
    badzip.write_bytes(data)
    errs = _check_archive(plugin, badzip, manifest, receipt)
    assert "RECEIPT_ARCHIVE_SHA_MISMATCH" in errs
    # Tampered extracted tree vs manifest.
    bad_tree = tmp_path / "ckrs"
    shutil.copytree(plugin, bad_tree)
    (bad_tree / "plugin.json").write_text(
        (bad_tree / "plugin.json").read_text(encoding="utf-8").replace('"0.9.0"', '"0.7.0"'),
        encoding="utf-8")
    errs2 = _check_archive(bad_tree, archive, manifest, receipt)
    assert any("MISMATCH" in e or "MISSING" in e for e in errs2)


def test_req_140_negative(tmp_path):
    test_req_140_negative_tamper_and_wrong_extract_tree(tmp_path)
