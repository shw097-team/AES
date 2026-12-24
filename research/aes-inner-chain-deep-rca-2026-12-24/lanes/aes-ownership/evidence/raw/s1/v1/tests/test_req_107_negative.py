import copy, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import binding_v1

def test_req_107_negative(tmp_path):
    matrix = binding_v1.build_version_matrix(ROOT, ROOT.parent)
    bad = copy.deepcopy(matrix)
    bad["plugins"]["pa-ases-fde-stack"]["dist_version"] = "0.3.0"
    bad["plugins"]["pa-ases-fde-stack"]["errors"] = ["LABEL_MISMATCH:fde"]
    errs = binding_v1.verify_version_matrix(bad)
    assert any("LABEL_MISMATCH" in e or "BINDING_MISMATCH:VERSION" in e for e in errs)
    bad2 = copy.deepcopy(matrix)
    bad2["plugins"]["ckrs"]["archive_version"] = "0.6.0"
    errs2 = binding_v1.verify_version_matrix(bad2, require_release_zip=False)
    assert any("ARCHIVE_BYTES" in e or "ARCHIVE_VERSION" in e for e in errs2)
    cache = tmp_path / "cache"; (cache / ".codex-plugin").mkdir(parents=True)
    (cache / "plugin.json").write_text('{"name":"x","version":"0.4.0"}', encoding="utf-8")
    assert binding_v1.classify_artifact(cache) == "METADATA_ONLY_CACHE_NOT_RUNTIME"
    bad3 = copy.deepcopy(matrix)
    bad3["plugins"]["pa-ases-fde-stack"]["runtime_source_sha256"] = ""
    bad3["plugins"]["pa-ases-fde-stack"]["artifact_kind"] = "METADATA_ONLY_CACHE_NOT_RUNTIME"
    assert any("CACHE_NOT_RUNTIME" in e for e in binding_v1.verify_version_matrix(bad3))
