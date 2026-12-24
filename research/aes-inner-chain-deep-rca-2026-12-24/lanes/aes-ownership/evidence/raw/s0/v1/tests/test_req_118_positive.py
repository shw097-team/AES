import sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import delivery_v1, fde_v1, trust_anchors

def _mkzip(path, version):
    cli = f'import json\nprint(json.dumps({{"version":"{version}"}}))\n'
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("plugin.json", '{"name":"aes","version":"%s"}' % version)
        zf.writestr("runtime/scripts/aes_cli.py", cli)
        zf.writestr("runtime/src/aes/__init__.py", f'__version__ = "{version}"\n')
    return path

def test_req_118_positive(tmp_path):
    rca = {"depth":"R2","classification":"CODE","evidence_refs":["raw://a"],"counterevidence":["alt"],"hypotheses":["h1","h2"],"rounds_used":2}
    assert fde_v1.validate_rca(rca)["ok"] is True
    gates = {g: True for g in fde_v1.NINE_GATES}
    assert fde_v1.nine_gate_receipt(gates)["ok"] is True
    assert trust_anchors.pytest_summary_allowed("2 passed, 1 skipped in 0.20s\n", ["2 passed, 1 skipped"]) is True
    assert trust_anchors.pytest_summary_allowed("==== 2 passed, 1 skipped in 0.20s ====\n", ["2 passed, 1 skipped"]) is True
    z1 = _mkzip(tmp_path / "aes-1.0.0.zip", "1.0.0")
    z2 = _mkzip(tmp_path / "aes-1.0.1.zip", "1.0.1")
    root = tmp_path / "install"
    r1 = delivery_v1.install_plugin(z1, root, expected_version="1.0.0")
    assert r1["ok"] is True and delivery_v1.verify_install(root, expected_version="1.0.0")["ok"] is True
    r2 = delivery_v1.install_plugin(z2, root, expected_version="1.0.1")
    assert r2["ok"] is True and r2["lkg_dir"]
    rb = delivery_v1.rollback_install(root)
    assert rb["ok"] is True and rb["rolled_back_to_version"] == "1.0.0"
