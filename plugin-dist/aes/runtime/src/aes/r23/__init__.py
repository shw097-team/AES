"""Additive r23 P0 remediation runtime.

The r23 revision is additive: historical evidence trees, tags and prior
validators remain untouched.  All local claims remain TEST_ENV_ONLY.
"""
from __future__ import annotations

REVISION = "2026.12.27-r23-p0-rca-closure"
CLAIM_CEILING = "TEST_ENV_ONLY"
HOST_AUTHENTICITY_VERIFIED = False
FORMAL_QUALIFICATION = False
PRODUCTION_RELEASE = False

__all__ = [
    "REVISION",
    "CLAIM_CEILING",
    "HOST_AUTHENTICITY_VERIFIED",
    "FORMAL_QUALIFICATION",
    "PRODUCTION_RELEASE",
]
