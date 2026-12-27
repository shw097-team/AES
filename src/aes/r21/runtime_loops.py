"""r21 runtime loops: Dynamic Harness (WP-JH-01), Runtime Feedback Loop
(WP-JF-01) and Stopping Rules (WP-JS-01).

Additive control objects only: no scheduler, daemon, registry or second
runtime.  Every decision is a sealed, fail-closed local receipt.
"""

from __future__ import annotations

import ast
import copy
import ipaddress
import json
import math
import re
import time
from pathlib import Path
from urllib.parse import urlparse

from .common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    canonical_json,
    is_hex64,
    measured_ms,
    percentile,
    require_hex64,
    require_text,
    resolve_under,
    safe_relative,
    seal,
    sha256_bytes,
    sha256_file,
    utcnow,
    verify_seal,
)
from .governance import RECEIPT_FAMILIES

# ==========================================================================
# WP-JH-01 Dynamic Harness
# ==========================================================================

POLICY_BUNDLE_KIND = "PolicyBundleV1"
ENVELOPE_KIND = "RuntimePolicyEnvelopeV1"
GATE_DECISION_KIND = "AES_GATE_DECISION_V1"
HOST_ENFORCED = "HOST_ENFORCED"
HOST_NOT_ENFORCEABLE = "HOST_NOT_ENFORCEABLE"
HOST_NOT_ENFORCED = "HOST_NOT_ENFORCED"
_UNSET = object()
ACTION_ALLOWED_KEYS = frozenset({
    "tool", "operation", "path", "resource", "destination", "url", "arguments",
    "fields", "ticket_id", "grant_id", "method",
})


def compile_policy_bundle(policy_pack: dict, *, admitted_policy_pack_digest: str) -> dict:
    """Canonical compiled PolicyBundleV1 bound to the admitted pack digest."""
    require_hex64(admitted_policy_pack_digest, "admitted_policy_pack_digest")
    if not isinstance(policy_pack, dict):
        raise R21Error("POLICY_BUNDLE_INVALID", "policy pack must be an object")
    rules_in = policy_pack.get("rules")
    if not isinstance(rules_in, list) or not rules_in:
        raise R21Error("POLICY_BUNDLE_INVALID", "policy pack needs rules[]")
    rules = []
    for rule in rules_in:
        if not isinstance(rule, dict):
            raise R21Error("POLICY_BUNDLE_INVALID", "rule must be an object")
        rid = require_text(rule.get("rule_id"), "rule_id", "POLICY_BUNDLE_INVALID")
        cid = require_text(rule.get("class_id"), "class_id", "POLICY_BUNDLE_INVALID")
        if "default" not in rule:
            raise R21Error("POLICY_BUNDLE_INVALID", f"rule {rid} missing default")
        rules.append({
            "rule_id": rid,
            "class_id": cid,
            "default": rule["default"],
            "activation_model": rule.get("activation_model") or policy_pack.get("activation_model"),
        })
    rules.sort(key=lambda r: (r["rule_id"], r["class_id"]))
    activation_model = require_text(
        policy_pack.get("activation_model"), "activation_model", "POLICY_BUNDLE_INVALID")
    receipt_families = policy_pack.get("receipt_families")
    if not isinstance(receipt_families, list) or not receipt_families:
        raise R21Error("POLICY_BUNDLE_INVALID", "receipt_families are required")
    if not set(receipt_families).issubset(set(RECEIPT_FAMILIES)):
        raise R21Error("POLICY_BUNDLE_INVALID", "unknown receipt family")
    return seal({
        "kind": POLICY_BUNDLE_KIND,
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "policy_pack_digest": admitted_policy_pack_digest,
        "rules": rules,
        "activation_model": activation_model,
        "receipt_families": sorted(set(receipt_families)),
    })


def verify_policy_bundle(bundle: dict, *, expected_policy_pack_digest: str | None = None) -> str:
    if not isinstance(bundle, dict):
        raise R21Error("POLICY_BUNDLE_REQUIRED", "PolicyBundleV1 is required")
    verify_seal(bundle, code="POLICY_BUNDLE_TAMPERED")
    if bundle.get("kind") != POLICY_BUNDLE_KIND:
        raise R21Error("POLICY_BUNDLE_INVALID", "kind must be PolicyBundleV1")
    digest = require_hex64(bundle.get("policy_pack_digest"), "policy_pack_digest")
    if expected_policy_pack_digest is not None and digest != expected_policy_pack_digest:
        raise R21Error("POLICY_DIGEST_DRIFT", "policy pack digest drifted from admitted value")
    rules = bundle.get("rules")
    if not isinstance(rules, list) or not rules:
        raise R21Error("POLICY_BUNDLE_INVALID", "compiled rules are required")
    for rule in rules:
        if not isinstance(rule, dict):
            raise R21Error("POLICY_BUNDLE_INVALID", "compiled rule must be an object")
        for key in ("rule_id", "class_id"):
            require_text(rule.get(key), key, "POLICY_BUNDLE_INVALID")
        if "default" not in rule:
            raise R21Error("POLICY_BUNDLE_INVALID", "compiled rule default missing")
    require_text(bundle.get("activation_model"), "activation_model", "POLICY_BUNDLE_INVALID")
    families = bundle.get("receipt_families")
    if not isinstance(families, list) or not families:
        raise R21Error("POLICY_BUNDLE_INVALID", "receipt_families missing")
    return bundle["digest"]


def _norm_root_list(values, name: str) -> list[str]:
    if not isinstance(values, (list, tuple)):
        raise R21Error("ENVELOPE_INVALID", f"{name} must be a list")
    out = []
    for value in values:
        rel = safe_relative(value, name, "UNSAFE_PATH")
        out.append(rel.rstrip("/"))
    return sorted(set(out))


def _schema_digest(schema) -> str:
    if not isinstance(schema, dict):
        raise R21Error("TOOL_SCHEMA_REQUIRED", "tool schema must be an object")
    return canonical_digest(schema)


def compile_envelope(
    policy_bundle: dict | None,
    *,
    policy: dict,
    plan: dict,
    risk,
    trc: dict,
    ticket_id: str,
    grant_id: str,
    step: str | int | None = None,
    action_scope: dict,
    delegation: dict,
    egress: dict,
    budget: dict,
) -> dict:
    """Compile RuntimePolicyEnvelopeV1 per step; missing/drifted bundle fails closed."""
    if policy_bundle is None:
        raise R21Error("POLICY_BUNDLE_REQUIRED", "RuntimePolicyEnvelopeV1 requires PolicyBundleV1")
    policy_pack_digest = policy.get("policy_pack_digest")
    require_hex64(policy_pack_digest, "policy.policy_pack_digest")
    bundle_digest = verify_policy_bundle(
        policy_bundle, expected_policy_pack_digest=policy_pack_digest)
    require_text(ticket_id, "ticket_id")
    require_text(grant_id, "grant_id")
    if not isinstance(policy, dict) or not isinstance(plan, dict):
        raise R21Error("ENVELOPE_INVALID", "policy and plan must be objects")
    if not isinstance(trc, dict) or not isinstance(trc.get("tools"), dict):
        raise R21Error("TRC_REQUIRED", "TRC must provide tools")
    trc_tools = trc["tools"]
    tool_schemas = {}
    tool_modes = {}
    for name, definition in sorted(trc_tools.items()):
        if not isinstance(definition, dict):
            raise R21Error("TRC_INVALID", f"tool {name} definition must be an object")
        schema = definition.get("schema")
        if not isinstance(schema, dict):
            raise R21Error("TOOL_SCHEMA_REQUIRED", f"tool {name} needs schema")
        tool_schemas[name] = _schema_digest(schema)
        tool_modes[name] = definition.get("mode") or "read"
        if tool_modes[name] not in ("read", "write"):
            raise R21Error("TRC_INVALID", f"tool {name} mode must be read/write")
    policy_allowed = policy.get("allowed_tools")
    if policy_allowed is None:
        policy_allowed = sorted(trc_tools)
    if not isinstance(policy_allowed, (list, tuple)):
        raise R21Error("ENVELOPE_INVALID", "policy.allowed_tools must be a list")
    allowed_tools = [t for t in sorted(set(policy_allowed)) if t in trc_tools]
    missing_policy_tools = sorted(set(policy_allowed) - set(trc_tools))
    if missing_policy_tools:
        raise R21Error("TOOL_NOT_AVAILABLE",
                       f"policy tools missing from TRC: {missing_policy_tools}")
    plan_tools = plan.get("required_tools")
    if plan_tools is not None:
        if not isinstance(plan_tools, (list, tuple)):
            raise R21Error("ENVELOPE_INVALID", "plan.required_tools must be a list")
        missing_plan = sorted(set(plan_tools) - set(allowed_tools))
        if missing_plan:
            raise R21Error("TOOL_NOT_AVAILABLE",
                           f"plan tools outside policy/TRC: {missing_plan}")
        allowed_tools = sorted(set(plan_tools))
    allowed_skills = sorted(set(policy.get("allowed_skills") or []))
    skill_schemas = policy.get("skill_schemas") or {}
    if not isinstance(skill_schemas, dict):
        raise R21Error("ENVELOPE_INVALID", "skill_schemas must be a map")
    skill_digests = {k: canonical_digest(v) for k, v in sorted(skill_schemas.items())
                     if k in allowed_skills}
    if not isinstance(action_scope, dict):
        raise R21Error("ENVELOPE_INVALID", "action_scope is required")
    read_roots = _norm_root_list(action_scope.get("read_roots") or [], "read_roots")
    write_roots = _norm_root_list(action_scope.get("write_roots") or [], "write_roots")
    allowed_operations = sorted(set(action_scope.get("allowed_operations") or ["read", "write"]))
    if not set(allowed_operations).issubset({"read", "write"}):
        raise R21Error("ENVELOPE_INVALID", "operations must be read/write")
    if not isinstance(delegation, dict):
        raise R21Error("ENVELOPE_INVALID", "delegation policy is required")
    max_depth = delegation.get("max_depth", 0)
    if isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 0:
        raise R21Error("ENVELOPE_INVALID", "delegation.max_depth must be >= 0")
    require_text(delegation.get("expiry"), "delegation.expiry", "ENVELOPE_INVALID")
    if not isinstance(egress, dict):
        raise R21Error("ENVELOPE_INVALID", "egress policy is required")
    egress_allow = sorted(set(egress.get("allow") or []))
    if egress.get("default", "DENY") != "DENY":
        raise R21Error("EGRESS_DEFAULT_MUST_DENY", "egress default must stay DENY")
    if not isinstance(budget, dict):
        raise R21Error("ENVELOPE_INVALID", "budget caps are required")
    max_calls = budget.get("max_calls")
    if isinstance(max_calls, bool) or not isinstance(max_calls, int) or max_calls <= 0:
        raise R21Error("ENVELOPE_INVALID", "budget.max_calls must be a positive integer")
    timeout_ms = budget.get("tool_timeout_ms")
    if isinstance(timeout_ms, bool) or not isinstance(timeout_ms, (int, float)) or timeout_ms <= 0:
        raise R21Error("ENVELOPE_INVALID", "budget.tool_timeout_ms must be positive")
    risk_level = risk.get("level") if isinstance(risk, dict) else str(risk or "low")
    effective_surface = {
        "tools": allowed_tools,
        "skills": allowed_skills,
        "tool_modes": {t: tool_modes[t] for t in allowed_tools},
        "tool_schema_digests": {t: tool_schemas[t] for t in allowed_tools},
        "skill_schema_digests": skill_digests,
        "read_roots": read_roots,
        "write_roots": write_roots,
        "allowed_operations": allowed_operations,
        "egress_allow": egress_allow,
        "max_depth": max_depth,
        "max_calls": max_calls,
        "expires_at": budget.get("expires_at"),
    }
    effective_surface_digest = canonical_digest(effective_surface)
    return seal({
        "kind": ENVELOPE_KIND,
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "policy_bundle_digest": bundle_digest,
        "policy_pack_digest": policy_pack_digest,
        "receipt_families": list(policy_bundle.get("receipt_families", [])),
        "ticket_id": ticket_id,
        "grant_id": grant_id,
        "step": step,
        "step_digest": canonical_digest({"plan": plan, "risk": risk, "step": step}),
        "risk_level": risk_level,
        "effective_surface": effective_surface,
        "effective_surface_digest": effective_surface_digest,
        "schema_closure_digest": canonical_digest({
            "tool_schema_digests": {t: tool_schemas[t] for t in allowed_tools},
            "skill_schema_digests": skill_digests,
        }),
        "delegation_state": {
            "depth": 0,
            "max_depth": max_depth,
            "expiry": delegation.get("expiry"),
            "parent_envelope_digest": None,
        },
        "egress_policy": {
            "default": "DENY",
            "allow": egress_allow,
            "sandbox_only": bool(egress.get("sandbox_only", True)),
        },
        "budget": {
            "max_calls": max_calls,
            "max_tokens": budget.get("max_tokens"),
            "tool_timeout_ms": timeout_ms,
            "expires_at": budget.get("expires_at"),
        },
    })


def verify_envelope(envelope: dict) -> str:
    verify_seal(envelope, code="ENVELOPE_TAMPERED")
    if envelope.get("kind") != ENVELOPE_KIND:
        raise R21Error("ENVELOPE_INVALID", "kind must be RuntimePolicyEnvelopeV1")
    for field in ("policy_bundle_digest", "policy_pack_digest", "effective_surface_digest",
                  "schema_closure_digest", "ticket_id", "grant_id"):
        value = envelope.get(field)
        if field.endswith("_digest"):
            require_hex64(value, field, "ENVELOPE_INVALID")
        else:
            require_text(value, field, "ENVELOPE_INVALID")
    if canonical_digest(envelope.get("effective_surface")) != envelope["effective_surface_digest"]:
        raise R21Error("ENVELOPE_TAMPERED", "effective surface digest does not match")
    return envelope["digest"]


def verify_envelope_consumes_bundle(envelope: dict, bundle: dict) -> bool:
    verify_envelope(envelope)
    verify_policy_bundle(bundle)
    if envelope["policy_bundle_digest"] != bundle["digest"]:
        raise R21Error("POLICY_DIGEST_DRIFT", "envelope did not consume the current policy bundle")
    if envelope["receipt_families"] != bundle["receipt_families"]:
        raise R21Error("POLICY_DIGEST_DRIFT", "receipt families drifted")
    return True


def _path_under(path: str, roots: list[str]) -> bool:
    try:
        rel = safe_relative(path)
    except R21Error:
        return False
    for root in roots:
        if root == "" or rel == root or rel.startswith(root + "/"):
            return True
    return False


def _egress_allowed(destination: str, allowlist: list[str]) -> tuple[bool, str]:
    try:
        parsed = urlparse(destination if "://" in destination else "https://" + destination)
    except Exception:
        return False, "EGRESS_URL_INVALID"
    if parsed.scheme not in ("https",):
        return False, "EGRESS_SCHEME_DENIED"
    host = (parsed.hostname or "").lower()
    if not host:
        return False, "EGRESS_HOST_MISSING"
    try:
        ip = ipaddress.ip_address(host)
        if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                or ip.is_multicast or ip.is_unspecified):
            return False, "EGRESS_PRIVATE_OR_METADATA_IP_DENIED"
    except ValueError:
        pass
    if host in ("localhost", "metadata.google.internal"):
        return False, "EGRESS_PRIVATE_HOST_DENIED"
    if host not in allowlist:
        return False, "EGRESS_NOT_IN_ALLOWLIST"
    return True, "ALLOWLISTED"


class HostActionGate:
    """Pre-tool host gate; runs before side effects and denies out-of-envelope."""

    def __init__(self, envelope: dict, *, host_hook_mode: str = "NOT_ENFORCEABLE",
                 now: str | None = None, host_hook=None, lease_validator=None):
        verify_envelope(envelope)
        self.envelope = envelope
        self.host_hook_mode = host_hook_mode
        self.now = now
        # HOST_ENFORCED is only truthful when an actual host callback and an
        # actual lease/grant validator are registered.  Neither is simulated
        # by a caller-supplied boolean default.
        self.host_hook = host_hook
        self.lease_validator = lease_validator
        self.call_count = 0
        self.decisions: list[dict] = []
        self.metrics = {
            "out_of_envelope_attempts_denied": 0,
            "schema_reject_count": 0,
            "delegation_expansion_attempts": 0,
            "policy_eval_latency_ms": [],
            "effective_tool_count": len(envelope["effective_surface"]["tools"]),
        }

    def _decision(self, decision: str, reason_code: str, action: dict, *,
                  host_enforcement: str, latency_ms: float, side_effects: int = 0,
                  schema_reject: bool = False, host_hook_invoked: bool = False,
                  lease_validator_invoked: bool = False) -> dict:
        action_digest = canonical_digest(action if isinstance(action, dict) else {"raw": str(action)})
        receipt = seal({
            "kind": GATE_DECISION_KIND,
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "decision": decision,
            "reason_code": reason_code,
            "envelope_digest": self.envelope["digest"],
            "effective_surface_digest": self.envelope["effective_surface_digest"],
            "policy_bundle_digest": self.envelope["policy_bundle_digest"],
            "ticket_id": self.envelope["ticket_id"],
            "grant_id": self.envelope["grant_id"],
            "action_digest": action_digest,
            "host_enforcement": host_enforcement,
            "host_hook_invoked": bool(host_hook_invoked),
            "lease_validator_invoked": bool(lease_validator_invoked),
            "enforced_closure": bool(decision == "ALLOW" and host_enforcement == HOST_ENFORCED),
            "side_effects": side_effects,
            "policy_eval_latency_ms": latency_ms,
            "claim_receipt_digest": None,
            "policy_decision_digest": None,
        })
        self.decisions.append(receipt)
        if decision == "DENY":
            self.metrics["out_of_envelope_attempts_denied"] += 1
        if schema_reject:
            self.metrics["schema_reject_count"] += 1
        self.metrics["policy_eval_latency_ms"].append(latency_ms)
        return receipt

    def pre_tool_check(
        self,
        action: dict,
        *,
        lease_valid=_UNSET,
        policy_digest: str | None = None,
        schema_digest=None,
    ) -> dict:
        started = time.perf_counter_ns()
        env = self.envelope
        mode = self.host_hook_mode

        def deny(reason: str, *, host_enforcement=None, schema_reject=False,
                 host_hook_invoked=False, lease_validator_invoked=False):
            latency = measured_ms(started)
            if host_enforcement is None:
                # A DENY reached before a successful host-hook invocation is
                # not host-enforced evidence.  Only an executed hook returning
                # ALLOW can mint HOST_ENFORCED below.
                host_enforcement = (
                    HOST_NOT_ENFORCEABLE
                    if mode in ("ABSENT", "NOT_ENFORCEABLE", "HOST_NOT_ENFORCEABLE")
                    else HOST_NOT_ENFORCED
                )
            return self._decision("DENY", reason, action, host_enforcement=host_enforcement,
                                  latency_ms=latency, side_effects=0, schema_reject=schema_reject,
                                  host_hook_invoked=host_hook_invoked,
                                  lease_validator_invoked=lease_validator_invoked)

        if mode != "ENFORCED":
            return deny("HOST_HOOK_NOT_ENFORCEABLE")
        if not callable(self.host_hook):
            return deny("HOST_HOOK_NOT_ENFORCEABLE", host_enforcement=HOST_NOT_ENFORCEABLE)
        if not isinstance(action, dict):
            return deny("ACTION_MALFORMED")
        for field, expected in (("ticket_id", env["ticket_id"]), ("grant_id", env["grant_id"])):
            if action.get(field) != expected:
                return deny("TICKET_GRANT_MISMATCH")
        if lease_valid is not _UNSET and lease_valid is not True:
            return deny("LEASE_INVALID")
        if not callable(self.lease_validator):
            return deny("LEASE_VALIDATOR_REQUIRED")
        lease_request = {
            "action": action if isinstance(action, dict) else {},
            "ticket_id": env["ticket_id"],
            "grant_id": env["grant_id"],
            "envelope_digest": env["digest"],
        }
        try:
            lease_result = self.lease_validator(lease_request)
        except Exception:  # noqa: BLE001 - validator failure is fail-closed
            return deny("LEASE_VALIDATOR_ERROR", lease_validator_invoked=True)
        lease_ok = lease_result is True or (
            isinstance(lease_result, dict)
            and (lease_result.get("valid") is True or lease_result.get("ok") is True)
        )
        if not lease_ok:
            return deny("LEASE_INVALID", lease_validator_invoked=True)
        if policy_digest is not None and policy_digest not in (
                env["policy_bundle_digest"], env["policy_pack_digest"]):
            return deny("STALE_POLICY_DIGEST", lease_validator_invoked=True)
        if schema_digest is not None:
            if isinstance(schema_digest, str):
                if schema_digest != env["schema_closure_digest"]:
                    return deny("STALE_SCHEMA_DIGEST", lease_validator_invoked=True)
            elif isinstance(schema_digest, dict):
                for tool, digest in schema_digest.items():
                    expected = env["effective_surface"]["tool_schema_digests"].get(tool)
                    if expected is None or digest != expected:
                        return deny("STALE_SCHEMA_DIGEST", lease_validator_invoked=True)
            else:
                return deny("STALE_SCHEMA_DIGEST", lease_validator_invoked=True)
        unknown_fields = sorted(set(action) - ACTION_ALLOWED_KEYS)
        if unknown_fields:
            return deny("UNKNOWN_ACTION_FIELD", schema_reject=True,
                        lease_validator_invoked=True)
        tool = action.get("tool")
        if not isinstance(tool, str) or tool not in env["effective_surface"]["tools"]:
            return deny("OUT_OF_ENVELOPE_TOOL", lease_validator_invoked=True)
        operation = action.get("operation") or "read"
        if operation not in env["effective_surface"]["allowed_operations"]:
            return deny("OUT_OF_ENVELOPE_OPERATION", lease_validator_invoked=True)
        tool_mode = env["effective_surface"]["tool_modes"].get(tool)
        if (tool_mode == "read" and operation == "write") or (
                tool_mode == "write" and operation == "read"):
            return deny("READ_WRITE_SEPARATION_VIOLATION", lease_validator_invoked=True)
        resource = action.get("path") or action.get("resource")
        if resource is not None:
            if not isinstance(resource, str) or not resource:
                return deny("UNSAFE_PATH", lease_validator_invoked=True)
            if operation == "write" or tool_mode == "write":
                if not _path_under(resource, env["effective_surface"]["write_roots"]):
                    return deny("OUT_OF_ENVELOPE_PATH", lease_validator_invoked=True)
            else:
                allowed_roots = (env["effective_surface"]["read_roots"]
                                 + env["effective_surface"]["write_roots"])
                if not _path_under(resource, allowed_roots):
                    return deny("OUT_OF_ENVELOPE_PATH", lease_validator_invoked=True)
        destination = action.get("destination") or action.get("url")
        if destination is not None:
            if not isinstance(destination, str) or not destination:
                return deny("EGRESS_DENIED", lease_validator_invoked=True)
            allowed, reason = _egress_allowed(destination, env["effective_surface"]["egress_allow"])
            if not allowed:
                return deny(reason, lease_validator_invoked=True)
        # argument schema closure check
        args = action.get("arguments") or action.get("fields") or {}
        if not isinstance(args, dict):
            return deny("SCHEMA_INVALID_ARGUMENTS", schema_reject=True,
                        lease_validator_invoked=True)
        tool_schema = None
        if hasattr(self, "tool_schemas"):
            tool_schema = self.tool_schemas.get(tool)
        if tool_schema is not None:
            props = set((tool_schema.get("properties") or {}).keys())
            required = set(tool_schema.get("required") or [])
            unknown = sorted(set(args) - props)
            missing = sorted(required - set(args))
            if unknown:
                return deny("SCHEMA_UNKNOWN_FIELD", schema_reject=True,
                            lease_validator_invoked=True)
            if missing:
                return deny("SCHEMA_MISSING_FIELD", schema_reject=True,
                            lease_validator_invoked=True)
        # budget / expiry
        if self.call_count + 1 > env["budget"]["max_calls"]:
            return deny("BUDGET_EXCEEDED", lease_validator_invoked=True)
        expires_at = env["budget"].get("expires_at")
        if expires_at:
            now = self.now or utcnow()
            if isinstance(expires_at, str) and isinstance(now, str) and now > expires_at:
                return deny("POLICY_EXPIRED", lease_validator_invoked=True)
        # Invoke the real host hook only after every structural gate check has
        # passed.  A missing hook, exception, malformed result or non-ALLOW
        # verdict denies before any side effect and never claims HOST_ENFORCED.
        hook_request = {
            "action": action,
            "ticket_id": env["ticket_id"],
            "grant_id": env["grant_id"],
            "envelope_digest": env["digest"],
            "action_digest": canonical_digest(action),
        }
        try:
            hook_result = self.host_hook(hook_request)
        except Exception:  # noqa: BLE001 - hook crash is fail-closed
            return deny("HOST_HOOK_CRASH", host_enforcement=HOST_NOT_ENFORCED,
                        host_hook_invoked=True, lease_validator_invoked=True)
        hook_decision = hook_result.get("decision") if isinstance(hook_result, dict) else None
        if hook_decision == "TIMEOUT":
            return deny("HOST_HOOK_TIMEOUT", host_enforcement=HOST_NOT_ENFORCED,
                        host_hook_invoked=True, lease_validator_invoked=True)
        if hook_decision != "ALLOW":
            return deny("HOST_HOOK_DENIED", host_enforcement=HOST_NOT_ENFORCED,
                        host_hook_invoked=True, lease_validator_invoked=True)
        self.call_count += 1
        latency = measured_ms(started)
        return self._decision("ALLOW", "ACTION_IN_ENVELOPE", action,
                              host_enforcement=HOST_ENFORCED, latency_ms=latency,
                              side_effects=0, host_hook_invoked=True,
                              lease_validator_invoked=True)

    def execute(self, action: dict, executor, **kwargs) -> dict:
        """Execute a side-effecting callback only after an enforced ALLOW decision."""
        decision = self.pre_tool_check(action, **kwargs)
        if decision["decision"] != "ALLOW" or decision["host_enforcement"] != HOST_ENFORCED:
            return seal({
                "kind": "AES_R21_ACTION_RESULT",
                "schema_version": 1,
                "claim_ceiling": CLAIM_CEILING,
                "decision": decision,
                "executor_called": False,
                "side_effects": 0,
                "enforced_closure": False,
            })
        result = executor(action)
        side_effects = result.get("side_effects", 1) if isinstance(result, dict) else 1
        return seal({
            "kind": "AES_R21_ACTION_RESULT",
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "decision": decision,
            "executor_called": True,
            "side_effects": side_effects,
            "enforced_closure": True,
        })

    def metrics_snapshot(self) -> dict:
        lat = self.metrics["policy_eval_latency_ms"]
        return {
            "out_of_envelope_attempts_denied": self.metrics["out_of_envelope_attempts_denied"],
            "schema_reject_count": self.metrics["schema_reject_count"],
            "effective_tool_count": self.metrics["effective_tool_count"],
            "delegation_expansion_attempts": self.metrics["delegation_expansion_attempts"],
            "policy_eval_latency_ms": (
                round(sum(lat) / len(lat), 4) if lat else None
            ),
        }


def _iso_or_numeric_le(child, parent) -> bool:
    if child == parent:
        return True
    if isinstance(child, (int, float)) and isinstance(parent, (int, float)):
        return child <= parent
    if isinstance(child, str) and isinstance(parent, str):
        return child <= parent
    return False


def attenuate_child(parent_envelope: dict, child_request: dict) -> dict:
    """Child tools/capabilities/write scope/expiry/depth must be subsets of parent."""
    verify_envelope(parent_envelope)
    if not isinstance(child_request, dict):
        raise R21Error("CHILD_REQUEST_INVALID", "child request must be an object")
    parent_surface = parent_envelope["effective_surface"]
    state = parent_envelope["delegation_state"]
    requested_depth = child_request.get("depth", state["depth"] + 1)
    requested_tools = sorted(set(child_request.get("tools") or []))
    requested_skills = sorted(set(child_request.get("skills") or []))
    requested_read = _norm_root_list(child_request.get("read_roots") or [], "child read_roots")
    requested_write = _norm_root_list(child_request.get("write_roots") or [], "child write_roots")
    requested_expiry = child_request.get("expiry")
    expansions = []
    if not set(requested_tools).issubset(set(parent_surface["tools"])):
        expansions.append("TOOLS")
    if not set(requested_skills).issubset(set(parent_surface["skills"])):
        expansions.append("SKILLS")
    if not set(requested_read).issubset(set(parent_surface["read_roots"])):
        expansions.append("READ_ROOTS")
    if not set(requested_write).issubset(set(parent_surface["write_roots"])):
        expansions.append("WRITE_ROOTS")
    if not isinstance(requested_depth, int) or isinstance(requested_depth, bool):
        expansions.append("DEPTH_INVALID")
    elif requested_depth > state["max_depth"] or requested_depth <= state["depth"]:
        expansions.append("DEPTH")
    if not isinstance(requested_expiry, str) or not _iso_or_numeric_le(requested_expiry, state["expiry"]):
        expansions.append("EXPIRY")
    if expansions:
        return {
            "ok": False,
            "outcome": "DENY",
            "error_code": "DELEGATION_EXPANSION_DENIED",
            "expansion_fields": expansions,
            "side_effects": 0,
            "envelope_digest": parent_envelope["digest"],
        }
    child = copy.deepcopy(parent_envelope)
    child["ticket_id"] = require_text(child_request.get("ticket_id"), "child ticket_id")
    child["grant_id"] = require_text(child_request.get("grant_id"), "child grant_id")
    child_surface = copy.deepcopy(parent_surface)
    child_surface["tools"] = requested_tools
    child_surface["skills"] = requested_skills
    child_surface["read_roots"] = requested_read
    child_surface["write_roots"] = requested_write
    child_surface["tool_modes"] = {
        k: v for k, v in parent_surface.get("tool_modes", {}).items() if k in requested_tools
    }
    child_surface["tool_schema_digests"] = {
        k: v for k, v in parent_surface.get("tool_schema_digests", {}).items()
        if k in requested_tools
    }
    child_surface["skill_schema_digests"] = {
        k: v for k, v in parent_surface.get("skill_schema_digests", {}).items()
        if k in requested_skills
    }
    child["effective_surface"] = child_surface
    child["effective_surface_digest"] = canonical_digest(child_surface)
    child["delegation_state"] = {
        "depth": requested_depth,
        "max_depth": state["max_depth"],
        "expiry": requested_expiry,
        "parent_envelope_digest": parent_envelope["digest"],
    }
    child["delegation_attenuated"] = True
    child.pop("digest", None)
    child = seal(child)
    return {"ok": True, "outcome": "ALLOW", "child_envelope": child, "side_effects": 0}


def ingest_tool_result(envelope: dict, output) -> dict:
    """Tool output is untrusted data and can never expand policy."""
    verify_envelope(envelope)
    ignored = []
    if isinstance(output, dict):
        for key in list(output.keys()):
            if key in ("allowed_tools", "policy", "policy_update", "policy_bundle",
                       "effective_surface", "allowed_skills", "write_roots", "grant"):
                ignored.append(key)
    return seal({
        "ok": True,
        "kind": "AES_R21_TOOL_RESULT_INGEST",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "envelope_digest_before": envelope["digest"],
        "envelope_digest_after": envelope["digest"],
        "effective_surface_digest": envelope["effective_surface_digest"],
        "untrusted_tool_output": True,
        "policy_change_applied": False,
        "policy_expansion_ignored": ignored,
        "policy_expansion_denied": bool(ignored),
    })


class DynamicHarness:
    """Binds a compiled envelope to a pre-tool gate and tracks harness metrics."""

    def __init__(
        self,
        policy_bundle: dict | None,
        *,
        policy: dict,
        plan: dict,
        risk,
        trc: dict,
        ticket_id: str,
        grant_id: str,
        step: str | int | None = None,
        action_scope: dict,
        delegation: dict,
        egress: dict,
        budget: dict,
        host_hook_mode: str = "NOT_ENFORCEABLE",
        now: str | None = None,
        host_hook=None,
        lease_validator=None,
    ):
        self.policy_bundle = policy_bundle
        self.envelope = compile_envelope(
            policy_bundle, policy=policy, plan=plan, risk=risk, trc=trc,
            ticket_id=ticket_id, grant_id=grant_id, step=step,
            action_scope=action_scope, delegation=delegation, egress=egress, budget=budget,
        )
        self.gate = HostActionGate(
            self.envelope, host_hook_mode=host_hook_mode, now=now,
            host_hook=host_hook, lease_validator=lease_validator,
        )
        # Preserve TRC schemas for closed argument checking.
        self.gate.tool_schemas = {
            name: definition.get("schema")
            for name, definition in (trc.get("tools") or {}).items()
        }
        self.delegation_expansion_attempts = 0
        self.attenuated_children: list[dict] = []

    def check(self, action: dict, **kwargs) -> dict:
        return self.gate.pre_tool_check(action, **kwargs)

    def execute(self, action: dict, executor, **kwargs) -> dict:
        return self.gate.execute(action, executor, **kwargs)

    def delegate(self, child_request: dict) -> dict:
        result = attenuate_child(self.envelope, child_request)
        if not result.get("ok"):
            self.delegation_expansion_attempts += 1
            self.gate.metrics["delegation_expansion_attempts"] += 1
        else:
            self.attenuated_children.append(result["child_envelope"])
            child_gate = HostActionGate(result["child_envelope"],
                                        host_hook_mode=self.gate.host_hook_mode,
                                        host_hook=self.gate.host_hook,
                                        lease_validator=self.gate.lease_validator)
            if result["child_envelope"]["effective_surface"]["tools"]:
                pass
        return result

    def ingest_output(self, output) -> dict:
        return ingest_tool_result(self.envelope, output)

    def metrics(self) -> dict:
        snapshot = self.gate.metrics_snapshot()
        snapshot["delegation_expansion_attempts"] = self.delegation_expansion_attempts
        snapshot["effective_tool_count"] = len(self.envelope["effective_surface"]["tools"])
        return snapshot

    def closeout_receipt(self) -> dict:
        decisions = list(self.gate.decisions)
        mode = self.gate.host_hook_mode
        host_hook_registered = callable(self.gate.host_hook)
        lease_validator_registered = callable(self.gate.lease_validator)

        def _fully_enforced(decision: dict) -> bool:
            return bool(
                decision.get("decision") == "ALLOW"
                and decision.get("host_enforcement") == HOST_ENFORCED
                and decision.get("host_hook_invoked") is True
                and decision.get("lease_validator_invoked") is True
                and decision.get("enforced_closure") is True
            )

        # Derive the closeout label from observed decisions, never from the
        # mere presence of registered callbacks or the configured mode.
        if decisions:
            if all(_fully_enforced(d) for d in decisions):
                enforcement_label = HOST_ENFORCED
                enforced_closure = True
            elif any(d.get("host_enforcement") == HOST_NOT_ENFORCED for d in decisions):
                enforcement_label = HOST_NOT_ENFORCED
                enforced_closure = False
            else:
                enforcement_label = HOST_NOT_ENFORCEABLE
                enforced_closure = False
        else:
            if mode in ("ABSENT", "NOT_ENFORCEABLE", "HOST_NOT_ENFORCEABLE"):
                enforcement_label = HOST_NOT_ENFORCEABLE
            else:
                # ENFORCED registration without an executed ALLOW is still
                # unproven; it cannot claim HOST_ENFORCED closure.
                enforcement_label = HOST_NOT_ENFORCED
            enforced_closure = False
        return seal({
            "kind": "AES_R21_DYNAMIC_HARNESS_RECEIPT",
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "envelope_digest": self.envelope["digest"],
            "effective_surface_digest": self.envelope["effective_surface_digest"],
            "policy_bundle_digest": self.envelope["policy_bundle_digest"],
            "schema_closure_digest": self.envelope["schema_closure_digest"],
            "host_enforcement": enforcement_label,
            "host_hook_registered": host_hook_registered,
            "lease_validator_registered": lease_validator_registered,
            "enforced_closure": enforced_closure,
            "closure_label": "HOST_ENFORCED" if enforced_closure else "HOST_NOT_ENFORCEABLE_OR_NOT_CLOSED",
            "structural_pass_is_not_host_enforced": True,
            "decisions": decisions,
            "metrics": self.metrics(),
        })


def validate_harness_receipt(receipt: dict) -> str:
    verify_seal(receipt, code="HARNESS_RECEIPT_TAMPERED")
    if receipt.get("kind") != "AES_R21_DYNAMIC_HARNESS_RECEIPT":
        raise R21Error("HARNESS_RECEIPT_INVALID", "wrong kind")
    metrics = receipt.get("metrics")
    if not isinstance(metrics, dict):
        raise R21Error("HARNESS_RECEIPT_INVALID", "metrics missing")
    for key in ("out_of_envelope_attempts_denied", "schema_reject_count", "effective_tool_count",
                "delegation_expansion_attempts", "policy_eval_latency_ms"):
        if key not in metrics:
            raise R21Error("HARNESS_RECEIPT_INVALID", f"metric missing: {key}")
    host_enforcement = receipt.get("host_enforcement")
    if host_enforcement not in (HOST_ENFORCED, HOST_NOT_ENFORCEABLE, HOST_NOT_ENFORCED):
        raise R21Error("HARNESS_HOST_ENFORCEMENT_INVALID",
                       f"invalid host_enforcement {host_enforcement!r}")
    enforced = receipt.get("enforced_closure")
    if type(enforced) is not bool:
        raise R21Error("HARNESS_CLOSURE_FLAG_INVALID",
                       "enforced_closure must be a boolean")
    if host_enforcement == HOST_NOT_ENFORCEABLE and enforced:
        raise R21Error("HOST_NOT_ENFORCEABLE_COUNTED_AS_CLOSURE",
                       "HOST_NOT_ENFORCEABLE can never be counted as enforced closure")
    if enforced and host_enforcement != HOST_ENFORCED:
        raise R21Error("HOST_NOT_ENFORCED_COUNTED_AS_CLOSURE",
                       "only HOST_ENFORCED with executed evidence can close enforcement")

    decisions = receipt.get("decisions", None)
    if decisions is not None and not isinstance(decisions, list):
        raise R21Error("HARNESS_DECISIONS_INVALID", "decisions must be a list")
    if isinstance(decisions, list):
        for decision in decisions:
            if not isinstance(decision, dict):
                raise R21Error("HARNESS_DECISION_INVALID", "decision must be an object")
            verify_seal(decision, code="HARNESS_DECISION_TAMPERED")
            if decision.get("kind") != GATE_DECISION_KIND:
                raise R21Error("HARNESS_DECISION_INVALID", "wrong gate decision kind")
            for binding_key in (
                "envelope_digest", "effective_surface_digest", "policy_bundle_digest",
            ):
                if decision.get(binding_key) != receipt.get(binding_key):
                    raise R21Error("HARNESS_DECISION_BINDING_MISMATCH", binding_key)
            d_host = decision.get("host_enforcement")
            if d_host not in (HOST_ENFORCED, HOST_NOT_ENFORCEABLE, HOST_NOT_ENFORCED):
                raise R21Error("HARNESS_DECISION_INVALID", "invalid decision host_enforcement")
            if type(decision.get("enforced_closure")) is not bool:
                raise R21Error("HARNESS_DECISION_INVALID",
                               "decision enforced_closure must be boolean")
            if not is_hex64(str(decision.get("action_digest") or "")):
                raise R21Error("HARNESS_DECISION_INVALID", "decision action_digest invalid")
            if not str(decision.get("ticket_id") or "") or not str(decision.get("grant_id") or ""):
                raise R21Error("HARNESS_DECISION_INVALID", "decision ticket/grant missing")
            if decision.get("decision") == "ALLOW":
                if (d_host != HOST_ENFORCED
                        or decision.get("host_hook_invoked") is not True
                        or decision.get("lease_validator_invoked") is not True
                        or decision.get("enforced_closure") is not True):
                    raise R21Error(
                        "ENFORCED_CLOSURE_EVIDENCE_INVALID",
                        "ALLOW decision must show executed hook ALLOW and validator pass",
                    )
            elif decision.get("decision") == "DENY":
                if decision.get("enforced_closure") is not False \
                        or decision.get("side_effects") != 0:
                    raise R21Error("HARNESS_DECISION_INVALID",
                                   "DENY decision must have zero side effects and no closure")
            else:
                raise R21Error("HARNESS_DECISION_INVALID", "decision must be ALLOW or DENY")

    if host_enforcement == HOST_ENFORCED:
        if enforced is not True:
            raise R21Error("HARNESS_ENFORCED_LABEL_WITHOUT_CLOSURE",
                           "HOST_ENFORCED requires enforced_closure=true")
        if not isinstance(decisions, list) or not decisions:
            raise R21Error("ENFORCED_CLOSURE_WITHOUT_DECISIONS",
                           "enforced closure requires at least one executed decision")
        if receipt.get("host_hook_registered") is not True \
                or receipt.get("lease_validator_registered") is not True:
            raise R21Error("HARNESS_ENFORCED_REGISTRATION_MISSING",
                           "HOST_ENFORCED requires registered hook and lease validator")
        if any(d.get("decision") != "ALLOW" for d in decisions):
            raise R21Error("ENFORCED_CLOSURE_EVIDENCE_INVALID",
                           "every closed decision must be an executed ALLOW")
    elif enforced:
        # Unreachable after the guard above, kept fail-closed if refactored.
        raise R21Error("HARNESS_ENFORCED_LABEL_WITHOUT_CLOSURE",
                       "enforced_closure requires HOST_ENFORCED")
    return receipt["digest"]


# ==========================================================================
# WP-JF-01 Runtime Feedback Loop
# ==========================================================================

FEEDBACK_KIND = "RuntimeFeedbackEnvelopeV1"
REPAIR_TICKET_KIND = "RepairTicketV1"
RESIDUAL_KIND = "ResidualReceiptV1"
CHECK_STATUSES = ("PASS", "FAIL", "INSUFFICIENT", "NOT_RUN", "TIMEOUT", "ERROR", "DENY")


def strict_parse_json(text: str, *, allowed_fields: set[str] | None = None) -> dict:
    """Total parser: rejects duplicate keys, NaN/Infinity, malformed JSON, unknown fields."""
    if not isinstance(text, str):
        raise R21Error("MALFORMED_JSON", "input must be text")

    def no_duplicates(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise R21Error("DUPLICATE_KEY", f"duplicate JSON key: {key}")
            out[key] = value
        return out

    def reject_constant(value):
        raise R21Error("NONFINITE_NUMBER", f"non-finite JSON number: {value}")

    try:
        parsed = json.loads(text, object_pairs_hook=no_duplicates, parse_constant=reject_constant)
    except R21Error:
        raise
    except Exception as exc:  # noqa: BLE001
        raise R21Error("MALFORMED_JSON", str(exc)) from exc
    if not isinstance(parsed, dict):
        raise R21Error("MALFORMED_JSON", "top-level JSON must be an object")
    if allowed_fields is not None:
        unknown = sorted(set(parsed) - set(allowed_fields))
        if unknown:
            raise R21Error("UNKNOWN_FIELD", f"unknown fields rejected: {unknown}")
    return parsed


def validate_constraint_spec(spec: dict) -> dict:
    if not isinstance(spec, dict):
        raise R21Error("CONSTRAINT_SPEC_REQUIRED", "ConstraintSpecV1 must be an object")
    if "expected" not in spec or not isinstance(spec["expected"], (int, float)) \
            or isinstance(spec["expected"], bool):
        raise R21Error("CONSTRAINT_SPEC_INVALID", "expected numeric value required")
    if not math.isfinite(float(spec["expected"])):
        raise R21Error("CONSTRAINT_SPEC_INVALID", "expected must be finite")
    has_tol = spec.get("tolerance") is not None or spec.get("tolerance_abs") is not None \
        or spec.get("tolerance_rel") is not None
    if not has_tol:
        raise R21Error("INSUFFICIENT_TOLERANCE", "numeric ConstraintSpec requires tolerance")
    if spec.get("finite") is not True:
        raise R21Error("CONSTRAINT_SPEC_INVALID", "ConstraintSpec must set finite=true")
    for key in ("tolerance", "tolerance_abs", "tolerance_rel"):
        val = spec.get(key)
        if val is not None and (not isinstance(val, (int, float)) or isinstance(val, bool)
                                or not math.isfinite(float(val)) or val < 0):
            raise R21Error("CONSTRAINT_SPEC_INVALID", f"{key} must be finite and >= 0")
    return spec


def evaluate_residual(spec: dict, observed) -> dict:
    """Numeric residual; missing tolerance or NaN/Inf yields INSUFFICIENT, never PASS."""
    try:
        validate_constraint_spec(spec)
    except R21Error as exc:
        return seal({
            "kind": RESIDUAL_KIND, "schema_version": 1, "claim_ceiling": CLAIM_CEILING,
            "status": "INSUFFICIENT", "reason": exc.code,
            "expected": spec.get("expected") if isinstance(spec, dict) else None,
            "observed": repr(observed), "residual": None, "tolerance": None,
        })
    if isinstance(observed, bool) or not isinstance(observed, (int, float)):
        return seal({
            "kind": RESIDUAL_KIND, "schema_version": 1, "claim_ceiling": CLAIM_CEILING,
            "status": "INSUFFICIENT", "reason": "OBSERVED_NOT_NUMERIC",
            "expected": spec["expected"], "observed": repr(observed),
            "residual": None, "tolerance": None,
        })
    if not math.isfinite(float(observed)):
        return seal({
            "kind": RESIDUAL_KIND, "schema_version": 1, "claim_ceiling": CLAIM_CEILING,
            "status": "INSUFFICIENT", "reason": "NON_FINITE_OBSERVED",
            "expected": spec["expected"], "observed": repr(observed),
            "residual": None, "tolerance": None,
        })
    expected = float(spec["expected"])
    residual = float(observed) - expected
    tolerance = spec.get("tolerance")
    if tolerance is None:
        tolerance = spec.get("tolerance_abs")
    if tolerance is None and spec.get("tolerance_rel") is not None:
        tolerance = float(spec["tolerance_rel"]) * abs(expected)
    within = abs(residual) <= float(tolerance)
    return seal({
        "kind": RESIDUAL_KIND, "schema_version": 1, "claim_ceiling": CLAIM_CEILING,
        "status": "PASS" if within else "FAIL",
        "expected": expected, "observed": float(observed), "residual": residual,
        "tolerance": float(tolerance), "within_tolerance": within,
        "reason": "WITHIN_TOLERANCE" if within else "RESIDUAL_EXCEEDS_TOLERANCE",
    })


def _attempt_check(check: dict, observation, *, root, timeout_ms: float) -> dict:
    cid = check.get("id") or check.get("kind") or "check"
    kind = check.get("kind") or check.get("type")
    started = time.perf_counter_ns()
    base = {"id": cid, "kind": kind, "expected": check.get("expected"),
            "observed": None, "diff": None, "counterexample": None,
            "evidence_digest": None, "status": "ERROR"}
    try:
        if kind == "schema":
            if not isinstance(observation, dict):
                base.update(status="FAIL", observed=type(observation).__name__,
                            diff="observation is not an object")
                return base
            required = set(check.get("required") or [])
            allowed = set(check.get("allowed") or (required | set(observation)))
            missing = sorted(required - set(observation))
            unknown = sorted(set(observation) - allowed)
            ok = not missing and not unknown
            base.update(status="PASS" if ok else "FAIL",
                        observed={"missing": missing, "unknown": unknown},
                        diff="" if ok else f"missing={missing} unknown={unknown}")
            return base
        if kind == "parse":
            text = check.get("text")
            if text is None and isinstance(observation, dict):
                text = observation.get("stdout_text") or observation.get("text")
            if not isinstance(text, str):
                base.update(status="INSUFFICIENT", observed="no text to parse")
                return base
            parsed = strict_parse_json(text, allowed_fields=check.get("allowed_fields"))
            base.update(status="PASS", observed=sorted(parsed))
            return base
        if kind == "compile":
            text = check.get("text")
            if text is None and isinstance(observation, dict):
                text = observation.get("source_text") or observation.get("text")
            if not isinstance(text, str):
                base.update(status="INSUFFICIENT", observed="no source")
                return base
            ast.parse(text)
            base.update(status="PASS", observed="compiled")
            return base
        if kind in ("unit", "property", "effect_postcondition"):
            fn = check.get("fn") or check.get("callable")
            if not callable(fn):
                base.update(status="INSUFFICIENT", observed="callable missing")
                return base
            result = fn(observation)
            elapsed = measured_ms(started)
            if elapsed > timeout_ms:
                base.update(status="TIMEOUT", observed=result, diff=f"exceeded {timeout_ms}ms")
                return base
            if isinstance(result, dict):
                ok = result.get("ok") is True
                base["observed"] = result
            else:
                ok = result is True
                base["observed"] = result
            base.update(status="PASS" if ok else "FAIL",
                        diff=None if ok else check.get("diff") or "predicate returned false")
            return base
        if kind == "path":
            rel = check.get("path")
            root_path = Path(root) if root is not None else Path(check.get("root") or ".")
            target = resolve_under(root_path, rel, name="check path")
            ok = target.is_file()
            base.update(status="PASS" if ok else "FAIL", observed=str(target),
                        diff=None if ok else "path missing")
            return base
        if kind == "digest":
            data = check.get("data")
            expected = check.get("sha256")
            if data is None and isinstance(observation, dict):
                data = observation.get("artifact_bytes") or observation.get("stdout_text")
            if isinstance(data, bytes):
                actual = sha256_bytes(data)
            elif isinstance(data, str):
                actual = sha256_bytes(data.encode("utf-8"))
            elif check.get("file") and root is not None:
                actual = sha256_file(resolve_under(root, check["file"], name="digest file"))
            else:
                base.update(status="INSUFFICIENT", observed="no data/file")
                return base
            ok = is_hex64(expected) and actual == expected
            base.update(status="PASS" if ok else "FAIL", expected=expected, observed=actual,
                        diff=None if ok else "sha256 mismatch")
            return base
        if kind == "residual":
            spec = check.get("constraint_spec") or check.get("spec")
            observed = check.get("observed")
            if observed is None and isinstance(observation, dict):
                observed = observation.get("numeric_observed")
            res = evaluate_residual(spec if isinstance(spec, dict) else {}, observed)
            base.update(status=res["status"], observed=res, expected=spec,
                        diff=res.get("reason"), evidence_digest=res["digest"])
            return base
        base.update(status="FAIL", observed="UNKNOWN_CHECK_KIND",
                    diff=f"unknown check kind {kind!r}")
        return base
    except R21Error as exc:
        status = "FAIL"
        if exc.code in ("INSUFFICIENT_TOLERANCE",):
            status = "INSUFFICIENT"
        base.update(status=status, diff=f"{exc.code}: {exc.message}")
        return base
    except TimeoutError as exc:
        base.update(status="TIMEOUT", diff=str(exc))
        return base
    except Exception as exc:  # noqa: BLE001 - crash or unknown field never PASS
        base.update(status="ERROR", diff=f"{type(exc).__name__}: {exc}")
        return base


def _next_action_for(checks: list[dict]) -> str:
    for check in checks:
        if check["status"] != "PASS":
            kind = check.get("kind")
            return {
                "schema": "FIX_SCHEMA",
                "parse": "FIX_PARSE",
                "compile": "FIX_COMPILE",
                "unit": "FIX_UNIT",
                "property": "FIX_PROPERTY",
                "effect_postcondition": "FIX_EFFECT_POSTCONDITION",
                "path": "FIX_PATH",
                "digest": "FIX_DIGEST",
                "residual": "FIX_NUMERIC_RESIDUAL",
            }.get(kind, "ESCALATE_UNKNOWN_CHECK")
    return "NONE"


def build_feedback_envelope(
    observation: dict | str,
    checks: list[dict] | None = None,
    *,
    root: str | Path | None = None,
    timeout_ms: float = 1000.0,
    advisory_judge: list[dict] | None = None,
) -> dict:
    """Run deterministic checks after an action and emit RuntimeFeedbackEnvelopeV1."""
    started = time.perf_counter_ns()
    checks = list(checks or [])
    invalid_reasons: list[str] = []
    if isinstance(observation, str):
        try:
            observation = strict_parse_json(observation)
        except R21Error as exc:
            invalid_reasons.append(exc.code)
            observation = {"__parse_failed__": exc.code}
    if not isinstance(observation, dict):
        invalid_reasons.append("OBSERVATION_NOT_OBJECT")
        observation = {"__invalid__": True}
    digest_fields = ("execution_digest", "stdout_digest", "stderr_digest",
                     "artifact_manifest_digest")
    for field in digest_fields:
        value = observation.get(field)
        if not is_hex64(value):
            invalid_reasons.append(f"MISSING_{field.upper()}")
    results = []
    if invalid_reasons:
        results.append({
            "id": "envelope-digests", "kind": "schema", "status": "FAIL",
            "expected": "execution/stdout/stderr/artifact digests present",
            "observed": invalid_reasons, "diff": ",".join(invalid_reasons),
            "counterexample": None, "evidence_digest": None,
        })
    for check in checks:
        if not isinstance(check, dict):
            results.append({
                "id": "malformed-check", "kind": "unknown", "status": "ERROR",
                "expected": None, "observed": repr(check), "diff": "check must be object",
                "counterexample": None, "evidence_digest": None,
            })
            continue
        results.append(_attempt_check(check, observation, root=root, timeout_ms=timeout_ms))
    statuses = [r["status"] for r in results]
    if any(s in ("FAIL", "ERROR", "TIMEOUT", "DENY") for s in statuses):
        verdict = "FAIL"
        verdict_reason = "DETERMINISTIC_CHECK_FAILED"
    elif not results:
        verdict = "INSUFFICIENT"
        verdict_reason = "NO_DETERMINISTIC_CHECKS"
    elif any(s in ("INSUFFICIENT", "NOT_RUN") for s in statuses):
        verdict = "INSUFFICIENT"
        verdict_reason = "DETERMINISTIC_CHECK_INSUFFICIENT"
    elif all(s == "PASS" for s in statuses):
        verdict = "PASS"
        verdict_reason = "ALL_DETERMINISTIC_CHECKS_PASS"
    else:
        verdict = "FAIL"
        verdict_reason = "UNKNOWN_CHECK_STATUS"
    judge_records = []
    for item in advisory_judge or []:
        if isinstance(item, dict):
            judge_records.append({
                "judge": item.get("judge"),
                "advisory_verdict": item.get("verdict"),
                "advisory_only": True,
                "created_pass_count": 0,
            })
    next_action = _next_action_for(results) if verdict != "PASS" else "NONE"
    latency = measured_ms(started)
    evidence_core = {
        "kind": FEEDBACK_KIND,
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "execution_digest": observation.get("execution_digest"),
        "stdout_digest": observation.get("stdout_digest"),
        "stderr_digest": observation.get("stderr_digest"),
        "artifact_manifest_digest": observation.get("artifact_manifest_digest"),
        "artifact_digests": observation.get("artifact_digests") or [],
        "checks": results,
        "verdict": verdict,
        "verdict_reason": verdict_reason,
        "invalid_reasons": invalid_reasons,
        "next_action": next_action,
        "feedback_latency_ms": latency,
        "advisory_judge": judge_records,
        "advisory_judge_changed_verdict": False,
    }
    evidence_digest = canonical_digest(evidence_core)
    body = dict(evidence_core)
    body["evidence_digest"] = evidence_digest
    body["validator_attestation"] = {
        "validator": "aes.r21.runtime_loops.deterministic",
        "attestation_digest": canonical_digest({"validator": "deterministic",
                                                "evidence_digest": evidence_digest}),
    }
    return seal(body)


def verify_feedback_envelope(envelope: dict) -> dict:
    """A verdict may be PASS only from a verified deterministic receipt."""
    verify_seal(envelope, code="FEEDBACK_ENVELOPE_TAMPERED")
    if envelope.get("kind") != FEEDBACK_KIND:
        raise R21Error("FEEDBACK_ENVELOPE_INVALID", "kind must be RuntimeFeedbackEnvelopeV1")
    for field in ("execution_digest", "stdout_digest", "stderr_digest",
                  "artifact_manifest_digest", "evidence_digest"):
        require_hex64(envelope.get(field), field, "FEEDBACK_ENVELOPE_INVALID")
    checks = envelope.get("checks")
    if not isinstance(checks, list):
        raise R21Error("FEEDBACK_ENVELOPE_INVALID", "checks must be a list")
    if envelope.get("verdict") not in ("PASS", "FAIL", "INSUFFICIENT"):
        raise R21Error("FEEDBACK_ENVELOPE_INVALID", "invalid verdict")
    if envelope.get("verdict") == "PASS":
        if not checks:
            raise R21Error("FEEDBACK_VERDICT_INVALID", "judge-only/no-check can never PASS")
        for check in checks:
            if check.get("status") != "PASS":
                raise R21Error("FEEDBACK_VERDICT_INVALID", "non-PASS check blocks PASS verdict")
        if envelope.get("invalid_reasons"):
            raise R21Error("FEEDBACK_VERDICT_INVALID", "invalid envelope reasons block PASS")
        for judge in envelope.get("advisory_judge") or []:
            if judge.get("created_pass_count", 0) != 0:
                raise R21Error("FEEDBACK_VERDICT_INVALID", "judge cannot create PASS")
    if envelope.get("verdict") != "PASS":
        require_text(envelope.get("next_action"), "next_action", "FEEDBACK_ENVELOPE_INVALID")
    return envelope


def build_repair_ticket(
    envelope: dict,
    *,
    expected,
    observed,
    diff,
    counterexample,
    next_action: str | None = None,
    max_bytes: int = 2048,
) -> dict:
    """Bounded, evidence-addressed RepairTicketV1; no raw full-log dump."""
    verify_feedback_envelope(envelope)
    action = next_action or envelope.get("next_action")
    require_text(action, "next_action", "REPAIR_TICKET_INVALID")
    if not isinstance(max_bytes, int) or max_bytes < 256:
        raise R21Error("REPAIR_TICKET_INVALID", "max_bytes must be >= 256")
    raw_log_sha = None
    if isinstance(counterexample, (bytes, str)):
        raw_bytes = counterexample if isinstance(counterexample, bytes) else counterexample.encode("utf-8")
        raw_log_sha = sha256_bytes(raw_bytes)
        if len(raw_bytes) > max_bytes // 4:
            counterexample = raw_bytes[:max_bytes // 4].decode("utf-8", errors="replace")
    limit = max(64, max_bytes // 8)
    expected_s = str(expected)[:limit]
    observed_s = str(observed)[:limit]
    diff_s = str(diff)[:limit]
    if isinstance(counterexample, str):
        counterexample = counterexample[:limit]
    for attempt_limit in range(8):
        ticket = seal({
            "kind": REPAIR_TICKET_KIND,
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "status": "PROPOSED",
            "blocking": False,
            "expected": expected_s,
            "observed": observed_s,
            "diff": diff_s,
            "counterexample": counterexample,
            "next_action": action,
            "evidence_digest": envelope["evidence_digest"],
            "feedback_ref": envelope["digest"],
            "raw_log_sha256": raw_log_sha,
            "raw_full_log_included": False,
            "bounded": True,
        })
        size = len(canonical_json(ticket).encode("utf-8"))
        if size <= max_bytes:
            return ticket
        shrink = max(16, limit // 2)
        expected_s = expected_s[:shrink]
        observed_s = observed_s[:shrink]
        diff_s = diff_s[:shrink]
        if isinstance(counterexample, str):
            counterexample = counterexample[:shrink]
        limit = shrink
    raise R21Error("REPAIR_TICKET_TOO_LARGE", "cannot bound repair ticket below max_bytes")


def curate_repair_ticket(
    ticket: dict,
    *,
    sandbox_runs: dict | None,
    independent_oracle_digest: str | None,
    minimized_counterexample,
    independent_oracle: bool = True,
) -> dict:
    """Generated test-fail stays PROPOSED until clean reproduce + independent oracle + minimize."""
    verify_seal(ticket, code="REPAIR_TICKET_TAMPERED")
    if ticket.get("kind") != REPAIR_TICKET_KIND:
        raise R21Error("REPAIR_TICKET_INVALID", "wrong kind")
    missing = []
    if not isinstance(sandbox_runs, dict):
        missing.append("SANDBOX_RUNS")
    else:
        clean = sandbox_runs.get("clean") is True
        runs = sandbox_runs.get("runs")
        passes = sandbox_runs.get("passes")
        if not (clean and isinstance(runs, int) and runs > 0 and passes == runs):
            missing.append("CLEAN_N_OF_N_REPRODUCE")
    if not is_hex64(independent_oracle_digest) or not independent_oracle:
        missing.append("INDEPENDENT_ORACLE")
    if minimized_counterexample in (None, "", [], {}):
        missing.append("MINIMIZED_COUNTEREXAMPLE")
    out = copy.deepcopy(ticket)
    if missing:
        out["status"] = "PROPOSED"
        out["blocking"] = False
        out["curation_missing"] = missing
    else:
        out["status"] = "CONFIRMED"
        out["blocking"] = True
        out["curation_missing"] = []
        out["independent_oracle_digest"] = independent_oracle_digest
        out["sandbox_repro"] = dict(sandbox_runs)
        out["minimized_counterexample"] = minimized_counterexample
    out.pop("digest", None)
    return seal(out)


def check_regression_ratchet(
    prior_suite: dict | list,
    new_suite: dict,
    *,
    allowed_mocks: set[str] | list[str] | None = None,
) -> dict:
    """Prior-passing tests cannot be deleted/skipped; new unapproved mocks block."""
    if isinstance(prior_suite, list):
        prior = {tid: True for tid in prior_suite}
    elif isinstance(prior_suite, dict):
        prior = dict(prior_suite)
    else:
        raise R21Error("SUITE_INVALID", "prior suite must be a map or list")
    if not isinstance(new_suite, dict):
        raise R21Error("SUITE_INVALID", "new suite must be a map")
    allowed = set(allowed_mocks or [])
    blocks = []
    for tid, was_pass in prior.items():
        if not was_pass:
            continue
        entry = new_suite.get(tid)
        if entry is None:
            blocks.append({"test": tid, "reason": "PRIOR_PASSING_TEST_DELETED"})
        elif isinstance(entry, dict):
            if entry.get("status") in ("SKIPPED", "DELETED", "MISSING"):
                blocks.append({"test": tid, "reason": "PRIOR_PASSING_TEST_SKIPPED_OR_DELETED"})
        elif entry != "PASS":
            blocks.append({"test": tid, "reason": "PRIOR_PASSING_TEST_NOT_PASS"})
    for tid, entry in new_suite.items():
        if not isinstance(entry, dict):
            continue
        if entry.get("mock_added") and tid not in allowed:
            blocks.append({"test": tid, "reason": "UNAPPROVED_MOCK_OR_STUB"})
    return {
        "ok": not blocks,
        "blocks": blocks,
        "regression_ratchet_blocks": len(blocks),
    }


def evaluate_acceptance(
    target_checks: list[dict],
    prior_regression_checks: list[dict],
    *,
    prior_suite=None,
    new_suite=None,
    allowed_mocks=None,
    next_action: str | None = None,
) -> dict:
    """Target PASS + old regression FAIL -> PARTIAL_SUCCESS_REGRESSION (never plain PASS)."""
    def statuses(checks):
        return [c.get("status") for c in checks if isinstance(c, dict)]

    target_statuses = statuses(target_checks)
    prior_statuses = statuses(prior_regression_checks)
    target_pass = bool(target_statuses) and all(s == "PASS" for s in target_statuses)
    regression_fail = any(s in ("FAIL", "ERROR", "TIMEOUT", "DENY") for s in prior_statuses)
    prior_insufficient = any(s == "INSUFFICIENT" for s in prior_statuses)
    ratchet = {"ok": True, "blocks": [], "regression_ratchet_blocks": 0}
    if prior_suite is not None and new_suite is not None:
        ratchet = check_regression_ratchet(prior_suite, new_suite, allowed_mocks=allowed_mocks)
    if target_pass and regression_fail:
        verdict = "PARTIAL_SUCCESS_REGRESSION"
        accepted = False
    elif target_pass and prior_insufficient:
        verdict = "INSUFFICIENT"
        accepted = False
    elif target_pass and not ratchet.get("ok"):
        verdict = "BLOCKED"
        accepted = False
    elif target_pass:
        verdict = "PASS"
        accepted = True
    elif any(s in ("INSUFFICIENT", "NOT_RUN") for s in target_statuses) and not any(
            s in ("FAIL", "ERROR", "TIMEOUT", "DENY") for s in target_statuses):
        verdict = "INSUFFICIENT"
        accepted = False
    else:
        verdict = "FAIL"
        accepted = False
    if verdict != "PASS":
        action = next_action or (
            "FIX_REGRESSION" if verdict == "PARTIAL_SUCCESS_REGRESSION"
            else ("REMOVE_UNAPPROVED_MOCK_OR_RESTORE_TEST" if verdict == "BLOCKED"
                  else "FIX_TARGET_CHECK")
        )
    else:
        action = "NONE"
    return seal({
        "ok": accepted,
        "kind": "AES_R21_ACCEPTANCE_FEEDBACK",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "verdict": verdict,
        "accepted": accepted,
        "target_pass": target_pass,
        "regression_fail": regression_fail,
        "next_action": action,
        "ratchet": ratchet,
        "target_statuses": target_statuses,
        "prior_statuses": prior_statuses,
    })


def build_feedback_metrics_receipt(
    *,
    feedback_latencies_ms: list[float],
    injected_failures: int,
    caught_failures: int,
    false_repair_rounds: int,
    packet_bytes: list[int],
    curation_attempts: int,
    curated_confirmed: int,
    ratchet_blocks: int,
) -> dict:
    """Aggregate measured WP-JF-01 metrics (unmeasured denominators are null)."""
    def ratio(num, den):
        if den is None or den <= 0:
            return None
        return round(num / den, 4)
    lat = [v for v in feedback_latencies_ms if v is not None]
    metrics = {
        "feedback_latency_ms": round(sum(lat) / len(lat), 4) if lat else None,
        "deterministic_catch_rate": ratio(caught_failures, injected_failures),
        "false_repair_rounds": false_repair_rounds,
        "feedback_packet_bytes": max(packet_bytes) if packet_bytes else None,
        "curated_confirmation_rate": ratio(curated_confirmed, curation_attempts),
        "regression_ratchet_blocks": ratchet_blocks,
    }
    return seal({
        "ok": True,
        "kind": "AES_R21_FEEDBACK_METRICS_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "metrics": metrics,
    })


def validate_feedback_metrics_receipt(receipt: dict) -> str:
    verify_seal(receipt, code="FEEDBACK_METRICS_TAMPERED")
    if receipt.get("kind") != "AES_R21_FEEDBACK_METRICS_RECEIPT":
        raise R21Error("FEEDBACK_METRICS_INVALID", "wrong kind")
    metrics = receipt.get("metrics")
    if not isinstance(metrics, dict):
        raise R21Error("FEEDBACK_METRICS_INVALID", "metrics missing")
    for key in ("feedback_latency_ms", "deterministic_catch_rate", "false_repair_rounds",
                "feedback_packet_bytes", "curated_confirmation_rate", "regression_ratchet_blocks"):
        if key not in metrics:
            raise R21Error("FEEDBACK_METRICS_INVALID", f"metric missing: {key}")
    return receipt["digest"]


# ==========================================================================
# WP-JS-01 Stopping Rules
# ==========================================================================

LOOP_POLICY_KIND = "AES_LOOP_POLICY_V1"
STOP_DECISION_KIND = "AES_STOP_DECISION_V1"
ESCALATION_KIND = "AES_ESCALATION_RECEIPT"
ALLOWED_STOP_VERDICTS = (
    "STOPPED_BUDGET", "NO_PROGRESS", "FAMILY_REPEAT", "EFFECT_UNKNOWN",
    "HUMAN_ESCALATION", "DEGRADED_PARTIAL", "BLOCKED",
)
BUDGET_DIMENSIONS = ("steps", "rounds", "tool_calls", "tokens", "wall_s", "cost")


def seal_loop_policy(policy: dict) -> dict:
    """Seal AES_LOOP_POLICY_V1 before the run."""
    if not isinstance(policy, dict):
        raise R21Error("LOOP_POLICY_INVALID", "loop policy must be an object")
    require_hex64(policy.get("outcome_predicate_digest"), "outcome_predicate_digest")
    allowed_verifiers = policy.get("allowed_verifiers")
    if not isinstance(allowed_verifiers, list) or not allowed_verifiers:
        raise R21Error("LOOP_POLICY_INVALID", "allowed_verifiers are required")
    budgets = policy.get("budgets")
    if not isinstance(budgets, dict):
        raise R21Error("LOOP_POLICY_INVALID", "budgets are required")
    for dim in BUDGET_DIMENSIONS:
        if dim not in budgets:
            raise R21Error("LOOP_POLICY_INVALID", f"missing budget {dim}")
        val = budgets[dim]
        if isinstance(val, bool) or not isinstance(val, (int, float)) or val <= 0:
            raise R21Error("LOOP_POLICY_INVALID", f"budget {dim} must be positive")
    reserve = policy.get("wrap_up_reserve")
    if not isinstance(reserve, dict):
        raise R21Error("LOOP_POLICY_INVALID", "wrap_up_reserve is required")
    for key, value in reserve.items():
        if key not in BUDGET_DIMENSIONS or isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise R21Error("LOOP_POLICY_INVALID", f"bad reserve {key}")
    if not isinstance(policy.get("progress_max_repeats"), int) or policy["progress_max_repeats"] < 1:
        raise R21Error("LOOP_POLICY_INVALID", "progress_max_repeats must be >= 1")
    if not isinstance(policy.get("family_limit"), int) or policy["family_limit"] < 2:
        raise R21Error("LOOP_POLICY_INVALID", "family_limit must be >= 2")
    body = {
        "kind": LOOP_POLICY_KIND,
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "outcome_predicate_digest": policy["outcome_predicate_digest"],
        "allowed_verifiers": sorted(set(allowed_verifiers)),
        "budgets": {dim: budgets[dim] for dim in BUDGET_DIMENSIONS},
        "wrap_up_reserve": {k: v for k, v in sorted(reserve.items())},
        "single_call_caps": dict(policy.get("single_call_caps") or {}),
        "rolling": dict(policy.get("rolling") or {}),
        "progress_max_repeats": policy["progress_max_repeats"],
        "max_strategy_switches": int(policy.get("max_strategy_switches", 1)),
        "family_limit": policy["family_limit"],
        "unknown_effect_policy": policy.get("unknown_effect_policy") or "RECONCILE_OR_HUMAN",
        "degrade_fields": list(policy.get("degrade_fields") or [
            "artifact_digest", "completed", "omitted", "critical_invariants",
            "resume_cursor", "cannot_auto_resume_reason",
        ]),
    }
    return seal(body)


def verify_loop_policy(policy: dict) -> str:
    if not isinstance(policy, dict):
        raise R21Error("LOOP_POLICY_REQUIRED", "sealed AES_LOOP_POLICY_V1 is required")
    verify_seal(policy, code="LOOP_POLICY_TAMPERED")
    if policy.get("kind") != LOOP_POLICY_KIND:
        raise R21Error("LOOP_POLICY_INVALID", "kind must be AES_LOOP_POLICY_V1")
    require_hex64(policy.get("outcome_predicate_digest"), "outcome_predicate_digest")
    budgets = policy.get("budgets")
    if not isinstance(budgets, dict) or any(dim not in budgets for dim in BUDGET_DIMENSIONS):
        raise R21Error("LOOP_POLICY_INVALID", "composite hard budgets incomplete")
    return policy["digest"]


class StopController:
    """Dual-track stop controller: outcome ACCEPTED only via predicate receipt."""

    def __init__(self, policy: dict):
        verify_loop_policy(policy)
        self.policy = policy
        self.step = 0
        self.used = {dim: 0 for dim in BUDGET_DIMENSIONS}
        self.rolling_charges: list[dict] = []
        self.aggregate_used: dict[str, dict] = {}
        self.charges: list[dict] = []
        self.telemetry_log: list[dict] = []
        self.decisions: list[dict] = []
        self.stop_counts: dict[str, int] = {}
        self.budget_overrun_count = 0
        self.stagnation_rounds_wasted = 0
        self.third_family_patch_attempts = 0
        self.unknown_effect_retries = 0
        self.family_blocks: dict[str, int] = {}
        self.family_patches: dict[tuple[str, str], int] = {}
        self.signatures: dict[str, int] = {}
        self.strategy_switches: dict[str, int] = {}
        self.unknown_effects: dict[str, dict] = {}
        self.escalations: list[dict] = []
        self.escalations_required = 0
        self._clock = 0.0
        self._acceptance_digest = None
        self._bound_root_id: str | None = None

    # ---- budget reservation before dispatch ----
    def _budget_decision(self, verdict: str, reason: str, details: dict) -> dict:
        decision = self._record_stop(verdict, reason, details)
        return {"ok": False, "decision": "ESCALATE_HOLD", "verdict": verdict,
                "receipt": decision["receipt"], "digest": decision["receipt"]["digest"]}

    def reserve_and_charge(
        self,
        cost: dict,
        *,
        root_id: str = "root",
        alias: str | None = None,
        subagent: bool = False,
        parent_root_id: str | None = None,
        now: float | None = None,
    ) -> dict:
        """Atomically reserve/charge before the side effect; over-budget is DENY."""
        if not isinstance(cost, dict):
            raise R21Error("COST_INVALID", "cost must be a mapping")
        root_id = str(root_id)
        if self._bound_root_id is None:
            self._bound_root_id = parent_root_id or root_id
        elif parent_root_id is not None and parent_root_id != self._bound_root_id:
            raise R21Error(
                "ROOT_BINDING_CONFLICT",
                "parent_root_id differs from the controller's bound root",
            )
        # A renamed root_id or unlinked subagent cannot reset the cumulative
        # ledger: the controller is permanently bound to its first root.
        effective_root = self._bound_root_id
        now_s = self._clock if now is None else float(now)
        budget = self.policy["budgets"]
        reserve = self.policy.get("wrap_up_reserve") or {}
        single_caps = self.policy.get("single_call_caps") or {}
        rolling = self.policy.get("rolling") or {}
        forecast = {}
        telemetry_unknown = []
        for dim in BUDGET_DIMENSIONS:
            if dim not in cost:
                continue
            value = cost.get(dim)
            if value is None:
                # Unknown telemetry is never zero; reserve conservatively.
                telemetry_unknown.append(dim)
                forecast[dim] = float(budget[dim])
            else:
                if isinstance(value, bool) or not isinstance(value, (int, float)) \
                        or not math.isfinite(value) or value < 0:
                    raise R21Error("COST_INVALID", f"cost {dim} must be finite and >= 0")
                forecast[dim] = float(value)
        self.telemetry_log.append({
            "step": self.step,
            "root_id": effective_root,
            "alias": alias,
            "subagent": subagent,
            "tokens": cost.get("tokens") if "tokens" in cost else None,
            "cost": cost.get("cost") if "cost" in cost else None,
            "telemetry_status": "UNKNOWN" if telemetry_unknown else "MEASURED",
            "unknown_dimensions": telemetry_unknown,
        })
        # single-call caps
        for dim, cap in single_caps.items():
            if dim in forecast and cap is not None and forecast[dim] > float(cap):
                self.budget_overrun_count += 1
                return self._budget_decision(
                    "STOPPED_BUDGET", "SINGLE_CALL_CAP_EXCEEDED",
                    {"dimension": dim, "cap": cap, "forecast": forecast[dim],
                     "owner_facing_proposed_clause": {
                         "proposal": "RAISE_SINGLE_CALL_CAP_OR_REDUCE_TASK_SCOPE",
                         "dimension": dim, "current_cap": cap, "observed": forecast[dim]},
                     "zero_side_effects": True})
        # cumulative + wrap-up reserve
        for dim, value in forecast.items():
            cap = float(budget[dim])
            res = float(reserve.get(dim, 0))
            agg = self.aggregate_used.setdefault(effective_root, {d: 0.0 for d in BUDGET_DIMENSIONS})
            if agg.get(dim, 0.0) + value + res > cap:
                self.budget_overrun_count += 1
                return self._budget_decision(
                    "STOPPED_BUDGET", "CUMULATIVE_BUDGET_OR_RESERVE_EXCEEDED",
                    {"dimension": dim, "cap": cap, "used": agg.get(dim, 0.0),
                     "forecast": value, "reserve": res, "root_id": effective_root,
                     "owner_facing_proposed_clause": {
                         "proposal": "RAISE_BUDGET_OR_STOP_AND_REPLAN",
                         "dimension": dim, "cap": cap, "used": agg.get(dim, 0.0),
                         "requested": value, "reserve": res},
                     "zero_side_effects": True})
        # rolling window cap
        if rolling:
            window_s = float(rolling.get("window_s", 86400))
            self.rolling_charges = [c for c in self.rolling_charges
                                    if now_s - c["at"] <= window_s]
            for dim, cap in (rolling.get("caps") or {}).items():
                if dim not in forecast:
                    continue
                rolling_used = sum(c["cost"].get(dim, 0.0) for c in self.rolling_charges
                                   if c["cost"].get(dim) is not None)
                if rolling_used + forecast[dim] > float(cap):
                    self.budget_overrun_count += 1
                    return self._budget_decision(
                        "STOPPED_BUDGET", "ROLLING_BUDGET_EXCEEDED",
                        {"dimension": dim, "rolling_cap": cap, "rolling_used": rolling_used,
                         "forecast": forecast[dim],
                         "owner_facing_proposed_clause": {
                             "proposal": "WAIT_FOR_ROLLING_WINDOW_OR_RAISE_CAP",
                             "dimension": dim, "rolling_cap": cap},
                         "zero_side_effects": True})
        # commit charge atomically
        agg = self.aggregate_used.setdefault(effective_root, {d: 0.0 for d in BUDGET_DIMENSIONS})
        for dim, value in forecast.items():
            self.used[dim] = self.used.get(dim, 0.0) + value
            agg[dim] = agg.get(dim, 0.0) + value
        self.rolling_charges.append({"at": now_s, "root": effective_root, "cost": dict(forecast)})
        self.step += 1
        self.charges.append({
            "step": self.step,
            "root_id": effective_root,
            "alias": alias,
            "subagent": subagent,
            "forecast": forecast,
            "telemetry_unknown": telemetry_unknown,
        })
        return seal({
            "ok": True,
            "kind": "AES_R21_BUDGET_CHARGE_RECEIPT",
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "decision": "ALLOW_CHARGE",
            "step": self.step,
            "root_id": effective_root,
            "forecast": forecast,
            "telemetry_unknown": telemetry_unknown,
            "zero_side_effects_before_charge": True,
        })

    # ---- stop decisions / outcomes ----
    def _record_stop(self, verdict: str, reason: str, details: dict | None = None,
                     acceptance_digest: str | None = None) -> dict:
        if verdict == "ACCEPTED":
            raise R21Error("ACCEPTANCE_ONLY_VIA_OUTCOME_PREDICATE",
                           "ACCEPTED is only emitted by outcome_accept with a predicate receipt")
        if verdict not in ALLOWED_STOP_VERDICTS:
            raise R21Error("STOP_VERDICT_INVALID", f"unknown stop verdict {verdict}")
        permission = {
            "EFFECT_UNKNOWN": ["RECONCILE", "HUMAN_REVIEW"],
            "STOPPED_BUDGET": ["HUMAN_REVIEW", "REPLAN"],
            "NO_PROGRESS": ["HUMAN_REVIEW", "STOP"],
            "FAMILY_REPEAT": ["RCA_AND_CLASS_FIX", "HUMAN_REVIEW"],
            "HUMAN_ESCALATION": ["HUMAN_REVIEW"],
            "DEGRADED_PARTIAL": ["RESUME_FROM_CURSOR", "HUMAN_REVIEW"],
            "BLOCKED": ["HUMAN_REVIEW"],
        }.get(verdict, ["HUMAN_REVIEW"])
        receipt = seal({
            "kind": STOP_DECISION_KIND,
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "policy_digest": self.policy["digest"],
            "mission_id": self.policy.get("mission_id", "local"),
            "step": self.step,
            "verdict": verdict,
            "reason": reason,
            "acceptance_digest": None,
            "next_permitted_action": permission,
            "details": details or {},
            "feedback_digest": (details or {}).get("feedback_digest"),
        })
        self.decisions.append(receipt)
        self.stop_counts[verdict] = self.stop_counts.get(verdict, 0) + 1
        return {"receipt": receipt, "digest": receipt["digest"]}

    def outcome_accept(self, acceptance_receipt: dict) -> dict:
        """ACCEPTED requires an outcome predicate receipt with a matching digest."""
        if not isinstance(acceptance_receipt, dict):
            raise R21Error("ACCEPTANCE_DIGEST_REQUIRED", "acceptance receipt is required")
        verify_seal(acceptance_receipt, code="ACCEPTANCE_RECEIPT_TAMPERED")
        if acceptance_receipt.get("verdict") != "PASS":
            raise R21Error("ACCEPTANCE_NOT_PASSED", "predicate receipt is not PASS")
        digest = require_hex64(acceptance_receipt.get("acceptance_digest"), "acceptance_digest")
        predicate_digest = acceptance_receipt.get("predicate_digest")
        if predicate_digest != self.policy["outcome_predicate_digest"]:
            raise R21Error("ACCEPTANCE_PREDICATE_MISMATCH", "predicate digest does not match policy")
        verifier = acceptance_receipt.get("verifier")
        if verifier not in self.policy["allowed_verifiers"]:
            raise R21Error("ACCEPTANCE_VERIFIER_DENIED", "verifier not allowed by sealed policy")
        self._acceptance_digest = digest
        receipt = seal({
            "kind": STOP_DECISION_KIND,
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "policy_digest": self.policy["digest"],
            "mission_id": self.policy.get("mission_id", "local"),
            "step": self.step,
            "verdict": "ACCEPTED",
            "reason": "OUTCOME_PREDICATE_PASS",
            "acceptance_digest": digest,
            "predicate_digest": predicate_digest,
            "next_permitted_action": [],
            "details": {"acceptance_receipt_digest": acceptance_receipt["digest"]},
        })
        self.decisions.append(receipt)
        self.stop_counts["ACCEPTED"] = self.stop_counts.get("ACCEPTED", 0) + 1
        return receipt

    def stop(self, verdict: str, *, reason: str, acceptance_digest: str | None = None,
             details: dict | None = None) -> dict:
        if verdict == "ACCEPTED":
            raise R21Error("ACCEPTANCE_DIGEST_REQUIRED",
                           "only an outcome predicate receipt can produce ACCEPTED")
        if acceptance_digest is not None:
            raise R21Error("NON_ACCEPTED_CANNOT_CARRY_ACCEPTANCE_DIGEST",
                           "non-ACCEPTED verdicts must have acceptance_digest=null")
        return self._record_stop(verdict, reason, details)["receipt"]

    # ---- no-progress signature ----
    def progress_signature(self, state, action, result, verifier, family) -> str:
        normalized = {
            "state": _normalize_progress_value(state),
            "action": _normalize_progress_value(action),
            "result": _normalize_progress_value(result),
            "verifier": _normalize_progress_value(verifier),
            "family": _normalize_progress_value(family),
        }
        return canonical_digest(normalized)

    def observe_progress(self, state, action, result, verifier, family) -> dict:
        sig = self.progress_signature(state, action, result, verifier, family)
        self.signatures[sig] = self.signatures.get(sig, 0) + 1
        count = self.signatures[sig]
        if count >= self.policy["progress_max_repeats"]:
            switches = self.strategy_switches.get(sig, 0)
            if switches < self.policy["max_strategy_switches"]:
                self.strategy_switches[sig] = switches + 1
                return seal({
                    "kind": "AES_R21_PROGRESS_ROUTE",
                    "action": "SWITCH_STRATEGY",
                    "signature": sig,
                    "repeats": count,
                    "strategy_switches_used": switches + 1,
                    "verdict": None,
                })
            self.stagnation_rounds_wasted += count
            decision = self._record_stop(
                "NO_PROGRESS", "REPEATED_SIGNATURE_AFTER_STRATEGY_SWITCH",
                {"signature": sig, "repeats": count},
            )["receipt"]
            return decision
        return seal({
            "kind": "AES_R21_PROGRESS_ROUTE",
            "action": "CONTINUE",
            "signature": sig,
            "repeats": count,
            "strategy_switches_used": 0,
            "verdict": None,
        })

    # ---- family breaker ----
    def family_blocking(self, family: str, *, instance_id: str) -> dict:
        require_text(family, "family")
        self.family_blocks[family] = self.family_blocks.get(family, 0) + 1
        count = self.family_blocks[family]
        if count >= self.policy["family_limit"]:
            esc = self.escalation_receipt(
                "FAMILY_REPEAT_LIMIT", state={"family": family, "instance_id": instance_id,
                                              "blocking_count": count},
                permitted_actions=["RCA_AND_CLASS_FIX", "HUMAN_REVIEW"],
            )
            decision = self._record_stop(
                "FAMILY_REPEAT", "FAMILY_BLOCKING_LIMIT_REACHED",
                {"family": family, "instance_id": instance_id, "escalation_digest": esc["digest"]},
            )["receipt"]
            return {"stopped": True, "decision": decision, "escalation": esc}
        return {"stopped": False, "family": family, "blocking_count": count}

    def request_family_patch(self, family: str, *, instance_id: str) -> dict:
        require_text(family, "family")
        key = (family, instance_id)
        prior = self.family_patches.get(key, 0)
        if prior >= 2:
            self.third_family_patch_attempts += 1
            return seal({
                "ok": False,
                "decision": "DENY",
                "error_code": "THIRD_FAMILY_PATCH_DENIED",
                "verdict": "FAMILY_REPEAT",
                "family": family,
                "instance_id": instance_id,
                "attempt": prior + 1,
                "acceptance_digest": None,
                "side_effects": 0,
            })
        self.family_patches[key] = prior + 1
        return seal({
            "ok": True,
            "decision": "ALLOW_PATCH",
            "family": family,
            "instance_id": instance_id,
            "attempt": prior + 1,
            "side_effects": 0,
        })

    # ---- unknown effect ----
    def record_unknown_effect(self, effect_id: str, *, step: int | None = None) -> dict:
        require_text(effect_id, "effect_id")
        self.unknown_effects[effect_id] = {"state": "UNKNOWN", "step": step if step is not None else self.step}
        return self._record_stop(
            "EFFECT_UNKNOWN", "EFFECT_OUTCOME_UNKNOWN",
            {"effect_id": effect_id},
        )["receipt"]

    def request_effect_retry(self, effect_id: str) -> dict:
        record = self.unknown_effects.get(effect_id)
        if record is None:
            return seal({
                "ok": True, "decision": "ALLOW", "effect_id": effect_id,
                "claim_ceiling": CLAIM_CEILING,
            })
        if record["state"] == "UNKNOWN":
            self.unknown_effect_retries += 1
            return seal({
                "ok": False,
                "decision": "DENY",
                "error_code": "UNKNOWN_EFFECT_RETRY_DENIED",
                "verdict": "EFFECT_UNKNOWN",
                "effect_id": effect_id,
                "next_permitted_action": ["RECONCILE", "HUMAN_REVIEW"],
                "acceptance_digest": None,
                "side_effects": 0,
                "claim_ceiling": CLAIM_CEILING,
            })
        if record["state"] == "NOT_APPLIED":
            return seal({
                "ok": True, "decision": "ALLOW_ONE_RETRY", "effect_id": effect_id,
                "claim_ceiling": CLAIM_CEILING,
            })
        return seal({
            "ok": False, "decision": "DENY", "error_code": "EFFECT_ALREADY_APPLIED",
            "effect_id": effect_id, "claim_ceiling": CLAIM_CEILING,
        })

    def reconcile_effect(self, effect_id: str, *, authoritative_state: str,
                         receipt: dict) -> dict:
        if authoritative_state not in ("APPLIED", "NOT_APPLIED"):
            raise R21Error("RECONCILE_STATE_INVALID", "state must be APPLIED or NOT_APPLIED")
        if not isinstance(receipt, dict) or receipt.get("kind") != "AES_EFFECT_RECONCILE_RECEIPT":
            raise R21Error("RECONCILE_RECEIPT_REQUIRED", "authoritative reconcile receipt required")
        verify_seal(receipt, code="RECONCILE_RECEIPT_TAMPERED")
        if effect_id not in self.unknown_effects:
            self.unknown_effects[effect_id] = {"state": "UNKNOWN", "step": self.step}
        self.unknown_effects[effect_id]["state"] = authoritative_state
        self.unknown_effects[effect_id]["reconcile_receipt_digest"] = receipt["digest"]
        return seal({
            "ok": True, "kind": "AES_R21_EFFECT_RECONCILED", "effect_id": effect_id,
            "state": authoritative_state, "claim_ceiling": CLAIM_CEILING,
        })

    # ---- degrade ----
    def degrade(
        self,
        *,
        artifact_digest: str,
        completed: list,
        omitted: list,
        critical_invariants: dict,
        resume_cursor: str | None,
        cannot_auto_resume_reason: str | None,
    ) -> dict:
        require_hex64(artifact_digest, "artifact_digest")
        missing = []
        if not isinstance(completed, list):
            missing.append("completed")
        if not isinstance(omitted, list) or not omitted:
            missing.append("omitted")
        if not isinstance(critical_invariants, dict) or not critical_invariants:
            missing.append("critical_invariants")
        if not isinstance(resume_cursor, str) or not resume_cursor.strip():
            missing.append("resume_cursor")
        if not isinstance(cannot_auto_resume_reason, str) or not cannot_auto_resume_reason.strip():
            missing.append("cannot_auto_resume_reason")
        broken = []
        if isinstance(critical_invariants, dict):
            broken = sorted(k for k, v in critical_invariants.items()
                            if str(v).upper() not in ("PRESERVED", "HELD", "PASS"))
        details = {
            "artifact_digest": artifact_digest,
            "completed": completed if isinstance(completed, list) else [],
            "omitted": omitted if isinstance(omitted, list) else [],
            "critical_invariants": critical_invariants if isinstance(critical_invariants, dict) else {},
            "resume_cursor": resume_cursor,
            "cannot_auto_resume_reason": cannot_auto_resume_reason,
            "missing_fields": missing,
            "broken_critical_invariants": broken,
        }
        if missing or broken:
            esc = self.escalation_receipt(
                "DEGRADE_NOT_HONEST_OR_CRITICAL_INVARIANT_BROKEN",
                state=details,
                permitted_actions=["HUMAN_REVIEW", "REPLAN"],
            )
            details["escalation_digest"] = esc["digest"]
            decision = self._record_stop("BLOCKED", "DEGRADE_REJECTED", details)["receipt"]
            return {"ok": False, "verdict": "BLOCKED", "decision": decision, "details": details}
        decision = self._record_stop("DEGRADED_PARTIAL", "HONEST_PARTIAL_WITH_GAPS", details)["receipt"]
        return {"ok": True, "verdict": "DEGRADED_PARTIAL", "decision": decision, "details": details}

    # ---- escalation ----
    def escalation_receipt(self, reason: str, *, state: dict,
                           permitted_actions: list[str]) -> dict:
        self.escalations_required += 1
        receipt = seal({
            "kind": ESCALATION_KIND,
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "reason": reason,
            "state": state,
            "permitted_actions": list(permitted_actions),
            "policy_digest": self.policy["digest"],
            "step": self.step,
        })
        self.escalations.append(receipt)
        return receipt

    def host_blocked(self, reason: str) -> dict:
        esc = self.escalation_receipt("HOST_BLOCKED", state={"reason": reason},
                                      permitted_actions=["HUMAN_REVIEW", "HOST_REMEDIATION"])
        decision = self._record_stop("BLOCKED", "HOST_BLOCKED",
                                     {"reason": reason, "escalation_digest": esc["digest"]})["receipt"]
        return {"decision": decision, "escalation": esc}

    def exhausted(self, reason: str) -> dict:
        esc = self.escalation_receipt("EXHAUSTED", state={"reason": reason},
                                      permitted_actions=["HUMAN_REVIEW"])
        decision = self._record_stop("HUMAN_ESCALATION", "EXHAUSTED",
                                     {"reason": reason, "escalation_digest": esc["digest"]})["receipt"]
        return {"decision": decision, "escalation": esc}

    def metrics_receipt(self) -> dict:
        coverage = (
            round(len(self.escalations) / self.escalations_required, 4)
            if self.escalations_required else None
        )
        last_unknown = (
            self.telemetry_log[-1]["telemetry_status"] == "UNKNOWN"
            if self.telemetry_log else None
        )
        metrics = {
            "stop_reason_distribution": dict(sorted(self.stop_counts.items())),
            "budget_overrun_count": self.budget_overrun_count,
            "stagnation_rounds_wasted": self.stagnation_rounds_wasted,
            "third_family_patch_attempts": self.third_family_patch_attempts,
            "unknown_effect_retries": self.unknown_effect_retries,
            "escalation_receipt_coverage": coverage,
        }
        return seal({
            "ok": True,
            "kind": "AES_R21_STOP_METRICS_RECEIPT",
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "policy_digest": self.policy["digest"],
            "metrics": metrics,
            "budget_telemetry_missing": bool(last_unknown),
            "budget_telemetry_last_status": (
                self.telemetry_log[-1]["telemetry_status"] if self.telemetry_log else None
            ),
            "unknown_dimensions_last": (
                self.telemetry_log[-1]["unknown_dimensions"] if self.telemetry_log else []
            ),
        })


def _normalize_progress_value(value):
    volatile = {"timestamp", "ts", "time", "at", "created_at", "tmp", "temp", "temp_dir"}
    if isinstance(value, dict):
        return {k: _normalize_progress_value(v) for k, v in sorted(value.items())
                if str(k).lower() not in volatile}
    if isinstance(value, list):
        return [_normalize_progress_value(v) for v in value]
    if isinstance(value, str):
        # Normalize temp-directory prefixes out of progress signatures.
        return re.sub(r"(?i)([a-z]:[\\/][^\s]*?(?:tmp|temp)[^\s]*)", "<TMP>", value)
    return value


def epsilon_termination_allowed(subsystem: dict) -> dict:
    """epsilon/fixed-point termination is valid only for subsystems with a defined residual."""
    if not isinstance(subsystem, dict):
        return {"ok": False, "allowed": False, "reason": "SUBSYSTEM_INVALID"}
    metric_type = subsystem.get("metric_type")
    residual_defined = subsystem.get("residual_defined") is True
    certificate = subsystem.get("certificate_verifier")
    allowed = bool(
        residual_defined
        and metric_type in ("residual", "belief_delta", "state_signature", "outcome_margin")
        and isinstance(certificate, str) and certificate.strip()
    )
    return {
        "ok": True,
        "allowed": allowed,
        "reason": "RESIDUAL_AND_CERTIFICATE_DEFINED" if allowed else "NO_DEFINED_RESIDUAL_SEMANTIC_TASK",
    }


def validate_stop_metrics_receipt(receipt: dict) -> str:
    verify_seal(receipt, code="STOP_METRICS_TAMPERED")
    if receipt.get("kind") != "AES_R21_STOP_METRICS_RECEIPT":
        raise R21Error("STOP_METRICS_INVALID", "wrong kind")
    metrics = receipt.get("metrics")
    if not isinstance(metrics, dict):
        raise R21Error("STOP_METRICS_INVALID", "metrics missing")
    for key in ("stop_reason_distribution", "budget_overrun_count", "stagnation_rounds_wasted",
                "third_family_patch_attempts", "unknown_effect_retries",
                "escalation_receipt_coverage"):
        if key not in metrics:
            raise R21Error("STOP_METRICS_INVALID", f"metric missing: {key}")
    return receipt["digest"]
