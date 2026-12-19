# RESUME — CKRS v0.6.2 Released & Closed (2026-12-19)

## Current resume point

- Product: CKRS Codex plugin **v0.6.2**, formally released / primary / closed
  on `main`; annotated release tag `v0.6.2`; rollback LKG **`v0.6.1`**;
  older historical LKG `v0.5.0`.
- Local canonical product: `<CKRS_Workspace>\product\CKRS-c01` (branch
  `main`), with release artifacts under `releases/`.
- Release artifact: `releases/ckrs-0.6.2-skills-plugin.zip` (240,479 bytes,
  50 files, SHA-256
  `860ab3bc59ec359fb0ed17187203efdfd24fb020a13213a80e41a17e80772b2e`).
- Final regression: **141 passed in 352.91 s**; protocol tests **6 passed in
  0.24 s**; official isolated install tree match; LKG `v0.6.1` rollback
  passed.
- Read first: `README.md`, `AGENTS.md`, `RELEASE-STATUS.md`, `STATUS.md`,
  `CLOSEOUT.md`, `HANDOFF.md`, `VERSION.json`.

## Evidence honesty

- v0.6.2 pre-registered held-out three-arm result is **`INVALID`**
  (calibration/schema/ceiling/activation-analyzer failures; 12/12 cells valid
  after one logged infrastructure retry). Descriptive cost ratios vs Native
  were activity 6.694×, elapsed 6.641×, main tokens 75.637×, aggregate
  tokens 83.234×. No quality or cost superiority claim.
- v0.6.1 pilot `EVAL_INVALID_CEILING`; v0.6 R1 `QUALITY_NOT_PROVEN`; v0.5
  `COST_FAIL`; v0.4.1 single-task scope; v0.3.0 frozen historical only.
- Unsigned local receipts are structural `TEST_ENV_ONLY` evidence; no
  cryptographic host authenticity or independent oracle claim.

## Quick verification

```powershell
cd <CKRS_Workspace>\product\CKRS-c01
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

At the formal v0.6.2 release, `version` reports `0.6.2`, `formal_release`,
`PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`, tree
`f7818fc220b07c58e8357669d88d4e6e1049027e222f3517470134d52d67eafa`.

## Next work / handoff

See `HANDOFF.md`, `CLOSEOUT.md`,
`research/v0.6.2-promotion-readiness-2026.12.19/`,
`research/v0.6.2-formal-release-2026.12.19/` and workspace session
closeout/handoff files. Future capability/quality claims require a new
pre-registered version/protocol; do not mutate frozen evidence.
