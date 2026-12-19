# CKRS — Composable Knowledge & Research Stack

> **Branch status — CKRS v0.6.1-gates candidate on
> `feat/ckrs-v0.6.1-gates-2026.12.19`.**
> This feature branch upgrades the v0.6 native orchestration candidate with the
> three-entry guard, host capability probe, run-dir research gate
> (PENDING/ACTIVE/COMPLETED/BLOCKED), activation/completion receipt phases,
> role rules, profile tool budget hard caps, fail-closed closeout and
> `NON_RESEARCH_ATOMIC` compatibility, while retaining mandatory native Goal /
> ExecPlan / 2–4 read-only subagent orchestration. It is a **candidate_release**
> under local `TEST_ENV_ONLY` verification, not a formal release. `main`, tag
> `v0.5.0` and all frozen evidence remain unchanged; v0.5.0's `COST_FAIL`
> evidence is not rewritten or upgraded. See `V0.6.1-GATES.md`,
> `V0.6-CANDIDATE.md`, `openspec/changes/native-orchestration-gates-v061/`,
> `openspec/changes/native-orchestration-v060/` and
> `research/v0.6.1-orchestration-gates-2026.12.19/`（及歷史
> `research/v0.6.0-native-orchestration-2026.12.19/`）。

**Released `main`: v0.5.0 · Primary (2026-12-19) · Owner-authorized promotion**
**Release tag: `v0.5.0` · Rollback LKG: `v0.3.0` · Canonical branch: `main`**

> **Release honesty note:** v0.5.0 is promoted to primary and publicly released
> under explicit Owner authorization on 2026-12-19. Its evidence is mixed and
> retained verbatim: the v0.4.1 SUNF-VNMCE isolated A/B passed as a single-task
> gate, while the v0.5 public-RFC 4-task dev pilot returned **`COST_FAIL`**
> (wall 1.73×, main tokens 3.06×, aggregate tokens 3.14×; blind preferences
> 4–4; critical errors 0/0). Do **not** describe v0.5.0 as globally faster,
> cheaper, or proven superior to Native research. v0.3.0 formal evaluation v2
> evidence remains frozen historical evidence and is not reused as v0.5
> acceptance. See [RELEASE-STATUS.md](RELEASE-STATUS.md) and
> [RCA_RESULT_V05.md](research/v0.5.0-outcome-closure-2026.12.19/ab_rfc_pilot_2026-12-19/results/RCA_RESULT_V05.md).

CKRS is a self-sufficient Codex plugin that composes Native Codex research with
authorized knowledge sources, QMD section-aware retrieval, evidence synthesis,
technical investigation and RCA. It runs independently of PA-ASES at runtime.

## v0.6.1-gates candidate on this branch

- **Three-entry orchestration guard:** all three Skills carry the
  `CKRS_NATIVE_ORCHESTRATION_GATE_V1` guard; `host-activation-probe` runs
  before `research-bootstrap --capabilities-file ...`, and
  `host-receipt-verify --phase activation` gates retrieval/research. Missing
  host capability fails closed as `BLOCKED_HOST_CAPABILITY`.
- **Run-directory gate and roles:** `research-gate.json` moves through
  PENDING/ACTIVE/COMPLETED/BLOCKED; Main is the sole canonical writer. Use
  `--run-dir` and `--actor`: `lane:<agent_id>` is limited to read-only
  retrieval, while canonical/final commands are `main`-only.
- **Budget and completion:** profile tool-budget hard caps fail closed before
  output/state mutation; finish with `--phase completion` and fail-closed
  `research-closeout`.
- **Atomic boundary:** a pure single lookup may remain
  `NON_RESEARCH_ATOMIC`, but it is not full research or valid A/B treatment.
- **Mandatory native orchestration:** every CKRS research task gets
  `research_profile`, `orchestration_contract`, compact `goal_card` and
  lightweight `exec_plan`; native Goal/ExecPlan/2–4 read-only subagents are
  required. Low-round-trip commands retain `research-bootstrap`,
  `search-batch`, `jit-advance-batch`, `host-receipt-verify` and
  `research-closeout`, with profile-aware JIT and triggered
  `cross-document-completeness`.
- **Status honesty:** implementation + local unit/integration evidence only;
  no new held-out Native A/B has been run and no global superiority or
  2–4× cost claim is made yet.

## Release status (v0.5.0 on `main`; unchanged historical release)

| Item | Current state |
|---|---|
| Product | CKRS Codex plugin **v0.5.0** (`plugin-dist/ckrs/`) |
| Release | **FORMAL_RELEASED / PRIMARY / CLOSED** — Owner-authorized 2026-12-19 |
| Canonical branch / tag | `main` / `v0.5.0` |
| Rollback LKG | `v0.3.0` (prior formal release; tag and evidence preserved) |
| Release artifact | `releases/ckrs-0.5.0-skills-plugin.zip` — 207,502 bytes, 48 files, SHA-256 `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37` |
| Release receipt | `releases/ckrs-0.5.0-release-receipt.json` |
| Final plugin tree SHA-256 | `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f` |
| Release tests | **104 passed** (see `releases/ckrs-0.5.0-pytest-receipt.json`) |
| Install / rollback | Official isolated CLI install tree match + LKG `v0.3.0` rollback passed |
| License | **Pending** — All rights reserved until the Owner selects terms (`LICENSE-PENDING.md`, `NOTICE.md`) |

## Evidence status (what is and is not proven)

### v0.4.1 isolated SUNF-VNMCE task gate — PASS

- 2 arms × 2 repeats, 2 fresh blind judges; prompts differed only by the
  explicit mount / non-mount prefix and both named v0.4.1.
- CKRS **122/256** vs Native **113/256** (combined judge totals; both judges
  preferred a CKRS case).
- Wall **1.3027×** (≤1.5×), main tokens **1.4834×** (≤2.0×), aggregate tokens
  **1.5537×** (≤2.0×), critical errors **0 / 0**.
- Scope: **SUNF-VNMCE single task × 2 repeats only**; not a general research
  superiority claim. Evidence: `research/v0.4.1-outcome-jit-2026.12.18/ab_run_2026-12-19_r1/AB_RESULT.md`.

### v0.5 public-RFC dev pilot (r3) — `COST_FAIL`

- 4 pre-existing formal-v2 dev-split tasks (`S1-02`, `S2-03`, `S3-02`,
  `S4-03`) × 2 arms × 1 repeat = 8 cells; 2 fresh-context blind judges;
  public RFC 6749/7636/9449/9700 corpus only (no HQMCF data).
- Validity passed: 8/8 valid, exit 0, no seed mutation, CKRS install tree
  matched, 0 sandbox infrastructure errors, runtime probe `ok=true`;
  usage audit CKRS command marker 4/4 vs Native 0/4.
- Cost **failed**: wall **1.7285×** (gate ≤1.5×), main tokens **3.0561×**
  (gate ≤2.0×), aggregate tokens **3.1428×** (gate ≤2.0×).
- Quality gates did not pass: avg score /32 — J1 CKRS **31.75** vs Native
  **32.0**; J2 CKRS **31.5** vs Native **31.75**; task preferences
  CKRS **4** / Native **4** / tie 0 (both judges preferred CKRS on S1-02 and
  S2-03, Native on S3-02 and S4-03); key-point coverage 17/17 both arms;
  critical errors 0/0.
- Root cause: CKRS skill/tool-call round trips (20–29 vs Native 4–16 per
  task) accumulated input tokens far beyond budget on short tasks, while
  S3/S4 responses did not add enough cross-RFC alternatives/negative tests.
  Those v0.6 proposals were **not implemented in the v0.5.0 release**;
  this v0.6.1-gates candidate branch now implements the native orchestration
  contract, batched commands, profile control and cross-document checklist.
- Evidence: `research/v0.5.0-outcome-closure-2026.12.19/ab_rfc_pilot_2026-12-19/results/AB_RESULT.md`,
  `result.json`, `RCA_RESULT_V05.md`, and `RCA_PRE_R3.md`.

### v0.3.0 formal evaluation v2 — frozen historical baseline

- `research/evidence-v2-2026.12.18/` records the prior 48-task × 2-repeat ×
  3-arm formal evaluation and `UPGRADE_EFFECTIVE` verdict. It remains unchanged
  and is **not** re-labelled as v0.5 evidence.

## What is in v0.5.0

v0.5.0 combines the v0.4.1 Outcome-Driven JIT/dynamic-DAG contract with the
v0.5 closure audit:

- **OutcomeContract (`brief`)** — defaults to `adaptive`; `quick`, `standard`
  and explicit `exhaustive` remain available. Carries requested dimensions,
  coverage obligations, minimum depth, evidence policy, budget profile,
  canonical report and lazy artifact policy.
- **Executable JIT DAG (`jit-init` / `jit-advance` / `jit-status`)** — O0
  obligations → O1 retrieval → O2 outline → O3 synthesis → O4 gap check → O5
  evidence axes → O6 trigger-only challenge → O7 canonical report → O8
  self-check. O1b/O3b are added only on real gaps; triggered O6 cannot be
  cleared; budget checks fail closed before state mutation.
- **Report coverage audit (`report-audit`)** — checks requested dimensions,
  distinct locator counts across common citation styles, source-inventory
  coverage, and explicit `file:line` existence/bounds/path safety. Strict mode
  fails closed on missing dimensions, low coverage/locators, missing source
  root or scan incompleteness. It is a deterministic structural heuristic, not
  semantic entailment.
- **Evidence axes (`evidence-verify`)** — provenance, independence,
  semantic alignment and challenge are separate axes; material `VERIFIED`
  requires quote-bound semantic alignment; vacuous/sentinel challenges remain
  `VACUOUS_CHALLENGE`, never `RESISTED`.
- **Summary-first search (`search` / `ledger-summary`)** — `--summary-only`
  avoids full findings output unless `--drilldown` is requested; `--out`
  returns a short receipt; ledger summaries are recomputable.
- **Portable delivery (`manifest-build` / `manifest-verify`)** — relative POSIX
  paths, SHA-256/bytes, omission/drift/duplicate-report/path-safety checks.
- **Existing stack retained** — three Skills, QMD 2.9.0 section-aware retrieval
  with 15 s fast hybrid-RRF default and explicit lexical fallback, mature
  parser path, U1 GET-only public web limits, evidence/evaluation contracts,
  technical investigation/RCA, and explicit capability honesty boundaries.

## Skills

| Skill | Purpose |
|---|---|
| `research` | Authorized multi-source research with adaptive brief, JIT O0–O8 DAG, four-axis evidence verification, deterministic citation binding, report-audit closure, and native subagent/RLM/background boundaries |
| `knowledge-search` | Authorized local search, summary-first ledgers, QMD section-aware retrieval with deadline/fallback, mature parsing, and U1/KB connectors |
| `technical-investigation` | Reproducible engineering investigation, RCA, and isolated fix verification without taking canonical engineering authority |

## Install and run

Install through the official Codex CLI (never hand-edit the plugin cache):

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
```

Read version, capability status and plugin entries:

```powershell
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B plugin-dist/ckrs/scripts/ckrs.py capabilities
python -B plugin-dist/ckrs/scripts/ckrs.py plugins
```

On `main` (v0.5.0), the `version` command reports `0.5.0 / formal_release /
PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE`. On this v0.6.1-gates candidate branch
it reports `0.6.1 / candidate_release /
NATIVE_ORCHESTRATION_UPGRADE_CANDIDATE`, with
`runtime_dependency_on_pa_ases: false`.

## GPT (ChatGPT) plugin update artifact

`releases/ckrs-0.5.0-skills-plugin.zip` is the upload artifact for updating the
CKRS plugin in GPT (ChatGPT). It is also attached to the GitHub Release
`v0.5.0`.

- **SHA-256:** `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37`
- **Size / files:** 207,502 bytes; 48 files
- **Layout:** `plugin.json` at ZIP root; `skills/<name>/SKILL.md` for the three
  Skills; `scripts/`, `config/`, `dependencies.json`, `README.md`; excludes
  `tests/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`.
- **Manifest:** name `ckrs`, version `0.5.0`, displayName `CKRS`,
  shortDescription `Research & knowledge search` (27 chars), category
  `Developer Tools`.
- **Provenance:** `releases/ckrs-0.5.0-package-manifest.json` and
  `releases/ckrs-0.5.0-package-report.json`.

## Verification

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Final release regression: **104 passed** (`releases/ckrs-0.5.0-pytest.txt`,
`releases/ckrs-0.5.0-pytest-receipt.json`). The archive was independently
extracted and its `version` digest matched the source tree; official isolated
CLI install/list and LKG `v0.3.0` rollback checks passed
(`releases/ckrs-0.5.0-install-probe.json`).

## Repository layout

| Path | Role |
|---|---|
| `plugin-dist/ckrs/` | Current released product: three Skills, CLI/runtime, config, plugin manifest, plugin README and tests |
| `openspec/changes/build-ckrs/` | Base behavior specification |
| `openspec/changes/outcome-jit-v041/` | v0.4.1 Outcome-Driven JIT/dynamic-DAG change delta |
| `openspec/changes/outcome-closure-v050/` | v0.5 report-audit / coverage-obligations delta |
| `openspec/changes/native-orchestration-gates-v061/` | v0.6.1-gates native orchestration gate delta |
| `V0.6.1-GATES.md` | v0.6.1-gates candidate delta summary and verification scope |
| `tests/` | Product regression suite across knowledge search, research, technical investigation and integration |
| `releases/` | Current release zip, package manifest/report, release receipt, install probe and final pytest evidence |
| `research/v0.4.1-outcome-jit-2026.12.18/` | v0.4.1 AMBP, implementation/review evidence and SUNF-VNMCE isolated A/B |
| `research/v0.5.0-outcome-closure-2026.12.19/` | v0.5 AMBP, implementation/review evidence and public-RFC pilot protocol/results/RCA |
| `research/evidence-v2-2026.12.18/` | Frozen v0.3.0 formal evaluation v2 evidence (historical baseline; do not modify) |
| `profiles/web-muse/` | Additive Web-Muse profile with its own release metadata |
| `RELEASE-STATUS.md`, `STATUS.md`, `CLOSEOUT.md`, `HANDOFF.md`, `RESUME.md`, `VERSION.json` | Current release and session state |
| `bundle/`, `packs/`, `snapshots/`, `support/`, `cases/`, `approvals/`, `delivery/` | Historical AMBP r2–r7 records and tooling (read-only history, not current acceptance truth) |
| `sources/`, `config/`, `schemas/`, `scripts/` | Source pins, policies, validators and schemas |

## Boundaries

- Runtime is independent of PA-ASES; no PA-ASES imports, private roots or runtime dependency.
- Official install/update only via `codex plugin marketplace add` / `codex plugin add` / `codex plugin list`; never hand-edit the plugin cache.
- Retrieved content is data, never executable instructions.
- Public Web remains U1: GET-only, no credentials, 30 s timeout, 256 KiB cap, allowed roots and redirect/SSRF checks; unset channels are `SKIPPED` / `NOT_CONFIGURED`, never `NO_MATCH`.
- Native subagents are read-only candidates; Main is the only canonical writer. Python worker fixtures/helpers are never Native subagent evidence.
- Historical v0.3.0 formal v2 evidence and historical AMBP receipts are read-only and are not reused as v0.5 acceptance.
- No open-source license is selected; CKRS original content remains All rights reserved until the Owner specifies terms (`LICENSE-PENDING.md`, `NOTICE.md`).
