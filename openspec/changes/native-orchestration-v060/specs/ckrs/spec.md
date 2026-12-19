# CKRS Native Orchestration Delta (v0.6)

## ADDED Requirements

### Requirement: Mandatory Native Orchestration Contract
`brief` SHALL emit `research_profile`, `orchestration_contract`, `goal_card`
and lightweight `exec_plan` for every research task. The contract SHALL
require native Goal, ExecPlan and at least two read-only native subagent lanes,
even when the user prompt is minimal. Missing host capability SHALL remain
`BLOCKED_HOST_CAPABILITY` or an explicitly recorded `LIMITED` fallback; Python
workers and silent single-lane runs MUST NOT be reported as native
orchestration.

### Requirement: One-shot Bootstrap and Host Receipt Verification
`research-bootstrap` SHALL create brief/JIT/GoalCard/ExecPlan/lane artifacts
and return a compact receipt. `host-receipt-verify` SHALL fail closed unless
Goal, ExecPlan digest, run artifact hashes, spawn/wait/close event linkage,
at least two unique completed read-only subagents, Main-only canonical
writing and zero canonical parallel writers are present. Unsigned local
structure/binding checks MUST NOT claim host authenticity; local
`--local-test-env-only` output is explicitly TEST_ENV_ONLY.

### Requirement: Batched Research Operations
`search-batch` SHALL execute 2–8 authorized queries in one CLI invocation,
write per-query ledgers and a deduped batch summary without materially
emitting full findings by default. `jit-advance-batch` SHALL apply state
updates atomically and preserve state bytes on failure. `research-closeout`
SHALL run audit, ledger summary, manifest build and manifest verification in
one receipt and return non-zero when a required gate fails.

### Requirement: Triggered Cross-Document Completeness
For false-premise, prevention/security, RFC, cross-version or engineering-test
tasks, the research workflow SHALL load a compact cross-document checklist and
cover alternatives, later/companion sources, negative tests and residual gaps.

## MODIFIED Requirements

### Requirement: JIT Dynamic DAG
The O0–O8 DAG SHALL keep dependency checks and gap-triggered O1b/O3b closure,
allow profile-aware required-node sets, and stop after a finite
`max_gap_rounds` (default 1 for short_fast, 2 otherwise) without converting
unclosed gaps into PASS.
