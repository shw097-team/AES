# CKRS Release Status — v0.6.2 (2026-12-19)

## Current formal release

- **Version:** `0.6.2`
- **Status:** **Owner-authorized formal release — PRIMARY / CLOSED / FORMAL_RELEASED**
- **Canonical branch:** `main` (`https://github.com/shw097-team/CKRS`)
- **Release tag:** annotated tag `v0.6.2`
- **Rollback LKG:** **`v0.6.1`** (prior formal primary; tag/artifact/evidence preserved)
- **Older LKG:** `v0.5.0`
- **Release class / foundation:** `formal_release` /
  `PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`
- **Release artifact:** `releases/ckrs-0.6.2-skills-plugin.zip`
- **SHA-256 / size / files:**
  `860ab3bc59ec359fb0ed17187203efdfd24fb020a13213a80e41a17e80772b2e` /
  240,479 bytes / 50 files
- **Final plugin tree SHA-256:**
  `f7818fc220b07c58e8357669d88d4e6e1049027e222f3517470134d52d67eafa`
- **Plugin manifest SHA-256:**
  `43c7c5a2d4ccd6c29cd59316d00e3a4982d7f86ae2d327dfea562b68040af6fa`
- **Package manifest / report:**
  `releases/ckrs-0.6.2-package-manifest.json` (SHA-256
  `eca6a2a94634a4f6a4b87d021b4bd3a353a2d7dc612fad182e1837c3284b7e26`) /
  `releases/ckrs-0.6.2-package-report.json` (SHA-256
  `52d956f4f3084e73f561e9676f0e918eafcafb5abbc09f89367c12e571dd4e3e`)
- **Release receipt:** `releases/ckrs-0.6.2-release-receipt.json`
- **GitHub Release:** `v0.6.2` (release id `489169094`, asset id `906374566`) —
  https://github.com/shw097-team/CKRS/releases/tag/v0.6.2 ; publication
  evidence `releases/ckrs-0.6.2-github-publication.json`
- **GPT update artifact:** `releases/ckrs-0.6.2-skills-plugin.zip`
- **License:** Pending — All rights reserved until Owner selects terms
  (`LICENSE-PENDING.md`, `NOTICE.md`).

## Owner authorization (2026-12-19)

> 授權：
> 1. 把0.6.2升格為主用
> 2. merge 到 `main`；
> 3. 建立 v0.6.2 tag；
> 4. 發布正式 ZIP／GitHub Release／GPT 外掛更新；
> 5. 切換正式 primary 指標。

## Release decision and evidence honesty

Owner authorization promotes v0.6.2 to primary use and publication. It is a
release decision, not proof that research-quality or cost superiority gates
were met. The evidence verdicts are retained verbatim:

- **v0.6.2 held-out three-arm confirmation: `INVALID`.** 4 new RFC tasks ×
  3 arms × 1 repeat; 12/12 cells valid after one logged same-input
  infrastructure retry of `cell-07` (`H3-01/ckrs061`). Both fresh judges
  failed calibration (`CAL-PAIR-01` preference mismatch; j1
  `CAL-02:normative_precision=0`); j1 `CASE-10` had
  `CHECKLIST_ITEM_SET_MISMATCH`; ceiling gate saturated on `ckrs061`; the
  activation analyzer flagged `NON_RESEARCH_ATOMIC` text on ckrs062 cells.
  Descriptive judge arm means: j1 ckrs062 20.00 / ckrs061 21.25 / Native
  20.25; j2 ckrs062 20.50 / ckrs061 21.75 / Native 20.00. Descriptive
  forced-pair preferences: ckrs062 vs Native 6/8; ckrs062 vs ckrs061 2/8.
  Diagnostic pooled cost ratios ckrs062/Native: activity 6.694×, elapsed
  6.641×, main tokens 75.637×, aggregate tokens 83.234×. **No quality,
  superiority or 2–4× cost claim.**
- **v0.6.1 three-arm directional pilot: `EVAL_INVALID_CEILING`** (4 public-RFC
  tasks × 3 arms × 1 repeat; 12/12 valid; blind/treatment passed; ceiling
  saturated; preferences Native 4 / v0.6.1 3 / v0.5.0 1; full orchestration
  2/4; pooled wall 3.73×, main tokens 24.02×, aggregate tokens 28.06×
  Native). Proves no quality win.
- **v0.6-vs-Native R1: `QUALITY_NOT_PROVEN`.** Native orchestration calls
  0/6 and contract load 0/6; ceiling saturation and blind-input leakage.
- **v0.5 public-RFC dev pilot: `COST_FAIL`.**
- **v0.4.1 SUNF-VNMCE: PASS, single-task scope only.**
- **v0.3.0 evaluation v2: `UPGRADE_EFFECTIVE`** frozen historical evidence,
  not reused as v0.6.2 acceptance.

No global research-superiority, speed or 2–4× token-efficiency claim is made.
Local receipts validate structure/run binding only
(`host_authenticity_verified=false`).

## Product and package verification

- **Regression:** **141 passed in 352.91 s**
  (`releases/ckrs-0.6.2-pytest.txt`,
  `releases/ckrs-0.6.2-pytest-receipt.json`).
- **Protocol instrument tests:** **6 passed in 0.24 s**.
- **Fresh review:** final fresh-context A/B **ACCEPT**, no remaining P0/P1.
- **Extracted ZIP tree match:** source/extracted tree both
  `f7818fc220b07c58e8357669d88d4e6e1049027e222f3517470134d52d67eafa`.
- **Official isolated install probe:** marketplace add / plugin add / list
  exit 0; installed version `0.6.2`, formal release, tree match; evidence
  `releases/ckrs-0.6.2-install-probe.json`.
- **Rollback drill:** prior formal v0.6.1 ZIP extracted, switched active and
  restored; version 0.6.1 readback passed
  (`releases/ckrs-0.6.2-package-report.json`).

## GPT (ChatGPT) plugin update artifact

- **Archive:** `releases/ckrs-0.6.2-skills-plugin.zip`
- **SHA-256:** `860ab3bc59ec359fb0ed17187203efdfd24fb020a13213a80e41a17e80772b2e`
- **Bytes / files:** 240,479 / 50
- **Layout:** `plugin.json` at ZIP root; `skills/<name>/SKILL.md` for
  `research`, `knowledge-search`, `technical-investigation`; supporting
  `scripts/`, `config/`, `dependencies.json`, `README.md`; excludes `tests/`,
  `__pycache__/`, `*.pyc`, `.pytest_cache/`.
- Upload this archive to GPT to update the CKRS plugin; the same file is a
  GitHub Release asset and copied to workspace `releases/`.

## Rollback and history

- Rollback LKG: `v0.6.1` (prior formal primary; tag/zip/receipts preserved).
- Older historical LKG: `v0.5.0`; older `v0.3.0` remains historical.
- Pre-release v0.6.2 evidence is retained at
  `research/v0.6.2-promotion-readiness-2026.12.19/`; earlier candidate
  evidence at `research/v0.6.2-thin-microrefactor-2026.12.19/`; formal release
  evidence at `research/v0.6.2-formal-release-2026.12.19/`.
- Historical tags `v0.2.1`, `v0.3.0`, `v0.5.0`, `v0.6.1`, `web-muse-*` and
  frozen evidence are read-only; never rewrite them.
