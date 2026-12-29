#!/usr/bin/env python3
"""Validate a protected-main ruleset proposal before an isolated authority applies it."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REQUIRED_RULES = {"deletion", "non_fast_forward", "pull_request",
                  "required_status_checks"}
CHECK_NAME = "pa-ase/qualified"
ACTIONS_APP_ID = 15368
PR_BOOLEANS = (
    "require_extra_approval_for_unattributed_changes",
    "dismiss_stale_reviews_on_push",
    "require_code_owner_review",
    "require_last_push_approval",
    "required_review_thread_resolution",
)


def _downgrades(live_rule: dict, proposal_rule: dict) -> list[str]:
    """Return every semantic weakening of one live rule, fail-closed."""
    kind = str(live_rule.get("type"))
    live = live_rule.get("parameters") or {}
    prop = proposal_rule.get("parameters") or {}
    out: list[str] = []
    if kind == "pull_request":
        for key in PR_BOOLEANS:
            if live.get(key) is True and prop.get(key) is not True:
                out.append(f"{kind}.{key}")
        live_count = live.get("required_approving_review_count")
        prop_count = prop.get("required_approving_review_count")
        if isinstance(live_count, int) and (
                not isinstance(prop_count, int) or prop_count < live_count):
            out.append(f"{kind}.required_approving_review_count")
        live_methods = set(live.get("allowed_merge_methods") or [])
        if live_methods and not live_methods <= set(prop.get("allowed_merge_methods") or []):
            out.append(f"{kind}.allowed_merge_methods")
    elif kind == "required_status_checks":
        if live.get("strict_required_status_checks_policy") is True \
                and prop.get("strict_required_status_checks_policy") is not True:
            out.append(f"{kind}.strict_required_status_checks_policy")
        live_entries = {
            (e.get("context"), e.get("integration_id"))
            for e in (live.get("required_status_checks") or [])
            if isinstance(e, dict)
        }
        prop_entries = {
            (e.get("context"), e.get("integration_id"))
            for e in (prop.get("required_status_checks") or [])
            if isinstance(e, dict)
        }
        if live_entries - prop_entries:
            out.append(f"{kind}.required_status_checks")
    return out


def evaluate(proposal: dict, live: dict | None = None,
             app_id: int | None = None) -> dict:
    problems: list[str] = []
    if not isinstance(app_id, int) or isinstance(app_id, bool) or app_id <= 0:
        problems.append("APP_ID_NOT_PINNED")
    elif app_id == ACTIONS_APP_ID:
        problems.append("APP_ID_IS_ACTIONS")
    rules = {str(r.get("type")): r for r in (proposal.get("rules") or [])
             if isinstance(r, dict)}
    if proposal.get("target") != "branch":
        problems.append("TARGET_NOT_BRANCH")
    if proposal.get("enforcement") != "active":
        problems.append("NOT_ACTIVE")
    if proposal.get("bypass_actors"):
        problems.append("BYPASS_ACTORS_PRESENT")
    includes = (((proposal.get("conditions") or {}).get("ref_name") or {})
                .get("include") or [])
    if not ({"~DEFAULT_BRANCH", "refs/heads/main"} & set(includes)):
        problems.append("MAIN_NOT_COVERED")
    missing = sorted(REQUIRED_RULES - set(rules))
    if missing:
        problems.append("MISSING_RULES:" + ",".join(missing))
    check_rule = rules.get("required_status_checks") or {}
    params = check_rule.get("parameters") or {}
    if params.get("strict_required_status_checks_policy") is not True:
        problems.append("STRICT_POLICY_MISSING")
    entries = params.get("required_status_checks") or []
    match = next((e for e in entries if e.get("context") == CHECK_NAME), None)
    if match is None:
        problems.append("QUALIFIED_CHECK_NOT_REQUIRED")
    elif not isinstance(app_id, int) or match.get("integration_id") != app_id:
        problems.append("QUALIFIED_CHECK_APP_MISMATCH")

    if live is None:
        problems.append("LIVE_NOT_CHECKED")
    elif (not isinstance(live, dict) or not isinstance(live.get("rules"), list)
          or not live.get("rules")
          or any(not isinstance(r, dict) or not isinstance(r.get("type"), str)
                 for r in live.get("rules"))):
        # An empty or truncated live dump makes every "no downgrade" comparison
        # vacuous; it used to PASS and still report live_checked=true.
        problems.append("LIVE_UNUSABLE")
    else:
        live_by_type = {str(r.get("type")): r for r in (live.get("rules") or [])
                        if isinstance(r, dict)}
        live_rules = set(live_by_type)
        downgraded = sorted(live_rules - set(rules))
        if downgraded:
            problems.append("DOWNGRADES_LIVE_RULES:" + ",".join(downgraded))
        for kind in sorted(live_rules & set(rules)):
            for weakened in _downgrades(live_by_type[kind], rules[kind]):
                problems.append("DOWNGRADES_LIVE_PARAM:" + weakened)
        live_includes = (((live.get("conditions") or {}).get("ref_name") or {})
                         .get("include") or [])
        lost_refs = sorted(set(live_includes) - set(includes))
        if lost_refs:
            problems.append("DROPS_LIVE_REFS:" + ",".join(lost_refs))
        if live.get("enforcement") == "active" and proposal.get("enforcement") != "active":
            problems.append("DOWNGRADES_ENFORCEMENT")

    return {
        "schema_version": 1,
        "kind": "RULESET_PROPOSAL_CHECK",
        "checks": {
            "active": proposal.get("enforcement") == "active",
            "no_bypass": not proposal.get("bypass_actors"),
            "main_covered": not ("MAIN_NOT_COVERED" in problems),
            "required_rules": not missing,
            "qualified_check": match is not None,
            "strict": params.get("strict_required_status_checks_policy") is True,
            "app_pinned": bool(match and match.get("integration_id") == app_id),
        },
        "required_app_id": app_id,
        "live_checked": live is not None,
        "problems": problems,
        "verdict": "PASS" if not problems else "REFUSE",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--live", required=True)
    parser.add_argument("--app-id", type=int, required=True)
    parser.add_argument("--out", default="RULESET-PROPOSAL-CHECK.json")
    args = parser.parse_args(argv)
    proposal = json.loads(Path(args.proposal).read_text(encoding="utf-8"))
    live = (json.loads(Path(args.live).read_text(encoding="utf-8"))
            if args.live else None)
    result = evaluate(proposal, live, args.app_id)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(result["verdict"], result["problems"])
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
