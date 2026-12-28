"""PA-owned intent atoms, projections and loss ledger (REQ-AES-148)."""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from .v1_common import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
MODALITIES = ("MUST", "MUST_NOT", "SHOULD", "MAY")
DISPOSITIONS = ("PRESERVED", "NARROWED", "BROADENED", "TRANSFORMED", "DEFERRED", "OMITTED")
SPEAKERS = {"Owner", "owner", "使用者", "人類"}
KNOWN_DRIFT_CODES = {
    "MUST_WEAKENED", "MUST_NOT_WEAKENED", "MUST_DROPPED", "MUST_NOT_DROPPED",
    "OBLIGATION_ADDED", "OBLIGATION_STRENGTHENED", "OBLIGATION_DROPPED",
    "POLARITY_REVERSED", "PRIORITY_CHANGED", "SCOPE_NARROWED",
    "SCOPE_BROADENED", "NON_GOAL_DROPPED", "AUTHORITY_OMITTED",
    "ACCEPTANCE_WEAKENED", "PROCESS_DROPPED", "DEFINITION_CHANGED",
}


class IntentProjectionError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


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


def _aid(row):
    return row.get("anchor_id") or row.get("id")


def _atom_id(row):
    return row.get("atom_id") or row.get("id")


def _pid(row):
    return row.get("projection_id") or row.get("id")


def _anchor_text(row):
    return str(row.get("verbatim_text") or row.get("quote") or row.get("text") or "")


def _hex64(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value.lower()))


def _is_explicit_claim(anchor: dict) -> bool:
    return (anchor.get("role") in ("explicit", "OWNER_EXPLICIT")
            or anchor.get("authority") in ("OWNER_EXPLICIT", "OWNER")
            or anchor.get("source_kind") == "VERIFIED_OWNER_TURN"
            or anchor.get("verified_owner_explicit") is True)


def resolve_intent_trust_context(*, trusted_pins=None, evidence_root=None,
                                 ledger_path=None, root=None):
    """Resolve host/config pins + raw root; never treat the ledger as its own pin."""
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
        for rel in ("AMBP/r19/evidence/TRUSTED-PINS.json",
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


def _verify_explicit_anchor(anchor: dict, *, trusted_pins=None,
                            evidence_root=None) -> None:
    """Only a ledger entry produced by PA trusted-pin ingestion may be explicit."""
    aid = _aid(anchor)
    if anchor.get("verified_owner_explicit") is not True:
        raise IntentProjectionError(
            "INTENT_SOURCE_UNVERIFIED",
            f"{aid} 未經 trusted-pin verification（verified_owner_explicit != true）")
    from .intent_anchor_v1 import validate_anchor
    rec = validate_anchor(anchor, trusted_pins=trusted_pins,
                          evidence_root=evidence_root)
    if not rec.get("ok"):
        raise IntentProjectionError(str(rec.get("code") or "INTENT_SOURCE_UNVERIFIED"),
                                    str(rec.get("message") or f"{aid} anchor 驗證失敗"))
    if rec.get("classification") != "OWNER_EXPLICIT_VERIFIED":
        raise IntentProjectionError("INTENT_SOURCE_UNVERIFIED",
                                    f"{aid} 非 trusted-pin verified explicit anchor")


def validate_intent_ledger(ledger: dict, *, required_locators: list[str] | None = None,
                           trusted_pins=None, evidence_root=None) -> dict:
    if not isinstance(ledger, dict):
        raise IntentProjectionError("INTENT_LEDGER_INVALID", "ledger 必須是物件")
    if ledger.get("ok") is False or ledger.get("errors"):
        first = (ledger.get("errors") or ["INTENT_LEDGER_INVALID"])[0]
        raise IntentProjectionError(str(first).split(":", 1)[0], "ledger 自身驗證未通過")
    stored_digest = ledger.get("ledger_digest")
    if not _hex64(stored_digest):
        raise IntentProjectionError("INTENT_LEDGER_DIGEST_MISSING",
                                    "ledger 缺少 64-hex ledger_digest")
    actual_digest = canonical_digest(
        {k: v for k, v in ledger.items()
         if k not in ("ledger_digest", "receipt_digest", "created_at")})
    if stored_digest.lower() != actual_digest:
        raise IntentProjectionError("INTENT_LEDGER_DIGEST_MISMATCH",
                                    "ledger canonical digest 不符")
    if ledger.get("host_authenticity_verified") is True:
        raise IntentProjectionError("INTENT_LEDGER_OVERCLAIM",
                                    "ledger 不得宣稱 host_authenticity_verified")
    if ledger.get("claim_ceiling") not in (None, CLAIM_CEILING):
        raise IntentProjectionError("INTENT_LEDGER_OVERCLAIM",
                                    "ledger claim_ceiling 必須為 TEST_ENV_ONLY")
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
    for a in anchors:
        aid = _aid(a)
        if not _text(aid):
            raise IntentProjectionError("INTENT_ANCHOR_ID_MISSING", "anchor 缺 id")
        if aid in anchor_map:
            raise IntentProjectionError("INTENT_ANCHOR_DUPLICATE", f"anchor 重複 {aid}")
        if _is_explicit_claim(a):
            _verify_explicit_anchor(a, trusted_pins=pins_ctx,
                                    evidence_root=ev_ctx)
            verified_explicit.add(aid)
        anchor_map[aid] = a
    atoms = _atoms(ledger)
    atom_map: dict[str, dict] = {}
    for a in atoms:
        atom_id = _atom_id(a)
        if not _text(atom_id):
            raise IntentProjectionError("INTENT_ATOM_ID_MISSING", "atom 缺 id")
        if atom_id in atom_map:
            raise IntentProjectionError("INTENT_ATOM_DUPLICATE", f"atom 重複 {atom_id}")
        anchor = anchor_map.get(a.get("anchor_id"))
        if anchor is None:
            raise IntentProjectionError("INTENT_ANCHOR_UNKNOWN", f"{atom_id} 指向未知 anchor")
        quote = a.get("quote")
        if not _text(quote) or quote not in _anchor_text(anchor):
            raise IntentProjectionError("INTENT_QUOTE_NOT_VERBATIM", f"{atom_id} quote 非原文")
        if a.get("modality") not in MODALITIES:
            raise IntentProjectionError("INTENT_MODALITY_INVALID", f"{atom_id} modality 無效")
        status = a.get("status", "ACTIVE")
        if status == "SUPERSEDED":
            if a.get("superseded_by") not in {_atom_id(x) for x in atoms}:
                raise IntentProjectionError("INTENT_SUPERSEDES_UNKNOWN", f"{atom_id} superseded_by 未知")
        if status == "EXCLUDED" and not _text(
                a.get("owner_authority_ref") or a.get("authority_ref")):
            raise IntentProjectionError("INTENT_EXCLUSION_UNAUTHORIZED", f"{atom_id} 排除缺 authority")
        if a.get("authority") == "OWNER_EXPLICIT" and (
                a.get("anchor_id") not in verified_explicit
                or anchor.get("role") not in ("explicit", "OWNER_EXPLICIT")):
            raise IntentProjectionError("INTENT_AUTHORITY_LAUNDERED",
                                        f"{atom_id} 不可升格 OWNER_EXPLICIT")
        atom_map[atom_id] = a
    active = {k for k, v in atom_map.items() if v.get("status", "ACTIVE") == "ACTIVE"}
    projections = _projections(ledger)
    proj_map: dict[str, dict] = {}
    covered: set[str] = set()
    for p in projections:
        pid = _pid(p)
        if not _text(pid):
            raise IntentProjectionError("INTENT_PROJECTION_ID_MISSING", "projection 缺 id")
        if pid in proj_map:
            raise IntentProjectionError("INTENT_PROJECTION_DUPLICATE", f"projection 重複 {pid}")
        sids = p.get("source_atom_ids")
        if not isinstance(sids, list) or not sids or any(not isinstance(x, str) for x in sids):
            raise IntentProjectionError("INTENT_PROJECTION_ATOMS_MISSING", f"{pid} 缺 atoms")
        for sid in sids:
            if sid not in atom_map:
                raise IntentProjectionError("INTENT_PROJECTION_ATOM_UNKNOWN", f"{pid} 未知 atom {sid}")
        text = p.get("text")
        if not _text(text):
            raise IntentProjectionError("INTENT_PROJECTION_TEXT_MISSING", f"{pid} 缺 text")
        disp = p.get("disposition")
        if disp not in DISPOSITIONS:
            raise IntentProjectionError("INTENT_PROJECTION_DISPOSITION_INVALID",
                                        f"{pid} disposition 無效")
        expected = "".join(str(atom_map[sid].get("quote", "")) for sid in sids)
        if disp == "PRESERVED":
            if text == expected:
                pass
            elif expected in text and text.strip() != expected.strip():
                raise IntentProjectionError("INTENT_PRESERVED_CONTRADICTION",
                                            f"{pid} PRESERVED 外加矛盾文字")
            else:
                raise IntentProjectionError("INTENT_SILENT_PARAPHRASE",
                                            f"{pid} PRESERVED 非原文串接")
        else:
            loss = p.get("loss_descriptor")
            if not isinstance(loss, dict) or not _text(loss.get("change_kind")) \
                    or not _text(loss.get("rationale")) \
                    or not _text(loss.get("semantic_review_ref")):
                raise IntentProjectionError("INTENT_DRIFT_NOT_DECLARED",
                                            f"{pid} loss_descriptor 不完整")
            codes = loss.get("drift_codes")
            if not isinstance(codes, list) or not codes:
                raise IntentProjectionError("INTENT_DRIFT_NOT_DECLARED", f"{pid} drift_codes 空")
            for code in codes:
                if code not in KNOWN_DRIFT_CODES:
                    raise IntentProjectionError("INTENT_DRIFT_CODE_UNKNOWN",
                                                f"{pid} 未知 drift code {code}")
            # Any non-PRESERVED projection is a lossy decision and needs a
            # traceable Owner authority, not only selected MUST drift codes.
            owner_ref = p.get("owner_authority_ref")
            owner_key, sep, auth_phrase = str(owner_ref or "").partition("#")
            owner_key = owner_key.split("/", 1)[0]
            if (not _text(owner_ref) or not sep or not _text(auth_phrase)
                    or owner_key not in verified_explicit):
                raise IntentProjectionError("INTENT_LOSSY_PROJECTION_UNAUTHORIZED",
                                            f"{pid} 缺可追溯的 owner_authority_ref")
            anchor_text = _anchor_text(anchor_map.get(owner_key) or {})
            if auth_phrase.casefold() not in anchor_text.casefold():
                raise IntentProjectionError(
                    "INTENT_LOSSY_PROJECTION_UNAUTHORIZED",
                    f"{pid} owner_authority_ref 片段未見於 Owner 原文")
            if not _text(p.get("semantic_review_ref")):
                raise IntentProjectionError("INTENT_LOSSY_PROJECTION_UNAUTHORIZED",
                                            f"{pid} 缺 semantic_review_ref")
            review_ref = str(p.get("semantic_review_ref") or "")
            m = re.fullmatch(r"review:([A-Za-z0-9._-]+)", review_ref)
            if not m or review_root is None:
                raise IntentProjectionError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                                            f"{pid} semantic_review_ref 無法驗證")
            review_p = (Path(review_root) / (m.group(1) + ".json")).resolve()
            try:
                review_p.relative_to(Path(review_root).resolve())
            except ValueError as exc:
                raise IntentProjectionError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                                            f"{pid} review path 越界") from exc
            if not review_p.is_file():
                raise IntentProjectionError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                                            f"{pid} semantic review receipt 不存在")
            try:
                rv = json.loads(review_p.read_text(encoding="utf-8-sig"))
            except Exception as exc:  # noqa: BLE001
                raise IntentProjectionError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                                            f"{pid} review receipt JSON 無效") from exc
            if (not isinstance(rv, dict) or rv.get("ok") is not True
                    or rv.get("projection_id") != pid
                    or rv.get("ledger_digest") != actual_digest
                    or rv.get("verdict") not in ("ACCEPT", "APPROVED", "PASS")):
                raise IntentProjectionError("INTENT_SEMANTIC_REVIEW_UNVERIFIED",
                                            f"{pid} semantic review 與 ledger/projection 不符")
        covered.update(sids)
        proj_map[pid] = p
    missing = sorted(active - covered)
    if missing:
        raise IntentProjectionError(f"INTENT_OBLIGATION_UNMAPPED:{missing[0]}",
                                    f"active atom 未覆蓋：{missing[0]}")
    locs = required_locators if required_locators is not None else ledger.get("required_locators")
    if locs:
        known = {str(a.get("locator") or a.get("source_locator"))
                 for a in anchors if _aid(a) in verified_explicit}
        for loc in locs:
            if loc not in known:
                raise IntentProjectionError(f"CURRENT_OWNER_INTENT_MISSING:{loc}",
                                            f"缺 current Owner locator：{loc}")
    return {
        "schema_version": 1,
        "kind": "AES_INTENT_PROJECTION_VALIDATION",
        "ok": True,
        "ledger_digest": actual_digest,
        "anchor_count": len(anchor_map),
        "atom_count": len(atom_map),
        "active_atom_ids": sorted(active),
        "projection_count": len(proj_map),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def validate_atoms(atoms: list[dict], anchors: list[dict], *, trusted_pins=None,
                   evidence_root=None) -> list[str]:
    try:
        doc = {
            "owner_intent_anchors": anchors, "atoms": atoms,
            "projections": [],
        }
        doc["ledger_digest"] = canonical_digest(
            {k: v for k, v in doc.items()
             if k not in ("ledger_digest", "receipt_digest", "created_at")})
        validate_intent_ledger(doc, trusted_pins=trusted_pins,
                               evidence_root=evidence_root)
        return []
    except IntentProjectionError as exc:
        return [exc.code]


def validate_projections(ledger: dict, *, trusted_pins=None, evidence_root=None) -> dict:
    return validate_intent_ledger(ledger, trusted_pins=trusted_pins,
                                  evidence_root=evidence_root)


def validate_current_owner_intent(ledger: dict, required_locators: list[str], *,
                                  trusted_pins=None, evidence_root=None) -> dict:
    return validate_intent_ledger(ledger, required_locators=required_locators,
                                  trusted_pins=trusted_pins,
                                  evidence_root=evidence_root)


def validate_projection_map(ledger: dict, *, trusted_pins=None,
                            evidence_root=None) -> list[str]:
    try:
        validate_intent_ledger(ledger, trusted_pins=trusted_pins,
                               evidence_root=evidence_root)
        return []
    except IntentProjectionError as exc:
        return [exc.code]


def redigest_ledger(ledger: dict) -> dict:
    out = dict(ledger)
    out.pop("ledger_digest", None)
    out.pop("receipt_digest", None)
    out.pop("created_at", None)
    out["ledger_digest"] = canonical_digest(out)
    return out
