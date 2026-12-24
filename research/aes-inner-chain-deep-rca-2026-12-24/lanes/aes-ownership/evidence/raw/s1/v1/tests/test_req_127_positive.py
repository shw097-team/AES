import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import security_v1

def test_req_127_positive(tmp_path):
    clean = tmp_path / "clean"; clean.mkdir(); (clean / "note.txt").write_text("no credentials here\n", encoding="utf-8")
    assert security_v1.scan_files(clean)["ok"] is True
    assert security_v1.scan_text("ordinary text") == []
    assert security_v1.check_argv(["git", "status", "--short"])["ok"] is True
    assert security_v1.check_host_allowlist("https://github.com/shw097-team/AES")["ok"] is True
    inv = security_v1.dependency_inventory(ROOT)
    assert inv["ok"] is True and inv["pinned_by_hash"] is True
    rb = {"repo":"https://github.com/shw097-team/AES","branch":"research/x","commit":"a"*40,"remote_branch_sha":"a"*40}
    assert security_v1.scan_remote_readback_guard(rb)["ok"] is True
    grant = {"owner":"Owner","version":"1.0.0","allow_publish":True,"scope":"branch"}
    assert security_v1.check_release_grant(grant, expected_version="1.0.0")["ok"] is True
