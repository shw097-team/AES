# CKRS — Composable Knowledge & Research Stack (Codex plugin)

**Version `0.6.0` · R2-P8 AIKD / Evidence / Strict Handoff Runtime · Released and promoted to primary on `main` (2026-12-21)**

> **v0.6.0 (2026-12-21, Owner-authorized R2-P8 remediation):** adds executable
> AIKD runtime (`aikd-preview` / `aikd-evaluate` / `aikd-replacement-check`),
> strict evidence axes (semantic alignment, independent origins, challenge),
> strict handoff guard integrated into exporter, and tree-pin reconciliation
> helpers. Contract family remains `ckrs-v0.5.0`; rollback LKG is v0.5.2.
>
> **Historical v0.5.2 (2026-12-21):** additive metadata/packaging patch on v0.5.1.
>
> **Historical v0.5.1 (2026-12-21, Owner-authorized promotion):** additive patch on the
> v0.5.0 Outcome-Driven Closure contract. It adds the read-only `aes-handoff`
> guard (`skills/research/references/handoff/strict_guard.py` + `ckrs_module.py`),
> the AIKD reference pack (`skills/research/references/knowledge/AIKD.md`,
> `AIKD-DISPOSITION.md`), and CI fixture hardening. It does not change the
> research runtime semantics, does not revive deprecated v0.6.x contracts, and
> makes no new quality/cost superiority claim; v0.5.0 evidence (including the
> public-RFC pilot `COST_FAIL`) remains unchanged. Promotion is under explicit
> Owner authorization; see repository `RELEASE-STATUS.md` and
> `research/v0.5.1-promotion-2026-12-21/PREREG-PROTOCOL.md`.

v0.5.0 builds on the v0.4.1 Outcome-Driven JIT research contract and adds a
deterministic closure-audit layer. The v0.4.1 isolated SUNF-VNMCE A/B passed
its single-task gate (CKRS 122/256 vs Native 113/256; wall 1.30×; main tokens
1.48×; aggregate tokens 1.55×; critical errors 0), and its blind-review
coverage weaknesses drove v0.5's `report-audit` and `coverage_obligations`:

- **report-audit** checks requested dimensions, locator counts across common
  citation styles, source-inventory coverage and explicit `file:line` bounds.
- **coverage_obligations** in `brief` carry dimension/source/locator targets
  and recommend strict coverage for long multi-source tasks.
- **Skill** treats audit gaps as JIT O4 gaps, triggers targeted O1b/O3b
  re-read, and keeps CLI/tool narration out of the main report.

**Evidence note (honest limitations):** v0.5.0 is released under explicit
Owner authorization as the current primary version. Its own 4-task
public-RFC dev pilot returned `COST_FAIL` (wall 1.73×, main tokens 3.06×,
aggregate tokens 3.14×; blind preferences 4–4; critical errors 0/0), so
v0.5.0 must not be advertised as faster, cheaper, or globally more capable
than Native research. The v0.3.0 formal evaluation v2 evidence and
`research/evidence-v2-2026.12.18/` remain frozen historical evidence and are
not reused as v0.5 acceptance. See the repository `RELEASE-STATUS.md` and
`research/v0.5.0-outcome-closure-2026.12.19/` for the full record.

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
`releases/ckrs-0.6.0-skills-plugin.zip`; see `RELEASE-STATUS.md` for its SHA-256 and file count.

## Verification

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Release verification result: **see `releases/ckrs-0.6.0-pytest-receipt.json`** (v0.5.2 was 106 passed). The v0.5 public-RFC pilot and
its RCA are in `research/v0.5.0-outcome-closure-2026.12.19/`; known limits
include heuristic coverage metrics, a small dev-split pilot and no v0.6
fast-path implementation yet.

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
