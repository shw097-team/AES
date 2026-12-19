# CKRS Native Orchestration Gates Delta (v0.6.1)

## ADDED Requirements

### Requirement: Three-Entry Guard and Atomic Boundary
All three CKRS Skills (`research`, `knowledge-search`,
`technical-investigation`) SHALL contain the exact marker
`CKRS_NATIVE_ORCHESTRATION_GATE_V1` and a mandatory guard block. Frontmatter
descriptions SHALL mention the native orchestration gate and atomic boundary.
For full research, Main SHALL run `host-activation-probe` ->
`research-bootstrap --capabilities-file ...` -> Native Goal/ExecPlan + 2–4
read-only native subagents -> `host-receipt-verify --phase activation` before
any gated retrieval/research. A pure single lookup MAY remain
`NON_RESEARCH_ATOMIC`, but MUST NOT be represented as full research or valid
A/B treatment.

### Requirement: Host Capability Probe and Bootstrap Gate
`host-activation-probe` SHALL report available native Goal, ExecPlan/plan and
subagent tools. Missing required host capability SHALL return
`BLOCKED_HOST_CAPABILITY`; a READY `research-bootstrap` MUST supply
`--capabilities-file` and MUST fail closed before writing brief/JIT state,
lane prompts or a research gate when the probe is absent or blocked, leaving
the run directory retryable. Python workers or single-agent fallbacks MUST
NOT be reported as native orchestration.

### Requirement: Run-Directory Research Gate Lifecycle
`research-gate.json` SHALL reside under the run directory and track
PENDING/ACTIVE/COMPLETED/BLOCKED, beginning at `PENDING_HOST_ACTIVATION`
after a successful bootstrap. Activation SHALL record a run-bound activation
receipt and move the gate to `ACTIVE`; completion SHALL verify the bound
receipt and move it to `COMPLETED`. ACTIVE/COMPLETED SHALL require matching
host-activation/host-completion records bound to the gate's receipt hashes.
Missing activation or deletion of a gate for a bootstrapped run MUST block
gated retrieval/research (`ACTIVATION_REQUIRED`); stale or tampered run
binding or fake plaintext status MUST fail closed (`ACTIVATION_STALE`).

### Requirement: Activation and Completion Receipt Phases
`host-receipt-verify --phase activation` SHALL validate the bound receipt
before any gated retrieval/research, and `--phase completion` SHALL validate
it before closeout; closeout SHALL transition the gate to COMPLETED only after
audit, ledger summary, manifest build and manifest verify succeed. Both phases
SHALL bind run artifacts by hash and require 2–4 read-only native subagent
lanes with Goal/ExecPlan evidence. Unsigned local structural verification MUST
remain explicitly `TEST_ENV_ONLY` and MUST NOT claim host authenticity.

### Requirement: Main/Lane Role Rules
Main SHALL be the sole canonical writer. Gated commands (`search`,
`search-batch`, `engineering-research`) SHALL accept `--run-dir` and
`--actor`; explicit `lane:<agent_id>` MAY perform read-only retrieval only,
while lifecycle/final commands SHALL reject explicit lane actors
(`ACTIVATION_ROLE_FORBIDDEN`) without producing canonical output. Local
`--actor` is declarative defense-in-depth, not caller authentication;
authoritative lane/treatment evidence SHALL come from native receipt and
rollout cross-check in the evaluation harness. The dispatcher SHALL accept
`--run-dir`/`--actor` for `qmd-search`, `kb-search`, `web-fetch`,
`rca-investigate`, `rca-verify-fix` and `evidence-*`, enforcing the same gate
and gated-call budget; calls without `--run-dir` SHALL be labeled
`NON_RESEARCH_ATOMIC`.

### Requirement: Profile Tool-Budget Hard Caps
The run-local `tool-budget.json` (`ToolBudgetLedger`) SHALL enforce
profile-specific hard caps for search rounds, queries, drilldowns and gated
CLI calls atomically, after advisory soft-limit warnings. Duplicate queries
SHALL be charged once. Exceeding a hard cap MUST fail closed
(`SEARCH_BUDGET_EXHAUSTED`) without mutating ledger counters or writing
output. Budget SHALL be reserved only after required input/registry/project
validation and before expensive retrieval work.

### Requirement: Fail-Closed Completion and Closeout
`research-closeout` SHALL require resolved scope, a valid run-bound receipt
and a current gate, then run report audit, ledger summary, manifest build and
manifest verification. Any required gate, audit or manifest failure MUST
return non-zero, MUST NOT produce a successful closeout receipt, and MUST NOT
mark the gate COMPLETED; stale or tampered activation state MUST remain
`ACTIVATION_STALE`.

### Requirement: Non-Research Atomic Compatibility
Configuration SHALL retain `research.native_orchestration.required=true`,
`min_lanes=2`, `max_lanes=4` and `simple_single_agent_allowed=false`, and add
`non_research_atomic_allowed=true`. `search-batch` and `engineering-research`
without `--run-dir` SHALL require explicit `--non-research-atomic` and label
the result `NON_RESEARCH_ATOMIC`; raw single `search` without `--run-dir` is
also labeled `NON_RESEARCH_ATOMIC`. None is full research or valid A/B
treatment.
