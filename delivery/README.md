# CKRS delivery and coexistence evidence (C09)

This directory records the C09 coexistence, independence and PA-ASES dogfood
boundary checks. Raw private logs remain under the workspace `work/raw`
directory and are intentionally not copied into this public projection.

- `coexistence-report.json`: manifest-level CKRS + PA-ASES coexistence readback
  using the actual locally installed PA-ASES marketplace source. Conflict
  fixtures for duplicate Skill names, duplicate plugin names, duplicate full
  workflows and global Stop/PreToolUse/SessionStart hooks are exercised by
  `tests/integration/test_c09.py`; conflicting plugins are detected and
  isolated without changing their files or blocking unrelated CKRS work.
- `independence-report.json`: CKRS CLI executed under isolated Python (`-I`,
  empty `PYTHONPATH`) with no PA-ASES runtime import or environment dependency.
- `dogfood-report.json`: generated from the real C01-C08 private checkpoints. It
  records that PA-ASES `0.1.0` was used without upgrading or modifying PA-ASES.
  Integration defects were fixed in CKRS support only; no CKRS PASS is borrowed
  as a PA-ASES J5 claim and J5 does not block CKRS.

Host-level readback collected separately: `codex plugin list --marketplace
ckrs-local --json` and `--marketplace pa-ases-local --json` both report
`installed`/`enabled`; `codex debug prompt-input` contains both CKRS and
PA-ASES Skill catalogs. Local test evidence is `TEST_ENV_ONLY`; private
candidate and formal product release remain separate.
