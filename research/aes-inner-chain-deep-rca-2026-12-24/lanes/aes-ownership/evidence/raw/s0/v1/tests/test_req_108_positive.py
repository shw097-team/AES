import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import orchestration, scope_v1

def test_req_108_positive():
    prof = orchestration.load_profile(ROOT)
    lock = json.loads((ROOT / "core/AES.lock.json").read_text(encoding="utf-8"))
    rec = scope_v1.validate_thin_control_plane(prof, lock)
    assert rec["ok"] is True, rec["errors"]
    assert prof["canonical_writer"] == "main" and lock["canonical_writer"] == "Main"
    assert len(prof["plugin_bindings"]) == 3
    assert lock["owner_count"] == 1 and lock["new_schedulers"] == 0 and lock["new_runtimes"] == 0
    assert prof["lanes"]["shared_max_active_children"] == 3
    assert lock["claim_boundaries"]["host_authenticity_verified"] is False
