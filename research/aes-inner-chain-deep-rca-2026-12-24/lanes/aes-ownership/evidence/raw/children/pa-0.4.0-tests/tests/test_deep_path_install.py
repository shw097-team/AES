"""R57: install/readback must survive Windows MAX_PATH destinations.

The chain test installs the real product (which now carries deep evidence
paths) into a pytest temp root.  ``Path.is_file()`` returned False past
MAX_PATH, so a correct install reported STORAGE_FAILED.  The delivery helper
now checks existence through the OS long-path prefix.
"""
from pa_ases.deliver import build_dist, install, verify_install


def test_install_readback_survives_long_destination(tmp_path):
    product = tmp_path / "product"
    package = product / "src" / "pkg"
    package.mkdir(parents=True)
    (package / "x.py").write_text("x = 1\n", encoding="utf-8")
    dist = tmp_path / "dist"
    build_dist(product, dist)
    dest = tmp_path / ("d" * 90) / ("e" * 90) / "install"
    assert len(str(dest)) > 260
    receipt = install(dist, dest)
    assert receipt["readback"] and all(row["ok"] for row in receipt["readback"])
    assert verify_install(dest)["ok"] is True
