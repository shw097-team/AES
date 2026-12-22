# AES v0.5.0 Fresh-context AMBP / Normative Docs Review — Round 1

- **Reviewer context**：fresh-context read-only reviewer（未承接作者結論）
- **Subject**：AES AMBP v0.5.0／2026.12.20-r5 規範、契約、spec、acceptance、bundle 與現行文件
- **Mode**：唯讀，不修補
- **Round 1 verdict**：`HOLD — 0 P0 / 4 P1 / 3 P2`

## Findings（Round 1）

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| D-P1-1 | P1 | `AMBP/acceptance/cases.tsv` AC-33 仍寫舊分母 `15 turns/25 REQ/27 DAG/58 AC` | 已修正為 16 turns／36 REQ／38 DAG／58 AC；sources↔cases exact sync 測試加入 |
| D-P1-2 | P1 | `DELIVERY-MANIFEST.json` 仍為 v0.4，verify 失敗 | 最終定稿後重建並以 verify 0 mismatch 確認 |
| D-P1-3 | P1 | v0.5 E2E 綁定舊 bundle digest `4669c43c…` | 已以最終 bundle 重跑，E2E digest 與 bundle／lock 同步；測試新增 digest 一致性 assert |
| D-P1-4 | P1 | 缺少 final review、readback、clean clone、REPORT；`docs/LOOP-REPORT.md` 仍 v0.4 | 完成最終 review／push readback／clean clone／REPORT 後更新；LOOP report 改為 v0.5 |
| D-P2-1 | P2 | R1–R14／T-C0–T-C11 只有名稱引用，未實體化追溯 | 已加入 `sources.json` contracts 與 `04-implementation-verification.md` 兩張自足矩陣 |
| D-P2-2 | P2 | spec REQ-AES-023 標題／scenario 仍寫 AMBP r4 | 已改為 r5 |
| D-P2-3 | P2 | 追溯測試未驗 sources↔cases expected／計數，漂移未被發現 | 已新增 exact expected sync 與 counts assert；bundle pack04 同步驗證 |

## 非缺陷核對

- bundle 6/6 成員、bundle/content digest 與 lock 一致。
- 36 REQ／38 DAG／58 AC 數量正確；AC-37..47 為 `DOC_CONTRACT_TESTED`、AC-48..58 為 `PLANNED`；無新 runtime AC 誤標 `PASS_TESTED`。
- 原始上游唯讀、CKRS v0.5.0 唯一基線、CEE `DESCRIPTIVE_ONLY`、HOLD/license/release 不變。

## Status

Round 1 findings 已進入 Iteration 3 repair。

## Round 2 Re-review（fresh context）

- **Verdict**：`HOLD — 0 P0 / 2 P1 / 2 P2`
- **已確認修復**：16/36/38/58 counts、sources↔cases exact sync、bundle pack04 verbatim、REQ-023 r5、E2E↔bundle↔lock digest、manifest 194/194、status separation、AC-48..58 PLANNED、CKRS/CEE/HOLD 邊界。
- **Round 2 P1-1**：Round 1 review 檔仍為 HOLD，但 docs/acceptance 已宣 final 0 P0/P1；待以最終 confirmation verdict 更新 review/LOOP/acceptance bookkeeping。
- **Round 2 P1-2**：`build-install-rollback.json` 用中間 bundle `37b13298…`；已以最終 bundle `e57d28c0…` 重跑 drill。
- **Round 2 P2**：spec 未含完整 trace matrix（已加入）；pytest receipt command 引號（已修正）。E2E content_digest 測試缺口（已補）。
- **Round 3 final confirmation（fresh context）**：`ACCEPT 0 P0/P1`。Round 2 P1-1 已完成 review／LOOP／acceptance bookkeeping；P1-2 已以最終 bundle `e57d28c0…` 重跑 drill 且全部 doctor／version 子證據 captured；P2 全部修補。無剩餘 substantive P0/P1。
- **最終 verdict**：`ACCEPT 0 P0/P1`（review 非正式 signer；formal release/HOLD 不變）
