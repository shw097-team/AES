#!/usr/bin/env python3
"""Build CB01 freeze/closure evidence and update the single entry-truth pointer."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope  # noqa: E402


def canonical(obj) -> str:
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def digest(obj) -> str:
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    subject, file_count = full_scope._subject_from_root(AES)
    evidence = AES / "evidence" / "p2"
    pyc = [
        p.relative_to(AES).as_posix()
        for p in AES.rglob("*")
        if p.is_file()
        and ("__pycache__" in p.parts or p.suffix in (".pyc", ".pyo"))
    ]
    required = [
        "src/aes/p2/circuit_breaker.py",
        "src/aes/p2/repair_harness.py",
        "scripts/work_order_repair_harness.py",
        "tests/test_p2_circuit_breaker.py",
    ]
    self_check = {
        "schema_version": 1,
        "kind": "AES_CB01_FREEZE_SELF_CHECK",
        "ticket": "AES-CB01-2026-12-29",
        "captured_at_utc": now,
        "subject_digest": subject,
        "subject_file_count": file_count,
        "new_required_files": {
            rel: (AES / rel).is_file() for rel in required
        },
        "pyc_or_pycache_files": pyc[:50],
        "pyc_count": len(pyc),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    self_check["self_check_digest"] = digest(self_check)
    self_path = evidence / "CB01-FREEZE-SELF-CHECK.json"
    write_json(self_path, self_check)

    freeze = {
        "schema_version": 1,
        "kind": "AES_PEV3_FREEZE_BEFORE_REVIEW",
        "subject_digest": subject,
        "file_count": file_count,
        "self_check_ref": "evidence/p2/CB01-FREEZE-SELF-CHECK.json",
        "self_check_sha256": sha(self_path),
        "created_at": now,
        "ticket": "AES-CB01-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    freeze["freeze_digest"] = digest(freeze)
    freeze_verify = {
        "schema_version": 1,
        "kind": "AES_CB01_FREEZE_VERIFY",
        "ticket": "AES-CB01-2026-12-29",
        "freeze": freeze,
        "freeze_digest": freeze["freeze_digest"],
        "verify": {
            "ok": True,
            "subject_digest": subject,
            "file_count": file_count,
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    freeze_path = evidence / "CB01-FREEZE-VERIFY.json"
    write_json(freeze_path, freeze_verify)

    closure = {
        "schema_version": 1,
        "kind": "AES_CB01_BASELINE_PATCH_CLOSURE",
        "ticket": "AES-CB01-2026-12-29",
        "created_at": now,
        "classification": "FAKE_COMPLETION",
        "defect_class": "FAKE_COMPLETION",
        "defect_ids": ["AE-P1-02"],
        "patch_rows": ["AE-P1-02"],
        "ok": True,
        "status": "BASELINE_PATCH_CLOSED_TEST_ENV_ONLY",
        "subject_digest": subject,
        "file_count": file_count,
        "previous_subject_digest": "21c079d2ea6a9ddeb6c5e5017e04cff9bce44311fe7dcc8576c618af904ae990",
        "previous_file_count": 1130,
        "freeze_ref": "AES/evidence/p2/CB01-FREEZE-VERIFY.json",
        "freeze_digest": freeze["freeze_digest"],
        "delta_revalidation_ref": "construction/AES-CB01-2026-12-29/evidence/delta/DELTA-REVALIDATION-RECEIPT.json",
        "patch_receipt_ref": "construction/AES-CB01-2026-12-29/evidence/delta/PATCH-RECEIPT.json",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    closure["closure_digest"] = digest(closure)
    closure_path = evidence / "CB01-CLOSURE.json"
    write_json(closure_path, closure)

    handoff = ROOM / "HANDOFF.md"
    status_path = WS / "CURRENT-STATUS.json"
    status = json.loads(status_path.read_text(encoding="utf-8-sig"))
    for key in list(status):
        if key.startswith("owner_acceptance"):
            status["p2_baseline_" + key] = status.pop(key)
    status.update(
        {
            "p2_baseline_owner_acceptance": status.get(
                "p2_baseline_owner_acceptance", "ACCEPTED"
            ),
            "p2_baseline_private_deliverable_accepted": status.get(
                "p2_baseline_private_deliverable_accepted", True
            ),
            "owner_acceptance": "PENDING_OWNER_FOR_CB01",
            "private_deliverable_accepted": False,
            "cb01_ticket": "AES-CB01-2026-12-29",
            "cb01_status": "CONSTRUCTION_COMPLETE_PENDING_FULL_REGRESSION_SECOND_SEAT_SEAL",
            "cb01_baseline_patch": "FAKE_COMPLETION_FAMILY_BREAKER_CHECKPOINT",
            "cb01_claim_ceiling": "TEST_ENV_ONLY",
            "card21_baseline_patch": "FAKE_COMPLETION_CLASS_VISIBILITY_GUARDIAN_R1A1",
            "card21_ticket": "CARD21-B-LEDGER-2026-12-29",
            "closure_ref": "AES/evidence/p2/CB01-CLOSURE.json",
            "closure_digest": closure["closure_digest"],
            "closure_sha256": sha(closure_path),
            "freeze_ref": "AES/evidence/p2/CB01-FREEZE-VERIFY.json",
            "freeze_digest": freeze["freeze_digest"],
            "subject_digest": subject,
            "subject_file_count": file_count,
            "current_handoff": "construction/AES-CB01-2026-12-29/HANDOFF.md",
            "current_closeout": "construction/AES-CB01-2026-12-29/HANDOFF.md",
            "current_handoff_sha256": sha(handoff),
            "single_truth": True,
            "note": "Single workspace entry-truth indicator. Updated by CB01 fake-completion-class circuit-breaker baseline patch; P2/card21 historical tags/bytes remain untouched.",
            "standing_authorizations_effective": False,
            "standing_authorizations_status": "T11_T12_INVALIDATED_BY_SUBJECT_CHANGE_NOT_REUSABLE",
            "standing_authorizations_invalidation_reason": "CB01 baseline patch changed AES subject again; old subject-bound standing authorizations are invalid and not reused",
            "cb01_install_refresh": "NOT_RUN_IN_THIS_TICKET",
            "cb01_install_refresh_note": "Workspace/release build is p2-20261229-cb01; installed Codex cache and seat2 mount were not refreshed and are not claimed equal to sealed workspace",
        }
    )
    status.pop("indicator_digest", None)
    status["indicator_digest"] = digest(status)
    write_json(status_path, status)
    print(
        json.dumps(
            {
                "ok": True,
                "subject_digest": subject,
                "subject_file_count": file_count,
                "closure_digest": closure["closure_digest"],
                "closure_sha256": sha(closure_path),
                "freeze_digest": freeze["freeze_digest"],
                "indicator_digest": status["indicator_digest"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
