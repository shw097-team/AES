"""AC-AES-253/254/255: production installed-only E2E script."""
from __future__ import annotations

import importlib.util
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_installed_only_e2e_script(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "r16_installed_e2e_test", ROOT / "scripts/r16_installed_only_e2e.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    short = Path("C:/Projects/Agent_Workspace/AES_Workspace/tmp") / (
        "e2e" + uuid.uuid4().hex[:8])
    rec = mod.run_e2e(ROOT.parent, None, short)
    assert rec["ok"] is True, rec
    assert rec["claim_ceiling"] == "TEST_ENV_ONLY"
    assert rec["host_authenticity_verified"] is False
    assert rec["release_status"] == __import__("json").loads((ROOT / "core/release-pin.json").read_text(encoding="utf-8"))["release_status"]
    assert rec["loaded_modules"]
    assert rec["loaded_path_escape"] == []
    assert len(rec["commands"]) >= 6
    assert [c["exit"] for c in rec["commands"]] == [0] * len(rec["commands"])
    assert rec["ckrs_intent_ok"] is True
    assert rec["ckrs_semantic_pass"] is False
    assert rec["pythonpath_unset"] is True and rec["pythonpath"] is None
    assert len(rec["chain_results"]) >= 3
    assert all(x["ok"] is True for x in rec["chain_results"])
