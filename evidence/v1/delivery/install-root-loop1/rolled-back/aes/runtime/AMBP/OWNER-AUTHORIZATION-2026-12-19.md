# Owner 授權記錄 — AES 首版（2026-12-19）

> 本檔是本次 AES 任務的**授權範圍記錄**，不是獨立簽章，也不是 PA-ASES J5 / CKRS formal qualification。簽署方：單一 Owner（本 session 2026-12-19 用戶訊息）。

## 原文要點（用戶訊息）

1. 「用戶授權你執行『可執行的「AES」方案與計畫』，最終目標是『完成首版可用的AES』。」
2. 「必須為AES編制完整可行的AMBP(Agent-Ready Master Blueprint Package)。使用『原生多子代理併行協作+ PA-ASES + CKRS + 對應完整工具鏈 + CODEX原生能力』。」
3. 「以『對相關原生能力做貼合性的優化加強，而非修改重作原生研究能力，達成1+1大於2』為原意；以『勝過現版&原生相關效率/表現/能力/交付品質』為目標。」
4. 「以『JIT orchestration +HARNESS + LOOP+動態DAG』… 全棧 LOOP，最多迭代5次就先停止，最後提出報告。」
5. 「本次任務過程的產物，必須妥善放在『C:\Projects\Agent_Workspace\AES_Workspace』。」
6. 「不可更改原CKRS_Workspace & PA-ASES_Workspace資料夾的東西(僅可讀取)，必須以全新專案的方式執行。」
7. 「用戶授權你使用本地『C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt』憑證，在 shw097-team 建立全新REPO『AES』，將執行過程的內容、證據、產物和交付上推到REPO。」

## 授權範圍（AES 專案）

- 在 `C:\Projects\Agent_Workspace\AES_Workspace\AES` 建立全新 Git repo／專案，產出 AMBP、AES v0.1.0 實作、測試、證據與交付。
- 建立並推送 GitHub `shw097-team/AES`（public repo）；憑證只在本機 helper 讀取，不寫入 repo/log/args。
- 執行最多 5 次全棧 LOOP 並在 AES repo 內留下證據；可讀取 PA-ASES / CKRS Workspace 與 plugin 作為外部工具鏈。

## 明確不在授權範圍（仍 HOLD/唯讀）

- 不改 `PA-ASES_Workspace`、`CKRS_Workspace`、其 AMBP/Grant/approval/trust-root/規則集/tag/release 或任何檔案內容。
- 不修改 PA-ASES `PRODUCT_HOLD`/J5/promotion；不修改 CKRS v0.6.1 release；不改任一 LICENSE。
- 不宣稱 AES 為正式 release、不宣稱 1+1>2 或勝過原生（未經 CEE 實跑 PASS 前一律 `NOT_PROVEN`）。
- 不改 `AES_Workspace/source` 的輸入文件；不把 FDE 教學等第三方內容重散布到 repo。

## 記錄

- 授權人：單一 Owner（user message, 2026-12-19 Asia/Taipei）
- 執行者／唯一 canonical writer：AES Main（本 session）
- 版本：AES `0.1.0`、AMBP `2026.12.19-r1`
