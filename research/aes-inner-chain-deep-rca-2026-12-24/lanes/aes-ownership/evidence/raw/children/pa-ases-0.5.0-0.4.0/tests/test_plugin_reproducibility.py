"""Same plugin sources must produce the same zip bytes (B6/BX09)."""
import hashlib
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def load_builder():
    spec = importlib.util.spec_from_file_location(
        "build_plugins_under_test", REPO / "scripts" / "build-plugins.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def test_two_builds_produce_identical_archives(tmp_path):
    builder = load_builder()
    first = tmp_path / "first"
    second = tmp_path / "second"
    builder.OUT = first
    assert builder.main() == 0
    builder.OUT = second
    assert builder.main() == 0
    for name in builder.PLUGINS:
        a = first / f"{name}.zip"
        b = second / f"{name}.zip"
        assert a.is_file() and b.is_file()
        assert digest(a) == digest(b), name


def test_archive_members_are_lf_text_and_sorted(tmp_path):
    import zipfile
    builder = load_builder()
    builder.OUT = tmp_path / "out"
    assert builder.main() == 0
    for name in builder.PLUGINS:
        with zipfile.ZipFile(tmp_path / "out" / f"{name}.zip") as zf:
            names = zf.namelist()
            # Members are ordered case-insensitively so the result does not
            # depend on a host's case-sensitive sort.
            assert names == sorted(names, key=str.lower), name
            assert all(info.date_time == builder.FIXED_ZIP_TIME for info in zf.infolist())
            for info in zf.infolist():
                assert b"\r\n" not in zf.read(info), info.filename
