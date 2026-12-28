# CKRS — Composable Knowledge & Research Stack (Codex plugin)

**Version `0.9.0` build `r20-20261226` · primary GPT/ChatGPT upgrade release · canonical v1 knowledge/evidence runtime**

> **0.9.0 (Owner-authorized primary release, `RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY`):**
> CKRS production CLI consumes the canonical CKRS-owned
> `scripts/ckrs_runtime/knowledge_v1.py` runtime directly. This release promotes
> the validated r19 intent/evidence hardening into the GPT/ChatGPT upgrade
> package and normalizes the plugin display name to `CKRS`. Local receipts are
> `TEST_ENV_ONLY`; `host_authenticity_verified=false`.
>
> What 0.9.0 delivers:
> * GPT/ChatGPT upgrade package `releases/ckrs-0.9.0-skills-plugin.zip` with
>   deterministic LF-normalized archive, package manifest/report/receipt and
>   release notes;
> * production `knowledge` CLI: `query`, `inspect`, `validate-ledger`,
>   `validate-aikd`, `evidence-span`; top-level `knowledge-v1`,
>   `validate-ledger` and `evidence-span` entrypoints;
> * PA intent-ledger JSON contract consumer: quotes are verified as exact
>   substrings of raw source bytes with line-span and SHA-256 checks;
>   `semantic_pass` is never forced true; `semantic_review` reports `OK`,
>   `NOT_PERFORMED` or `INSUFFICIENT` under the
>   `STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH` ceiling;
> * `KnowledgeStore` append-only persistent journal with cross-process reads,
>   idempotent exact replay, conflict rejection and tamper-evident hash chain;
> * runtime `__version__`, `plugin.json`, manifest, ZIP and CLI
>   `version`/`capabilities` share one 0.9.0 identity contract;
> * `aes-handoff` accepts 0.9.0 alongside preserved historical bindings;
> * deterministic ZIP/manifest/report/receipt builder with fixed timestamps.
>
> Historical 0.8.1 construction closure and v0.7.0/v0.6.0 release artifacts
> remain immutable in `releases/` and git history.

## v1 ownership boundary

- CKRS owns knowledge search, RAW/STRUCTURE/SEMANTICS/JIT single-source
  storage, ACL/EvidenceSpan, append-only evidence persistence, quote-bound
  intent-ledger evidence consumption, AIKD/RRR validation, adaptive research
  JIT, evidence verification, and research/RCA handoff.
- AES imports the CKRS implementation through its thin adapter instead of
  keeping a second knowledge/runtime copy.
- Runtime remains independent of PA-ASES (`runtime_dependency_on_pa_ases=false`).
  CKRS consumes PA intent-ledger JSON only; it never imports PA-ASES runtime.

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
  `NOT_PERFORMED` and fails closed as `INSUFFICIENT`; caller `semantic_pass`
  flags never force true. Challenge is trigger-only; sentinel or shared
  vacuous queries return `VACUOUS_CHALLENGE`, never `RESISTED`.
- **Summary-first search (`search`)** — `--out --summary-only` writes only the
  ledger and roots snapshot; `--drilldown` materializes `findings-full.json`.
  `--out` returns a short receipt; `ledger-summary` recomputes a summary from
  every `query-ledger.json`.
- **Portable delivery (`manifest-build` / `manifest-verify`)** — relative POSIX
  paths only, SHA-256/bytes verification, missing/unlisted/drift/duplicate
  report detection, and rejection of `..`/absolute paths.
- **v1 knowledge store (`ckrs_runtime/knowledge_v1.py`)** — deterministic
  RAW/STRUCTURE/SEMANTICS/JIT records, ACL prefilter, EvidenceSpan checking,
  invalidation on raw digest changes, receipt digests and
  `semantic_pass=false` claim ceiling; optional append-only journal via
  `store_dir` / `--store-dir`.
- **Intent-ledger evidence consumer (`knowledge validate-ledger` / `evidence-span`)**
  — consumes PA intent-ledger JSON (`anchors[]`, `atoms[]`, `projections[]`,
  `evidence_spans[]`, `semantic_review`) and fails closed on missing quotes,
  missing raw volumes, hash/span/raw mismatches, self-consistent forged quotes,
  caller `semantic_pass=true` without excerpt, and append-only overwrites.
- **Reduced resident Skill text** — `research/SKILL.md` is a concise
  outcome-driven guide; detailed standards checklists remain on-demand
  references.

## Quick start

From the CKRS repository root:

```powershell
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B plugin-dist/ckrs/scripts/ckrs.py capabilities
python -B plugin-dist/ckrs/scripts/ckrs.py knowledge-v1 --raw .\note.txt `
  --source-id S1 --locator local:1-2 --version v1 --acl group:research `
  --consumer ckrs.research --query keyword --principal researcher `
  --group research --store-dir .\run\store
python -B plugin-dist/ckrs/scripts/ckrs.py knowledge validate-ledger `
  --ledger .\ledger.json --raw-root .\raw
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

Release verification and artifact hashes live in the repository receipts:
`releases/ckrs-0.9.0-release-receipt.json`, `releases/ckrs-0.9.0-package-manifest.json`,
`releases/ckrs-0.9.0-package-report.json`, `releases/ckrs-0.9.0-pytest-receipt.json`
and `releases/ckrs-0.9.0-install-probe.json` (all `TEST_ENV_ONLY` / `RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY`). Historical v0.7.0 and v0.6.0 receipts are preserved.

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
