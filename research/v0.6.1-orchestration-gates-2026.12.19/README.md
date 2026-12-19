# CKRS v0.6.1 — Native Orchestration Gates Release Evidence

This directory records the implementation/verification evidence for CKRS
**v0.6.1**, promoted by Owner authorization on 2026-12-19 to formal primary
release on `main` (tag `v0.6.1`, GitHub Release `v0.6.1`, rollback LKG
`v0.5.0`). It preserves the prior v0.6.0 evidence and earlier frozen records
unchanged.

## Release state

- Version: `0.6.1`; release class `formal_release`; foundation level
  `PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`.
- Canonical branch: `main`; annotated tag `v0.6.1`; rollback LKG `v0.5.0`.
- GPT update archive: `releases/ckrs-0.6.1-skills-plugin.zip`
  (SHA-256 `53a021dbd9134c2e654b297e0d768aed747cf3f3c3a8de8ece26e9900d4a09ad`,
  230,157 bytes, 50 files; GitHub Release asset id `904638811`).
- Final regression: **124 passed in 195.83 s**
  (`releases/ckrs-0.6.1-pytest.txt`, receipt `releases/ckrs-0.6.1-pytest-receipt.json`).
- Final plugin tree: `3e1a11d33d496e24f68584097fd93e814373954d409305be408509c15c8ec3cd`;
  official isolated install tree match and LKG `v0.5.0` rollback passed.
- Release receipt: `releases/ckrs-0.6.1-release-receipt.json`;
  promotion/push/GitHub/hygiene evidence: `releases/ckrs-0.6.1-push-readback.json`,
  `releases/ckrs-0.6.1-github-publication.json`,
  `process/release-hygiene-report.json`, `process/session-promotion-audit.json`.

## Delivered delta

- Three Skill entries share `CKRS_NATIVE_ORCHESTRATION_GATE_V1` and the
  mandatory probe → capability-bound bootstrap → Native Goal/ExecPlan + 2–4
  read-only lanes → activation → completion/closeout lifecycle.
- `host-activation-probe`, mandatory `--capabilities-file` on READY bootstrap,
  run-dir `research-gate.json` with PENDING/ACTIVE/COMPLETED/BLOCKED,
  activation/completion receipt hash binding, retryable blocked bootstrap and
  fail-closed missing/tampered/downgraded/deleted gate handling.
- Dispatcher-level gating and actor-role checks for `search`, `search-batch`,
  `engineering-research`, `qmd-search`, `kb-search`, `web-fetch`,
  `rca-investigate`, `rca-verify-fix` and `evidence-*`; raw non-run-dir calls
  are labeled `NON_RESEARCH_ATOMIC` (batch/engineering calls require explicit
  `--non-research-atomic`).
- Profile `tool-budget.json` atomic reservations, dedupe query charging,
  soft warnings, hard-cap refusal without ledger mutation; closeout transitions
  the gate to COMPLETED only after audit, ledger, manifest build and verify.
- Protocol hardening helpers in `protocol/`: blind-input audit/sanitize,
  fail-closed treatment-order gate, ceiling/non-finite gate.
- All 13 `JsonParser` subclasses disable argument abbreviation.

## Verification / review record

- New integration gates: **10 passed** (`pytest-v061.txt`).
- Protocol helper tests: **6 passed** (`pytest-protocol.txt`).
- Full product suite for release tree: **124 passed in 195.83 s**
  (`releases/ckrs-0.6.1-pytest.txt` / `pytest-receipt.json`). An earlier
  candidate-tree 124-pass log (`pytest-full.txt`, 181.05 s) is retained as
  historical verification; the final tree differs by release metadata
  (`release_class`/`foundation_level`), README and matching test assertion.
- Fresh-context read-only review: round 1/2 P1/P2 findings repaired with
  negative tests; round 3 **ACCEPT** no remaining P0/P1
  (`process/FRESH_REVIEW.md`; `process/RCA_FIX_REGRESSION.md`).
- AMBP compiled/self-checked/imported with PA-ASES Blueprint Compiler + FDE
  Stack (`ambp/`, `AMBP_SELFCHECK.json`, `process/ambp-import-current.json`,
  `FDE_ACCEPTANCE.json`, `process/FDE_STATE.json`; bundle digest
  `0dfe5d01822c678d58634efffbacfb9f386a3dca56555c73325519aa48af252d`).
- Engineering hygiene: merged session worktrees removed; 11,041,211 bytes of
  temp/caches cleared; pre-release logs archived in workspace
  `work/ckrs-v061-release-2026.12.19/archive/feature-upgrade-session/`;
  frozen evidence untouched; no credentials left.

## Evidence honesty / non-claims

- **v0.6-vs-Native R1 remains `QUALITY_NOT_PROVEN`** (native orchestration
  0/6, mandatory contract 0/6, score ceiling and 5/6 blind-input leak). It is
  not evidence that CKRS core research capability is inferior, nor proof of
  superiority.
- **v0.5 public-RFC pilot remains `COST_FAIL`**; v0.3.0 v2 is frozen
  historical; v0.4.1 is single-task scope.
- **v0.6.1 three-arm directional pilot is `EVAL_INVALID_CEILING`** (4 public-RFC
  tasks × 3 arms × 1 repeat; 12 valid cells; blind/treatment passed; ceiling
  saturated; combined preferences Native 4 / v0.6.1 3 / v0.5.0 1; full
  orchestration 2/4; pooled wall 3.73×, main tokens 24.02×, aggregate tokens
  28.06× Native). It is preserved at
  `research/v0.6.1-three-arm-2026.12.19/` and proves no quality win.
- **No held-out formal Native A/B was run for v0.6.1.** No global quality,
  speed or 2–4× cost superiority claim is made. Protocol helpers are local
  gates, not an independent judge/oracle. Unsigned receipts validate
  structure/run binding only; `host_authenticity_verified=false`.
- Owner authorization promotes release/publication; it does not alter the
  above evidence verdicts.

## Layout

- `ambp/`: compiled Blueprint bundle + `dag.tsv` + four PACKs + discovery.
- `protocol/`: reusable fail-closed evaluation protocol helpers and tests.
- `process/`: AMBP import, audit/RCA/architecture reports, fresh review,
  RCA/fix/regression, FDE state, push/publication and hygiene reports.
- `pytest-*.txt`: local verification logs (candidate and protocol); final
  release-tree regression lives under repo `releases/ckrs-0.6.1-pytest.txt`.
