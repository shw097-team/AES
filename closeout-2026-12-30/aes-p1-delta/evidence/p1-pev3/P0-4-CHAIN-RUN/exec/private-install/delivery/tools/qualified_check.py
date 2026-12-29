#!/usr/bin/env python3
"""Build and verify the trusted ``pa-ase/qualified`` check run (W1/T29/G10).

Only a protected Producer may publish a formal success.  Per the frozen
contract in ``acceptance/README.md`` (checkrun-contract), that producer must
report an approved **full PREQUAL** for the exact subject, test tree and scope.
A scoped/product-thin/early run (for example the 226-case ``product-r312-w2``
scope) must never produce a success payload, and the required check must be
pinned to a **dedicated publisher App**, not the shared GitHub Actions app
(15368).

The gate this payload is built from must be a **PRE_CHECK** gate.  A FINAL
gate (the one that requires the published check) can never be its own
precondition; that would close the gate/check/promotion loop
(CR-QUALIFICATION-PHASE-CONTRACT, 2026-12-10).

  # build the POST /check-runs payload from gate results
  python qualified_check.py build --subject <sha> --scope <full-scope> \
         --run 47958454241 --attempt 1 --manifest-sha256 <64hex> \
         --cases 291 --verdict PASS --policy RELEASE-POLICY.json \
         --gate RELEASE-GATE.json --manifest RESULT-MANIFEST.json --out check.json

  # verify a ruleset + check-run listing (every binding is required; a
  # verification that skips a field would certify a check it never read)
  python qualified_check.py verify --check check.json --ruleset ruleset.json \
         --subject <sha> --app-id <dedicated-app-id> --scope <full-scope> \
         --cases <n> --repo <owner/name> --run <id> --attempt <n> \
         --manifest-sha256 <64hex> --out verify.json
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

NAME = "pa-ase/qualified"
# GitHub's shared Actions app.  It may never stand in for the dedicated
# publisher identity required by the frozen checkrun contract.
ACTIONS_APP_ID = 15368


def canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


HEX64 = re.compile(r"^[0-9a-f]{64}$")


def policy_digest(policy: dict) -> str:
    return hashlib.sha256(canonical(policy).encode("utf-8")).hexdigest()


def _publisher_app(policy) -> int:
    if not isinstance(policy, dict) or policy.get("kind") != "PAASES_RELEASE_POLICY":
        raise ValueError("POLICY_MALFORMED")
    app = policy.get("publisher_app_id")
    if not isinstance(app, int) or isinstance(app, bool) or app <= 0:
        raise ValueError("PUBLISHER_APP_ID_MISSING")
    if app == ACTIONS_APP_ID:
        raise ValueError("PUBLISHER_APP_IS_ACTIONS")
    return app


def _require_full_prequal(*, policy, scope, cases, manifest) -> None:
    """A success may only describe the policy-frozen full PREQUAL."""
    if not isinstance(policy, dict) or policy.get("kind") != "PAASES_RELEASE_POLICY":
        raise ValueError("POLICY_MALFORMED")
    full_scope = policy.get("full_prequal_scope")
    if not isinstance(full_scope, str) or not full_scope.strip():
        raise ValueError("FULL_PREQUAL_SCOPE_NOT_FROZEN")
    if scope != full_scope:
        raise ValueError("SCOPE_NOT_FULL_PREQUAL")
    full_cases = policy.get("full_prequal_cases")
    if not isinstance(full_cases, int) or isinstance(full_cases, bool) or full_cases <= 0:
        raise ValueError("FULL_PREQUAL_CASES_NOT_FROZEN")
    if int(cases) != full_cases:
        raise ValueError("CASE_COUNT_NOT_FULL_PREQUAL")
    details = ((manifest.get("product_subject") or {}).get("case_details") or {})
    if len(details) != full_cases:
        raise ValueError("CASE_SET_NOT_FULL_PREQUAL")
    # A count and an id set are not outcomes: every case must actually be
    # accepted before a success payload may exist.
    if any(value not in ("ACCEPTED", "PASS") for value in details.values()):
        raise ValueError("CASE_NOT_ACCEPTED")
    # A count is not an identity: without a pinned exact-set digest, any other
    # 291-case set would satisfy this success payload.  The approved union
    # digest comes from the phase contract; a null/absent/format-broken pin is a
    # refusal, not "no opinion" (F08).
    exact_digest = policy.get("full_prequal_case_set_sha256")
    if not isinstance(exact_digest, str) or not HEX64.match(exact_digest):
        raise ValueError("CASE_SET_NOT_PINNED")
    got = hashlib.sha256(
        canonical(sorted(details.keys())).encode("utf-8")
    ).hexdigest()
    if got != exact_digest:
        raise ValueError("CASE_SET_NOT_FROZEN")


def _success_bound(*, subject, scope, run, attempt, manifest_sha256, cases,
                   gate, manifest, policy):
    """A success payload may only be built from an ADMIT gate + manifest."""
    if gate is None or manifest is None:
        raise ValueError("SUCCESS_REQUIRES_GATE_AND_MANIFEST")
    if policy is None:
        raise ValueError("SUCCESS_REQUIRES_TRUSTED_POLICY")
    if (gate.get("verdict") != "ADMIT" or gate.get("releasable") is not True
            or gate.get("subject") != subject):
        raise ValueError("GATE_NOT_ADMIT_FOR_SUBJECT")
    if gate.get("phase") != "PRE_CHECK":
        raise ValueError("GATE_NOT_PRE_CHECK_PHASE")
    if gate.get("kind") not in (None, "RELEASE_GATE_VERDICT"):
        raise ValueError("GATE_KIND_MALFORMED")
    if gate.get("policy_sha256") != policy_digest(policy):
        raise ValueError("GATE_POLICY_MISMATCH")
    _publisher_app(policy)
    ps = manifest.get("product_subject") or {}
    if manifest.get("verdict") != "PASS" or manifest.get("candidate_sha") != subject:
        raise ValueError("MANIFEST_NOT_PASS_FOR_SUBJECT")
    if not (ps.get("required") is True and ps.get("ok") is True
            and ps.get("required_checks_ok") is True):
        raise ValueError("MANIFEST_PRODUCT_SUBJECT_NOT_OK")
    if str(manifest.get("run_id")) != str(run) or str(manifest.get("run_attempt")) != str(attempt):
        raise ValueError("MANIFEST_RUN_ATTEMPT_MISMATCH")
    if manifest.get("scope") != scope:
        raise ValueError("MANIFEST_SCOPE_MISMATCH")
    if len(ps.get("case_details") or {}) != int(cases):
        raise ValueError("MANIFEST_CASE_COUNT_MISMATCH")
    if not isinstance(manifest_sha256, str) or not HEX64.match(manifest_sha256):
        raise ValueError("MANIFEST_DIGEST_MALFORMED")
    _require_full_prequal(policy=policy, scope=scope, cases=cases, manifest=manifest)


def build_payload(*, subject, scope, run, attempt, manifest_sha256, cases,
                  verdict, repo="shw097-team/PA-ASES", gate=None, manifest=None,
                  policy=None):
    if verdict == "PASS":
        _success_bound(subject=subject, scope=scope, run=run, attempt=attempt,
                       manifest_sha256=manifest_sha256, cases=cases,
                       gate=gate, manifest=manifest, policy=policy)
    ok = verdict == "PASS"
    external = {"repo": repo, "subject": subject, "scope": scope,
                "run": int(run), "attempt": int(attempt),
                "manifest_sha256": manifest_sha256, "cases": int(cases),
                "verdict": verdict}
    if isinstance(policy, dict):
        external["policy_sha256"] = policy_digest(policy)
        app = policy.get("publisher_app_id")
        if isinstance(app, int) and not isinstance(app, bool):
            external["publisher_app_id"] = app
    return {
        "name": NAME,
        "head_sha": subject,
        "status": "completed",
        "conclusion": "success" if ok else "failure",
        "external_id": canonical(external),
        "output": {
            "title": f"PA-ASES qualified: {scope}",
            "summary": (f"subject {subject[:12]} · run {run}/{attempt} · "
                        f"{cases} cases · manifest {manifest_sha256[:12]}"),
        },
    }


def verify_check(check, *, subject, scope=None, app_id=None,
                 manifest_sha256=None, repo=None, run=None, attempt=None,
                 expected_cases=None) -> dict:
    problems = []
    if check.get("name") != NAME:
        problems.append("NAME_MISMATCH")
    if check.get("head_sha") != subject:
        problems.append("SUBJECT_MISMATCH")
    if not isinstance(app_id, int) or isinstance(app_id, bool) or app_id <= 0:
        problems.append("APP_NOT_PINNED")
    elif app_id == ACTIONS_APP_ID:
        problems.append("APP_IS_ACTIONS")
    if (check.get("app") or {}).get("id") != app_id:
        problems.append("APP_NOT_TRUSTED")
    if check.get("status") != "completed":
        problems.append("NOT_COMPLETED")
    if check.get("conclusion") != "success":
        problems.append("NOT_SUCCESS")
    try:
        ext = json.loads(check.get("external_id") or "")
    except Exception:
        problems.append("EXTERNAL_ID_UNPARSEABLE")
        ext = {}
    for key in ("repo", "subject", "scope", "run", "attempt", "manifest_sha256",
                "cases", "verdict"):
        if key not in ext:
            problems.append(f"EXTERNAL_MISSING:{key}")
    if repo is not None and ext.get("repo") != repo:
        problems.append("REPO_MISMATCH")
    if ext.get("subject") != subject:
        problems.append("EXTERNAL_SUBJECT_MISMATCH")
    if run is not None and str(ext.get("run")) != str(run):
        problems.append("RUN_MISMATCH")
    if attempt is not None and str(ext.get("attempt")) != str(attempt):
        problems.append("ATTEMPT_MISMATCH")
    if scope is not None and ext.get("scope") != scope:
        problems.append("SCOPE_MISMATCH")
    if manifest_sha256 is not None and ext.get("manifest_sha256") != manifest_sha256:
        problems.append("MANIFEST_MISMATCH")
    if expected_cases is not None:
        if not isinstance(expected_cases, int) or isinstance(expected_cases, bool) \
                or expected_cases <= 0:
            problems.append("CASE_COUNT_MALFORMED")
        elif str(ext.get("cases")) != str(expected_cases):
            problems.append("CASE_COUNT_MISMATCH")
    if ext.get("verdict") != "PASS":
        problems.append("EXTERNAL_VERDICT_NOT_PASS")
    return {"ok": not problems, "problems": problems, "external": ext}


def verify_required(ruleset, checks, *, subject, scope=None,
                    manifest_sha256=None, repo=None, run=None, attempt=None,
                    app_id=None, cases=None) -> dict:
    problems = []
    # Every field of the payload is part of what "the required check is
    # satisfied" means.  An omitted comparison is not a pass: before this, a
    # thin 226-case success from another repo/run verified as ok merely
    # because the caller left the flags off.
    if scope is None:
        problems.append("SCOPE_NOT_CHECKED")
    if cases is None:
        problems.append("CASE_COUNT_NOT_CHECKED")
    for name, value in (("repo", repo), ("run", run), ("attempt", attempt),
                        ("manifest_sha256", manifest_sha256)):
        if value is None:
            problems.append(f"{name.upper()}_NOT_CHECKED")
    rules = ruleset.get("rules") or []
    required = None
    for rule in rules:
        if rule.get("type") == "required_status_checks":
            required = rule.get("parameters") or {}
    if required is None:
        problems.append("RULESET_MISSING_REQUIRED_CHECK")
        entries = []
    else:
        entries = required.get("required_status_checks") or []
    match = next((e for e in entries if e.get("context") == NAME), None)
    if not isinstance(app_id, int) or isinstance(app_id, bool) or app_id <= 0:
        problems.append("REQUIRED_APP_NOT_PINNED")
    elif app_id == ACTIONS_APP_ID:
        problems.append("APP_IS_ACTIONS")
    if match is None:
        problems.append("CONTEXT_NOT_REQUIRED")
    elif match.get("integration_id") != app_id:
        problems.append("REQUIRED_APP_MISMATCH")
    named = [c for c in checks if c.get("name") == NAME]
    if not named:
        problems.append("NO_QUALIFIED_CHECK")
    else:
        # A newer failure must supersede an older success.  GitHub returns check
        # runs newest-first, but do not rely on listing order.
        ordered = sorted(named, key=lambda c: (
            int(c.get("id") or 0), str(c.get("completed_at") or "")), reverse=True)
        latest = ordered[0]
        verified = verify_check(latest, subject=subject, scope=scope,
                                manifest_sha256=manifest_sha256, repo=repo,
                                run=run, attempt=attempt, app_id=app_id,
                                expected_cases=cases)
        if not verified["ok"]:
            problems.extend(verified["problems"])
            problems.append("LATEST_QUALIFIED_NOT_SUCCESS")
    return {"ok": not problems, "problems": sorted(set(problems)),
            "required_entry": match, "checked": len(named)}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--subject", required=True)
    b.add_argument("--scope", required=True)
    b.add_argument("--run", required=True)
    b.add_argument("--attempt", required=True)
    b.add_argument("--manifest-sha256", default="")
    b.add_argument("--cases", required=True)
    b.add_argument("--verdict", required=True)
    b.add_argument("--gate")
    b.add_argument("--manifest")
    b.add_argument("--policy", required=True)
    b.add_argument("--out", default="check.json")
    v = sub.add_parser("verify")
    v.add_argument("--check", required=True)
    v.add_argument("--ruleset", required=True)
    v.add_argument("--subject", required=True)
    v.add_argument("--app-id", type=int, required=True)
    # All of these are required: a "verification" that skips them is not one.
    v.add_argument("--scope", required=True)
    v.add_argument("--cases", type=int, required=True)
    v.add_argument("--manifest-sha256", required=True)
    v.add_argument("--repo", required=True)
    v.add_argument("--run", required=True)
    v.add_argument("--attempt", required=True)
    v.add_argument("--out", default="verify.json")
    args = ap.parse_args()
    if args.cmd == "build":
        gate = json.loads(Path(args.gate).read_text(encoding="utf-8")) if args.gate else None
        policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
        manifest_bytes = Path(args.manifest).read_bytes() if args.manifest else None
        manifest = json.loads(manifest_bytes) if manifest_bytes is not None else None
        if args.verdict == "PASS":
            if gate is None or manifest is None:
                print("REFUSED SUCCESS_REQUIRES_GATE_AND_MANIFEST")
                return 2
            computed = hashlib.sha256(manifest_bytes).hexdigest()
            if args.manifest_sha256 and args.manifest_sha256 != computed:
                print("REFUSED MANIFEST_DIGEST_MISMATCH")
                return 2
            args.manifest_sha256 = computed
        try:
            out = build_payload(subject=args.subject, scope=args.scope, run=args.run,
                                attempt=args.attempt,
                                manifest_sha256=args.manifest_sha256,
                                cases=args.cases, verdict=args.verdict,
                                gate=gate, manifest=manifest, policy=policy)
        except ValueError as exc:
            print("REFUSED", str(exc))
            return 2
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8", newline="\n")
        print("built", out["name"], out["conclusion"])
        return 0
    check = json.loads(Path(args.check).read_text(encoding="utf-8"))
    ruleset = json.loads(Path(args.ruleset).read_text(encoding="utf-8"))
    out = verify_required(ruleset, [check], subject=args.subject,
                          scope=args.scope,
                          manifest_sha256=args.manifest_sha256,
                          repo=args.repo,
                          run=args.run,
                          attempt=args.attempt,
                          app_id=args.app_id,
                          cases=args.cases)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(json.dumps({"ok": out["ok"], "problems": out["problems"]}))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
