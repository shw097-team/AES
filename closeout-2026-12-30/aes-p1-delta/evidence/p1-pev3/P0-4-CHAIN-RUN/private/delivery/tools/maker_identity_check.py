"""Fail-closed separation check for the daily Maker credential.

W1 requires the Maker principal to be able to push candidates but not to
administer rulesets, environments or secrets.  GitHub does not expose token
scopes for fine-grained PATs, but it does expose the authenticated login and
the repository ``permissions`` block.  Treat ``admin`` or ``maintain`` as
sufficient evidence that separation is NOT established.

Token is read only from ``PAASES_TOKEN``; it is never printed or written.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request


def evaluate(identity: dict, repo: dict, expected_login: str | None = None) -> dict:
    permissions = repo.get("permissions") or {}
    login = identity.get("login")
    reasons = []
    if permissions.get("admin"):
        reasons.append("REPO_ADMIN")
    if permissions.get("maintain"):
        reasons.append("REPO_MAINTAIN")
    if not permissions.get("push"):
        reasons.append("NO_PUSH")
    if expected_login and login != expected_login:
        reasons.append("LOGIN_MISMATCH")
    return {
        "schema_version": 1,
        "kind": "MAKER-IDENTITY-CHECK",
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime()),
        "login": login,
        "repo": repo.get("full_name"),
        "permissions": {
            key: bool(permissions.get(key))
            for key in ("admin", "maintain", "push", "triage", "pull")
        },
        "expected_login": expected_login,
        "verdict": "MAKER_ISOLATED" if not reasons else "MAKER_NOT_ISOLATED",
        "reasons": reasons,
        "note": "MAKER_ISOLATED only means this credential cannot administer the repo; formal promotion still needs a separate isolated principal.",
    }


def _get(url: str, token: str) -> dict:
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "pa-ases-maker-check",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="check Maker/Maintainer separation")
    parser.add_argument("--repo", default="shw097-team/PA-ASES")
    parser.add_argument("--expect-login")
    parser.add_argument("--out")
    args = parser.parse_args(argv)

    token = os.environ.get("PAASES_TOKEN", "").strip()
    if not token:
        print("MISSING_TOKEN: set PAASES_TOKEN in the environment", file=sys.stderr)
        return 2
    try:
        identity = _get("https://api.github.com/user", token)
        repo = _get(f"https://api.github.com/repos/{args.repo}", token)
    except Exception as exc:  # no token in the message
        print(f"API_ERROR: {type(exc).__name__}", file=sys.stderr)
        return 2

    result = evaluate(identity, repo, args.expect_login)
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
    print(text, end="")
    return 0 if result["verdict"] == "MAKER_ISOLATED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
