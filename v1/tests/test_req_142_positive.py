"""AC-AES-262 positive: AES/child docs/status sync with actual 1.1/r18 versions."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent


def test_req_142_positive_docs_and_status_sync():
    required = (
        "1.1.2", "r20", "0.9.0", "0.6.1", "0.5.1",
        "TEST_ENV_ONLY", "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY", "host_authenticity_verified=false",
    )
    for rel in ("README.md", "AGENTS.md", "CLOSEOUT.md", "HANDOFF.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        for token in required:
            assert token in text, (rel, token)
        assert "intent_fidelity" in text or "intent" in text.lower()
    pa_readme = (WORKSPACE / "AES-PA-ASES/README.md").read_text(encoding="utf-8")
    for token in ("0.6.1", "0.5.1", "r19-20261226", "TEST_ENV_ONLY", "HOLD_NO_RELEASE"):
        assert token in pa_readme
    ckrs_readme = (WORKSPACE / "AES-CKRS/README.md").read_text(encoding="utf-8")
    for token in ("0.9.0", "r20-20261226", "TEST_ENV_ONLY", "RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY"):
        assert token in ckrs_readme
    ckrs_status = (WORKSPACE / "AES-CKRS/RELEASE-STATUS.md").read_text(encoding="utf-8")
    assert "0.9.0" in ckrs_status and "RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY" in ckrs_status
    version = json.loads((WORKSPACE / "AES-CKRS/VERSION.json").read_text(encoding="utf-8"))
    assert version["plugin_version"] == "0.9.0"


def test_req_142_positive():
    test_req_142_positive_docs_and_status_sync()
