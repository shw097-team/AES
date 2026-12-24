import copy, json, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import compiler_v1, scope_v1

def test_req_125_negative(tmp_path):
    r12 = json.loads((ROOT / "AMBP/r12/history/sources.json").read_text(encoding="utf-8"))
    r14 = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))
    bad = copy.deepcopy(r14); bad["requirements"][0]["text"] = "rewritten history"
    rec = scope_v1.verify_lineage(r12, bad)
    assert rec["ok"] is False and any("R12_REQUIREMENT_TEXT_CHANGED" in e for e in rec["errors"])
    with pytest.raises(compiler_v1.CompilerV1Error) as e:
        compiler_v1.migrate_legacy_bundle(ROOT / "AMBP/bundle", ROOT / "AMBP/bundle")
    assert e.value.code == "SAME_PATH"
