# TASK LIST — AES P1 升級修補施工（續跑完成）

狀態：[x] DONE（含限定/僅餘 Owner 權限門）、[~] IN_PROGRESS、[ ] READY、[!] HOLD。主清單同步 TASKS.tsv；最終以 FIVE-CONDITIONS-RECONCILIATION.json 為準。

- [x] T00 WP-PEV3-01｜原件讀回、基線快照、goal/plan/tasks/task-list、v3 落盤對齊（v1 superseded、v2 不落盤） — `DONE`（evidence/T00/）
- [x] T01 WP-PEV3-01｜touch-surface generated manifest、canonical closure、fail-up 路由、反 gaming 負測 — `DONE`（AES/tests/test_pev3_touch_surface.py; AES/evidence/p1-pev3/P1-CLOSURE.json）
- [x] T02 WP-PEV3-01｜全域殘餘帳 append-only hash-chain、preauth acceptor、EVENT_DRIVEN 重開、P1-BACKLOG、StoryForge 查證 — `DONE`（AES/evidence/p1-pev3/P1-RESIDUAL-LEDGER-SUMMARY.json; AES/evidence/p1-pev3/STORYFORGE-BOUNDARY-QUALIFICATION.json）
- [x] T03 -｜P0-6 AIKD 反模板：先降級 R23 AIKD_WIRING/GAP-R23-006→UNVERIFIED；duplicate-degree/near-template；歷史 56-capsule/~10-content 回歸負例；修完重判 — `DONE`（AES/evidence/p1-pev3/P0-6-RECLASSIFICATION.json; AES-CKRS/releases/p1-20261228/）
- [x] T04 WP-PEV3-02｜四門反儀式：Gate R/A/I/V 真證據、原意逐字、分母凍結、自評禁、專屬 policy binding、CV 分欄、terminal 全量 — `DONE`（AES/tests/test_pev3_gate_antiritual.py; AES/evidence/p1-pev3/TEST-RESULT-SUMMARY.json）
- [x] T05 WP-PEV3-03｜真實 effect facts、移除 hardcoded ROLLBACK_TESTED/grant_valid、實 state probe、validate_gaps 讀 residual_unverified、live pinned PDP/PEP — `DONE`（AES/tests/test_pev3_facts_probe.py; AES/tests/test_pev3_residual_ledger.py）
- [x] T06 WP-PEV3-04｜發布門 objective facts、缺值 HOLD、Owner grant、signed remote readback、public 分支 push AUTO 修正、StoryForge POST_BOUNDARY — `DONE`（AES/tests/test_pev3_release_gate.py; AES/evidence/p1-pev3/STORYFORGE-BOUNDARY-QUALIFICATION.json）
- [x] T07 WP-PEV3-05｜technical_pass／owner_acceptance 分離、刪 accepted=not errors、八欄 consequence card — `DONE`（AES/tests/test_pev3_owner_split.py; AES/tests/test_pev3_e2e.py）
- [x] T08 WP-PEV3-06｜雙獨立 countersign、不可操控抽樣、四轉換點守則（OPA shadow、Cedar 不裝、AIKD 分級、Hermes 提案） — `DONE_TEST_ENV_ONLY`（AES/tests/test_pev3_countersign_sampling.py; AES/tests/test_pev3_transition_points.py）
- [x] T09 WP-PEV3-07｜既有 runtime e2e 回歸、P1/P2 三軸表、manifest/readback、無第四 runtime — `DONE_TEST_ENV_ONLY`（AES/tests/test_pev3_e2e.py; AES/evidence/p1-pev3/EVIDENCE-INDEX-PEV3.tsv）
- [x] T10 WP-PEV3-08｜AMBP r23 編制：Gate A、原意逐字、分母凍結、落點對帳、bootstrap 必列、v3/外審形狀、四轉換點明文 — `DONE_GATE_A_PASS_TEST_ENV_ONLY`（AES/evidence/p1-pev3/AMBP-VALIDATION.json; AES/AMBP/r23/review/independent-spec-verifier.json）
- [x] T11 -｜第二席就緒（六項隔離試跑）＋常規外審換形（Orca 唯讀第二席、未簽章外審/異 harness 複核、舊 guardian 退役不修計時器、兩 reviewer 凍結待命、薄簽章 S 一位）＋R-02/R-03 — `DONE_WITH_OWNER_GATE_ORCA_V5`（AES/evidence/p1-pev3/EXTERNAL-REVIEW-DELTA.json; fleet/seat2-claude-code/receipts/TRIAL-RECEIPT.json）
- [x] T12 -｜信任根切片：signing ACL 整鏈、憑證/帳號收斂、一次提權全預驗安裝包、阻斷分類＋指紋漂移＋審查前凍結；R-04..R-10/R-12..R-14 處置 — `DONE_WITH_OWNER_GATE`（AES/evidence/p1-pev3/TRUST-ROOT-SLICE.json; AES/evidence/p1-pev3/PREVERIFIED-INSTALL-PACKAGE.json）
- [x] T13 -｜預算校準 R-11：八值依缺陷趨勢帳與歷史成本校準落盤；增量驗證預設、terminal 全量不省 — `DONE`（AES/evidence/p1-pev3/BUDGET-CALIBRATION.json）
- [x] T14 -｜v3 親驗 10 項全部實跑（負測必紅、正測必綠） — `DONE`（AES/evidence/p1-pev3/V3-SELFCHECK-RESULTS.json）
- [x] T15 -｜收斂交付：五條件對帳、全量測試綠、安裝 e2e、installed=sealed 指紋、封存推送讀回＋還原演練、殘餘帳、缺陷趨勢、白話報告 — `DONE_WITH_OWNER_GATES_ONLY`（AES/evidence/p1-pev3/FIVE-CONDITIONS-RECONCILIATION.json）
- [x] C01 續跑｜F-01/F-02 residual ledger：REOPENED 持續阻擋直至簽章 closure；事件/closure/rejection 簽章；合法狀態轉移；state-fold 重驗 self-accept/role/preauth digest — `DONE`（AES/tests/test_pev3_residual_ledger.py; AES/src/aes/r23/residual_ledger.py）
- [x] C02 續跑｜F-03 Gate V duplicate/empty IDs 與 required one-to-one 對帳；負測必紅 — `DONE`（AES/tests/test_pev3_gate_antiritual.py; AES/src/aes/r23/four_gates.py）
- [x] C03 續跑｜F-04 Gate A/I/V verifier 簽章 pinned key 驗證與 subject/classification digest 綁定；負測必紅 — `DONE`（AES/tests/test_pev3_gate_antiritual.py; AES/src/aes/r23/four_gates.py; AES/tests/test_pev3_e2e.py）
- [x] C04 續跑｜F-05 verify_run_receipt 驗 Owner decision receipt 簽章/scope/subject/card，closure_eligible 由驗證狀態派生 — `DONE`（AES/tests/test_pev3_owner_split.py; AES/src/aes/r23/run_facade.py）
- [x] C05 續跑｜F-06 封死 legacy release_gate_r16 unsigned grant 路徑；route to pinned r23 gate — `DONE`（AES/tests/test_pev3_release_gate.py::test_legacy_release_gate_r16_grant_path_is_disabled）
- [x] C06 續跑｜F-07 r23 release gate 使用 pinned trust store/objective_facts_from_state，caller facts/keys 拒；plain tag main/tag 判讀 — `DONE`（AES/tests/test_pev3_release_gate.py; AES/src/aes/r23/release_gate_pev3.py）
- [x] C07 續跑｜F-08/F-09：verify_manifest 重算 diff/entries/tree；consequence_card residual_valid fail-closed；同型繞過面掃描 — `DONE`（AES/tests/test_pev3_touch_surface.py; AES/tests/test_pev3_owner_split.py）
- [x] C08 續跑｜AMBP r23 Gate A：獨立 spec verifier 簽章收據（第二席唯讀 CLI、brief 綁 v3 版本＋指紋＋subject、未簽章外審/異 harness 複核） — `DONE`（AES/AMBP/r23/review/independent-spec-verifier.json; trust-anchors/ambp-r23-verifier.pub; trust-anchors/ambp-r23-verifier-identity.json）
- [x] C09 續跑｜StoryForge R-P1-04 更正登記：公開參照 shw097-team/StoryForge（Owner 2026-12-18 授權；商業化前商標/LICENSE）；不施工 StoryForge — `DONE`（AES/evidence/p1-pev3/STORYFORGE-BOUNDARY-QUALIFICATION.json; AES/AMBP/governance/RESIDUAL-LEDGER.jsonl）
- [x] C10 續跑｜重建 AMBP/closure/freeze；全量測試＋v3 親驗 10 項；第二席 delta 外審循環直至 PASS/blocking=0 — `DONE`（AES/evidence/p1-pev3/TEST-RESULT-SUMMARY.json; AES/evidence/p1-pev3/EXTERNAL-REVIEW-DELTA.json）
- [x] C11 續跑｜收斂重封：五條件重算 all five true（或僅 Owner gates）；additive commit＋新 tag；release zip；restore drill；local readback；殘餘帳/缺陷趨勢；CLOSEOUT-REPORT v2（舊 HOLD 版 superseded 保留） — `DONE`（construction/AES-P1-UPGRADE-2026-12-28-01/CLOSEOUT-REPORT.md; AES/evidence/p1-pev3/FIVE-CONDITIONS-RECONCILIATION.json）
