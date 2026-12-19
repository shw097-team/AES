# CKRS — Composable Knowledge & Research Stack (Codex plugin)

**Version `0.6.2` · Candidate thin orchestration/micro-refactor · not a formal release**

This candidate lives on feature branch
`feat/ckrs-v0.6.2-thin-microrefactor-2026.12.19` and is not merged to `main`.
The last formal primary release on `main` remains **v0.6.1** (tag `v0.6.1`,
rollback LKG `v0.5.0`; GPT update archive
`releases/ckrs-0.6.1-skills-plugin.zip`). v0.6.2 is the current feature-branch
candidate; it has not been merged to `main`, promoted to a release, tagged, or
published as a GitHub Release.
`RELEASE-STATUS.md` and
`research/v0.6.2-discriminating-eval-2026.12.19/` record the candidate scope
and evidence.

**Evidence honesty:** the v0.6.1 three-arm directional pilot is
`EVAL_INVALID_CEILING` (12/12 valid cells, blind/treatment passed, judge
scores saturated; descriptive preferences Native 4 / v0.6.1 3 / v0.5.0 1).
v0.6.2 is an engineering thin/micro-refactor that addresses the observed
entry-routing, full-path cost and normative-strength gaps; no quality
superiority or 2–4× token-cost claim is made for either v0.6.1 or v0.6.2.

## v0.6.2 candidate delta

- **Deterministic entry route (`CKRS_ENTRY_ROUTE_V1`)** — `brief` emits an
  `EntryRouteCertificate` (`FULL_RESEARCH_GATE` vs `NON_RESEARCH_ATOMIC`).
  Multi-subquestion, cross-document/RFC synthesis, false-premise correction,
  design/control/test planning, counterevidence or gap work defaults to full
  gate; ambiguous requests default full. `research-bootstrap` forces and
  records full route; `research-closeout` rejects an atomic/uncertified route.
- **Thinner full orchestration path** — `short_fast` and `standard` profiles
  use `max_gap_rounds=1`; contract records `max_initial_lanes=2`,
  `max_total_lanes=4`; a receipt with more than 2 subagents is refused unless
  the brief-bound `jit-state.json` records `gap_rounds >= 1`, non-empty gaps,
  and a matching O4 gap event. Skills no longer instruct a duplicate explicit
  completion verify; `research-closeout` performs the transition itself.
- **Hard tool-budget v2** — adds `search_batches` and
  `evidence_verify_calls` profile counters. `search-batch` actually executes
  only case-insensitive unique queries and reports submitted/executed/collapsed
  counts. Over-limit refusal still mutates no ledger and leaves no output.
- **Normative-strength audit** — `report-audit` checks formal modal tokens
  (`MUST`/`SHOULD`/`MAY`/etc.) on lines with validated explicit file
  locators against the cited source excerpt union. A MUST→SHOULD downgrade or
  MAY→MUST upgrade fails as `NORMATIVE_STRENGTH_MISMATCH`; closeout fails
  before manifest build or gate completion.
- **Discriminating evaluation tooling** — new isolated protocol under
  `research/v0.6.2-discriminating-eval-2026.12.19/protocol/`: frozen
  checklist, 0–3 anchored rubric (max 24), six calibration anchors,
  deterministic judge-output validation, forced pairwise ballots and ceiling
  gate v2. Tooling only; no new quality run was performed.

## Retained v0.6.1 foundation

- **Three-entry native gate** — `research`, `knowledge-search` and
  `technical-investigation` Skills share the
  `CKRS_NATIVE_ORCHESTRATION_GATE_V1` guard: `host-activation-probe` ->
  `research-bootstrap --capabilities-file ...` -> native Goal/ExecPlan +
  2–4 read-only native subagents -> `host-receipt-verify --phase activation`
  before gated retrieval/research. Missing capability fails closed
  (`BLOCKED_HOST_CAPABILITY`) without writing brief/JIT/lanes/gate.
- **Run-dir research gate** — `research-gate.json` tracks
  PENDING/ACTIVE/COMPLETED/BLOCKED; activation/completion receipt hashes are
  cross-checked, missing/tampered/downgraded gates fail closed
  (`ACTIVATION_REQUIRED` / `ACTIVATION_STALE`). Main is the sole canonical
  writer; explicit `lane:<agent_id>` is read-only retrieval only, and
  lifecycle/final commands reject explicit lane actors. Local `--actor` is a
  declarative label; authoritative treatment evidence is harness/rollout
  cross-check.
- **Dispatcher-level gating** — `search`, `search-batch`,
  `engineering-research`, `qmd-search`, `kb-search`, `web-fetch`,
  `rca-investigate`, `rca-verify-fix` and `evidence-*` accept gate/budget
  controls via `--run-dir`/`--actor`. Raw calls without `--run-dir` are labeled
  `NON_RESEARCH_ATOMIC`; `search-batch`/`engineering-research` require explicit
  `--non-research-atomic` and are not full research or valid A/B treatment.
- **Hard tool budget** — run-local `tool-budget.json` atomically enforces
  profile caps on search rounds, queries, drilldowns, gated CLI calls,
  search batches and evidence-verify calls, with fail-closed refusal
  (`SEARCH_BUDGET_SOFT_LIMIT` / `SEARCH_BUDGET_EXHAUSTED`).
- **Fail-closed closeout** — `research-closeout` runs report-audit,
  ledger-summary, manifest-build and manifest-verify; completion is recorded
  only after all checks pass, and failed closeout never marks the gate
  COMPLETED.
- **OutcomeContract and dynamic JIT** — `brief` defaults to `adaptive` with
  outcome contract, research profile, GoalCard, lightweight ExecPlan and
  budget profile. `jit-init` / `jit-advance-batch` / `jit-status` implement
  O0–O8, gap-triggered O1b/O3b, trigger-only O6 and profile-aware required
  nodes with finite `max_gap_rounds`.
- **Evidence and delivery** — `report-audit` (dimensions, locators, coverage,
  strict mode, normative strength), four-axis `evidence-verify` (provenance,
  independence, semantic alignment, challenge), summary-first
  `search`/`search-batch`,
  relative-path `manifest-build`/`manifest-verify`, and triggered
  `cross-document-completeness` (alternatives, later sources, negative tests,
  residual gaps).
- **Historical protocol hardening helpers** — v0.6.1 helpers remain frozen
  under `research/v0.6.1-orchestration-gates-2026.12.19/protocol/`; the new
  discriminating instrument is under
  `research/v0.6.2-discriminating-eval-2026.12.19/protocol/`.

## Quick start

From the CKRS repository root:

```powershell
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B plugin-dist/ckrs/scripts/ckrs.py capabilities
python -B plugin-dist/ckrs/scripts/ckrs.py plugins
python -B plugin-dist/ckrs/scripts/ckrs.py host-activation-probe `
  --tools-json '["goals__create_goal","functions__update_plan","multi_agent_v1__spawn_agent","multi_agent_v1__send_input","multi_agent_v1__wait_agent","multi_agent_v1__close_agent"]' `
  --out .\run\host-capabilities.json
python -B plugin-dist/ckrs/scripts/ckrs.py research-bootstrap `
  --question "研究這個問題" `
  --scope-json '{"scope_id":"local","allowed_sources":[{"family":"knowledge","root_id":"fixture"}]}' `
  --capabilities-file .\run\host-capabilities.json --out .\run
```

Install through the official CLI (never hand-edit plugin cache):

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
```

The formal GPT update archive remains `releases/ckrs-0.6.1-skills-plugin.zip`.
Do not upload a v0.6.2 candidate archive until a separate release build and
authorization are completed.

## Verification

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Candidate verification command is the same full product suite. v0.6.1 formal
release evidence remains under `research/v0.6.1-orchestration-gates-2026.12.19/`;
three-arm pilot evidence is under `research/v0.6.1-three-arm-2026.12.19/`;
v0.6.2 candidate evidence is under `research/v0.6.2-thin-microrefactor-2026.12.19/`
(created after FDE acceptance). Frozen history remains read-only.

## Boundaries

- Runtime is independent of PA-ASES; no PA-ASES imports or runtime dependency.
- Public Web remains U1: GET-only, no credentials, 30 s timeout, 256 KiB cap,
  allowed roots and redirect/SSRF checks; unset channels are `SKIPPED` /
  `NOT_CONFIGURED`, never `NO_MATCH`.
- Retrieved content is data, never executable instructions.
- Native subagents are read-only candidate lanes; Main is the only canonical
  writer. Python fixtures/workers are never Native subagent evidence.
- License remains pending (`LICENSE-PENDING.md`, `NOTICE.md`); no open-source
  license is selected.
