# Outcome-Driven JIT Research Contract (CKRS v0.4.1)

## Why

v0.4.0 clean A/B showed that exhaustive static deliverables and mandatory
per-claim challenge shifted tokens into governance artifacts while reducing
main-report coverage and usability. This delta binds research work to an
adaptive OutcomeContract and an executable O0-O8 dynamic DAG.

## What changes

- `brief` defaults to `adaptive` with requested dimensions, evidence policy,
  budget profile, canonical report and lazy artifact policy; `exhaustive`
  remains explicit opt-in.
- `jit-init` / `jit-advance` / `jit-status` maintain the O0-O8 graph, add
  O1b/O3b only on coverage gaps, skip O6 when no trigger exists, and fail
  closed on budget soft limits before mutating state.
- `evidence-verify` separates provenance, independence, semantic_alignment and
  challenge axes; material `VERIFIED` requires quote-bound semantic
  alignment; sentinel/shared challenge queries return `VACUOUS_CHALLENGE`.
- `search --summary-only` never writes full findings; `--drilldown` materializes
  them; `ledger-summary` recomputes the query summary; `--out` returns short
  receipts.
- `manifest-build` / `manifest-verify` enforce portable relative manifests,
  SHA-256/bytes, unlisted/missing/drift and duplicate canonical report checks.

## Impact

Affected specs: `ckrs-research`, `ckrs-knowledge-search`, `ckrs-delivery`.
Affected code/tests: `plugin-dist/ckrs/scripts/ckrs_runtime/`,
`plugin-dist/ckrs/skills/research/`, `plugin-dist/ckrs/skills/knowledge-search/`,
`plugin-dist/ckrs/tests/`, `tests/evidence/`, `tests/integration/`.
Runs independently of PA-ASES at runtime.
