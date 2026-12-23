# PLAN — AES v1.0.0 全棧微重構 R0 研究收斂計畫

- 版本：`PLAN-R0-2026-12-23`（研究用；非施工授權）
- 狀態：`LIMITED`（研究整合已交付，R0 仍有 OPEN GAP）
- 對應 Goal：以主研究計劃為主軸，完成現況／意圖／需求／痛點／技術選型／目標／要求交叉比對、PLAN/TASKS、證據與交付，最後推送 GitHub 供參照
- 唯一 canonical writer：Main（本代理）；子代理只讀

## 1. 邊界與非目標
- 不改 AES 原始碼、不編譯 AMBP r13、不改 tags／release／GitHub ruleset、不宣稱 v1.0.0 已發布。
- 不新增第四 runtime、第二 planner、第二 scheduler、第二 canonical writer。
- v1.0.0 候選藍圖只作為研究輸入；任何正式變更必須走 Owner CR → Compiler → ABAR → Grant。

## 2. 已執行方法（本輪）
1. 掛載 AES 0.11.0／CKRS 0.7.0；記錄 `aes-version.json`、`aes-profile.json`、`ckrs-version.json`、`aes-doctor-ckrs-0.7.0.json`。
2. CKRS `brief --mode exhaustive` + `jit-init` 建立 O0–O8 DAG。
3. 3 個原生唯讀子代理並行：lane-1 主計劃／總藍圖／討論；lane-2 CKRS／Compiler／FDE 藍圖；lane-3 CORE/LANE 藍圖 + AES repo 現況。Main 唯一寫入。
4. Web 搜尋 2026-11-01 至 2026-12-23 外部資料；與附件引用比對；保存 `external-research.md`。
5. CKRS 原生 `search` 精確查詢、`report-audit --strict-coverage`、`evidence-verify`、`evidence-challenge`、`ledger-summary`、`manifest-build/verify`。
6. O4 發現 4 個真實證據缺口 → 動態加入 O1b/O3b → 定向重讀 → O4 recheck；O6 針對 release 授權執行 challenge；缺口保留為 OPEN。

## 3. 現行基線
| 項目 | 實測 |
|---|---|
| Git | commit `6a11fa9870a674c336712f65616215bf11c6e196`，worktree clean |
| 版本 | AES 0.11.0 / AMBP 2026.12.22-r12 |
| 測試 | 277 passed, 2 skipped (93.30s) |
| Manifest | 903 files verified；missing/unlisted/mismatch=[] |
| Loop | STRUCTURAL_PASS_ONLY；can_accept_mission=false |
| r12 FSAR | local ACCEPT；0 blocking；7 advisory；TEST_ENV_ONLY；covered_outcomes 14 active（106 committed universe=14+92） |
| CKRS | mounted 0.7.0；AES doctor expected 0.6.0 → BINDING_MISMATCH |

## 4. 研究 DAG 與五波
- W1：R0-01、R0-02、R0-03
- W2：R0-04～08（依賴解鎖）
- W3：R0-09～12
- W4：R0-13～17
- W5：R0-18（單一 canonical report → fresh RRR → Compiler handoff）
- 完整 18 包依賴、交付、負例、狀態見 `research-dag.json`。波次僅為排序，不是硬 barrier；任何缺 raw／錯 subject 即 HOLD。

## 5. 工作流階段
### Phase A — 本輪已完成（研究整合）
- A1 來源 manifest／inventory（11 份文件＋10 卷教程＋repo baseline）
- A2 三唯讀 lane 交叉分析
- A3 外部研究掃描＋反證
- A4 唯一 canonical `research-report.md`
- A5 evidence-verify + evidence-challenge + gap closure
**完成等級：LIMITED；非所有 R0 PASS。**

### Phase B — R0 關閉（後續，所有項目待執行）
- B1 補齊 R0-01/02/03 raw：Owner chronology、完整 tree/ABI/ruleset readback、真 host/model/provider matrix。
- B2 關閉 R0-06/07：裁決 CKRS 0.6.0 vs 0.7.0 pin；補 adapter／bridge／doctor／tests；取原始 AIKD ZIP/NRTV 並完成 45/32 與 DOC-00/EEE 驗證。
- B3 關閉 R0-16：242 條逐項 semantic applicability ledger；補 R0-16 四項缺失子義務 ID。
- B4 關閉 R0-17：預註冊三臂 CEE；同任務／Oracle／預算／host；缺 telemetry 保持 null。
- B5 完成 R0-18：fresh independent RRR 同一 digest；通過後才交 Blueprint Compiler。

### Phase C — 正式藍圖（需 Owner CR）
- C1 解決 Gate ID 命名碰撞與 15/20 CR crosswalk；建立 `R0-Gxx/R-Gxx/B-Gxx/E-Gxx` namespace。
- C2 Compiler 產唯一 AMBP r13：四 PACK + 六 payload + 雙向 traceability + delta/impact。
- C3 fresh ABAR 12 軸；`BlueprintAdmissionReceipt`（候選）同 digest；缺任一即 HOLD。

### Phase D — v1 施工與交付（未授權／不執行）
- D1 只有 ABAR ACCEPT + AES Grant 才可實作；FDE 以 3 rounds/2 strategies/UNKNOWN reconcile 執行。
- D2 新 `AMBP/r13`、`evidence/r13`、新 FSOC/Oracle；保留 106 outcomes lineage 與 r12 7 advisories。
- D3 fresh FSAR + 唯一 `orchestrator.verify_accept(MISSION)`。
- D4 另行 Owner release grant，才可 tag/release/readback。

## 6. Gate 與停損
- 每個 Gate 必須有：正例、破壞式負例、exact command/exit/test node、raw hash、subject/plan digest、時間、reviewer。
- 硬停損：scope/authority 不明、缺 raw、同源冒充獨立、過期 ABAR/Grant、UNKNOWN effect 未 reconcile、第三策略／第四輪、假 host／假 telemetry → HOLD／BLOCKED。
- 無 host telemetry 時所有成本／節省率＝`NOT_MEASURED`，不得填 0。

## 7. 交付物
- 主報告：`research-report.md`；外部：`external-research.md`；缺口：`gap-closure.md`
- 任務：`TASKS.md`／`tasks.json`／`goal-plan-tasks.json`；DAG：`research-dag.json`
- 證據：`evidence/evidence-result.json`、`challenges/o6/challenge-result.json`、各 CLI 收據
- 追蹤：`current-state-gap-matrix.csv`、`coverage-matrix.csv`、`evidence-ledger.md`、`reverse-audit.md`、`intent-quotes.md`
- 完整性：`source-manifest.json`、`delivery-manifest.json`、`report-audit.json`、`query-summary.json`
