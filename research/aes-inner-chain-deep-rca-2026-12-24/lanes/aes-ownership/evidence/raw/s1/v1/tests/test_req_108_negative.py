import copy, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import orchestration, scope_v1

def test_req_108_negative():
    prof = orchestration.load_profile(ROOT)
    lock = json.loads((ROOT / "core/AES.lock.json").read_text(encoding="utf-8"))
    bad = copy.deepcopy(prof); bad["plugin_bindings"]["fourth-runtime"] = "1.0.0"
    assert any("PLUGIN_SET_NOT_THREE" in e for e in scope_v1.validate_thin_control_plane(bad, lock)["errors"])
    bad2 = copy.deepcopy(prof); bad2["canonical_writer"] = "second"
    assert any("SECOND_CANONICAL_WRITER" in e for e in scope_v1.validate_thin_control_plane(bad2, lock)["errors"])
    badlock = copy.deepcopy(lock); badlock["new_schedulers"] = 1
    assert any("FOURTH_RUNTIME" in e for e in scope_v1.validate_thin_control_plane(prof, badlock)["errors"])
    badprof = copy.deepcopy(prof); badprof["lanes"]["shared_max_active_children"] = 4
    assert any("ACTIVE_CHILDREN_CAP" in e for e in scope_v1.validate_thin_control_plane(badprof, lock)["errors"])
