#!/usr/bin/env python3
"""Non-force push AES main using the authorized credential in memory, then record readback."""
from __future__ import annotations

import base64
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
AES = WS / "AES"
RUN = WS / "research/aes-ambp-r21-fullstack-upgrade-2026-12-27"
CRED = WS.parent / "API KEY" / "GITHUB-REPO_SHW097-4.txt"


def run(args: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=str(AES), env=env, text=True, capture_output=True)


def main() -> int:
    token = CRED.read_text(encoding="utf-8").strip()
    if not token or any(ch.isspace() for ch in token):
        raise SystemExit("credential format unsupported")
    auth = "Authorization: basic " + base64.b64encode(
        ("x-access-token:" + token).encode("utf-8")
    ).decode("ascii")
    env = os.environ.copy()
    env["GIT_CONFIG_COUNT"] = "1"
    env["GIT_CONFIG_KEY_0"] = "http.https://github.com/.extraheader"
    env["GIT_CONFIG_VALUE_0"] = auth
    env["GIT_TERMINAL_PROMPT"] = "0"
    push = run(["git", "push", "origin", "HEAD:main"], env=env)
    if push.returncode != 0:
        # Never echo env/credential; git stderr normally only has refs/status.
        err = (push.stderr or push.stdout)
        err = err.replace(token, "<REDACTED>")
        print(json.dumps({"ok": False, "stage": "push", "returncode": push.returncode,
                          "output": err[-1500:]}, ensure_ascii=False, indent=2))
        return 1
    ls = run(["git", "ls-remote", "origin", "refs/heads/main"], env=env)
    if ls.returncode != 0:
        print(json.dumps({"ok": False, "stage": "ls-remote", "output": (ls.stderr or "")[-500:]},
                         ensure_ascii=False))
        return 1
    remote_head = ""
    for line in ls.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "refs/heads/main":
            remote_head = parts[0]
            break
    local_head = run(["git", "rev-parse", "HEAD"]).stdout.strip()
    local_tree = run(["git", "rev-parse", "HEAD^{tree}"]).stdout.strip()
    status = run(["git", "status", "--porcelain"]).stdout.strip()
    rb = {
        "schema_version": 1, "kind": "AES_R21_GITHUB_REMOTE_READBACK",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repository": "https://github.com/shw097-team/AES.git",
        "branch": "main", "non_force": True,
        "local_head": local_head, "local_tree": local_tree,
        "remote_head": remote_head,
        "head_match": bool(remote_head) and remote_head == local_head,
        "worktree_clean_before_readback": status == "",
        "push_stdout": push.stdout[-1000:], "push_stderr": push.stderr[-1000:],
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "credential_value_never_logged": True,
    }
    out = RUN / "delivery/remote-readback.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rb, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps({k: rb[k] for k in ("branch", "local_head", "remote_head",
                                         "head_match", "worktree_clean_before_readback")},
                     ensure_ascii=False, indent=2))
    return 0 if rb["head_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
