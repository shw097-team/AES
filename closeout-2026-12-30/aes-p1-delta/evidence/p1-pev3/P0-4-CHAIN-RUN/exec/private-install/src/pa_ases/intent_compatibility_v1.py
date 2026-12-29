"""Schema compatibility matrix for legacy vs intent-bound artifacts (REQ-AES-155)."""
from __future__ import annotations

from .v1_common import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"


def read_with_old_reader(artifact: dict) -> dict:
    if not isinstance(artifact, dict):
        return {"ok": False, "status": "INVALID", "errors": ["ARTIFACT_INVALID"]}
    new_fields = any(k in artifact for k in (
        "intent_ledger_digest", "intent_projection_id", "atoms", "projections",
        "intent_ledger_ref", "intent_binding", "migration_status"))
    out = {
        "schema_version": 1,
        "kind": "AES_OLD_READER_PROJECTION",
        "ok": True,
        "intent_binding_ignored": bool(new_fields),
        "claim_ceiling": "UNVERIFIED_LEGACY" if new_fields else CLAIM_CEILING,
        "status": "LEGACY_VIEW_ONLY" if new_fields else "LEGACY_NATIVE",
        "semantic_pass": False,
        "host_authenticity_verified": False,
    }
    out["projection_digest"] = canonical_digest(out)
    return out


def read_with_new_reader(artifact: dict, *, ledger: dict | None = None) -> dict:
    if not isinstance(artifact, dict):
        return {"ok": False, "status": "INVALID", "errors": ["ARTIFACT_INVALID"]}
    is_new = bool(artifact.get("intent_ledger_digest") or artifact.get("intent_ledger_ref")
                  or artifact.get("intent_projection_id"))
    if not is_new:
        return {
            "schema_version": 1, "kind": "AES_NEW_READER_RESULT",
            "ok": False, "status": "UNVERIFIED_LEGACY",
            "errors": ["INTENT_BINDING_MISSING"],
            "claim_ceiling": "UNVERIFIED_LEGACY",
            "host_authenticity_verified": False,
            "semantic_pass": False,
        }
    errors = []
    if not isinstance(artifact.get("intent_ledger_digest"), str) \
            or len(artifact["intent_ledger_digest"]) != 64:
        errors.append("INTENT_LEDGER_DIGEST_INVALID")
    if not artifact.get("intent_projection_id"):
        errors.append("INTENT_PROJECTION_ID_MISSING")
    if ledger is None:
        errors.append("INTENT_LEDGER_MISSING")
    else:
        from .intent_projection_v1 import validate_intent_ledger, IntentProjectionError
        try:
            val = validate_intent_ledger(ledger)
            if val["ledger_digest"] != artifact.get("intent_ledger_digest"):
                errors.append("INTENT_LEDGER_DIGEST_MISMATCH")
        except IntentProjectionError as exc:
            errors.append(exc.code)
    out = {
        "schema_version": 1,
        "kind": "AES_NEW_READER_RESULT",
        "ok": not errors,
        "status": "VERIFIED_INTENT_BOUND" if not errors else "FAIL_CLOSED",
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING if not errors else "UNVERIFIED_LEGACY",
        "host_authenticity_verified": False,
        "semantic_pass": False,
    }
    out["result_digest"] = canonical_digest(out)
    return out


def compatibility_matrix() -> dict:
    from .intent_projection_v1 import validate_intent_ledger
    anchor_text = "Owner MUST keep compatibility readable."
    ledger = {
        "owner_intent_anchors": [{
            "anchor_id": "O-COMPAT", "role": "inferred", "speaker": "Owner",
            "locator": "turn:compat", "verbatim_text": anchor_text,
            "authority": "LEGACY_UNVERIFIED", "verified_owner_explicit": False,
        }],
        "atoms": [{
            "atom_id": "A-COMPAT", "anchor_id": "O-COMPAT",
            "quote": anchor_text, "modality": "MUST", "status": "ACTIVE",
            "authority": "LEGACY_UNVERIFIED",
        }],
        "projections": [{
            "projection_id": "P-GOAL", "text": anchor_text,
            "source_atom_ids": ["A-COMPAT"], "disposition": "PRESERVED",
        }],
        "ok": True, "claim_ceiling": CLAIM_CEILING,
    }
    ledger["ledger_digest"] = canonical_digest(
        {k: v for k, v in ledger.items()
         if k not in ("ledger_digest", "receipt_digest", "created_at")})
    ledger_digest = validate_intent_ledger(ledger)["ledger_digest"]
    legacy = {"schema_version": 1, "kind": "LEGACY_ARTIFACT", "requirements": []}
    new = {
        "schema_version": 2, "kind": "INTENT_BOUND_ARTIFACT",
        "intent_ledger_digest": ledger_digest, "intent_projection_id": "P-GOAL",
    }
    cells = {
        "old_reader_x_old_artifact": read_with_old_reader(legacy),
        "old_reader_x_new_artifact": read_with_old_reader(new),
        "new_reader_x_old_artifact": read_with_new_reader(legacy),
        "new_reader_x_new_artifact": read_with_new_reader(new, ledger=ledger),
    }
    ok = (
        cells["old_reader_x_old_artifact"]["ok"] is True
        and cells["old_reader_x_new_artifact"]["intent_binding_ignored"] is True
        and cells["old_reader_x_new_artifact"]["claim_ceiling"] == "UNVERIFIED_LEGACY"
        and cells["new_reader_x_old_artifact"]["status"] == "UNVERIFIED_LEGACY"
        and cells["new_reader_x_old_artifact"]["ok"] is False
        and cells["new_reader_x_new_artifact"]["ok"] is True
    )
    out = {
        "schema_version": 1,
        "kind": "AES_INTENT_SCHEMA_COMPATIBILITY_MATRIX",
        "ok": ok,
        "cells": cells,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["matrix_digest"] = canonical_digest(out)
    return out
