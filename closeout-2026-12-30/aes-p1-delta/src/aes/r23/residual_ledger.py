"""WP-PEV3-03 / V3-04: global append-only residual ledger (hash-chained).

The ledger is a single JSONL file under ``AMBP/governance``.  Every event is
append-only and hash-chained; state is folded from events.  Re-open is
event-driven only (``EVENT_DRIVEN_ONLY``): existing gate entry points call
``preflight`` and receive REOPENED events without any new daemon/scheduler.
All local receipts remain ``TEST_ENV_ONLY``.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from . import CLAIM_CEILING, trust_anchors
from .signing import public_key_fingerprint, sign_object, verify_object_signature

SCHEMA_VERSION = 1
GENESIS_HASH = "0" * 64
REOPEN_MODE = "EVENT_DRIVEN_ONLY"
LEVELS = ("L", "M", "S")
LEVEL_MAX_DAYS = {"L": 180, "M": 90, "S": 30}
STATUSES = ("PROPOSED", "ACCEPTED_UNTIL", "REOPENED", "CLOSED", "REJECTED")

# V3-04 4.5 forbidden residual classes (must be fixed or honestly HOLD).
FORBIDDEN_RESIDUAL_CLASSES = {
    "critical", "p0", "blocking", "fake_completion", "fail_open", "identity",
    "ledger", "trust_root", "unverified_rollback_s", "required_feature_missing",
    "unauthorized_egress", "credential_privacy", "unknown_no_deadline",
}

REQUIRED_FIELDS = (
    "residual_id", "created_at", "source_event", "scope", "subject_digest",
    "impact_ceiling_quantity", "impact_ceiling_unit", "impact_ceiling_worst",
    "reversibility_window", "level", "residual_class", "reason",
    "evidence_refs", "proposer_principal", "proposer_key_id",
    "acceptor_principal", "acceptor_role", "acceptor_decision_receipt",
    "preauth_policy_digest", "accepted_at", "trigger_condition",
    "deadline_absolute", "owner_ticket", "compensation_ref",
    "compensation_verified", "valid_until", "status", "reopen_history",
    "closure_evidence", "last_evaluated_at",
)

PROPOSAL_FIELDS = (
    "residual_id", "created_at", "source_event", "scope", "subject_digest",
    "impact_ceiling_quantity", "impact_ceiling_unit", "impact_ceiling_worst",
    "reversibility_window", "level", "residual_class", "reason",
    "evidence_refs", "proposer_principal", "proposer_key_id",
    "trigger_condition", "deadline_absolute", "owner_ticket",
    "compensation_ref", "compensation_verified",
)


def proposal_digest(rec: dict[str, Any]) -> str:
    return canonical_digest({k: rec.get(k) for k in PROPOSAL_FIELDS})


class ResidualLedgerError(ValueError):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}:{message}" if message else code)
        self.code = code


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm_principal(value: Any) -> str:
    return " ".join(str(value or "").strip().casefold().split())


def preauth_policy_digest(preauth: dict[str, Any]) -> str:
    body = {k: v for k, v in preauth.items()
            if k not in ("preauth_policy_digest", "_pinned_digest_verified",
                         "_test_event_private_key", "_test_acceptor_privs")}
    return canonical_digest(body)


def verify_preauth_external_anchor(preauth: dict[str, Any] | None) -> str:
    """R9-03: preauth policy + acceptor identities must match the external
    trust-anchors digest (never an in-repo sibling pin or caller digest)."""
    if not isinstance(preauth, dict):
        raise ResidualLedgerError("RESIDUAL_PREAUTH_MISSING")
    expected = preauth_policy_digest(preauth)
    if preauth.get("preauth_policy_digest") != expected:
        raise ResidualLedgerError("RESIDUAL_PREAUTH_SELF_DIGEST_INVALID")
    try:
        anchor = trust_anchors.load_pinned_text("residual-preauth.digest").strip()
    except trust_anchors.TrustAnchorError as exc:
        raise ResidualLedgerError("RESIDUAL_PREAUTH_DIGEST_NOT_EXTERNALLY_PINNED") from exc
    if anchor != expected:
        raise ResidualLedgerError("RESIDUAL_PREAUTH_ANCHOR_MISMATCH")
    return expected


def load_preauth(path: str | Path, *, pinned_digest: str | None = None) -> dict[str, Any]:
    p = Path(path)
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise ResidualLedgerError("PREAUTH_UNREADABLE", str(exc)) from exc
    if not isinstance(doc, dict) or doc.get("kind") != "AES_RESIDUAL_PREAUTH":
        raise ResidualLedgerError("PREAUTH_KIND_INVALID")
    expected = preauth_policy_digest(doc)
    if doc.get("preauth_policy_digest") != expected:
        raise ResidualLedgerError("PREAUTH_DIGEST_MISMATCH")
    if doc.get("claim_ceiling") != CLAIM_CEILING:
        raise ResidualLedgerError("PREAUTH_CLAIM_CEILING_INVALID")
    try:
        anchor = trust_anchors.load_pinned_text("residual-preauth.digest").strip()
    except trust_anchors.TrustAnchorError as exc:
        raise ResidualLedgerError("PREAUTH_DIGEST_NOT_EXTERNALLY_PINNED") from exc
    if anchor != expected:
        raise ResidualLedgerError("PREAUTH_DIGEST_NOT_EXTERNALLY_PINNED")
    if pinned_digest is not None and pinned_digest != expected:
        raise ResidualLedgerError("PREAUTH_DIGEST_NOT_EXTERNALLY_PINNED")
    doc["_pinned_digest_verified"] = True
    return doc


def _line_hash(prev_hash: str, event_body: dict[str, Any]) -> str:
    return hashlib.sha256(
        (prev_hash + "|" + canonical_json(event_body)).encode("utf-8")
    ).hexdigest()


class ResidualLedger:
    def __init__(self, path: str | Path, *, preauth: dict[str, Any] | None = None,
                 event_private_key_pem: str | None = None,
                 event_key_id: str = "ledger-event-key"):
        self.path = Path(path)
        self.preauth = preauth
        self.event_private_key_pem = event_private_key_pem
        self.event_key_id = event_key_id
        if self.preauth is None:
            candidate = self.path.parent / "RESIDUAL-PREAUTH.json"
            if candidate.is_file():
                try:
                    self.preauth = load_preauth(candidate)
                except ResidualLedgerError:
                    self.preauth = None

    def read_events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        out: list[dict[str, Any]] = []
        for i, line in enumerate(self.path.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ResidualLedgerError("LEDGER_JSON_INVALID", f"line {i + 1}") from exc
            out.append(ev)
        return out

    def validate_chain(self, events: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        events = self.read_events() if events is None else events
        errors: list[str] = []
        prev = GENESIS_HASH
        event_keys = [k for k in ((self.preauth or {}).get("ledger_event_public_keys") or [])
                      if isinstance(k, str) and k.strip()]
        if events and not event_keys:
            errors.append("LEDGER_EVENT_KEYS_NOT_PINNED")
        for i, ev in enumerate(events):
            body = {k: v for k, v in ev.items() if k not in ("prev_hash", "line_hash")}
            if ev.get("seq") != i:
                errors.append(f"LEDGER_SEQ_MISMATCH:{i}")
            if ev.get("prev_hash") != prev:
                errors.append(f"LEDGER_PREV_HASH_MISMATCH:{i}")
            expected = _line_hash(prev, body)
            if ev.get("line_hash") != expected:
                errors.append(f"LEDGER_HASH_MISMATCH:{i}")
            if ev.get("record_digest") != canonical_digest(body.get("payload")):
                errors.append(f"LEDGER_RECORD_DIGEST_MISMATCH:{i}")
            # F-02: every ledger event must carry an Ed25519 signature under a
            # key pinned in the preauth store, bound to seq/event/id/actor/at/
            # payload/record_digest/prev_hash.
            auth = ev.get("event_auth")
            if not isinstance(auth, dict):
                errors.append(f"LEDGER_EVENT_AUTH_MISSING:{i}")
            else:
                bind_ok = (
                    auth.get("kind") == "AES_RESIDUAL_LEDGER_EVENT_AUTH"
                    and auth.get("seq") == ev.get("seq")
                    and auth.get("event") == ev.get("event")
                    and auth.get("residual_id") == ev.get("residual_id")
                    and auth.get("actor") == ev.get("actor")
                    and auth.get("at") == ev.get("at")
                    and auth.get("payload") == ev.get("payload")
                    and auth.get("record_digest") == ev.get("record_digest")
                    and auth.get("prev_hash") == ev.get("prev_hash"))
                if not bind_ok:
                    errors.append(f"LEDGER_EVENT_AUTH_BINDING_MISMATCH:{i}")
                elif event_keys and not any(
                        verify_object_signature(auth, public_key_pem=pem)
                        for pem in event_keys):
                    errors.append(f"LEDGER_EVENT_AUTH_INVALID:{i}")
            prev = str(ev.get("line_hash") or "")
        # R7-04: external monotonic head anchor detects truncation/replay of an
        # earlier valid prefix.  Brand-new empty ledgers without an anchor are
        # allowed (first append creates the anchor); any existing events or
        # anchor mismatch fail closed.
        anchor = trust_anchors.load_ledger_anchor(self.path)
        if events and anchor is None:
            errors.append("LEDGER_HEAD_ANCHOR_MISSING")
        if anchor is not None:
            last_seq = len(events) - 1 if events else -1
            last_hash = str(events[-1].get("line_hash") or "") if events else GENESIS_HASH
            if (anchor.get("seq") != last_seq
                    or anchor.get("head_hash") != last_hash
                    or anchor.get("event_count") != len(events)):
                errors.append("LEDGER_TRUNCATED_OR_REPLAYED")
        return {"ok": not errors, "errors": sorted(set(errors)),
                "event_count": len(events), "head_hash": prev}

    def _append(self, event: str, residual_id: str, payload: dict[str, Any],
                actor: str, at: str | None = None) -> dict[str, Any]:
        if not self.event_private_key_pem:
            raise ResidualLedgerError("RESIDUAL_EVENT_SIGNER_REQUIRED")
        events = self.read_events()
        chain = self.validate_chain(events)
        if not chain["ok"]:
            raise ResidualLedgerError("LEDGER_CHAIN_BROKEN", ",".join(chain["errors"][:3]))
        prev = events[-1]["line_hash"] if events else GENESIS_HASH
        body = {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_RESIDUAL_LEDGER_EVENT",
            "seq": len(events),
            "event": event,
            "residual_id": residual_id,
            "actor": actor,
            "at": at or utcnow(),
            "payload": payload,
            "record_digest": canonical_digest(payload),
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
        auth_payload = {
            "kind": "AES_RESIDUAL_LEDGER_EVENT_AUTH",
            "schema_version": SCHEMA_VERSION,
            "seq": body["seq"], "event": event, "residual_id": residual_id,
            "actor": actor, "at": body["at"], "payload": payload,
            "record_digest": body["record_digest"], "prev_hash": prev,
            "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False,
        }
        body["event_auth"] = sign_object(
            auth_payload, private_key_pem=self.event_private_key_pem,
            key_id=self.event_key_id)
        body["line_hash"] = _line_hash(prev, body)
        body["prev_hash"] = prev
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(canonical_json(body) + "\n")
        trust_anchors.write_ledger_anchor(
            self.path, seq=int(body["seq"]), head_hash=str(body["line_hash"]),
            event_count=len(events) + 1)
        return body

    def state(self) -> dict[str, dict[str, Any]]:
        events = self.read_events()
        chain = self.validate_chain(events)
        if not chain["ok"]:
            raise ResidualLedgerError("LEDGER_CHAIN_BROKEN", ",".join(chain["errors"][:3]))
        records: dict[str, dict[str, Any]] = {}
        for ev in events:
            rid = str(ev.get("residual_id") or "")
            event = ev.get("event")
            payload = ev.get("payload") or {}
            if event == "PROPOSED":
                if rid in records:
                    raise ResidualLedgerError("RESIDUAL_DUPLICATE_PROPOSE_RESET_FORBIDDEN:" + rid)
                if payload.get("status") not in (None, "PROPOSED"):
                    raise ResidualLedgerError("RESIDUAL_PROPOSED_STATUS_INVALID:" + rid)
                records[rid] = dict(payload)
                records[rid]["status"] = "PROPOSED"
                schema_errs = validate_record_schema(records[rid])
                if schema_errs:
                    raise ResidualLedgerError("RESIDUAL_PROPOSED_SCHEMA_INVALID",
                                              ",".join(schema_errs[:4]))
                records[rid]["reopen_history"] = list(payload.get("reopen_history") or [])
            elif rid in records:
                rec = records[rid]
                if event == "ACCEPTED_UNTIL":
                    if rec.get("status") != "PROPOSED":
                        raise ResidualLedgerError(
                            "RESIDUAL_ACCEPTANCE_INVALID_STATE_TRANSITION:" + str(rec.get("status")))
                    _verify_acceptance_payload(rec, payload, self.preauth)
                    pre = self.preauth or {}
                    if payload.get("preauth_policy_digest") != pre.get("preauth_policy_digest"):
                        raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_PREAUTH_DIGEST_STALE")
                    if (_norm_principal(payload.get("acceptor_principal"))
                            == _norm_principal(rec.get("proposer_principal"))):
                        raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_SELF_ACCEPT_IN_STATE_FOLD")
                    if (payload.get("acceptor_key_id")
                            and payload.get("acceptor_key_id") == rec.get("proposer_key_id")):
                        raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_SAME_KEY_IN_STATE_FOLD")
                    roles = (pre.get("accepted_roles_by_level") or {}).get(str(rec.get("level")), [])
                    if payload.get("acceptor_role") not in roles:
                        raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_ROLE_NOT_PREAUTHORIZED_IN_STATE_FOLD")
                    for k in ("acceptor_principal", "acceptor_role",
                              "acceptor_key_id", "acceptor_decision_receipt",
                              "preauth_policy_digest", "accepted_at",
                              "valid_until", "compensation_verified"):
                        if k in payload:
                            rec[k] = payload[k]
                    rec["status"] = "ACCEPTED_UNTIL"
                elif event == "REOPENED":
                    if rec.get("status") != "ACCEPTED_UNTIL":
                        raise ResidualLedgerError(
                            "RESIDUAL_REOPEN_INVALID_STATE_TRANSITION:" + str(rec.get("status")))
                    if not str(payload.get("reason") or "").strip():
                        raise ResidualLedgerError("RESIDUAL_REOPEN_REASON_MISSING")
                    rec["status"] = "REOPENED"
                    hist = list(rec.get("reopen_history") or [])
                    hist.append({"at": ev.get("at"), "reason": payload.get("reason"),
                                 "trigger": payload.get("trigger"),
                                 "actor": ev.get("actor")})
                    rec["reopen_history"] = hist
                elif event == "CLOSED":
                    if rec.get("status") != "REOPENED":
                        raise ResidualLedgerError(
                            "RESIDUAL_CLOSE_INVALID_STATE_TRANSITION:" + str(rec.get("status")))
                    if not str(payload.get("closure_evidence") or "").strip():
                        raise ResidualLedgerError("RESIDUAL_CLOSURE_EVIDENCE_MISSING_IN_STATE_FOLD")
                    rec["status"] = "CLOSED"
                    rec["closure_evidence"] = payload.get("closure_evidence")
                elif event == "REJECTED":
                    if rec.get("status") not in ("PROPOSED", "REOPENED"):
                        raise ResidualLedgerError(
                            "RESIDUAL_REJECT_INVALID_STATE_TRANSITION:" + str(rec.get("status")))
                    if not str(payload.get("reason") or "").strip():
                        raise ResidualLedgerError("RESIDUAL_REJECT_REASON_MISSING_IN_STATE_FOLD")
                    rec["status"] = "REJECTED"
                    rec["closure_evidence"] = payload.get("reason")
                else:
                    raise ResidualLedgerError("RESIDUAL_EVENT_UNKNOWN:" + str(event))
                rec["last_evaluated_at"] = ev.get("at")
        return records

    def head(self) -> dict[str, Any]:
        events = self.read_events()
        chain = self.validate_chain(events)
        return {"event_count": len(events), "head_hash": chain["head_hash"],
                "chain_ok": chain["ok"], "errors": chain["errors"]}


def validate_record_schema(rec: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(rec, dict):
        return ["RESIDUAL_RECORD_NOT_OBJECT"]
    for field in REQUIRED_FIELDS:
        if field not in rec:
            errors.append("RESIDUAL_FIELD_MISSING:" + field)
    if rec.get("level") not in LEVELS:
        errors.append("RESIDUAL_LEVEL_INVALID")
    if rec.get("status") not in STATUSES:
        errors.append("RESIDUAL_STATUS_INVALID")
    for field in ("trigger_condition", "deadline_absolute", "owner_ticket",
                  "compensation_ref", "reason", "scope"):
        if not str(rec.get(field) or "").strip():
            errors.append("RESIDUAL_FIELD_EMPTY:" + field)
    ev = rec.get("evidence_refs")
    if not isinstance(ev, list) or not ev:
        errors.append("RESIDUAL_EVIDENCE_REFS_EMPTY")
    if rec.get("impact_ceiling_quantity") is None:
        errors.append("RESIDUAL_IMPACT_QUANTITY_MISSING")
    if not isinstance(rec.get("compensation_verified"), bool):
        errors.append("RESIDUAL_COMPENSATION_VERIFIED_NOT_BOOL")
    created = parse_ts(rec.get("created_at"))
    deadline = parse_ts(rec.get("deadline_absolute"))
    if created is None:
        errors.append("RESIDUAL_CREATED_AT_INVALID")
    lvl = rec.get("level")
    if created is not None and deadline is not None and lvl in LEVEL_MAX_DAYS:
        if deadline <= created:
            errors.append("RESIDUAL_DEADLINE_NOT_AFTER_CREATED")
        if deadline > created + timedelta(days=LEVEL_MAX_DAYS[lvl]):
            errors.append("RESIDUAL_DEADLINE_EXCEEDS_LEVEL_CAP")
    if deadline is None:
        errors.append("RESIDUAL_DEADLINE_INVALID")
    if rec.get("residual_class") in FORBIDDEN_RESIDUAL_CLASSES:
        errors.append("RESIDUAL_FORBIDDEN_CLASS:" + str(rec.get("residual_class")))
    return sorted(set(errors))


def _identity_match(preauth: dict[str, Any] | None, level: str,
                    receipt_obj: Any, *, principal: Any, role: Any,
                    key_id: Any) -> dict[str, Any] | None:
    """R7-07: pinned acceptor identity must match principal+role+key_id and
    the signature must verify under the key pinned for that identity."""
    ids = ((preauth or {}).get("acceptor_identities") or {}).get(level) or []
    if not isinstance(receipt_obj, dict):
        return None
    for ent in ids:
        if not isinstance(ent, dict):
            continue
        if (_norm_principal(ent.get("principal")) != _norm_principal(principal)
                or str(ent.get("role") or "") != str(role or "")
                or str(ent.get("key_id") or "") != str(key_id or "")):
            continue
        pem = ent.get("public_key_pem")
        if isinstance(pem, str) and verify_object_signature(receipt_obj, public_key_pem=pem):
            return ent
    return None


def _verify_acceptance_payload(rec: dict[str, Any], payload: dict[str, Any],
                               preauth: dict[str, Any] | None) -> None:
    """Re-verify every ACCEPTED_UNTIL event while folding ledger state."""
    if not isinstance(preauth, dict) or preauth.get("_pinned_digest_verified") is not True:
        raise ResidualLedgerError(
            "RESIDUAL_PREAUTH_PINNED_VERIFICATION_REQUIRED_FOR_STATE")
    verify_preauth_external_anchor(preauth)
    level = str(rec.get("level"))
    ids = (preauth.get("acceptor_identities") or {}).get(level) or []
    if not ids:
        raise ResidualLedgerError("RESIDUAL_ACCEPTOR_NO_PINNED_IDENTITIES")
    if level == "S":
        odr = payload.get("owner_decision_receipt")
        if not isinstance(odr, dict) or odr.get("kind") != "AES_OWNER_DECISION_RECEIPT":
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_OWNER_RECEIPT_KIND_INVALID")
        if not str(odr.get("owner_ref") or "").startswith("owner:"):
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_OWNER_REF_INVALID")
        ent = _identity_match(
            preauth, level, odr,
            principal=payload.get("acceptor_principal"),
            role=payload.get("acceptor_role"),
            key_id=payload.get("acceptor_key_id"))
        if ent is None:
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_UNVERIFIED_OWNER")
        if odr.get("decision") != "ACCEPT":
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_OWNER_DECISION_INVALID")
        if odr.get("scope") != "RESIDUAL_S_ACCEPTANCE":
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_OWNER_SCOPE_INVALID")
        if odr.get("residual_id") != rec.get("residual_id"):
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_OWNER_RESIDUAL_ID_MISMATCH")
        if odr.get("proposal_digest") != proposal_digest(rec):
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_OWNER_PROPOSAL_MISMATCH")
        if odr.get("consequence_card_digest") != payload.get("consequence_card_digest"):
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_CARD_DIGEST_MISMATCH")
        if (not odr.get("subject_digest")
                or odr.get("subject_digest") != rec.get("subject_digest")):
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_SUBJECT_MISMATCH")
        card = payload.get("consequence_card")
        if not isinstance(card, dict):
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_CARD_MISSING")
        from .consequence_card import verify_consequence_card
        ccheck = verify_consequence_card(card)
        if (not ccheck["ok"]
                or card.get("card_digest") != payload.get("consequence_card_digest")):
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_CARD_INVALID")
        return
    dr = payload.get("decision_receipt")
    if not isinstance(dr, dict):
        raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_UNVERIFIED_ACCEPTOR")
    ent = _identity_match(
        preauth, level, dr,
        principal=payload.get("acceptor_principal"),
        role=payload.get("acceptor_role"),
        key_id=payload.get("acceptor_key_id"))
    if ent is None:
        raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_ACCEPTOR_IDENTITY_NOT_PINNED")
    for k, want in (
        ("residual_id", rec.get("residual_id")), ("level", level),
        ("acceptor_principal", payload.get("acceptor_principal")),
        ("acceptor_role", payload.get("acceptor_role")),
        ("acceptor_key_id", payload.get("acceptor_key_id")),
        ("preauth_policy_digest", payload.get("preauth_policy_digest")),
        ("proposal_digest", proposal_digest(rec)),
        ("decision", "ACCEPTED_UNTIL"),
    ):
        if dr.get(k) != want:
            raise ResidualLedgerError("RESIDUAL_ACCEPTANCE_BINDING_MISMATCH:" + k)


def propose(ledger: ResidualLedger, rec: dict[str, Any], *, actor: str,
            now: str | None = None) -> dict[str, Any]:
    rec = dict(rec)
    if rec.get("status") not in (None, "PROPOSED"):
        raise ResidualLedgerError("RESIDUAL_PROPOSE_MUST_BE_PROPOSED")
    rec["status"] = "PROPOSED"
    rec.setdefault("created_at", now or utcnow())
    rec.setdefault("reopen_history", [])
    rec.setdefault("closure_evidence", None)
    rec.setdefault("last_evaluated_at", rec["created_at"])
    rec.setdefault("acceptor_principal", None)
    rec.setdefault("acceptor_role", None)
    rec.setdefault("acceptor_decision_receipt", None)
    rec.setdefault("preauth_policy_digest", None)
    rec.setdefault("accepted_at", None)
    rec.setdefault("valid_until", None)
    errs = validate_record_schema(rec)
    if errs:
        raise ResidualLedgerError("RESIDUAL_SCHEMA_INVALID", ",".join(errs[:6]))
    if _norm_principal(rec.get("proposer_principal")) == "":
        raise ResidualLedgerError("RESIDUAL_PROPOSER_MISSING")
    rec["proposal_digest"] = proposal_digest(rec)
    return ledger._append("PROPOSED", rec["residual_id"], rec, actor, now)


def accept(ledger: ResidualLedger, preauth: dict[str, Any], residual_id: str, *,
           acceptor_principal: str, acceptor_role: str, acceptor_key_id: str,
           decision_receipt: dict[str, Any] | str, now: str | None = None,
           owner_explicit: bool = False,
           consequence_card_digest: str | None = None,
           owner_decision_ref: str | None = None,
           compensation_verified: bool | None = None,
           owner_decision_receipt: dict[str, Any] | None = None,
           owner_public_key_pem: str | None = None,
           consequence_card: dict[str, Any] | None = None) -> dict[str, Any]:
    if preauth.get("_pinned_digest_verified") is not True:
        raise ResidualLedgerError("RESIDUAL_PREAUTH_PINNED_VERIFICATION_REQUIRED")
    verify_preauth_external_anchor(preauth)
    state = ledger.state()
    if residual_id not in state:
        raise ResidualLedgerError("RESIDUAL_NOT_FOUND", residual_id)
    rec = state[residual_id]
    if rec.get("status") != "PROPOSED":
        raise ResidualLedgerError("RESIDUAL_NOT_PROPOSED", str(rec.get("status")))
    prop_digest = proposal_digest(rec)
    errs = validate_record_schema(rec)
    if errs:
        raise ResidualLedgerError("RESIDUAL_SCHEMA_INVALID", ",".join(errs[:6]))
    if _norm_principal(rec.get("acceptor_principal")) == _norm_principal(rec.get("proposer_principal")):
        raise ResidualLedgerError("RESIDUAL_SELF_ACCEPT_FORBIDDEN")
    if _norm_principal(acceptor_principal) == _norm_principal(rec.get("proposer_principal")):
        raise ResidualLedgerError("RESIDUAL_SELF_ACCEPT_FORBIDDEN")
    if acceptor_key_id and acceptor_key_id == rec.get("proposer_key_id"):
        raise ResidualLedgerError("RESIDUAL_SAME_KEY_FORBIDDEN")
    level = rec["level"]
    roles = preauth.get("accepted_roles_by_level") or {}
    if acceptor_role not in (roles.get(level) or []):
        raise ResidualLedgerError("RESIDUAL_ACCEPTOR_ROLE_NOT_PREAUTHORIZED", acceptor_role)
    if level == "S":
        if (not isinstance(owner_decision_receipt, dict)
                or not consequence_card_digest or not isinstance(consequence_card, dict)):
            raise ResidualLedgerError(
                "RESIDUAL_S_LEVEL_REQUIRES_SIGNED_OWNER_DECISION_RECEIPT")
        from .consequence_card import verify_consequence_card
        card_check = verify_consequence_card(consequence_card)
        if (not card_check["ok"]
                or consequence_card.get("card_digest") != consequence_card_digest):
            raise ResidualLedgerError("RESIDUAL_S_CONSEQUENCE_CARD_INVALID")
        if owner_decision_receipt.get("kind") != "AES_OWNER_DECISION_RECEIPT":
            raise ResidualLedgerError("RESIDUAL_S_OWNER_RECEIPT_KIND_INVALID")
        if owner_decision_receipt.get("scope") != "RESIDUAL_S_ACCEPTANCE":
            raise ResidualLedgerError("RESIDUAL_S_OWNER_SCOPE_INVALID")
        if owner_decision_receipt.get("residual_id") != residual_id:
            raise ResidualLedgerError("RESIDUAL_S_OWNER_RESIDUAL_ID_MISMATCH")
        if owner_decision_receipt.get("proposal_digest") != prop_digest:
            raise ResidualLedgerError("RESIDUAL_S_OWNER_PROPOSAL_MISMATCH")
        if not str(owner_decision_receipt.get("owner_ref") or "").startswith("owner:"):
            raise ResidualLedgerError("RESIDUAL_S_OWNER_REF_INVALID")
        if not isinstance(owner_decision_receipt.get("subject_digest"), str) \
                or not owner_decision_receipt.get("subject_digest"):
            raise ResidualLedgerError("RESIDUAL_S_OWNER_SUBJECT_REQUIRED")
        # R7-07: pinned identity must match principal+role+key_id and signature.
        ent = _identity_match(preauth, level, owner_decision_receipt,
                              principal=acceptor_principal, role=acceptor_role,
                              key_id=acceptor_key_id)
        if ent is None:
            raise ResidualLedgerError("RESIDUAL_S_OWNER_SIGNATURE_UNVERIFIED")
        matched_key = str(ent.get("public_key_pem"))
        if owner_decision_receipt.get("decision") != "ACCEPT":
            raise ResidualLedgerError("RESIDUAL_S_OWNER_DECISION_NOT_ACCEPT")
        if owner_decision_receipt.get("consequence_card_digest") != consequence_card_digest:
            raise ResidualLedgerError("RESIDUAL_S_CONSEQUENCE_CARD_DIGEST_MISMATCH")
        if owner_decision_receipt.get("subject_digest") != rec.get("subject_digest"):
            raise ResidualLedgerError("RESIDUAL_S_OWNER_SUBJECT_MISMATCH")
        if owner_public_key_pem and owner_public_key_pem != matched_key:
            raise ResidualLedgerError("RESIDUAL_S_OWNER_KEY_MISMATCH")
    else:
        # L/M: acceptor identity is authenticated by a signature under a key
        # pinned in preauth for that level; an arbitrary principal string is
        # not sufficient.
        if not isinstance(decision_receipt, dict):
            raise ResidualLedgerError("RESIDUAL_DECISION_RECEIPT_MUST_BE_SIGNED_OBJECT")
        ent = _identity_match(preauth, level, decision_receipt,
                              principal=acceptor_principal, role=acceptor_role,
                              key_id=acceptor_key_id)
        if ent is None:
            raise ResidualLedgerError("RESIDUAL_ACCEPTOR_IDENTITY_MISMATCH")
        for k, want in (("residual_id", residual_id), ("level", level),
                        ("acceptor_principal", acceptor_principal),
                        ("acceptor_role", acceptor_role),
                        ("acceptor_key_id", acceptor_key_id),
                        ("preauth_policy_digest", preauth.get("preauth_policy_digest")),
                        ("proposal_digest", prop_digest),
                        ("decision", "ACCEPTED_UNTIL")):
            if decision_receipt.get(k) != want:
                raise ResidualLedgerError("RESIDUAL_DECISION_RECEIPT_BINDING_MISMATCH:" + k)
    max_q = (preauth.get("max_impact_quantity_by_level") or {}).get(level)
    if max_q is not None and rec.get("impact_ceiling_quantity") is not None:
        try:
            _q = float(rec["impact_ceiling_quantity"])
        except (TypeError, ValueError):
            raise ResidualLedgerError("RESIDUAL_IMPACT_NOT_NUMERIC")
        if _q > float(max_q):
            raise ResidualLedgerError("RESIDUAL_IMPACT_EXCEEDS_PREAUTH")
    created = parse_ts(rec["created_at"])
    deadline = parse_ts(rec["deadline_absolute"])
    now_dt = parse_ts(now or utcnow())
    if created is None or deadline is None or now_dt is None:
        raise ResidualLedgerError("RESIDUAL_TIME_INVALID")
    if now_dt >= deadline:
        raise ResidualLedgerError("RESIDUAL_EXPIRED_BEFORE_ACCEPT")
    suggested_valid = min(deadline, created + timedelta(days=LEVEL_MAX_DAYS[level]))
    if isinstance(decision_receipt, dict):
        receipt_obj = dict(decision_receipt)
        receipt_obj.setdefault("residual_id", residual_id)
        receipt_obj.setdefault("acceptor_principal", acceptor_principal)
        receipt_obj.setdefault("acceptor_role", acceptor_role)
        receipt_obj.setdefault("acceptor_key_id", acceptor_key_id)
        receipt_obj.setdefault("preauth_policy_digest", preauth.get("preauth_policy_digest"))
        receipt_obj.setdefault("decided_at", now or utcnow())
        receipt_digest = canonical_digest(receipt_obj)
    else:
        receipt_obj = {"receipt_digest": str(decision_receipt)}
        receipt_digest = str(decision_receipt)
    if compensation_verified is None:
        compensation_verified = bool(rec.get("compensation_verified"))
    payload = {
        "acceptor_principal": acceptor_principal,
        "acceptor_role": acceptor_role,
        "acceptor_key_id": acceptor_key_id,
        "acceptor_decision_receipt": receipt_digest,
        "preauth_policy_digest": preauth.get("preauth_policy_digest"),
        "accepted_at": _iso(now_dt),
        "valid_until": _iso(suggested_valid),
        "compensation_verified": bool(compensation_verified),
        "claim_ceiling": CLAIM_CEILING,
        "proposal_digest": prop_digest,
    }
    if level == "S":
        payload["owner_decision_receipt"] = owner_decision_receipt
        payload["consequence_card"] = consequence_card
        # store subject for state-level re-verification
        payload["subject_digest"] = rec.get("subject_digest")
    elif isinstance(decision_receipt, dict):
        payload["decision_receipt"] = decision_receipt
    if level == "S":
        payload["owner_explicit"] = True
        payload["consequence_card_digest"] = consequence_card_digest
        payload["owner_decision_ref"] = owner_decision_receipt.get("owner_ref")
        payload["owner_decision_receipt_digest"] = canonical_digest(owner_decision_receipt)
    return ledger._append("ACCEPTED_UNTIL", residual_id, payload, acceptor_principal, now)


def _reopen(ledger: ResidualLedger, rid: str, reason: str, trigger: str,
            actor: str, now: str) -> dict[str, Any]:
    return ledger._append("REOPENED", rid, {"reason": reason, "trigger": trigger},
                          actor, now)


def preflight(ledger: ResidualLedger, *, now: str | None = None,
              scope: str | None = None, subject_digest: str | None = None,
              active_triggers: Iterable[str] = (), actor: str = "event-driven-preflight",
              mutate: bool = True) -> dict[str, Any]:
    """Existing-entry preflight: expire/trigger/scope changes -> REOPENED."""
    now_s = now or utcnow()
    now_dt = parse_ts(now_s)
    if now_dt is None:
        raise ResidualLedgerError("PREFLIGHT_NOW_INVALID")
    triggers = {str(t) for t in active_triggers}
    state = ledger.state()
    reopened: list[dict[str, Any]] = []
    expired: list[str] = []
    blocked_scopes: set[str] = set()
    already_blocked: list[str] = []
    for rid, rec in sorted(state.items()):
        if rec.get("status") == "REOPENED":
            # F-01: an unresolved reopened residual stays blocking on every
            # subsequent preflight until an authenticated closure is recorded.
            already_blocked.append(rid)
            blocked_scopes.add(str(rec.get("scope")))
            continue
        if rec.get("status") != "ACCEPTED_UNTIL":
            continue
        reason = None
        trigger = None
        deadline = parse_ts(rec.get("deadline_absolute"))
        valid_until = parse_ts(rec.get("valid_until"))
        if deadline is None or deadline <= now_dt:
            reason, trigger = "DEADLINE_EXPIRED", "deadline"
            expired.append(rid)
        elif valid_until is not None and valid_until <= now_dt:
            reason, trigger = "VALID_UNTIL_EXPIRED", "valid_until"
            expired.append(rid)
        elif triggers and str(rec.get("trigger_condition")) in triggers:
            reason, trigger = "TRIGGER_CONDITION_MET", str(rec.get("trigger_condition"))
        elif (scope is not None and rec.get("scope") == scope and subject_digest
              and rec.get("subject_digest") and rec.get("subject_digest") != subject_digest):
            reason, trigger = "SCOPE_SUBJECT_CHANGED", "subject_digest"
        elif rec.get("compensation_verified") is False:
            reason, trigger = "COMPENSATION_INVALID", "compensation"
        if reason:
            blocked_scopes.add(str(rec.get("scope")))
            reopened.append({"residual_id": rid, "reason": reason, "trigger": trigger})
            if mutate:
                _reopen(ledger, rid, reason, trigger, actor, now_s)
    after = ledger.state() if mutate else state
    still_accepted = sorted(r for r, v in after.items() if v.get("status") == "ACCEPTED_UNTIL")
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_RESIDUAL_PREFLIGHT_RECEIPT",
        "evaluated_at": now_s,
        "reopen_mode": REOPEN_MODE,
        "mutated": bool(mutate and reopened),
        "ok": not reopened and not already_blocked,
        "reopened": reopened,
        "already_blocked": sorted(already_blocked),
        "expired": sorted(expired),
        "blocked_scopes": sorted(blocked_scopes),
        "still_accepted": still_accepted,
        "ledger_head": ledger.head(),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def close(ledger: ResidualLedger, residual_id: str, *, closure_evidence: str,
          actor: str, now: str | None = None) -> dict[str, Any]:
    state = ledger.state()
    rec = state.get(residual_id)
    if not rec:
        raise ResidualLedgerError("RESIDUAL_NOT_FOUND", residual_id)
    if rec.get("status") != "REOPENED":
        raise ResidualLedgerError("RESIDUAL_NOT_CLOSABLE", str(rec.get("status")))
    if not closure_evidence:
        raise ResidualLedgerError("RESIDUAL_CLOSURE_EVIDENCE_REQUIRED")
    return ledger._append("CLOSED", residual_id,
                          {"closure_evidence": closure_evidence}, actor, now)


def reject(ledger: ResidualLedger, residual_id: str, *, reason: str,
           actor: str, now: str | None = None) -> dict[str, Any]:
    if not reason:
        raise ResidualLedgerError("RESIDUAL_REJECT_REASON_REQUIRED")
    rec = ledger.state().get(residual_id)
    if not rec:
        raise ResidualLedgerError("RESIDUAL_NOT_FOUND", residual_id)
    if rec.get("status") not in ("PROPOSED", "REOPENED"):
        raise ResidualLedgerError("RESIDUAL_NOT_REJECTABLE", str(rec.get("status")))
    return ledger._append("REJECTED", residual_id, {"reason": reason}, actor, now)


def summary(ledger: ResidualLedger, now: str | None = None) -> dict[str, Any]:
    now_dt = parse_ts(now or utcnow())
    state = ledger.state()
    active, expired, reopened, closed, rejected, invalid = [], [], [], [], [], []
    for rid, rec in sorted(state.items()):
        errs = validate_record_schema(rec)
        if errs:
            invalid.append({"residual_id": rid, "errors": errs})
        status = rec.get("status")
        if status == "ACCEPTED_UNTIL":
            dl = parse_ts(rec.get("deadline_absolute"))
            if dl is None or now_dt is None or dl <= now_dt:
                expired.append(rid)
            else:
                active.append(rid)
        elif status == "REOPENED":
            reopened.append(rid)
        elif status == "CLOSED":
            closed.append(rid)
        elif status == "REJECTED":
            rejected.append(rid)
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_RESIDUAL_LEDGER_SUMMARY",
        "as_of": _iso(now_dt) if now_dt else None,
        "reopen_mode": REOPEN_MODE,
        "ledger": ledger.head(),
        "counts": {"total": len(state), "active": len(active), "expired": len(expired),
                   "reopened": len(reopened), "closed": len(closed),
                   "rejected": len(rejected), "invalid": len(invalid)},
        "active": active, "expired": expired, "reopened": reopened,
        "closed": closed, "rejected": rejected, "invalid": invalid,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def make_record(*, residual_id: str, scope: str, subject_digest: str,
                source_event: str, created_at: str, level: str,
                residual_class: str, reason: str, impact_quantity: float,
                impact_unit: str, impact_worst: str, reversibility_window: str,
                trigger_condition: str, deadline_absolute: str, owner_ticket: str,
                compensation_ref: str, compensation_verified: bool,
                evidence_refs: list[str], proposer_principal: str,
                proposer_key_id: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_RESIDUAL_RECORD",
        "residual_id": residual_id,
        "created_at": created_at,
        "opened_at": created_at,
        "source_event": source_event,
        "scope": scope,
        "subject_digest": subject_digest,
        "impact_ceiling_quantity": impact_quantity,
        "impact_ceiling_unit": impact_unit,
        "impact_ceiling_worst": impact_worst,
        "reversibility_window": reversibility_window,
        "level": level,
        "residual_class": residual_class,
        "reason": reason,
        "evidence_refs": list(evidence_refs),
        "proposer_principal": proposer_principal,
        "proposer_key_id": proposer_key_id,
        "acceptor_principal": None,
        "acceptor_role": None,
        "acceptor_decision_receipt": None,
        "preauth_policy_digest": None,
        "accepted_at": None,
        "trigger_condition": trigger_condition,
        "deadline_absolute": deadline_absolute,
        "owner_ticket": owner_ticket,
        "compensation_ref": compensation_ref,
        "compensation_verified": bool(compensation_verified),
        "valid_until": deadline_absolute,
        "status": "PROPOSED",
        "reopen_history": [],
        "closure_evidence": None,
        "last_evaluated_at": created_at,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def default_ledger_path() -> Path:
    """Single canonical global ledger location (existing AMBP governance)."""
    return Path(__file__).resolve().parents[3] / "AMBP" / "governance" / "RESIDUAL-LEDGER.jsonl"


def reset_ledger_anchor(ledger_path: str | Path | None = None) -> None:
    trust_anchors.reset_ledger_anchor(ledger_path or default_ledger_path())


def active_triggers_path() -> Path:
    return Path(__file__).resolve().parents[3] / "AMBP" / "governance" / "RESIDUAL-ACTIVE-TRIGGERS.json"


def load_active_triggers() -> list[str]:
    p = active_triggers_path()
    if not p.is_file():
        raise ResidualLedgerError("RESIDUAL_ACTIVE_TRIGGERS_MISSING")
    doc = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("kind") != "AES_RESIDUAL_ACTIVE_TRIGGERS":
        raise ResidualLedgerError("RESIDUAL_ACTIVE_TRIGGERS_INVALID")
    trig = doc.get("active_triggers")
    if not isinstance(trig, list) or any(not isinstance(x, str) for x in trig):
        raise ResidualLedgerError("RESIDUAL_ACTIVE_TRIGGERS_INVALID")
    return list(trig)


def preflight_if_present(*, now: str | None = None, scope: str | None = None,
                         subject_digest: str | None = None,
                         active_triggers: Iterable[str] = (),
                         ledger_path: str | Path | None = None,
                         mutate: bool = True) -> dict[str, Any]:
    """Call from every existing gate entry point; no ledger -> no-op."""
    p = Path(ledger_path) if ledger_path else default_ledger_path()
    if not p.exists():
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_RESIDUAL_PREFLIGHT_RECEIPT",
            "ok": False,
            "errors": ["RESIDUAL_LEDGER_MISSING_FAIL_CLOSED"],
            "ledger_absent": True,
            "mutated": False,
            "reopened": [],
            "expired": [],
            "blocked_scopes": ["GLOBAL"],
            "still_accepted": [],
            "reopen_mode": REOPEN_MODE,
            "ledger_path": str(p),
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    try:
        out = preflight(ResidualLedger(p), now=now, scope=scope,
                        subject_digest=subject_digest,
                        active_triggers=active_triggers, mutate=mutate)
    except ResidualLedgerError as exc:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_RESIDUAL_PREFLIGHT_RECEIPT",
            "ok": False,
            "errors": ["RESIDUAL_PREFLIGHT_ERROR:" + str(exc.code)],
            "ledger_absent": False,
            "mutated": False,
            "reopened": [],
            "already_blocked": [],
            "expired": [],
            "blocked_scopes": ["GLOBAL"],
            "still_accepted": [],
            "reopen_mode": REOPEN_MODE,
            "ledger_path": str(p),
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    out["ledger_absent"] = False
    out["ledger_path"] = str(p)
    return out


def production_preflight(*, scope: str, subject_digest: str | None = None,
                         now: str | None = None, mutate: bool = True) -> dict[str, Any]:
    """Gate-entry preflight: evaluates configured active triggers + subject."""
    try:
        triggers = load_active_triggers()
    except ResidualLedgerError as exc:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_RESIDUAL_PREFLIGHT_RECEIPT",
            "ok": False, "errors": [str(exc.code)], "mutated": False,
            "reopened": [], "already_blocked": [], "expired": [],
            "blocked_scopes": ["GLOBAL"], "still_accepted": [],
            "reopen_mode": REOPEN_MODE, "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    if subject_digest is None:
        try:
            from ..full_scope import _subject_from_root
            root = Path(__file__).resolve().parents[3]
            subject_digest = _subject_from_root(root)[0]
        except Exception:
            return {
                "schema_version": SCHEMA_VERSION,
                "kind": "AES_RESIDUAL_PREFLIGHT_RECEIPT",
                "ok": False, "errors": ["RESIDUAL_SUBJECT_DIGEST_UNAVAILABLE"],
                "mutated": False, "reopened": [], "already_blocked": [],
                "expired": [], "blocked_scopes": ["GLOBAL"],
                "still_accepted": [], "reopen_mode": REOPEN_MODE,
                "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False,
            }
    return preflight_if_present(now=now, scope=scope, subject_digest=subject_digest,
                                active_triggers=triggers, mutate=mutate)


__all__ = [
    "FORBIDDEN_RESIDUAL_CLASSES", "GENESIS_HASH", "LEVELS", "LEVEL_MAX_DAYS",
    "REOPEN_MODE", "REQUIRED_FIELDS", "ResidualLedger", "ResidualLedgerError",
    "accept", "canonical_digest", "close", "load_preauth", "make_record",
    "parse_ts", "preflight", "preflight_if_present", "production_preflight",
    "default_ledger_path", "reset_ledger_anchor", "load_active_triggers",
    "propose", "proposal_digest", "reject", "summary", "validate_record_schema",
]
