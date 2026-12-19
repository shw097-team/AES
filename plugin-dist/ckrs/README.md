# CKRS — Composable Knowledge & Research Stack (Codex plugin)

**Version `0.6.2` · Formal primary release (Owner-authorized 2026-12-19)**

`main` / tag `v0.6.2`; rollback LKG `v0.6.1`. The GPT (ChatGPT) plugin update
archive is `releases/ckrs-0.6.2-skills-plugin.zip` in the CKRS repository;
`RELEASE-STATUS.md` and `releases/ckrs-0.6.2-release-receipt.json` record its
SHA-256, file count and readback.

**Release honesty:** Owner authorization promotes v0.6.2 to primary use. It
does not erase earlier evidence: the pre-registered held-out three-arm
evaluation for v0.6.2 ended `INVALID` (judge calibration/schema failures,
ceiling saturation and activation-analyzer gate failure), and the v0.6/v0.6.1
pilots retain `QUALITY_NOT_PROVEN` / `EVAL_INVALID_CEILING` as applicable.
Descriptive diagnostic cost ratios were far above the 2–4× band. No global
research superiority, quality or token-cost claim is made.

## v0.6.2 thin orchestration / micro-refactor

- **Deterministic entry route (`CKRS_ENTRY_ROUTE_V1`)** — `brief` emits an
  `EntryRouteCertificate` (`FULL_RESEARCH_GATE` vs `NON_RESEARCH_ATOMIC`).
  Multi-subquestion, cross-document/RFC synthesis, false-premise correction,
  design/control/test planning, counterevidence or gap work defaults to full
  gate; ambiguous requests default full. `research-bootstrap` forces and
  records full route; `research-closeout` rejects an atomic/uncertified route.
- **Thinner full orchestration path** — `short_fast` and `standard` profiles
  use `max_gap_rounds=1`; contract records `max_initial_lanes=2`,
  `max_total_lanes=4`; a receipt with more than 2 subagents is refused unless
  the brief-bound `jit-state.json` records `gap_rounds >= 1`, non-empty gaps
  and a matching O4 gap event. `research-closeout` performs the completion
  transition itself; duplicate explicit completion verify is not required.
- **Hard tool-budget v2** — adds `search_batches` and
  `evidence_verify_calls` profile counters. `search-batch` executes only
  case-insensitive unique queries and reports submitted/executed/collapsed
  counts. Over-limit refusal mutates no ledger and leaves no output.
- **Normative-strength audit** — `report-audit` checks formal modal tokens
  (`MUST`/`SHOULD`/`MAY`/etc.) on lines with validated explicit file
  locators against the cited source excerpt union. Must-to-should downgrade
  or may-to-must upgrade fails as `NORMATIVE_STRENGTH_MISMATCH`; closeout
  fails before manifest build or gate completion.
- **Discriminating evaluation tooling** — isolated protocol under
  `research/v0.6.2-discriminating-eval-2026.12.19/protocol/`: frozen
  checklist, 0–3 anchored rubric (max 24), six calibration anchors,
  deterministic judge-output validation, forced pairwise ballots and ceiling
  gate v2.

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
  writer; explicit `lane:<agent_id>` is read-only retrieval only.
- **Dispatcher-level gating** — `search`, `search-batch`,
  `engineering-research`, `qmd-search`, `kb-search`, `web-fetch`,
  `rca-investigate`, `rca-verify-fix` and `evidence-*` accept gate/budget
  controls via `--run-dir`/`--actor`. Raw calls without `--run-dir` are
  labeled `NON_RESEARCH_ATOMIC` and are not full research or valid A/B
  treatment.
- **Hard tool budget** — run-local `tool-budget.json` enforces profile caps
  on search rounds, queries, drilldowns, gated CLI calls, search batches and
  evidence-verify calls, with fail-closed refusal and no output on refusal.
- **Fail-closed closeout** — `research-closeout` runs report-audit,
  ledger-summary, manifest-build and manifest-verify; completion is recorded
  only after all checks pass.
- **OutcomeContract and dynamic JIT** — `brief` defaults to `adaptive` with
  outcome contract, research profile, GoalCard, lightweight ExecPlan and
  budget profile. `jit-init` / `jit-advance` / `jit-status` implement
  O0–O8, gap-triggered O1b/O3b, trigger-only O6 and finite `max_gap_rounds`.
- **Evidence and delivery** — `report-audit`, four-axis `evidence-verify`,
  summary-first `search`/`search-batch`, relative-path
  `manifest-build`/`manifest-verify`, triggered cross-document completeness.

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

Upload `releases/ckrs-0.6.2-skills-plugin.zip` to update the CKRS plugin in
GPT (ChatGPT). The ZIP has `plugin.json` at root and excludes tests/caches.

## Verification

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Formal release evidence is recorded in `releases/ckrs-0.6.2-*` and
`research/v0.6.2-formal-release-2026.12.19/`; pre-release review and held-out
evidence remain under `research/v0.6.2-promotion-readiness-2026.12.19/`.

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
