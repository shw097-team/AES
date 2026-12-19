# CKRS v0.6.1-gates Candidate Evidence

This directory records the local FDE package for the v0.6.1-gates upgrade of
the CKRS native orchestration candidate. It does not modify `main`, tag
`v0.5.0`, v0.6.0 frozen evidence or any historical release record.

## Delivered delta

- Three Skill entries share `CKRS_NATIVE_ORCHESTRATION_GATE_V1` and the
  mandatory probe → capability-bound bootstrap → Native Goal/ExecPlan + 2–4
  read-only lanes → activation → completion/closeout lifecycle.
- `host-activation-probe`, mandatory `--capabilities-file` on READY bootstrap,
  run-dir `research-gate.json` with PENDING/ACTIVE/COMPLETED/BLOCKED,
  activation/completion receipt hash binding, retryable blocked bootstrap and
  fail-closed missing/tampered/downgraded gate handling.
- Dispatcher-level gating and actor-role checks for `search`, `search-batch`,
  `engineering-research`, `qmd-search`, `kb-search`, `web-fetch`,
  `rca-investigate`, `rca-verify-fix` and `evidence-*`; raw non-run-dir calls
  are explicitly labeled `NON_RESEARCH_ATOMIC` (batch/engineering calls need
  explicit `--non-research-atomic`).
- Profile `tool-budget.json` atomic reservations, dedupe query charging,
  soft warnings, hard-cap refusal without ledger mutation; closeout transitions
  the gate to COMPLETED only after audit, ledger, manifest build and verify.
- Protocol hardening helpers in `protocol/`: blind-input audit/sanitize,
  fail-closed treatment-order gate, and ceiling/non-finite score gate.

## Verification

- New integration gates: **10 passed** (`pytest-v061.txt`).
- Protocol helper tests: **6 passed** (`pytest-protocol.txt`).
- Full product suite: **124 passed in 181.05s** (`pytest-full.txt`), including
  the one elevated Windows junction fixture required by the existing security
  regression.
- Fresh-context read-only review: final verdict **ACCEPT**, no remaining
  P0/P1 (`process/FRESH_REVIEW.md`). Review 1/2 findings were closed with fixes
  and regression evidence (`process/RCA_FIX_REGRESSION.md`).
- AMBP: compiled with PA-ASES Blueprint Compiler, self-checked, candidate
  imported (`ambp/`, `sources.json`, `AMBP_SELFCHECK.json`,
  `process/ambp-import-current.json`).
- FDE acceptance/state: `FDE_ACCEPTANCE.json`, `process/FDE_STATE.json`;
  push readback: `process/push-readback.json`.

## Scope / non-claims

- Local `TEST_ENV_ONLY` candidate; no formal release, tag, merge to `main`, or
  promotion. Rollback baseline remains formal `v0.5.0` / `main@e511d82`; local
  candidate reverts to v0.6.0 `cff2073` or the stated LKG.
- No new held-out Native A/B was executed here; no global quality superiority
  or 2–4× cost claim is made. The protocol helpers are local gates, not proof
  of semantic quality or host authenticity.
- Remote `main` had already advanced by an external additive web-muse profile
  merge before this task pushed; this task pushed only the feature branch,
  did not modify `main`, and verified baseline `e511d82` remains an ancestor
  and tag `v0.5.0` is unchanged.

## Layout

- `ambp/`: compiled Blueprint bundle + `dag.tsv` + four PACKs + discovery.
- `protocol/`: reusable fail-closed evaluation protocol helpers and tests.
- `process/`: AMBP import, fresh review, RCA/fix/regression, FDE state and push.
- `pytest-*.txt`: exact local test logs.
