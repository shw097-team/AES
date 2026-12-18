# CKRS — Composable Knowledge & Research Stack (Codex plugin)

**Version `0.4.1` · Outcome-Driven JIT candidate on `feat/ckrs-v0.4.1-outcome-jit-2026.12.18`**

v0.4.1 fixes the v0.4.0 cost-allocation and verification defects found in the
clean A/B RCA: adaptive brief by default, executable O0–O8 dynamic research
DAG, trigger-based challenge, four-axis evidence (provenance / independence /
semantic_alignment / challenge), lazy search artifacts, recomputed query
summary, portable delivery manifests, and honest plugin tree identity.

The released `v0.3.0` tag and frozen `research/evidence-v2-2026.12.18/` remain
unchanged. v0.4.1 is a **candidate** until a clean, isolated A/B passes the
Owner's acceptance gate and the Owner authorizes promotion.

## Highlights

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

Candidate regression: **101 passed**. The v0.4.0 clean A/B result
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
