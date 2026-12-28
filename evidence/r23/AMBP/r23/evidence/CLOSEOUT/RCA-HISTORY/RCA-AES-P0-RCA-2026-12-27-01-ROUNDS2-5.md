# 強制自我 RCA｜AES-P0-RCA-2026-12-27-01（round2–round5 未收斂）

- 觸發條件：Owner 補充指令「每 2 輪審查未結案，強制進入自我 RCA」；迄今 round2、round3、round4、round5 均未完成雙 ACCEPT。
- 建立時間（UTC）：2026-12-28
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`
- 授權範圍（2026-12-28 補充）：修復＋獨立審查 loop-to-closure，取消「第 5 輪 REJECT 即停」；不含 P1/P2 或新票。

## 1. 為何不收斂（事實）

| 輪次 | subject | R1 | R2 | 未收斂原因 | 分類 |
|---|---|---|---|---|---|
| round2（上一 session） | `6bfed450…` | REJECT | REJECT | P0-1 計數漏 SKIPPED；P0-3 wrapper 缺；P0-5 rollout 在 Main profile；P0-6 無生成 INVOKED/consumer receipt；P0-7 探針真的建檔；P0-8/9 缺 closure 證據 | 真產品/證據缺陷 |
| round3 | `55935945…` | REJECT | REJECT | (1) full-suite 測試 `test_r10_loop_audit_integrated` 把 loop audit 寫入 `AES/evidence/r20/loop-audit.json`，造成封存歷史漂移；(2) `verify_run_receipt` 信任 stored `oracle_custody.ok`、`run_goal` 未強制 rollout custody，且缺 forged/oracle-tamper/log-deletion 負測 | 真缺陷：測試汙染封存證據＋P0-5 驗證不完整 |
| round4 | `1f1da686…` | **ACCEPT** | REJECT | (1) P0-1 只驗 nodeid/函式存在，未把測試檔 bytes 綁進 receipt；同 nodeid 改寫測試 body 仍可過；(2) `validate_r23` 預設 `require_independent_review=False`，pre-review `R23-SELF-CHECK.json` 報 `ok:true/PASS` 且 `review_gate:null` | 真缺陷：驗收綁定不足＋closure 語義錯誤 |
| round5 | `2856dc7c…` | REJECT | REJECT | 兩者皆 `REVIEW_CODEX_EXIT_NONZERO:124` / `REVIEW_RESULT_MISSING_OR_INVALID`：`review_runner.py` 硬編 `timeout=1200` 秒，R1/R2 各在 1200.03 秒被殺；逾時前兩者仍主動讀檔/跑指令（各 ~316 個 tool item；rollout 約 4.1MB/4.4MB），不是 substantive blocker | 機制缺陷：reviewer timeout 太短（不是驗收標準問題） |

## 2. Round5 timeout 根因（機制本身）

- `AES/bootstrap/review_runner.py` 的 `run_codex(..., timeout=1200)`：20 分鐘硬上限。
- 先前成功完成的 reviewer 實際 wall：round4 R1 748s、R2 446s；round3 R1 479s、R2 471s；round2 R1 704s、R2 531s。round5 這兩位在 20 分鐘時仍在多輪工具呼叫中（R1 已到 300+ calls），屬「需要更長時間但被硬殺」。
- 這不是 prompt/model/判定條件問題；不能以縮減證據審查範圍、改 reviewer prompt 或降格驗收求通過。唯一正確機制修補是延長 runner timeout。

## 3. 已落地的機制修補

1. `AES/bootstrap/review_runner.py`：新增 `REVIEW_TIMEOUT_SECONDS = 3600`，review call 由 `timeout=1200` 改為 `timeout=REVIEW_TIMEOUT_SECONDS`（1 小時）。write-probe 240s 不變。
2. `test_r23_p0.py::test_p0_08_review_runner_timeout_covers_full_review`：負/回歸檢查 timeout 設定，納入 builder mapping/negative mutants。
3. 保護區同步：以單一合併管理員腳本把 canonical review_runner 同步到 `C:\ProgramData\AES\gate\review_runner.py`，並在 guardian-pin 新增/更新該檔 SHA-256；不重設任何 reviewer 密碼、不改 reviewer prompt/模型/判定條件。
4. 每個新 subject 仍按原制度：重建 plugin-dist/ZIP/installed cache → 兩次全量 pytest → 一次證據彙整/凍結 → SYSTEM guardian 自動觸發 R1/R2。

## 4. 送審前自檢覆蓋率（本次追加）

- **P0-1**：receipt 增加 `test_files`（197 個測試檔的 SHA-256+bytes）；validator 逐一重算；負測 `test_p0_01_test_file_body_rewrite_same_nodeid_rejected` 保留同 nodeid 但改寫 body，必須 `TEST_FILE_HASH_MISMATCH`。
- **P0-8.4**：`validate_r23` 預設 `require_independent_review=True`；CLI 預設 closure 驗證要求 review（`--structural-only` 僅顯式非 closure 用途）；`review_gate=null` 時 self-check 回 `ok:false/status:FAIL/errors:["INDEPENDENT_REVIEW_MISSING"]`、`structural_ok:true`、`independent_review_required:true`，不報 PASS。負測 `test_p0_08_validate_requires_independent_review_and_null_gate_not_pass`。Post-review collector 只在真 signed R1/R2 ACCEPT 後寫入 final `R23-SELF-CHECK.json`/`R23-CLOSURE-REVIEW-GATE.json` PASS。
- **P0-5**：`verify_run_receipt` 即時重驗 oracle 路徑/SHA/digest/ACL；`run_goal` 走 `verify_rollout_custody`； forged/oracle-tamper/log-deletion/Main-writable 負測齊全。
- **封存歷史**：validator `SEALED_HISTORY_TREE_PINS` 覆蓋 evidence/r14,r18–r22；測試不再寫入 r20；r20/loop-audit 已還原 baseline `b2660482…`。

## 5. 累計成本與牆鐘（reviewer runner receipts）

| 輪次 | R1 wall | R2 wall | R1 tokens | R2 tokens |
|---|---:|---:|---:|---:|
| round2 | 703.8s | 531.1s | 4,933,469 | 5,175,579 |
| round3 | 479.3s | 471.1s | 3,769,196 | 4,557,186 |
| round4 | 748.2s | 446.1s | 7,872,749 | 3,483,276 |
| round5 | 1200.0s (exit124) | 1200.0s (exit124) | not returned (0 recorded) | not returned (0 recorded) |
| **合計（實測）** | **3,131.4s** | **2,648.3s** | **16,575,414** | **13,216,041** |

- 實測 reviewer wall 合計 **5,779.7 秒（1h36m20s）**；round5 逾時前實際 token 未被 runner 回傳，未計入（另有兩份 ~4.1/4.4MB rollout 可日後離線估算）。
- 已完成的 reviewer token 合計 **29,791,455**（round2–4；round5 0 recorded）。
- 本 RCA 不把成本當停工理由；依 Owner 指令續跑 loop-to-closure。

## 6. 結論與後續

1. round5 的兩個 REJECT 是「機制 timeout」而非新 substantive finding；修 timeout 後重建新 subject 再送一輪。
2. 若後續再有 substantive REJECT：修該阻斷、重跑全量、重建/凍結、再由守門員自動送審，不設輪數上限；每 2 輪未結案再更新本 RCA。
3. 不收斂風險已被具體消除：P0-1 內容綁定、P0-8 closure 預設要求簽章、P0-5 live custody、封存歷史釘選、reviewer timeout 均已實作並有負測/回歸測。
