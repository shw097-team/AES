# CKRS Release Status — v0.3.0 (2026-12-18)

## Current release

- **Version:** `0.3.0`
- **Status:** **Owner-authorized formal release — Primary use / Public release / Product closure COMPLETE**
- **Canonical branch:** `main` (public repository `https://github.com/shw097-team/CKRS`)
- **Release tag:** `v0.3.0`
- **Rollback LKG:** `v0.2.1` (archived snapshot remains available for rollback)
- **License:** `PENDING` — All rights reserved until the Owner selects license terms; see `LICENSE-PENDING.md` and `NOTICE.md`.

## Owner authorization (2026-12-18, verbatim)

> 1.用戶授權正式升格主用、對外發布、產品結案。
> 2.授權上推REPO併入MAIN，並對REPO進行工程衛生整理，再以最新版內容對REPO首頁README和AGENTS進行重構升級。
> 3.最後產出最新版的zip，供用戶上傳到GPT進行外掛程式的更新。

## Formal evaluation v2 (release basis)

- **Official `research_eval.py compare` verdict:** **`UPGRADE_EFFECTIVE`** (`ok=true`)
- **v2 decision:** `UPGRADE_EFFECTIVE`
- **Matrix:** 48 tasks (S1–S4) × 2 repeats × 3 arms; pre-registered common 3-judge median/majority protocol; one formal candidate generation after dev-split convergence.
- **Metric summary (UPGRADE-030 vs CURRENT-022):**
  - correctness `0.988194` vs `0.955556` (delta `+0.032639`)
  - traceability `0.997917` vs `0.971528`
  - breadth `0.997917` vs `0.955556` (`+0.042361`)
  - depth `0.993287` vs `0.950694` (`+0.042593`)
  - overall_coverage `0.995555` vs `0.953083` (`+0.042472`)
  - usability `0.981250` vs `0.931250` (`+0.050000`)
  - critical_errors `0` vs `1`
- **Cost (task-level official compare):** mean `1.0759x`, p90 `1.6708x`, max `1.7928x` native (≤ 3x high-allowance cap).
- **Validation:** 288/288 answers citation-valid (0 errors); 18/18 formal judge files + 3 dev judge files structurally valid; target `verify` PASS with `baseline_rechecked=true`.
- **Digests:**
  - pre-registration freeze: `07b81cb2aac7931382dad73a0758ef826b64f0005f3ca6f3fa3f84bbcd602576`
  - baseline: `56e1bddffd5b11c9c116cffd3befc583f618b1728c2710940ad26c0718b9b722`
  - target: `d39af11cbdb7b5950da8bcde6ad00fe8595de59898302075ea72fa1ade09d111`
  - candidate evaluation: `bb4c819dd095250783e6b2dbc448979655db4864c352ca38881941910edd5961`
  - comparison: `b39a7f8918161c0ad05659f101e9246d369d7f1713f499536bf7bcc3f450363d`
- **Evidence location:** `research/evidence-v2-2026.12.18/` (report at `research/evidence-v2-2026.12.18/report/EVALUATION_V2_REPORT.md`).

## Release artifact for GPT (ChatGPT) plugin update

- **Archive:** `releases/ckrs-0.3.0-skills-plugin.zip`
- **SHA-256:** `cdaaecd485ab8c6cc1ebe7fbee7eba9b36e04068643cc5e0e60d13fa1bd21ba0`
- **Size:** 184,919 bytes; **45 files**
- **Layout:** `plugin.json` at ZIP root; `skills/<name>/SKILL.md` for the three Skills; `scripts/`, `config/`, `dependencies.json`, `README.md`; excludes `tests/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`.
- **Manifest:** name `ckrs`, version `0.3.0`, displayName `CKRS`, shortDescription `Research & knowledge search` (27 chars), category `Developer Tools`.
- Upload this archive to GPT (ChatGPT) to update the CKRS plugin.

## Product verification

- Product test suite: **86 passed** (`python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests`).
- Repository hygiene: `.gitignore` added; `.pytest_cache` removed; CI version assertion updated to `0.3.0`; tracked local-path/credential scan clean; README/AGENTS/status docs refactored to current v0.3.0 content.

## Historical release

- `v0.2.1` (2026-12-16) was the prior Owner-authorized primary release and remains the rollback LKG. Historical v0.2.1 clauses, AMBP r2–r7 receipts and old receipts are retained in git history and `bundle/`, `packs/`, `snapshots/`, `support/` as read-only history; they are not reused as v0.3.0 acceptance.
