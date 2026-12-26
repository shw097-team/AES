#!/usr/bin/env python3
"""Run a git command with the authorized token read in memory; never print it."""
from __future__ import annotations

import base64
import os
import subprocess
import sys
from pathlib import Path

TOKEN_PATH = Path(r"C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt")


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: git_auth.py <repo-dir> <git-args...>", file=sys.stderr)
        return 2
    repo = Path(sys.argv[1])
    token = TOKEN_PATH.read_text(encoding="utf-8").strip()
    auth = base64.b64encode(("x-access-token:" + token).encode("utf-8")).decode("ascii")
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_CONFIG_COUNT"] = "1"
    env["GIT_CONFIG_KEY_0"] = "http.extraheader"
    env["GIT_CONFIG_VALUE_0"] = "AUTHORIZATION: basic " + auth
    p = subprocess.run(
        ["git", "-C", str(repo), *sys.argv[2:]],
        env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    # Never echo the credential-bearing environment; git output is safe.
    sys.stdout.write(p.stdout)
    sys.stderr.write(p.stderr)
    return p.returncode


if __name__ == "__main__":
    raise SystemExit(main())
