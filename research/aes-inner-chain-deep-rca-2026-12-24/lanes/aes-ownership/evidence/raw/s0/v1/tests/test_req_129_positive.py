import sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import delivery_v1, security_v1

def _mkzip(path, version):
    cli = f'import json\nprint(json.dumps({{"version":"{version}"}}))\n'
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("plugin.json", '{"name":"aes","version":"%s"}' % version)
        zf.writestr("runtime/scripts/aes_cli.py", cli)
        zf.writestr("runtime/src/aes/__init__.py", f'__version__ = "{version}"\n')
    return path

def test_req_129_positive(tmp_path):
    root = tmp_path / "install"
    z1 = _mkzip(tmp_path / "aes-1.0.0.zip", "1.0.0")
    z2 = _mkzip(tmp_path / "aes-1.0.1.zip", "1.0.1")
    r1 = delivery_v1.install_plugin(z1, root, expected_version="1.0.0")
    assert r1["ok"] is True and delivery_v1.verify_install(root, expected_version="1.0.0")["ok"] is True
    r2 = delivery_v1.install_plugin(z2, root, expected_version="1.0.1")
    assert r2["ok"] is True and r2["lkg_dir"]
    assert delivery_v1.verify_install(root, expected_version="1.0.1")["ok"] is True
    rb = delivery_v1.rollback_install(root)
    assert rb["ok"] is True and rb["rolled_back_to_version"] == "1.0.0"
    sums = tmp_path / "sums"; sums.mkdir(); (sums / "a.txt").write_text("alpha", encoding="utf-8")
    delivery_v1.build_sha256sums(sums, sums / "SHA256SUMS.txt")
    assert delivery_v1.verify_sha256sums(sums / "SHA256SUMS.txt")["ok"] is True
