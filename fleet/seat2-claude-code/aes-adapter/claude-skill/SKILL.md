---
name: aes-thin-adapter
description: Read-only access to the pinned stable AES 1.1.2 mount for Seat 2 (Claude Code). Use only to verify, query version, or run doctor through the seat-local thin adapter.
---

# AES Thin Adapter (Seat 2 / Claude Code, read-only)

Use this skill only to call the seat-local thin adapter for the stable AES 1.1.2 mount.
Do not call `aes_cli.py` directly and do not run any AES command that mutates state.

## Allowed commands

Run from the seat root `fleet/seat2-claude-code/` (relative path `aes-adapter/aes_thin_adapter.py`):

```bash
python -B aes-adapter/aes_thin_adapter.py verify    # recompute 4 pinned tree hashes; fail closed
python -B aes-adapter/aes_thin_adapter.py version   # verify pins, then AES `version`
python -B aes-adapter/aes_thin_adapter.py doctor    # verify pins, then AES `doctor` on the mount
```

That is the whole allowed surface: `verify`, `version`, `doctor` only.
`run` exists for an allowlisted read-only-ish passthrough (`version`, `doctor`,
`profile`, `policy`, `intent-verify`, `handoff-verify`, `host-probe`) and must not
be used to reach mutating AES commands; they are rejected with exit 2.

## Rules

- Stable-only: the adapter reads only `mount/aes-stable-1.1.2/` and its pins in
  `aes-adapter/pins.json` (sealed bundle `AES/gpt-upgrade-2026-12-26-v112`).
- Never use the global Codex plugin cache (`C:\Users\user\.codex\plugins\cache`)
  as a runtime source; it has drifted and is read-only observation only.
- Never use candidate/r23 builds (`AES/release/aes-1.1.2-r23-20261227-plugin.zip`).
- Read-only mount: do not edit, add, delete, or extract anything under
  `mount/aes-stable-1.1.2/`, and do not write `__pycache__` into it. The adapter
  re-hashes the mount after every CLI call and fails if it changed.
- If `verify` fails (non-zero exit, `"ok": false`), stop and report the mismatch;
  do not work around it.
- Outputs are `TEST_ENV_ONLY`; `host_authenticity_verified` is always `false`.
