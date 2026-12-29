# PLAN — AES P1 升級修補施工

## 狀態模型

`READY → IN_PROGRESS → REVIEW → DONE`；任何驗收失敗進 `RCA → FIX → REGRESSION → REVIEW`。無 LOOP 輪次上限；未收斂強制自我 RCA 續跑。Main 是唯一 canonical writer；子代理唯讀探索／獨立審查／隔離驗證輸入，不寫 canonical。

## 控制面

- **JIT orchestration**：`harness/jit-state.json` 由 `harness/p1_harness.py` 維護；節點依賴見 `TASKS.tsv`。
- **HARNESS**：每次真執行落 `evidence/<task>/`（argv、cwd、exit、stdout/stderr sha256、subject digest）。
- **LOOP**：每輪 `執行→審查/檢查→研究→RCA→修補→回歸→驗收`；記錄於 `LOOP-LOG.md`。
- **動態 DAG**：依賴可 JIT 調整，但寫入 scope 不得重疊；Main 合併。

## 高階 DAG（WP-PEV3 全量納入，優先級標籤保留）

| 節點 | WP | 優先 | 等級 | 目的 | 依賴 | 主要產物 |
|---|---|---|---|---|---|---|
| P00 | WP-PEV3-01 | P1 | S | v3 落盤對齊、可重算 touch-surface manifest＋canonical closure＋fail-up routing、v1 superseded/v2 不落盤、v3 親驗 10 項 | — | `AES/AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md`（已落盤）＋v1 superseded；`TOUCH-SURFACE.generated.json`；`src/aes/r23/touch_surface.py`；`tests/test_pev3_touch_surface.py` |
| P01 | WP-PEV3-01 | P1 | S | 全域殘餘帳 append-only hash-chain、preauth acceptor、EVENT_DRIVEN 重開；P1-BACKLOG 單一權威；R-01～R-14 入帳/處置；RELEASE-GATE StoryForge 先查證 | P00 | `residual_ledger.py`、`RESIDUAL-PREAUTH.json`、`RESIDUAL-LEDGER.jsonl`、`P1-BACKLOG.json/tsv`、`RELEASE-GATE-PEV3.md` |
| P02 | WP-PEV3-02 | P1 | S | 四門反儀式：Gate R/A/I/V 真證據；原意逐字、分母凍結、自評禁、每門專屬 policy/rule/default/obligations；CV 分欄；terminal 全量 | P00 | `four_gates.py`、`tests/test_pev3_gate_antiritual.py`、policy bindings |
| P03 | WP-PEV3-03 | P1 | S | 真實 facts：移除 hardcoded `ROLLBACK_TESTED`/`grant_valid=true`；probe PidP；`validate_gaps` 讀 `residual_unverified`；live run pinned policy PDP/PEP；每門壞版必紅 | P00 | `effect_policy.py`/`run_facade.py`/`validator.py` 修補、`tests/test_pev3_facts_probe.py`、`tests/test_pev3_residual_ledger.py` |
| P04 | WP-PEV3-04 | P1 | S | 發布門 objective facts（缺值 HOLD）、Owner grant、signed remote readback、public 分支 push AUTO 修正、StoryForge POST_BOUNDARY | P00/P01 | `release_gate_pev3.py`、`tests/test_pev3_release_gate.py`、`RELEASE-GATE-PEV3.md` |
| P05 | WP-PEV3-05 | P1 | S | `technical_pass` / `owner_acceptance` / `private_deliverable_accepted` / `public_release` 分欄；刪 `accepted=not errors`；八欄後果卡 | P02/P03/P04 | `consequence_card.py`、`run_facade.py`/`cli.py` 修補、`tests/test_pev3_owner_split.py` |
| P06 | WP-PEV3-06 | P2 | S | 雙獨立 countersign、不可操控抽樣、四轉換點守則（OPA shadow only、Cedar 不裝、AIKD 分級、Hermes 只提案） | P00/P04 | `countersign_sampling.py`、`transition_points.py`、`tests/test_pev3_countersign_sampling.py`、`tests/test_pev3_transition_points.py` |
| P07 | WP-PEV3-07 | P2 | M/S | 既有 runtime e2e 回歸、P1/P2 三軸表、manifest/readback、無第四 runtime | P02–P06 | `tests/test_pev3_e2e.py`、`P1-P2-THREE-AXIS.tsv`、`EVIDENCE-INDEX-PEV3.tsv` |
| P08 | WP-PEV3-08 | P1 | S | AMBP r23 編制：原意逐字投影、分母凍結、落點對帳、自評禁、每門專屬 rule、bootstrap 必列需求、v3＋外審形狀、四轉換點明文 | P00–P07 | `AES/AMBP/r23/...`（machine-readable + generated markdown）、Gate A verifier、`tests/test_pev3_ambp_r23.py` |
| P09 | — | P1 | M/S | P0-6 AIKD 反模板：先降級 R23 AIKD_WIRING/GAP-R23-006 UNVERIFIED；duplicate-degree/near-template；歷史 56-capsule/~10-content 回歸負例；修完重判標籤 | P00 | `aikd.py` patch、`AES-CKRS/.../tests/test_r23_aikd_near_template.py`、fixture、receipt、`P0-6-RECLASSIFICATION.json` |
| P10 | — | P1 | S | 第二席就緒（六項隔離試跑）＋常規外審換形（Orca 唯讀第二席、穩定版指紋、未簽章外審/異 harness 複核；舊 guardian 退役不修計時器；兩 reviewer 帳號/鑰匙凍結待命；薄簽章 S 級啟用一位）＋R-02/R-03 | P04/P05 | `fleet/seat2-claude-code/receipts/TRIAL-RECEIPT.*`、`review-pipeline/…`、`R-02-R-03-DISPOSITION.json` |
| P11 | — | P1 | S | 信任根切片：signing ACL 整鏈、憑證/帳號收斂、一次提權全預驗安裝包、阻斷分類＋指紋漂移＋審查前凍結；R-04～R-10、R-12～R-14 逐項處置 | P00 | `trust_root_slice.py`、preflight/UAC 計畫、`R-04..R-14-DISPOSITION.tsv` |
| P12 | — | P1 | S | 預算校準 R-11：八值依缺陷趨勢帳與歷史成本校準落盤（不自填無依據）；增量驗證（delta review＋收據複用）列預設、terminal 全量不省 | P00 | `budget_calibration.py`/policy overlay、`BUDGET-CALIBRATION.json`、tests |
| P13 | — | P1 | S | v3 親驗 10 項（V3-11）全部實跑 negative/positive | P00–P12 | `V3-SELFCHECK-RESULTS.json`、`tests/test_pev3_v3_selfcheck.py` |
| P14 | — | P1 | S | 收斂交付：五條件逐項對帳（帳本生成）、全量測試綠、安裝 e2e、已安裝=封存指紋、封存推送讀回＋還原演練、殘餘入帳、缺陷趨勢續記、白話報告 | P00–P13 | `CLOSEOUT-REPORT.md`、`FIVE-CONDITIONS-RECONCILIATION.json`、`AES/evidence/p1-pev3/…`、commit/tag/readback |

## 不做

不重開 P0、不重凍結 P0 subject、不追雙 ACCEPT、不弱化 validate/攻擊清單、不改 reviewer 判定條件充綠、不對外發布、不花費、不碰憑證內容、不新增第四 runtime/daemon、不擴張成 GENIE 完整艦隊。Muse v2 不落盤。


## 續跑 DAG（2026-12-28 Owner 核准）

| 節點 | 目的 | 依賴 | 主要產物 |
|---|---|---|---|
| C01 | F-01/F-02 residual ledger：REOPENED 持續阻擋、事件/closure/rejection 簽章、合法狀態轉移、state-fold 重驗 | R5 | residual_ledger.py、test_pev3_residual_ledger.py |
| C02 | F-03 Gate V duplicate/empty IDs 一對一 | R5 | four_gates.py、test_pev3_gate_antiritual.py |
| C03 | F-04 Gate A/I/V verifier 簽章 pinned key 驗證與 payload 綁定 | R5 | four_gates.py、trust/pinned keys、tests |
| C04 | F-05 verify_run_receipt 驗 Owner decision receipt/scope/subject/card | R5 | run_facade.py、test_pev3_owner_split.py |
| C05 | F-06 封死 legacy release_gate_r16 grant 路徑 | R5 | release_gate_r16.py、test_pev3_release_gate.py |
| C06 | F-07 r23 release gate 只吃 pinned trust store + objective_facts_from_state、main/tag 判讀 | R5 | release_gate_pev3.py、tests |
| C07 | F-08 touch_surface verify_manifest 重算 diff/entries/tree；F-09 consequence_card residual_valid fail-closed | R5 | touch_surface.py、consequence_card.py、tests |
| C08 | AMBP r23 Gate A 獨立 spec verifier 簽章收據（第二席唯讀 CLI；brief 綁 v3 版本指紋＋subject） | C01..C07 | AMBP/r23/review/independent-spec-verifier.json、AMBP-VALIDATION |
| C09 | StoryForge R-P1-04 更正登記（公開參照商標/LICENSE 前處理） | — | residual ledger、backlog、disposition |
| C10 | 重建 AMBP/closure/freeze、全量測試＋v3 親驗 10 項、第二席 delta 外審（Claude Code→OpenCode Go→DeepSeek V4.1 Flash 1214 全釘、唯讀）直至 PASS/blocking=0 | C01..C09 | 新 subject、TEST-RESULT、V3-SELFCHECK、EXTERNAL-REVIEW round6+ |
| C11 | 收斂重封：五條件重算全部 true（或僅 Owner gates）、additive commit＋新 tag、release zip、restore drill、local readback、殘餘同步、缺陷趨勢、CLOSEOUT-REPORT v2（舊 HOLD 版 superseded 保留） | C10 | closeout v2、governance、evidence |
