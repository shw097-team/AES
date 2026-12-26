"""AC-AES-235 positive: CKRS production CLI consumes knowledge_v1/0.9.0."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
CKRS = WORKSPACE / "AES-CKRS"


def _run(*args: str):
    p = subprocess.run(
        [sys.executable, "-B", str(CKRS / "plugin-dist/ckrs/scripts/ckrs.py"), *args],
        cwd=str(CKRS), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=60)
    assert p.returncode == 0, p.stderr + p.stdout
    return json.loads(p.stdout)


def test_req_133_positive_version_cli_and_production_consumer():
    manifest = json.loads((CKRS / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))
    ver = _run("version")
    caps = _run("capabilities")
    assert manifest["version"] == "0.9.0"
    assert ver["name"] == "ckrs" and ver["version"] == "0.9.0"
    assert ver["runtime_version"] == "0.9.0"
    assert ver["manifest_version"] == "0.9.0"
    assert ver["runtime_dependency_on_pa_ases"] is False
    assert ver["release_status"] == "RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY"
    assert ver["claim_ceiling"] == "TEST_ENV_ONLY"
    assert ver["host_authenticity_verified"] is False
    assert caps["ok"] is True
    assert any("knowledge_v1" in str(c.get("basis", "")) or
               c.get("capability") == "knowledge_v1_single_source_store"
               for c in caps.get("capabilities", []))
    builtin = (CKRS / "plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py").read_text(encoding="utf-8")
    cli = (CKRS / "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py").read_text(encoding="utf-8")
    assert "knowledge_cli" in builtin and "knowledge_v1" in cli
    assert '"knowledge-v1"' in cli and "cmd_knowledge_v1" in cli
    assert '"validate-ledger"' in cli and '"evidence-span"' in cli


def test_req_133_positive():
    test_req_133_positive_version_cli_and_production_consumer()
