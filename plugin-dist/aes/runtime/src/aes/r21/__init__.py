"""AES AMBP r21 full-construction runtime package.

This package implements the 43 construction work packages admitted by AMBP r21
as thin, stdlib-only control-plane modules.  It does not create a second
runtime, scheduler, registry, or intent ledger.  All evidence remains
``TEST_ENV_ONLY`` and ``host_authenticity_verified=false``.
"""

CLAIM_CEILING = "TEST_ENV_ONLY"
HOST_AUTHENTICITY_VERIFIED = False
R21_REVISION = "2026.12.27-r21-fullstack-convergence-owner-policy-construction"
R22_REVISION = "2026.12.27-r22-full-construction-closure"

__all__ = [
    "CLAIM_CEILING",
    "HOST_AUTHENTICITY_VERIFIED",
    "R21_REVISION",
    "R22_REVISION",
]
