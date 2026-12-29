# GOAL — AES P1 升級修補施工（PRIVATE-ENOUGH v3）

- **Goal ID**: `AES-P1-UPGRADE-2026-12-28-01`
- **Owner authority**: 使用者 2026-12-28 本次直接指令（完整範圍，不縮小、不切片省略；WP-PEV3-01～08 全量納入；五條件依 v3 機械分級 S/M/L）。
- **輸入原件（唯讀錨點）**:
  - `research/aes-private-enough-v2-final-ckrs-2026-12-28-01/PRIVATE-ENOUGH-STANDARD-v3.md`
  - `research/aes-private-enough-v2-final-ckrs-2026-12-28-01/WORK-TICKET-PACK.md`、`work-tickets.tsv`
  - `research/aes-private-enough-v2-final-ckrs-2026-12-28-01/P1-P2-CLASSIFICATION.tsv`
  - `research/aes-private-enough-v2-final-ckrs-2026-12-28-01/research-report.md`、`claim-adjudication.tsv`
  - `construction/AES-P0-RCA-2026-12-27-01/`（CLOSEOUT-REPORT、v1 標準、Owner 收斂定案、DEFECT-TREND、freeze）
  - `fleet/seat2-claude-code/`（第二席建置現況）
  - Muse 研究包原路徑 `~/workspace/your_files/` 於本機不存在；依 `fleet/seat2-claude-code/specs/SPEC-PACK-STATUS.md` 記錄為 UNVERIFIED，不偽稱已讀、不落盤 v2。
- **P0 基線（不動、不重凍結）**: subject `e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4`；commit `66acb5abd2ad2711f7b1ec84b3d3529f58b41ca3`；tag `v1.1.2-r23-20261227`；v3 接受後第一個 additive commit `bf10f1a`（僅治理文件）。
- **宣稱上限**: `TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`public_release=false`。
- **原意錨**: AES 私人自用唯一控制面；一句指令全自主、零裁決、無人值守；範圍不縮小；證明強度分級；不假完成、不自批分類/分級、validate 真實輸出照實入帳；收斂交付≠PASS；`technical_pass` 與 `owner_acceptance` 分離，腳本不得代簽 Owner 接受。

## 完成定義（五條件全滿足，或殘餘依法入全域帳）

1. **不假完成**：每條 in-scope 需求具 `requirement → acceptance → real_entrypoint → executed_receipt → observed_outcome → verifier_verdict` 鏈；負測先紅後綠；無 receipt 不宣稱。
2. **真實測試綠**：最終 subject digest 綁定之全量測試（P0 全面回歸＋P1 新測）、安裝端到端、已安裝指紋＝封存指紋（或明列差異並 HOLD）。
3. **可追溯可回滾**：來源／需求／WP／artifact／raw evidence／gate receipt 鏈；base/head diff、pin、封存、還原演練。
4. **殘餘誠實列清**：全域 append-only hash-chain 殘餘帳（五欄位＋preauth acceptor＋EVENT_DRIVEN 重開）；禁入項不得入帳。
5. **宣稱不超標**：全程 `TEST_ENV_ONLY`；私人交付不授權發布；不新增第四 runtime/scheduler/daemon/第二意圖帳本。

## 停點

P1 目標與 TASK LIST 全部完成（或殘餘依法入帳）即停；不重開 P0、不重凍結 P0 subject、不追雙 ACCEPT、不改 reviewer 判定條件充綠、不對外發布、不花費、不碰憑證內容、不新增第四 runtime/daemon、不擴張 GENIE。下一階段待 Owner 授權。

## 最終狀態（2026-12-28）

- `HOLD_PARTIAL_CONVERGENCE_DELIVERY`；`all_five_conditions_fully_met=false`；`technical_pass=false`；`owner_acceptance=PENDING`；`private_deliverable_accepted=false`；`public_release=false`。
- claim_receipt_digest：`486f9979d8d91cc6fefbeaa1698e6b3bc6b6ad52b252bd99cf08b64434c21547`
- 詳見 `CLOSEOUT-REPORT.md` 與 `AES/evidence/p1-pev3/FIVE-CONDITIONS-RECONCILIATION.json`。


## 續跑定案（Owner 2026-12-28 核准；併入現行 goal/plan/TASKS/TASK-LIST）

HOLD 收斂交付不接受為終點。外審 blocking 為假完成級，必須修復續跑；誠實列 HOLD 不是合法出口。停點：外審 PASS 或 blocking=0（major 可入殘餘）、AMBP r23 Gate A 獨立 spec verifier 收據齊、全量測試綠、五條件對帳 all_five_conditions_fully_met=true 或僅剩 Owner 權限門 HOLD（V5 Orca、UAC、遠端推送 grant、owner_acceptance 簽署）。不做：遠端推送/對外發布、UAC 提權、開 Orca GUI、改 P0 封存、代簽 owner_acceptance、宣稱超過 TEST_ENV_ONLY。R-P1-04 StoryForge 改登記為 Owner 2026-12-18 授權之公開參照（商業化前處理商標/LICENSE），不再標 UNVERIFIED_CLAIM；不施工 StoryForge。


## 最終狀態 v2（續跑完成；舊 HOLD 段已被本段取代）

- 外審最新有效判定：第 11 輪 **PASS**（`未簽章外審/異 harness 複核`，blocking=0；major R11-M1 與 minor R11-M2/M3 已照實記於外審原文）。
- AMBP r23 Gate A：`structural_ok=true, gate_a_pass=true, status=GATE_A_PASS_TEST_ENV_ONLY`，第二席唯讀簽章收據 + 外部釘選 verifier pubkey/identity。
- 全量 pytest：**936 passed / 0 failed / 5 skipped**，exit 0，subject-bound（log sha256 `4385b75f3ac9082b038947ec876dea0ff4b16d36be1003ca71d9c1b6dcf3312e`）。
- 五條件對帳：**all_five_conditions_fully_met=true**；`technical_pass=true`；`owner_acceptance=PENDING`（腳本未代簽）；`private_deliverable_accepted=false`；`public_release=false`。
- 僅剩 Owner 權限門 HOLD：Seat2 V5 Orca（`BLOCKED_OWNER_MUST_OPEN`）、單次 UAC 提權、遠端推送 grant/readback、Owner acceptance 簽署。
- 封存：subject `ff453cded132270c3787f272ba1c750278d254d28359e3583f9feb8d06e91b94`（1092 檔）、closure `4764c8f78d4ea5fed5b8a388b72709a48c9c850df28a2d046aa02cb0ca718fc3`、commit `ac27769d434d0643c011f9d39d3cf1866b43a73a`、tag `v1.1.2-p1-20261228-converged`。
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。
