import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aes import binding_v1


def test_ckrs_archive_pin_rejects_tampered_bytes_and_missing_pin(tmp_path):
    archive = tmp_path / "ckrs.zip"
    archive.write_bytes(b"original-archive-bytes")
    lock = {
        "plugin_archive_sha256": binding_v1.sha256_file(archive),
        "plugin_archive_bytes": archive.stat().st_size,
    }
    assert binding_v1._verify_ckrs_archive_lock(lock, archive) == []

    archive.write_bytes(b"tampered-archive-bytes-longer")
    errors = binding_v1._verify_ckrs_archive_lock(lock, archive)
    assert "LOCK_MISMATCH:CKRS_ARCHIVE_SHA256" in errors
    assert "LOCK_MISMATCH:CKRS_ARCHIVE_BYTES" in errors

    assert "LOCK_MISSING:CKRS_ARCHIVE_SHA256" in (
        binding_v1._verify_ckrs_archive_lock({}, archive))
    assert "LOCK_MISSING:CKRS_ARCHIVE_BYTES" in (
        binding_v1._verify_ckrs_archive_lock(
            {"plugin_archive_sha256": binding_v1.sha256_file(archive)}, archive))
    assert "ARCHIVE_MISSING:ckrs" in (
        binding_v1._verify_ckrs_archive_lock(lock, tmp_path / "missing.zip"))


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _ckrs_dist_fixture(tmp_path):
    raw = tmp_path / "ckrs_raw"
    lf = tmp_path / "ckrs_lf"
    files = {
        "plugin.json": b'{\r\n  "name": "ckrs",\r\n  "version": "0.7.0"\r\n}\r\n',
        "README.md": b"# CKRS\r\n\r\nline\r\n",
        "scripts/ckrs_runtime/__init__.py": b"VALUE = 1\r\n",
    }
    for rel, data in files.items():
        _write(raw / rel, data)
        _write(lf / rel, data.replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
    lock = {
        "plugin_manifest_sha256": binding_v1.sha256_file(raw / "plugin.json"),
        "plugin_manifest_lf_sha256": binding_v1.sha256_file(lf / "plugin.json"),
        "plugin_tree_sha256": binding_v1.ckrs_tree_digest(raw),
        "plugin_tree_lf_sha256": binding_v1.ckrs_tree_digest(lf),
    }
    return raw, lf, lock


def test_ckrs_dist_lock_accepts_exact_raw_or_lf_tree_only(tmp_path):
    raw, lf, lock = _ckrs_dist_fixture(tmp_path)
    assert binding_v1._ckrs_dist_lock_errors(raw, lock) == []
    assert binding_v1._ckrs_dist_lock_errors(lf, lock) == []

    # Mixed line endings are neither the pinned raw tree nor the pinned LF tree.
    mixed = tmp_path / "ckrs_mixed"
    for src in raw.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(raw)
        data = src.read_bytes()
        if rel.as_posix() == "README.md":
            data = data.replace(b"\r\n", b"\n")
        _write(mixed / rel, data)
    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in (
        binding_v1._ckrs_dist_lock_errors(mixed, lock))

    # Missing second-variant pins or missing original pins fail closed.
    no_lf = dict(lock)
    no_lf.pop("plugin_manifest_lf_sha256")
    no_lf.pop("plugin_tree_lf_sha256")
    errors = binding_v1._ckrs_dist_lock_errors(raw, no_lf)
    assert "LOCK_MISSING:CKRS_MANIFEST_LF_SHA256" in errors
    assert "LOCK_MISSING:CKRS_PLUGIN_TREE_LF" in errors
    no_raw = dict(lock)
    no_raw.pop("plugin_manifest_sha256")
    no_raw.pop("plugin_tree_sha256")
    errors = binding_v1._ckrs_dist_lock_errors(lf, no_raw)
    assert "LOCK_MISSING:CKRS_MANIFEST_SHA256" in errors
    assert "LOCK_MISSING:CKRS_PLUGIN_TREE" in errors

    # Unknown extra file and content tamper both fail.
    extra = tmp_path / "ckrs_extra"
    import shutil
    shutil.copytree(raw, extra)
    _write(extra / "unknown.txt", b"unknown\n")
    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in (
        binding_v1._ckrs_dist_lock_errors(extra, lock))
    _write(raw / "README.md", b"# CKRS\r\n\r\ntampered\r\n")
    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in (
        binding_v1._ckrs_dist_lock_errors(raw, lock))
    _write(raw / "plugin.json", b'{"version":"0.7.0"}\r\n')
    errors = binding_v1._ckrs_dist_lock_errors(raw, lock)
    assert "LOCK_MISMATCH:CKRS_MANIFEST_SHA256" in errors
    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in errors

    # Missing manifest is a structured fail-closed lock error, not an exception.
    missing = tmp_path / "ckrs_missing_manifest"
    shutil.copytree(lf, missing)
    (missing / "plugin.json").unlink()
    errors = binding_v1._ckrs_dist_lock_errors(missing, lock)
    assert "LOCK_MISMATCH:CKRS_MANIFEST_SHA256" in errors
