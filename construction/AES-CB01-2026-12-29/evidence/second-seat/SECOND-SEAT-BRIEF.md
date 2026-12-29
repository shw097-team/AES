# SECOND-SEAT REVIEW BRIEF｜AES-CB01-2026-12-29（卡48）

- **Reviewer role**：fresh independent second-seat red-team reviewer；唯讀；只可寫本目錄下 `SECOND-SEAT-REVIEW.json` 與 `SECOND-SEAT-REVIEW.md`。不得修改 AES、construction room 其他檔案、卡21/30/31/44/54/17 目錄或在跑房。
- **Subject**：`70486e493cbfcb84087a0db85100fd3677da2b47b4758d2ef73f4fcdabe3c837`（1134 files）；請獨立用 `AES/src` 的 `full_scope._subject_from_root` 重算。
- **Build**：`p2-20261229-cb01`；ZIP `AES/release/aes-1.1.2-p2-20261229-cb01-plugin.zip`；plugin tree `5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6`；ZIP sha256 `77036bef70549846a2c599da952fec54b3cf3a3d8ee50ead978992011e621119`；delivery files 911。
- **Claim ceiling**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`published=false`；Owner acceptance for CB01 `PENDING_OWNER_FOR_CB01`。

## 必讀

- Owner/truth：`OWNER-TICKET-CARD48-VERBATIM.md`、`OWNER-TICKET-CARD48.md`、`OWNER-AUTHORIZATION-CB01.json`、`GOAL.md`、`PLAN.md`、`TASKS.tsv`、`HANDOFF.md`、`NINE-DIM-BASELINE.md`、`SOURCE-RECONCILIATION.tsv`、`DESIGN-THREE-QUESTIONS.md`。
- Current code：`AES/src/aes/p2/circuit_breaker.py`、`repair_harness.py`、`p1_wiring.py`、`p2_cli.py`、`cli_catalog.py`、`entry_truth.py`、`AES/src/aes/loop_audit.py`、`AES/src/aes/r23/baseline_patch_gate.py`、`AES/scripts/work_order_repair_harness.py`、`AES/tests/test_p2_circuit_breaker.py`、`AES/tests/test_p2_p1_wiring.py`。
- Closure/freeze/delta：`AES/evidence/p2/CB01-CLOSURE.json`、`CB01-FREEZE-VERIFY.json`、`CB01-FREEZE-SELF-CHECK.json`、`evidence/delta/DELTA-REVALIDATION-RECEIPT.json`、`PATCH-RECEIPT.json`、`BASELINE-PATCH-GATE-RECEIPT.json`、`BASELINE-PATCH-GATE-PLAN.json`。
- Acceptance：`evidence/acceptance/ACCEPTANCE-MATRIX.json`、A–E pytest logs、`SUPPORTING-pytest.log`、`P1-GATE-p2-cli.log`、`evidence/mutation/MUTATION-RECEIPT.json` + RED/GREEN logs、`evidence/real-work-order/REAL-WORK-ORDER-EVIDENCE.json` + `work-orders/WO-CB01-REAL-001`/`WO-CB01-REWORD-001` trip event/evidence/state、`evidence/ENFORCEMENT-POINT-PROOF.json`。
- Regression/seal/rollback/install：`evidence/regression/PYTEST-FULL-FINAL.log`（1001 passed, 5 skipped, 0 failed, exit 0）、`evidence/seal/LOCAL-SEALED-READBACK.json`、`evidence/rollback/ROLLBACK-MANIFEST.json`、`ROLLBACK-VERIFY.json`、`evidence/install/INSTALL-DISPOSITION.json`。
- Governance：`MAKER-QUEUE-REGISTRATION.json/.tsv`、`CARD21-RECONCILIATION.json`、`AES/AMBP/governance/P1-BACKLOG.tsv`、`AES/evidence/p2/P1-DISPOSITION-AUDIT.json`、卡20 原件在 `C:\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace\...\track2-dual-promotion-amendment-2026-12-29\review\`（唯讀）。

## 必查（紅隊角度）

1. **Subject/closure/freeze**：重算 subject 與 file count；驗 closure/freeze digest、CURRENT-STATUS 綁定、ZIP tree 與 plugin-dist tree、sealed readback；確認無 pycache、無 protected history 修改。
2. **唯一強制點/無繞過**：`admit_repair` 是否所有業務判斷只在該處；`run_harness_repair` 是否只在 allowed 後呼叫 action；`p2_cli` 是否只 `action=None` 無第二 action executor；是否有在狀態缺失/損毀/逾時/空回傳時 fail-open 的路徑；呼叫端能否自填 fingerprint 或 family name 繞過。
3. **雙鍵/指紋**：blocking_id 與結構 fingerprint 的雙鍵計數、換名/敘事/例句不重置、同號 ≥3、機制命名後同族重演 1 次、連 2 輪實例 blocking 不降；缺結構欄與 caller override 的反例。
4. **Trip 事件**：欄位是否含工單/blocking/族/計數軌跡/證據包路徑+digest/總管凍結同族+派副手；是否無 RCA 模板/無診斷；是否不改由 Owner 裁決；AES 是否不執行凍結以外動作。
5. **Trip 後/解鎖**：缺副手裁決拒絕、機制改造需換策略類別且非 INSTANCE、需已記錄一輪 PASS 審查、half-open 先過量測探針批、探針失敗/逾時再 trip 且總管呈報；確認不會把 `half_open_unlock` 當成可繞過 instance 的後門。
6. **接受 (a)–(g)**：親跑關鍵 pytest（用獨立暫存 basetemp、環境變數 `PYTHONDONTWRITEBYTECODE=1`、不得寫回 repo source）、檢查真實工單 exit 3、action marker 不存在、trip event digest 與 evidence bundle sha 相符、mutation 去掉 `_admission_decision` 後測試真的紅；不要只信報告。
7. **卡20 回放**：ATTEMPT-05..10 fixture 是否忠於原件（R2 已記 23 檔 sha）；六輪結構指紋是否同值；ATTEMPT-01..04 MECHANISM 不誤跳；card20 原件本身未改。
8. **卡21/MAKER/邊界**：PATCH_BASE 4 列無雙寫、未重開卡21出口門、不把卡21綠當本票新鮮證據；其餘三件套只登記未施工；C21-EXTRA-CG-01/FZ-01 去重；看板卡48/46/47 與 Muse 報告若未定位是否如實 UNVERIFIED；legacy r21 `FAMILY_LIMIT=2` 是否已被明文登記且不在現行 production path；安裝版未刷新是否明標。
9. **誠實限制**：純 control-plane checkpoint 不覆蓋 raw OS 直接寫檔；`TEST_ENV_ONLY`、Owner acceptance pending、cost/token 未誇稱。

## 輸出

- `SECOND-SEAT-REVIEW.json`：`verdict`（ACCEPT/REJECT）、`blocking_count`、`blocking_findings[]`（含 id/severity/title/evidence/required_fix）、`non_blocking_findings[]`、獨立 checks、`subject_digest_recomputed`、`file_count_recomputed`、`claims_ceiling`、`claim_ceiling="TEST_ENV_ONLY"`、`host_authenticity_verified=false`、`reviewer_provenance`（fresh native subagent、same_model_bounded=true、cross_family_independent=false、not Owner countersign）、`review_digest`。
- `SECOND-SEAT-REVIEW.md`：白話結論、blocking 清單/無、獨立重算值、限制。

發現 blocking 時，回傳精確 required_fix，不要自行修改。無 blocking 才判 ACCEPT。
