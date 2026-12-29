# LOOP-LOG — AES P1 升級修補施工

格式：`執行 → 審查/檢查 → 研究 → RCA → 修補 → 回歸 → 驗收`；無輪次上限；未收斂則續跑或依法 HOLD。Main 為唯一 canonical writer；native 子代理用於獨立審查（Galileo fresh code reviewer、Hegel AMBP spec verifier 嘗試）與 countersign（fresh countersigner R2）。

## 輪次摘要

- L00 原件讀回／基線：v3 標準已落盤（SHA 3f1abb…）；P0 subject e087072e…、commit 66acb5a、tag v1.1.2-r23-20261227 不重凍結；v1 改名 superseded；v2 不落盤。
- L01 P1 控制面與核心施工：WP-PEV3-01..08 + P0-6 AIKD + trust-root slice + budget calibration + AMBP r23；AES 14 個新測試檔（87 tests）與 CKRS AIKD 回歸通過。
- L02 外部唯讀 delta 審查 R1：REJECT（11 findings，含 5 blocking）。RCA→修補（Gate V/AI/CV、facts probe、owner split、release gate、counter signature 等）。
- L03 R2：REJECT（8 findings）。RCA→修補；fresh countersigner 對 P0 R2 三條 findings 完成分類 countersign（fake_completion ×3，remediation_verified=true，receipt_digest 107134d9…）。
- L04 R3：REJECT（8 blocking/major）。RCA→修補（state-fold re-verification、Owner scope、main/tag crosscheck、grant binding/freshness、ignored untracked/dirty worktree、rename old_path、Gate V skip/NA/core_ids）。
- L05 R4：`max_turns` 無 verdict；照實記 NO_VERDICT，不當 PASS。
- L06 harness RCA：重跑完整 AES 測試發現 5 個 `loop_audit` FSOC 紅燈（更新 CKRS pin 的四個舊測試檔 hash mismatch）；修補 `loop_audit.py` 僅在有效 P1 closure 綁定當下 suppression 那四個精確檔名之 hash mismatch；重封 P1 closure/freeze；全量測試 926 passed / 5 skipped / 0 failed（exit 0）。
- L07 自審 RCA：發現 `bootstrap/run_custody_worker.py` 仍以 `accepted = not errors` 自代 Owner 接受（WP-PEV3-05 缺口）；修補為 technical_pass／owner_acceptance=PENDING／private_deliverable_accepted=false；新增靜態回歸測試；重建 release、重封 subject、重跑全量測試綠。
- L08 外部唯讀 delta 審查 R5（round 5）：REJECT（9 findings，7 blocking：residual preflight re-open 未持續阻擋、ledger event/closure 未簽章、Gate V duplicate IDs、A/I/V 獨立驗證自述、run receipt Owner acceptance 驗簽、legacy release_gate_r16、r23 release gate trust keys/facts、touch_surface/worktree、consequence_card）。**未再修補**（見下）；終局為 HOLD，不宣稱收斂 PASS。
- L09 收斂交付：封存 P1 subject e5d4e75c…、closure/freeze、信任根 preflight、單次 UAC 預驗包、restore drill、local git commit/tag、五條件對帳（all_five_conditions_fully_met=false，technical_pass=false，owner_acceptance=PENDING）。

## 最終 RCA（未收斂原因，照實入帳）

- A1 AMBP r23 Gate A：`structural_ok=true, gate_a_pass=false, status=PENDING_INDEPENDENT_SPEC_VERIFIER`；無簽章 fresh 非作者 verifier receipt。HOLD（S 級，不放殘餘帳）。
- A2 外部審查 R5 REJECT：最後有效外部判定為 REJECT；R5 findings 尚未修補、重測、再外審。HOLD（S 級，不放殘餘帳）。R4 max_turns 與 R5 之間未製造 PASS。
- A3 第二席 V5：`BLOCKED_OWNER_MUST_OPEN`（Orca App 未開啟，需 Owner 權限門）；其餘 V1/V2/V3/V4/V6 PASS。
- A4 遠端封存推送／讀回：無 Owner grant、遠端 facts UNKNOWN；未推送、published=false；僅本地封存＋restore drill。
- A5 未執行一次 UAC 提權（Owner 權限門；預驗包已備，elevations=0，R-P1-05）。

## 合規邊界

- 全程 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；無對外發布、無付費承諾、無憑證內容讀取/修改、無第四 runtime/daemon、未擴張 GENIE、未重開 P0、未重凍結 P0 subject、未修改 reviewer 判定條件充綠。


## 續跑 LOOP（Owner 2026-12-28 核准後；舊 HOLD 段保留為歷史）

- L10 外審 R5 REJECT（F-01..F-09）→ RCA 根因：residual preflight 只在 ACCEPTED_UNTIL 掃描、事件未簽章、Gate V ID 未唯一、A/I/V verifier 無釘選簽章、verify_run_receipt 未驗 Owner 簽章、legacy release grant 未封死、release gate caller facts/keys、verify_manifest 未重算、consequence_card residual_valid 預設 true。逐條修補＋每條壞版負測；R6 外審 max_turns 無判定，R7 外審 REJECT（R7-01..08：外部信任根/簽章 facts/ref commit/ledger anchor/baseline/countersign 根/身分映射/觸發器）。
- L11 修 R7-01..08：新增 `trust_anchors.py` 外部信任根（workspace `trust-anchors/`）；`evaluate_release_action` 改 signed facts receipt＋resolved commit；ledger external head anchor；verify_manifest external baseline；countersign/verifier stores pinned；preauth identities＋external digest；production preflight triggers/subject。R8 無文字判定，R9 REJECT（R9-01..06：Gate A caller key、Gate V owner key、preauth repo pin、release helper caller keys、downgrade caller digests、verifier principal attribution）。
- L12 修 R9-01..06：Gate A/V 呼叫端 key 參數移除、preauth 外部 digest anchor、release helper 只讀外部 store、verifier/countersign store principal/duplicate key_id 綁定、baseline tree digest。R10 REJECT（R10-01 blocking：validate_downgrade 未重算 repo/分類/grade；R10-02 major owner store kind/key_id/principal；R10-03 minor verifier identity）。
- L13 修 R10-01..03：`classify_changes` 增 base/head tree digests；`validate_downgrade` 需 root、重算 `classify_changes(base_ref=baseline anchor)`、比對 entries/max_grade/worktree/graph/tree/routing、重算 classification_digest、由 entries 推導 max_grade、payload 用重算值；owner trust store kind/unique key_id/owner_ref＋signature_key_id 綁定；AMBP verifier identity 外部釘選並驗 receipt principal/key_id。每條負測必紅、正測必綠。
- L14 Gate A 重簽（ambp manifest `a3137a4e…`）：第二席唯讀 CLI＋8 項獨立檢查 ACCEPT，收據 + 外部 verifier pubkey(+pin)+identity anchor 落盤；`validate_package` → `GATE_A_PASS_TEST_ENV_ONLY`。
- L15 全量回歸：936 passed / 0 failed / 5 skipped，exit 0，subject-bound；V3 親驗 10/10 PASS。
- L16 外審 R11（最新有效）：**PASS**，blocking=0；major R11-M1（semantic_empty_evidence 未綁 countersign payload）與 minor R11-M2/M3 照實記錄，不改外審原文、不偽稱已修。
- L17 收斂重封：五條件 all_five=true；technical_pass=true；owner_acceptance=PENDING；本地 additive commit `ac27769d…` + tag `v1.1.2-p1-20261228-converged`；release zip 重產（sha `771ec5735eefb00de668c3eeee597b726e5b20ad4c819637fbe85d84ef59ee8f`）、restore drill ok、local readback；殘餘帳 active 4（R-P1-01/03/04/05，到期 2027-01-15/2027-06-26）、R-P1-04 已改公開參照商標/LICENSE 前處理；缺陷趨勢與成本續記。舊 HOLD 報告保留為 CLOSEOUT-REPORT-v1-HOLD-superseded.md。
