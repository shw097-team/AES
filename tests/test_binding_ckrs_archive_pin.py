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
