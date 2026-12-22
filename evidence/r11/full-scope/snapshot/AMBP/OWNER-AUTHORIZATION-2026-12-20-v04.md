# Owner Authorization — AES v0.4.0 / AMBP 2026.12.20-r4

| 欄位 | 內容 |
|---|---|
| 日期 | 2026-12-20（Asia/Taipei） |
| Owner 授權對象 | AES_Workspace/AES 儲存庫與其候選交付 |
| 授權依據 | Owner 2026-12-20 追加指示 |
| AMBP revision | `2026.12.20-r4` |
| Product version | `0.4.0` |

## 1. Owner 指示

Owner 2026-12-20 追加授權：**直接刪除前版關於相對優勢比較之需求與原意**。自此不得再把該比較列為 AES 的需求、原始意圖、設計目標、驗收條件、profile claim 或現行文件之限制；CEE 僅保留描述性比較能力。

本授權是需求撤回，不是把舊需求改標成待證事項；也不建立任何新的效果或交付承諾。

## 2. 授權範圍

1. 更新 AES profile 與 schema 驗證：移除退休 claim key；若 profile 出現退役 claim key，回 `PROFILE_INVALID`。
2. 保留 CEE 之作業完整性與 provenance gate；所有 evaluate 結果固定 `claim_scope="DESCRIPTIVE_ONLY"`。
3. 更新 AMBP `sources.json` r4、OpenSpec、四 PACK、acceptance cases、CR register 與現行說明文件。
4. 保留 v0.3.0 歷史 commit 與 evidence；另建立 v0.4.0 的本輪 LOOP／review／delivery evidence，不覆蓋 v0.3 歷史檔。
5. 以 PA-ASES Blueprint Compiler 重編 r4 bundle，以完整 pytest、E2E、fresh review、secret scan、manifest、推送 readback、clean clone 驗證。
6. 依既有憑證授權推送 `shw097-team/AES` main；憑證只在本機 helper 記憶體使用，不寫入 repo、log 或 argv。

## 3. 不變邊界

- CKRS `v0.5.0` 是唯一整合基線；`v0.6.1`、`v0.6.2` 僅為失敗反例，不得作 active binding。
- `AES-PA-ASES`、`AES-CKRS` 為 P-1 私有凍結快照；不改上游 plugin identity/version/tag，不公開散布上游副本。
- 單一 Owner；Main 是唯一 canonical writer；工程全棧 LOOP ≤5；AES runtime delivery rounds ≤3。
- native-first：貼合既有 Codex 原生能力與既有工具鏈，不重作原生能力；不新增第四 plugin、runtime 或 scheduler。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；正式 release `NOT_AUTHORIZED`；native Plan E2E `LIMITED`；結構 receipt `LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`。
- 原 `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source` 唯讀不改。

## 4. 證據與簽章

本授權記錄 Owner 指示與施工範圍，不偽造密碼學簽章，也不代替任何外部權面的 release、license 或 J5 裁決。
