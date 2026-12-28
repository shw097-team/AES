"""AES intent-binding contracts for AMBP r15/r16 closure (REQ-AES-148..151).

This is the thin AES consumer of the PA-owned intent ledger.  AES never
parses user prose into a second ledger and never upgrades unverified legacy
artifacts: it only validates JSON receipts, exact quote/projection text,
bindings, and fail-closed state transitions.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from .orchestration import AESError, canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
PROJECTION_DISPOSITIONS = (
    "PRESERVED", "NARROWED", "BROADENED", "TRANSFORMED", "DEFERRED", "OMITTED",
)
ACTIVE_ATOM_STATUSES = ("ACTIVE",)
ALL_NON_PRESERVED = tuple(x for x in PROJECTION_DISPOSITIONS if x != "PRESERVED")
KNOWN_DRIFT_CODES = {
    "MUST_WEAKENED", "MUST_NOT_WEAKENED", "MUST_DROPPED", "MUST_NOT_DROPPED",
    "OBLIGATION_ADDED", "OBLIGATION_STRENGTHENED", "OBLIGATION_DROPPED",
    "POLARITY_REVERSED", "PRIORITY_CHANGED", "SCOPE_NARROWED",
    "SCOPE_BROADENED", "NON_GOAL_DROPPED", "AUTHORITY_OMITTED",
    "ACCEPTANCE_WEAKENED", "PROCESS_DROPPED", "DEFINITION_CHANGED",
}
MODALITIES = ("MUST", "MUST_NOT", "SHOULD", "MAY")
OWNER_SPEAKERS = {"Owner", "owner", "使用者", "人類"}


def _sha(text: str) -> str:
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def _hex64(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value.lower()))


def _nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _as_list(value) -> list:
    return value if isinstance(value, list) else []


def _anchors(ledger: dict) -> list[dict]:
    for key in ("owner_intent_anchors", "anchors", "intent_anchors"):
        rows = ledger.get(key)
        if isinstance(rows, list):
            return [r for r in rows if isinstance(r, dict)]
    return []


def _atoms(ledger: dict) -> list[dict]:
    for key in ("atoms", "intent_atoms"):
        rows = ledger.get(key)
        if isinstance(rows, list):
            return [r for r in rows if isinstance(r, dict)]
    return []


def _projections(ledger: dict) -> list[dict]:
    for key in ("projections", "intent_projections"):
        rows = ledger.get(key)
        if isinstance(rows, list):
            return [r for r in rows if isinstance(r, dict)]
    return []


def _anchor_id(row: dict):
    return row.get("anchor_id") or row.get("id")


def _atom_id(row: dict):
    return row.get("atom_id") or row.get("id")


def _projection_id(row: dict):
    return row.get("projection_id") or row.get("id")


def _anchor_text(row: dict) -> str:
    for key in ("verbatim_text", "quote", "text"):
        if isinstance(row.get(key), str):
            return row[key]
    return ""


def _anchor_sha(row: dict):
    for key in ("verbatim_sha256", "quote_sha256", "redacted_text_sha256", "sha256"):
        if isinstance(row.get(key), str):
            return row[key]
    return None


def _normalize_newlines(text: str) -> str:
    return str(text).replace("\r\n", "\n").replace("\r", "\n")


def resolve_intent_trust_context(*, trusted_pins=None, evidence_root=None,
                                 ledger_path=None, root=None):
    """Resolve host/config trusted pins and raw-evidence root.

    Precedence: explicit arguments, ledger-file sibling TRUSTED-PINS.json,
    AES_INTENT_TRUSTED_PINS/AES_INTENT_EVIDENCE_ROOT env, then a repository
    root's current AMBP/r19 evidence directory.  A ledger is never trusted as
    its own pin authority.
    """
    lp = Path(ledger_path).resolve() if ledger_path is not None else None
    pins = trusted_pins
    ev_root = evidence_root
    if pins is None and lp is not None:
        sib = lp.parent / "TRUSTED-PINS.json"
        if sib.is_file():
            pins = json.loads(sib.read_text(encoding="utf-8-sig"))
    if ev_root is None and lp is not None:
        ev_root = lp.parent
    if pins is None:
        env_pins = os.environ.get("AES_INTENT_TRUSTED_PINS")
        if env_pins:
            p = Path(env_pins)
            if p.is_file():
                pins = json.loads(p.read_text(encoding="utf-8-sig"))
    if ev_root is None:
        env_root = os.environ.get("AES_INTENT_EVIDENCE_ROOT")
        if env_root:
            ev_root = Path(env_root)
    if pins is None and root is not None:
        # Current additive baseline first; legacy r14 is the fallback.
        for rel in ("AMBP/r20/evidence/TRUSTED-PINS.json",
                    "AMBP/r19/evidence/TRUSTED-PINS.json",
                    "AMBP/r18/evidence/TRUSTED-PINS.json",
                    "AMBP/evidence/TRUSTED-PINS.json"):
            p = Path(root) / rel
            if p.is_file():
                pins = json.loads(p.read_text(encoding="utf-8-sig"))
                if ev_root is None:
                    ev_root = p.parent
                break
    if isinstance(pins, (str, Path)):
        p = Path(pins)
        pins = json.loads(p.read_text(encoding="utf-8-sig")) if p.is_file() else None
    if isinstance(ev_root, str):
        ev_root = Path(ev_root)
    return pins if isinstance(pins, dict) else None, ev_root


def _parse_pin(raw_pin):
    if isinstance(raw_pin, str):
        return {"text_sha256": raw_pin, "evidence_sha256": None,
                "session_id": None, "turn_index": None}
    if isinstance(raw_pin, dict):
        return {
            "text_sha256": (raw_pin.get("text_sha256") or raw_pin.get("verbatim_sha256")
                            or raw_pin.get("sha256")),
            "evidence_sha256": (raw_pin.get("evidence_sha256")
                                or raw_pin.get("raw_sha256")),
            "session_id": raw_pin.get("session_id"),
            "turn_index": raw_pin.get("turn_index"),
        }
    return None


def _verify_pin_and_evidence(aid: str, row: dict, text: str, loc: str,
                             evidence: dict, *, trusted_pins, evidence_root) -> tuple[str, str]:
    """Return (pin_key, actual_evidence_sha256) or raise on any mismatch."""
    pins = trusted_pins
    ev_root = evidence_root
    if not isinstance(pins, dict) or not pins:
        raise AESError("INTENT_TRUSTED_CONTEXT_MISSING",
                       f"anchor {aid} 缺 host/config trusted pins")
    if ev_root is None:
        raise AESError("INTENT_TRUSTED_CONTEXT_MISSING",
                       f"anchor {aid} 缺 raw evidence root")
    pin_key = None
    raw_pin = None
    for key in (evidence.get("locator"), evidence.get("path"), loc,
                row.get("evidence_locator"), row.get("raw_ref")):
        if key and key in pins:
            pin_key, raw_pin = key, pins[key]
            break
    if pin_key is None:
        raise AESError("INTENT_EVIDENCE_NOT_TRUSTED",
                       f"anchor {aid} 的 locator/evidence 未命中 trusted pin")
    pin = _parse_pin(raw_pin)
    if pin is None or (pin["text_sha256"] is None and pin["evidence_sha256"] is None):
        raise AESError("INTENT_TRUSTED_CONTEXT_MISSING",
                       f"anchor {aid} trusted pin 格式無效")
    actual_text_sha = _sha(text)
    if pin["text_sha256"] is not None and pin["text_sha256"] != actual_text_sha:
        raise AESError("INTENT_EVIDENCE_DIGEST_MISMATCH",
                       f"anchor {aid} trusted pin text digest 不符")
    if pin["evidence_sha256"] is not None \
            and pin["evidence_sha256"] != evidence.get("sha256"):
        raise AESError("INTENT_EVIDENCE_DIGEST_MISMATCH",
                       f"anchor {aid} trusted pin evidence digest 不符")
    session = row.get("session_id") or row.get("session")
    if pin["session_id"] is not None and pin["session_id"] != session:
        raise AESError("INTENT_EVIDENCE_SESSION_MISMATCH",
                       f"anchor {aid} trusted pin session 不符")
    turn = row.get("turn_index") if row.get("turn_index") is not None else row.get("turn_id")
    if pin["turn_index"] is not None and pin["turn_index"] != turn:
        raise AESError("INTENT_EVIDENCE_TURN_INDEX_MISMATCH",
                       f"anchor {aid} trusted pin turn 不符")
    # Re-open and hash raw evidence bytes; a self-asserted boolean or digest
    # inside the ledger is never accepted as proof.
    root = Path(ev_root).resolve()
    ev_rel = str(evidence.get("path") or "")
    ep = Path(ev_rel)
    if not ev_rel or ep.is_absolute() or ".." in ep.parts:
        raise AESError("INTENT_EVIDENCE_LOCATOR_INVALID",
                       f"anchor {aid} evidence path 不安全")
    ev_path = (root / ep).resolve()
    try:
        ev_path.relative_to(root)
    except ValueError as exc:
        raise AESError("INTENT_EVIDENCE_LOCATOR_INVALID",
                       f"anchor {aid} evidence path 越界") from exc
    if not ev_path.is_file():
        raise AESError("INTENT_EVIDENCE_NOT_TRUSTED",
                       f"anchor {aid} raw evidence 不存在：{ev_rel}")
    raw = ev_path.read_bytes()
    actual_ev_sha = hashlib.sha256(raw).hexdigest()
    if actual_ev_sha != evidence.get("sha256"):
        raise AESError("INTENT_EVIDENCE_DIGEST_MISMATCH",
                       f"anchor {aid} raw evidence sha 不符")
    if row.get("raw_offset") is not None and row.get("raw_length") is not None:
        try:
            off, length = int(row["raw_offset"]), int(row["raw_length"])
        except (TypeError, ValueError) as exc:
            raise AESError("INTENT_EVIDENCE_LOCATOR_INVALID",
                           f"anchor {aid} raw_offset/raw_length 無效") from exc
        raw = raw[off:off + length]
    try:
        raw_text = raw.decode("utf-8", errors="strict")
    except Exception as exc:  # noqa: BLE001
        raise AESError("INTENT_EVIDENCE_DIGEST_MISMATCH",
                       f"anchor {aid} raw evidence 非 UTF-8") from exc
    if _normalize_newlines(text) not in _normalize_newlines(raw_text):
        raise AESError("INTENT_EVIDENCE_QUOTE_MISMATCH",
                       f"anchor {aid} verbatim_text 非 raw 精確子串")
    return pin_key, actual_ev_sha


def _verify_lossy_authorization(pid: str, row: dict, anchor_map: dict,
                                verified_explicit: set, ledger_digest: str,
                                review_root) -> tuple[str, str]:
    owner_ref = row.get("owner_authority_ref")
    owner_key, sep, auth_phrase = str(owner_ref or "").partition("#")
    owner_key = owner_key.split("/", 1)[0]
    if (not _nonempty_str(owner_ref) or not sep or not _nonempty_str(auth_phrase)
            or owner_key not in verified_explicit):
        raise AESError("INTENT_LOSSY_PROJECTION_UNAUTHORIZED",
                       f"projection {pid} 無可追溯 Owner authority")
    anchor_text = _anchor_text(anchor_map.get(owner_key) or {})
    if auth_phrase.casefold() not in anchor_text.casefold():
        raise AESError("INTENT_LOSSY_PROJECTION_UNAUTHORIZED",
                       f"projection {pid} owner_authority_ref 片段未見於 Owner 原文")
    review_ref = row.get("semantic_review_ref")
    m = re.fullmatch(r"review:([A-Za-z0-9._-]+)", str(review_ref or ""))
    if not m or review_root is None:
        raise AESError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                       f"projection {pid} semantic_review_ref 無法驗證")
    review_p = (Path(review_root) / (m.group(1) + ".json")).resolve()
    try:
        review_p.relative_to(Path(review_root).resolve())
    except ValueError as exc:
        raise AESError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                       f"projection {pid} review path 越界") from exc
    if not review_p.is_file():
        raise AESError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                       f"projection {pid} semantic review receipt 不存在")
    try:
        rv = json.loads(review_p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                       f"projection {pid} review receipt JSON 無效") from exc
    if (not isinstance(rv, dict) or rv.get("ok") is not True
            or rv.get("projection_id") != pid
            or rv.get("ledger_digest") != ledger_digest
            or rv.get("verdict") not in ("ACCEPT", "APPROVED", "PASS")):
        raise AESError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                       f"projection {pid} semantic review 與 ledger/projection 不符")
    return owner_key, review_ref


def _is_explicit_claim(row: dict) -> bool:
    return (row.get("role") in ("explicit", "OWNER_EXPLICIT")
            or row.get("authority") in ("OWNER_EXPLICIT", "OWNER")
            or row.get("source_kind") == "VERIFIED_OWNER_TURN"
            or row.get("verified_owner_explicit") is True)


def _verify_explicit_anchor(aid: str, row: dict, *, trusted_pins=None,
                            evidence_root=None) -> None:
    """Accept only a PA ingested+trusted-pin verified Owner anchor."""
    text = _anchor_text(row)
    if row.get("verified_owner_explicit") is not True:
        raise AESError("INTENT_SOURCE_UNVERIFIED",
                       f"anchor {aid} 未經 trusted-pin verification")
    if (row.get("role") != "explicit"
            or row.get("authority") != "OWNER_EXPLICIT"
            or row.get("source_kind") != "VERIFIED_OWNER_TURN"):
        raise AESError("INTENT_AUTHORITY_LAUNDERED",
                       f"anchor {aid} OWNER_EXPLICIT 欄位不一致")
    if row.get("speaker") not in OWNER_SPEAKERS:
        raise AESError("INTENT_EVIDENCE_SPEAKER_NOT_OWNER", f"anchor {aid} speaker 非 Owner")
    loc = row.get("locator") or row.get("source_locator")
    if not _nonempty_str(loc):
        raise AESError("INTENT_EVIDENCE_LOCATOR_INVALID", f"anchor {aid} 缺 locator")
    if not _nonempty_str(row.get("session_id") or row.get("session")):
        raise AESError("INTENT_EVIDENCE_SESSION_MISMATCH", f"anchor {aid} 缺 session")
    turn = row.get("turn_index")
    if turn is None and not _nonempty_str(row.get("turn_id")):
        raise AESError("INTENT_EVIDENCE_TURN_INDEX_MISMATCH", f"anchor {aid} 缺 turn")
    if not _nonempty_str(row.get("timestamp_utc") or row.get("timestamp")):
        raise AESError("INTENT_SOURCE_UNVERIFIED", f"anchor {aid} 缺 timestamp")
    evidence = row.get("evidence") if isinstance(row.get("evidence"), dict) \
        else row.get("external_evidence")
    if not isinstance(evidence, dict):
        raise AESError("INTENT_SOURCE_UNVERIFIED", f"anchor {aid} 缺 external evidence")
    for field in ("path", "sha256", "locator", "session_id"):
        if not _nonempty_str(evidence.get(field)):
            raise AESError("INTENT_SOURCE_UNVERIFIED", f"anchor {aid} evidence 缺 {field}")
    if not _hex64(evidence.get("sha256")):
        raise AESError("INTENT_SOURCE_UNVERIFIED", f"anchor {aid} evidence sha256 無效")
    if evidence.get("locator") != loc:
        raise AESError("INTENT_EVIDENCE_LOCATOR_INVALID", f"anchor {aid} evidence locator 不符")
    if evidence.get("session_id") != (row.get("session_id") or row.get("session")):
        raise AESError("INTENT_EVIDENCE_SESSION_MISMATCH", f"anchor {aid} evidence session 不符")
    if evidence.get("turn_index") is None or (
            turn is not None and evidence.get("turn_index") != turn):
        raise AESError("INTENT_EVIDENCE_TURN_INDEX_MISMATCH", f"anchor {aid} evidence turn 不符")
    _verify_pin_and_evidence(aid, row, text, loc, evidence,
                             trusted_pins=trusted_pins,
                             evidence_root=evidence_root)


def _ledger_without_digest(ledger: dict) -> dict:
    return {k: v for k, v in ledger.items()
            if k not in ("ledger_digest", "receipt_digest", "created_at")}


def validate_intent_ledger(ledger: dict, *, required_locators: list[str] | None = None,
                           trusted_evidence: list[str] | None = None,
                           trusted_pins=None, evidence_root=None) -> dict:
    """Validate a PA-owned ledger receipt without creating a second ledger.

    Returns a deterministic validation receipt on success and raises
    ``AESError`` with a named intent code on the first fail-closed violation.
    """
    if not isinstance(ledger, dict):
        raise AESError("INTENT_LEDGER_MISSING", "intent ledger 必須是 JSON 物件")
    digest = ledger.get("ledger_digest") or ledger.get("digest")
    if not _hex64(digest):
        raise AESError("INTENT_LEDGER_DIGEST_MISSING", "intent ledger 缺少 64-hex digest")
    actual = canonical_digest(_ledger_without_digest(ledger))
    if actual != digest.lower():
        raise AESError("INTENT_LEDGER_DIGEST_MISMATCH", "intent ledger digest 不符")
    if ledger.get("host_authenticity_verified") is True:
        raise AESError("INTENT_LEDGER_OVERCLAIM", "ledger 不得宣稱 host_authenticity_verified")
    if ledger.get("claim_ceiling") not in (None, CLAIM_CEILING):
        raise AESError("INTENT_LEDGER_OVERCLAIM", "ledger claim_ceiling 必須為 TEST_ENV_ONLY")
    if ledger.get("ok") is False or ledger.get("errors"):
        first = (ledger.get("errors") or ["INTENT_LEDGER_INVALID"])[0]
        raise AESError(str(first).split(":", 1)[0], "intent ledger 自身驗證未通過")

    anchors = _anchors(ledger)
    anchor_map: dict[str, dict] = {}
    verified_explicit: set[str] = set()
    pins_ctx, ev_ctx = resolve_intent_trust_context(
        trusted_pins=trusted_pins, evidence_root=evidence_root)
    review_root = None
    env_review = os.environ.get("AES_INTENT_SEMANTIC_REVIEW_ROOT")
    if env_review:
        review_root = Path(env_review)
    elif ev_ctx is not None:
        review_root = Path(ev_ctx) / "reviews"
    for row in anchors:
        aid = _anchor_id(row)
        if not _nonempty_str(aid):
            raise AESError("INTENT_ANCHOR_ID_MISSING", "anchor 缺少 anchor_id")
        if aid in anchor_map:
            raise AESError("INTENT_ANCHOR_DUPLICATE", f"anchor 重複：{aid}")
        text = _anchor_text(row)
        if not text.strip():
            raise AESError("INTENT_ANCHOR_QUOTE_MISSING", f"anchor {aid} 缺原文")
        declared = _anchor_sha(row)
        if declared is not None and declared != _sha(text):
            raise AESError("INTENT_ANCHOR_SHA_MISMATCH", f"anchor {aid} 原文 SHA 不符")
        if _is_explicit_claim(row):
            _verify_explicit_anchor(aid, row, trusted_pins=pins_ctx,
                                    evidence_root=ev_ctx)
            loc = row.get("locator") or row.get("source_locator")
            if trusted_evidence is not None and loc not in set(trusted_evidence):
                raise AESError("INTENT_EVIDENCE_NOT_TRUSTED",
                               f"anchor {aid} locator 不在 trusted pin")
            verified_explicit.add(aid)
        anchor_map[aid] = row

    atoms = _atoms(ledger)
    atom_map: dict[str, dict] = {}
    for row in atoms:
        atom_id = _atom_id(row)
        if not _nonempty_str(atom_id):
            raise AESError("INTENT_ATOM_ID_MISSING", "atom 缺少 atom_id")
        if atom_id in atom_map:
            raise AESError("INTENT_ATOM_DUPLICATE", f"atom 重複：{atom_id}")
        anchor_id = row.get("anchor_id")
        if anchor_id not in anchor_map:
            raise AESError("INTENT_ANCHOR_UNKNOWN", f"atom {atom_id} 指向未知 anchor")
        quote = row.get("quote")
        if not _nonempty_str(quote):
            raise AESError("INTENT_QUOTE_NOT_VERBATIM", f"atom {atom_id} 缺 quote")
        verbatim = _anchor_text(anchor_map[anchor_id])
        if _normalize_newlines(quote) not in _normalize_newlines(verbatim):
            raise AESError("INTENT_QUOTE_NOT_VERBATIM", f"atom {atom_id} quote 非原文連續子串")
        modality = row.get("modality")
        if modality not in MODALITIES:
            raise AESError("INTENT_MODALITY_INVALID", f"atom {atom_id} modality 無效")
        status = row.get("status", "ACTIVE")
        if status not in ("ACTIVE", "SUPERSEDED", "EXCLUDED"):
            raise AESError("INTENT_ATOM_STATUS_INVALID", f"atom {atom_id} status 無效")
        if status == "SUPERSEDED":
            target = row.get("superseded_by")
            if not _nonempty_str(target) or target not in {
                    _atom_id(a) for a in atoms if isinstance(a, dict)}:
                raise AESError("INTENT_SUPERSEDES_UNKNOWN",
                               f"atom {atom_id} superseded_by 未知")
        if status == "EXCLUDED" and not _nonempty_str(
                row.get("owner_authority_ref") or row.get("authority_ref")):
            raise AESError("INTENT_EXCLUSION_UNAUTHORIZED",
                           f"atom {atom_id} 排除缺 Owner authority")
        authority = row.get("authority")
        if authority == "OWNER_EXPLICIT":
            # Only a trusted-pin verified Owner anchor can confer OWNER_EXPLICIT.
            if anchor_id not in verified_explicit:
                raise AESError("INTENT_AUTHORITY_LAUNDERED",
                               f"atom {atom_id} 從未驗證 anchor 升格 OWNER_EXPLICIT")
        atom_map[atom_id] = row

    active_atoms = {k for k, v in atom_map.items()
                    if v.get("status", "ACTIVE") == "ACTIVE"}
    if not active_atoms and atoms:
        raise AESError("INTENT_ACTIVE_ATOMS_MISSING", "ledger 無 active atoms")

    projections = _projections(ledger)
    projection_map: dict[str, dict] = {}
    covered: set[str] = set()
    for row in projections:
        pid = _projection_id(row)
        if not _nonempty_str(pid):
            raise AESError("INTENT_PROJECTION_ID_MISSING", "projection 缺少 id")
        if pid in projection_map:
            raise AESError("INTENT_PROJECTION_DUPLICATE", f"projection 重複：{pid}")
        source_ids = row.get("source_atom_ids")
        if (not isinstance(source_ids, list) or not source_ids
                or any(not isinstance(x, str) for x in source_ids)):
            raise AESError("INTENT_PROJECTION_ATOMS_MISSING",
                           f"projection {pid} 缺 source_atom_ids")
        for sid in source_ids:
            if sid not in atom_map:
                raise AESError("INTENT_PROJECTION_ATOM_UNKNOWN",
                               f"projection {pid} 指向未知 atom {sid}")
        text = row.get("text")
        if not isinstance(text, str) or not text.strip():
            raise AESError("INTENT_PROJECTION_TEXT_MISSING",
                           f"projection {pid} 缺 text")
        disposition = row.get("disposition")
        if disposition not in PROJECTION_DISPOSITIONS:
            raise AESError("INTENT_PROJECTION_DISPOSITION_INVALID",
                           f"projection {pid} disposition 無效")
        expected = "".join(str(atom_map[sid].get("quote", "")) for sid in source_ids)
        if disposition == "PRESERVED":
            if _normalize_newlines(text) == _normalize_newlines(expected):
                pass
            elif (_normalize_newlines(expected) in _normalize_newlines(text)
                  and _normalize_newlines(text).strip() != _normalize_newlines(expected).strip()):
                raise AESError("INTENT_PRESERVED_CONTRADICTION",
                               f"projection {pid} 在原文外加入額外義務/矛盾")
            else:
                raise AESError("INTENT_SILENT_PARAPHRASE",
                               f"projection {pid} PRESERVED 非原文精確串接")
        else:
            if disposition == "OMITTED":
                covered.update(source_ids)
            else:
                covered.update(source_ids)
            loss = row.get("loss_descriptor")
            if not isinstance(loss, dict):
                raise AESError("INTENT_DRIFT_NOT_DECLARED",
                               f"projection {pid} 非 PRESERVED 缺 loss_descriptor")
            if not _nonempty_str(loss.get("change_kind")) or not _nonempty_str(
                    loss.get("rationale")) or not _nonempty_str(
                    loss.get("semantic_review_ref")):
                raise AESError("INTENT_LOSSLESS_DETAIL_MISSING",
                               f"projection {pid} loss_descriptor 欄位不完整")
            drift_codes = loss.get("drift_codes")
            if not isinstance(drift_codes, list) or not drift_codes:
                raise AESError("INTENT_DRIFT_NOT_DECLARED",
                               f"projection {pid} drift_codes 空")
            for code in drift_codes:
                if code not in KNOWN_DRIFT_CODES:
                    raise AESError("INTENT_DRIFT_CODE_UNKNOWN",
                                   f"projection {pid} 未知 drift code {code!r}")
            # Any non-PRESERVED projection is a lossy decision and needs a
            # verifiable Owner authority reference, not only MUST drift.
            _verify_lossy_authorization(
                pid, row, anchor_map, verified_explicit, actual, review_root)
        projection_map[pid] = row
    # Preserved projections cover their source atoms; a PRESERVED functional
    # mapping projection may map multiple atoms.  Every active atom must be
    # referenced by at least one projection.
    referenced = {sid for p in projections
                  for sid in (p.get("source_atom_ids") or [])
                  if isinstance(sid, str)}
    missing = sorted(active_atoms - referenced)
    if missing:
        raise AESError(f"INTENT_OBLIGATION_UNMAPPED:{missing[0]}",
                       f"active atom 未被 projection 覆蓋：{missing[0]}")
    # required_locators can live in the ledger or be supplied by host/config.
    req_locs = required_locators
    if req_locs is None:
        req_locs = ledger.get("required_locators")
    if req_locs is not None:
        if not isinstance(req_locs, list) or any(not _nonempty_str(x) for x in req_locs):
            raise AESError("INTENT_REQUIRED_LOCATORS_INVALID",
                           "required_locators 必須是非空字串陣列")
        known_locs = {str(a.get("locator") or a.get("source_locator"))
                      for a in anchors if _anchor_id(a) in verified_explicit}
        missing_locs = [x for x in req_locs if x not in known_locs]
        if missing_locs:
            raise AESError(f"CURRENT_OWNER_INTENT_MISSING:{missing_locs[0]}",
                           f"缺少 current Owner locator：{missing_locs[0]}")
    return {
        "schema_version": 1,
        "kind": "AES_INTENT_LEDGER_VALIDATION",
        "ok": True,
        "ledger_digest": digest.lower(),
        "anchor_count": len(anchor_map),
        "atom_count": len(atom_map),
        "active_atom_count": len(active_atoms),
        "projection_count": len(projection_map),
        "active_atom_ids": sorted(active_atoms),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def _projection_for(ledger: dict, projection_id: str, *, trusted_pins=None,
                    evidence_root=None) -> tuple[dict, dict]:
    val = validate_intent_ledger(ledger, trusted_pins=trusted_pins,
                                 evidence_root=evidence_root)
    for row in _projections(ledger):
        if _projection_id(row) == projection_id:
            return row, val
    raise AESError("INTENT_PROJECTION_UNKNOWN", f"projection 不存在：{projection_id}")


def validate_goal_card_intent(goal_card: dict, ledger: dict, *,
                              strict: bool = True, trusted_pins=None,
                              evidence_root=None) -> dict:
    """Bind a GoalCard objective to an exact PA projection (AC-AES-286..288)."""
    if not isinstance(goal_card, dict):
        raise AESError("GOAL_CARD_INVALID", "GoalCard 必須是物件")
    ledger_digest = goal_card.get("intent_ledger_digest")
    projection_id = goal_card.get("intent_projection_id")
    objective = goal_card.get("objective")
    if not (_nonempty_str(ledger_digest) and _nonempty_str(projection_id)
            and _nonempty_str(objective)):
        if strict:
            raise AESError("INTENT_BINDING_MISSING",
                           "GoalCard 缺少 intent_ledger_digest/intent_projection_id/objective")
        return {"ok": False, "status": "UNVERIFIED_LEGACY",
                "errors": ["INTENT_BINDING_MISSING"]}
    if not _hex64(ledger_digest):
        raise AESError("INTENT_LEDGER_DIGEST_INVALID", "GoalCard intent_ledger_digest 無效")
    validation = validate_intent_ledger(ledger, trusted_pins=trusted_pins,
                                        evidence_root=evidence_root)
    if validation["ledger_digest"] != ledger_digest.lower():
        raise AESError("INTENT_LEDGER_DIGEST_MISMATCH", "GoalCard 指向 stale/不同 ledger digest")
    projection, _ = _projection_for(ledger, projection_id,
                                    trusted_pins=trusted_pins,
                                    evidence_root=evidence_root)
    if projection.get("text") != objective:
        raise AESError("INTENT_GOAL_PROJECTION_TEXT_MISMATCH",
                       "GoalCard objective 與 projection.text 不精確相等")
    # Trace objective -> projection -> atoms -> anchors.
    anchor_ids = {_anchor_id(a) for a in _anchors(ledger)}
    atom_map = {_atom_id(a): a for a in _atoms(ledger)}
    source_ids = projection.get("source_atom_ids") or []
    for sid in source_ids:
        atom = atom_map.get(sid)
        if atom is None or atom.get("anchor_id") not in anchor_ids:
            raise AESError("INTENT_TRACE_BROKEN", f"projection {projection_id} atom/anchor 斷鏈")
    body = {
        "schema_version": 1,
        "kind": "AES_INTENT_GOAL_BINDING",
        "ok": True,
        "goal_id": goal_card.get("goal_id"),
        "objective": objective,
        "ledger_digest": ledger_digest.lower(),
        "projection_id": projection_id,
        "source_atom_ids": list(source_ids),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["binding_digest"] = canonical_digest(body)
    return body


def validate_plan_intent(plan: dict, goal_card: dict, ledger: dict, *,
                         strict: bool = True, trusted_pins=None,
                         evidence_root=None) -> dict:
    """Validate PlanRevision/TaskSpec intent bindings and staleness."""
    if not isinstance(plan, dict):
        raise AESError("PLAN_INVALID", "Plan 必須是物件")
    if plan.get("status") == "SUPERSEDED":
        raise AESError("INTENT_PLAN_SUPERSEDED", "SUPERSEDED plan 不得再取得 acceptance")
    required = ("intent_ledger_digest", "intent_projection_id")
    if any(not _nonempty_str(plan.get(k)) for k in required):
        if strict:
            raise AESError("INTENT_PLAN_BINDING_MISSING",
                           "PlanRevision 缺少 intent_ledger_digest/intent_projection_id")
        return {"ok": False, "status": "UNVERIFIED_LEGACY",
                "errors": ["INTENT_PLAN_BINDING_MISSING"]}
    goal_binding = validate_goal_card_intent(
        goal_card, ledger, strict=strict, trusted_pins=trusted_pins,
        evidence_root=evidence_root)
    if goal_binding.get("ok") is not True:
        return goal_binding
    if plan["intent_ledger_digest"].lower() != goal_binding["ledger_digest"]:
        raise AESError("INTENT_LEDGER_DIGEST_MISMATCH", "Plan ledger digest 與 GoalCard 不符")
    if plan["intent_projection_id"] != goal_binding["projection_id"]:
        raise AESError("INTENT_PLAN_PROJECTION_MISMATCH",
                       "Plan projection 與 GoalCard projection 不符")
    delta_digest = plan.get("intent_delta_digest")
    if strict and not _hex64(delta_digest):
        raise AESError("INTENT_DELTA_DIGEST_INVALID",
                       "intent_delta_digest 必須是 64 hex")
    if delta_digest is not None and not _hex64(delta_digest):
        raise AESError("INTENT_DELTA_DIGEST_INVALID", "intent_delta_digest 必須是 64 hex")
    tasks = plan.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise AESError("PLAN_INVALID", "Plan tasks 不可空")
    for task in tasks:
        if not isinstance(task, dict):
            raise AESError("PLAN_INVALID", "task 必須是物件")
        tid = task.get("task_id") or task.get("id") or "?"
        if _nonempty_str(task.get("intent_ledger_digest")):
            if task["intent_ledger_digest"].lower() != goal_binding["ledger_digest"]:
                raise AESError("INTENT_TASK_LEDGER_MISMATCH", f"{tid} ledger digest 不符")
        elif strict:
            raise AESError("INTENT_TASK_BINDING_MISSING", f"{tid} 缺 intent binding")
        if strict and not _nonempty_str(task.get("intent_projection_id")):
            raise AESError("INTENT_TASK_BINDING_MISSING", f"{tid} 缺 intent_projection_id")
        if _nonempty_str(task.get("intent_projection_id")) and \
                task["intent_projection_id"] != goal_binding["projection_id"]:
            raise AESError("INTENT_TASK_PROJECTION_MISMATCH",
                           f"{tid} projection id 不符")
        if strict and not _hex64(task.get("intent_delta_digest")):
            raise AESError("INTENT_TASK_DELTA_MISSING", f"{tid} 缺 intent_delta_digest")
        if _nonempty_str(task.get("intent_delta_digest")) and \
                delta_digest and task["intent_delta_digest"].lower() != delta_digest.lower():
            raise AESError("INTENT_TASK_DELTA_MISMATCH", f"{tid} delta digest 不符")
    body = {
        "schema_version": 1,
        "kind": "AES_INTENT_PLAN_BINDING",
        "ok": True,
        "plan_id": plan.get("plan_id"),
        "revision": plan.get("revision", plan.get("plan_version")),
        "ledger_digest": goal_binding["ledger_digest"],
        "projection_id": goal_binding["projection_id"],
        "delta_digest": delta_digest,
        "task_binding_count": len(tasks),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["binding_digest"] = canonical_digest(body)
    return body


def validate_research_request_intent(request: dict, ledger: dict, *,
                                     strict: bool = True, trusted_pins=None,
                                     evidence_root=None) -> dict:
    """Require a ResearchRequest to be projection-bound or explicit derived-from."""
    if not isinstance(request, dict):
        raise AESError("RESEARCH_REQUEST_INVALID", "ResearchRequest 必須是物件")
    question = request.get("question")
    if not _nonempty_str(question):
        raise AESError("RESEARCH_REQUEST_INVALID", "question 必須是非空字串")
    ledger_digest = request.get("intent_ledger_digest")
    projection_id = request.get("intent_projection_id")
    derived = request.get("derived_from")
    if not (_nonempty_str(ledger_digest) and _nonempty_str(projection_id)):
        if derived is None:
            if strict:
                raise AESError("INTENT_RESEARCH_REQUEST_UNBOUND",
                               "ResearchRequest 缺 ledger/projection binding")
            return {"ok": False, "status": "UNVERIFIED_LEGACY",
                    "errors": ["INTENT_RESEARCH_REQUEST_UNBOUND"]}
        if not isinstance(derived, dict):
            raise AESError("INTENT_RESEARCH_REQUEST_UNBOUND",
                           "derived_from 必須是物件")
        for key in ("projection_id", "loss_descriptor", "owner_authority_ref"):
            if key == "loss_descriptor":
                if not isinstance(derived.get(key), dict) or not _nonempty_str(
                        derived[key].get("rationale")):
                    raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                                   "derived_from 缺 loss_descriptor")
            elif not _nonempty_str(derived.get(key)):
                raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                               f"derived_from 缺 {key}")
        ledger_digest = request.get("intent_ledger_digest") or derived.get("ledger_digest")
        projection_id = derived.get("projection_id")
        if not _nonempty_str(ledger_digest):
            # derived_from may point at a projection whose ledger digest is
            # obtained only by validating ledger; require explicit digest.
            raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                           "derived_from 缺 ledger_digest")
    validation = validate_intent_ledger(ledger, trusted_pins=trusted_pins,
                                        evidence_root=evidence_root)
    if validation["ledger_digest"] != ledger_digest.lower():
        raise AESError("INTENT_LEDGER_DIGEST_MISMATCH",
                       "ResearchRequest ledger digest 不符")
    projection, _ = _projection_for(ledger, projection_id,
                                    trusted_pins=trusted_pins,
                                    evidence_root=evidence_root)
    if derived is None:
        if question != projection.get("text"):
            raise AESError("INTENT_RESEARCH_QUESTION_MISMATCH",
                           "ResearchRequest question 必須等於 projection.text")
    else:
        loss = derived.get("loss_descriptor")
        codes = loss.get("drift_codes") if isinstance(loss, dict) else None
        if not _nonempty_str(loss.get("semantic_review_ref")) \
                or not isinstance(codes, list) or not codes \
                or any(code not in KNOWN_DRIFT_CODES for code in codes):
            raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                           "derived_from loss_descriptor 缺 drift_codes/semantic_review_ref")
        owner_key = str(derived.get("owner_authority_ref") or "").split("#", 1)[0].split("/", 1)[0]
        verified_ids = {
            _anchor_id(a) for a in _anchors(ledger)
            if isinstance(a, dict) and a.get("verified_owner_explicit") is True
        }
        if owner_key not in verified_ids:
            raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                           "derived_from owner_authority_ref 未指向 verified Owner anchor")
        if question == projection.get("text"):
            raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                           "derived_from 不得以原文冒充 lossy 衍生")
    body = {
        "schema_version": 1,
        "kind": "AES_INTENT_RESEARCH_BINDING",
        "ok": True,
        "request_id": request.get("request_id"),
        "ledger_digest": ledger_digest.lower(),
        "projection_id": projection_id,
        "derived": derived is not None,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["binding_digest"] = canonical_digest(body)
    return body


def trace_intent_chain(goal_card: dict | None, plan: dict | None,
                       request: dict | None, ledger: dict, *,
                       trusted_pins=None, evidence_root=None) -> dict:
    """Recompute full Goal -> Plan -> ResearchRequest intent chain (AC-AES-288)."""
    out = {"schema_version": 1, "kind": "AES_INTENT_TRACE", "ok": True,
           "problems": [], "nodes": {}, "claim_ceiling": CLAIM_CEILING}
    if not isinstance(ledger, dict):
        return {**out, "ok": False, "problems": ["INTENT_LEDGER_MISSING"]}
    try:
        v = validate_intent_ledger(ledger, trusted_pins=trusted_pins,
                                   evidence_root=evidence_root)
    except AESError as exc:
        return {**out, "ok": False, "problems": [exc.code]}
    out["nodes"]["ledger"] = v["ledger_digest"]
    if goal_card is not None:
        try:
            g = validate_goal_card_intent(goal_card, ledger,
                                          trusted_pins=trusted_pins,
                                          evidence_root=evidence_root)
            out["nodes"]["goal"] = g
        except AESError as exc:
            out["problems"].append(exc.code)
    if plan is not None and goal_card is not None:
        try:
            p = validate_plan_intent(plan, goal_card, ledger,
                                     trusted_pins=trusted_pins,
                                     evidence_root=evidence_root)
            out["nodes"]["plan"] = p
        except AESError as exc:
            out["problems"].append(exc.code)
    if request is not None:
        try:
            r = validate_research_request_intent(request, ledger,
                                                 trusted_pins=trusted_pins,
                                                 evidence_root=evidence_root)
            out["nodes"]["request"] = r
        except AESError as exc:
            out["problems"].append(exc.code)
    out["ok"] = not out["problems"]
    out["trace_digest"] = canonical_digest(out)
    return out


def classify_artifact_intent(artifact: dict) -> dict:
    """Classify an artifact for legacy compatibility without upgrading it."""
    if not isinstance(artifact, dict):
        return {"status": "INVALID", "errors": ["ARTIFACT_NOT_OBJECT"]}
    digest = artifact.get("intent_ledger_digest")
    projection = artifact.get("intent_projection_id")
    if _hex64(digest) and _nonempty_str(projection):
        return {"status": "INTENT_BOUND", "errors": []}
    if digest or projection:
        return {"status": "FAIL_CLOSED", "errors": ["INTENT_BINDING_INCOMPLETE"]}
    return {"status": "UNVERIFIED_LEGACY", "errors": ["INTENT_BINDING_MISSING"]}


def load_intent_ledger(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        raise AESError("INTENT_LEDGER_MISSING", f"找不到 intent ledger：{p}")
    try:
        doc = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("INTENT_LEDGER_INVALID", f"intent ledger JSON 無效：{exc}") from exc
    if not isinstance(doc, dict):
        raise AESError("INTENT_LEDGER_INVALID", "intent ledger 必須是 JSON 物件")
    return doc
