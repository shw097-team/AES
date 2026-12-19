# CKRS Release Status — v0.6.1 (2026-12-19)

## Current candidate checkout — v0.6.2 (feature branch; not released, not merged to main)

- **Version:** `0.6.2` — `candidate_release` /
  `CANDIDATE_THIN_ORCHESTRATION_MICROREFACTOR`.
- **Scope:** deterministic entry-route certificate, thinner full-orchestration
  path and wave/gap caps, budget v2 counters + actual search-batch dedupe,
  closeout-integrated completion transition, normative-strength audit and
  discriminating evaluation tooling.
- **Not released:** no `v0.6.2` tag, release archive or GitHub Release; formal
  primary release on `main` and rollback remain **v0.6.1** / **v0.5.0**.
- **Branch:** `feat/ckrs-v0.6.2-thin-microrefactor-2026.12.19` (separate from
  `main`; main merge requires separate Owner authorization).
- **Evidence:** `research/v0.6.2-thin-microrefactor-2026.12.19/` and
  `research/v0.6.2-discriminating-eval-2026.12.19/`.

## Current release

- **Version:** `0.6.1`
- **Status:** **Owner-authorized formal release — Primary use / Public release / Product closure COMPLETE**
- **Canonical branch:** `main` (`https://github.com/shw097-team/CKRS`)
- **Release tag:** annotated tag `v0.6.1`
- **Rollback LKG:** `v0.5.0` (prior formal primary release; tag/evidence preserved)
- **Release artifact:** `releases/ckrs-0.6.1-skills-plugin.zip`
- **SHA-256 / size / files:** `53a021dbd9134c2e654b297e0d768aed747cf3f3c3a8de8ece26e9900d4a09ad` / 230,157 bytes / 50 files
- **Final plugin tree SHA-256:** `3e1a11d33d496e24f68584097fd93e814373954d409305be408509c15c8ec3cd`
- **Plugin manifest SHA-256:** `244ce19c2035dc11b967cfaff233eb82f08ee55ae3634ff48a7c5ffb53b8b201`
- **GitHub Release:** `v0.6.1` — https://github.com/shw097-team/CKRS/releases/tag/v0.6.1
- **License:** Pending — All rights reserved until Owner selects terms (`LICENSE-PENDING.md`, `NOTICE.md`).

## Owner authorization (2026-12-19)

> 你把CKRS v0.6.1的zip產出，供用戶對GPT的CKRS外掛程式進行升級；
> 你使用憑證把CKRS v0.6.1升格為主用並發布，併入MAIN，連帶把zip和相關測試證據也上推；
> 然後把REPO首頁的README和AGENTS，進行CKRS v0.6.1對應的完整重構升級。
> 你必須檢查本SESSION的執行內容，過審的項目是否已經「從候選升格為主用」&「上推、併入主MANI和本地指定資料夾」?或是有被錯誤放進「可棄層或候選層」?
> 你必須進行本SESSION的完整本地「工程衛生整理」，對執行過程產生的相關檔案進行適當的歸位，或符合生命週期的刪除。
> 你最後必須進行本SESSION的完整「結案、移交」，並產出完整CLOSEOUT和HANDOFF，讓我能在全新SESSION繼續執行未完的項目。

## Release decision and evidence honesty

Owner authorization promotes v0.6.1 to primary use and publication. It is an
Owner-authorized release decision, not a claim that universal research
superiority gates were met. The evidence verdicts are retained verbatim:

- **v0.6-vs-Native R1: `QUALITY_NOT_PROVEN`.** Native orchestration tool calls
  were 0/6 and mandatory contract load 0/6; combined scores CKRS 376 vs Native
  375; preference Native 6 / CKRS 4 / tie 2; ceiling saturation and 5/6
  blind-input artifact leakage invalidated strict directional interpretation.
  This does not prove CKRS core research ability is inferior.
- **v0.5 public-RFC dev pilot: `COST_FAIL`** (4 dev tasks × 2 arms × 1 repeat;
  wall 1.7285×, main tokens 3.0561×, aggregate 3.1428×; preferences 4–4;
  critical errors 0/0).
- **v0.4.1 isolated SUNF-VNMCE A/B: PASS, single-task scope only.**
- **v0.3.0 formal evaluation v2: `UPGRADE_EFFECTIVE` (48×2×3)** is frozen
  historical evidence, not reused as v0.6.1 acceptance.
- **v0.6.1 three-arm directional pilot: `EVAL_INVALID_CEILING`** (4 public-RFC
  tasks × 3 arms × 1 repeat; 12/12 valid cells; blind/treatment passed; both
  judges saturated the rubric; combined preferences Native 4 / v0.6.1 3 /
  v0.5.0 1; full orchestration 2/4; pooled wall 3.73×, main tokens 24.02×,
  aggregate tokens 28.06× Native). This fills the executed-test-evidence gap
  but proves no quality win.

**No global quality, speed or 2–4× cost superiority claim is made for v0.6.1.**
No held-out formal Native A/B was executed; the non-held-out three-arm pilot
above is recorded at `research/v0.6.1-three-arm-2026.12.19/`. Unsigned local
receipts validate structure/run binding only; `host_authenticity_verified=false`.
Local context evidence:
`research/v0.6.1-orchestration-gates-2026.12.19/process/RCA_REPORT_v06_vs_native.md`.

## Product and package verification

- **Regression:** **124 passed in 195.83 s**
  (`releases/ckrs-0.6.1-pytest.txt`, SHA-256
  `021cee97f9568d9b71cdc394596063339679de2f1e82000ee10aa26f2f5445c3`;
  receipt `releases/ckrs-0.6.1-pytest-receipt.json`).
- **Protocol helpers:** **6 passed** (blind audit/sanitize, treatment gate,
  ceiling/non-finite gate; see evidence directory).
- **Fresh review:** independent read-only review rounds 1/2 found P1/P2
  fail-open paths; repaired; round 3 **ACCEPT** no remaining P0/P1
  (`research/v0.6.1-orchestration-gates-2026.12.19/process/FRESH_REVIEW.md`).
- **AMBP/FDE:** Blueprint Compiler bundle digest
  `0dfe5d01822c678d58634efffbacfb9f386a3dca56555c73325519aa48af252d`;
  selfcheck 0 errors; FDE T01–T07 APPLIED.
- **Package self-check:** extracted zip `version` reports `0.6.1`,
  `release_class: formal_release`,
  `foundation_level: PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`; extracted
  tree equals source tree `3e1a11d3…c8ec3cd`. Package manifest SHA-256
  `400ae96a136b00e7291aa6bbf69540d2dc74ce9d90c7c342f5e36f98e916161f`;
  package report SHA-256
  `e449b479aaabd53509e1b8e8fff5f15cb2a23390084c6e2181049c90b3812537`.
- **Official install probe:** isolated `CODEX_HOME` marketplace add, plugin
  add and plugin list succeeded; installed tree matched source; probe in
  `releases/ckrs-0.6.1-install-probe.json`.
- **Rollback drill:** prior formal `v0.5.0` zip extracted, switched active,
  version readback `0.5.0`, restored `0.6.1`; passed
  (`releases/ckrs-0.6.1-package-report.json`).

## GPT (ChatGPT) plugin update artifact

- **Archive:** `releases/ckrs-0.6.1-skills-plugin.zip`
- **SHA-256:** `53a021dbd9134c2e654b297e0d768aed747cf3f3c3a8de8ece26e9900d4a09ad`
- **Bytes / files:** 230,157 / 50
- **Layout:** `plugin.json` at ZIP root; `skills/<name>/SKILL.md` for
  `research`, `knowledge-search`, `technical-investigation`; supporting
  `scripts/`, `config/`, `dependencies.json`, `README.md`; excludes `tests/`,
  `__pycache__/`, `*.pyc`, `.pytest_cache/`.
- **Manifest:** name `ckrs`, version `0.6.1`, displayName `CKRS`,
  shortDescription `Research & knowledge search` (27 chars), category
  `Developer Tools`.
- Upload this archive to GPT to update the CKRS plugin. The same file is an
  asset on GitHub Release `v0.6.1` and copied to the workspace `releases/`
  folder.

## Rollback and history

- **Rollback LKG:** `v0.5.0` formal primary release; tag `v0.5.0` and frozen
  receipts/evidence remain unchanged. Older historical LKG: `v0.3.0`.
- Historical branches/tags (`v0.2.1`, `v0.3.0`, `v0.4.1`, `v0.5.0`, v0.6.0
  candidate) and `research/evidence-v2-2026.12.18/`,
  `research/v0.4.1-outcome-jit-2026.12.18/`,
  `research/v0.5.0-outcome-closure-2026.12.19/`,
  `research/v0.6.0-native-orchestration-2026.12.19/` are read-only history.
- v0.6.1 release evidence is preserved at
  `research/v0.6.1-orchestration-gates-2026.12.19/`; candidate v0.6.0 worktree
  and v0.6.1 feature branch remain traceable through git history.
- v0.6.1 executed three-arm pilot evidence is preserved at
  `research/v0.6.1-three-arm-2026.12.19/` with verdict
  `EVAL_INVALID_CEILING`; it does not alter prior frozen evidence or release
  claims.
