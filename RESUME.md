# RESUME — CKRS v0.5.0 Released & Session Closed (2026-12-19)

> **Feature branch update:** `feat/ckrs-v0.6-native-orchestration-2026.12.19`
> now carries the v0.6.0 native-orchestration candidate implementation and
> evidence. Read `V0.6-CANDIDATE.md` and
> `research/v0.6.0-native-orchestration-2026.12.19/` for the new resume point.
> `main` and v0.5.0 remain the formal release baseline.

## Current resume point

- Product: CKRS plugin **v0.5.0**, formally released / primary / closed on
  `main`; release tag `v0.5.0`; rollback LKG **`v0.3.0`**.
- Local canonical product: `C:\Projects\Agent_Workspace\CKRS_Workspace\product\CKRS-c01`
  (branch `main`).
- Release/readback commit: `7654576586e4b490f1478bb49b57501bd9d4f31d`;
  tag `v0.5.0` points to merge commit `fb8659fc0687018852851c1a78f47a114ec1777b`.
- Release artifact: `releases\ckrs-0.5.0-skills-plugin.zip` (207,502 bytes,
  48 files, SHA-256 `9a33989e...3cae37`), also GitHub Release asset.
- Final verification: **104 passed**; official isolated install tree match;
  LKG `v0.3.0` rollback passed.
- Read first: `README.md`, `AGENTS.md`, `RELEASE-STATUS.md`, `STATUS.md`,
  `CLOSEOUT.md`, `HANDOFF.md`.

## Evidence status

- v0.4.1 SUNF-VNMCE A/B: task-level PASS (scope-limited; 122/256 vs 113/256;
  wall 1.30×; main tokens 1.48×; aggregate 1.55×; critical errors 0/0).
- v0.5 public-RFC dev pilot: **`COST_FAIL`** (wall 1.7285×; main tokens
  3.0561×; aggregate 3.1428×; J1 31.75 vs 32.0; J2 31.5 vs 31.75;
  preferences 4–4; critical errors 0/0). No global superiority claim.
- v0.3.0 formal evaluation v2 (`UPGRADE_EFFECTIVE`) remains frozen historical
  evidence in `research/evidence-v2-2026.12.18/`, not reused for v0.5.
- v0.6 proposals were recorded in
  `research/v0.5.0-outcome-closure-2026.12.19/ab_rfc_pilot_2026-12-19/results/RCA_RESULT_V05.md`
  as v0.5 follow-up; this v0.6 candidate branch implements them and adds
  mandatory native Goal/ExecPlan/read-only multi-subagent orchestration.

## Quick verification

```powershell
cd C:\Projects\Agent_Workspace\CKRS_Workspace\product\CKRS-c01
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

The shared `ptmp` directory was lifecycle-deleted at session closeout; set
`TEMP`/`TMP` to a short temp directory and create it before rerunning tests.

## History

Session cleanup, audit and local archive paths are recorded in
`CLOSEOUT.md` and workspace `SESSION_HANDOFF_2026.12.19.md`. Historical AMBP
r2–r7 artifacts and prior-session worktrees remain read-only history.
