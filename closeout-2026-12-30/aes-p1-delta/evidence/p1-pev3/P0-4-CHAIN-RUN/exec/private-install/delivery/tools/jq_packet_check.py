#!/usr/bin/env python3
"""Bind the JQ sign-off packet to the protected run facts (R22).

The packet is the only document an independent signer reads; R21 showed it can
drift silently (215 vs 226, stale manifest/trust-root hashes).  This checker
parses the fixed-value table, the metamorphic list and the sign-off template and
compares them with the qualification, the promotion receipt and the protected
result manifest.

  python jq_packet_check.py --packet delivery/JQ-J5-PACKET.md \
         --qualification evidence/QUALIFICATION-B7-FORMAL-226-R2.json \
         --manifest evidence/promotion-226-r2/RESULT-MANIFEST.json \
         [--receipt evidence/PROMOTION-RECEIPT-226-R2.json] [--out JQ-PACKET-CHECK.json]

Fail-closed: a missing key, an unparsable value or any mismatch fails.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|\s*$")
CODE = re.compile(r"`([^`]+)`")
NUM = re.compile(r"\d+")
SHA40 = re.compile(r"\b([0-9a-f]{40})\b")


def parse_table(text):
    rows = {}
    for line in text.splitlines():
        m = ROW.match(line)
        if not m:
            continue
        key, value = m.group(1).strip().lower(), m.group(2).strip()
        if key in ("欄位", "---", ":---"):
            continue
        rows.setdefault(key, value)
    return rows


def first_num(value):
    m = NUM.search(value or "")
    return int(m.group(0)) if m else None


def first_sha(value):
    m = SHA40.search(value or "")
    if m:
        return m.group(1)
    m = CODE.search(value or "")
    if m and re.fullmatch(r"[0-9a-f]{7,64}", m.group(1)):
        return m.group(1)
    return None


def code_values(value):
    return [v.strip() for v in CODE.findall(value or "")]


def evaluate(text, qualification, manifest, manifest_file_sha=None, receipt=None):
    rows = parse_table(text)
    checks, detail = {}, {}
    cases = ((manifest.get("product_subject") or {}).get("case_details") or {})
    subj = ((manifest.get("product_subject") or {}).get("checks") or {})
    truth = {
        "trust-root commit": (qualification.get("trust_root") or {}).get("commit"),
        "protected run": str((qualification.get("run") or {}).get("id")),
        "product candidate": qualification.get("candidate_sha"),
        "exact set": len(cases),
        "product_subject checks": len(subj),
        "result-manifest sha256": qualification.get("manifest_sha256"),
        "trusted harness sha256": manifest.get("trusted_harness_sha256"),
        "trusted workflow sha256": manifest.get("trusted_workflow_sha256"),
    }
    detail["parsed"] = {k: rows.get(k) for k in truth}
    detail["truth"] = truth

    for key, expected in truth.items():
        if key not in rows:
            checks[f"row:{key}"] = False
            continue
        value = rows[key]
        if key in ("exact set", "product_subject checks"):
            checks[f"row:{key}"] = first_num(value) == expected
        elif key.endswith("sha256"):
            # A 12-hex prefix is 48 bits, not a binding: the packet an
            # independent signer reads must carry the whole digest.
            checks[f"row:{key}"] = bool(first_sha(value)) and expected is not None \
                and str(first_sha(value)).lower() == str(expected).lower()
        elif key == "protected run":
            checks[f"row:{key}"] = first_num(value) == int(expected)
        else:
            checks[f"row:{key}"] = bool(first_sha(value)) and str(first_sha(value)) == str(expected)

    if manifest_file_sha is not None:
        checks["manifest_file_sha_matches_qualification"] = (
            str(manifest_file_sha) == str(qualification.get("manifest_sha256")))
    if receipt is not None:
        plan = receipt.get("plan") or {}
        checks["receipt_new_is_trust_root"] = plan.get("new") == truth["trust-root commit"]
        checks["receipt_candidate"] = plan.get("candidate") == truth["product candidate"]
        checks["receipt_cases"] = plan.get("harness_cases") == truth["exact set"]

    # metamorphic negatives: exact set of 8 names
    me = (manifest.get("metamorphic_negatives") or {})
    expected_names = set(((me.get("checks") or {})).keys())
    found = set(v for v in code_values(text) if ":" not in v and "_" in v)
    detail["metamorphic_expected"] = sorted(expected_names)
    detail["metamorphic_found"] = sorted(found)
    checks["metamorphic_names"] = bool(expected_names) and expected_names <= found
    checks["metamorphic_all_ok"] = me.get("ok") is True

    # sign-off template must carry the same numbers
    tmpl_exact = re.search(r"Exact set[：:]\s*(\d+)", text)
    tmpl_checks = re.search(r"checks[：:]\s*(\d+)", text)
    checks["template_exact_set"] = bool(tmpl_exact) and int(tmpl_exact.group(1)) == truth["exact set"]
    checks["template_checks"] = bool(tmpl_checks) and int(tmpl_checks.group(1)) == \
        truth["product_subject checks"]

    # stale values that must not reappear
    stale = []
    if truth["exact set"] != 215 and re.search(r"(?<!\d)215(?!\d)", text):
        stale.append("215")
    for key in ("trust-root commit", "product candidate", "result-manifest sha256"):
        expected = str(truth.get(key))
        for sha in set(SHA40.findall(text)):
            if not expected.startswith(sha[:12]) and sha[:7] in ("d2dce0e", "8db0af8"):
                stale.append(sha[:12])
    checks["no_stale_values"] = not stale
    detail["stale"] = sorted(set(stale))

    ok = bool(checks) and all(checks.values())
    return {"schema_version": 1, "kind": "JQ_PACKET_CHECK",
            "checks": checks, "detail": detail,
            "verdict": "PASS" if ok else "FAIL"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--packet", required=True)
    ap.add_argument("--qualification", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--receipt", default="")
    ap.add_argument("--out", default="JQ-PACKET-CHECK.json")
    args = ap.parse_args()

    text = Path(args.packet).read_text(encoding="utf-8")
    qual = json.loads(Path(args.qualification).read_text(encoding="utf-8"))
    manifest_path = Path(args.manifest)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    receipt = (json.loads(Path(args.receipt).read_text(encoding="utf-8"))
               if args.receipt else None)
    file_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    out = evaluate(text, qual, manifest, file_sha, receipt)
    out["packet"] = args.packet
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(out["verdict"], sum(1 for v in out["checks"].values() if v), "/", len(out["checks"]))
    for k, v in out["checks"].items():
        if not v:
            print("FALSE", k)
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
