# Seat 2 First Show — Fresh-Eyes 獨立審查

日期：2026-12-28（UTC）  
範圍：`first-show-2026-12-28/` 與 `countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.{json,md}`  
審查性質：唯讀、fresh-context；不代寫 Seat 2 判定、不改任何檔案、不碰網路或憑證。

## 審查者與結論

| 審查者 | 角色 | 初始結論 |
|---|---|---|
| Hilbert（`01a2bcf7-9fd9-70a1-afcb-52318162d9ba`） | 證據完整性／hash／模型與工具收據 | **PASS_WITH_NOTES** |
| Mendel（`01a2bcf7-a412-7ae3-83ea-ad2a01e56200`） | 分類標準對照／引用準確性／邊界合規 | **PASS_WITH_NOTES** |

核心判定與四項收據沒有 hash mismatch、沒有改寫 Seat 2 分類、沒有引用不存在的證據。兩份審查均為 PASS_WITH_NOTES，原因是初始快照有文件一致性缺口（本報告當時尚未建立、README 一處舊掃描數字、Orca timing 有一個未落檔的中間數、殘餘清單未用四欄位、模型 canonical 宣告與 CLI warning 需明示）。以下逐項記錄並標示已修正。

## 已獨立核對通過

- **判定原文未改**：`seat2_verbatim_decision` 與 `dispatch/seat2-raw-decision.json` deep-equal；三條 findings 的 classification、reason、evidence_refs、overall_classification、overall_reason、notes 全部原樣；raw 檔 bytes 與 `seat2-final-response.txt`／transcript 最終文字一致。Countersign JSON SHA-256／canonical digest 與 build receipt 一致。
- **綁定**：subject 精確為 `e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4`；AES 1.1.2、946 files、四組 component version/files/tree hash 與 pins／即時 adapter verify 一致。
- **分類對照**：三條 R2 finding 的敘述都涉及 P0-6 item 3 反模板證明／偵測覆蓋／驗收紀錄缺口；沒有 §2 假完成級五類（證據綁定、身分、受保護帳本、review gate fail-open、信任根）的指控或可偽造路徑。Mendel 逐項核對引用行號與文字（R2 raw result L14–16/L19、標準 L12–15/L22、P0-6 summary L18–19/L169–197、ticket L111/L115–116、acceptance matrix L93–100、gap closure L56–62、negative mutants L83–95、closeout L3–6/L19–24/L36/L133）均存在且支持理由。
- **Finding 2 的解釋點**：審查者指出 finding 2 是實際缺 near-template 偵測器，不只是格式問題；但因為沒有建立任何 §2 假完成通道、且 closeout 維持 validate exit 1/FAIL 與 R-01 未關，判為 proof-strength／closure gap（嚴密度）仍可辯護，不構成需要重開判定的矛盾。
- **四項實測**：Orca 最終派工確實以 `claude`／`deepseek-v4.1-flash` 完成並回傳判定；唯讀工具面只有 Read/Grep/Glob；模型在 Orca、wrapper、transcript、probes 全為 `deepseek-v4.1-flash`；本地 ledger consumer 24/24。各項邊界與夸張處已在 README／receipt 明示。
- **邊界**：11 個捕獲源檔逐一重 hash 皆未變；Seat 2 transcript 無寫入、shell、網路或 publish 呼叫；secret scan 0 findings；countersign 為 advisory、未簽章、`host_authenticity_verified=false`。

## 審查指出事項與處置

| # | 審查指出 | 處置 |
|---|---|---|
| 1 | 初始 README 仍寫舊 secret-scan 檔數（1,029），與當時 receipt（1,034）不一致。 | README 已改為只引 receipt、不硬寫數字；最終版 secret scan 在本報告與 validation 完成後再跑一次。 |
| 2 | `review/` 被 PLAN/TASKS/README 宣稱完成但當時不存在。 | 已建立本報告；最終 `validate_first_show.py` 與 manifest 會納入。 |
| 3 | Dispatch timing 的 `3.43s` 未落原始檔，且與可重算的 launch→worker-start 檔時間（約 2.724s）不一致。 | 已移除此硬寫值；改記可由 launch record 與檔案 mtime 重算的 2.724s；其他 230.467s／228.024s／227.746s／633.05s 審查者確認可重算。 |
| 4 | 「Orca 派工全程通暢」字樣對 3 次失敗＋事後 prompt 而言過廣。 | receipt 新增 `result_qualifier`；README 標明 PASS 是「經 3 次 RCA 後成功、非一次直通」，失敗與 `worker-stop` 清理全揭露。 |
| 5 | 主 probe 的 `permission_denials=[]`，plan mode 是在呼叫前以文字拒絕；最強證據是 deny-list 在 session 暴露前濾掉 Write/Edit/Bash。 | README 與 `READONLY-BOUNDARY-RECEIPT` 明列三層機制與 `permission_denials=[]`，不宣稱觀察到 runtime permission error。 |
| 6 | Probe stderr 有 `[claude-code:unrecognized_model]`；canonical `…-1214` 非 provider 簽章證明。 | `MODEL-HARD-GATE-RECEIPT` 新增 `runtime_warnings` 與 qualifier；README 模型段與殘餘表 R-S2-2 明示。 |
| 7 | 殘餘清單未使用私人夠用標準 §四的四欄位。 | README 殘餘已改為 `(a) 影響上限／(b) 到期或觸發／(c) 負責工單／(d) 補償措施` 表格，含承接結案 R-01。 |
| 8 | Seat 2 raw note 稱 56-capsule「出現 16 次」，實際是 16 個匹配行／38 次 occurrence。 | 屬 Seat 2 原文，依「不改判定內容」保留 verbatim；列為非實質文字觀察，不影響分類與引用。 |
| 9 | 本地 ledger consumer 不是 production PAVE/AES ledger；Orca 不是一次直通；read-only 是 pre-call filtering 非 runtime denial。 | 三項均在 README、FOUR-TESTS-RECEIPT、各分項 receipt 與殘餘表明示，不升級 claim ceiling。 |

## 審查後狀態

- 初始 verdict：`PASS_WITH_NOTES` ×2。
- 修正項目：1–7 已套用；第 8 項保留原文並記錄；第 9 項以揭露與限制處理。
- 最終一致性：以 `../tests/FIRST-SHOW-VALIDATION.json` 與 `../MANIFEST.sha256` 為準；分類仍為 Seat 2 原文，本審查未改動任何 classification、reason 或 evidence_ref。
