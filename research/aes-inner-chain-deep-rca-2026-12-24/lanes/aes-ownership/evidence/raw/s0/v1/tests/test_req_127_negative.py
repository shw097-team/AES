import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import security_v1

def test_req_127_negative():
    fake = "ghp_" + "A" * 30
    assert security_v1.scan_text("token=" + fake)
    assert security_v1.check_argv(["gh", "auth", fake])["secret_in_argv"] is True
    assert security_v1.check_host_allowlist("http://github.com/x")["ok"] is False
    assert security_v1.check_host_allowlist("https://evil.example/x")["ok"] is False
    rb = {"repo":"https://github.com/shw097-team/AES","branch":"main","commit":"a"*40,
          "remote_branch_sha":"b"*40,"force_push":True,"ruleset_changed":True}
    res = security_v1.scan_remote_readback_guard(rb)
    assert res["ok"] is False
    assert "READBACK_COMMIT_MISMATCH" in res["errors"]
    assert "RULESET_CHANGE_FORBIDDEN" in res["errors"]
    assert security_v1.check_release_grant({"owner":"Owner","version":"1.0.0","allow_publish":False,"scope":"branch"}, expected_version="1.0.0")["ok"] is False
    assert security_v1.check_release_grant({"owner":"Owner","version":"1.0.0","allow_publish":True,"scope":"branch","external_attestation_required":True}, expected_version="1.0.0")["ok"] is False
