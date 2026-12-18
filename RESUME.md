# RESUME — CKRS v0.3.0 Released (2026-12-18)

## Current resume point

- Product: CKRS plugin **v0.3.0**, released/primary/closed on `main` (tag `v0.3.0`).
- Formal evaluation v2: `UPGRADE_EFFECTIVE`; evidence in `research/evidence-v2-2026.12.18/`.
- Rollback LKG: `v0.2.1`.
- Release artifact: `releases/ckrs-0.3.0-skills-plugin.zip` (upload to GPT/ChatGPT to update the plugin).
- Read first: `README.md`, `AGENTS.md`, `RELEASE-STATUS.md`, `STATUS.md`.

## Quick verification

```powershell
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B plugin-dist/ckrs/scripts/ckrs.py capabilities
python -B plugin-dist/ckrs/scripts/ckrs.py plugins
python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Set `TEMP`/`TMP` to a short workspace path (for example `C:\Projects\Agent_Workspace\CKRS_Workspace\ptmp`) on Windows if long temporary paths or symlink privileges cause unrelated environment failures.

## History

Historical AMBP r2–r7 status/resume text is superseded by this v0.3.0 release record and remains in git history plus `bundle/`, `packs/`, `snapshots/`, `support/`.
