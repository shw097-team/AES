# AES Change Request Register — 2026-12-19

| 欄位 | 內容 |
|---|---|
| Mission / Project | AES（PA-ASES × CKRS 組合契約；v0.3.0 全域整合升級候選；v0.2.0 MAIN_PRIMARY 為前版歷史） |
| 日期 | 2026-12-20（Asia/Taipei；原 register 2026-12-19） |
| AMBP Revision | `2026.12.20-r3` 現行（v0.3.0，CR-AES-012..017）；`r2`/`r1` 為歷史 |
| 授權文字（僅 AES scope） | `authorized by Owner tasks 2026-12-19 and 2026-12-20` |
| 簽章狀態 | 本 register 不產生、不冒用任何密碼學簽章或外部 Owner 簽章 |

> 原則：本 register 只記錄本次 AES 候選工作範圍內之變更提案與 disposition。原 PA-ASES／CKRS workspace 為唯讀輸入；涉及 CKRS 或 PA-ASES 原 Repo 的變更只可保持 `PROPOSED`／`HOLD`，除非原權面另以真實授權核准。不得由 AES 文件或測試通過自我升格為正式資格。

## 1. CR 狀態總表

| CR ID | 主題 | 範圍 | 狀態 | 原 Repo 影響 | 授權／依據 |
|---|---|---|---|---|---|
| `CR-AES-001` | Thin joint profile 採納、portable ExecPlan fallback、lane caps、parent-child binding | AES staging 候選範圍 | `ACCEPTED_BY_OWNER_TASK_2026-12-19` | **無**；只套用於 AES 候選契約與 profile | `authorized by user task 2026-12-19`（僅 AES scope）；`藍圖 L139-168,206-261,486-567`；`lane-3 L76-262` |
| `CR-AES-002` | CKRS CI 版本漂移（`validate.yml` 0.6.0 vs `plugin.json` 0.6.1）＋ JIT O8 lifecycle fix | CKRS 原 Repo 提案 | `PROPOSED_TO_CKRS_OWNER` | **未套用**於 `CKRS_Workspace` 原 workspace；原 v0.6.1 bytes/tag/release 不變 | `藍圖 L409-416,464-485`；`研究報告 L64-79,216-225`；`lane-3 L609-623,746-769` |
| `CR-AES-003` | PA-ASES AMBP integration | PA-ASES 原 Repo 唯讀整合提案 | `PROPOSED_READ_ONLY` | **未套用**；PA-ASES 原 workspace 唯讀；`PRODUCT_HOLD`／J5 pending 不變 | `研究報告 L26-35,131-225`；`lane-3 L571-607,746-769` |
| `CR-AES-004` | CEE pre-registration（arms、paired design、holdout、gates） | AES 候選研究設計 | `READY_PROPOSED` | **無**；不執行真 CEE、不宣稱 `1+1>2` | `藍圖 L401-408`；`lane-3 L670-728` |
| `CR-AES-005` | CI candidate workflow / lock | 僅 AES Repo candidate-only | `CANDIDATE_ONLY_IN_AES_REPO` | **不套用**於 PA-ASES／CKRS；不設 required check、不取代 qualification | `藍圖 L357-400,464-485`；`lane-3 L625-669,746-769`；本專案 `作者授權範圍` |

## 2. CR 詳細紀錄

### CR-AES-001 — AES Joint Profile 與 Bounded Orchestration（已接受，僅 AES scope）

- **Disposition**：`ACCEPTED_BY_OWNER_TASK_2026-12-19`。
- **範圍（只限 AES staging 候選）**：
  1. 採納單一薄 `aes-joint` profile（schema `AES_JOINT_PROFILE`）；無第四 plugin／runtime。
  2. 允許 portable ExecPlan fallback（無 native Plan 時明示 `portable_execplan_fallback`，不宣稱 native-plan E2E）。
  3. Lane caps：CKRS full 宣告 2–4 條唯讀 lanes；AES shared active cap 3，以 wave 執行；multi-lane 要求 disjoint write scope 與 worktree isolation；Python threads 永不計為 lane。
  4. Parent-child binding：`bind-ckrs` 綁定 mission/goal/plan 與 CKRS child artifacts；local-test gate 為 `STRUCTURAL_ONLY_LOCAL_TEST`、`host_authenticity_verified=false`。
  5. 三輪 delivery 上限、early stop、resume 不重置；每 root cause 最多 2 distinct strategies；`effect_id` 穩定與 `UNKNOWN` 先 reconcile。
- **授權證據**：本次 user task 明確授權 AES scope；本 register 記為「authorized by user task 2026-12-19」。**不發明簽章**，不延伸至 PA-ASES／CKRS 原 Repo 的正式 promotion。
- **保留限制**：`PRODUCT_HOLD`／J5 pending（PA-ASES）、CKRS license `PENDING`、`1+1>2` 與 native-plan E2E `NOT_PROVEN`；AES `0.1.0` 僅 candidate / first usable。
- **依據**：`藍圖 L139-168,206-261,401-408,486-567`；`lane-3 L35-55,76-277`；`研究報告 L47-53`。

### CR-AES-002 — CKRS CI Drift 與 JIT O8 Lifecycle Fix（對 CKRS Owner 提案）

- **Disposition**：`PROPOSED_TO_CKRS_OWNER`；**尚未套用**，亦不得在本次 AES 工作中修改原 `CKRS_Workspace`。
- **問題一（CI drift）**：
  - CKRS 原 main 的 `plugin-dist/ckrs/plugin.json` 版本為 `0.6.1`，但 `.github/workflows/validate.yml` 硬編版本斷言 `0.6.0`，造成同 commit 版本權威不一致（`藍圖 L409-416`；`研究報告 L64-79`）。
  - 提案：在 CKRS 原 Owner 授權後，將檢查改為對 manifest／version 權威的一致性驗證並加負測（mismatch 必須失敗），不得改成永真檢查，也不得更動已發佈 v0.6.1 tag／zip／bytes。
- **問題二（JIT O8 lifecycle）**：
  - CKRS v0.6.1 `research-closeout` 將 gate 標為 `COMPLETED` 後，`jit-advance` 以 `ACTIVATION_REQUIRED` 拒絕把 O8 由 `READY` 轉為 `DONE`，形成 closeout 與 SKILL 順序互相卡住的生命週期缺口（`研究報告 L216-225`；`lane-3 L746-769`）。
  - 提案：由 CKRS 原 Owner 決定修法（例如 closeout 原子完成 O8，或允許 `COMPLETED` 後僅執行 O8 收尾命令），不得由本專案手改原 state 冒充完成。
- **原 Repo 邊界**：本 AES change 不套用此 CR；不修改 CKRS 原 workspace、tag、release assets 或 license 狀態（license 仍 `PENDING`）。
- **下一步**：送交 CKRS Owner 審查；通過前保持 `PROPOSED`。

### CR-AES-003 — PA-ASES AMBP Integration（唯讀提案）

- **Disposition**：`PROPOSED_READ_ONLY`。
- **內容**：AES 候選以 PA-ASES 作為 AMBP 編譯器與方法契約的唯讀輸入；`AMBP/sources.json` 由本 AES repo 的 Main 撰寫，編譯輸出只寫入本 AES repo 的 `AMBP/bundle`（`bundle.json`、`packs/01..04`、`dag.tsv`、`discovery.json`）。`paases_bridge.py` 只讀驗證，不 import `pa_ases` runtime、不改 PA-ASES 原 workspace。
- **原 Repo 邊界**：不修改 PA-ASES 原 AMBP／contracts／trust-root；不改變 `PRODUCT_HOLD`、J5 pending 或既有 freeze 分母。任何 PA-ASES 原 Repo 變更需 PA-ASES Owner 另案 CR。
- **依據**：`研究報告 L26-35,131-225`；`lane-3 L571-607`；`藍圖 L139-168,417-463`。

### CR-AES-004 — CEE Pre-Registration（Ready / Proposed）

- **Disposition**：`READY_PROPOSED`。
- **內容**：`src/aes/cee.py` 提供 `Study` 與 CLI `preregister`、`status`、`seal-holdout`、`open-holdout`、`record-trial`、`evaluate`；`Study(study_dir)` lazy 初始化 `<study>/cee-study.json`（`cee init` 語意）。預登記一次並固定 `registration_digest`、holdout 綁 digest 且僅可開啟一次、trial 不超過 cap、G0→G1→G2 順序、缺 telemetry／cost 不當 0；無真實 matched 實驗資料前 `1+1>2` 維持 `NOT_PROVEN`，repo 內 demo 標 `synthetic`（`藍圖 L401-408`；`lane-3 L670-728`）。
- **邊界**：本 CR 僅為研究設計與 harness ready；不代表 Owner 核准真 CEE 預算、模型執行或正式效果宣稱。真實驗需另依 Owner 預算與資料集核准。
- **下一步**：Owner 決定是否啟動預登記與後續實驗；維持 `READY_PROPOSED` 直至有真授權與執行證據。

### CR-AES-005 — CI Candidate Workflow / Lock（AES Repo Candidate-Only）

- **Disposition**：`CANDIDATE_ONLY_IN_AES_REPO`。
- **內容**：AES repo 的 `.github/workflows/validate.yml` 以 candidate workflow 形式存在（pinned actions、`permissions: contents: read`、`TEST_ENV_ONLY` 標籤；執行 pytest／version／doctor／manifest verify）；hash-pinned lock 若新增亦只可存在於 AES repo 作候選用途。不可設定為 required check，不可取代 PA-ASES qualification／trust-root，不可套用至 PA-ASES 或 CKRS 原 Repo；remote CI 狀態以真實 run 讀回為準，不把 candidate 當正式資格（`藍圖 L357-400`；`lane-3 L625-669`）。
- **邊界**：不建立 GitHub ruleset／required status checks、不擴權、不寫 status、不發佈。任何正式 CI gate 需另行 Owner CR 並核實 issuer、App、check 名、SHA 與受保護 context。
- **依據**：`藍圖 L357-400,464-485`；`lane-3 L609-623,746-769`。

## 3. 授權與非宣稱聲明

1. 本 register 僅將 `CR-AES-001` 記為本次 AES staging 工作已接受，依據是 user task；其餘 CR 均維持提案／候選狀態。
2. **不得虛構簽章**：本文件無 cryptographically signed approval；任何「accepted」文字只限本次 user task 授權的 AES scope，不等同外部 CKRS／PA-ASES Owner 簽核。
3. **PA-ASES**：`PRODUCT_HOLD`、J5 pending、原版本 `0.1.0`／core `2026.12.07-r1`、trust-root 與 frozen acceptance 分母均不變。
4. **CKRS**：license `PENDING`；原 v0.6.1 bytes 與 release 狀態不因本 register 改變；`CR-AES-002` 未套用。
5. **AES**：`0.1.0` 為 candidate / first usable；不宣稱 `PRODUCT_QUALIFIED`、`DELIVERED`、`CLOSED`、正式釋出、`1+1>2` 或 native-plan E2E。

## 4. 來源定位

- 藍圖範圍與限制：`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L139-168,206-261,357-485,486-567`。
- 研究報告要求、證據與限制：`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L26-35,47-79,131-225`。
- Lane-3 契約、phase、CR dispositions：`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/lanes/lane-3-design.md L35-55,76-277,571-769`。

---

# v0.2.0 升級 CR（2026-12-19；Owner 本次升級任務授權範圍）

> 本區記錄為 v0.2.0 候選升級（AMBP `2026.12.19-r2`）新增。**皆非外部權面簽章**；僅在 2026-12-19 Owner 升級任務授權（「對 AES v0.1.0 進行完整升級、驗證、測試」＋指定 CKRS 0.6.1 / PA-ASES Blueprint Compiler / FDE Stack＋可推送 `shw097-team/AES`）範圍內記錄 disposition。外部 PA-ASES/CKRS Owner、license、真 CEE 預算與 formal release 均維持各自 HOLD/PROPOSED。

### CR-AES-006 — Activation 強制閘門與每次啟用範圍（authorized by user task 2026-12-19）

- **Disposition**：`ACCEPTED_BY_OWNER_TASK_2026-12-19`（僅 AES repo 內 CLI/狀態機；不含新增 plugin/hook 或 native 直接繞過防護）。
- **內容**：M1–M4 啟用需 GoalCard（M2–M4）、ACTIVE ExecPlan、LaneMatrix（M1 單 lane；M2–M4 2–4 read-only 互斥 lanes＋distinct worktree/base_commit）與 HostCapabilityReceipt（M2–M4）；`activation validate --state` 登記單一 active activation（mission PK、衝突拒、replay 冪等）；`round begin`/`effect begin` 未登記拒。M0 native direct 仍為 atomic 例外（profile 保留）。
- **依據**：Owner 升級任務（2026-12-19）；v0.1.0 鑑定 B10/D-10/G1/G5；AC-AES-19、AC-AES-22。

### CR-AES-007 — 真實 CEE 效果研究（PROPOSED；未授權預算/資料/評審）

- **Disposition**：`PROPOSED`（維持）。本次升級僅硬化 CEE harness 完整性，不執行真 study；`1+1>2`、品質/成本優勢維持 `NOT_PROVEN`。
- **下一步**：Owner 需另行核准資料集、模型/effort、blind judge、預算與 trial 上限。

### CR-AES-008 — Host adapter／plugin／hook 入口邊界（PARTIAL；僅 CLI/狀態機）

- **Disposition**：`PARTIAL_ACCEPTED_CLI_ONLY`（本次授權不含新增 plugin/hook/常駐 scheduler）。
- **內容**：本次新增 `aes activation validate`、`aes lanes validate` 與 RoundGuard 強制消費；未新增第 4 plugin、未加 native hook。若需攔截所有 native 直接操作，需 Owner 另案核准 host adapter 邊界；真 host authenticity／fresh telemetry 仍待外部。

### CR-AES-009 — 版本、License 與結案命名（PARTIAL；版本 0.2.0 候選已授權；license/結案仍 PENDING）

- **Disposition**：`PARTIAL_ACCEPTED_VERSION_0_2_0_CANDIDATE`。本次升級授權版本 `0.2.0` 候選、AMBP `2026.12.19-r2`；AES LICENSE 仍 `PENDING`（見 `LICENSE-PENDING.md`），正式 release/closure 命名與 Owner 書面驗收仍待後續。`FIRST_USABLE_CANDIDATE` 升級候選，不宣 `PRODUCT_QUALIFIED`/`DELIVERED`/`CLOSED`。

### CR-AES-010 — 外部 CR 清單與唯讀邊界（維持 PROPOSED/HOLD）

- **Disposition**：`PROPOSED`；CR-AES-002（CKRS CI drift/JIT lifecycle）、CR-AES-003（PA-ASES AMBP 整合）、CR-AES-004（CEE 預登記）、CR-AES-005（CI candidate workflow）維持原狀態；本次未修改 `PA-ASES_Workspace`、`CKRS_Workspace` 或其 AMBP/Grant/tag/release/license；remote required check 不設立。

---

### CR-AES-011 — AES v0.2.0 主用升格、main 併入、工程衛生與結案移交（authorized by user task 2026-12-19）

- **Disposition**：`ACCEPTED_BY_OWNER_TASK_2026-12-19`（本次 Owner 明確授權「把本SESSION執行內容上推AES的REPO，並把AES本體 v0.2.0 升格為主用，並且併入MAIN」）。
- **內容**：AES 本體 v0.2.0（AMBP `2026.12.19-r2`）由候選升格為 **主用版本 `MAIN_PRIMARY`**；已通過審查的原始碼、AMBP bundle、文件、測試與證據全數位於 `main` 並推送 `shw097-team/AES`，本地指定資料夾 `AES_Workspace\AES` 與 main/origin/main 同步；候選狀態字樣更新為主用；執行本 session 工程衛生（歸檔/清理）並產出 `CLOSEOUT.md`、`HANDOFF.md`。
- **不變**：`1+1>2`/品質/成本優勢 `NOT_PROVEN`；native Plan E2E `LIMITED`；`host_authenticity_verified=false`；本地證據 `TEST_ENV_ONLY`；formal OSS release `NOT_AUTHORIZED`；AES LICENSE `PENDING`；PA-ASES `PRODUCT_HOLD`/J5 pending、CKRS v0.6.1 release/license `PENDING`；CR-AES-002..005/007/010 維持原 PROPOSED/HOLD；PA-ASES_Workspace/CKRS_Workspace 未改。主用升格不等於正式資格或外部 HOLD 解除。

---

# v0.3.0 全域整合升級 CR（Owner 2026-12-20 授權範圍）

### CR-AES-012 — P-1 Freeze / Import / Directory Alias（authorized by Owner task 2026-12-20）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **內容**：`AES-PA-ASES`＝PA main `8a9493e`（tree `54b886d…`）、`AES-CKRS`＝CKRS main `2ec7090`／v0.5.0（tree `b48c570…`、plugin tree `6fbabda…`）之私人本機 clone；新 clone 無 origin、baseline tag、SHA inventory；`AES-PA-ASES`／`AES-CKRS` 僅目錄別名，不改 upstream plugin ID/version/tag，不公開散布上游副本。
- **邊界**：原 `PA-ASES_Workspace`／`CKRS_Workspace`／`source` 未改；PA LICENSE private-use、CKRS/AES LICENSE-PENDING 保留；`AES_Workspace/freeze-manifests` 為 provenance。

### CR-AES-013 — CKRS v0.5.0 Rebaseline and Legacy 0.6.x Isolation（authorized by Owner task 2026-12-20 / Owner decision）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **內容**：profile／doctor／activation 改綁 `ckrs@0.5.0`；新 `ckrs_v050_bridge` 只讀 v0.5 OutcomeContract/JIT/report-audit/query-summary/manifest；舊 `ckrs_bridge` 只保留 legacy 歷史遷移；0.6.1／0.6.2 作反例，不得進 active binding。doctor `--ckrs-root` 執行 live version/tree 讀回。
- **邊界**：不改 CKRS 原 repo、tag、ZIP、release receipt；不宣 v0.5 品質／成本勝出（pilot 仍 `COST_FAIL`）。

### CR-AES-014 — Stable GoalKey / Acceptance Evidence Binding（authorized by Owner task 2026-12-20）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **內容**：`goal_bindings` 以 `goal_key` 阻止新 mission_id alias 重置三輪；ACCEPTED 必須有 64-hex `acceptance_digest` 與非空 `evidence_ref`，round row 綁定；缺回 `ACCEPTANCE_EVIDENCE_REQUIRED` 並保持 IN_FLIGHT。
- **邊界**：本機 SQLite 仍非 production fencing／受信時鐘；不宣正式 qualification。

### CR-AES-015 — CKRS Full Binding Consumption / Single-Lane Justification（authorized by Owner task 2026-12-20）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **內容**：`activation validate --ckrs-full` 在 M2–M4 無 v0.5 binding → `CKRS_BINDING_REQUIRED`；M1 必須 `single_lane_reason`；原 `--ckrs-binding` 只接受 `AES_CKRS_V050_BINDING_RECEIPT`。
- **邊界**：CLI gate 為授權入口之一；native direct 繞過仍屬已知 host enforcement 限制。

### CR-AES-016 — CEE Provenance Gate（authorized by Owner task 2026-12-20）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **內容**：非 synthetic trials 需 `telemetry_verified=true`、`raw_ref`、`judge_provenance`（judge_id、independent_of_maker=true、raw_ref）；缺或錯型 → `EVIDENCE_UNVERIFIED`、G0 false、claim_scope NOT_PROVEN；synthetic 仍 NOT_PROVEN。
- **邊界**：欄位仍 caller-supplied local structural declarations，非密碼學 attestation；真 CEE 需 CR-AES-007 另授權。

### CR-AES-017 — AMBP r3 / Engineering LOOP ≤5 / Delivery Readback（authorized by Owner task 2026-12-20）

- **Disposition**：`AUTHORIZED_BY_OWNER_TASK_2026_12_20`。
- **內容**：以 PA-ASES Blueprint Compiler 重編 AMBP r3（REQ-017..024、AC-27..35）；PA-ASES FDE 方法與原生工具鏈落地；工程全棧 LOOP ≤5、產品 L3 ≤3 分層；pytest/E2E/review/secret scan/delivery verify/push/readback 證據。
- **邊界**：`1+1>2`／品質／成本勝出不宣；PA `PRODUCT_HOLD`/J5、CKRS/AES license、正式 release J5 權面保留。
