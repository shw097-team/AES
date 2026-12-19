# RESUME — CKRS v0.6.1 Released & Closed (2026-12-19)

> **Current candidate branch:** CKRS **v0.6.2** (`candidate_release`), thin
> orchestration/micro-refactor on
> `feat/ckrs-v0.6.2-thin-microrefactor-2026.12.19` (not merged to `main`).
> Formal primary on `main` remains v0.6.1, rollback LKG v0.5.0. No v0.6.2
> tag/zip/GitHub Release exists. Read
> `V0.6.2-THIN-MICROREFACTOR.md`, `research/v0.6.2-thin-microrefactor-2026.12.19/`
> and `research/v0.6.2-discriminating-eval-2026.12.19/`.

## Current resume point

- Product: CKRS Codex plugin **v0.6.1**, formally released / primary / closed
  on `main`; release tag `v0.6.1`; rollback LKG **`v0.5.0`**.
- Local canonical product in this workspace:
  `<CKRS_Workspace>\product\CKRS-c01`
  (branch `main`), with release artifacts under `releases/`.
- Release artifact: `releases\ckrs-0.6.1-skills-plugin.zip` (230,157 bytes,
  50 files, SHA-256 `53a021dbd9134c2e654b297e0d768aed747cf3f3c3a8de8ece26e9900d4a09ad`),
  copied to workspace `releases\` and GitHub Release `v0.6.1`.
- Final regression: **124 passed in 195.83 s**; protocol helpers 6 passed;
  official isolated install tree match; LKG `v0.5.0` rollback passed.
- Read first: `README.md`, `AGENTS.md`, `RELEASE-STATUS.md`, `STATUS.md`,
  `CLOSEOUT.md`, `HANDOFF.md`, `VERSION.json`.

## Evidence honesty

- v0.6-vs-Native R1 is `QUALITY_NOT_PROVEN`; not proof of CKRS inferiority,
  nor proof of superiority.
- v0.5 public-RFC pilot is `COST_FAIL`; v0.4.1 is single-task scope; v0.3.0
  formal v2 is frozen historical and not reused.
- No new held-out A/B was run for v0.6.1; no global quality/cost claim.

## Quick verification

```powershell
cd <CKRS_Workspace>\product\CKRS-c01
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

## Next work / handoff

See `HANDOFF.md`, `CLOSEOUT.md`, `research/v0.6.1-orchestration-gates-2026.12.19/`
and workspace session closeout/handoff files. The v0.6.1 feature/candidate
worktrees are merged and cleaned; `product\CKRS-c01` is the canonical main
checkout. No unfinished release task remains. Future capability/quality
comparisons require a new pre-registered version/protocol; do not mutate frozen
evidence.
