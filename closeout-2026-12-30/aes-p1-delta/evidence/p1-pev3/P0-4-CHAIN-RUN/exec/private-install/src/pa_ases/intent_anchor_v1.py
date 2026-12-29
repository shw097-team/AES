"""PA-owned trusted-pin Owner intent anchor ledger (REQ-AES-147)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .v1_common import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
VERIFIED_SOURCE_KIND = "VERIFIED_OWNER_TURN"
OWNER_EXPLICIT = "OWNER_EXPLICIT"
LEGACY_CLASS = "LEGACY_UNVERIFIED"


class IntentAnchorError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _sha_text(text: str) -> str:
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def _hex64(v) -> bool:
    return (isinstance(v, str) and len(v) == 64
            and all(c in "0123456789abcdef" for c in v.lower()))


def _text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _error(code: str, message: str) -> dict:
    return {"ok": False, "code": code, "message": message, "claim_ceiling": CLAIM_CEILING}


def _is_explicit_claim(anchor: dict) -> bool:
    return (anchor.get("role") == "explicit"
            or anchor.get("authority") in (OWNER_EXPLICIT, "OWNER")
            or anchor.get("source_kind") == VERIFIED_SOURCE_KIND)


def _locator(anchor: dict) -> str | None:
    loc = anchor.get("locator") or anchor.get("source_locator")
    return loc if _text(loc) else None


def _resolve_pin(trusted_pins: dict, anchor: dict, evidence: dict) -> tuple[str | None, object]:
    for key in (evidence.get("locator"), evidence.get("path"), _locator(anchor),
                anchor.get("evidence_locator"), anchor.get("raw_ref")):
        if key and key in trusted_pins:
            return key, trusted_pins[key]
    return None, None


def _parse_pin(pin):
    if isinstance(pin, str):
        return {"text_sha256": pin, "evidence_sha256": None,
                "session_id": None, "turn_index": None}
    if isinstance(pin, dict):
        return {
            "text_sha256": (pin.get("text_sha256") or pin.get("verbatim_sha256")
                            or pin.get("sha256")),
            "evidence_sha256": pin.get("evidence_sha256") or pin.get("raw_sha256"),
            "session_id": pin.get("session_id"),
            "turn_index": pin.get("turn_index"),
        }
    return None


def validate_anchor(anchor: dict, *, trusted_pins: dict | None = None,
                    evidence_root: str | Path | None = None) -> dict:
    """Validate one anchor against a host/config trusted pin manifest.

    ``trusted_pins`` maps locator/evidence path to expected text/evidence
    sha256 (string or dict).  OWNER_EXPLICIT anchors MUST carry
    source_kind=VERIFIED_OWNER_TURN, authority=OWNER_EXPLICIT, full verbatim
    text + sha256, session/turn/timestamp, speaker=Owner and external
    evidence(path, sha256, locator, session_id, turn_index) that hits a
    host/config trusted pin. An untrusted/incomplete anchor never validates as
    OWNER_EXPLICIT.
    """
    if not isinstance(anchor, dict):
        return _error("INTENT_ANCHOR_INVALID", "anchor 必須是物件")
    aid = anchor.get("anchor_id") or anchor.get("id")
    if not _text(aid):
        return _error("INTENT_ANCHOR_ID_MISSING", "anchor 缺 anchor_id")
    explicit_claim = _is_explicit_claim(anchor)
    locator = _locator(anchor)
    text = anchor.get("verbatim_text")
    if not _text(text):
        return _error("INTENT_QUOTE_NOT_VERBATIM", f"{aid} 缺 verbatim_text")
    actual_sha = _sha_text(text)
    declared = [anchor.get(k) for k in ("verbatim_sha256", "text_sha256") if anchor.get(k) is not None]
    if any(d != actual_sha for d in declared):
        return _error("INTENT_EVIDENCE_DIGEST_MISMATCH", f"{aid} quote sha 不符")
    speaker = anchor.get("speaker")
    if explicit_claim and speaker not in ("Owner", "owner", "使用者", "人類"):
        return _error("INTENT_EVIDENCE_SPEAKER_NOT_OWNER", f"{aid} speaker 非 Owner")
    if anchor.get("redaction") is not None:
        red = anchor.get("redaction")
        if not isinstance(red, dict) or not isinstance(red.get("fields"), list) \
                or not red.get("fields") or not all(_text(x) for x in red["fields"]) \
                or not _hex64(red.get("original_range_sha256")) \
                or not _text(red.get("policy")):
            return _error("INTENT_REDACTION_INVALID", f"{aid} redaction 記錄不完整")
    if not explicit_claim:
        # Readable historical/context-only record: never awards verified credit.
        return {
            "ok": True,
            "anchor_id": aid,
            "verbatim_sha256": actual_sha,
            "locator": locator,
            "speaker": speaker,
            "verified_owner_explicit": False,
            "classification": LEGACY_CLASS,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    # ---- explicit claim: strict fail-closed validation ---------------------
    if not locator:
        return _error("INTENT_EVIDENCE_LOCATOR_INVALID", f"{aid} 缺 locator")
    if not _text(anchor.get("session_id")) and not _text(anchor.get("session")):
        return _error("INTENT_EVIDENCE_SESSION_MISMATCH", f"{aid} 缺 session")
    if anchor.get("turn_index") is None and not _text(anchor.get("turn_id")):
        return _error("INTENT_EVIDENCE_TURN_INDEX_MISMATCH", f"{aid} 缺 turn")
    if anchor.get("authority") != OWNER_EXPLICIT \
            or anchor.get("role") != "explicit" \
            or anchor.get("source_kind") != VERIFIED_SOURCE_KIND:
        return _error("INTENT_AUTHORITY_LAUNDERED",
                      f"{aid} OWNER_EXPLICIT 須 role=explicit/source_kind={VERIFIED_SOURCE_KIND}/authority=OWNER_EXPLICIT")
    if not _text(anchor.get("timestamp_utc") or anchor.get("timestamp")):
        return _error("INTENT_SOURCE_UNVERIFIED", f"{aid} 缺 timestamp_utc")
    evidence = anchor.get("evidence") if isinstance(anchor.get("evidence"), dict) \
        else anchor.get("external_evidence")
    if not isinstance(evidence, dict):
        return _error("INTENT_SOURCE_UNVERIFIED", f"{aid} 缺外部 evidence")
    for field in ("path", "sha256", "locator", "session_id"):
        if not _text(evidence.get(field)):
            return _error("INTENT_SOURCE_UNVERIFIED", f"{aid} evidence 缺 {field}")
    if not _hex64(evidence.get("sha256")):
        return _error("INTENT_SOURCE_UNVERIFIED", f"{aid} evidence sha256 非法")
    if evidence.get("turn_index") is None:
        return _error("INTENT_SOURCE_UNVERIFIED", f"{aid} evidence 缺 turn_index")
    if evidence["locator"] != locator:
        return _error("INTENT_EVIDENCE_LOCATOR_INVALID", f"{aid} evidence locator 不符")
    anchor_session = anchor.get("session_id") or anchor.get("session")
    if evidence["session_id"] != anchor_session:
        return _error("INTENT_EVIDENCE_SESSION_MISMATCH", f"{aid} evidence session 不符")
    anchor_turn = anchor.get("turn_index") if anchor.get("turn_index") is not None else anchor.get("turn_id")
    if evidence["turn_index"] != anchor_turn:
        return _error("INTENT_EVIDENCE_TURN_INDEX_MISMATCH", f"{aid} evidence turn 不符")
    if trusted_pins is None:
        return _error("INTENT_SOURCE_UNVERIFIED", f"{aid} 缺 host/config trusted pins")
    if not isinstance(trusted_pins, dict) or not trusted_pins:
        return _error("INTENT_SOURCE_UNVERIFIED", "trusted_pins 必須是非空 host/config map")
    pin_key, raw_pin = _resolve_pin(trusted_pins, anchor, evidence)
    if pin_key is None:
        return _error("INTENT_EVIDENCE_NOT_TRUSTED", f"{aid} locator/evidence 未命中 trusted pin")
    pin = _parse_pin(raw_pin)
    if pin is None or (pin["text_sha256"] is None and pin["evidence_sha256"] is None):
        return _error("INTENT_SOURCE_UNVERIFIED", f"{aid} trusted pin 格式無效")
    if pin["text_sha256"] is not None and pin["text_sha256"] != actual_sha:
        return _error("INTENT_EVIDENCE_DIGEST_MISMATCH", f"{aid} trusted pin text digest 不符")
    if pin["evidence_sha256"] is not None and pin["evidence_sha256"] != evidence["sha256"]:
        return _error("INTENT_EVIDENCE_DIGEST_MISMATCH", f"{aid} trusted pin evidence digest 不符")
    if pin["session_id"] is not None and pin["session_id"] != anchor_session:
        return _error("INTENT_EVIDENCE_SESSION_MISMATCH", f"{aid} trusted pin session 不符")
    if pin["turn_index"] is not None and pin["turn_index"] != anchor_turn:
        return _error("INTENT_EVIDENCE_TURN_INDEX_MISMATCH", f"{aid} trusted pin turn 不符")
    if evidence_root is None:
        return _error("INTENT_SOURCE_UNVERIFIED", f"{aid} 需要 evidence_root 驗 raw evidence bytes")
    root = Path(evidence_root)
    ev_path = (root / evidence["path"]).resolve()
    try:
        ev_path.relative_to(root.resolve())
    except Exception:  # noqa: BLE001
        return _error("INTENT_EVIDENCE_LOCATOR_INVALID", f"{aid} evidence path 越界")
    if not ev_path.is_file():
        return _error("INTENT_EVIDENCE_NOT_TRUSTED", f"{aid} raw evidence 不存在：{evidence['path']}")
    raw = ev_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != evidence["sha256"]:
        return _error("INTENT_EVIDENCE_DIGEST_MISMATCH", f"{aid} raw evidence sha 不符")
    if anchor.get("raw_offset") is not None and anchor.get("raw_length") is not None:
        off, length = int(anchor["raw_offset"]), int(anchor["raw_length"])
        raw = raw[off:off + length]
    try:
        raw_text = raw.decode("utf-8", errors="strict")
    except Exception:  # noqa: BLE001
        return _error("INTENT_EVIDENCE_DIGEST_MISMATCH", f"{aid} raw evidence 非 UTF-8")
    if text not in raw_text:
        return _error("INTENT_EVIDENCE_QUOTE_MISMATCH", f"{aid} verbatim_text 非 raw 精確 substring")
    return {
        "ok": True,
        "anchor_id": aid,
        "verbatim_sha256": actual_sha,
        "locator": locator,
        "speaker": speaker,
        "verified_owner_explicit": True,
        "classification": "OWNER_EXPLICIT_VERIFIED",
        "pin_key": pin_key,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def validate_anchors(anchors: list[dict], *, trusted_pins: dict | None = None,
                     evidence_root: str | Path | None = None,
                     required_locators: list[str] | None = None) -> dict:
    errors: list[str] = []
    seen: set[str] = set()
    verified_locators: set[str] = set()
    explicit_count = 0
    for anchor in anchors or []:
        if not isinstance(anchor, dict):
            errors.append("INTENT_ANCHOR_INVALID")
            continue
        aid = anchor.get("anchor_id") or anchor.get("id") or "?"
        if aid in seen:
            errors.append(f"INTENT_ANCHOR_DUPLICATE:{aid}")
        seen.add(str(aid))
        rec = validate_anchor(anchor, trusted_pins=trusted_pins,
                              evidence_root=evidence_root)
        if not rec.get("ok"):
            errors.append(f"{rec.get('code')}:{aid}")
        elif rec.get("verified_owner_explicit"):
            explicit_count += 1
            loc = rec.get("locator")
            if loc:
                verified_locators.add(loc)
    for loc in required_locators or []:
        if loc not in verified_locators:
            errors.append(f"CURRENT_OWNER_INTENT_MISSING:{loc}")
    return {
        "schema_version": 1,
        "kind": "AES_INTENT_ANCHOR_LEDGER_VALIDATION",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "anchor_count": len(anchors or []),
        "verified_owner_explicit_count": explicit_count,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def _normalize_anchor_sources(sources: dict) -> list:
    anchors = sources.get("owner_intent_anchors") or sources.get("anchors")
    if anchors is not None:
        return list(anchors) if isinstance(anchors, list) else [anchors]
    out = []
    for turn in sources.get("turns") or []:
        if not isinstance(turn, dict):
            continue
        if not (turn.get("locator") or turn.get("source_locator")
                or turn.get("verbatim_text") or turn.get("trusted_evidence")):
            continue
        text = turn.get("verbatim_text") or turn.get("text") or ""
        out.append({
            "anchor_id": turn.get("anchor_id") or f"AN-{turn.get('id') or len(out)+1}",
            "role": "explicit" if turn.get("role") == "explicit" else "inferred",
            "speaker": turn.get("speaker") or "UNVERIFIED_LEGACY",
            "authority": turn.get("authority") or LEGACY_CLASS,
            "source_kind": turn.get("source_kind"),
            "locator": turn.get("locator") or turn.get("source_locator"),
            "session_id": turn.get("session_id") or turn.get("session"),
            "turn_index": turn.get("turn_index"),
            "timestamp_utc": turn.get("timestamp_utc") or turn.get("timestamp"),
            "verbatim_text": text,
            "verbatim_sha256": turn.get("sha256") or _sha_text(text),
            "evidence": turn.get("evidence"),
            "redaction": turn.get("redaction"),
        })
    return out


def ingest_anchors(sources: dict, *, trusted_pins: dict | None = None,
                   evidence_root: str | Path | None = None,
                   required_locators: list[str] | None = None) -> dict:
    """Build an append-only anchor ledger from host-verified evidence only."""
    if not isinstance(sources, dict):
        raise IntentAnchorError("INTENT_SOURCES_INVALID", "sources 必須是物件")
    anchors = _normalize_anchor_sources(sources)
    normalized = []
    errors: list[str] = []
    seen: dict[str, str] = {}
    verified_locators: set[str] = set()
    for a in anchors:
        if not isinstance(a, dict):
            errors.append("INTENT_ANCHOR_INVALID")
            continue
        aid = a.get("anchor_id") or a.get("id") or "?"
        row = dict(a)
        if not _text(row.get("anchor_id")) and not _text(row.get("id")):
            row["anchor_id"] = str(aid)
        sha_hint = row.get("verbatim_sha256") or row.get("text_sha256") or _sha_text(row.get("verbatim_text") or "")
        if aid in seen:
            if seen[aid] != sha_hint:
                errors.append(f"INTENT_ANCHOR_CONFLICT:{aid}")
            else:
                errors.append(f"INTENT_ANCHOR_DUPLICATE:{aid}")
            continue
        seen[aid] = sha_hint
        if row.get("redaction") is not None:
            red = row.get("redaction")
            if not isinstance(red, dict) or not isinstance(red.get("fields"), list) \
                    or not red.get("fields") or not all(_text(x) for x in red["fields"]) \
                    or not _hex64(red.get("original_range_sha256")) \
                    or not _text(red.get("policy")):
                errors.append(f"INTENT_REDACTION_INVALID:{aid}")
        explicit_claim = _is_explicit_claim(row)
        if explicit_claim:
            rec = validate_anchor(row, trusted_pins=trusted_pins,
                                  evidence_root=evidence_root)
            if rec.get("ok") and rec.get("verified_owner_explicit"):
                row["role"] = "explicit"
                row["authority"] = OWNER_EXPLICIT
                row["source_kind"] = VERIFIED_SOURCE_KIND
                row["text_sha256"] = rec["verbatim_sha256"]
                row["verified_owner_explicit"] = True
                if rec.get("locator"):
                    verified_locators.add(rec["locator"])
            else:
                errors.append(f"{rec.get('code') or 'INTENT_SOURCE_UNVERIFIED'}:{aid}")
                row["original_role"] = row.get("role")
                row["original_authority"] = row.get("authority")
                row["role"] = "inferred"
                row["authority"] = LEGACY_CLASS
                row["source_kind"] = LEGACY_CLASS
                row["verified_owner_explicit"] = False
        else:
            row["authority"] = LEGACY_CLASS if row.get("authority") not in (OWNER_EXPLICIT,) else row.get("authority")
            row["verified_owner_explicit"] = False
            if not _text(row.get("source_kind")):
                row["source_kind"] = LEGACY_CLASS
        normalized.append(row)
    for loc in required_locators or []:
        if loc not in verified_locators:
            errors.append(f"CURRENT_OWNER_INTENT_MISSING:{loc}")
    ledger = {
        "schema_version": 1,
        "kind": "AES_INTENT_ANCHOR_LEDGER_V1",
        "owner_intent_anchors": normalized,
        "required_locators": list(required_locators or []),
        "errors": sorted(set(errors)),
        "ok": not errors,
        "owner_explicit_count": sum(
            1 for a in normalized
            if a.get("role") == "explicit" and a.get("authority") == OWNER_EXPLICIT
            and a.get("verified_owner_explicit") is True
        ),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    ledger["ledger_digest"] = canonical_digest(
        {k: v for k, v in ledger.items() if k not in ("ledger_digest", "created_at")})
    return ledger


def load_trusted_pins(path: str | Path) -> dict:
    p = Path(path)
    doc = json.loads(p.read_text(encoding="utf-8-sig"))
    if not isinstance(doc, dict):
        raise IntentAnchorError("INTENT_EVIDENCE_NOT_TRUSTED", "trusted pin manifest 必須是物件")
    return doc
