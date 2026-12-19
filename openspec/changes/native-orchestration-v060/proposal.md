# Native Orchestration Upgrade (CKRS v0.6)

## Why

The v0.5 public-RFC pilot returned `COST_FAIL` and did not prove quality
superiority. RCA showed two concrete gaps: short tasks used 20–29 CKRS tool
rounds (vs Native 4–16), repeatedly resending context, and false-premise /
engineering tasks lacked cross-document alternatives and negative tests.
v0.5 also had no executable contract requiring native Goal, ExecPlan and
native read-only subagent collaboration on every CKRS research task.

## What changes

- `brief` adds `research_profile` (`short_fast`/`standard`/`deep`),
  `orchestration_contract`, compact `goal_card` and lightweight `exec_plan`.
- New `research-bootstrap` creates brief + JIT state + GoalCard + ExecPlan +
  two read-only lane prompts in one compact receipt.
- New `host-receipt-verify` checks real host Goal/ExecPlan/subagent receipt
  fields and fails closed on missing, duplicate or canonical-writer violations.
- `jit-advance-batch` atomically applies multiple node transitions and enforces
  profile-specific `max_gap_rounds`; short_fast may omit O5 from required nodes.
- New `search-batch` runs multiple authorized queries with per-query ledgers
  and a deduped compact ledger/receipt.
- New `research-closeout` runs report-audit + ledger-summary + manifest-build +
  manifest-verify in one CLI receipt and returns non-zero on required failure.
- Triggered cross-document method adds compact alternatives / later-sources /
  negative-tests / residual-gaps coverage without adding a second runtime.
- Research Skill and bundled config make native Goal/ExecPlan/subagent usage
  mandatory for CKRS research; missing host capability fails closed or is an
  explicit `LIMITED` fallback, never a silent single-lane claim.

## Non-goals

- No new scheduler, Agent OS, Goal tracker, RAG platform or evaluator.
- No overwrite of `main`, `v0.5.0`, frozen evidence or historical receipts.
- No claim of global quality superiority or 2–4× cost convergence without a
  new pre-registered held-out A/B.
