#!/usr/bin/env python3
"""Rebuild the pinned six-record residual packet from control/RESIDUALS-PROPOSED.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def main() -> int:
    props = C.read_json(C.CONTROL / "RESIDUALS-PROPOSED.json")
    records = []
    for r in props.get("residuals", []):
        r = dict(r)
        if r.get("residual_id") == "R-FLEET-05":
            r["compensation_ref"] = (
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/"
                "evidence/T01/t6-takeover/fault-injection/FAULT-INJECTION-RECEIPT.json"
            )
        records.append({
            "residual_id": r["residual_id"],
            "level": r["level"],
            "residual_class": r["residual_class"],
            "reason": r["reason"],
            "impact_ceiling_quantity": r["impact_ceiling_quantity"],
            "impact_ceiling_unit": r["impact_ceiling_unit"],
            "impact_ceiling_worst": r["impact_ceiling_worst"],
            "reversibility_window": r["reversibility_window"],
            "trigger_condition": r["trigger_condition"],
            "deadline_absolute": r["deadline_absolute"],
            "owner_ticket": r["owner_ticket"],
            "compensation_ref": r["compensation_ref"],
            "compensation_verified": False,
            "evidence_refs": r["evidence_refs"],
            "open_blocker": bool(r.get("open_blocker", False)),
            "global_ledger_admissible": bool(r.get("global_ledger_admissible", True)),
            "p1_clean_action": (
                "SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF"
                if r["residual_id"] == "R-FLEET-01" else "PROPOSE"
            ),
            "four_columns": {
                "impact": {
                    "quantity": r["impact_ceiling_quantity"],
                    "unit": r["impact_ceiling_unit"],
                    "worst": r["impact_ceiling_worst"],
                },
                "deadline_or_trigger": {
                    "deadline_absolute": r["deadline_absolute"],
                    "trigger_condition": r["trigger_condition"],
                },
                "owner_ticket": r["owner_ticket"],
                "compensation": r["compensation_ref"],
            },
        })
    packet = {
        "schema": "SWNF_RESIDUAL_APPEND_PACKET_V1",
        "packet_id": "SWNF-FLEET-RESIDUALS-2026-12-29-V1",
        "created_at_utc": "2026-12-28T17:00:00Z",
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "standard_version": C.STANDARD_VERSION,
        "standard_sha256": C.STANDARD_SHA256,
        "proposer_principal": "codex-main",
        "proposer_key_id": "main-key",
        "source_proposals_path": "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/control/RESIDUALS-PROPOSED.json",
        "source_proposals_sha256": C.sha256_file(C.CONTROL / "RESIDUALS-PROPOSED.json"),
        "subject_digest_policy": "use_clean_observed_aes_subject_at_execution_time",
        "actor": "codex-main",
        "records": records,
        "note": "Staged; executable only after P1 clean handoff. R-FLEET-01 is an S-level open blocker skipped on clean P1; five M records are proposed.",
    }
    out_dir = C.L1L2_DIR / "residual-append"
    C.write_json(out_dir / "PACKET.json", packet)
    (out_dir / "PACKET.sha256").write_text(C.sha256_file(out_dir / "PACKET.json") + "\n", encoding="ascii")
    print(json.dumps({
        "packet": str(out_dir / "PACKET.json"),
        "sha256": C.sha256_file(out_dir / "PACKET.json"),
        "records": len(records),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
