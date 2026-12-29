"""PA-ASES r21 policy gate contract (WP-PP-04 / REQ-AES-176 / AC-AES-421).

This module is the PA-ASES side of the r21 cross-repo policy contract: it
turns an ``AES_POLICY_DECISION_V1`` policy decision receipt into a
three-phase gate outcome and exposes a fail-closed pre-effect verifier that
AES ``effects_v2.begin_effect`` can call before creating an effect attempt.

Contract summary
----------------
* Representable verdicts: ``AUTO`` / ``ESCALATE`` / ``FORBID``.
* Gate outcomes: ``ALLOW`` / ``ESCALATE_HOLD`` / ``DENY_FORBID``.
  ``ESCALATE`` is a first-class gate outcome (``ESCALATE_HOLD``); it is never
  collapsed into a generic deny / verify-grant error code.
* Three-phase exit/deny matrix (``startup`` / ``task`` / ``effect``):
  ``ALLOW`` exits 0, ``ESCALATE_HOLD`` holds with its own non-zero exit code,
  ``DENY_FORBID`` denies with its own non-zero exit code.  Gate crash,
  timeout, missing/malformed/tampered/stale receipts and unknown verdicts
  fail closed to ``DENY_FORBID`` -- the gate never silently allows.
* Receipts bind the admitted ``policy_pack_digest``, ``decision_id``,
  ``input_digest``, chain head / ``prev_receipt_hash`` and ticket/grant
  decision references.  The receipt digest is recomputed over canonical JSON
  and every receipt field survives validation on a deep-copied receipt.
* No credentials or model thoughts may appear in a receipt; every emitted
  decision carries ``claim_ceiling = "TEST_ENV_ONLY"`` and
  ``host_authenticity_verified = False``.

The module uses only the standard library (``copy``, ``dataclasses``,
``hashlib``, ``re``, ``typing``) plus PA's own ``util`` helpers.  It performs
no network or filesystem I/O and reads no environment variables.
"""

from __future__ import annotations

import copy
import hashlib
import re
from dataclasses import dataclass
from typing import Any, Callable, Mapping

from .util import PaAsesError, canonical_json

__all__ = [
    "CLAIM_CEILING",
    "HOST_AUTHENTICITY_VERIFIED",
    "GENESIS_PREV_HASH",
    "PHASES",
    "VERDICT_AUTO",
    "VERDICT_ESCALATE",
    "VERDICT_FORBID",
    "VERDICTS",
    "VERDICT_TO_OUTCOME",
    "ROUTING_TO_VERDICT",
    "GATE_ALLOW",
    "GATE_ESCALATE_HOLD",
    "GATE_DENY_FORBID",
    "GATE_OUTCOMES",
    "EXIT_ALLOW",
    "EXIT_ESCALATE_HOLD",
    "EXIT_DENY_FORBID",
    "EXIT_CODES",
    "OWNER_EXCEPTION_CLASSES",
    "INTERNAL_HOLD_CLASSES",
    "REQUIRED_RECEIPT_FIELDS",
    "FORBIDDEN_RECEIPT_FIELDS",
    "PolicyReceiptError",
    "GateDecision",
    "ValidatedPolicyDecision",
    "derive_decision_id",
    "recompute_receipt_digest",
    "normalize_routing",
    "outcome_for_verdict",
    "exit_code_for_outcome",
    "process_exit_code",
    "fail_closed_deny",
    "validate_policy_decision_receipt",
    "evaluate_gate_phase",
    "pre_effect_verify",
    "make_pre_effect_verifier",
]

#: Local evidence ceiling for this gate.  Never claim more than local tests.
CLAIM_CEILING = "TEST_ENV_ONLY"
HOST_AUTHENTICITY_VERIFIED = False

POLICY_DECISION_KIND = "AES_POLICY_DECISION_V1"
PA_GATE_DECISION_KIND = "PA_POLICY_GATE_DECISION_V1"

GENESIS_PREV_HASH = "0" * 64

PHASES = ("startup", "task", "effect")

VERDICT_AUTO = "AUTO"
VERDICT_ESCALATE = "ESCALATE"
VERDICT_FORBID = "FORBID"
VERDICTS = (VERDICT_AUTO, VERDICT_ESCALATE, VERDICT_FORBID)

GATE_ALLOW = "ALLOW"
GATE_ESCALATE_HOLD = "ESCALATE_HOLD"
GATE_DENY_FORBID = "DENY_FORBID"
GATE_OUTCOMES = (GATE_ALLOW, GATE_ESCALATE_HOLD, GATE_DENY_FORBID)

VERDICT_TO_OUTCOME = {
    VERDICT_AUTO: GATE_ALLOW,
    VERDICT_ESCALATE: GATE_ESCALATE_HOLD,
    VERDICT_FORBID: GATE_DENY_FORBID,
}

# PDP routing outputs and gate outcomes are both representable routings.
ROUTING_TO_VERDICT = {
    "RUN_AUTO": VERDICT_AUTO,
    "ALLOW": VERDICT_AUTO,
    "ESCALATE_OWNER": VERDICT_ESCALATE,
    "INTERNAL_REMEDIATION": VERDICT_ESCALATE,
    "ESCALATE_HOLD": VERDICT_ESCALATE,
    "STOP_FORBIDDEN": VERDICT_FORBID,
    "DENY_FORBID": VERDICT_FORBID,
}

# Three-phase exit codes.  ALLOW proceeds (0); ESCALATE_HOLD and DENY_FORBID
# are distinct non-zero stops, so a hold is never read as a forbid or vice
# versa.
EXIT_ALLOW = 0
EXIT_ESCALATE_HOLD = 21
EXIT_DENY_FORBID = 13
EXIT_CODES = {
    GATE_ALLOW: EXIT_ALLOW,
    GATE_ESCALATE_HOLD: EXIT_ESCALATE_HOLD,
    GATE_DENY_FORBID: EXIT_DENY_FORBID,
}

OWNER_EXCEPTION_CLASSES = (
    "INTENT_CONFLICT",
    "IRREVERSIBLE_ACTION",
    "BUDGET_OVERRUN",
    "POLICY_NOT_COVERED",
)
INTERNAL_HOLD_CLASSES = (
    "FACTS_INCOMPLETE",
    "EVIDENCE_THRESHOLD_NOT_MET",
)
EXCEPTION_CLASSES = OWNER_EXCEPTION_CLASSES + INTERNAL_HOLD_CLASSES

REQUIRED_RECEIPT_FIELDS = (
    "schema_version",
    "kind",
    "decision_id",
    "seq",
    "mission_id",
    "task_id",
    "lane_id",
    "step_id",
    "policy_id",
    "policy_version",
    "policy_pack_digest",
    "decision_class",
    "rule_id",
    "verdict",
    "exception_class",
    "owner_facing",
    "routing",
    "obligations",
    "input_digest",
    "prev_receipt_hash",
    "decided_at",
    "reason_zh",
    "receipt_digest",
)

#: Receipts must never carry credentials or model thoughts (receipt_model
#: ``never_in_receipt``).  Keys are matched case-insensitively at any depth.
FORBIDDEN_RECEIPT_FIELDS = frozenset({
    "credentials", "credential", "raw_secrets", "secrets", "secret",
    "api_key", "apikey", "password", "passwd", "authorization",
    "access_token", "auth_token", "refresh_token",
    "thoughts", "thought", "chain_of_thought", "model_thoughts",
    "reasoning", "reasoning_trace", "cot",
})

_DECISION_ID_RE = re.compile(r"^dec-[0-9a-f]{24}$")
_HEX = frozenset("0123456789abcdef")


class PolicyReceiptError(PaAsesError):
    """Structured fail-closed policy receipt / gate validation error."""

    def __init__(self, code: str, message_zh: str, detail: str = ""):
        super().__init__(code, message_zh, detail)


@dataclass(frozen=True)
class GateDecision:
    """One gate outcome for one phase; JSON-serializable via ``as_dict``."""

    phase: str
    outcome: str
    exit_code: int
    allowed: bool
    hold: bool
    denied: bool
    reason: str
    verdict: str | None = None
    decision_id: str | None = None
    receipt_digest: str | None = None
    chain_head: str | None = None
    exception_class: str | None = None
    obligations: tuple[str, ...] = ()
    fail_closed: bool = False
    claim_ceiling: str = CLAIM_CEILING
    host_authenticity_verified: bool = HOST_AUTHENTICITY_VERIFIED

    @property
    def ok(self) -> bool:
        """True only for ALLOW; holds, denies and faults are never ``ok``."""
        return self.outcome == GATE_ALLOW

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": PA_GATE_DECISION_KIND,
            "phase": self.phase,
            "outcome": self.outcome,
            "exit_code": self.exit_code,
            "ok": self.ok,
            "allowed": self.allowed,
            "hold": self.hold,
            "denied": self.denied,
            "reason": self.reason,
            "verdict": self.verdict,
            "decision_id": self.decision_id,
            "receipt_digest": self.receipt_digest,
            "chain_head": self.chain_head,
            "exception_class": self.exception_class,
            "obligations": list(self.obligations),
            "fail_closed": self.fail_closed,
            "claim_ceiling": self.claim_ceiling,
            "host_authenticity_verified": self.host_authenticity_verified,
        }


@dataclass(frozen=True)
class ValidatedPolicyDecision:
    """A validated ``AES_POLICY_DECISION_V1`` receipt with bound refs."""

    receipt: dict[str, Any]
    receipt_digest: str
    decision_id: str
    verdict: str
    outcome: str
    exit_code: int
    seq: int
    mission_id: str
    task_id: str
    lane_id: str
    policy_pack_digest: str
    input_digest: str
    prev_receipt_hash: str
    chain_head: str
    exception_class: str | None
    obligations: tuple[str, ...]
    ticket_ref: dict[str, Any] | None = None
    grant_ref: dict[str, Any] | None = None
    claim_ceiling: str = CLAIM_CEILING
    host_authenticity_verified: bool = HOST_AUTHENTICITY_VERIFIED

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": PA_GATE_DECISION_KIND,
            "decision_id": self.decision_id,
            "receipt_digest": self.receipt_digest,
            "verdict": self.verdict,
            "outcome": self.outcome,
            "exit_code": self.exit_code,
            "seq": self.seq,
            "mission_id": self.mission_id,
            "task_id": self.task_id,
            "lane_id": self.lane_id,
            "policy_pack_digest": self.policy_pack_digest,
            "input_digest": self.input_digest,
            "prev_receipt_hash": self.prev_receipt_hash,
            "chain_head": self.chain_head,
            "exception_class": self.exception_class,
            "obligations": list(self.obligations),
            "claim_ceiling": self.claim_ceiling,
            "host_authenticity_verified": self.host_authenticity_verified,
        }


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_canonical(obj: Any) -> str:
    return _sha256_text(canonical_json(obj))


def _is_hex64(value: Any) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(ch in _HEX for ch in value))


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def derive_decision_id(mission_id: str, seq: int, input_digest: str,
                       policy_pack_digest: str) -> str:
    """``dec-`` + first 24 hex of SHA-256(canonical decision identity).

    Policy pack receipt_model formula:
    ``SHA-256(canonical_json({mission_id, seq, input_digest, policy_digest}))``
    where ``policy_digest`` carries the admitted policy pack digest.
    """
    payload = {
        "mission_id": mission_id,
        "seq": seq,
        "input_digest": input_digest,
        "policy_digest": policy_pack_digest,
    }
    return "dec-" + _sha256_canonical(payload)[:24]


def recompute_receipt_digest(receipt: Mapping[str, Any]) -> str:
    """SHA-256 over canonical JSON of every receipt field except ``receipt_digest``."""
    if not isinstance(receipt, Mapping):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "receipt 必須是 JSON object")
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    try:
        return _sha256_canonical(body)
    except (TypeError, ValueError) as exc:
        raise PolicyReceiptError(
            "POLICY_RECEIPT_MALFORMED", f"receipt 無法 canonical 化：{exc}",
        ) from exc


def normalize_routing(routing: Any) -> str:
    """Map a PDP routing output or gate outcome name back to a verdict."""
    if not isinstance(routing, str) or routing not in ROUTING_TO_VERDICT:
        raise PolicyReceiptError("POLICY_RECEIPT_UNKNOWN_ROUTING",
                                 f"未知 routing：{routing!r}")
    return ROUTING_TO_VERDICT[routing]


def outcome_for_verdict(verdict: Any) -> str:
    """Strict verdict -> gate outcome mapping (unknown verdict raises)."""
    if not isinstance(verdict, str) or verdict not in VERDICT_TO_OUTCOME:
        raise PolicyReceiptError("POLICY_RECEIPT_UNKNOWN_VERDICT",
                                 f"未知 verdict：{verdict!r}")
    return VERDICT_TO_OUTCOME[verdict]


def exit_code_for_outcome(outcome: Any) -> int:
    """Map an outcome to an exit code; anything unknown fails closed to deny."""
    if isinstance(outcome, str) and outcome in EXIT_CODES:
        return EXIT_CODES[outcome]
    return EXIT_DENY_FORBID


def process_exit_code(decision: GateDecision | Mapping[str, Any]) -> int:
    """Exit code for a GateDecision or its ``as_dict`` form; fail closed."""
    if isinstance(decision, GateDecision):
        return decision.exit_code if decision.outcome in EXIT_CODES else EXIT_DENY_FORBID
    if isinstance(decision, Mapping):
        return exit_code_for_outcome(decision.get("outcome"))
    return EXIT_DENY_FORBID


def fail_closed_deny(
    phase: Any,
    reason: str,
    *,
    verdict: Any = None,
    decision_id: Any = None,
    receipt_digest: Any = None,
    chain_head: Any = None,
) -> GateDecision:
    """Build a fail-closed DENY decision (used for faults and rejects)."""
    return GateDecision(
        phase=phase if isinstance(phase, str) and phase else "unknown",
        outcome=GATE_DENY_FORBID,
        exit_code=EXIT_DENY_FORBID,
        allowed=False,
        hold=False,
        denied=True,
        reason=reason,
        verdict=verdict if isinstance(verdict, str) else None,
        decision_id=decision_id if isinstance(decision_id, str) else None,
        receipt_digest=receipt_digest if isinstance(receipt_digest, str) else None,
        chain_head=chain_head if isinstance(chain_head, str) else None,
        fail_closed=True,
    )


def _scan_forbidden_fields(value: Any, path: str = "receipt") -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            if isinstance(key, str) and key.strip().lower() in FORBIDDEN_RECEIPT_FIELDS:
                raise PolicyReceiptError(
                    "POLICY_RECEIPT_FORBIDDEN_FIELD",
                    f"receipt 不得包含憑證或思考欄位：{path}.{key}",
                )
            _scan_forbidden_fields(item, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _scan_forbidden_fields(item, f"{path}[{index}]")


def _validate_ref(ref: Any, *, kind: str, required: bool,
                  expected_policy_pack_digest: str) -> dict[str, Any] | None:
    prefix = "POLICY_TICKET" if kind == "ticket" else "POLICY_GRANT"
    if ref is None:
        if required:
            raise PolicyReceiptError(f"{prefix}_MISSING",
                                     f"缺少 {kind} 決策引用")
        return None
    if not isinstance(ref, Mapping):
        raise PolicyReceiptError(f"{prefix}_INVALID",
                                 f"{kind} 必須是 JSON object")
    ref_copy = copy.deepcopy(dict(ref))
    _scan_forbidden_fields(ref_copy, path=kind)
    if not _is_nonempty_str(ref_copy.get("decision_id")):
        raise PolicyReceiptError(f"{prefix}_MISSING_DECISION_ID",
                                 f"{kind} 缺少 decision_id")
    pack_digest = ref_copy.get("policy_pack_digest")
    if not _is_hex64(pack_digest):
        raise PolicyReceiptError(f"{prefix}_MISSING_POLICY_DIGEST",
                                 f"{kind} 缺少有效 policy_pack_digest")
    if pack_digest != expected_policy_pack_digest:
        raise PolicyReceiptError(f"{prefix}_STALE_POLICY_DIGEST",
                                 f"{kind} policy_pack_digest 已過期")
    if "input_digest" in ref_copy and not _is_hex64(ref_copy["input_digest"]):
        raise PolicyReceiptError(f"{prefix}_INVALID",
                                 f"{kind} input_digest 無效")
    return ref_copy


def _cross_check_ref(ref: dict[str, Any] | None, receipt: dict[str, Any],
                     *, kind: str) -> None:
    if ref is None:
        return
    prefix = "POLICY_TICKET" if kind == "ticket" else "POLICY_GRANT"
    if ref["decision_id"] != receipt["decision_id"]:
        raise PolicyReceiptError(f"{prefix}_DECISION_ID_MISMATCH",
                                 f"{kind} decision_id 與 receipt 不符")
    if "input_digest" in ref and ref["input_digest"] != receipt["input_digest"]:
        raise PolicyReceiptError(f"{prefix}_INPUT_DIGEST_MISMATCH",
                                 f"{kind} input_digest 與 receipt 不符")
    for field in ("mission_id", "task_id", "lane_id"):
        if field in ref and ref[field] != receipt[field]:
            raise PolicyReceiptError(f"{prefix}_SCOPE_MISMATCH",
                                     f"{kind} {field} 與 receipt 不符")


def _parse_chain(chain: Any) -> tuple[str | None, int | None]:
    if chain is None:
        return None, None
    if not isinstance(chain, Mapping):
        raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                 "chain 必須是 object 或 null")
    head = chain.get("head")
    seq = chain.get("seq")
    if head is None:
        if seq not in (None, 0):
            raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                     "chain seq 與 head 不一致")
        return None, (0 if seq == 0 else None)
    if not _is_hex64(head):
        raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                 "chain head 無效")
    if seq is None:
        return head, None
    if not _is_int(seq) or seq < 0:
        raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                 "chain seq 無效")
    return head, seq


def validate_policy_decision_receipt(
    receipt: Any,
    *,
    expected_policy_pack_digest: str,
    expected_input_digest: str | None = None,
    expected_mission_id: str | None = None,
    expected_decision_id: str | None = None,
    ticket: Any = None,
    grant: Any = None,
    require_ticket: bool = False,
    require_grant: bool = False,
    chain_head: str | None = None,
    chain_seq: int | None = None,
) -> ValidatedPolicyDecision:
    """Validate an ``AES_POLICY_DECISION_V1`` receipt or raise fail-closed.

    Raises ``PolicyReceiptError`` with a stable machine code on missing,
    malformed, tampered, stale, unknown-verdict, broken-chain or mismatched
    ticket/grant references.
    """
    if receipt is None:
        raise PolicyReceiptError("POLICY_RECEIPT_MISSING", "缺少政策決策收據")
    if not isinstance(receipt, Mapping):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "政策決策收據必須是 JSON object")

    _scan_forbidden_fields(receipt)

    for field in REQUIRED_RECEIPT_FIELDS:
        if (field == "policy_pack_digest"
                and "policy_pack_digest" not in receipt
                and "policy_digest" in receipt):
            # AES r21 policy_engine emits policy_digest; accept it as the
            # canonical policy-pack digest alias without mutating receipt bytes.
            continue
        if field not in receipt:
            raise PolicyReceiptError("POLICY_RECEIPT_FIELD_MISSING",
                                     f"receipt 缺少必要欄位：{field}",
                                     detail=field)

    schema_version = receipt["schema_version"]
    if not ((_is_int(schema_version) and schema_version >= 1)
            or _is_nonempty_str(schema_version)):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "schema_version 無效")
    if receipt["kind"] != POLICY_DECISION_KIND:
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "receipt kind 必須是 AES_POLICY_DECISION_V1")

    decision_id = receipt["decision_id"]
    if not isinstance(decision_id, str) or not _DECISION_ID_RE.match(decision_id):
        raise PolicyReceiptError("POLICY_RECEIPT_DECISION_ID_INVALID",
                                 "decision_id 格式無效")

    seq = receipt["seq"]
    if not _is_int(seq) or seq < 0:
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "seq 必須是 >=0 整數")

    for field in ("mission_id", "policy_id", "policy_version", "rule_id", "decided_at",
                  "reason_zh"):
        if not _is_nonempty_str(receipt[field]):
            raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                     f"{field} 必須是非空字串")
    for field in ("task_id", "lane_id", "step_id"):
        if not isinstance(receipt[field], str):
            raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                     f"{field} 必須是字串")
    if receipt["decision_class"] is not None and not _is_nonempty_str(
            receipt["decision_class"]):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "decision_class 必須是非空字串或 null")

    policy_pack_digest = receipt.get("policy_pack_digest", receipt.get("policy_digest"))
    if ("policy_pack_digest" in receipt and "policy_digest" in receipt
            and receipt["policy_pack_digest"] != receipt["policy_digest"]):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "policy_pack_digest 與 policy_digest 不一致")
    if not _is_hex64(policy_pack_digest):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "policy_pack_digest 必須是 64 位小寫 hex")
    if "policy_digest" in receipt and not _is_hex64(receipt["policy_digest"]):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "policy_digest 必須是 64 位小寫 hex")

    input_digest = receipt["input_digest"]
    if not _is_hex64(input_digest):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "input_digest 必須是 64 位小寫 hex")
    prev_receipt_hash = receipt["prev_receipt_hash"]
    if not _is_hex64(prev_receipt_hash):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "prev_receipt_hash 必須是 64 位小寫 hex")

    verdict = receipt["verdict"]
    if not isinstance(verdict, str) or verdict not in VERDICT_TO_OUTCOME:
        raise PolicyReceiptError("POLICY_RECEIPT_UNKNOWN_VERDICT",
                                 f"未知 verdict：{verdict!r}")

    routing = receipt["routing"]
    if not _is_nonempty_str(routing) or routing not in ROUTING_TO_VERDICT:
        raise PolicyReceiptError("POLICY_RECEIPT_UNKNOWN_ROUTING",
                                 f"未知 routing：{routing!r}")
    if ROUTING_TO_VERDICT[routing] != verdict:
        raise PolicyReceiptError("POLICY_RECEIPT_ROUTING_MISMATCH",
                                 f"routing {routing} 與 verdict {verdict} 不一致")

    exception_class = receipt["exception_class"]
    owner_facing = receipt["owner_facing"]
    if not isinstance(owner_facing, bool):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "owner_facing 必須是布林")
    if exception_class is not None and exception_class not in EXCEPTION_CLASSES:
        raise PolicyReceiptError("POLICY_RECEIPT_EXCEPTION_CLASS_INVALID",
                                 f"未知 exception_class：{exception_class!r}")
    if verdict == VERDICT_ESCALATE:
        if exception_class not in EXCEPTION_CLASSES:
            raise PolicyReceiptError("POLICY_RECEIPT_EXCEPTION_CLASS_INVALID",
                                     "ESCALATE 必須帶合法 exception_class")
        expected_owner_facing = exception_class in OWNER_EXCEPTION_CLASSES
        if owner_facing is not expected_owner_facing:
            raise PolicyReceiptError("POLICY_RECEIPT_OWNER_FACING_MISMATCH",
                                     "owner_facing 與 exception_class 不一致")
    else:
        if exception_class is not None:
            raise PolicyReceiptError("POLICY_RECEIPT_EXCEPTION_CLASS_INVALID",
                                     "AUTO/FORBID 不得帶 exception_class")
        if owner_facing:
            raise PolicyReceiptError("POLICY_RECEIPT_OWNER_FACING_MISMATCH",
                                     "AUTO/FORBID 的 owner_facing 必須為 false")

    obligations = receipt["obligations"]
    if not isinstance(obligations, (list, tuple)) or any(
            not _is_nonempty_str(item) for item in obligations):
        raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                 "obligations 必須是非空字串陣列")

    if "claim_ceiling" in receipt and receipt["claim_ceiling"] != CLAIM_CEILING:
        raise PolicyReceiptError("POLICY_RECEIPT_CEILING_OVERCLAIM",
                                 "receipt claim_ceiling 超過 TEST_ENV_ONLY")
    if "host_authenticity_verified" in receipt:
        host_flag = receipt["host_authenticity_verified"]
        if not isinstance(host_flag, bool):
            raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                     "host_authenticity_verified 必須是布林")
        if host_flag:
            raise PolicyReceiptError("POLICY_RECEIPT_HOST_AUTH_OVERCLAIM",
                                     "host_authenticity_verified 必須為 false")

    if not _is_hex64(expected_policy_pack_digest):
        raise PolicyReceiptError("POLICY_RECEIPT_BINDING_MISSING",
                                 "缺少預期的 admitted policy_pack_digest")
    if policy_pack_digest != expected_policy_pack_digest:
        raise PolicyReceiptError("POLICY_RECEIPT_STALE_POLICY_DIGEST",
                                 "receipt policy_pack_digest 已過期或不符")

    if expected_input_digest is not None:
        if not _is_hex64(expected_input_digest):
            raise PolicyReceiptError("POLICY_RECEIPT_BINDING_MISSING",
                                     "預期 input_digest 無效")
        if input_digest != expected_input_digest:
            raise PolicyReceiptError("POLICY_RECEIPT_INPUT_DIGEST_MISMATCH",
                                     "receipt input_digest 與預期不符")

    if expected_mission_id is not None:
        if not _is_nonempty_str(expected_mission_id):
            raise PolicyReceiptError("POLICY_RECEIPT_BINDING_MISSING",
                                     "預期 mission_id 無效")
        if receipt["mission_id"] != expected_mission_id:
            raise PolicyReceiptError("POLICY_RECEIPT_MISSION_MISMATCH",
                                     "receipt mission_id 與預期不符")

    derived_id = derive_decision_id(
        receipt["mission_id"], seq, input_digest, policy_pack_digest,
    )
    if decision_id != derived_id:
        raise PolicyReceiptError("POLICY_RECEIPT_DECISION_ID_INVALID",
                                 "decision_id 與 mission/seq/input/policy digest 不符")
    if expected_decision_id is not None and decision_id != expected_decision_id:
        raise PolicyReceiptError("POLICY_RECEIPT_DECISION_ID_MISMATCH",
                                 "decision_id 與預期決策引用不符")

    stored_digest = receipt["receipt_digest"]
    if not _is_hex64(stored_digest):
        raise PolicyReceiptError("POLICY_RECEIPT_DIGEST_MISMATCH",
                                 "receipt_digest 格式無效")
    recomputed = recompute_receipt_digest(receipt)
    if stored_digest != recomputed:
        raise PolicyReceiptError("POLICY_RECEIPT_DIGEST_MISMATCH",
                                 "receipt_digest 與內容不符（tampered）")

    # Chain binding: genesis prev hash or previous chain head.
    if chain_head is None:
        if chain_seq not in (None, 0):
            raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                     "chain seq 與 head 不一致")
        if prev_receipt_hash != GENESIS_PREV_HASH:
            raise PolicyReceiptError(
                "POLICY_RECEIPT_CHAIN_MISMATCH",
                "首張收據 prev_receipt_hash 必須是 genesis 64 個 0",
            )
        # AES policy_engine routes start at seq=0 (genesis); PA r21 fixtures
        # historically start at seq=1.  Both are genesis-equivalent here.
        if seq not in (0, 1):
            raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                     "首張收據 seq 必須為 0 或 1")
    else:
        if not _is_hex64(chain_head):
            raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                     "chain_head 無效")
        if prev_receipt_hash != chain_head:
            raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                     "prev_receipt_hash 與 chain head 不符")
        if chain_seq is not None:
            if not _is_int(chain_seq) or chain_seq < 0:
                raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                         "chain_seq 無效")
            if seq != chain_seq + 1:
                raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                         "收據 seq 與 chain 不連續")
        elif seq < 2:
            raise PolicyReceiptError("POLICY_RECEIPT_CHAIN_MISMATCH",
                                     "非 genesis 收據 seq 必須 >= 2")

    ticket_ref = _validate_ref(
        ticket, kind="ticket", required=require_ticket,
        expected_policy_pack_digest=expected_policy_pack_digest,
    )
    grant_ref = _validate_ref(
        grant, kind="grant", required=require_grant,
        expected_policy_pack_digest=expected_policy_pack_digest,
    )
    _cross_check_ref(ticket_ref, receipt, kind="ticket")
    _cross_check_ref(grant_ref, receipt, kind="grant")

    outcome = VERDICT_TO_OUTCOME[verdict]
    return ValidatedPolicyDecision(
        receipt=copy.deepcopy(dict(receipt)),
        receipt_digest=stored_digest,
        decision_id=decision_id,
        verdict=verdict,
        outcome=outcome,
        exit_code=EXIT_CODES[outcome],
        seq=seq,
        mission_id=receipt["mission_id"],
        task_id=receipt["task_id"],
        lane_id=receipt["lane_id"],
        policy_pack_digest=policy_pack_digest,
        input_digest=input_digest,
        prev_receipt_hash=prev_receipt_hash,
        chain_head=stored_digest,
        exception_class=exception_class,
        obligations=tuple(obligations),
        ticket_ref=ticket_ref,
        grant_ref=grant_ref,
    )


def _decide_from_validated(phase: str,
                           validated: ValidatedPolicyDecision) -> GateDecision:
    outcome = validated.outcome
    reason = {
        GATE_ALLOW: "POLICY_ALLOW",
        GATE_ESCALATE_HOLD: "POLICY_ESCALATE_HOLD",
        GATE_DENY_FORBID: "POLICY_FORBID_DENIED",
    }[outcome]
    return GateDecision(
        phase=phase,
        outcome=outcome,
        exit_code=validated.exit_code,
        allowed=outcome == GATE_ALLOW,
        hold=outcome == GATE_ESCALATE_HOLD,
        denied=outcome == GATE_DENY_FORBID,
        reason=reason,
        verdict=validated.verdict,
        decision_id=validated.decision_id,
        receipt_digest=validated.receipt_digest,
        chain_head=validated.chain_head,
        exception_class=validated.exception_class,
        obligations=validated.obligations,
        fail_closed=False,
    )


def evaluate_gate_phase(
    phase: Any,
    *,
    receipt: Any = None,
    receipt_loader: Callable[[], Any] | None = None,
    expected_policy_pack_digest: str | None = None,
    expected_input_digest: str | None = None,
    expected_mission_id: str | None = None,
    expected_decision_id: str | None = None,
    ticket: Any = None,
    grant: Any = None,
    chain: Any = None,
    require_ticket: bool = False,
    require_grant: bool = False,
) -> GateDecision:
    """Evaluate one gate phase; never raises and never silently allows.

    A valid receipt yields ALLOW / ESCALATE_HOLD / DENY_FORBID from its
    verdict.  A loader crash or timeout, a missing/malformed/tampered/stale
    receipt, an unknown verdict or any internal fault yields a fail-closed
    DENY_FORBID decision.
    """
    if not isinstance(phase, str) or phase not in PHASES:
        return fail_closed_deny(phase, "POLICY_GATE_INVALID_PHASE")

    try:
        chain_head, chain_seq = _parse_chain(chain)
    except PolicyReceiptError as exc:
        return fail_closed_deny(phase, exc.code)
    except Exception:  # noqa: BLE001 - fail closed on any chain parse fault
        return fail_closed_deny(phase, "POLICY_RECEIPT_CHAIN_MISMATCH")

    if receipt_loader is not None:
        try:
            receipt = receipt_loader()
        except TimeoutError:
            return fail_closed_deny(phase, "POLICY_GATE_TIMEOUT",
                                    chain_head=chain_head)
        except Exception:  # noqa: BLE001 - gate crash must fail closed
            return fail_closed_deny(phase, "POLICY_GATE_CRASH",
                                    chain_head=chain_head)

    if receipt is None:
        return fail_closed_deny(phase, "POLICY_RECEIPT_MISSING",
                                chain_head=chain_head)

    raw_verdict = receipt.get("verdict") if isinstance(receipt, Mapping) else None
    try:
        validated = validate_policy_decision_receipt(
            receipt,
            expected_policy_pack_digest=expected_policy_pack_digest,
            expected_input_digest=expected_input_digest,
            expected_mission_id=expected_mission_id,
            expected_decision_id=expected_decision_id,
            ticket=ticket,
            grant=grant,
            require_ticket=require_ticket,
            require_grant=require_grant,
            chain_head=chain_head,
            chain_seq=chain_seq,
        )
    except PolicyReceiptError as exc:
        return fail_closed_deny(phase, exc.code, verdict=raw_verdict,
                                chain_head=chain_head)
    except Exception:  # noqa: BLE001 - validator crash must fail closed
        return fail_closed_deny(phase, "POLICY_GATE_CRASH",
                                verdict=raw_verdict, chain_head=chain_head)
    return _decide_from_validated(phase, validated)


def _pre_effect_result(decision: GateDecision, *,
                       mission_id: Any = None,
                       effect_id: Any = None) -> dict[str, Any]:
    out = decision.as_dict()
    out["pre_effect"] = True
    out["effect_id"] = effect_id if isinstance(effect_id, str) else None
    out["mission_id"] = mission_id if isinstance(mission_id, str) else None
    out["ok"] = decision.outcome == GATE_ALLOW
    return out


def pre_effect_verify(
    *,
    mission_id: str,
    expected_policy_pack_digest: str,
    expected_input_digest: str,
    effect_id: str | None = None,
    receipt: Any = None,
    receipt_loader: Callable[[], Any] | None = None,
    ticket: Any = None,
    grant: Any = None,
    chain: Any = None,
    require_ticket: bool = True,
    require_grant: bool = True,
) -> dict[str, Any]:
    """Callable pre-effect verifier for AES ``effects_v2.begin_effect``.

    Returns a JSON-serializable gate decision dict.  ``ok`` is True only for
    ``ALLOW``; ``ESCALATE_HOLD`` and ``DENY_FORBID`` both return ``ok=False``
    with distinct ``outcome`` / ``exit_code`` values.  Crashes, timeouts,
    missing/tampered receipts and unknown verdicts fail closed to
    ``DENY_FORBID``.
    """
    if not _is_nonempty_str(mission_id):
        decision = fail_closed_deny("effect", "POLICY_RECEIPT_BINDING_MISSING")
    else:
        decision = evaluate_gate_phase(
            "effect",
            receipt=receipt,
            receipt_loader=receipt_loader,
            expected_policy_pack_digest=expected_policy_pack_digest,
            expected_input_digest=expected_input_digest,
            expected_mission_id=mission_id,
            ticket=ticket,
            grant=grant,
            chain=chain,
            require_ticket=require_ticket,
            require_grant=require_grant,
        )
    return _pre_effect_result(decision, mission_id=mission_id, effect_id=effect_id)


def make_pre_effect_verifier(**config: Any) -> Callable[[Any], dict[str, Any]]:
    """Bind pre-effect config; the returned callable fails closed on errors."""

    def verify(effect_request: Any = None) -> dict[str, Any]:
        try:
            kwargs = dict(config)
            if effect_request is not None:
                if not isinstance(effect_request, Mapping):
                    raise PolicyReceiptError("POLICY_RECEIPT_MALFORMED",
                                             "effect_request 必須是 object")
                # Request data may supply context (mission/effect ids) but may
                # never overwrite a pinned verifier's policy digest, input
                # digest, receipt, chain, ticket, grant or requirement flags.
                pinned = set(config)
                for key, value in dict(effect_request).items():
                    if key in allowed and key not in pinned:
                        kwargs[key] = value
            return pre_effect_verify(**kwargs)
        except Exception:  # noqa: BLE001 - verifier must never fail open
            return _pre_effect_result(
                fail_closed_deny("effect", "POLICY_GATE_CRASH"),
                mission_id=config.get("mission_id"),
                effect_id=config.get("effect_id"),
            )

    return verify
