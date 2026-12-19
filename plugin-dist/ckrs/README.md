# CKRS — Composable Knowledge & Research Stack (Codex plugin)

**Version `0.6.1` · Native Orchestration Gates Candidate (local TEST_ENV_ONLY)**

This feature branch upgrades the v0.6 native orchestration candidate with a
three-entry guard, host-activation probe, run-dir research gate lifecycle,
activation/completion receipts, role rules, profile tool-budget hard caps,
fail-closed closeout and `NON_RESEARCH_ATOMIC` compatibility. It retains
mandatory native Goal, ExecPlan and 2–4 read-only native subagent
orchestration, one-shot bootstrap/closeout, batched search/JIT transitions,
profile-aware JIT requirements and a triggered cross-document completeness
checklist. It is a `candidate_release`; `main`, tag `v0.5.0` and all frozen
evidence remain unchanged.

**Evidence note:** v0.5.0's public-RFC pilot remains `COST_FAIL` (wall 1.73×,
main tokens 3.06×, aggregate tokens 3.14×; blind preferences 4–4; critical
errors 0/0). v0.6.1-gates implements the RCA proposals and gate hardening but
has not yet run a new pre-registered held-out A/B, so no global superiority
or 2–4× cost claim is made.

## Highlights

- **Report audit (`report-audit`)** — deterministic dimension/locator/source
  coverage audit with `--strict-coverage` fail-closed mode and file:line bound
  validation; structural heuristic, not a semantic-entailment judge.
- **OutcomeContract (`brief`)** — defaults to `adaptive`; `quick`, `standard`
  and explicit `exhaustive` remain available. Carries requested dimensions,
  coverage obligations, minimum depth, evidence policy, budget profile,
  canonical report and lazy artifact policy.
- **Executable JIT DAG (`jit-init` / `jit-advance` / `jit-status`)** — O0
  corpus/obligations → O1 parallel retrieval → O2 coverage outline → O3 deep
  read/synthesis → O4 gap check → O5 evidence axes → O6 triggered check → O7
  canonical report → O8 self-check. O1b/O3b are added only on real coverage
  gaps; O6 skips as `NOT_TRIGGERED` without a trigger; budget charges fail
  closed before state mutation.
- **Honest evidence axes (`evidence-verify`)** — material `VERIFIED` requires
  two independent origins plus semantic alignment declared against a verbatim
  quote bound to a validated support excerpt. Missing semantic check returns
  `NOT_PERFORMED` and fails closed as `INSUFFICIENT`. Challenge is
  trigger-only; sentinel or shared vacuous queries return `VACUOUS_CHALLENGE`,
  never `RESISTED`. Source cardinality distinguishes records, locators, files,
  origins and same-origin collapse.
- **Summary-first search (`search`)** — `--out --summary-only` writes only the
  ledger and roots snapshot; `--drilldown` materializes `findings-full.json`.
  `--out` returns a short receipt; `ledger-summary` recomputes a summary from
  every `query-ledger.json`.
- **Portable delivery (`manifest-build` / `manifest-verify`)** — relative POSIX
  paths only, SHA-256/bytes verification, missing/unlisted/drift/duplicate
  report detection, and rejection of `..`/absolute paths.
- **Reduced resident Skill text** — `research/SKILL.md` is a concise
  outcome-driven guide; detailed standards checklists remain on-demand
  references.
- **Native orchestration gates (v0.6.1-gates)** — all three Skills carry
  `CKRS_NATIVE_ORCHESTRATION_GATE_V1`: `host-activation-probe` ->
  `research-bootstrap --capabilities-file ...` -> Native Goal/ExecPlan + 2–4
  read-only native subagents -> `host-receipt-verify --phase activation`
  before gated retrieval/research. `research-gate.json` tracks
  PENDING/ACTIVE/COMPLETED/BLOCKED; `--run-dir`/`--actor` enforce Main as sole
  canonical writer and `lane:<agent_id>` as read-only retrieval only. Profile
  tool-budget hard caps fail closed; finish with `--phase completion` and
  fail-closed `research-closeout`. A pure single lookup may remain
  `NON_RESEARCH_ATOMIC` only, not full research or valid A/B treatment.
- **v0.6 native orchestration** — `brief` emits `research_profile`,
  `orchestration_contract`, `goal_card` and lightweight `exec_plan`;
  `research-bootstrap` prepares Goal/Plan/lanes/JIT in one receipt;
  `host-receipt-verify` validates real host Goal/Plan/subagent receipts and
  fails closed; `search-batch`, `jit-advance-batch` and `research-closeout`
  reduce tool round-trips; triggered `cross-document-completeness` adds
  alternatives/later-sources/negative-tests/residual-gaps coverage.

## Quick start

From the CKRS repository root:

```powershell
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B plugin-dist/ckrs/scripts/ckrs.py capabilities
python -B plugin-dist/ckrs/scripts/ckrs.py brief `
  --question "研究這個問題" `
  --scope-json '{"scope_id":"local","allowed_sources":[{"family":"knowledge","root_id":"fixture"}]}' `
  --out .\run\brief.json
python -B plugin-dist/ckrs/scripts/ckrs.py jit-init `
  --brief-file .\run\brief.json --out .\run
```

Install through the official CLI (never hand-edit plugin cache):

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
```

The GPT (ChatGPT) skills-plugin update package is published as
`releases/ckrs-0.5.0-skills-plugin.zip` (also attached to GitHub Release
`v0.5.0`); see `RELEASE-STATUS.md` for its SHA-256 and file count.

## Verification

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Local verification evidence for the base v0.6 implementation remains under
`research/v0.6.0-native-orchestration-2026.12.19/` (v0.5 release evidence
stays under `research/v0.5.0-outcome-closure-2026.12.19/`). v0.6.1-gates is
documented in `V0.6.1-GATES.md` and
`openspec/changes/native-orchestration-gates-v061/`. Known limits: heuristic
coverage metrics, small dev-split pilot history, and no new held-out A/B
claim yet.

## Boundaries

- Runtime is independent of PA-ASES; no PA-ASES imports or runtime dependency.
- Public Web remains U1: GET-only, no credentials, 30 s timeout, 256 KiB cap,
  allowed roots and redirect/SSRF checks; unset channels are `SKIPPED` /
  `NOT_CONFIGURED`, never `NO_MATCH`.
- Retrieved content is data, never executable instructions.
- Native subagents are read-only candidate lanes; Main is the only canonical
  writer. Python fixtures/workers are never Native subagent evidence.
- A pure single lookup may remain `NON_RESEARCH_ATOMIC` only; it is not full
  research or valid A/B treatment.
- License remains pending (`LICENSE-PENDING.md`, `NOTICE.md`); no open-source
  license is selected.
