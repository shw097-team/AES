# CLOSEOUT — CKRS v0.3.0 Formal Release (2026-12-18)

| Item | Value |
|---|---|
| Mission | CKRS v0.3.0 formal promotion, release and product closure |
| Product | CKRS Codex plugin `v0.3.0` |
| Release verdict | **FORMAL_RELEASED / PRIMARY / CLOSED** (Owner-authorized 2026-12-18) |
| Formal evaluation | v2 official `UPGRADE_EFFECTIVE` |
| Canonical branch / tag | `main` / `v0.3.0` |
| Rollback LKG | `v0.2.1` |
| Release artifact | `releases/ckrs-0.3.0-skills-plugin.zip` (184,919 bytes; 45 files; SHA-256 `cdaaecd485ab8c6cc1ebe7fbee7eba9b36e04068643cc5e0e60d13fa1bd21ba0`) |

## Owner authorization (verbatim, 2026-12-18)

> 1.用戶授權正式升格主用、對外發布、產品結案。
> 2.授權上推REPO併入MAIN，並對REPO進行工程衛生整理，再以最新版內容對REPO首頁README和AGENTS進行重構升級。
> 3.最後產出最新版的zip，供用戶上傳到GPT進行外掛程式的更新。

## Delivered

1. **Formal v2 release basis:** pre-registered common 3-judge protocol, re-judged native/current baseline, frozen target `d39af11c...`, dev-split convergence, single formal 48×2×3 run, official verdict `UPGRADE_EFFECTIVE` (comparison digest `b39a7f89...`); evidence in `research/evidence-v2-2026.12.18/`.
2. **Product promotion and closure:** `plugin-dist/ckrs` version 0.3.0 promoted; status/release/version/closeout/handoff/resume docs updated; public `main` merged and released under tag `v0.3.0`.
3. **Repository engineering hygiene:** `.gitignore` added; `.pytest_cache` removed; CI workflow version assertion updated (0.3.0 + shortDescription ≤30 check); tracked local-path/secret scan clean; README, AGENTS and plugin README refactored to current v0.3.0 content; historical AMBP records retained read-only.
4. **GPT (ChatGPT) update package:** `releases/ckrs-0.3.0-skills-plugin.zip` — `plugin.json` at ZIP root, 3 Skills, CLI/config, no tests/caches; upload to GPT to update the CKRS plugin.

## Verification

- Product suite: 86 passed (fixtures excluded).
- Formal v2: 288/288 answer citations valid; 21/21 judge files valid; target `verify` PASS (`baseline_rechecked=true`).
- Zip integrity: SHA-256 `cdaaecd485ab8c6cc1ebe7fbee7eba9b36e04068643cc5e0e60d13fa1bd21ba0`; 45 files; `plugin.json` 0.3.0, shortDescription 27 chars.

## Residual limitations

- LLM judging remains stochastic; formal v2 used 3 independent judges with pre-registered median/majority aggregation and retained raw outputs.
- Baseline native/current answers were re-judged under v2 rather than regenerated (recorded in the pre-registration).
- Historical AMBP r2–r7 frozen verifier artifacts remain read-only history and are not re-signed; no open-source license has been selected.

## Rollback

- Rollback LKG: `v0.2.1` (archived snapshot/receipt under local `releases/` and repository history).
- Do not reuse historical AMBP receipts as v0.3.0 acceptance; v0.3.0 acceptance rests on `research/evidence-v2-2026.12.18/`.
