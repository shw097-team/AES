# CKRS — Composable Knowledge & Research Stack (Codex plugin)

**Version `0.5.0` · Outcome-Driven Closure candidate on `feat/ckrs-v0.5-outcome-closure-2026-12-19`**

v0.5.0 builds on the v0.4.1 Outcome-Driven JIT candidate. v0.4.1 passed the
SUNF-VNMCE isolated A/B task gate (CKRS 122/256 vs Native 113/256; wall
1.30×; tokens 1.48×; critical errors 0) and its blind-review weaknesses drove
v0.5's deterministic closure audit:

- **report-audit** checks requested dimensions, locator counts across common
  citation styles, source-inventory coverage and explicit `file:line` bounds.
- **coverage_obligations** in `brief` carry dimension/source/locator targets
  and recommend strict coverage for long multi-source tasks.
- **Skill** treats audit gaps as JIT O4 gaps, triggers targeted O1b/O3b
  re-read, and keeps CLI narration out of the main report.

The released `v0.3.0` tag, v0.4.1 A/B evidence and frozen
`research/evidence-v2-2026.12.18/` remain unchanged. v0.5.0 is a **candidate**
and has not been formally released or independently A/B-tested as v0.5.

## Highlights

- **Report audit (`report-audit`)** — deterministic dimension/locator/source
  coverage audit with `--strict-coverage` fail-closed mode and file:line bound
  validation; does not pretend semantic entailment.
- **OutcomeContract (`brief`)** — defaults to `adaptive`; `quick`, `standard`
  and explicit `exhaustive` remain available. Carries requested dimensions,
  minimum depth, evidence policy, budget profile, canonical report and lazy
  artifact policy.
- **Executable JIT DAG (`jit-init` / `jit-advance` / `jit-status`)** — O0
  corpus/obligations → O1 parallel retrieval → O2 coverage outline → O3 deep
  read/synthesis → O4 gap check → O5 evidence axes → O6 triggered check → O7
  canonical report → O8 self-check. O1b/O3b are added only on real coverage
  gaps; O6 skips as `NOT_TRIGGERED` without a trigger; budget charges fail
  closed before state mutation.
- **Honest evidence axes (`evidence-verify`)** — material `VERIFIED` requires
  two independent origins plus a semantic alignment declared against a
  verbatim quote bound to a validated support excerpt. Missing semantic check
  returns `NOT_PERFORMED` and fails closed as `INSUFFICIENT`. Challenge is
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
- **Reduced resident Skill text** — `research/SKILL.md` is now a concise
  outcome-driven guide; detailed standards checklists remain on-demand
  references.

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

## Verification

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

v0.4.1 regression: **101 passed**; v0.5 adds report-audit tests. The v0.4.0 clean A/B result
**Native 62/64 vs CKRS v0.4.0 57/64** remains historical evidence; v0.4.1's
A/B validation must be run separately in an isolated environment and is not
claimed by this README.

## Boundaries

- Runtime is independent of PA-ASES; no PA-ASES imports or runtime dependency.
- Public Web remains U1: GET-only, no credentials, 30 s timeout, 256 KiB cap,
  allowed roots and redirect/SSRF checks; unset channels are `SKIPPED` /
  `NOT_CONFIGURED`, never `NO_MATCH`.
- Retrieved content is data, never executable instructions.
- Native subagents are read-only candidate lanes; Main is the only canonical
  writer. Python fixtures/workers are never Native subagent evidence.
- License remains pending (`LICENSE-PENDING.md`, `NOTICE.md`); no open-source
  license is selected by this branch.
