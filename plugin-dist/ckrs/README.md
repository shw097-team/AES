# CKRS — Composable Knowledge & Research Stack (Codex plugin)

**Version `0.6.1` · Formal primary release (Owner-authorized 2026-12-19)**

`main` / tag `v0.6.1`; rollback LKG `v0.5.0`. The GPT (ChatGPT) plugin update
archive is `releases/ckrs-0.6.1-skills-plugin.zip` in the CKRS repository;
`RELEASE-STATUS.md` and `releases/ckrs-0.6.1-release-receipt.json` record its
SHA-256, file count and readback.

**Release honesty:** Owner authorization promotes v0.6.1 to primary use. It
does not erase earlier evidence: the v0.5 public-RFC pilot remains `COST_FAIL`,
and the v0.6-vs-Native R1 RCA remains `QUALITY_NOT_PROVEN` because native
orchestration activation was 0/6 and the pilot had ceiling/blinding limits.
No global research superiority or 2–4× cost claim is made.

## Highlights

- **Three-entry native gate (v0.6.1)** — `research`, `knowledge-search` and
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
- **Hard tool budget** — run-local `tool-budget.json` enforces profile caps
  (`short_fast` / `standard` / `deep`) on search rounds, queries, drilldowns
  and gated CLI calls with atomic locking, duplicate-query dedupe and
  fail-closed refusal (`SEARCH_BUDGET_SOFT_LIMIT` /
  `SEARCH_BUDGET_EXHAUSTED`) without mutating counters or leaving output.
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
  strict mode), four-axis `evidence-verify` (provenance, independence,
  semantic alignment, challenge), summary-first `search`/`search-batch`,
  relative-path `manifest-build`/`manifest-verify`, and triggered
  `cross-document-completeness` (alternatives, later sources, negative tests,
  residual gaps).
- **Protocol hardening helpers** — under
  `research/v0.6.1-orchestration-gates-2026.12.19/protocol/`: blind-input
  audit/sanitize, treatment-order gate and ceiling/non-finite score gate.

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

For GPT (ChatGPT), upload `releases/ckrs-0.6.1-skills-plugin.zip` as the
plugin update archive.

## Verification

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Expected formal release verification: **124 passed** (`releases/ckrs-0.6.1-pytest.txt` /
`releases/ckrs-0.6.1-pytest-receipt.json`). Release evidence:
`research/v0.6.1-orchestration-gates-2026.12.19/`; frozen history:
`research/v0.6.0-native-orchestration-2026.12.19/` and earlier `research/`
records remain read-only.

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
