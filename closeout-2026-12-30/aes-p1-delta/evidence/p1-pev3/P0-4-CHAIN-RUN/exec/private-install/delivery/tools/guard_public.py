#!/usr/bin/env python3
"""Public/Maker postcondition guard (R20).

The R19 guard required ``PAASES_ADMIN_TOKEN`` even for checks that are readable
from the public repository, which forced the Maker to hold an admin secret and
collided with the Owner's separation rule.  This guard performs the same
fail-closed checks with an unauthenticated (or Maker-scoped) read:

  * the ruleset is ``active`` on ``refs/heads/trust-root`` and still carries
    deletion / non-fast-forward / update rules;
  * the protected ref commits to the expected SHA;
  * when a run id is given: completed, success, expected event/name/path,
    head SHA equals the protected SHA and (optionally) the expected attempt.

  python guard_public.py --repo owner/name --expect-sha <40hex> \
         [--run <id>] [--expect-attempt N] [--ruleset 28907936] \
         [--token-env PAASES_MAKER_TOKEN] [--out GUARD.json]

Exit 1 on any mismatch.  Read-only; never writes to GitHub.
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path


def fetch(path, token=""):
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "pa-ases-guard-public"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def evaluate(ruleset, head_sha, run=None, *, expect_sha, ruleset_id,
             expect_attempt=None, expect_event=None, expect_name=None,
             expect_path=None):
    checks = {}
    rules = {str(r.get("type")) for r in (ruleset.get("rules") or [])}
    includes = (((ruleset.get("conditions") or {}).get("ref_name") or {})
                .get("include") or [])
    checks["ruleset_id"] = ruleset.get("id") == int(ruleset_id)
    checks["ruleset_active"] = ruleset.get("enforcement") == "active"
    checks["rules_present"] = {"deletion", "non_fast_forward", "update"} <= rules
    checks["covers_trust_root"] = "refs/heads/trust-root" in includes
    checks["no_bypass"] = not ruleset.get("bypass_actors")
    checks["ref_sha"] = head_sha == expect_sha
    detail = {"ruleset": {"id": ruleset.get("id"),
                          "enforcement": ruleset.get("enforcement"),
                          "rules": sorted(rules), "include": includes,
                          "bypass_actors": ruleset.get("bypass_actors") or []},
              "head_sha": head_sha, "expect_sha": expect_sha}
    if run is not None:
        detail["run"] = {"id": run.get("id"), "attempt": run.get("run_attempt"),
                         "event": run.get("event"), "name": run.get("name"),
                         "status": run.get("status"),
                         "conclusion": run.get("conclusion"),
                         "head_sha": run.get("head_sha"),
                         "head_branch": run.get("head_branch"),
                         "path": run.get("path")}
        checks["run_completed"] = run.get("status") == "completed"
        checks["run_success"] = run.get("conclusion") == "success"
        checks["run_head_is_protected"] = run.get("head_sha") == expect_sha
        checks["run_attempt"] = (expect_attempt is None
                                 or run.get("run_attempt") == expect_attempt)
        if expect_event:
            checks["run_event"] = run.get("event") == expect_event
        if expect_name:
            checks["run_name"] = run.get("name") == expect_name
        if expect_path:
            checks["run_path"] = run.get("path") == expect_path
    ok = all(checks.values())
    return {"schema_version": 1, "kind": "PROMOTION_GUARD_PUBLIC",
            "checks": checks, "detail": detail,
            "verdict": "PASS" if ok else "FAIL"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--expect-sha", required=True)
    ap.add_argument("--run", type=int, default=0)
    ap.add_argument("--expect-attempt", type=int, default=None)
    ap.add_argument("--ruleset", default="28907936")
    ap.add_argument("--expect-event", default="workflow_dispatch")
    ap.add_argument("--expect-name", default="protected-qualification")
    ap.add_argument("--expect-path", default=".github/workflows/qualification.yml")
    ap.add_argument("--token-env", default="")
    ap.add_argument("--out", default="GUARD.json")
    args = ap.parse_args()

    token = os.environ.get(args.token_env, "") if args.token_env else ""
    ruleset = fetch(f"/repos/{args.repo}/rulesets/{args.ruleset}", token)
    head = fetch(f"/repos/{args.repo}/commits/trust-root", token).get("sha")
    run = fetch(f"/repos/{args.repo}/actions/runs/{args.run}", token) if args.run else None
    out = evaluate(ruleset, head, run, expect_sha=args.expect_sha,
                   ruleset_id=args.ruleset, expect_attempt=args.expect_attempt,
                   expect_event=args.expect_event, expect_name=args.expect_name,
                   expect_path=args.expect_path)
    out["repo"] = args.repo
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": out["verdict"], "checks": out["checks"]}))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
