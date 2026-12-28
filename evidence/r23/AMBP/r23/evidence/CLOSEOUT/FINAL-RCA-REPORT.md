# AES-P0-RCA-2026-12-27-01 最終 RCA 報告（私人標準收斂交付）

- 標籤：**私人標準收斂交付**（依 Owner 2026-12-28 收斂定案＋`PRIVATE-ENOUGH-STANDARD.md`；
  不稱工單結案／PASS）。
- 最終 frozen subject：`e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4`（1020 files）。
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；
  `production_release=false`。

## 1. 總覽

本票以 AES 1.1.2 / AES-CKRS 0.9.0 / PA-ASES Blueprint Compiler 0.6.1 / FDE Stack 0.5.1
工具鏈完成 additive r23 的 P0-0..P0-9 實作、行為測試、受保護保管、兩輪全量與安裝端到端，
並完成 L0/L1/L2 7C 預審、一次 SYSTEM guardian 外審、validate 真實輸出、封存與讀回。

外部審查一輪的機制結果：guardian 排程工作在 PT45M 執行上限被終止；R1 在 gate 1800 秒等待
逾時（`ROLE_INVALID`）；R2 模型 raw stream 於 11:46:36Z 完成並輸出 REJECT，指出 P0-6
反模板重複度／歷史 56-capsule 回歸證明缺口，但因 guardian/gate 已中止，未產生 signed
verdict 或 gate receipt。依 Owner 2026-12-28 私人夠用標準，此結果原文保存、列為殘餘
R-01/R-02/R-03，不重凍結、不重跑全量、不追雙 ACCEPT；`validate --require-review` 真實回
exit 1（`INDEPENDENT_REVIEW_MISSING`），紅列殘餘、不改成綠。

## 2. 各輪退件與收斂軌跡（摘要）

| 輪次 | subject | 結果 | 主要病根 | 後續處置 |
|---|---|---|---|---|
| R2 | `6bfed450…` | REJECT | P0-1 計數、P0-3 wrapper、P0-5 rollout Main 可寫、P0-6 INVOKED/consumer、P0-7 探針建檔、P0-8/9 證據不足 | 建立行為證據與受保護保管 |
| R3 | `55935945…` | REJECT | 全量測試寫入封存 r20 證據造成歷史漂移；P0-5 事後搬移與偽造 run 可過 | 封存歷史 pins；P0-5 受保護 worker |
| R4 | `1f1da686…` | R1 ACCEPT / R2 REJECT | P0-1 未綁測試檔 bytes；closure 預設不要求 review | test_files hash；closure 預設要求獨立審查 |
| R5 | `2856dc7c…` | TIMEOUT | reviewer 1200s timeout 過短（機制） | 延長 runner timeout；機制不計產品退件 |
| R6 | `f1c41590…` | R1 ACCEPT / R2 REJECT | P0-4 自述 fresh_review；P0-5 事後搬移；P0-8 fail-open/ledger/launcher | PA 真九閘、P0-5 受保護、gate 重寫 |
| R7 預審/外審 | `e087072e…` | L2 7C fake-completion=0；外審機制逾時 + R2 raw REJECT | R2 指 P0-6 反模板 near-template 與歷史 56-capsule 回歸證明不足 | 列四欄位殘餘，私人標準收斂交付 |

## 3. 最終根因與修復（P0-0..P0-9）

| P0 | 最終根因／修復 | 行為與負測證據 | 最終狀態 |
|---|---|---|---|
| P0-0 | 舊測試污染封存歷史樹；以 `SEALED_HISTORY_TREE_PINS` 釘 r14/r18–r22，測試不再寫入歷史樹 | `test_p0_00_*`、`R23-BASELINE-PINS.json`、兩次全量 | PASS_TEST_ENV_ONLY |
| P0-1 | 收據只驗 nodeid；後改為候選 subject/runner/collected/test_files bytes/兩次 stability 重驗，並補 pytest log header/outcome/summary 結構檢查 | `test_p0_01_*`、`R23-PYTEST-EXECUTION.json`、`R23-PYTEST-STABILITY.json`（839P/5S ×2） | PASS_TEST_ENV_ONLY；F-03 無 OS attestation 列 R-04 |
| P0-2 | registry/孤兒偵測接線與 COMPLETE 假宣告防護 | `test_p0_02_*`、`R23-REGISTRY*.json` | PASS_TEST_ENV_ONLY |
| P0-3 | 所有 effect 入口收斂到單一 `begin_effect`；真 facts、14 FORBID、3 ESCALATE、路徑逃逸、policy_context 偽造防護 | `test_p0_03_*`、`L1-MUTANTS-REDGREEN.json`（10/10） | PASS_TEST_ENV_ONLY |
| P0-4 | PA 九閘改真 assure/OIRP/SBB receipt；`final_gate.sbb` 全欄位與 consumed digests 逐欄重算 | PA commit `9e1dbb5…` / tag `v0.1.0-r23-20261228-p0r8`、`PA-R23-R8-FREEZE/READBACK.json` | PASS_TEST_ENV_ONLY |
| P0-5 | rollout/oracle 原先 Main 可寫；改 SYSTEM orchestrator + `AESRunWriter` 受保護 worker，執行當下寫入 ProgramData、Main 唯讀；reviewer 亦取得 RX | 新權威 run `run-20261228T104022Z-1ae6dc7b`、`P0-5-REAL-RUN-VERIFY.json`、Main write probes denied | PASS_TEST_ENV_ONLY |
| P0-6 | AIKD/CKRS SKILL 觸發、INVOKED/consumer receipts、fake all-x 拒絕、分母鎖定；反模板僅精確全欄指紋（R2 raw 指 near-template 不足） | `test_p0_06_*`、`P0-6-CKRS-EVIDENCE-SUMMARY.json` | 行為測試綠；R2 缺口列 R-01 |
| P0-7 | 三角色/路由/AGENTS/OS-唯讀探針；探針真被拒 | `P0-7-REAL-PROBES.json`、`test_p0_07_*` | PASS_WITH_HONEST_ENFORCEMENT_LIMIT（fallback 合成部分列殘餘） |
| P0-8 | reviewer 專用 OS 帳號/不可匯出 CNG/受保護 trust-store/SYSTEM guardian/fail-closed gate；PR8 修復 caller trust config、freeze pin、CLI protected loader；admin 兩次合併（pending=0） | `CONSOLIDATED-ADMIN-RECEIPT-ROUND7B-SECOND.json`、`SIGNING-ACL-READBACK.json`、`MAIN-CANNOT-SIGN-PROBE.json`、`GUARDIAN-VALIDATION-7C-e087072ecafb.json`；外審機制逾時 | 部分：外審無 signed 雙 ACCEPT，validate red 列 R-02/R-03 |
| P0-9 | 三套 plugin-dist/ZIP/installed cache 重建；secret scanner/doctor/LF-CRLF/tag mismatch/installed-only E2E | `P0-9-INSTALLED-CONSISTENCY.json`（all_identical=true）、`P0-9-INSTALLED-ONLY-E2E.json`（ok=true）、delivery pin ZIP `fad874…` | PASS_TEST_ENV_ONLY |

## 4. 預審與外審發現

- 第一輪 L2（`PREREVIEW-ROUND7.md`）：PR7-F1..F5（guardian import 候選碼、preflight
  fail-closed、accepted ledger 歷史 REJECT、P0-5 自洽 synthetic、P0-4 SBB metadata）已修。
- 第二輪 L2（`PREREVIEW-ROUND7B.md`）：PR8-B1..B5（caller trust root、P0-1 subject/stability、
  P0-5 reviewers 不可讀、post-review freeze 覆寫、CLI validate 不可綠）已修／已由 admin 部署。
- 最終 L2 7C（`PREREVIEW-ROUND7C.md`/`PREREVIEW-ROUND7C-L2-REPORT.md`）：fresh-context
  唯讀子代理 Maxwell 回報 **FAKE_COMPLETION_LEVEL=0**；F-01..F-06 為 proof-strictness/INFO，
  列殘餘，不重凍結。
- 外審一輪（`EXTERNAL-ROUND7-OUTCOME.md`）：R1 gate timeout；R2 raw stream REJECT 3 findings
  （P0-6 anti-template 56-capsule/near-template），原文保存；無 signed gate verdict。

## 5. 私人夠用五條件對帳（摘要）

1. 不假完成：攻擊清單 10 項有負測／探針，見 `round3/ATTACK-LIST-CROSSWALK.tsv`；
   Main 為 Administrators 群組成員之已知天花板列 R-09。
2. 功能實測綠：全量 844 outcomes（839 passed/5 skipped）兩跑一致；installed-only E2E ok；
   安裝/封存指紋 `all_identical=true`；至少一層施工者不可改的檢查＝L2 7C 對抗預審
   （外審一輪因機制逾時列 R-02）。
3. 可追溯可回滾：subject/evidence 凍結、AES additive commit/tag/push/readback、
   PA/CKRS freeze/readback，另有實際 tag restore drill 收據 `freeze/AES-R23-RESTORE-DRILL.json`。
4. 殘餘列清：四欄位殘餘表見 `CLOSEOUT-REPORT.md`。
5. 宣稱不超標：全程 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不宣稱正式資格或發布。

## 6. 結論

本票在私人自用標準下達「收斂交付」；完整封存、結構與行為證據、預審與外審 raw 紀錄、
validate 真實紅燈、四欄位殘餘清單均落盤並隨結案封存入 repo。
