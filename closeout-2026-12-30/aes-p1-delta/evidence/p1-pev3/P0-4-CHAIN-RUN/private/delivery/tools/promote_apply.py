#!/usr/bin/env python3
"""Promotion executor matching the live ruleset: PR-only, fast-forward, tree-checked.

The main branch is protected by a pull_request rule (no required status checks
configured).  Therefore a direct ref update is rejected; promotion must open a
pull request from the candidate branch and merge it.  This tool refuses unless
every live condition matches the record.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from promote_safe import _policy_digest, verify  # noqa: E402


def apply(record: dict, client, now: str | None = None,
          release_gate: dict | None = None, require_release_gate: bool = True,
          policy: dict | None = None, policy_pin: str = "") -> dict:
    if require_release_gate:
        if not policy_pin:
            return {"verdict": "REFUSED", "stage": "verify",
                    "reasons": ["POLICY_PIN_MISSING"]}
        if not isinstance(policy, dict) or policy_pin != _policy_digest(policy):
            return {"verdict": "REFUSED", "stage": "verify",
                    "reasons": ["POLICY_PIN_MISMATCH"]}
    decision = verify(record, release_gate, require_release_gate, policy=policy)
    if decision["verdict"] != "GO":
        return {"verdict": "REFUSED", "stage": "verify", "reasons": decision["reasons"]}

    candidate = record["candidate_sha"]
    branch = record.get("branch")
    expected_tree = record.get("expected_tree")
    if not branch or not expected_tree:
        return {"verdict": "REFUSED", "stage": "record", "reasons": ["MISSING_BRANCH_OR_TREE"]}

    live_main = client.get_ref("main")
    if live_main != record["main"]["current_sha"]:
        return {"verdict": "REFUSED", "stage": "live_main", "reasons": ["LIVE_MAIN_MOVED"]}

    ruleset = client.get_ruleset(record["ruleset"]["id"])
    if ruleset.get("enforcement") != "active":
        return {"verdict": "REFUSED", "stage": "ruleset", "reasons": ["RULESET_NOT_ACTIVE_LIVE"]}
    if ruleset.get("bypass_actors"):
        return {"verdict": "REFUSED", "stage": "ruleset", "reasons": ["BYPASS_ACTORS_PRESENT_LIVE"]}
    rule_types = [r.get("type") for r in ruleset.get("rules", [])]
    if "pull_request" not in rule_types:
        return {"verdict": "REFUSED", "stage": "ruleset", "reasons": ["PR_RULE_NOT_FOUND_LIVE"]}
    if ruleset.get("id") != record["ruleset"].get("id"):
        return {"verdict": "REFUSED", "stage": "ruleset", "reasons": ["RULESET_ID_MISMATCH_LIVE"]}
    conditions = ((ruleset.get("conditions") or {}).get("ref_name") or {})
    includes = conditions.get("include") or []
    excludes = conditions.get("exclude") or []
    applies_to_main = ("refs/heads/main" in includes or "~DEFAULT_BRANCH" in includes) \
        and "refs/heads/main" not in excludes
    if ruleset.get("target") not in (None, "branch") or not applies_to_main:
        return {"verdict": "REFUSED", "stage": "ruleset",
                "reasons": ["RULESET_NOT_APPLICABLE_TO_MAIN"]}

    # The required check must be both enforced by a live required_status_checks
    # rule and actually reported success on the exact candidate by the pinned
    # app.  A record that only claims "trusted" is not evidence.
    required = record.get("required_check") or {}
    app_id = required.get("app_id")
    if not isinstance(app_id, int):
        return {"verdict": "REFUSED", "stage": "record",
                "reasons": ["REQUIRED_CHECK_APP_NOT_PINNED"]}
    rule = next((r for r in ruleset.get("rules", [])
                 if r.get("type") == "required_status_checks"), None)
    params = (rule or {}).get("parameters") or {}
    checks = params.get("required_status_checks") or []
    enforced = [c for c in checks
                if c.get("context") == required.get("name")
                and c.get("integration_id") == app_id]
    if not enforced:
        return {"verdict": "REFUSED", "stage": "ruleset",
                "reasons": ["REQUIRED_CHECK_RULE_NOT_ENFORCED_LIVE"]}
    runs = client.get_check_runs(candidate)
    matching = [r for r in runs
                if r.get("name") == required.get("name")
                and r.get("head_sha") == candidate
                and (r.get("app") or {}).get("id") == app_id]
    if not matching:
        return {"verdict": "REFUSED", "stage": "required_check",
                "reasons": ["LIVE_REQUIRED_CHECK_MISSING"]}
    # Only the newest run for this name/app/subject may decide the gate.  An
    # older success must never mask a newer failure, and list order from the
    # API is not a semantic guarantee.
    latest = max(matching, key=lambda r: (r.get("id") or 0,
                                          str(r.get("started_at") or "")))
    if latest.get("status") != "completed" or latest.get("conclusion") != "success":
        return {"verdict": "REFUSED", "stage": "required_check",
                "reasons": ["LIVE_REQUIRED_CHECK_NOT_SUCCESS"]}
    full_cases = (policy or {}).get("full_prequal_cases")
    try:
        ext = json.loads(latest.get("external_id") or "")
    except Exception:
        ext = {}
    if not (ext.get("subject") == candidate
            and ext.get("scope") == record.get("approved_scope")
            and ext.get("verdict") == "PASS"
            and isinstance(full_cases, int)
            and int(ext.get("cases") or -1) == full_cases):
        return {"verdict": "REFUSED", "stage": "required_check",
                "reasons": ["LIVE_REQUIRED_CHECK_NOT_BOUND"]}
    # The check must belong to the run/attempt the record names, not just to
    # the same commit: an older green run is stale evidence.
    if record.get("run_id") is None or str(ext.get("run")) != str(record.get("run_id")):
        return {"verdict": "REFUSED", "stage": "required_check",
                "reasons": ["LIVE_REQUIRED_CHECK_STALE_RUN"]}
    if record.get("attempt") is None or str(ext.get("attempt")) != str(record.get("attempt")):
        return {"verdict": "REFUSED", "stage": "required_check",
                "reasons": ["LIVE_REQUIRED_CHECK_STALE_ATTEMPT"]}

    if not client.is_ancestor(live_main, candidate):
        return {"verdict": "REFUSED", "stage": "ancestry", "reasons": ["NOT_FAST_FORWARD"]}
    if client.get_tree(candidate) != expected_tree:
        return {"verdict": "REFUSED", "stage": "candidate_tree",
                "reasons": ["CANDIDATE_TREE_MISMATCH"]}

    pr_number = client.find_pr(branch, "main")
    created = False
    if pr_number is None:
        pr_number = client.create_pr(branch, "main", f"Promote {candidate[:12]} (qualified {record['run_id']})")
        created = True
    pr = client.get_pr(pr_number)
    if pr.get("head_sha") != candidate:
        return {"verdict": "REFUSED", "stage": "pr_head", "reasons": ["PR_HEAD_MISMATCH"],
                "pr": pr_number, "head": pr.get("head_sha")}
    if pr.get("base") != "main":
        return {"verdict": "REFUSED", "stage": "pr_base",
                "reasons": ["PR_BASE_NOT_MAIN"], "pr": pr_number,
                "base": pr.get("base")}
    if pr.get("mergeable") is False:
        return {"verdict": "REFUSED", "stage": "pr_state", "reasons": ["PR_NOT_MERGEABLE"], "pr": pr_number}

    try:
        merged_sha = client.merge_pr(pr_number, method="merge", expected_head=candidate)
    except Exception as exc:  # pragma: no cover
        # The request may have landed before the response was lost.  This is
        # not "not applied": the operator must reconcile before any retry.
        return {"verdict": "UNKNOWN", "stage": "merge", "effect": "UNKNOWN",
                "reasons": [f"MERGE_RESULT_UNKNOWN:{exc}"], "pr": pr_number}

    try:
        new_main = client.get_ref("main")
    except Exception as exc:  # pragma: no cover
        return {"verdict": "UNKNOWN", "stage": "readback", "effect": "UNKNOWN",
                "reasons": [f"READBACK_FAILED:{exc}"], "pr": pr_number,
                "merge_commit": merged_sha}
    if new_main != merged_sha:
        return {"verdict": "REFUSED", "stage": "readback",
                "effect": "APPLIED_UNEXPECTED_HEAD",
                "mutation_landed": True,
                "reasons": ["MAIN_NOT_MERGE_COMMIT"],
                "expected": merged_sha, "actual": new_main}
    try:
        actual_tree = client.get_tree(new_main)
    except Exception as exc:  # pragma: no cover
        return {"verdict": "UNKNOWN", "stage": "tree", "effect": "APPLIED_UNVERIFIED",
                "mutation_landed": True,
                "reasons": [f"TREE_READBACK_FAILED:{exc}"],
                "merge_commit": merged_sha}
    if actual_tree != expected_tree:
        return {"verdict": "REFUSED", "stage": "tree",
                "effect": "APPLIED_TREE_MISMATCH", "reasons": ["TREE_MISMATCH"],
                "mutation_landed": True,
                "expected": expected_tree, "actual": actual_tree}
    return {
        "schema_version": 1,
        "kind": "PROMOTE_APPLY_RECEIPT",
        "verdict": "APPLIED",
        "effect": "APPLIED",
        "strategy": "pull_request_merge",
        "pr": pr_number,
        "pr_created": created,
        "mutation_landed": True,
        "old_main": live_main,
        "old_main_source": "pre_merge_read",
        "merge_commit": merged_sha,
        "tree": expected_tree,
        "run_id": record.get("run_id"),
        "attempt": record.get("attempt"),
        "scope": (record.get("qualification") or {}).get("scope"),
        "applied_at": now or dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec="seconds"),
        "no_protection_stop": True,
        "forced": False,
    }


class GitHubClient:
    def __init__(self, repo: str, token: str):
        self._repo = repo
        self._token = token

    def _call(self, method: str, path: str, body: dict | None = None):
        import urllib.request

        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            f"https://api.github.com{path}", data=data, method=method,
            headers={"Authorization": f"token {self._token}",
                     "Accept": "application/vnd.github+json",
                     "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
        return json.loads(raw) if raw else {}

    def get_ref(self, ref: str) -> str:
        return self._call("GET", f"/repos/{self._repo}/git/ref/heads/{ref}")["object"]["sha"]

    def get_ruleset(self, ruleset_id) -> dict:
        return self._call("GET", f"/repos/{self._repo}/rulesets/{ruleset_id}")

    def get_check_runs(self, sha: str) -> list:
        data = self._call("GET", f"/repos/{self._repo}/commits/{sha}/check-runs")
        return data.get("check_runs") or []

    def is_ancestor(self, base: str, head: str) -> bool:
        return self._call("GET", f"/repos/{self._repo}/compare/{base}...{head}").get("status") in ("ahead", "identical")

    def find_pr(self, head: str, base: str):
        items = self._call("GET", f"/repos/{self._repo}/pulls?state=open&head=shw097-team:{head}&base={base}")
        return items[0]["number"] if items else None

    def create_pr(self, head: str, base: str, title: str) -> int:
        return self._call("POST", f"/repos/{self._repo}/pulls",
                          {"head": head, "base": base, "title": title})["number"]

    def get_pr(self, number: int) -> dict:
        pr = self._call("GET", f"/repos/{self._repo}/pulls/{number}")
        return {"head_sha": pr["head"]["sha"],
                "base": (pr.get("base") or {}).get("ref"),
                "mergeable": pr.get("mergeable"), "state": pr.get("state")}

    def merge_pr(self, number: int, method: str, expected_head: str) -> str:
        res = self._call("PUT", f"/repos/{self._repo}/pulls/{number}/merge",
                         {"merge_method": method, "sha": expected_head})
        return res["sha"]

    def get_tree(self, sha: str) -> str:
        return self._call("GET", f"/repos/{self._repo}/commits/{sha}")["commit"]["tree"]["sha"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--release-gate")
    ap.add_argument("--policy", required=True)
    ap.add_argument("--planning", action="store_true",
                    help="non-formal plan check; never applies")
    ap.add_argument("--repo", default="")
    ap.add_argument("--token-env", default="PA_ASES_ADMIN_TOKEN")
    args = ap.parse_args()
    record = json.loads(Path(args.record).read_text(encoding="utf-8"))
    token = os.environ.get(args.token_env, "")
    if not token or not args.repo:
        Path(args.out).write_text(json.dumps(
            {"verdict": "REFUSED", "stage": "environment", "reasons": ["MISSING_TOKEN_OR_REPO"]},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("REFUSED MISSING_TOKEN_OR_REPO")
        return 1
    gate = (json.loads(Path(args.release_gate).read_text(encoding="utf-8"))
            if args.release_gate else None)
    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    policy_pin = os.environ.get("PAASES_POLICY_SHA256", "")
    if args.planning:
        Path(args.out).write_text(json.dumps(
            {"verdict": "REFUSED", "stage": "planning",
             "reasons": ["PLANNING_MODE_NEVER_APPLIES"]},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("REFUSED PLANNING_MODE_NEVER_APPLIES")
        return 1
    result = apply(record, GitHubClient(args.repo, token), release_gate=gate,
                   require_release_gate=True, policy=policy, policy_pin=policy_pin)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(result["verdict"], result.get("stage", ""), result.get("reasons", []))
    return 0 if result["verdict"] == "APPLIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
