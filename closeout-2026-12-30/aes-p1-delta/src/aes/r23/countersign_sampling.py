"""WP-PEV3-06 thin facade over touch_surface countersign/sampling logic."""
from __future__ import annotations

from .touch_surface import (
    canonical_digest, commit_sample_seed, countersign_payload,
    reconcile_sample_failures, select_sample, sign_countersign,
    validate_downgrade,
)

__all__ = [
    "canonical_digest", "commit_sample_seed", "countersign_payload",
    "sign_countersign", "reconcile_sample_failures", "select_sample",
    "validate_downgrade",
]
