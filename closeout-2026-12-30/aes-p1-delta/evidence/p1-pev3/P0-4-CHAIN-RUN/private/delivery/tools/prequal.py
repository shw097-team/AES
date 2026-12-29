#!/usr/bin/env python3
"""Pre-qualification gate (PREQUAL) for a promotion candidate.

Aggregates *existing* evidence into a single GO / NO-GO.  It does not re-run
qualification and it never turns an absent file into PASS.

  python prequal.py --evidence <evidence-dir> --out PREQUAL.json
"""
import argparse
import json
import re
from pathlib import Path

HEX40 = re.compile(r"^[0-9a-f]{40}$")
SUBJECT_FIELDS = ("candidate", "candidate_sha", "subject", "subject_sha")
# This adapter reads the fixed 2026-12-08/09 (R23) artifact names.  Those
# names belong to one historical route and can say GO for a subject they never
# measured, so the legacy route is off unless a caller deliberately enables it
# after checking the files really belong to the same candidate.
LEGACY_ROUTE_REASON = "LEGACY_R23_ROUTE_DISABLED"

def load(root, name):
    p = Path(root) / name
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


REQUIRED_CHECKS = {
    "candidate_map", "metamorphic", "trace_integrity", "structural",
    "behaviour", "extended_calibration", "product_subject",
}


def qual_ok(q, policy, candidate):
    if not isinstance(policy, dict) or policy.get("kind") != "PAASES_RELEASE_POLICY":
        return False
    checks = q.get("manifest", {}).get("required_checks", {}) if q else {}
    return (bool(q)
            and q.get("run", {}).get("conclusion") == "success"
            and q.get("manifest", {}).get("verdict") == "PASS"
            and q.get("manifest", {}).get("cases") == policy.get("full_prequal_cases")
            and q.get("scope") == policy.get("full_prequal_scope")
            and q.get("candidate_sha") == candidate
            and set(checks) == REQUIRED_CHECKS
            and all(v is True for v in checks.values()))


def rebuild_ok(r):
    return bool(r) and r.get("rebuild_equal") is True \
        and (r.get("pytest") or {}).get("verdict") == "PASS" \
        and (r.get("chain") or {}).get("status") == "COMPLETE" \
        and (r.get("install_verify") or {}).get("verdict") == "PASS" \
        and (r.get("doc_exec") or {}).get("verdict") == "PASS"


def _declared_subjects(doc, found):
    if isinstance(doc, dict):
        for key, value in doc.items():
            if key in SUBJECT_FIELDS and isinstance(value, str) and HEX40.match(value):
                found.add(value)
            _declared_subjects(value, found)
    elif isinstance(doc, list):
        for item in doc:
            _declared_subjects(item, found)


def evaluate(ev, policy=None, candidate=None, allow_legacy=False):
    r21 = load(ev, "RAW-RECOMPARE-R23.json")
    rv34 = load(ev, "candidate-v34b/RAW-RECOMPARE.json")
    bx10 = load(ev, "BX10-EVIDENCE.json")
    qualified = load(ev, "QUALIFICATION-V34B-R23.json")

    bound = isinstance(candidate, str) and HEX40.match(candidate)
    declared = set()
    for doc in (qualified, r21, rv34, load(ev, "REBUILD-V34B.json"),
                bx10, load(ev, "PROMOTION-CANDIDATE-V34B.json")):
        _declared_subjects(doc, declared)
    foreign = sorted(declared - {candidate}) if bound else sorted(declared)

    items = [
        ("candidate_bound", bound, "an explicit 40-hex candidate is required"),
        ("subject_binding", bound and not foreign,
         "every artifact declares this candidate" if not foreign
         else f"artifacts declare other subjects: {foreign[:3]}"),
        ("legacy_route", bool(allow_legacy),
         "R23 fixed-name adapter is used only when explicitly enabled"),
        ("policy", isinstance(policy, dict) and policy.get("kind") == "PAASES_RELEASE_POLICY"
         and isinstance(policy.get("publisher_app_id"), int)
         and policy.get("publisher_app_id") != 15368
         and bool(policy.get("trusted_principals")),
         "trusted policy with dedicated App and independent principals"),
        ("qualification", qual_ok(qualified, policy, candidate),
         "protected run success / policy full PREQUAL / 7 required"),
        ("raw_recompare_vn", bool(r21) and r21.get("verdict") == "MATCH", "vN 226/226"),
        ("raw_recompare_vn1", bool(rv34) and rv34.get("verdict") == "MATCH"
         and rv34.get("compared") == (policy or {}).get("full_prequal_cases"),
         "vN+1 full-PREQUAL exact count"),
        ("rebuild", rebuild_ok(load(ev, "REBUILD-V34B.json")),
         "same digest / pytest / chain / install / doc-exec"),
        ("status_consistency", (load(ev, "STATUS-DRIFT-R23-POST.json") or {}).get("verdict") == "CONSISTENT",
         "delivery docs vs adjudication"),
        ("verify_all", (load(ev, "VERIFY-ALL-R23.json") or {}).get("verdict") == "PASS",
         "status/JQ/dossier/provenance/guide/raw"),
        ("jq_packet", (load(ev, "JQ-PACKET-CHECK-R23.json") or {}).get("verdict") == "PASS",
         "17/17 packet bindings"),
        ("bx10", bool(bx10) and bx10.get("verdict") == "PASS_LOCAL"
         and all(v == 0 for v in bx10.get("shipped_code_scan", {}).get("counts", {}).values()),
         "no hidden workspace / manual step"),
    ]
    w1 = load(ev, "W1-READY-V34B.json") or {}
    rsp = load(ev, "RULESET-UPDATE-PLAN-28907936.json") or {}
    items.append(("required_check_wiring",
                  w1.get("verdict") == "WIRING_READY" and rsp.get("verdict") == "PAYLOAD_VALIDATED",
                  "positive+negative calibration and ruleset payload"))
    promo = load(ev, "PROMOTION-CANDIDATE-V34B.json") or {}
    trust_root = (policy or {}).get("trust_root_sha256")
    items.append(("promotion_dry_run",
                  (promo.get("dry_run") or {}).get("verdict") == "DRY_RUN_OK"
                  and isinstance(trust_root, str) and HEX40.match(trust_root)
                  and promo.get("expected_old") == trust_root,
                  "promote.py --dry-run from the policy-frozen trust root"))
    ok = all(v for _, v, _ in items)
    return {
        "schema_version": 1,
        "kind": "PREQUAL",
        "candidate": candidate,
        "target": promo.get("target"),
        "declared_subjects": sorted(declared),
        "items": [{"name": n, "ok": v, "detail": d} for n, v, d in items],
        "failed": [n for n, v, _ in items if not v],
        "blockers": [
            "owner promotion execution (isolated admin identity)",
            "Chat/Work real function evidence",
            "JQ five-dimension independent adjudication",
        ],
        "verdict": "GO_PENDING_OWNER" if ok else "NO_GO",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--policy", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--allow-legacy-route", action="store_true",
                    help="enable the fixed-name R23 adapter after manual binding checks")
    ap.add_argument("--out", default="PREQUAL.json")
    a = ap.parse_args()
    policy = json.loads(Path(a.policy).read_text(encoding="utf-8"))
    out = evaluate(a.evidence, policy, a.candidate, allow_legacy=a.allow_legacy_route)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    print(out["verdict"], "failed:", out["failed"])
    return 0 if out["verdict"] == "GO_PENDING_OWNER" else 1


if __name__ == "__main__":
    raise SystemExit(main())
