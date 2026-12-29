"""AES P2 additive construction surface.

This package is a thin control-plane layer over existing AES/PA/CKRS
primitives.  It adds no runtime, daemon, scheduler, database or second intent
ledger.  All local evidence is ``TEST_ENV_ONLY``.
"""
from __future__ import annotations

CLAIM_CEILING = "TEST_ENV_ONLY"
P2_REVISION = "2026.12.29-p2-upgrade"
BUILD_REVISION = "p2-20261229-cb01"

__all__ = ["CLAIM_CEILING", "P2_REVISION", "BUILD_REVISION"]
