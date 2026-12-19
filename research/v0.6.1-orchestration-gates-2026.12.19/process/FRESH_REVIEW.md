# Fresh-Context Read-Only Review Record

Reviewer: independent fresh-context subagent `01a28cb7-5df9-7b81-ba9e-f7f67a406082`
(read-only; no edits). Scope: product runtime/Skills/tests/config/version/docs
and `protocol-v061` gates.

## Round 1 — NEEDS_FIX

Findings: no P0, four P1 and seven P2 fail-open/claim gaps.

- Opt-in run-dir gating and unsupported commands listed as gated.
- Missing gate file could downgrade a new run to legacy.
- Plaintext gate status trusted without receipt cross-checks.
- Role label and lifecycle actor checks were bypassable.
- Duplicate path flags, premature closeout transition, budget refusal mutation,
  blocked bootstrap leaving brief, treatment-gate false accepts, ceiling-gate
  malformed totals, and docs overclaim.

All were repaired in the next implementation round; regression tests were
added for negative paths (missing/tampered/downgraded gates, duplicate flags,
abbreviation rejection, raw batch/engineering atomic requirement, lifecycle
role denial, budget byte-stability on refusal, blocked retry, protocol agent
linkage/phase parsing/non-finite scores).

## Round 2 — NEEDS_FIX

All first-round code fixes verified present; six remaining fail-open paths:

1. COMPLETED→ACTIVE downgrade passed verification.
2. Deleting gate + bootstrap receipt downgraded to legacy.
3. argparse abbreviation could bypass raw-flag dispatch.
4. `--capabilities-file` was optional on READY bootstrap.
5. `qmd-search`/`kb-search`/`web-fetch`/`rca-*`/`evidence-*` lacked gate/budget
   entry handling.
6. Ceiling gate accepted NaN/Infinity totals.

All six were fixed: status/receipt invariant checks, brief/tool-budget gate
markers, `allow_abbrev=False` on all 13 JSON parser subclasses, mandatory
capability probe before READY bootstrap, dispatcher-level generic gate/budget
and `NON_RESEARCH_ATOMIC` labels, and finite/range/coverage checks in
protocol ceiling gate.

## Round 3 — ACCEPT

Reviewer verified all six remaining P1s closed in the current worktree and
returned: **ACCEPT — no remaining P0/P1 defects found.**

Final local evidence: v0.6.1 gates 10 passed; protocol tests 6 passed; full
product suite 124 passed.
