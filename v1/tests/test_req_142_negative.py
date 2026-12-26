"""AC-AES-263 negative: stale skills-only / published claims fail doc audit."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELEASE_STATUS = "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY"


def _docs_errors(text: str) -> list[str]:
    errs = []
    for forbidden in ("skills-only", "runtime 未實作", "RELEASED_ON_REMOTE",
                      "host_authenticity_verified=true"):
        if forbidden in text:
            errs.append(f"STALE_OR_OVERCLAIM:{forbidden}")
    if "TEST_ENV_ONLY" not in text:
        errs.append("CLAIM_CEILING_MISSING")
    if RELEASE_STATUS not in text:
        errs.append("RELEASE_STATUS_MISSING")
    return errs


def test_req_142_negative_doc_claims_fail_closed():
    for rel in ("README.md", "AGENTS.md", "CLOSEOUT.md", "HANDOFF.md"):
        assert _docs_errors((ROOT / rel).read_text(encoding="utf-8")) == []
    assert "STALE_OR_OVERCLAIM" in " ".join(_docs_errors("runtime 未實作 TEST_ENV_ONLY " + RELEASE_STATUS))
    assert "CLAIM_CEILING_MISSING" in _docs_errors("RELEASED_OTHER")
    assert "RELEASE_STATUS_MISSING" in _docs_errors("TEST_ENV_ONLY")


def test_req_142_negative():
    test_req_142_negative_doc_claims_fail_closed()
