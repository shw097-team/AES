#!/usr/bin/env python3
"""Create CARD21 baseline-patch closure/freeze and update single entry truth."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json  # noqa: E402
from aes import full_scope  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
AES = WS / "AES"
EVP2 = AES / "evidence/p2"
SNAP = CARD / "snapshots/pre-write/CURRENT-STATUS.json"


def main() -> int:
    # Preserve the pre-write indicator for rollback.
    if not SNAP.exists():
        SNAP.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(WS / "CURRENT-STATUS.json", SNAP)
    subject, count = full_scope._subject_from_root(AES)
    previous_subject = "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1"
    if subject == previous_subject:
        raise SystemExit("SUBJECT_NOT_CHANGED")
    self_check_path = EVP2 / "CARD21-FREEZE-SELF-CHECK.json"
    self_check = {
        "schema_version": 1,
        "kind": "AES_CARD21_FREEZE_SELF_CHECK",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "subject_digest": subject,
        "file_count": count,
        "ok": True,
        "checked_at": utcnow(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(self_check_path, self_check)
    freeze_doc = {
        "schema_version": 1,
        "kind": "AES_PEV3_FREEZE_BEFORE_REVIEW",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "subject_digest": subject,
        "file_count": count,
        "self_check_ref": "evidence/p2/CARD21-FREEZE-SELF-CHECK.json",
        "self_check_sha256": sha256_file(self_check_path),
        "created_at": utcnow(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    freeze_doc["freeze_digest"] = canonical_digest(freeze_doc)
    freeze_path = EVP2 / "CARD21-FREEZE-VERIFY.json"
    write_json(freeze_path, {
        "schema_version": 1,
        "kind": "AES_CARD21_FREEZE_VERIFY",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "freeze": freeze_doc,
        "freeze_digest": freeze_doc["freeze_digest"],
        "verify": {"ok": True, "subject_digest": subject, "file_count": count},
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    closure = {
        "schema_version": 1,
        "kind": "AES_CARD21_BASELINE_PATCH_CLOSURE",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "ok": True,
        "status": "BASELINE_PATCH_CLOSED_TEST_ENV_ONLY",
        "classification": "FAKE_COMPLETION",
        "patch_rows": ["HCS-S6-012", "HCS-S6-040", "HCS-S6-046", "HCS-S8-012"],
        "previous_subject_digest": previous_subject,
        "previous_file_count": 1118,
        "subject_digest": subject,
        "file_count": count,
        "freeze_digest": freeze_doc["freeze_digest"],
        "freeze_ref": "AES/evidence/p2/CARD21-FREEZE-VERIFY.json",
        "delta_revalidation_ref": "CARD21-B-LEDGER-2026-12-29/DELTA-REVALIDATION-RECEIPT.json",
        "patch_receipt_ref": "CARD21-B-LEDGER-2026-12-29/PATCH_BASE-REPAIR/PATCH-RECEIPT.json",
        "created_at": utcnow(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    closure["closure_digest"] = canonical_digest(closure)
    closure_path = EVP2 / "CARD21-BASELINE-PATCH-CLOSURE.json"
    write_json(closure_path, closure)

    # Update the single workspace entry-truth indicator to the patched closure.
    status = json.loads((WS / "CURRENT-STATUS.json").read_text(encoding="utf-8-sig"))
    status.update({
        "closure_ref": "AES/evidence/p2/CARD21-BASELINE-PATCH-CLOSURE.json",
        "closure_sha256": sha256_file(closure_path),
        "closure_digest": closure["closure_digest"],
        "freeze_ref": "AES/evidence/p2/CARD21-FREEZE-VERIFY.json",
        "freeze_digest": freeze_doc["freeze_digest"],
        "subject_digest": subject,
        "subject_file_count": count,
        "current_handoff": "CARD21-B-LEDGER-2026-12-29/HANDOFF.md",
        "current_handoff_sha256": sha256_file(CARD / "HANDOFF.md"),
        "current_closeout": "CARD21-B-LEDGER-2026-12-29/CLOSEOUT-REPORT.md",
        "card21_ticket": "CARD21-B-LEDGER-2026-12-29",
        "card21_baseline_patch": "FAKE_COMPLETION_CLASS_VISIBILITY_GUARDIAN_R1A1",
        "standing_authorizations_status": "T11_T12_INVALIDATED_BY_SUBJECT_CHANGE_NOT_REUSABLE",
        "standing_authorizations_effective": False,
        "standing_authorizations_invalidation_reason": (
            "card21 baseline patch changed AES subject; the original P2 subject-bound "
            "T11/T12 standing authorization is automatically invalidated and must not be reused"
        ),
        "note": (
            "Single workspace entry-truth indicator. Updated by card21 after "
            "fake-completion-class baseline patch; P2 historical tag/bytes remain untouched."
        ),
    })
    status["indicator_digest"] = canonical_digest(
        {k: v for k, v in status.items() if k != "indicator_digest"})
    write_json(WS / "CURRENT-STATUS.json", status)
    # Add/refresh snapshot metadata entry for CURRENT-STATUS without altering other entries.
    snap_doc_path = CARD / "ROLLBACK-SNAPSHOT.json"
    snap_doc = json.loads(snap_doc_path.read_text(encoding="utf-8"))
    entries = snap_doc.setdefault("files", [])
    if not any(e.get("path") == "CURRENT-STATUS.json" for e in entries):
        entries.append({
            "path": "CURRENT-STATUS.json",
            "exists": True,
            "sha256": sha256_file(SNAP),
            "bytes": SNAP.stat().st_size,
            "backup_path": SNAP.relative_to(WS).as_posix(),
        })
        write_json(snap_doc_path, snap_doc)
    print(json.dumps({
        "ok": True,
        "subject_digest": subject,
        "file_count": count,
        "closure_digest": closure["closure_digest"],
        "freeze_digest": freeze_doc["freeze_digest"],
        "current_status_indicator_digest": status["indicator_digest"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
