> **v0.5.2（2026-12-21，Owner-authorized versioned promotion）：** 現行 primary 為 **v0.5.2**（v0.5.1 的 metadata/packaging additive patch：修正 `VERSION.json` `blueprint_compiler` drift、重建一致封裝）；research runtime 語意與 contract family `ckrs-v0.5.0` 不變。v0.5.1 為 rollback LKG（tag／bytes 保留，ZIP SHA-256 `14762b2a…`）；v0.5.2 tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`、ZIP SHA-256 `97cd70ca434caba1dfa214436f186f9b0a0fafa9d2a9d4f1e08231daf5a68cec`、224,596 bytes／52 files；回歸 **106 passed**、official isolated install probe、LKG v0.5.1 rollback 通過；v0.6.1／v0.6.2 仍 `DEPRECATED_COUNTEREXAMPLE`；不宣稱品質／成本優勝。

> **v0.5.1（2026-12-21，Owner-authorized versioned promotion）：** 本版為 v0.5.0 Outcome-Driven Closure 的 additive patch：read-only `aes-handoff` strict guard、AIKD reference pack、CI fixture hardening；不變更研究 runtime 語意、不恢復已棄用 v0.6.x、不宣稱品質／成本優勝。v0.5.0 的 `COST_FAIL` 與所有凍結證據原樣保留。依 `research/v0.5.1-promotion-2026-12-21/PREREG-PROTOCOL.md` 完成回歸 106 passed、identity/tree digest、extracted zip tree match、official isolated install probe、LKG v0.5.0 rollback。

# CKRS — Composable Knowledge & Research Stack

> **版本回推（2026-12-19，Owner-authorized）：** `v0.5.0` 已重新成為現行
> formal primary；`v0.6.1` 與 `v0.6.2` 已降為 **`DEPRECATED_COUNTEREXAMPLE`**
> （棄用／反例）。其 tags、ZIP、receipts 與凍結實驗證據保留可追溯性，但不得
> 作為主用、升級基線或品質／成本勝出證據；詳見 [DEPRECATIONS.md](DEPRECATIONS.md)。

**Released `main`: v0.5.2 · Primary (2026-12-21) · Owner-authorized metadata/packaging versioned promotion**
**Release tag: `v0.5.2` · Rollback LKG: `v0.5.1`（v0.5.1 tag／bytes 保留；v0.5.0 為更早歷史 LKG）· Canonical branch: `main`**

> **Release honesty note (historical v0.5.0; retained):** v0.5.0 was promoted to primary and publicly released
> under explicit Owner authorization on 2026-12-19. v0.5.1 (2026-12-21) is an additive patch on that baseline; the same evidence limits apply. Its evidence is mixed and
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

## Release status

| Item | Current state |
|---|---|
| Product | CKRS Codex plugin **v0.5.2** (`plugin-dist/ckrs/`) |
| Release | **FORMAL_RELEASED / PRIMARY** — Owner-authorized versioned promotion 2026-12-21（v0.5.0 歷史發布 2026-12-19 保留） |
| Canonical branch / tag | `main` / `v0.5.2` |
| Rollback LKG | `v0.5.1` (previous formal primary; tag and bytes preserved) |
| Release artifact | `releases/ckrs-0.5.2-skills-plugin.zip` — 224,596 bytes, 52 files, SHA-256 `97cd70ca434caba1dfa214436f186f9b0a0fafa9d2a9d4f1e08231daf5a68cec` |
| Release receipt | `releases/ckrs-0.5.2-release-receipt.json` |
| Final plugin tree SHA-256 | `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc` |
| Release tests | **106 passed** (see `releases/ckrs-0.5.2-pytest-receipt.json`) |
| Install / rollback | Official isolated CLI install tree match (`releases/ckrs-0.5.2-install-probe.json`) + LKG `v0.5.1` rollback passed |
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
  v0.6 proposals (task-adaptive O0–O2 fast path, batched queries, tool-turn
  budget, cross-RFC checklists) are recorded but **not implemented**.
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

The `version` command reports `version: 0.5.0`, `release_class: formal_release`,
`foundation_level: PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE`,
`runtime_dependency_on_pa_ases: false`, and the final plugin tree digest above.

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
