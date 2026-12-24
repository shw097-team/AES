import sys, zipfile
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import delivery_v1

def test_req_129_negative(tmp_path):
    z = tmp_path / "evil.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("../evil.txt", "x")
        zf.writestr("plugin.json", '{"version":"1.0.0"}')
    with pytest.raises(delivery_v1.DeliveryError) as e:
        delivery_v1.install_plugin(z, tmp_path / "install")
    assert e.value.code == "UNSAFE_ARCHIVE_PATH"
    d = tmp_path / "d"; d.mkdir(); (d / "a.txt").write_text("alpha", encoding="utf-8")
    s = d / "SHA256SUMS.txt"; s.write_text("0"*64 + "  a.txt\n", encoding="utf-8")
    v = delivery_v1.verify_sha256sums(s)
    assert v["ok"] is False and any("MISMATCH" in e for e in v["errors"])
    with pytest.raises(delivery_v1.DeliveryError):
        delivery_v1.verify_install(tmp_path / "empty-install")
    with pytest.raises(delivery_v1.DeliveryError):
        delivery_v1.rollback_install(tmp_path / "no-lkg")
