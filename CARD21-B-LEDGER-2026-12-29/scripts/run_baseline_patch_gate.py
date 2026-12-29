#!/usr/bin/env python3
"""Produce the actual baseline-patch gate plan and ALLOW/DENY receipt for card21."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json  # noqa: E402
from aes import full_scope  # noqa: E402
from aes.r23 import baseline_patch_gate as bpg  # noqa: E402

WS = Path(__file__).resolve().parents[2]
AES = WS / "AES"
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
VER = CARD / "verification"


def main() -> int:
    subject, count = full_scope._subject_from_root(AES)
    delta_path = CARD / "DELTA-REVALIDATION-RECEIPT.json"
    delta = json.loads(delta_path.read_text(encoding="utf-8-sig"))
    manifest = json.loads((CARD / "ROLLBACK-MANIFEST-FULL.json").read_text(encoding="utf-8"))
    changed_paths = sorted({
        a["path"] for a in manifest.get("actions", [])
        if a.get("scope") == "AES"
    })
    auth_path = CARD / "OWNER-AUTHORIZATION-CARD21.json"
    plan = {
        "schema_version": 1,
        "kind": "CARD21_BASELINE_PATCH_GATE_PLAN",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "defect_class": "FAKE_COMPLETION",
        "defect_ids": ["HCS-S6-012", "HCS-S6-040", "HCS-S6-046", "HCS-S8-012"],
        "baseline_tag": bpg.FROZEN_BASELINE_TAG,
        "baseline_commit": bpg.FROZEN_BASELINE_COMMIT,
        "baseline_subject_digest": bpg.FROZEN_BASELINE_SUBJECT,
        "target_subject_digest": subject,
        "target_subject_file_count": count,
        "owner_authorization_ref": "CARD21-B-LEDGER-2026-12-29/OWNER-AUTHORIZATION-CARD21.json",
        "owner_authorization_sha256": sha256_file(auth_path),
        "owner_authorization_note": (
            "Machine-readable restatement of the direct Owner card21 instruction; "
            "is_owner_signed=false; no owner_acceptance signature was forged or issued."
        ),
        "delta_revalidation": {
            "ref": "CARD21-B-LEDGER-2026-12-29/DELTA-REVALIDATION-RECEIPT.json",
            "sha256": sha256_file(delta_path),
        },
        "changed_paths": changed_paths,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    plan["plan_digest"] = canonical_digest(plan)
    write_json(CARD / "BASELINE-PATCH-GATE-PLAN.json", plan)
    res = bpg.evaluate_patch(plan, aes_root=AES)
    res["evaluated_at"] = utcnow()
    res["plan_ref"] = "CARD21-B-LEDGER-2026-12-29/BASELINE-PATCH-GATE-PLAN.json"
    res["plan_sha256"] = sha256_file(CARD / "BASELINE-PATCH-GATE-PLAN.json")
    res["delta_ref"] = plan["delta_revalidation"]["ref"]
    res["delta_sha256"] = plan["delta_revalidation"]["sha256"]
    res["actual_subject_digest"] = subject
    res["actual_subject_file_count"] = count
    res["changed_paths_count"] = len(changed_paths)
    res["receipt_digest"] = canonical_digest(
        {k: v for k, v in res.items() if k != "receipt_digest"})
    write_json(VER / "BASELINE-PATCH-GATE-RECEIPT.json", res)
    print(json.dumps({
        "ok": res.get("ok"), "allowed": res.get("allowed"),
        "verdict": res.get("verdict"), "errors": res.get("errors"),
        "changed_paths_count": len(changed_paths),
        "subject_digest": subject,
    }, ensure_ascii=False, indent=2))
    return 0 if res.get("allowed") is True else 2


if __name__ == "__main__":
    raise SystemExit(main())
