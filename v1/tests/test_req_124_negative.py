import json, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import scope_v1

def test_req_124_negative(tmp_path):
    for claim in ("MVP only", "P0-only delivery", "sample only", "optional substitute"):
        assert scope_v1.reject_slice_substitute(claim)["ok"] is False
    dst = tmp_path / "AMBP"; shutil.copytree(ROOT / "AMBP", dst)
    src = json.loads((dst / "sources.json").read_text(encoding="utf-8"))
    src["requirements"] = src["requirements"][:-1]
    (dst / "sources.json").write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
    rec = scope_v1.validate_scope_counts(dst)
    assert rec["ok"] is False and any("COUNT_MISMATCH:requirements" in e for e in rec["errors"])
