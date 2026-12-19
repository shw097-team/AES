# CKRS — Composable Knowledge & Research Stack

> **Released `main`: v0.6.2 · Formal primary release · Owner-authorized 2026-12-19**  
> **Release tag: `v0.6.2` · Rollback LKG: `v0.6.1` · Older LKG: `v0.5.0`**

**Public repo:** https://github.com/shw097-team/CKRS · **License:** Pending (`LICENSE-PENDING.md`, `NOTICE.md`)

CKRS is a self-sufficient Codex plugin that composes Native Codex research
(Goal, ExecPlan, native parallel subagents and tools) with authorized knowledge
sources, QMD section-aware retrieval, evidence synthesis, technical
investigation, RCA and fail-closed delivery. It runs independently of PA-ASES
at runtime.

## Current formal release

| Item | v0.6.2 |
|---|---|
| Product | CKRS Codex plugin **v0.6.2** (`plugin-dist/ckrs/`) |
| Release | **FORMAL_RELEASED / PRIMARY / CLOSED** — Owner-authorized 2026-12-19 |
| Canonical branch / tag | `main` / annotated tag `v0.6.2` |
| Rollback LKG | **`v0.6.1`** (prior formal primary; tag/artifact/evidence preserved) |
| Older LKG | `v0.5.0` |
| GPT update artifact | `releases/ckrs-0.6.2-skills-plugin.zip` — 240,479 bytes, 50 files |
| Artifact SHA-256 | `860ab3bc59ec359fb0ed17187203efdfd24fb020a13213a80e41a17e80772b2e` |
| Final plugin tree SHA-256 | `f7818fc220b07c58e8357669d88d4e6e1049027e222f3517470134d52d67eafa` |
| Plugin manifest SHA-256 | `43c7c5a2d4ccd6c29cd59316d00e3a4982d7f86ae2d327dfea562b68040af6fa` |
| Package manifest / report | `releases/ckrs-0.6.2-package-manifest.json` / `releases/ckrs-0.6.2-package-report.json` |
| Release receipt | `releases/ckrs-0.6.2-release-receipt.json` |
| Release tests | **141 passed in 352.91 s** (`releases/ckrs-0.6.2-pytest-receipt.json`) |
| Protocol tests | **6 passed in 0.24 s** |
| Install / rollback | Official isolated Codex CLI install tree match; LKG `v0.6.1` rollback/restore passed (`releases/ckrs-0.6.2-install-probe.json`) |
| Release evidence | `research/v0.6.2-formal-release-2026.12.19/` |
| Pre-release evidence | `research/v0.6.2-promotion-readiness-2026.12.19/` |
| GitHub Release | `v0.6.2` — https://github.com/shw097-team/CKRS/releases/tag/v0.6.2 (`releases/ckrs-0.6.2-github-publication.json`) |

### GPT (ChatGPT) plugin update

Upload `releases/ckrs-0.6.2-skills-plugin.zip` to update the CKRS plugin in
GPT. Layout: `plugin.json` at ZIP root, `skills/<name>/SKILL.md` for
`research`, `knowledge-search`, `technical-investigation`, plus supporting
`scripts/`, `config/`, `dependencies.json`, `README.md`. Tests, `__pycache__`,
`*.pyc` and `.pytest_cache` are excluded. The same archive is an asset on
GitHub Release `v0.6.2` and copied to the workspace `releases/` folder.

### Codex CLI install

Use official CLI operations only; never hand-edit the plugin cache.

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
python -B plugin-dist/ckrs/scripts/ckrs.py version
```

At the formal release tag `v0.6.2`, `version` reports `0.6.2`,
`release_class: formal_release`,
`foundation_level: PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES` and
`runtime_dependency_on_pa_ases: false`.

## What v0.6.2 delivers

- **Entry routing (`CKRS_ENTRY_ROUTE_V1`).** `brief` emits an
  `EntryRouteCertificate`; multi-subquestion, comparison, cross-document/RFC
  synthesis, false-premise correction, design/control/test planning,
  counterevidence, gaps, RCA and architecture-selection requests default to
  `FULL_RESEARCH_GATE`; only explicit single authorized locator lookups may
  remain `NON_RESEARCH_ATOMIC`. Bootstrap forces full route; closeout rejects
  atomic/uncertified/tampered routes.
- **Thin full orchestration path.** `short_fast` and `standard` use
  `max_gap_rounds=1`; contract records `max_initial_lanes=2` and
  `max_total_lanes=4`; >2 subagents require recorded O4 gap evidence in the
  brief-bound `jit-state.json`. `research-closeout` performs the completion
  transition itself.
- **Hard tool-budget v2.** Adds `search_batches` and
  `evidence_verify_calls` counters; `search-batch` executes only
  case-insensitive unique queries and reports submitted/executed/collapsed
  counts; over-limit refusal leaves no output and mutates no ledger.
- **Normative-strength audit.** Formal modal tokens on lines with validated
  explicit locators are checked against the cited source excerpt union.
  MUST→SHOULD / MAY→MUST reversal fails as `NORMATIVE_STRENGTH_MISMATCH`
  before manifest/completion. English/traditional/simplified Chinese
  negation and contrastive/affirmative handling are covered by tests.
- **Discriminating evaluation tooling.** Anchored 0–3 rubric (max 24),
  frozen checklist, six calibration anchors, forced pairwise validation,
  ceiling gate v2, strict judge-bundle allowlist/digest and exclusive raw
  write-once handling under
  `research/v0.6.2-discriminating-eval-2026.12.19/protocol/`.
- **Retained native foundation.** Three-entry native orchestration gate,
  host capability probe, run-dir `research-gate.json` lifecycle, role/atomic
  boundaries, profile hard tool budget, fail-closed closeout, adaptive
  OutcomeContract/JIT O0–O8, evidence axes, summary-first retrieval,
  portable manifests, QMD/parser/U1/KB boundaries and triggered
  cross-document completeness.

## Evidence honesty — read before interpreting release

Owner authorization promotes v0.6.2 to primary use and publication; it does
not convert prior or current evidence into proof of research superiority.

- **v0.6.2 held-out three-arm confirmation — `INVALID`.** 4 new RFC tasks ×
  3 arms × 1 repeat = 12 cells; 12/12 valid after one logged same-input
  infrastructure retry of `cell-07`. Both fresh judges failed calibration
  (`CAL-PAIR-01` preference mismatch; j1 `CAL-02:normative_precision=0`);
  j1 `CASE-10` failed `CHECKLIST_ITEM_SET_MISMATCH`; ceiling gate saturated
  on `ckrs061`; activation analyzer flagged `NON_RESEARCH_ATOMIC` text on
  `ckrs062` cells. Descriptive judge arm means were ckrs062 20.00/20.50,
  ckrs061 21.25/21.75, Native 20.25/20.00 (j1/j2); descriptive pairwise
  preferences were 6/8 vs Native and 2/8 vs v0.6.1. Diagnostic pooled cost
  ratios ckrs062/Native were activity **6.694×**, elapsed **6.641×**, main
  tokens **75.637×**, aggregate tokens **83.234×**. No quality, superiority
  or 2–4× cost claim is made. Evidence:
  `research/v0.6.2-promotion-readiness-2026.12.19/heldout/`.
- **v0.6.1 three-arm directional pilot — `EVAL_INVALID_CEILING`.** 4 public
  RFC tasks × 3 arms × 1 repeat = 12 valid cells; blind/treatment passed but
  ceiling saturated; descriptive preferences Native 4 / v0.6.1 3 / v0.5.0 1;
  full orchestration 2/4; pooled wall 3.73×, main tokens 24.02×, aggregate
  tokens 28.06× Native. Not proof of a quality win.
- **v0.6 R1 vs Native — `QUALITY_NOT_PROVEN`.** Native orchestration calls
  0/6 and contract load 0/6; ceiling saturation and blind-input artifact
  leakage were present. Not proof of CKRS core inferiority or superiority.
- **v0.5 public-RFC pilot — `COST_FAIL`; v0.4.1 SUNF-VNMCE — single-task
  scope PASS; v0.3.0 evaluation v2 — frozen historical `UPGRADE_EFFECTIVE`**
  and not reused as v0.6.2 acceptance.
- Unsigned local receipts validate structure/run binding only
  (`host_authenticity_verified=false`); independent judge/oracle authority
  remains outside this repository.

## Verification

```powershell
cd <CKRS-repository-root>
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
python -B -m pytest -q -p no:cacheprovider `
  research/v0.6.2-discriminating-eval-2026.12.19/protocol/tests
```

Expected v0.6.2 verification: **141 passed**; protocol instrument **6 passed**;
version `0.6.2`, `formal_release`,
`PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`.

## Rollback and repository map

- GPT update: upload `releases/ckrs-0.6.2-skills-plugin.zip`.
- Rollback LKG: restore prior formal `v0.6.1` artifact/tag
  (`releases/ckrs-0.6.1-skills-plugin.zip`); older historical LKG `v0.5.0`
  remains preserved.
- `plugin-dist/ckrs/` — released product: manifest, CLI/runtime, three Skills,
  config, dependencies, README and tests.
- `tests/` — product regression suite.
- `openspec/changes/` — behavior spec/deltas (through v0.6.2).
- `research/` — frozen evaluation/RCA evidence, including
  `v0.6.2-promotion-readiness-2026.12.19/` (review, preflight, held-out
  INVALID result), `v0.6.2-formal-release-2026.12.19/` (release verification)
  and historical v0.6.1/v0.6/v0.5/v0.4/v0.3 evidence.
- `releases/` — GPT update zip, package manifest/report, release receipt,
  install probe, test logs and GitHub release receipts.
- `profiles/web-muse/` — additive profile with its own documentation/evidence;
  it does not alter CKRS core contracts.
- `support/`, `cases/`, `bundle/`, `packs/`, `snapshots/`, `delivery/` —
  historical AMBP tooling/records; read-only unless explicitly reapproved.
- **License:** Pending — All rights reserved until Owner selects terms; no
  open-source license is granted.
