# CKRS v0.6.2 — Thin Orchestration & Micro-Refactor (Owner-authorized primary release)

**Release date:** 2026-12-19 · **Channel:** main · **Tag:** v0.6.2  
**Rollback LKG:** v0.6.1 (prior formal primary release; tag/artifact/evidence preserved)  
**License:** Pending — All rights reserved until Owner specifies terms (`LICENSE-PENDING.md`, `NOTICE.md`)

## Summary

v0.6.2 promotes the reviewed thin-orchestration / micro-refactor candidate to
the primary CKRS release on `main`. It keeps Native Codex as the execution
plane for Goal, Plan and subagents; CKRS tightens entry routing, full-path
orchestration cost controls, normative-strength checks and evaluation
tooling without creating a second research runtime.

Owner authorization promotes this release to primary use and publication. It
does not erase earlier evidence verdicts or convert the held-out `INVALID`
result into a quality/cost success claim.

## Delivered changes

- **Entry routing (`CKRS_ENTRY_ROUTE_V1`)** — deterministic
  `EntryRouteCertificate` (`FULL_RESEARCH_GATE` vs `NON_RESEARCH_ATOMIC`);
  ambiguous, multi-target, comparison, false-premise, design/control/
  RCA/research work defaults to full gate; only explicit single authorized
  locator lookups remain atomic. `research-bootstrap` forces full route;
  `research-closeout` rejects atomic/uncertified/tampered route.
- **Thinner full orchestration path** — `short_fast` and `standard` profiles
  use `max_gap_rounds=1`; contract records `max_initial_lanes=2` and
  `max_total_lanes=4`; >2 subagents require brief-bound O4 gap evidence.
  Closeout integrates the completion transition; duplicate explicit
  completion verify is no longer required.
- **Hard tool-budget v2** — adds `search_batches` and
  `evidence_verify_calls` counters; `search-batch` executes only
  case-insensitive unique queries and reports submitted/executed/collapsed
  counts; over-limit refusal leaves no output and mutates no ledger.
- **Normative-strength audit** — `report-audit` checks formal modal tokens on
  lines with validated explicit locators against the cited source excerpt
  union; MUST→SHOULD / MAY→MUST mismatches fail before manifest/completion.
  Source and report normalization cover English/traditional/simplified
  Chinese negation and contrastive/affirmative edge forms.
- **Discriminating evaluation tooling** — anchored 0–3 rubric (max 24),
  frozen checklist, six calibration anchors, forced pairwise validation,
  ceiling gate v2, strict judge-bundle allowlist/digest and exclusive raw
  write-once handling.
- **Preserved native foundation** — v0.6.1 three-entry activation/probe gate,
  run-dir gate lifecycle, role/atomic boundaries, hard budgets, fail-closed
  closeout, adaptive OutcomeContract/JIT O0–O8, evidence axes and artifact
  portability remain in place.

## Verification

- **Product regression:** **141 passed in 352.91 s**
  (`releases/ckrs-0.6.2-pytest.txt`,
  `releases/ckrs-0.6.2-pytest-receipt.json`).
- **Discriminating protocol tests:** **6 passed in 0.24 s**.
- **Fresh-context independent review:** final A/B **ACCEPT**, no remaining
  P0/P1 (`research/v0.6.2-promotion-readiness-2026.12.19/process/`).
- **Pre-registered held-out three-arm experiment:** 12/12 cells valid after
  one logged same-input infrastructure retry of `cell-07`; two blind judges
  executed. **Frozen verdict: `INVALID`** — judge calibration failures
  (`CAL-PAIR-01` mismatch; j1 `CAL-02:normative_precision=0`), j1 `CASE-10`
  checklist-set schema mismatch, ceiling saturation and activation-analyzer
  gate failure. Descriptive judge arm means: ckrs062 20.00/20.50,
  ckrs061 21.25/21.75, Native 20.25/20.00 (j1/j2); descriptive cost ratios
  ckrs062/Native: activity 6.694×, elapsed 6.641×, main tokens 75.637×,
  aggregate tokens 83.234×. No quality, superiority or 2–4× cost claim.
- **Official isolated CLI install probe:** fresh isolated `CODEX_HOME`,
  `codex plugin marketplace add` / `plugin add` / `plugin list` exit 0;
  installed version `0.6.2`, `formal_release`,
  `PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`; installed tree matches
  `f7818fc220b07c58e8357669d88d4e6e1049027e222f3517470134d52d67eafa`
  (`releases/ckrs-0.6.2-install-probe.json`).
- **Extracted-ZIP/package tree match:** true; **rollback drill to v0.6.1
  LKG:** passed (`releases/ckrs-0.6.2-package-report.json`).

## GPT (ChatGPT) plugin update archive

- **File:** `releases/ckrs-0.6.2-skills-plugin.zip`
- **SHA-256:** `860ab3bc59ec359fb0ed17187203efdfd24fb020a13213a80e41a17e80772b2e`
- **Size / files:** 240,479 bytes; 50 files
- **Layout:** `plugin.json` at ZIP root; `skills/<name>/SKILL.md` for
  `research`, `knowledge-search`, `technical-investigation`; supporting
  `scripts/`, `config/`, `dependencies.json`, `README.md`; excludes `tests/`,
  `__pycache__/`, `*.pyc`, `.pytest_cache/`.
- **Package manifest SHA-256:**
  `eca6a2a94634a4f6a4b87d021b4bd3a353a2d7dc612fad182e1837c3284b7e26`
- **Package report SHA-256:**
  `52d956f4f3084e73f561e9676f0e918eafcafb5abbc09f89367c12e571dd4e3e`
- Upload this archive to GPT (ChatGPT) to update the CKRS plugin.

## Upgrade / rollback

- Update GPT CKRS plugin with the zip above; for Codex CLI use official
  `codex plugin marketplace add <repo>` + `codex plugin add ckrs@ckrs-local`.
- Roll back to LKG `v0.6.1` using tag `v0.6.1` / prior formal release zip
  `releases/ckrs-0.6.1-skills-plugin.zip`; `v0.5.0` remains older historical
  LKG. Existing tags/evidence are preserved and not rewritten.

## Evidence honesty and limits

- Held-out verdict remains **`INVALID`**; its descriptive metrics are not a
  pass and cannot be cited as superiority. Its activation-analyzer finding
  includes a lexical-count measurement limitation (skill/CLI text containing
  `NON_RESEARCH_ATOMIC`); frozen evidence is retained unchanged.
- Earlier v0.6.1 pilots remain `QUALITY_NOT_PROVEN` / `EVAL_INVALID_CEILING`;
  v0.5 public-RFC pilot remains `COST_FAIL`; v0.3.0 evaluation v2 is frozen
  historical and not reused; v0.4.1 is single-task scope.
- Local receipts are `TEST_ENV_ONLY` structural evidence
  (`host_authenticity_verified=false`), not cryptographic host authenticity or
  independent benchmark authority.
