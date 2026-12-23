import json, shutil, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import compiler_v1

def test_req_112_negative(tmp_path):
    dst = tmp_path / "bundle"; shutil.copytree(ROOT / "AMBP/bundle", dst)
    b = json.loads((dst / "bundle.json").read_text(encoding="utf-8"))
    b["scope_state"] = "HOLD"; (dst / "bundle.json").write_text(json.dumps(b), encoding="utf-8")
    with pytest.raises(compiler_v1.CompilerV1Error) as e:
        compiler_v1.validate_bundle_v1(dst, require_open=True)
    assert e.value.code == "SCOPE_HOLD"
    d2 = tmp_path / "b2"; shutil.copytree(ROOT / "AMBP/bundle", d2)
    (d2 / "packs/01-intent-outcomes.md").write_text("tampered", encoding="utf-8")
    with pytest.raises(compiler_v1.CompilerV1Error) as e:
        compiler_v1.validate_bundle_v1(d2)
    assert e.value.code == "DIGEST_MISMATCH"
    d3 = tmp_path / "b3"; shutil.copytree(ROOT / "AMBP/bundle", d3)
    (d3 / "extra.txt").write_text("x", encoding="utf-8")
    with pytest.raises(compiler_v1.CompilerV1Error) as e:
        compiler_v1.validate_bundle_v1(d3)
    assert e.value.code == "UNEXPECTED_MEMBER"
    d4 = tmp_path / "b4"; shutil.copytree(ROOT / "AMBP/bundle", d4)
    (d4 / "discovery.json").unlink()
    with pytest.raises(compiler_v1.CompilerV1Error) as e:
        compiler_v1.validate_bundle_v1(d4)
    assert e.value.code == "MISSING_MEMBER"
