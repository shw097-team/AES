#!/usr/bin/env python3
"""Subject-bound executable probes for adjudication cases that are decidable here.

For a case the authority decides by a *refusal* (an aggregator that must not
accept a missing/skipped/stale/empty/foreign record), the observation is the
shipped consumer's real exit code and named reason.  This runner executes that
consumer against the exact subject and writes a record a genuinely independent
adjudicator can read:

* ``subject`` / ``tree`` of the commit the probes ran on;
* the SHA-256 of the frozen expectation taken from ``acceptance/cases.tsv``;
* every command, its exit code and the digest of its stdout;
* ``complete`` = whether the authority's observation is fully observable
  locally.  A probe whose case needs a real host, a protected run or an
  isolated authority keeps ``complete=false`` and can never read as PASS.

  python case_probe.py --cases acceptance/cases.tsv --out-dir RAW-CASES \
         [--only SRC06:T-SET]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parents[1]
AMBP_ROOT = Path(r"C:\Projects\Agent_Workspace\PA-ASES_Workspace\PA-ASES_AMBP")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def read_expected(path: Path) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return {r["case_id"].strip(): r.get("expected", "") for r in
                csv.DictReader(fh, delimiter="\t")}


def cli(workdir: Path, module: str, argv: list) -> dict:
    proc = subprocess.run([sys.executable, str(TOOLS / module)] + [str(a) for a in argv],
                          cwd=str(workdir), capture_output=True, text=True)
    return {"argv": [module] + [str(a) for a in argv],
            "exit": proc.returncode,
            "stdout": proc.stdout.strip()[:500],
            "stdout_sha256": sha(proc.stdout),
            "stderr_sha256": sha(proc.stderr)}


def write(path: Path, obj) -> Path:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")
    return path


def check(name, result, expect_exit, expect_text=None, out_json=None,
          expect_reason=None) -> dict:
    ok = result["exit"] == expect_exit and (
        expect_text is None or expect_text in result["stdout"])
    codes = None
    if out_json is not None and Path(out_json).is_file():
        try:
            doc = json.loads(Path(out_json).read_text(encoding="utf-8"))
        except Exception:
            doc = {}
        codes = [r.get("code") for r in (doc.get("reasons") or []) if isinstance(r, dict)]
        if expect_reason is not None:
            ok = ok and expect_reason in codes
    return {"name": name, "exit": result["exit"], "expect_exit": expect_exit,
            "expect_text": expect_text, "expect_reason": expect_reason,
            "reason_codes": (codes[:12] if codes is not None else None), "ok": ok,
            "argv": result["argv"], "stdout_sha256": result["stdout_sha256"],
            "observed": result["stdout"][:300]}


def lib(name, ok, observed) -> dict:
    """A check performed in-process; the observation is the payload itself."""
    payload = observed if isinstance(observed, str) else canonical(observed)
    return {"name": name, "exit": None, "expect_exit": None, "expect_text": None,
            "expect_reason": None, "reason_codes": None, "ok": bool(ok),
            "argv": ["library:case_probe"], "stdout_sha256": sha(payload),
            "observed": payload[:300]}


SUBJECT = [""]
TREE = ""
FIXTURE_POLICY = {"kind": "PAASES_RELEASE_POLICY", "maker": "maker-pa-ases",
                  "max_age_hours": 72, "trusted_principals": ["probe-reviewer"]}


def probe_t_pin(w: Path):
    good_pins = {"candidate": SUBJECT[0], "core_version": "core/2026.12.07-r1",
                 "baseline_revision": "2026.12.09-local.6-engineering-r2a",
                 "spec_sha256": "7e6478148e22c85668b54757c127175940950e3c7b4f5121fd4e7a9af42bf15c",
                 "trust_root": "fb7c1a6c18c3cd5935067404e375d32cc0eecdbd",
                 "runtime": {"python": "3.11", "lock": "toolchain/local-lock.json"},
                 "vulnerability_status": "NONE_KNOWN"}
    prov = {"license": "MIT", "third_party": "none"}
    hosts = {"codex": "PROVEN", "chat": "PROVEN_LOCAL", "work": "PROVEN_LOCAL"}
    out = []
    w.mkdir(parents=True, exist_ok=True)
    write(w / "pins.json", good_pins)
    write(w / "prov.json", prov)
    write(w / "hosts.json", hosts)
    out.append(check("complete pins control", cli(w, "pin_gate.py",
                   ["--pins", w / "pins.json", "--provenance", w / "prov.json",
                    "--host-parity", w / "hosts.json", "--out", w / "pg.json"]), 0))
    for name, mutate, target in (
            ("vulnerability pin missing", {"vulnerability_status": None}, "pins"),
            ("host parity missing", None, "hosts"),
            ("rights missing", {"license": None}, "prov")):
        sub = w / name.replace(" ", "_")
        sub.mkdir(parents=True, exist_ok=True)
        pins, pr, ho = dict(good_pins), dict(prov), dict(hosts)
        if target == "pins":
            pins.pop("vulnerability_status", None)
        elif target == "prov":
            pr.pop("license", None)
        else:
            ho = {}
        write(sub / "pins.json", pins)
        write(sub / "prov.json", pr)
        write(sub / "hosts.json", ho)
        out.append(check(name, cli(sub, "pin_gate.py",
                       ["--pins", sub / "pins.json", "--provenance", sub / "prov.json",
                        "--host-parity", sub / "hosts.json", "--out", sub / "pg.json"]), 1))
    return out, False, ["actual host probe for the claimed surfaces"]


def probe_t22(w: Path):
    gates = ["SRC04:T22", "SRC05:G8"]
    policy = {**FIXTURE_POLICY, "required_gates": gates}
    out = []
    w.mkdir(parents=True, exist_ok=True)
    # The gate verifies every evidence ref, so the probe ships real bytes.
    write(w / "evidence.json", {"probe": "SRC04:T22"})
    evidence_ref = {"ref": "evidence.json", "abs": str(w / "evidence.json"),
                    "sha256": hashlib.sha256(
                        (w / "evidence.json").read_bytes()).hexdigest()}
    signoff = {"gates": {g: {"verdict": "PASS", "signer": "probe-reviewer",
                             "subject": SUBJECT[0],
                             "signed_at": datetime.now(timezone.utc).isoformat(),
                             "evidence": [evidence_ref]} for g in gates}}
    write(w / "gates.json", {"gates": [{"gate": g} for g in gates]})
    write(w / "signoff.json", signoff)
    write(w / "policy.json", policy)
    write(w / "jq.json", {"conjunction": "PASS"})
    pin = hashlib.sha256(json.dumps(policy, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode("utf-8")).hexdigest()
    write(w / "promo.json", {"verdict": "GO", "phase": "FINAL", "formal": True,
                             "promotable": True, "candidate_sha": SUBJECT[0],
                             "policy_sha256": pin, "run_id": 1, "attempt": 1})
    write(w / "open.json", {"rows": [{"id": "F-PROBE-01", "status": "OPEN"}], "open": []})
    write(w / "fixed.json", {"rows": [{"id": "F-PROBE-01", "status": "FIXED"}], "open": []})
    base = ["--gates", w / "gates.json", "--subject", SUBJECT[0],
            "--adjudication", w / "signoff.json", "--jq", w / "jq.json",
            "--promotion", w / "promo.json", "--policy", w / "policy.json"]
    out.append(check("open finding blocks an all-PASS board",
                     cli(w, "release_gate.py", base + ["--findings", w / "open.json",
                                                      "--out", w / "open-out.json"]),
                     1, "REFUSE", w / "open-out.json", "OPEN_FINDING"))
    out.append(check("lawful FIXED closure still admits (control)",
                     cli(w, "release_gate.py", base + ["--findings", w / "fixed.json",
                                                      "--out", w / "fixed-out.json"]),
                     0, "ADMIT", w / "fixed-out.json"))
    bad_sign = {"gates": {g: {**signoff["gates"][g], "subject": "b" * 40} for g in gates}}
    write(w / "bad_signoff.json", bad_sign)
    out.append(check("wrong-scope signoff refused",
                     cli(w, "release_gate.py",
                         ["--gates", w / "gates.json", "--subject", SUBJECT[0],
                          "--adjudication", w / "bad_signoff.json",
                          "--findings", w / "fixed.json", "--jq", w / "jq.json",
                          "--promotion", w / "promo.json", "--policy", w / "policy.json",
                          "--out", w / "bad-out.json"]), 1, "REFUSE",
                     w / "bad-out.json", "GATE_SUBJECT_MISMATCH"))
    # The refusal itself is fully observed here, but the case also asks for the
    # real finding history and the authority that closed each finding.  A
    # synthetic FIXED row is not that, so the case stays partial.
    return out, False, ["the real finding register history",
                        "the authority that lawfully closed each finding"]


def probe_t17(w: Path):
    w.mkdir(parents=True, exist_ok=True)
    external = {"repo": "shw097-team/PA-ASES", "subject": SUBJECT[0],
                "scope": "product-r312-full", "run": 1, "attempt": 1,
                "manifest_sha256": "a" * 64, "cases": 291, "verdict": "PASS"}
    # The verifier now requires every binding, so the probe supplies them and
    # still expects the app/context checks to be what refuses.
    verify_bindings = ["--scope", "product-r312-full", "--cases", "291",
                       "--repo", "shw097-team/PA-ASES", "--run", "1",
                       "--attempt", "1", "--manifest-sha256", "a" * 64]
    actions_check = {"name": "pa-ase/qualified", "head_sha": SUBJECT[0],
                     "status": "completed", "conclusion": "success",
                     "app": {"id": 15368},
                     "external_id": json.dumps(external)}
    write(w / "actions_check.json", actions_check)
    write(w / "ruleset_actions.json", {"rules": [{"type": "required_status_checks",
          "parameters": {"required_status_checks": [
              {"context": "pa-ase/qualified", "integration_id": 15368}]}}]})
    out = [check("shared Actions app 15368 cannot stand in for the publisher",
                 cli(w, "qualified_check.py",
                     ["verify", "--check", w / "actions_check.json",
                      "--ruleset", w / "ruleset_actions.json",
                      "--subject", SUBJECT[0], "--app-id", "15368",
                      *verify_bindings,
                      "--out", w / "verify_actions.json"]), 1, "APP_IS_ACTIONS")]
    forged = {"name": "pa-ases/qualified", "head_sha": SUBJECT[0], "status": "completed",
              "conclusion": "success", "app": {"id": 4242},
              "external_id": json.dumps(external)}
    write(w / "forged.json", forged)
    write(w / "ruleset.json", {"rules": [{"type": "required_status_checks", "parameters": {
        "required_status_checks": [{"context": "pa-ases/qualified", "integration_id": 4242}]}}]})
    out.append(check("forged check name is not accepted as the required context",
                     cli(w, "qualified_check.py",
                         ["verify", "--check", w / "forged.json",
                          "--ruleset", w / "ruleset.json",
                          "--subject", SUBJECT[0], "--app-id", "4242",
                          *verify_bindings,
                          "--out", w / "verify.json"]), 1, "CONTEXT_NOT_REQUIRED"))
    return out, False, ["protected service receipts", "admin-bypass synthetic denial probe"]


def probe_pb_g01(w: Path):
    """PB-G01: read the real bytes and hashes of the active authority."""
    target = json.loads((AMBP_ROOT / "ACTIVE-TARGET.json").read_text(encoding="utf-8"))
    root = Path(target["local_root"])
    manifest = json.loads((root / "governance" / "manifest.json").read_text(encoding="utf-8"))
    excluded = set(manifest.get("verification_excluded") or [])
    checked, bad, missing = 0, [], []
    for row in manifest.get("files") or []:
        rel = row.get("path")
        if not rel or rel in excluded:
            continue
        path = root / rel
        if not path.is_file():
            missing.append(rel)
            continue
        data = path.read_bytes()
        if len(data) != row.get("bytes") or hashlib.sha256(data).hexdigest() != row.get("sha256"):
            bad.append(rel)
        checked += 1
    checks = [
        lib("manifest names the active revision",
            root.name == manifest.get("revision"), {"root": root.name,
                                                    "revision": manifest.get("revision")}),
        lib("every listed file matches bytes+sha256",
            checked > 0 and not bad and not missing,
            {"checked": checked, "mismatch": bad[:5], "missing": missing[:5]}),
        lib("the excluded entry is explicit, not a silent gap",
            bool(excluded), sorted(excluded)),
        lib("no verification gap is unlisted",
            not missing, missing[:5]),
    ]
    return checks, True, []


PROBES = {
    "SRC06:T-PIN": probe_t_pin,
    "SRC04:T22": probe_t22,
    "SRC05:T17": probe_t17,
    "CTRL01:PB-G01": probe_pb_g01,
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True)
    ap.add_argument("--subject", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)

    SUBJECT[0] = a.subject
    global TREE
    TREE = a.tree
    expected = read_expected(Path(a.cases))
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    wanted = [a.only] if a.only else sorted(PROBES)
    summary = []
    for cid in wanted:
        if cid not in PROBES:
            raise SystemExit(f"no probe for {cid}")
        if cid not in expected:
            raise SystemExit(f"{cid} is not in {a.cases}")
        work = out_dir / "work" / cid.replace(":", "_")
        work.mkdir(parents=True, exist_ok=True)
        checks, complete, external = PROBES[cid](work)
        all_ok = all(c["ok"] for c in checks)
        record = {
            "schema_version": 1,
            "kind": "CASE_PROBE_RECORD",
            "case_id": cid,
            "subject": a.subject,
            "tree": a.tree,
            "expected_sha256": hashlib.sha256(expected[cid].encode("utf-8")).hexdigest(),
            "produced_taipei": datetime.now(timezone.utc).isoformat(),
            "checks": checks,
            "all_checks_ok": all_ok,
            "complete": complete,
            "external_required": external,
            "verdict": ("PASS" if all_ok else "FAIL") if complete else "PARTIAL",
            "signer": None,
            "note": ("Probe observation only. complete=false means the authority's "
                     "observation needs evidence this runner cannot produce; an "
                     "independent adjudicator must still decide every case."),
        }
        record["record_sha256"] = hashlib.sha256(canonical(
            {k: v for k, v in record.items() if k != "record_sha256"})
            .encode("utf-8")).hexdigest()
        write(out_dir / f"RAW-CASE-{cid.replace(':', '_')}.json", record)
        summary.append({"case_id": cid, "verdict": record["verdict"],
                        "complete": complete, "checks": len(checks),
                        "all_checks_ok": all_ok})
    write(out_dir / "PROBE-SUMMARY.json",
          {"subject": a.subject, "tree": a.tree, "cases": summary})
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if all(s["all_checks_ok"] for s in summary) else 1


if __name__ == "__main__":
    raise SystemExit(main())
