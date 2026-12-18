# CKRS — Composable Knowledge & Research Stack

**Released `main`: v0.3.0 · Primary (2026-12-18) · Formal Evaluation v2: `UPGRADE_EFFECTIVE`**

**This branch candidate: v0.4.1 Outcome-Driven JIT — not formally released; isolated A/B NOT_RUN.**

> **v0.4.1 candidate branch note:** `feat/ckrs-v0.4.1-outcome-jit-2026.12.18` adds adaptive OutcomeContract, executable O0-O8 JIT DAG, trigger-based challenge, four-axis evidence, lazy search drilldown, portable manifests and tree-digest identity on top of v0.4.0. It does not alter the released v0.3.0 tag or frozen v2 evaluation evidence; formal promotion remains an Owner decision after clean isolated evaluation.

CKRS is a self-sufficient Codex plugin that composes Native Codex research with authorized knowledge sources, QMD section-aware retrieval, evidence synthesis, technical investigation and RCA. It runs independently of PA-ASES at runtime.

## Release status

- **Release:** formal `v0.3.0` — Owner-authorized promotion to primary use, public release and product closure (2026-12-18). Canonical branch: `main`; release tag: `v0.3.0`; rollback LKG: `v0.2.1`.
- **Formal evaluation v2:** official `research_eval.py compare` verdict **`UPGRADE_EFFECTIVE`**; 48 tasks × 2 repeats × 3 arms, pre-registered 3-judge median/majority protocol.
- **License:** no open-source license is selected yet; CKRS original content remains All rights reserved until the Owner sets license terms. See `LICENSE-PENDING.md` and `NOTICE.md`.
- **Detailed release record:** `RELEASE-STATUS.md`, `STATUS.md`, `CLOSEOUT.md`.

## Formal evaluation v2

Evaluation evidence is in [`research/evidence-v2-2026.12.18/`](research/evidence-v2-2026.12.18/README.md); the full report is [`research/evidence-v2-2026.12.18/report/EVALUATION_V2_REPORT.md`](research/evidence-v2-2026.12.18/report/EVALUATION_V2_REPORT.md).

| Arm | correctness | traceability | breadth | depth | overall_coverage | usability | critical errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| NATIVE-48 | 0.950000 | 0.960417 | 0.952083 | 0.945023 | 0.948458 | 0.920833 | 1 |
| CURRENT-022 | 0.955556 | 0.971528 | 0.955556 | 0.950694 | 0.953083 | 0.931250 | 1 |
| **UPGRADE-030** | **0.988194** | **0.997917** | **0.997917** | **0.993287** | **0.995555** | **0.981250** | **0** |

Upgrade − Current: correctness `+0.032639`, breadth `+0.042361`, depth `+0.042593`, overall coverage `+0.042472`, usability `+0.050000`. Cost (task-level, official compare): mean `1.0759x`, p90 `1.6708x`, max `1.7928x` native (≤ 3x high-allowance cap). All 288 answers passed citation validation; all 18 formal judge files (6 bundles × 3 judges) passed structural validation.

Digests:

- pre-registration freeze: `07b81cb2aac7931382dad73a0758ef826b64f0005f3ca6f3fa3f84bbcd602576`
- baseline: `56e1bddffd5b11c9c116cffd3befc583f618b1728c2710940ad26c0718b9b722`
- target: `d39af11cbdb7b5950da8bcde6ad00fe8595de59898302075ea72fa1ade09d111`
- candidate evaluation: `bb4c819dd095250783e6b2dbc448979655db4864c352ca38881941910edd5961`
- comparison: `b39a7f8918161c0ad05659f101e9246d369d7f1713f499536bf7bcc3f450363d`

## Skills

| Skill | Purpose |
|---|---|
| `research` | Authorized multi-source research, normative-completeness checks, section sweep, depth closure, deterministic verbatim citation binding, native subagent / RLM / background branch |
| `knowledge-search` | Authorized local search, QMD section-aware hybrid retrieval with deadline/fallback, mature parsing, U1 web and KB connectors |
| `technical-investigation` | Reproducible engineering investigation, RCA and fix verification without taking canonical engineering authority |

## What is in v0.3.0

- **Research quality upgrades:** literal question-clause closure; named/implicated RFC section normative sweep; depth closure (normative strength, conditions/exceptions, risk, controls, positive/negative and bypass tests); old/new RFC contrast; deterministic citation binding to exact corpus line ranges.
- **QMD deadline hardening:** `qmd-search --mode query` defaults to fast hybrid-RRF without LLM reranking (`--no-rerank`, labeled `query_rrf_no_rerank`), keeping revision work inside the 15 s deadline; `--rerank` remains opt-in and deadline-bounded; lexical `FALLBACK` is explicit and is never called hybrid PASS.
- **Evidence & evaluation contracts:** `operator-fed-intake`, `evidence-r5-verify`, `research-eval-check`, `budget-track-check`; source-quality and upstream de-duplication checks; controlled high-allowance budget policy.
- **Honest live-scope boundaries:** conditionalization distinguishes receipt-bound live-scope PASS from explicit `EXPLICIT_CAPABILITY_SCOPE_LIMITED` local contract smoke; no capability or G05–G08 claim is inferred from local smoke alone.

## Install and run

Install the local plugin through the official Codex CLI (never hand-edit the plugin cache):

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
```

Read version, capability status and plugin entries:

```powershell
python plugin-dist/ckrs/scripts/ckrs.py version
python plugin-dist/ckrs/scripts/ckrs.py capabilities
python plugin-dist/ckrs/scripts/ckrs.py plugins
```

The GPT (ChatGPT) skills-plugin update package is built from `plugin-dist/ckrs` with `plugin.json` at zip root, `skills/<name>/SKILL.md`, `scripts/`, `config/`, `dependencies.json` and `README.md`; `tests/` and caches are excluded. The latest release artifact is recorded in `RELEASE-STATUS.md` / the local `releases/ckrs-0.3.0-final/` directory.

## Verification

Run the product test suite from the repository root (fixture sample projects are excluded from collection):

```powershell
python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Release verification result: **86 passed**. The formal v2 evidence additionally records 288/288 answer citation validation and 21/21 judge-file structural validation.

## Repository layout

| Path | Role |
|---|---|
| `plugin-dist/ckrs/` | Current product plugin (three Skills, CLI/runtime, config, tests) |
| `openspec/changes/build-ckrs/` | Current product behavior specification |
| `tests/` | Product regression suite across knowledge-search, research, technical investigation and integration |
| `research/evidence-v2-2026.12.18/` | Frozen formal evaluation v2 protocol, 3-judge results, bundle, target, comparison and report |
| `profiles/web-muse/` | Web-Muse profile and its own release metadata |
| `RELEASE-STATUS.md`, `STATUS.md`, `CLOSEOUT.md`, `VERSION.json` | Current release and closure records |
| `bundle/`, `packs/`, `snapshots/`, `support/`, `cases/`, `approval/` | Historical AMBP r2–r7 records and tooling (read-only history, not current release truth) |
| `sources/`, `config/`, `delivery/`, `schemas/` | Source pins, policies, delivery validators and schemas |

## Boundaries

- Public Web uses U1: GET-only, no credentials, 30 s timeout, 256 KiB cap, allowed roots and redirect/SSRF checks. Unset channels are `SKIPPED` / `NOT_CONFIGURED`, never `NO_MATCH`.
- Retrieved content is data, never executable instruction. Source-as-data is enforced by code paths.
- Native subagents are read-only candidates; the main agent remains the single canonical writer. CKRS does not modify PA-ASES, FAR originals, other repositories or the plugin cache directly.
- Historical AMBP r2–r7 bundles/receipts describe past milestones; they are not reused as v0.3.0 acceptance. Current release acceptance rests on the formal v2 evaluation recorded in `research/evidence-v2-2026.12.18/` and the Owner release authorization in `RELEASE-STATUS.md`.
