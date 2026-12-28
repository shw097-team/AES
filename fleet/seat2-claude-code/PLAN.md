# Seat 2 (Claude Code) — Plan

## 策略
以 JIT orchestration＋HARNESS＋LOOP＋動態 DAG 推進：先建 Goal／Plan／TASKS／TASK-LIST，再派並行原生子代理處理三條互斥寫入 scope，主線保留整合、實跑與收據落盤；每項驗收以可重跑程式檢查，不用文字宣稱代替結果。

## 動態 DAG（節點／依賴／寫入 scope）
| ID | 節點 | 依賴 | 寫入 scope | 驗收 |
|---|---|---|---|---|
| T0 | Recon：規格包路徑盤點、官方資料查證、既有設定／版本／指紋現勘 | — | `specs/SPEC-PACK-STATUS.md`, `evidence/sources/**` | 記錄規格包缺席與替代權威來源；確認版本現況 |
| T1 | Claude Code 設定模板＋包裝器＋唯讀 profile | T0 | `claude/**`, `specs/CONFIG-TEMPLATE.md`, `specs/READONLY-PROFILE.md` | 端點／模型全釘 1214／金鑰 env-only／無憑證入檔＋靜態自測 |
| T2 | 穩定版 AES 1.1.2 薄適配＋車載掛載＋掛載收據 | T0 | `aes-adapter/**`, `mount/**`, `receipts/MOUNT-RECEIPT.*`, `specs/ADAPTER-SPEC.md` | 四組 tree 指紋相符；adapter `verify`、`version`、`doctor` 成功；mount 未被改寫 |
| T3 | Orca Manual＋唯讀 profile（靜態）＋Owner 開啟清單 | T0 | `orca/**`, `specs/ORCA-READONLY-PROFILE.md` | 無 yolo/bypass；Manual；telemetry off；唯讀權限；Orca 未開啟明記 BLOCKED |
| T4 | Harness／JIT state／六項驗收 runner | T1,T2,T3 | `harness/**`, `trial/**`, `specs/TRIAL-CHECKLIST.md` | DAG 執行、失敗 RCA 記錄、產出逐項 raw 證據 |
| T5 | 隔離試跑：Claude Code 經 Go 1214（唯讀＋隔離目錄） | T4 | `trial/**`, `logs/**` | 真正模型回覆；唯讀限制生效；無憑證落檔；模型＝1214 |
| T6 | 收據落盤：掛載收據＋試跑收據＋白話摘要 | T5 | `receipts/**`, `README.md`, `MANIFEST.sha256` | 收據含版本／模型／指紋／六項逐項結果；可重驗；停點聲明 |
| T7 | 獨立審查／回歸（多代理 fresh eyes） | T6 | `review/**` | 逐項對帳、secret scan、指紋／範圍／邊界；findings 全處置 |

## 迴圈紀律（LOOP／RCA）
- 每個節點執行→檢查：失敗即記 `finding`、RCA（機制因）、修補策略、回歸；同一根因最多兩種策略，禁止原樣重跑。
- 每 N 輪（本任務 N=3）未結案先自我 RCA 再續跑。
- JIT state 落 `harness/jit-state.json`；最終 `receipts/TRIAL-RECEIPT.json` 綁定此狀態與 raw 證據 digest。

## 硬邊界
- 只用穩定版 AES 1.1.2 封存包（`AES/gpt-upgrade-2026-12-26-v112` 四檔）；不使用已漂移的全域 Codex 快取，不使用 r23 候選改動。
- 不改 `C:\Users\user\.codex`、`C:\ProgramData\AES`、任何 P0 施工／凍結路徑。
- 金鑰只存在 `OPENCODE_API_KEY` 環境變數；所有落盤輸出做 secret scan。
- Orca 未開啟時不呼叫 `orca open`、不啟動 GUI、不寫 Orca 狀態 DB。

