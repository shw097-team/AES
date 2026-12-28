# 送審前自我對抗預審｜AES-P0-RCA-2026-12-27-01（修復後 round7B）

- 性質：fresh-context 唯讀對抗預審，不是 formal review verdict；不宣稱 ACCEPT、不取代外審、
  不改 reviewer prompt／模型／判定條件。
- 候選 subject：`d999b96e18a1e1483dfb2151e7635934bd198ee93f8435817077914e5ace7d18`（1020 files）。
- 紀錄時間（UTC）：2026-12-28。
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。

## 繼承判定（不重凍結）

- 合併 UAC 後僅同步 ProgramData 受保護組件、ledger 與 construction 收據；
  **AES 候選樹 subject 未變**（`d999b96e…`，1020 files，與 pre-bundle pin 相同）。
- 依 Owner 指示繼承同一候選樹的兩次全量 pytest 收據：
  - run1：`844 outcomes, 839 passed / 5 skipped`（`481.40s`，exit 0）
  - run2：`844 outcomes, 839 passed / 5 skipped`（`470.61s`，exit 0）
- 已重建唯一的 final closure evidence bundle/freeze（`R23-FREEZE.json`，subject `d999b96e…`）
  且 pre-review `R23-SELF-CHECK.json` 為 `ok=false/FAIL/structural_ok=true/review_gate=null/
  INDEPENDENT_REVIEW_MISSING`（不假 PASS）。

## L0 靜態預審

| 項目 | 結果 | 收據 |
|---|---|---|
| PowerShell parser（AES/bootstrap + p0-8 + ProgramData gate，29 檔） | syntax errors=0；1 檔 Main 讀取被拒（`sign_payload.ps1`，符合 A-06 保護） | `round3/PREREVIEW-ROUND7B-L0-PS-PARSE.json` |
| Subject/freeze/self-check/historical pin/structural validator/secret scan | freeze checks 全部一致；structural_ok=true；default require-review 回 `FAIL/INDEPENDENT_REVIEW_MISSING`；AES/PA/CKRS secret findings=0 | `round3/PREREVIEW-ROUND7B-L0-STATIC.json` |

## L1 行為預審

| 項目 | 結果 | 收據 |
|---|---|---|
| 兩次全量 pytest 對帳 | run1/run2 各 844 outcomes（839 PASSED / 5 SKIPPED），node set/outcomes 一致；198 test_files SHA-256 全部吻合；raw log hash/summary 對帳吻合 | `round3/PREREVIEW-ROUND7B-L1-BEHAVIOR.json`、`staging/run1-receipt.json`、`run2-receipt.json` |
| 定向 r23 測試（含 gate v2/bootstrap/cross-repo） | 51 passed（Main 非沙盒） | `round3/PREREVIEW-ROUND7B-L1-TARGETED.log` |
| A-04 P0-0..P0-9 red→green mutants | 10/10；mutation 紅、還原後綠、位元還原一致、執行前後 subject 不變 | `round3/L1-MUTANTS-REDGREEN.json`、`ACCEPTANCE-NEGATIVES.tsv` |

## L2 fresh-context 唯讀對抗預審（四軸）

子代理：McClintock（fresh context、唯讀、無預設 ACCEPT；不是 formal review verdict）。
對 `d999b96e…` 凍結候選包回報 5 件阻斷，原始 finding 保留如下（不刪改降級）：

| Finding | AC | Severity | Root family | 摘要 | 處置 |
|---|---|---|---|---|---|
| PR8-B1 | P0-8 / FRESH_REVIEW_GATE | Critical | 身分鏈／信任錨 | closure validator 可由 Main 傳入自訂 trust root / review config，偽造 R1/R2 ACCEPT 也能讓 `validate --review-config` 變綠 | 已修：`review_gate.py` 新增 canonical protected 路徑、strict owner/ACL 檢查與 `load_protected_review_bundle()`；`validator.py` 遇 caller `review_config` 預設回 `REVIEW_CONFIG_UNTRUSTED`，closure 改讀受保護 trust-store / review-archive；`cli.py` 移除 `--review-config`；新增負測 |
| PR8-B2 | P0-1 / RECEIPT_NON_FORGEABLE | Critical | 收據來源／行為證明 | P0-1 receipt 未綁候選 source tree，且 stability 未重驗 run2；手工合成 log/receipt 仍可過 | 已修可修部分：receipt 新增 `candidate_subject_digest`、`candidate_subject_file_count`、`runner`（kind/script SHA-256/python）與 raw-log `collected` 對帳；stability 重驗 run2 receipt/log/digest 與 `stable_node_digest`；另要求完整 pytest session header、collection line、outcome 全集與 summary 對帳。**殘餘**：本機收據無獨立 principal/OS attestation，不能密碼學證明「Main 同權限下未合成」；維持 `TEST_ENV_ONLY` / `host_authenticity_verified=false`，列 UNVERIFIED，不宣稱 host-attested |
| PR8-B3 | P0-5 / ROLLOUT_PROTECTED_CUSTODY | High | 保管 ACL／證據獨立性 | 權威 run 目錄未授予 `AESReviewers` 讀取，R1/R2 無法直接重算 | 已修源碼：`run_custody_worker.py` 對 run root/oracle/workspace/logs/run.json 加 `AESReviewers:(OI)(CI)(RX)`；consolidated admin 腳本對既有 run 遞迴補 ACL；待本輪單一 consolidated admin 套用後實測 |
| PR8-B4 | P0-8 / closure freeze | High | 凍結／收據一致性 | post-review collector 會覆寫 freeze 釘選的 `R23-SELF-CHECK.json`，破壞 freeze 自驗 | 已修：builder 先寫 pre-review self-check 並複製為 `R23-SELF-CHECK-PRE-REVIEW.json`，freeze 釘選該檔；collector 寫 final self-check 前先驗 freeze pin 的 pre-review 檔存在且 SHA 一致 |
| PR8-B5 | P0-8 / closure validator | Medium（阻斷宣稱路徑） | 行為／CLI 文件一致性 | 宣告的 `aes r23 validate --require-review` 無法轉綠，因 CLI 不傳 protected config | 已修：CLI 移除 `--review-config`，validation 一律走 protected loader；無受保護 verdict 時回 `FAIL/INDEPENDENT_REVIEW_MISSING`（正確 pre-review 狀態），真 review 完成後應可綠 |

### 非阻斷註記（保留）

1. `d999b96e…` 是 L2 當時的候選 subject；其後 PR8 修復改變 AES 檔案，因此該凍結
   與其兩次全量收據已失效，**不得**作為最終收據引用。新 subject 將重跑兩次全量、單輪重建
   凍結，再以 fresh context 重做 L2（`PREREVIEW-ROUND7C.md`）。
2. Round3 `L1-MUTANTS-REDGREEN.json` 仍綁舊 subject；對最終樹重跑後才計入 L1。
3. frozen P0-4 chain-run 完整 1,180 檔仍以 PA repo commit `9e1dbb5…` / tag
   `v0.1.0-r23-20261228-p0r8` 為權威，AES evidence 只存引用/摘要。

## 預審結論

- L2 對 `d999b96e…` 回報 5 件真阻斷；PR8-B1/B4/B5 已修，PR8-B3 待單一 consolidated admin
  套用後實測，PR8-B2 已縮小到 `TEST_ENV_ONLY` 本地收據的不可 attest 殘餘。
- PR8 修復改變 AES 候選樹，因此舊 d999 凍結已 relative 失效；本輪不重複凍結舊包，
  改走新 subject → 兩次全量 → 單輪 freeze → L2(7C) → guardian 外審。
- 預審無簽收權，不宣稱 ACCEPT；正式判定由 SYSTEM guardian 產生的 signed R1/R2 verdict 為準。
