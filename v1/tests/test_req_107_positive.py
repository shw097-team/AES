import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import binding_v1

def test_req_107_positive():
    rec = binding_v1.check_live_bindings(ROOT, ROOT.parent, require_release_zip=False)
    assert rec["ok"] is True and rec["status"] == "PASS", rec["errors"]
    matrix = rec["matrix"]
    assert matrix["kind"] == "AES_V1_VERSION_MATRIX"
    assert matrix["aes"]["version"] == matrix["aes"]["profile_version"] == matrix["aes"]["lock_version"]
    assert matrix["aes"]["ambp_revision"] == matrix["aes"]["profile_ambp_revision"]
    assert set(matrix["plugins"]) == {"pa-ases-blueprint-compiler", "pa-ases-fde-stack", "ckrs"}
    for pid, entry in matrix["plugins"].items():
        assert entry["declared_version"] == entry["dist_version"] == entry["archive_version"]
        assert entry["runtime_source_sha256"]
        assert entry["artifact_kind"] in ("LIVE_RUNTIME_SOURCE", "METADATA_ONLY_CACHE_NOT_RUNTIME")
    assert matrix["host_authenticity_verified"] is False
