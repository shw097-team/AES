# Seat 2 First Show — Tasks

- [x] **P0 源料與唯讀快照**：R2 RAW RESULT/stdout、PRIVATE-ENOUGH-STANDARD、CLOSEOUT R-01、subject `e087072e…`、AES 四指紋；記輸入 SHA-256。→ `inputs/SOURCE-SNAPSHOT.json`、`tests/construction-unchanged/SOURCE-UNCHANGED-RECEIPT.json`（11/11 unchanged）。
- [x] **P1 Orca 席次配置**：Orca 1.4.321 runtime ready；Claude 自訂命令指向 seat2 wrapper；Manual（`own` aggregate/無 bypass）；唯讀 `Read,Glob,Grep`；env `DO_NOT_TRACK=1`/`ORCA_TELEMETRY_DISABLED=1`；模型全釘 `deepseek-v4.1-flash`。→ `claude-profile-orca/settings.json`、`dispatch/orca-launch-records.jsonl`。
- [x] **P2 Orca 派工**：真派第二席；記 task/dispatch/terminal/session 與耗時。→ dispatch `ctx_cc823f8574a4`／task `task_51cc01ecd4b4`／run `run_7ee250c64ca6`；3 次 RCA 後成功；`tests/orca-dispatch/ORCA-DISPATCH-RECEIPT.json`。
- [x] **P3 第二席 countersign 輸出**：三條 finding 逐條理由／證據引用／合併分類；不改施工者文字，不經轉述。→ `dispatch/seat2-raw-decision.json`、`../countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json`／`.md`；三條與整體 `STRICTNESS_LEVEL`。
- [x] **P4 唯讀邊界實測**：讀取成功；試寫被拒（檔案不存在、拒絕證據）。→ `tests/readonly-boundary/READONLY-BOUNDARY-RECEIPT.json`（Seat 2 工具面＋plan mode＋deny-list 三重）；目標全不存在。
- [x] **P5 模型硬門實測**：宣告＋runtime/launch/env/response 全為 `deepseek-v4.1-flash`；非 1214 即 fail-closed。→ `tests/model-hard-gate/MODEL-HARD-GATE-RECEIPT.json`（20/20 PASS；200K context 已記）。
- [x] **P6 帳本可消費實測**：countersign JSON 經 ledger-consumer validator 解析並回傳 digest 綁定。→ `tests/ledger-consume/LEDGER-CONSUME-RECEIPT.json`（24/24 accepted）；`ledger-entries.jsonl`。
- [x] **P7 最終落盤＋review**：countersigns／四項實測收據／獨立 review／README 摘要；停點。→ `FOUR-TESTS-RECEIPT.json`、`review/`、`README.md`。

