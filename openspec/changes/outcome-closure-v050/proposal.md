# Outcome-Driven Closure (CKRS v0.5)

## Why

The v0.4.1 SUNF-VNMCE A/B passed its task gate (CKRS 122 vs Native 113,
wall 1.30x, tokens 1.48x, critical errors 0), but blind judges found repeat
coverage variance, thin source-inventory coverage in r2, and report citation
verification limited to material claims. v0.5 adds a deterministic report audit
and coverage obligations so gaps trigger JIT re-read before completion.

## What changes

- `brief` OutcomeContract includes `coverage_obligations` and audit thresholds.
- New `report-audit` checks requested dimensions, locator counts across common
  citation styles, source-inventory coverage and explicit `file:line` bounds.
- `--strict-coverage` makes missing dimension / low locator / low source
  coverage / invalid explicit locator fail closed for the JIT O4/O8 loop.
- Research Skill runs report-audit before finalization and maps its errors to
  O4 gaps and targeted O1b/O3b re-read.
