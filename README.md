# CKRS — Composable Knowledge & Research Stack

> **Current candidate checkout: v0.6.2 (thin orchestration / micro-refactor)**
> on feature branch `feat/ckrs-v0.6.2-thin-microrefactor-2026.12.19`; it is
> **not merged to `main`**. It is `candidate_release`, not a formal release:
> no v0.6.2 tag, ZIP or GitHub Release exists. `main` and the formal primary
> release remain **v0.6.1** below; rollback LKG remains **v0.5.0**. Candidate
> scope and evidence: `V0.6.2-THIN-MICROREFACTOR.md`,
> `research/v0.6.2-thin-microrefactor-2026.12.19/`.

**Released `main`: v0.6.1 · Formal primary release · Owner-authorized 2026-12-19**  
**Release tag: `v0.6.1` · Rollback LKG: `v0.5.0` · Canonical branch: `main`**  
**Public repo:** https://github.com/shw097-team/CKRS · **License:** Pending (`LICENSE-PENDING.md`, `NOTICE.md`)

CKRS is a self-sufficient Codex plugin that composes Native Codex research
(Goal, ExecPlan, native parallel subagents and tools) with authorized knowledge
sources, QMD section-aware retrieval, evidence synthesis, technical
investigation, RCA and fail-closed delivery. It runs independently of PA-ASES
at runtime.

## Current release

| Item | v0.6.1 |
|---|---|
| Product | CKRS Codex plugin **v0.6.1** (`plugin-dist/ckrs/`) |
| Release | **FORMAL_RELEASED / PRIMARY / CLOSED** — Owner-authorized 2026-12-19 |
| Canonical branch / tag | `main` / annotated tag `v0.6.1` |
| Rollback LKG | **`v0.5.0`** (prior formal primary release; tag/evidence preserved) |
| GPT update artifact | `releases/ckrs-0.6.1-skills-plugin.zip` — 230,157 bytes, 50 files |
| Artifact SHA-256 | `53a021dbd9134c2e654b297e0d768aed747cf3f3c3a8de8ece26e9900d4a09ad` |
| Final plugin tree SHA-256 | `3e1a11d33d496e24f68584097fd93e814373954d409305be408509c15c8ec3cd` |
| Plugin manifest SHA-256 | `244ce19c2035dc11b967cfaff233eb82f08ee55ae3634ff48a7c5ffb53b8b201` |
| Release receipt | `releases/ckrs-0.6.1-release-receipt.json` |
| Package manifest / report | `releases/ckrs-0.6.1-package-manifest.json` / `releases/ckrs-0.6.1-package-report.json` |
| Release tests | **124 passed in 195.83 s** (`releases/ckrs-0.6.1-pytest-receipt.json`) |
| Install / rollback | Official isolated Codex CLI install tree match; LKG `v0.5.0` rollback/restore passed (`releases/ckrs-0.6.1-install-probe.json`) |
| Release evidence | `research/v0.6.1-orchestration-gates-2026.12.19/` (AMBP, protocol gates, review/RCA, tests, FDE acceptance) |
| GitHub Release | https://github.com/shw097-team/CKRS/releases/tag/v0.6.1 |

### GPT (ChatGPT) plugin update

Upload `releases/ckrs-0.6.1-skills-plugin.zip` to update the CKRS plugin in
GPT. Layout: `plugin.json` at ZIP root, `skills/<name>/SKILL.md` for
`research`, `knowledge-search`, `technical-investigation`, plus supporting
`scripts/`, `config/`, `dependencies.json`, `README.md`. Tests, `__pycache__`,
`*.pyc` and `.pytest_cache` are excluded. The same archive is attached to
GitHub Release `v0.6.1` and copied to the workspace `releases/` folder.

### Codex CLI install

Use official CLI operations only; never hand-edit the plugin cache.

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
python -B plugin-dist/ckrs/scripts/ckrs.py version
```

At the formal release tag `v0.6.1`, `version` reports `0.6.1`,
`release_class: formal_release`,
`foundation_level: PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`. The current
v0.6.2 candidate checkout reports `0.6.2`, `release_class: candidate_release`,
`foundation_level: CANDIDATE_THIN_ORCHESTRATION_MICROREFACTOR`; both report
`runtime_dependency_on_pa_ases: false`.

## What v0.6.1 delivers

- **Three-entry native orchestration gate (`CKRS_NATIVE_ORCHESTRATION_GATE_V1`).**
  All three Skills enforce: `host-activation-probe` ->
  `research-bootstrap --capabilities-file ...` -> Native Goal/ExecPlan + 2–4
  read-only native subagents -> `host-receipt-verify --phase activation` before
  gated retrieval/research, then `--phase completion` and `research-closeout`.
- **Host capability probe and retryable blocked bootstrap.** Missing
  Goal/Plan/subagent capability returns `BLOCKED_HOST_CAPABILITY`; READY
  bootstrap requires `--capabilities-file` and fails closed before writing
  brief/JIT/lanes/gate.
- **Run-dir research gate lifecycle.** `research-gate.json` tracks
  PENDING/ACTIVE/COMPLETED/BLOCKED; ACTIVE/COMPLETED cross-check activation/
  completion receipt hashes. Missing, deleted, tampered or downgraded gates
  fail closed (`ACTIVATION_REQUIRED` / `ACTIVATION_STALE`).
- **Roles and `NON_RESEARCH_ATOMIC` boundary.** Main is sole canonical writer;
  explicit `lane:<agent_id>` is read-only retrieval only and lifecycle/final
  commands reject lane actors. Local `--actor` is declarative defense-in-depth;
  harness/rollout is authoritative. Dispatcher gates/budgets `search`,
  `search-batch`, `engineering-research`, `qmd-search`, `kb-search`,
  `web-fetch`, `rca-*`, `evidence-*`; raw calls without `--run-dir` are labeled
  `NON_RESEARCH_ATOMIC` and are not full research or valid A/B treatment.
- **Hard profile tool budget.** `tool-budget.json` atomically enforces
  short_fast/standard/deep caps on search rounds, queries, drilldowns and gated
  calls; duplicate queries charged once; refusal does not mutate counters or
  leave output.
- **Fail-closed closeout and parser hardening.** Closeout records completion
  only after report-audit, ledger-summary, manifest-build and manifest-verify
  pass; all `JsonParser` subclasses disable argument abbreviation.
- **Research stack capabilities retained.** Adaptive OutcomeContract, JIT
  O0–O8 dynamic DAG with O1b/O3b gaps and trigger-only O6, four-axis evidence
  verification, summary-first search/batch, report-audit, portable manifests,
  QMD/parser/U1/KB boundaries and triggered cross-document completeness.
- **Protocol hardening helpers.** `research/v0.6.1-orchestration-gates-2026.12.19/protocol/`
  contains blind-input audit/sanitize, treatment-order and ceiling/non-finite
  score gates.

## Evidence honesty — read before interpreting release

Owner authorization promotes v0.6.1 to primary use and publication; it does not
convert earlier evidence into proof of superiority.

- **v0.6 R1 vs Native — `QUALITY_NOT_PROVEN`.** Native orchestration tool
  calls were 0/6 and the mandatory contract loaded in 0/6 CKRS cells; judge
  ceiling saturation and 5/6 blind-input artifact leakage were present.
  Combined scores were CKRS 376 vs Native 375; preference votes Native 6 /
  CKRS 4 / tie 2. This is not proof that CKRS core research capability is
  inferior, nor proof of superiority.
- **v0.5 public-RFC dev pilot — `COST_FAIL`.** 4 dev tasks × 2 arms × 1
  repeat; no global speed/cost claim.
- **v0.4.1 SUNF-VNMCE task gate — PASS (single-task scope only).**
- **v0.3.0 formal evaluation v2 — `UPGRADE_EFFECTIVE` frozen historical
  evidence**, not reused as v0.6.1 acceptance.
- **v0.6.1 three-arm directional pilot — `EVAL_INVALID_CEILING`.** 4 public-RFC
  tasks × 3 arms × 1 repeat = 12 valid cells; blind and treatment gates
  passed, but both judges saturated the rubric. Descriptive combined
  preferences were Native 4 / v0.6.1 3 / v0.5.0 1; v0.6.1 full orchestration
  ran on 2/4 cells; pooled ratios were wall 3.73×, main tokens 24.02×,
  aggregate tokens 28.06× Native. This fills the executed-test-evidence gap
  but proves no quality win.
- **v0.6.2 held-out three-arm confirmation — `INVALID`.** 4 new RFC tasks ×
  3 arms × 1 repeat = 12 cells; 12/12 valid after one logged same-input
  infrastructure retry of `cell-07`. Frozen aggregator verdict is `INVALID`:
  both judges failed calibration (`CAL-PAIR-01` preference mismatch; j1 also
  zero score on `CAL-02:normative_precision`), j1 `CASE-10` failed
  `CHECKLIST_ITEM_SET_MISMATCH`, the ceiling gate saturated on `ckrs061`, and
  the activation analyzer flagged `NON_RESEARCH_ATOMIC` text on `ckrs062`
  cells. Descriptive diagnostic ratios for `ckrs062` vs Native were activity
  6.694×, elapsed 6.641×, main tokens 75.637×, aggregate tokens 83.234×. No
  quality, superiority or 2–4× cost claim is made. Evidence:
  `research/v0.6.2-promotion-readiness-2026.12.19/heldout/`.
- **No held-out formal Native A/B was run for v0.6.1.** No global quality,
  speed or 2–4× cost superiority claim is made. Unsigned local receipts
  validate structure/run binding only (`host_authenticity_verified=false`);
  the independent judge/oracle authority remains outside this repository.

Evidence: `research/v0.6.1-orchestration-gates-2026.12.19/process/RCA_REPORT_v06_vs_native.md`,
`RCA_FIX_REGRESSION.md`, `FRESH_REVIEW.md`, `FDE_ACCEPTANCE.json`; three-arm
pilot record: `research/v0.6.1-three-arm-2026.12.19/`.

## Verification

```powershell
cd <CKRS-repository-root>
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Expected release verification: **124 passed**. Protocol helper tests:
`python -B -m pytest -q -p no:cacheprovider research/v0.6.1-orchestration-gates-2026.12.19/protocol/tests`
→ **6 passed**.

v0.6.2 candidate verification (feature branch, final post-R10 independent
review `ACCEPT`, no open P0/P1): **141 product tests passed in 337.26 s**;
`research/v0.6.2-discriminating-eval-2026.12.19/protocol/tests` → **6 passed
in 0.23 s**; candidate tree
`8e4ea1df31bcf0635aae915fad092413eb5f810f6dcc1fde44e390e460365394`.
Promotion-readiness evidence (including final fresh reviews, preregistered
held-out protocol/preflight results and release rehearsal) lives under
`research/v0.6.2-promotion-readiness-2026.12.19/`; earlier v0.6.2 candidate
history remains under `research/v0.6.2-thin-microrefactor-2026.12.19/`.

## Additive Muse (web-muse) profile

`profiles/web-muse/` is an additive profile with its own documentation,
versioning and release metadata; it does not alter the CKRS core/Codex plugin
contracts above. See `profiles/web-muse/README.md` and
`profiles/web-muse/RELEASE-STATUS.md` for its scope and evidence.

## Repository map

- `plugin-dist/ckrs/` — released product: manifest, CLI/runtime, three Skills,
  config, dependencies, README and plugin tests.
- `tests/` — product regression suite.
- `openspec/changes/` — base behavior spec and deltas (including
  `native-orchestration-gates-v061/` and `native-orchestration-v060/`).
- `research/` — frozen evaluation/RCA evidence; v0.6.1 evidence includes AMBP,
  protocol gates, fresh review, FDE acceptance and release/push readbacks.
- `releases/` — GPT update zip, package manifest/report, release receipt,
  install probe and regression evidence.
- `profiles/web-muse/` — additive Muse profile.
- `support/`, `cases/`, `bundle/`, `packs/`, `snapshots/`, `delivery/` —
  historical AMBP tooling/records; read-only unless explicitly reapproved.

## Upgrade, rollback and license

- GPT: upload the release zip above.
- Codex CLI: update via official `codex plugin` commands and verify `version`.
- Rollback: restore previous formal LKG `v0.5.0` (tag `v0.5.0`, prior release
  zip/receipt preserved); `v0.3.0` remains older historical LKG evidence.
- License: **Pending** — All rights reserved until the Owner selects terms;
  no open-source license is granted.
