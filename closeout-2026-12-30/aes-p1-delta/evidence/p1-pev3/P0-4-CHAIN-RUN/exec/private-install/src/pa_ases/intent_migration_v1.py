"""Additive legacy-to-candidate intent migration with Owner gate (REQ-AES-155)."""
from __future__ import annotations

import copy
import json
import argparse
from pathlib import Path
from .v1_common import canonical_digest
from .intent_compatibility_v1 import compatibility_matrix, read_with_old_reader

CLAIM_CEILING = "TEST_ENV_ONLY"


def migrate_artifact(legacy: dict, *, trusted_evidence: list[str] | None = None,
                     owner_authority_ref: str | None = None,
                     evidence_root: str | None = None) -> dict:
    if not isinstance(legacy, dict):
        return {"ok": False, "status": "INVALID", "errors": ["ARTIFACT_INVALID"]}
    out = copy.deepcopy(legacy)
    out["schema_version"] = max(int(out.get("schema_version") or 1), 2)
    out["migration_status"] = (
        "CANDIDATE_MIGRATED_NEEDS_OWNER"
        if not owner_authority_ref
        else "CANDIDATE_MIGRATED_OWNER_BOUND"
    )
    out["claim_ceiling"] = "UNVERIFIED_LEGACY"
    out["intent_binding"] = {
        "owner_authority_ref": owner_authority_ref,
        "trusted_evidence_count": len(trusted_evidence or []),
        "evidence_root_provided": bool(evidence_root),
        "legacy_preserved": True,
        "automatic_upgrade_forbidden": True,
    }
    # Never fabricate owner_explicit evidence for turns without verified raw
    # provenance.  A locator alone is not provenance.
    for turn in out.get("turns") or []:
        if isinstance(turn, dict):
            turn["role"] = "inferred"
            turn["authority"] = "UNVERIFIED_LEGACY"
            if turn.get("verified_owner_explicit") is not True:
                turn["speaker"] = "UNVERIFIED_LEGACY"
            turn["verified_owner_explicit"] = False
    out["receipt"] = {
        "schema_version": 1,
        "kind": "AES_INTENT_MIGRATION_RECEIPT",
        "ok": True,
        "status": out["migration_status"],
        "source_digest": canonical_digest(legacy),
        "migrated_digest": canonical_digest({k: v for k, v in out.items()
                                             if k not in ("receipt", "migration_receipt_digest")}),
        "compatibility": compatibility_matrix(),
        "rollback": {
            "action": "restore original legacy artifact bytes",
            "baseline_red_expected": True,
            "fixed_green_expected": True,
        },
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt"]["receipt_digest"] = canonical_digest(out["receipt"])
    out["migration_receipt_digest"] = out["receipt"]["receipt_digest"]
    return out


def migration_rollback_verify(original: dict, migrated: dict) -> dict:
    """Rollback proof: original bytes preserved; migrated needs Owner."""
    errors = []
    if canonical_digest(original) not in (
            (migrated.get("receipt") or {}).get("source_digest"),
            (migrated.get("receipt") or {}).get("source_digest")):
        errors.append("ROLLBACK_SOURCE_DIGEST_MISMATCH")
    status = (migrated.get("receipt") or {}).get("status")
    if status not in ("CANDIDATE_MIGRATED_NEEDS_OWNER", "CANDIDATE_MIGRATED_OWNER_BOUND"):
        errors.append("MIGRATION_STATUS_INVALID")
    old = read_with_old_reader(migrated)
    if old.get("intent_binding_ignored") is not True:
        errors.append("OLD_READER_IGNORED_FLAG_MISSING")
    return {
        "schema_version": 1,
        "kind": "AES_INTENT_MIGRATION_ROLLBACK_RECEIPT",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "original_digest": canonical_digest(original),
        "migrated_status": status,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def main(argv: list[str] | None = None) -> int:
    """Additive migration CLI; never upgrades unverified legacy turns."""
    ap = argparse.ArgumentParser(description="Migrate a legacy intent artifact as a candidate only")
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--owner-authority-ref", default=None)
    args = ap.parse_args(argv)
    src = Path(args.input)
    if not src.is_file():
        print(json.dumps({"ok": False, "status": "INVALID", "errors": ["INPUT_MISSING"]}))
        return 2
    try:
        legacy = json.loads(src.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "status": "INVALID", "errors": ["INPUT_JSON_INVALID"]}))
        return 2
    migrated = migrate_artifact(legacy, owner_authority_ref=args.owner_authority_ref)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(migrated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": migrated.get("receipt", {}).get("ok") is True,
                      "status": migrated.get("migration_status"),
                      "receipt_digest": migrated.get("migration_receipt_digest")},
                     ensure_ascii=False))
    return 0 if migrated.get("receipt", {}).get("ok") is True else 2


if __name__ == "__main__":
    raise SystemExit(main())
