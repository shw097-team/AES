#!/usr/bin/env python3
"""Build a main-ruleset proposal from the *live* ruleset without weakening it.

The output preserves every live parameter (including
``require_extra_approval_for_unattributed_changes``), then adds the dedicated
publisher App as the only ``pa-ase/qualified`` source.  GitHub Actions (15368)
is refused.

  python make_ruleset_proposal.py --live LIVE-RULESET.json --app-id <id> \
         --out W1-REQUIRED-CHECK-PROPOSAL.json
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

CHECK_NAME = "pa-ase/qualified"
ACTIONS_APP_ID = 15368
REQUIRED = ("deletion", "non_fast_forward", "pull_request")


def build(live: dict, app_id: int) -> dict:
    if not isinstance(app_id, int) or isinstance(app_id, bool) or app_id <= 0:
        raise ValueError("APP_ID_NOT_PINNED")
    if app_id == ACTIONS_APP_ID:
        raise ValueError("APP_ID_IS_ACTIONS")
    rules = copy.deepcopy(live.get("rules") or [])
    by_type = {str(r.get("type")): r for r in rules if isinstance(r, dict)}
    missing = [kind for kind in REQUIRED if kind not in by_type]
    if missing:
        raise ValueError("LIVE_RULES_MISSING:" + ",".join(missing))
    entry = by_type.get("required_status_checks")
    if entry is None:
        entry = {"type": "required_status_checks", "parameters": {}}
        rules.append(entry)
    params = entry.setdefault("parameters", {})
    params["strict_required_status_checks_policy"] = True
    checks = params.setdefault("required_status_checks", [])
    checks[:] = [c for c in checks
                 if isinstance(c, dict) and c.get("context") != CHECK_NAME]
    checks.append({"context": CHECK_NAME, "integration_id": app_id})
    includes = (((live.get("conditions") or {}).get("ref_name") or {})
                .get("include") or [])
    if not includes:
        includes = ["~DEFAULT_BRANCH"]
    return {
        "name": "PA-ASES protected main + qualified",
        "target": "branch",
        "enforcement": "active",
        "bypass_actors": [],
        "conditions": {"ref_name": {"include": includes,
                                    "exclude": (((live.get("conditions") or {})
                                                 .get("ref_name") or {})
                                                .get("exclude") or [])}},
        "rules": rules,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--app-id", type=int, required=True)
    ap.add_argument("--out", default="W1-REQUIRED-CHECK-PROPOSAL.json")
    args = ap.parse_args(argv)
    live = json.loads(Path(args.live).read_text(encoding="utf-8"))
    proposal = build(live, args.app_id)
    Path(args.out).write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print("built", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
