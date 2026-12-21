import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CKRS_COPY = Path(os.environ.get("AES_CKRS_TEST_ROOT") or (ROOT.parent / "AES-CKRS")).resolve()
CKRS_CLI = CKRS_COPY / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
RUN = ROOT / "evidence" / "external" / "ckrs-v050-run-2026-12-20"


def run_ckrs(*args):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run([sys.executable, "-B", str(CKRS_CLI), *map(str, args)],
                          cwd=str(CKRS_COPY), capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=60)


def test_ckrs_candidate_aes_handoff_read_only_and_legacy_rejection(tmp_path):
    if not CKRS_CLI.is_file():
        import pytest
        pytest.skip("AES-CKRS candidate sibling absent")
    p = run_ckrs("aes-handoff", "--run-dir", RUN)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["kind"] == "AES_CKRS_V050_HANDOFF"
    assert out["ok"] is True and out["contract_family"] == "ckrs-v0.5.0"
    assert out["plugin_binding"]["version"] == "0.6.0"
    assert out["plugin_binding"]["runtime_dependency_on_pa_ases"] is False
    assert out["checks"]["no_legacy_0_6_artifacts"] is True
    assert out["digests"]["brief"]
    assert any("LOCATOR_COUNT_BELOW_MIN" in w for w in out["warnings"])
    assert "NOT_ASSESSED" not in out  # semantic status is outside CLI wrapper
    # legacy artifact rejection
    run = tmp_path / "legacy"
    shutil.copytree(RUN, run)
    (run / "research-gate.json").write_text("{}", encoding="utf-8")
    bad = run_ckrs("aes-handoff", "--run-dir", run)
    assert bad.returncode != 0
    err = json.loads(bad.stdout)
    assert err["error"]["code"] == "CKRS_LEGACY_0_6_REJECTED"
    # tamper manifest member is rejected
    run2 = tmp_path / "tamper"
    shutil.copytree(RUN, run2)
    (run2 / "brief.json").write_text((run2 / "brief.json").read_text(encoding="utf-8") + " ",
                                     encoding="utf-8")
    bad2 = run_ckrs("aes-handoff", "--run-dir", run2)
    assert bad2.returncode != 0
    assert json.loads(bad2.stdout)["ok"] is False
