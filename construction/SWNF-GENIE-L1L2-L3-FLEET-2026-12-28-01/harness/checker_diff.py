#!/usr/bin/env python3
"""Record a structured diff between the Seat 2 direct-CLI and Orca-route decisions."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--direct-envelope", required=True)
    ap.add_argument("--orca-envelope", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    de = C.read_json(args.direct_envelope)
    oe = C.read_json(args.orca_envelope)
    dd = de.get("decision") if isinstance(de.get("decision"), dict) else {}
    od = oe.get("decision") if isinstance(oe.get("decision"), dict) else {}
    dc = {c["claim_id"]: c for c in (dd.get("claims") or []) if isinstance(c, dict) and "claim_id" in c}
    oc = {c["claim_id"]: c for c in (od.get("claims") or []) if isinstance(c, dict) and "claim_id" in c}
    claim_diff: list[dict[str, Any]] = []
    verdicts_equal = True
    for cid in ("C1", "C2", "C3"):
        dv = dc.get(cid, {}).get("verdict")
        ov = oc.get(cid, {}).get("verdict")
        dr = dc.get(cid, {}).get("reason")
        orr = oc.get(cid, {}).get("reason")
        same_v = dv == ov
        verdicts_equal = verdicts_equal and same_v
        claim_diff.append({
            "claim_id": cid,
            "direct_verdict": dv,
            "orca_verdict": ov,
            "verdict_equal": same_v,
            "reason_equal": dr == orr,
            "direct_reason": dr,
            "orca_reason": orr,
        })
    binding_d = de.get("binding") or {}
    binding_o = oe.get("binding") or {}
    doc = {
        "schema": "SWNF_L3_CHECKER_DUAL_RUN_DIFF_V1",
        "created_at_utc": C.utc_now(),
        "ticket_id": de.get("ticket_id"),
        "routes": {"direct": "direct_cli", "comparison": "orca_terminal"},
        "statuses": {"direct": de.get("status"), "orca": oe.get("status")},
        "bindings": {
            "same_brief_sha256": binding_d.get("brief_sha256") == binding_o.get("brief_sha256"),
            "brief_sha256": binding_d.get("brief_sha256"),
            "same_subject_sha256": binding_d.get("subject_sha256") == binding_o.get("subject_sha256"),
            "subject_sha256": binding_d.get("subject_sha256"),
            "same_standard_sha256": binding_d.get("standard_sha256") == binding_o.get("standard_sha256"),
            "standard_sha256": binding_d.get("standard_sha256"),
            "same_model_gate": binding_d.get("model_gate_pass") == binding_o.get("model_gate_pass") is True,
            "model_usage_keys_direct": binding_d.get("model_usage_keys"),
            "model_usage_keys_orca": binding_o.get("model_usage_keys"),
        },
        "decision_digest_direct": de.get("decision_digest"),
        "decision_digest_orca": oe.get("decision_digest"),
        "overall": {
            "direct": dd.get("overall_verdict"),
            "orca": od.get("overall_verdict"),
            "equal": dd.get("overall_verdict") == od.get("overall_verdict"),
        },
        "claim_verdicts_equal": verdicts_equal,
        "claims": claim_diff,
        "decision_body_equal": dd == od,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    C.write_json(args.out, doc)
    C.append_shared_event("CHECKER_DUAL_RUN_DIFF", {
        "ticket_id": doc["ticket_id"],
        "diff_sha256": C.sha256_file(args.out),
        "direct_status": de.get("status"),
        "orca_status": oe.get("status"),
        "same_brief_sha256": doc["bindings"]["same_brief_sha256"],
        "same_subject_sha256": doc["bindings"]["same_subject_sha256"],
        "same_standard_sha256": doc["bindings"]["same_standard_sha256"],
        "claim_verdicts_equal": verdicts_equal,
        "overall_equal": doc["overall"]["equal"],
        "decision_body_equal": doc["decision_body_equal"],
    }, task_id="T02")
    print(json.dumps({
        "ok": de.get("status") == "VALID" and oe.get("status") == "VALID",
        "same_brief_sha256": doc["bindings"]["same_brief_sha256"],
        "same_subject_sha256": doc["bindings"]["same_subject_sha256"],
        "claim_verdicts_equal": verdicts_equal,
        "overall_equal": doc["overall"]["equal"],
        "decision_body_equal": doc["decision_body_equal"],
        "out": args.out,
    }, ensure_ascii=False, indent=2))
    return 0 if de.get("status") == "VALID" and oe.get("status") == "VALID" else 1


if __name__ == "__main__":
    raise SystemExit(main())
