"""Self-contained HandoffIntentCapsule validation (REQ-AES-151).

The handoff capsule is an AES control-plane receipt, not a new intent ledger.
It carries only references, exact verbatim quotes, active MUST/MUST_NOT atoms
and freeze/decision-pending markers derived from the PA ledger.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .intent_binding_v1 import (
    CLAIM_CEILING, _anchor_id, _anchors, _atom_id, _atoms, _hex64,
    _nonempty_str, _projection_id, _projections, _anchor_text, validate_intent_ledger,
)
from .orchestration import AESError, canonical_digest


def _body(capsule: dict) -> dict:
    return {k: v for k, v in capsule.items()
            if k not in ("capsule_digest", "receipt_digest", "created_at")}


def create_handoff_capsule(ledger: dict, *, projection_id: str | None = None,
                           objective: str | None = None,
                           freeze_markers: list[str] | None = None,
                           decision_pending: list[str] | None = None,
                           trusted_pins=None, evidence_root=None) -> dict:
    """Build a deterministic self-contained capsule from a validated ledger."""
    validation = validate_intent_ledger(ledger, trusted_pins=trusted_pins,
                                        evidence_root=evidence_root)
    projections = _projections(ledger)
    if projection_id is None:
        if not projections:
            raise AESError("HANDOFF_INTENT_CAPSULE_INVALID",
                           "ledger 無 projection 可建立 handoff capsule")
        chosen = projections[0]
    else:
        chosen = next((p for p in projections
                       if _projection_id(p) == projection_id), None)
        if chosen is None:
            raise AESError("HANDOFF_INTENT_CAPSULE_INVALID",
                           f"unknown projection：{projection_id}")
    pid = _projection_id(chosen)
    proj_text = chosen.get("text") or ""
    if objective is not None and objective != proj_text:
        raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH",
                       "capsule objective 與 projection 原文不符")
    anchors = _anchors(ledger)
    atom_map = {_atom_id(a): a for a in _atoms(ledger)}
    used_atoms = []
    for sid in chosen.get("source_atom_ids") or []:
        a = atom_map.get(sid)
        if a is None:
            raise AESError("HANDOFF_INTENT_CAPSULE_INVALID",
                           f"projection 指向未知 atom {sid}")
        used_atoms.append(a)
    used_anchor_ids = {a.get("anchor_id") for a in used_atoms}
    # Include all active mandatory atoms, not just the goal projection, so a
    # new session cannot silently lose a MUST/MUST_NOT obligation.
    active_atoms = [a for a in _atoms(ledger)
                    if a.get("status", "ACTIVE") == "ACTIVE"]
    for a in active_atoms:
        if _atom_id(a) not in {_atom_id(x) for x in used_atoms}:
            used_atoms.append(a)
        if a.get("anchor_id"):
            used_anchor_ids.add(a.get("anchor_id"))
    anchor_rows = [a for a in anchors if _anchor_id(a) in used_anchor_ids]
    capsule_atoms = []
    for a in used_atoms:
        capsule_atoms.append({
            "atom_id": _atom_id(a),
            "anchor_id": a.get("anchor_id"),
            "quote": a.get("quote"),
            "modality": a.get("modality"),
            "priority": a.get("priority"),
            "authority": a.get("authority"),
            "status": a.get("status", "ACTIVE"),
        })
    capsule_anchors = []
    for a in anchor_rows:
        text = _anchor_text(a)
        capsule_anchors.append({
            "anchor_id": _anchor_id(a),
            "role": a.get("role"),
            "speaker": a.get("speaker"),
            "authority": a.get("authority"),
            "source_kind": a.get("source_kind"),
            "verified_owner_explicit": a.get("verified_owner_explicit") is True,
            "session_id": a.get("session_id") or a.get("session"),
            "turn_index": a.get("turn_index"),
            "timestamp_utc": a.get("timestamp_utc") or a.get("timestamp"),
            "evidence": a.get("evidence") if isinstance(a.get("evidence"), dict) else a.get("external_evidence"),
            "verbatim_text": text,
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "locator": a.get("locator") or a.get("source_locator"),
        })
    freeze_default = ledger.get("freeze_markers") if isinstance(ledger.get("freeze_markers"), list) else []
    pending_default = (ledger.get("pending_owner_decisions")
                       if isinstance(ledger.get("pending_owner_decisions"), list) else [])
    capsule = {
        "schema_version": 1,
        "kind": "AES_HANDOFF_INTENT_CAPSULE",
        "ledger_digest": validation["ledger_digest"],
        "projection_id": pid,
        "objective": proj_text,
        "verbatim_anchors": capsule_anchors,
        "active_atoms": capsule_atoms,
        "must_atoms": [a["atom_id"] for a in capsule_atoms
                       if a.get("status") == "ACTIVE" and a.get("modality") == "MUST"],
        "must_not_atoms": [a["atom_id"] for a in capsule_atoms
                           if a.get("status") == "ACTIVE" and a.get("modality") == "MUST_NOT"],
        "freeze_markers": list(freeze_markers if freeze_markers is not None else freeze_default),
        "decision_pending": list(decision_pending if decision_pending is not None else pending_default),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    capsule["capsule_digest"] = canonical_digest(capsule)
    return capsule


def verify_handoff_capsule(capsule: dict, *, ledger: dict | None = None,
                           expected_ledger_digest: str | None = None,
                           trusted_pins=None, evidence_root=None) -> dict:
    if not isinstance(capsule, dict) or capsule.get("kind") != "AES_HANDOFF_INTENT_CAPSULE":
        raise AESError("HANDOFF_INTENT_CAPSULE_MISSING",
                       "handoff 缺少自足 HandoffIntentCapsule")
    if capsule.get("schema_version") != 1:
        raise AESError("HANDOFF_INTENT_CAPSULE_INVALID", "capsule schema_version 無效")
    if not _hex64(capsule.get("capsule_digest")):
        raise AESError("HANDOFF_INTENT_CAPSULE_INVALID", "capsule 缺 digest")
    if canonical_digest(_body(capsule)) != capsule["capsule_digest"]:
        raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH", "capsule digest 不符")
    ld = capsule.get("ledger_digest")
    if not _hex64(ld):
        raise AESError("HANDOFF_INTENT_CAPSULE_INVALID", "capsule ledger_digest 無效")
    if expected_ledger_digest is not None and ld != expected_ledger_digest.lower():
        raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH",
                       "capsule ledger_digest stale")
    if ledger is None:
        raise AESError("HANDOFF_INTENT_CAPSULE_UNVERIFIED",
                       "capsule 需要 PA-verified ledger 才能驗證 provenance")
    if capsule.get("claim_ceiling") != CLAIM_CEILING or \
            capsule.get("host_authenticity_verified") is not False:
        raise AESError("HANDOFF_INTENT_CAPSULE_OVERCLAIM", "capsule ceiling 不誠實")
    if not _nonempty_str(capsule.get("projection_id")) or \
            not _nonempty_str(capsule.get("objective")):
        raise AESError("HANDOFF_INTENT_CAPSULE_INVALID",
                       "capsule 缺 projection_id/objective")
    if not isinstance(capsule.get("verbatim_anchors"), list) or \
            not capsule["verbatim_anchors"]:
        raise AESError("HANDOFF_INTENT_CAPSULE_INVALID",
                       "capsule 缺 verbatim_anchors")
    if not isinstance(capsule.get("active_atoms"), list):
        raise AESError("HANDOFF_INTENT_CAPSULE_INVALID", "capsule active_atoms 無效")
    if not isinstance(capsule.get("freeze_markers"), list) or \
            not isinstance(capsule.get("decision_pending"), list):
        raise AESError("HANDOFF_INTENT_CAPSULE_INVALID",
                       "capsule freeze_markers/decision_pending 必須是陣列")
    for anchor in capsule["verbatim_anchors"]:
        if not isinstance(anchor, dict) or not _nonempty_str(anchor.get("anchor_id")) \
                or not isinstance(anchor.get("verbatim_text"), str):
            raise AESError("HANDOFF_INTENT_CAPSULE_INVALID", "capsule anchor 無效")
        actual = hashlib.sha256(anchor["verbatim_text"].encode("utf-8")).hexdigest()
        if actual != anchor.get("sha256"):
            raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH", "capsule anchor sha 不符")
        if (anchor.get("verified_owner_explicit") is not True
                or anchor.get("source_kind") != "VERIFIED_OWNER_TURN"
                or anchor.get("authority") != "OWNER_EXPLICIT"
                or not isinstance(anchor.get("evidence"), dict)):
            raise AESError("HANDOFF_INTENT_CAPSULE_UNVERIFIED",
                           "capsule anchor 缺少 verified Owner provenance")
    anchor_map = {a["anchor_id"]: a for a in capsule["verbatim_anchors"]}
    atom_ids = set()
    for atom in capsule["active_atoms"]:
        if not isinstance(atom, dict) or not _nonempty_str(atom.get("atom_id")):
            raise AESError("HANDOFF_INTENT_CAPSULE_INVALID", "capsule atom 無效")
        if atom["atom_id"] in atom_ids:
            raise AESError("HANDOFF_INTENT_CAPSULE_INVALID", "capsule atom 重複")
        atom_ids.add(atom["atom_id"])
        anchor = anchor_map.get(atom.get("anchor_id"))
        if anchor is None or not isinstance(atom.get("quote"), str) \
                or atom["quote"] not in anchor["verbatim_text"]:
            raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH",
                           "capsule atom quote/anchor 不符")
    active_must = {a["atom_id"] for a in capsule["active_atoms"]
                   if a.get("status") == "ACTIVE" and a.get("modality") == "MUST"}
    active_must_not = {a["atom_id"] for a in capsule["active_atoms"]
                       if a.get("status") == "ACTIVE" and a.get("modality") == "MUST_NOT"}
    if set(capsule.get("must_atoms") or []) != active_must:
        raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH", "must_atoms 清單不符")
    if set(capsule.get("must_not_atoms") or []) != active_must_not:
        raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH", "must_not_atoms 清單不符")
    if ledger is not None:
        ledger_val = validate_intent_ledger(ledger, trusted_pins=trusted_pins,
                                            evidence_root=evidence_root)
        if ledger_val["ledger_digest"] != ld:
            raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH",
                           "capsule 與 ledger digest 不符")
        p = next((x for x in _projections(ledger)
                  if _projection_id(x) == capsule["projection_id"]), None)
        if p is None or p.get("text") != capsule["objective"]:
            raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH",
                           "capsule projection/objective 與 ledger 不符")
        ledger_active = {_atom_id(a) for a in _atoms(ledger)
                        if a.get("status", "ACTIVE") == "ACTIVE"}
        if not ledger_active.issubset(atom_ids):
            missing = sorted(ledger_active - atom_ids)
            raise AESError("HANDOFF_INTENT_CAPSULE_MISMATCH",
                           f"capsule 缺 active atom {missing[0]}")
    receipt = {
        "schema_version": 1,
        "kind": "AES_HANDOFF_INTENT_CAPSULE_RECEIPT",
        "ok": True,
        "capsule_digest": capsule["capsule_digest"],
        "ledger_digest": ld,
        "projection_id": capsule["projection_id"],
        "active_atom_count": len(atom_ids),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


def attach_capsule_to_handoff(handoff: dict, capsule: dict) -> dict:
    """Return a new handoff object carrying a self-contained capsule."""
    if not isinstance(handoff, dict):
        raise AESError("HANDOFF_INVALID", "handoff 必須是物件")
    out = dict(handoff)
    out["handoff_intent_capsule"] = capsule
    out["intent_ledger_digest"] = capsule.get("ledger_digest")
    out["intent_projection_id"] = capsule.get("projection_id")
    out["intent_fidelity"] = "BOUND"
    return out


def validate_handoff_intent(handoff: dict, *, ledger: dict | None = None,
                            strict: bool = True, trusted_pins=None,
                            evidence_root=None) -> dict:
    """Fail-closed handoff intent check; link-only handoffs are rejected."""
    if not isinstance(handoff, dict):
        raise AESError("HANDOFF_INVALID", "handoff 必須是物件")
    capsule = handoff.get("handoff_intent_capsule")
    if capsule is None:
        if strict:
            raise AESError("HANDOFF_INTENT_CAPSULE_MISSING",
                           "link-only handoff 缺 HandoffIntentCapsule")
        return {"ok": False, "status": "UNVERIFIED_LEGACY",
                "errors": ["HANDOFF_INTENT_CAPSULE_MISSING"]}
    return verify_handoff_capsule(
        capsule, ledger=ledger,
        expected_ledger_digest=handoff.get("intent_ledger_digest"),
        trusted_pins=trusted_pins, evidence_root=evidence_root,
    )


def load_capsule(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        raise AESError("HANDOFF_INTENT_CAPSULE_MISSING", f"找不到 capsule：{p}")
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("HANDOFF_INTENT_CAPSULE_INVALID",
                       f"capsule JSON 無效：{exc}") from exc
