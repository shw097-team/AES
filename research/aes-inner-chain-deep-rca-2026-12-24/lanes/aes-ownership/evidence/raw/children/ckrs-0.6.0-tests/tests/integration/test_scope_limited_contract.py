from __future__ import annotations

import sys
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[2]
DELIVERY = PRODUCT / "delivery"
if str(DELIVERY) not in sys.path:
    sys.path.insert(0, str(DELIVERY))
import ckrs_exact_set as exact  # noqa: E402


def test_missing_live_receipt_returns_explicit_scope_limited(monkeypatch):
    monkeypatch.delenv("CKRS_NATIVE_E2E_RECEIPT", raising=False)
    result = exact._scope_limited_result(
        ["CKRS_NATIVE_E2E_RECEIPT"], {"local": "contract-smoke"})
    assert result["local"] == "contract-smoke"
    assert result["scope_status"] == "EXPLICIT_CAPABILITY_SCOPE_LIMITED"
    assert result["capability_verified"] is False
    assert result["external_receipt_present"] is False


def test_present_receipt_defers_to_strict_validator(monkeypatch):
    monkeypatch.setenv("CKRS_NATIVE_E2E_RECEIPT", "receipt.json")
    assert exact._scope_limited_result(
        ["CKRS_NATIVE_E2E_RECEIPT"], {}) is None


def test_any_of_receipt_branch(monkeypatch):
    monkeypatch.delenv("CKRS_DOCLING_RECEIPT", raising=False)
    monkeypatch.setenv("CKRS_MATURE_PARSER_RECEIPT", "receipt.json")
    assert exact._scope_limited_result(
        ["CKRS_DOCLING_RECEIPT", "CKRS_MATURE_PARSER_RECEIPT"], {},
        any_of=True) is None
