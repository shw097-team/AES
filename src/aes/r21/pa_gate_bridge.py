"""Thin AES bridge to the PA-ASES r21 policy gate contract (WP-PP-04).

The gate implementation lives in ``AES-PA-ASES/src/pa_ases/policy_gate.py``;
this module only resolves the pinned child runtime and exposes the pre-effect
verification seam for ``aes.effects_v2.begin_effect``.  It adds no second
gate, runtime, or authority source.
"""
from __future__ import annotations

from typing import Any, Callable

from ..child_runtime import load_pa_module


def get_policy_gate():
    return load_pa_module("policy_gate")


def pre_effect_verify(**kwargs: Any) -> dict[str, Any]:
    """Delegate to PA-ASES policy_gate.pre_effect_verify (fail-closed)."""
    try:
        return get_policy_gate().pre_effect_verify(**kwargs)
    except Exception as exc:  # noqa: BLE001 - bridge never fails open
        return {
            "ok": False,
            "outcome": "DENY_FORBID",
            "error_code": "POLICY_GATE_CRASH",
            "message": f"PA policy gate unavailable: {exc}",
            "fail_closed": True,
            "claim_ceiling": "TEST_ENV_ONLY",
            "host_authenticity_verified": False,
        }


def make_pre_effect_verifier(**config: Any) -> Callable[[Any], dict[str, Any]]:
    """Return a callback usable directly as effects_v2.begin_effect(policy_verifier=...).

    The effects_v2 request contains effect metadata, not PA gate kwargs.  This
    adapter extracts only the explicitly supported policy request fields and
    never forwards arbitrary keys to ``pre_effect_verify``.
    """
    allowed = {
        "mission_id", "expected_policy_pack_digest", "expected_input_digest",
        "effect_id", "receipt", "receipt_loader", "ticket", "grant", "chain",
        "require_ticket", "require_grant",
    }
    aliases = {
        "policy_receipt": "receipt",
        "policy_pack_digest": "expected_policy_pack_digest",
        "policy_input_digest": "expected_input_digest",
        "policy_chain": "chain",
        "policy_ticket": "ticket",
        "policy_grant": "grant",
    }

    def verify(request: Any = None) -> dict[str, Any]:
        try:
            merged = dict(config)
            if request is not None:
                if not isinstance(request, dict):
                    raise ValueError("effect request must be an object")
                for key in ("mission_id", "effect_id"):
                    if request.get(key) is not None:
                        merged[key] = request[key]
                for src, dst in aliases.items():
                    if src in request and dst not in merged:
                        merged[dst] = request[src]
            kwargs = {key: value for key, value in merged.items() if key in allowed}
            return pre_effect_verify(**kwargs)
        except Exception as exc:  # noqa: BLE001 - adapter never fails open
            return {
                "ok": False,
                "outcome": "DENY_FORBID",
                "error_code": "POLICY_GATE_CRASH",
                "message": f"PA policy gate adapter fault: {exc}",
                "fail_closed": True,
                "claim_ceiling": "TEST_ENV_ONLY",
                "host_authenticity_verified": False,
            }

    return verify


def evaluate_gate_phase(phase: str, **kwargs: Any) -> dict[str, Any]:
    return get_policy_gate().evaluate_gate_phase(phase, **kwargs)


__all__ = [
    "get_policy_gate",
    "pre_effect_verify",
    "make_pre_effect_verifier",
    "evaluate_gate_phase",
]
