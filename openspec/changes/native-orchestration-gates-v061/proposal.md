# Native Orchestration Gates (CKRS v0.6.1-gates)

## Why

v0.6 made native Goal/ExecPlan/read-only multi-subagent orchestration mandatory
but did not bind a host-capability probe, activation/completion receipt phases
or run-local role and budget gates to actual retrieval and closeout. Short
tasks also need an explicit non-research atomic boundary so pure single lookups
are not mislabelled as full research or valid A/B treatment.

## What changes

- All three Skills (`research`, `knowledge-search`,
  `technical-investigation`) carry the exact
  `CKRS_NATIVE_ORCHESTRATION_GATE_V1` marker and the same compact mandatory
  guard block; frontmatter descriptions mention the gate and atomic boundary.
- `host-activation-probe` checks native Goal, ExecPlan/plan and subagent
  tools; missing capability produces `BLOCKED_HOST_CAPABILITY`.
- `research-bootstrap --capabilities-file ...` creates a run-dir
  `research-gate.json` whose lifecycle is PENDING/ACTIVE/COMPLETED/BLOCKED.
- `host-receipt-verify --phase activation|completion` validates run-bound
  artifacts; activation is required before gated retrieval/research and
  completion before closeout.
- `--run-dir`/`--actor` enforce Main as sole canonical writer;
  `lane:<agent_id>` is read-only retrieval only and canonical/final commands
  are `main`-only.
- Profile tool-budget hard caps fail closed before output/state mutation.
- `research-closeout` requires a current gate and valid bound receipt and
  fails closed on stale or tampered state.
- `non_research_atomic_allowed: true` permits a pure single lookup as
  `NON_RESEARCH_ATOMIC` without treating it as full research or A/B evidence.

## Non-goals

- No formal release, tag, or change to `main`/`v0.5.0` release truth.
- No rewrite of frozen evidence or historical receipts.
- No new held-out A/B claim, superiority claim, or 2–4× cost claim.
