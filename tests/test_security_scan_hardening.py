import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from aes import security_v1


def test_scan_text_catches_bearer_jwt_password():
    tokens = [
        "Authorization: Bearer " + "A" * 30,
        "eyJ" + "a" * 12 + "." + "b" * 12 + "." + "c" * 12,
        "password" + ' = "' + "s3cr3t-value" + '"',
    ]
    for text in tokens:
        assert security_v1.scan_text(text), text


def test_scan_files_scans_zip_members_and_records_skips(tmp_path):
    clean = tmp_path / "clean"
    clean.mkdir()
    (clean / "note.txt").write_text("clean", encoding="utf-8")
    (clean / "image.png").write_bytes(b"png")
    archive = clean / "bundle.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("member.md", "Authorization: Bearer " + "B" * 30 + "\n")
    res = security_v1.scan_files(clean)
    assert res["ok"] is False
    assert res["zip_members_scanned"] == 1
    assert any(f["kind"] == "bearer_token" and "bundle.zip::member.md" == f["source"]
               for f in res["findings"])
    assert "image.png" in res["files_skipped"]


def test_generic_password_marker_must_be_in_value_not_comment():
    # A benign marker elsewhere on the line must not mask a real assignment.
    exploit_line = "pass" + 'word = "real-value-123"  # SYNTHETIC comment\n'
    assert security_v1.scan_text(exploit_line)
    # A named synthetic fixture value remains allowed.
    assert not security_v1.scan_text(
        'secret = "SYNTHETIC-SECRET-MARKER-123"\n')


def test_generic_password_checks_all_matches_and_only_leading_marker():
    multi = ("pass" + 'word = "SYNTHETIC-OK-123"; '
             + "pass" + 'word = "real-value-123"\n')
    assert security_v1.scan_text(multi)
    substring = "pass" + 'word = "notEXAMPLEsecret"\n'
    assert security_v1.scan_text(substring)
