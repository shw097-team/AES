# Owner 私人安裝步驟（Chat／Work）

> 狀態：**已完成**。兩個 plugin 已由主控於 2026-12-07 以私人方式建立、安裝並掛載：
> `Plugin_b3dea8e0…`（Blueprint Compiler，Chat）與 `Plugin_650313b6…`（FDE Stack，Chat＋Work）。
> 以下步驟保留為重裝／回復參考；不需再操作。

以下步驟需由 Owner 在對應 APP 介面完成；每一步都可在 1 分鐘內完成。

## 1. Chat：Blueprint Compiler

1. 開啟 ChatGPT 的私人 Skill／Plugin 安裝入口。
2. 上傳或指向 `packages/blueprint-compiler`（含 `SKILL.md` 與 `manifest.json`）。
3. 安裝後開新對話，貼上：`使用 pa-ases-blueprint-compiler，把我接下來的需求編譯成四 PACK。`
4. 讀回版本：確認回覆中的 `core/manifest.json` 版本為 `core/2026.12.07-r1`。
5. 拒絕例：給一個缺 bytes 的附件，確認它回 `MISSING` 而不是捏造。

## 2. Work：FDE STACK

1. 在 Work 的私人安裝入口安裝 `packages/fde-stack`。
2. 開新任務，貼上：`使用 pa-ases-fde 執行 fde-execute，先讀 current.json 與 dag.tsv。`
3. 確認它讀到本機工作根並回報 READY 切片。
4. 拒絕例：把 bundle 內任一 PACK 改一個字，確認 import 被 `DIGEST_MISMATCH` 拒絕。

## 3. 安裝後回報（給主控）

回報三項即可：

- 宿主（Chat／Work）與安裝時間
- 讀回的 package digest
- 觸發結果（成功／錯誤碼）

主控會把結果寫入 `D01`／`D02`／`D05`，並把該宿主由 `PARTIAL` 升為 `PROVEN`。
