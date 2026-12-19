# CKRS Research Contract Delta

## ADDED Requirements

### Requirement: Adaptive OutcomeContract
`brief` SHALL default to `adaptive`, expose an `OutcomeContract` with
requested dimensions, evidence policy, budget profile, canonical report and
lazy artifact policy, and SHALL keep `exhaustive` explicit opt-in.

### Requirement: Executable JIT DAG
The runtime SHALL expose stateful O0–O8 nodes with dependency checks,
gap-triggered O1b/O3b insertion, `NOT_TRIGGERED` O6 skip, and budget
fail-closed before state write.

### Requirement: Honest Evidence Axes
`evidence-verify` SHALL separate provenance, independence, semantic_alignment
and challenge. Material `VERIFIED` SHALL fail closed without quote-bound
semantic alignment. Sentinel or shared vacuous challenge queries SHALL return
`VACUOUS_CHALLENGE`, never `RESISTED`.

### Requirement: Lazy Portable Artifacts
`search --summary-only` SHALL NOT persist `findings-full.json`; explicit
`--drilldown` SHALL persist it. `--out` commands SHALL return short receipts.
Persistent artifact references SHALL be relative; manifests SHALL detect
missing, unlisted, drift, duplicate report and unsafe paths.
