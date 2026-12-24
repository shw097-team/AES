---
name: owner-intent-reconstruct
description: OIRP（Owner Intent Reconstruction & Preservation）runtime：在 DISCOVERY/COMPILE 前重建 Owner 原始意圖、權威角色與來源原子，缺 role 或缺來源即 fail-closed。
---

# owner-intent-reconstruct（OIRP，R2-P8 runtime）

## 何時使用
- Owner 提供多輪對話、附件、決策或要修訂既有 AMBP 時；在 `blueprint-compile` 的 DISCOVERY 前先做原意重建。
- runtime 已實作於 `pa_ases.oirp` 與 `pa_ases.compiler`；CLI：`python -m pa_ases oirp-discover --sources <sources.json>`、`python -m pa_ases oirp-check --sources <sources.json>`；未完整閉合只可 preview，admission 必須通過檢查。

## 流程（source → atom → adjudication → accepted spec）
1. **Corpus admission**：只列已授權來源（路徑、SHA-256、版本/日期、locator）；未授權或缺失標 `MISSING`，不推測內容。
2. **原意原子**：每條 `{id, source_id, locator, quote, owner_role, kind, strength, scope, valid_from, supersedes, status, confidence}`。
   - `owner_role` 只接受 `explicit`（Owner 直接／delegated explicit）、`inferred`、`conflict`、`rejected`、`missing`；**AI 建議不得升為 explicit**。
   - role 缺失一律 `unknown`/`missing`，formal admission 必須拒，不得默認 explicit。
3. **衝突與否決**：先選 A 後拒 A 的兩輪都保留，記 `supersedes`；未決者列 CR／CONFLICTED，不自行裁決。
4. **反向閉合**：source → atom → accepted spec/REQ → test/case 雙向可追；孤兒或缺口不得標 formal PASS。
5. **Admission**：缺關鍵 material 只可 scoped proposal／PARTIAL；不批准 Owner、不自己簽 formal spec。

## 輸出
- `OIRP-ATOMS.jsonl`、`OIRP-COVERAGE.json`（source/semantic/body 分母分開）、`OIRP-CR-OPEN.md`；交回 `blueprint-compile` 與 CKRS AIKD handoff。

## v1 runtime
- `pa_ases.oirp_v1.ingest_sources` 保存逐條 role/supersedes/sha256，AI 建議不得升為 explicit；
  `route_request` 與 `delta_impact` 服務 Native Direct／Contract Projection／Delta Revision
  及五種編譯路徑；`pa_ases.compiler_v1` 負責 CANONICAL bundle 驗證與 legacy migration。
