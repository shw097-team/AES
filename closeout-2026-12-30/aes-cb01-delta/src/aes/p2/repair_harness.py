"""The single repair-entry harness for AES work orders.

There is exactly one application path for a repair action in the AES P2
control plane: ``run_harness_repair`` calls ``_admission_decision`` (which
delegates to :mod:`aes.p2.circuit_breaker`) before invoking the supplied
action callable.  If admission is denied, the action is never invoked.

The harness does not diagnose defects and does not contain an RCA template.
"""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Callable

from ..r21.common import CLAIM_CEILING, canonical_digest, utcnow
from . import circuit_breaker as cb

SCHEMA_VERSION = 1
HARNESS_RESULT_KIND = "AES_REPAIR_HARNESS_RESULT"


def _admission_decision(
    work_order_dir: str | Path,
    *,
    blocking_id: str,
    finding: dict[str, Any],
    strategy_class: str,
    deputy_ruling: dict[str, Any] | None,
    action_id: str | None,
) -> dict[str, Any]:
    """Unique checkpoint wrapper; mutation tests replace this function."""
    return cb.admit_repair(
        work_order_dir,
        blocking_id=blocking_id,
        finding=finding,
        strategy_class=strategy_class,
        deputy_ruling=deputy_ruling,
        action_id=action_id,
    )


def run_harness_repair(
    work_order_dir: str | Path,
    *,
    blocking_id: str,
    finding: dict[str, Any],
    strategy_class: str,
    action: Callable[[], Any] | None,
    deputy_ruling: dict[str, Any] | None = None,
    action_id: str | None = None,
) -> dict[str, Any]:
    """Admit or reject a repair, and invoke *action* only when admitted."""
    admitted = _admission_decision(
        work_order_dir,
        blocking_id=blocking_id,
        finding=finding,
        strategy_class=strategy_class,
        deputy_ruling=deputy_ruling,
        action_id=action_id,
    )
    allowed = admitted.get("allowed") is True
    action_executed = False
    action_result: Any = None
    action_error: str | None = None
    if allowed and action is not None:
        try:
            action_result = action()
            action_executed = True
        except Exception as exc:  # noqa: BLE001
            action_error = f"{type(exc).__name__}:{exc}"
    out = {
        "schema_version": SCHEMA_VERSION,
        "kind": HARNESS_RESULT_KIND,
        "ok": bool(allowed and action_error is None),
        "generated_at_utc": utcnow(),
        "work_order_dir": str(Path(work_order_dir).resolve()),
        "blocking_id": admitted.get("blocking_id") or blocking_id,
        "family_fingerprint": admitted.get("family_fingerprint"),
        "strategy_class": strategy_class,
        "admission_allowed": allowed,
        "action_executed": action_executed,
        "action_error": action_error,
        "action_result": action_result,
        "admission": copy.deepcopy(admitted),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["result_digest"] = canonical_digest(out)
    return out


__all__ = [
    "HARNESS_RESULT_KIND",
    "SCHEMA_VERSION",
    "run_harness_repair",
]
