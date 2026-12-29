#!/usr/bin/env python3
"""Fail-closed adoption gate for provider/rights/vulnerability/host-parity pins.

SRC06:T-PIN asks that formal adoption be refused when the provider, rights,
vulnerability or host-parity pins are missing.  This tool implements that rule
as an executable gate instead of a prose claim:

  python pin_gate.py --pins PINS.json --provenance PROVENANCE.json \
         --host-parity HOSTS.json [--out PIN-GATE.json]

Exit code 0 = ADMIT, 1 = REFUSE, 2 = error.  REFUSE is the default whenever a
required field is absent, malformed or still UNKNOWN.
"""
import argparse
import json
import re
from pathlib import Path

SHA1 = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
KNOWN_VULN = {"NONE_KNOWN", "CLEARED", "NO_KNOWN_VULNERABILITIES"}
PARITY_OK = {"PROVEN", "PROVEN_LOCAL", "LIMITED", "EXCLUDED"}


def _get(doc, *keys):
    for key in keys:
        if isinstance(doc, dict) and key in doc:
            doc = doc[key]
        else:
            return None
    return doc


def decide(pins, provenance, host_parity):
    reasons = []

    def bad(name, why):
        reasons.append(f"{name}: {why}")

    cand = _get(pins, "candidate")
    if not isinstance(cand, str) or not SHA1.match(cand):
        bad("candidate", "missing or not a 40-hex commit")
    spec = _get(pins, "spec_sha256")
    if not isinstance(spec, str) or not SHA256.match(spec):
        bad("spec_sha256", "missing or not a 64-hex digest")
    troot = _get(pins, "trust_root")
    if not isinstance(troot, str) or not SHA1.match(troot):
        bad("trust_root", "missing or not a 40-hex commit")
    for field in ("core_version", "baseline_revision"):
        val = _get(pins, field)
        if not isinstance(val, str) or not val.strip():
            bad(field, "missing or empty")

    runtime = _get(pins, "runtime")
    if not isinstance(runtime, dict) or not runtime:
        bad("runtime", "lock/provider pins missing")

    licence = (
        _get(provenance, "license")
        or _get(provenance, "licence")
        or _get(provenance, "detail", "license")
        or _get(provenance, "detail", "licence")
    )
    if not licence:
        bad("license", "no licence record in provenance")
    third_party = _get(provenance, "third_party")
    if third_party is None:
        third_party = _get(provenance, "detail", "third_party_imports")
        if third_party == {}:
            third_party = "none"
    if third_party not in (None, "none", [], {}):
        bad("third_party", f"unexpected third-party dependencies: {third_party!r}")

    vuln = (
        _get(pins, "vulnerability_status")
        or _get(provenance, "vulnerability_status")
        or _get(provenance, "detail", "vulnerability_status")
    )
    if not isinstance(vuln, str) or vuln.upper() not in KNOWN_VULN:
        bad("vulnerability_status", f"unknown or missing ({vuln!r})")

    if not isinstance(host_parity, dict) or not host_parity:
        bad("host_parity", "no host parity record")
    else:
        for host, status in sorted(host_parity.items()):
            if not isinstance(status, str) or status.upper() not in PARITY_OK:
                bad(f"host_parity[{host}]", f"unknown/absent parity ({status!r})")

    admitted = not reasons
    return {
        "verdict": "ADMIT" if admitted else "REFUSE",
        "reasons": reasons,
        "rule": "fail-closed: any missing, malformed or UNKNOWN pin refuses formal adoption",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pins", required=True)
    ap.add_argument("--provenance", default="")
    ap.add_argument("--host-parity", default="")
    ap.add_argument("--out", default="PIN-GATE.json")
    args = ap.parse_args()
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8")) if p else {}
    result = decide(load(args.pins), load(args.provenance), load(args.host_parity))
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(result["verdict"], len(result["reasons"]), "reasons")
    return 0 if result["verdict"] == "ADMIT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
