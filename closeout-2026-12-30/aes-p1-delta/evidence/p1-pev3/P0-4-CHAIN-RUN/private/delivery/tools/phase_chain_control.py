#!/usr/bin/env python3
"""CONTROL ONLY — prove the PREFLIGHT -> gate -> check -> promotion chain.

This builds a *fixture* policy (App id 4242, a fixture principal) and a
synthetic complete adjudication so the chain can be executed end to end
without touching any live authority.  Its output is a control result, never a
qualification: ``formal=false`` everywhere and no signature is claimed.

  python phase_chain_control.py --subject <40hex> --cases acceptance/cases.tsv \
         --contract PHASE-CONTRACT.json --out PHASE-CHAIN-CONTROL.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import promote_safe  # noqa: E402
import qualified_check  # noqa: E402
import release_gate  # noqa: E402

APP = 4242
FULL = "product-r312-full"
PRINCIPAL = "control-independent-01"
GATES = [
    "CTRL01:G01", "CTRL01:G02", "CTRL01:G03", "CTRL01:G04", "CTRL01:G05",
    "CTRL01:G06", "CTRL01:G07", "CTRL01:G10",
    "SRC05:G1", "SRC05:G3", "SRC05:G4", "SRC05:G8", "SRC05:GQ", "SRC05:GS",
    "SRC06:G-INTENT", "SRC06:G-BASELINE", "SRC06:G-HOST",
    "SRC06:G-INDEPENDENCE", "SRC06:G-VERIFY", "SRC06:G-EVIDENCE",
    "SRC06:G-PROVIDER", "SRC06:G-RECOVERY", "SRC06:G-UX", "SRC06:G-PILOTS",
    "SRC06:G-QUANT", "SRC06:G-SEM", "SRC06:G-CROSS", "SRC06:G-OPS",
    "SRC06:G-RELEASE", "SRC06:T-JQ", "SRC06:T-PIN", "SRC06:T-CI",
    "SRC04:T20", "SRC04:T22", "SRC05:T17",
]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--subject", required=True)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--contract", required=True)
    ap.add_argument("--out", default="PHASE-CHAIN-CONTROL.json")
    a = ap.parse_args(argv)

    contract = json.loads(Path(a.contract).read_text(encoding="utf-8"))
    case_ids = sorted({r["case_id"].strip() for r in
                       csv.DictReader(Path(a.cases).open(encoding="utf-8-sig"),
                                      delimiter="\t")})
    union_sha = contract["union"]["case_set_sha256"]
    if hashlib.sha256(json.dumps(case_ids, ensure_ascii=False,
                                 separators=(",", ":")).encode("utf-8")).hexdigest() != union_sha:
        raise SystemExit("case set does not match the contract union digest")

    now = datetime.now(timezone.utc)
    policy = {
        "schema_version": 1, "kind": "PAASES_RELEASE_POLICY",
        "maker": "maker-pa-ases", "max_age_hours": 72,
        "trusted_principals": [PRINCIPAL], "publisher_app_id": APP,
        "full_prequal_scope": FULL, "full_prequal_cases": len(case_ids),
        "full_prequal_case_set_sha256": union_sha, "required_gates": GATES,
        "note": "CONTROL FIXTURE — App 4242 is not a real publisher.",
    }
    policy_sha = qualified_check.policy_digest(policy)
    # The policy freezes the union digest, so the gate needs a matching approved
    # contract.  The control synthesizes that approval (fixture only); the real
    # contract stays NOT_APPROVED until the Owner signs it.
    control_contract = {"kind": "QUALIFICATION_PHASE_CONTRACT", "approved": True,
                        "verdict": "APPROVED", "union": contract["union"],
                        "note": "CONTROL FIXTURE — approval synthesized, never authority"}

    gates_doc = {"gates": [{"gate": g, "class": "CONTROL"} for g in GATES]}
    # The gate now verifies every evidence ref, so the control ships real
    # bytes instead of the fictional name it used to point at.
    ev_dir = Path(tempfile.mkdtemp(prefix="phase-chain-control-"))
    (ev_dir / "control.json").write_text(
        json.dumps({"control": "phase-chain", "subject": a.subject}),
        encoding="utf-8")
    control_ref = {"ref": "control.json", "abs": str(ev_dir / "control.json"),
                   "sha256": hashlib.sha256(
                       (ev_dir / "control.json").read_bytes()).hexdigest()}
    signoff = {"gates": {g: {"verdict": "PASS", "signer": PRINCIPAL,
                             "subject": a.subject,
                             "signed_at": (now - timedelta(minutes=5)).isoformat(),
                             "evidence": [control_ref]} for g in GATES}}
    details = {cid: "ACCEPTED" for cid in case_ids}

    pre_doc = {
        "phase": "PREFLIGHT", "candidate_sha": a.subject,
        "approved_scope": FULL, "expected_qualification_verdict": "PASS",
        "expected_case_details": details,
        "artifacts": {"candidate-result": "b" * 64, "product-subject": "c" * 64,
                      "attested-result": "d" * 64},
        "ruleset": {"id": 28904758, "enforcement": "active", "bypass_actors": []},
        "main": {"current_sha": "e" * 40, "ancestor": True, "default_branch": "main"},
        "method": "protected-workflow-pr-merge", "fresh_seconds": 600,
    }
    pre = promote_safe.verify(pre_doc, require_release_gate=False, policy=policy)

    gate = release_gate.evaluate(
        gates_doc=gates_doc, subject=a.subject, signoff=signoff,
        findings_doc={"rows": [], "open": []},
        jq_doc={"conjunction": "PASS"}, promotion_doc=pre,
        now=now, evidence_root=None, policy=policy,
        phase_contract=control_contract)

    manifest = {
        "verdict": "PASS", "candidate_sha": a.subject, "scope": FULL,
        "run_id": 50000000000, "run_attempt": 1,
        "product_subject": {"required": True, "ok": True,
                            "required_checks_ok": True, "case_details": details},
    }
    manifest_sha = hashlib.sha256(json.dumps(manifest, ensure_ascii=False).encode("utf-8")).hexdigest()
    check = None
    try:
        check = qualified_check.build_payload(
            subject=a.subject, scope=FULL, run=50000000000, attempt=1,
            manifest_sha256=manifest_sha, cases=len(case_ids), verdict="PASS",
            gate=gate, manifest=manifest, policy=policy)
    except ValueError as exc:
        check = {"error": str(exc)}

    final_doc = {
        "candidate_sha": a.subject, "run_id": 50000000000, "attempt": 1,
        "approved_scope": FULL,
        "qualification": {"verdict": "PASS", "scope": FULL, "candidate_sha": a.subject,
                          "run_id": 50000000000, "attempt": 1,
                          "product_subject": manifest["product_subject"]},
        "artifacts": {"candidate-result": "b" * 64, "product-subject": "c" * 64,
                      "attested-result": "d" * 64},
        "ruleset": {"id": 28904758, "enforcement": "active", "bypass_actors": []},
        "main": {"current_sha": "e" * 40, "ancestor": True, "default_branch": "main"},
        "required_check": {"name": "pa-ase/qualified", "enforced": True,
                           "conclusion": "success", "subject_sha": a.subject,
                           "source": "trusted", "app_id": APP},
        "method": "protected-workflow-pr-merge", "fresh_seconds": 600,
    }
    final = promote_safe.verify(final_doc, gate, policy=policy)

    # Negative controls: the two shortcuts must stay impossible.
    cycle_gate = release_gate.evaluate(
        gates_doc=gates_doc, subject=a.subject, signoff=signoff,
        findings_doc={"rows": [], "open": []}, jq_doc={"conjunction": "PASS"},
        promotion_doc={"verdict": "GO", "candidate_sha": a.subject,
                       "required_check": {"conclusion": "success"}},
        now=now, evidence_root=None, policy=policy,
        phase_contract=control_contract)
    # A policy that freezes the case set must not admit without the approved
    # contract; the same board with no contract is refused.
    no_contract_gate = release_gate.evaluate(
        gates_doc=gates_doc, subject=a.subject, signoff=signoff,
        findings_doc={"rows": [], "open": []}, jq_doc={"conjunction": "PASS"},
        promotion_doc=pre, now=now, evidence_root=None, policy=policy,
        phase_contract=None)
    try:
        qualified_check.build_payload(
            subject=a.subject, scope=FULL, run=50000000000, attempt=1,
            manifest_sha256=manifest_sha, cases=len(case_ids), verdict="PASS",
            gate=cycle_gate, manifest=manifest, policy=policy)
        cycle = {"built": True}
    except ValueError as exc:
        cycle = {"refused": str(exc)}

    thin_manifest = {**manifest, "product_subject": {
        **manifest["product_subject"],
        "case_details": {cid: "ACCEPTED" for cid in case_ids[:226]}}}
    try:
        qualified_check.build_payload(
            subject=a.subject, scope=FULL, run=50000000000, attempt=1,
            manifest_sha256=manifest_sha, cases=len(case_ids), verdict="PASS",
            gate=gate, manifest=thin_manifest, policy=policy)
        thin = {"built": True}
    except ValueError as exc:
        thin = {"refused": str(exc)}

    out = {
        "schema_version": 1, "kind": "PHASE_CHAIN_CONTROL", "formal": False,
        "subject": a.subject, "policy_sha256": policy_sha,
        "note": "Control fixture only (App 4242). Never authority, never a PASS.",
        "stages": {
            "preflight": {"verdict": pre["verdict"], "formal": pre["formal"],
                          "promotable": pre["promotable"], "reasons": pre["reasons"]},
            "pre_check_gate": {"verdict": gate["verdict"], "phase": gate["phase"],
                               "reasons": len(gate["reasons"])},
            "check": {"conclusion": check.get("conclusion"), "error": check.get("error")},
            "final_promotion": {"verdict": final["verdict"], "promotable": final["promotable"],
                                "reasons": final["reasons"]},
        },
        "negative_controls": {"cycle_gate_used_for_check": cycle,
                              "226_case_run": thin,
                              "frozen_set_without_contract": {
                                  "verdict": no_contract_gate["verdict"],
                                  "codes": [r["code"] for r in
                                            no_contract_gate["reasons"]][:3]}},
    }
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    shutil.rmtree(ev_dir, ignore_errors=True)
    print(json.dumps({k: v.get("verdict") or v.get("conclusion") or v
                      for k, v in out["stages"].items()}, ensure_ascii=False))
    ok = (pre["verdict"] == "PREFLIGHT_READY" and gate["verdict"] == "ADMIT"
          and gate["phase"] == "PRE_CHECK" and check.get("conclusion") == "success"
          and final["verdict"] == "GO" and final["promotable"] is True
          and "refused" in cycle and "refused" in thin
          and no_contract_gate["verdict"] == "REFUSE")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
