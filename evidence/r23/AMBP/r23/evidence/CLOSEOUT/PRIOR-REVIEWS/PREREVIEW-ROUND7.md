# 送審前自我對抗預審｜AES-P0-RCA-2026-12-27-01（第一輪預審 → 修復後 round7）

- 性質：fresh-context 唯讀對抗預審，**不是**正式 review verdict，不宣稱 ACCEPT、不取代外審、
  不改 reviewer prompt／模型／判定條件。
- 預審對象（第一輪）：pre-review subject `e6aa76d1a56ee632a2c46cdc5e18cea9894a0096102db41a06fb0440a5720840`
  （1019 files）。
- 紀錄時間（UTC）：2026-12-28。
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。

## L0 靜態預審

| 項目 | 結果 | 收據 |
|---|---|---|
| PowerShell parser（AES/bootstrap + p0-8 + ProgramData gate，29 檔） | 0 syntax errors；1 個 Main 讀取被拒（`C:\ProgramData\AES\gate\sign_payload.ps1`，符合 A-06 保護） | `round3/PREREVIEW-ROUND7-L0-PS-PARSE.json` |
| Subject/freeze 重算、self-check 綁定、structural validator、secret scan（AES/PA/CKRS） | 全部一致；`structural_ok=true`；default require-review 回 `FAIL/INDEPENDENT_REVIEW_MISSING`（不假 PASS）；三 repo secret findings=0 | `round3/PREREVIEW-ROUND7-L0-STATIC.json` |

## L1 行為預審

| 項目 | 結果 | 收據 |
|---|---|---|
| 兩次全量 pytest（對凍結前 receipt 重算） | run1/run2 各 842 outcomes（837 passed / 5 skipped），node set/outcome 一致；test_files 198 檔 SHA-256 全部吻合；raw log hash/summary 對帳吻合 | `round3/PREREVIEW-ROUND7-L1-BEHAVIOR.json`、`staging/run1-receipt.json`、`run2-receipt.json` |
| 定向 r23 測試（真入口） | 沙盒內首次因 S06 loopback `WinError 10013` 假失敗 2 項；Main 非沙盒重跑 49 passed（含 gate v2/bootstrap/cross-repo） | `round3/PREREVIEW-ROUND7-L1-TARGETED-UNSANDBOXED.log` |
| A-04 P0-0..P0-9 red→green mutants | 10/10：mutation 紅、還原後綠、每次位元還原一致、執行前後 AES subject 不變 | `round3/L1-MUTANTS-REDGREEN.json`、`ACCEPTANCE-NEGATIVES.tsv` |

## L2 fresh-context 唯讀對抗預審（四軸）

子代理：Carver（fresh context、唯讀、無預設 ACCEPT）。
原始 finding 保留如下（不刪改降級）：

| Finding | AC | Severity | Root family | 摘要 | 處置 |
|---|---|---|---|---|---|
| PR7-F1 | P0-8 / FRESH_REVIEW_GATE | critical | 行為／身分鏈 | SYSTEM guardian `Get-Subject` 以 `sys.path.insert(root/src)` 匯入 Main 可寫候選程式碼（`full_scope`/`validator`），Main 可藉此在 guardian 取得 SYSTEM 執行權 | 已修：新增 protected-only `AES/bootstrap/gate_identity.py`（stdlib，只讀檔案算 subject/sealed pins），guardian 改呼叫 protected helper；加入 `test_p0_08_guardian_never_imports_candidate_code...` 與 parity 測試；待單一 consolidated admin 部署 helper/guardian 至 ProgramData gate |
| PR7-F2 | P0-8 / FRESH_REVIEW_GATE | 阻斷 | 結構／閘門 | guardian preflight 未強制 pre-review self-check 必須 `ok=false/status=FAIL/review_gate=null/errors 含 INDEPENDENT_REVIEW_MISSING` | 已修：guardian preflight 加入上述四項 fail-closed 條件與 `FREEZE_SELF_CHECK_NOT_PRE_REVIEW_PENDING`；加入原始碼行為測試；待 admin 部署 |
| PR7-F3 | P0-8 / FRESH_REVIEW_GATE | 阻斷 | 收據／ledger | `reviewed-subjects.json` 仍含 4 筆歷史 REJECT 條目；`collect_p0_8_evidence.py` 原樣複製整份 ledger 未檢核 | 已修源碼：`collect_p0_8_evidence.py` 驗證 ledger 每一條目必須 ACCEPT/ACCEPT/gate_status=ACCEPTED/gate_ok=true，否則 fail-closed；admin consolidated 腳本已備妥把 4 筆歷史 REJECT 遷移到 `attempted-subjects.json`，accepted ledger 清空；待 Owner UAC 執行 |
| PR7-F4 | P0-5 / ZERO_DECISION_GOAL | 阻斷 | 行為／存在性代理 | `verify_run_receipt` 接受自洽偽造 v2 run/rollout/seal；`path_main_writable` 依呼叫 principal 且不驗 owner/WRITE_DAC；synthetic fixture 可通過 | 已修：`verify_run_receipt` 綁定 pinned `custody-config.json`/`custody-pin.json` SHA、固定 custody root/run_id/run.json 位置、OS owner+DACL（Main SID 不得有 write/delete/change ACE）、reparse point 拒絕、Appx exe pin、worker receipt run/config/codex/caller/executor 綁定、seal 全 artifact hash/bytes、safe relative refs；新增 synthetic-outside-custody 負測與新欄位負測；以 Main 實測真實 ProgramData run `ok=true`；synthetic fixture 未 mock OS custody 時 `ok=false` |
| PR7-F5 | P0-4 / PA_NINE_GATES | 阻斷 | 收據／證據完整性 | `final_gate.sbb.*` 與 `consumed_receipt_digests` 多欄位被改寫仍回 ok=true（只驗 aggregate/少數欄位） | 已修：`chain_gates.py` 對 `final_gate.sbb` 全欄位（registry_ref/registry_sha256/decision_id/output_digest/receipt_refs/receipt_sha256）與整個 `consumed_receipt_digests` 字典逐欄重算比對，新增負測 `test_p0_04_final_gate_sbb_metadata_and_consumed_digests_are_bound`；PA 全量 352 passed/1 skipped、thin chain COMPLETE、PA evidence 重建、additive commit `9e1dbb5…`/tag `v0.1.0-r23-20261228-p0r8`/freeze readback ok |

### 非阻斷註記（保留）

- `review_gate_trigger.ps1` 對 valid REJECT 原回 4：已修為回 3（並驗 subject_digest、timeout 回 4），已併入 consolidated admin 同步。
- `reviewer_task.ps1` 一般 exception exit 3：外層 gate 以 runner receipt 缺失視為 invalid 4，無放行風險，保留。
- `gate_verify.py` 允許簽章有效但 blockers=[] 的 REJECT 為 valid REJECT：仍阻擋 closure，保留。
- P0-4 SBB consumer receipts 明示 `synthetic:true` 與 `TEST_ENV_ONLY`；registry/dual-consumption API 真重跑，但不是獨立下游系統。
- `AES/evidence/.../R23-PYTEST-RUN2.json` 為 JSON re-serialization，與 staging run2 receipt 解析後 digest/results/test_files 相同。
- `verify_v1_consumer_receipt` 參照路徑硬化屬非阻斷，保留。

## 預審結論與凍結紀律

- 第一輪預審抓到 5 件真阻斷（F1–F5）；依規則先修復再重建／重新凍結、再送 fresh-context 預審與 guardian 外審。
- 修復後 AES subject 已變更（需重建一輪）；**凍結後至審查完成前禁止重建證據**。
- 待 consolidated admin（5 項）完成、plugin-dist/cache 重建、兩次全量 pytest、install E2E、單輪 evidence build/freeze 後，
  另以 fresh-context 子代理對新 subject 重做 L0–L2 預審（紀錄另存 `round3/PREREVIEW-ROUND7B.md`）。
- 本檔不宣稱通過外審；外審判定以 guardian 產生的 signed R1/R2 verdict 為準。
