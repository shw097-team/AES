# PACK04 · 施工、驗收與交付（PA-ASES-NATIVE-CONSTRUCTION）

## 切片 DAG（投影原生 tasks.md，不另立清單）

| 任務 | 依賴 | 退出 |
|---|---|---|
| S01 |  | 原意 ledger 與雙向 trace |
| S02 | S01 | 四 PACK 與 bundle digest |
| S03 | S02 | 匯入與 current 讀回 |
| S04 | S03 | 宿主能力與限制記錄 |
| S05 | S04 | plan 與 budget |
| S06 | S05 | 薄 PoC0 五案 |
| S08 | S06 | T-NEG RED→GREEN |
| S09 | S08 | T-RAW 拒收 raw fail |
| S10 | S09 | 私裝與繁中讀回 |
| S11 | S10 | 中斷續行不重做 |

## 驗收

- `SRC06:T-E2E`：同版真運行、受保護 verifier、同題修補與繁中交付均讀回
- `SRC06:T-NEG`：注入已知錯誤 candidate，先 RED；修補同 scope 再 GREEN
- `SRC06:T-RAW`：raw fail/exit≠0，即使 summary PASS 也拒
- `SRC04:P0-01`：保存內容、檔名及可追溯 ID
- `SRC04:P0-04`：與原文件 bytes 一致
- `SRC04:P0-24`：重啟後文件仍存在
- `SRC04:P0-31`：真 browser 可操作
- `SRC04:P0-32`：使用者看到成功/明確錯誤
- `SRC04:P0-48`：原 checkpoint、餘額、無重做
