# AES v0.3.0 Goal（AMBP 2026.12.20-r3；v0.2.0 歷史保留）

> 版本註記：本文 §1–§8 為 v0.1.0 歷史、§9–§10 為 v0.2.0 歷史；**現行 v0.3.0 以 §11 為準**。工程全棧 LOOP 上限為 **5**（Owner 2026-12-20），AES runtime L3 delivery rounds 上限仍為 **3**，兩者分層計數。


| 欄位 | 內容 |
|---|---|
| 日期 | 2026-12-19（Asia/Taipei） |
| Mission | 在 staging repo 建立首個可用的 AES v0.1.0 候選：完整 AMBP、可驗 bundle、可跑 CLI、可重現測試、真實證據與 Owner 授權的 GitHub repo。 |
| 施工位置 | `C:\Projects\Agent_Workspace\PA-ASES_ES_Workspace\AES-build-2026.12.19\repo`（隔離 staging；外部 repo 唯讀） |
| 授權來源 | U（本次 Owner 指令）；N-candidate（藍圖／既有研究）僅在經本 AMBP 明示採納處生效。 |
| 狀態 | Candidate；`PRODUCT_HOLD` 不變，J5 仍 pending，不宣告正式產品釋出。 |

## Goal statement

AES（Agentic Engineering Stack）是既有 PA-ASES 與 CKRS 的組合／路由契約，不是第四個 plugin 或第三個 runtime。v0.1.0 的目標是讓單一 Owner 能以自然語言目標、權限與約束驅動有界自主流程：AMBP → 真實執行 → 驗證／RCA → 修補 → 回歸 → 候選交付，同時保持 PA-ASES 工程主權、CKRS 知識研究主權與 Main 單一 canonical writer。

## Scope

- 採納 **3 個既有 plugin**（`pa-ases-blueprint-compiler` 0.3.4、`pa-ases-fde-stack` 0.1.0、`ckrs` 0.6.1）＋**1 個薄 `aes-joint` 資料 profile**＋`python -m aes` orchestration CLI；profile 只承載路由、模式、上限與降級規則，不重建 runtime。
- 建立 AMBP 四 PACK、治理／OpenSpec／驗收文件與可編譯 bundle（四 PACK＋`dag.tsv`＋digest／manifest 驗證）。
- 實作 AES CLI 契約：host capability probe、GoalCard／ExecPlan／LaneMatrix 驗證、activation receipt、三輪 bounded round guard、effect identity／reconcile、lane cap、CEE 預登記介面、readback／rollback。
- 建立可重跑測試（單元、schema／負測、整合、隔離、背景安全）與真實證據封存（raw command output、SHA-256 manifest、版本與 digest）。
- 在 Owner 授權的 GitHub repo 發佈候選版本，遠端 commit／tree／CI 狀態如實讀回；本階段只做私人候選交付。

## Non-goals

- 不新增第 4 個 plugin、常駐 scheduler、第二個 Goal／Plan 或第二個 canonical writer。
- 不改寫 `PA-ASES_Workspace` 或 `CKRS_Workspace`；只透過 CLI／file receipt 組合，不在 `aes` runtime import `pa_ases` 或 `ckrs`。
- 不重建原生研究、子代理、worktree 或 Codex 能力；AES 只做能力探測、路由、限制與誠實降級。
- 不變更 PA-ASES 既有凍結 denominator／Oracle／trust-root、`PRODUCT_HOLD`、J5 或正式 release 權限；不宣 `PRODUCT_QUALIFIED`／`DELIVERED`／`CLOSED`。
- 不宣公開 OSS、商標或 license 結論；不自動安裝外部工具；不執行未授權的外部效果、花費或權限提升。
- 不在沒有新一輪預註冊配對實驗前宣稱 `1+1>2`、速度、token 或品質優勢。

## Owners and authority

- **Single Owner**：定義目標、範圍、權限、預算與成功條件，批准變更、發佈與 formal release；Owner 不因無人值守而放棄核准邊界。
- **Main**：唯一 canonical writer／唯一合併者，持有 GoalCard、ExecPlan、activation／round／effect ledger、receipts／交付候選；子代理不得寫 canonical state。
- **CKRS 與其 lanes**：獨立研究 runtime；full research lanes 只讀（`read_only=true`、`canonical_writer=false`），不能自簽 PA-ASES 驗收或寫入 PA-ASES 規格。
- **正式權面分離**：既有 J5／trust-root／獨立驗收與 release 判斷仍由原權面處置；AES 只產生候選證據，不自我授權。
- **隔離邊界**：本 AES 工程只寫 staging repo；正式產品、舊 tag、受保護 Oracle／預期與 `PRODUCT_HOLD` 狀態不動。

## Bounded execution

- **Full-stack mission loop 最多 5 iterations（v0.1.0 歷史值；v0.2.0 本輪為 ≤3，見 §9）**；strict AES 每次 activation 必須先有 GoalCard、ExecPlan、LaneMatrix 與 activation gate；成功、terminal、HOLD 或無進展即停。
- **Strict delivery round guard 最多 3 rounds**：`ACCEPTED` 立即 early stop；第 3 輪 `FAILED` 為 terminal `EXHAUSTED`；第 4 次 `begin` 必須被拒。
- `resume`、rename、replan、rollback、新 worktree 或 crash recovery 均不得重置 round 計數或效果身分；`UNKNOWN` 在結構化 reconcile 前封鎖相依效果。
- 同一 mission 僅允許一個 active Goal／Plan；CKRS child run 必須綁定父 mission GoalCard／ExecPlan digest，不得建立第二個 active plan。

## Success criteria for first usable AES v0.1.0

1. **AMBP complete**：四 PACK、治理、OpenSpec 變更、驗收與決策紀錄齊備；無 blocking 缺件，來源角色與未證事項明列。
2. **Compiled bundle**：可執行編譯並驗證四 PACK＋`dag.tsv` 的 member SHA-256、`content_digest` 與 `bundle_digest`；缺件、多檔、tamper 均拒絕。
3. **Working CLI**：在乾淨環境可 `python -m aes`；核心操作（probe、init／validate、activation、round guard、effect／reconcile、readback／rollback）具確定性 exit code 且可無人值守執行。
4. **Tests pass**：單元／契約／負測／整合／隔離測試全綠；負測證明拒絕路徑；未執行的 live-host／遠端測試不得以 mock PASS 代替。
5. **Real evidence**：保留實際命令輸出、測試 raw、SHA-256 manifest、版本與 AMBP digest；結構性 receipt 必標 `TEST_ENV_ONLY`／`host_authenticity_verified=false`，不得捏造 telemetry。
6. **GitHub repo**：Owner 授權的遠端 repo 存在，remote commit／tree readback 與本地一致，secrets scan 通過；remote CI 狀態按實情記錄，未跑即 `NOT_PROVEN`。
7. **Readback and rollback**：可由 manifest 驗證交付物，並以 `git revert`／前一 tag 或 commit／flag-off 回滾；不得把候選交付稱為正式 release。

## Explicit NOT_PROVEN

- **`1+1>2` 與效率／品質優勢**：尚無 fresh、預註冊、matched 的 CEE A/B；未達 G0→G1→G2、CI 下界 `>0` 且 `J > N,P,C` 前一律 `NOT_PROVEN`。
- **Native Plan 端到端**：目前基線 `plan_available=false` 時，portable ExecPlan fallback 合法但只標 `LIMITED`／`portable_execplan_fallback`，不得宣稱 native Plan E2E。
- **遠端 CI**：本地 schema／負測通過不等於 GitHub Actions 或 required checks 已綠；需真實遠端 run／check readback 才能改變狀態。
- **其他 live-host 能力**：未在本機以真實 receipt 證明的並行、worktree/AC08、背景安全或恢復能力，均維持 `UNKNOWN`／`NOT_PROVEN`。

## 9. v0.2.0 升級 addendum（Owner 升級授權 2026-12-19；AMBP 2026.12.19-r2）

- **Owner 授權**：以 CKRS 0.6.1 Native Orchestration Gate + PA-ASES Blueprint Compiler 0.3.4 + PA-ASES FDE Stack 0.1.0 + 原生 GOAL/PLAN/唯讀多子代理對 AES v0.1.0 進行升級施工、驗證與測試；全棧 LOOP 最多 3 iterations；最大化重用既有工具鏈、只做必要最小自建；產物置於 `AES_Workspace` 並推送 `shw097-team/AES`。
- **v0.2.0 必須達成的功能升級（AES scope）**：
  1. **Activation 強制閘門**：`aes activation validate` 必須驗 GoalCard、ACTIVE ExecPlan、LaneMatrix（M1 單 lane；M2–M4 2–4 read-only 互斥 scope、distinct worktree/base_commit）、完整 HostCapabilityReceipt（ok/status/required flags/missing/plan_mode/host_authenticity_verified=false）與（若提供）CKRS binding；`RoundGuard.register_activation` 以 `mission_id` 為主鍵建立唯一 active activation（不同 receipt → `ACTIVATION_CONFLICT`、同 receipt 冪等 reused）；`round begin` 與 `effect begin` 未登記 activation → `ACTIVATION_REQUIRED`。
  2. **Effect mission 隔離**：所有 effect API 與 CLI 必填 `mission_id`；跨 mission 操作/查詢 → `EFFECT_MISSION_MISMATCH`；effect 狀態機（APPLIED 冪等、UNKNOWN reconcile 需非空 evidence、NOT_APPLIED 一次重試）維持。
  3. **CEE 完整性**：每次載入重算 prereg digest、trial 綁 matching registration_digest；holdout seal → record trials → open_holdout（重雜湊）→ evaluate（要求 opened 且重雜湊）；缺/改 holdout 拒；單 writer lock（`STUDY_BUSY`）；`confidence == 1 - alpha`；pair_id strip 正規化；cost/tokens/wall_seconds 非負；`synthetic_demo` 的 `claim_scope` 固定 `NOT_PROVEN`。
  4. **契約硬化**：full profile validation；scope 拒絕對/drive/UNC/`..`、正規化 `./`、重複 `/` 與大小寫；probe token 邊界；manifest 相對 exclude/out 自身排除/excluded 記錄/duplicate・file_count・total_bytes・sha 檢查/symlink 不跟隨；bundle 必要 5 成員與 unique/role/安全路徑；CKRS bridge dict/containment；argparse 一律 JSON error exit 2；新增 `activation`/`lanes` CLI。
- **不變邊界**：`1+1>2`、品質/成本勝過原生維持 `NOT_PROVEN`；native Plan E2E `LIMITED`（本機 `plan_available=false`）；`host_authenticity_verified=false`；PA-ASES `PRODUCT_HOLD`/J5 pending、CKRS v0.6.1 release/license `PENDING`、AES LICENSE 待 Owner 選定；不改 `PA-ASES_Workspace`／`CKRS_Workspace`；候選版本 `0.2.0`、AMBP `2026.12.19-r2` 仍為 `FIRST_USABLE_CANDIDATE` 升級候選，不是正式 release。

## 10. v0.2.0 主用升格與結案（Owner 2026-12-19 授權）

- **Owner 授權**（`OWNER-AUTHORIZATION-2026-12-19-main-promotion.md`）：把本 session 執行內容上推 AES repo；將 **AES 本體 v0.2.0 由候選升格為主用（`MAIN_PRIMARY`）並併入 `main`**；進行工程衛生整理與完整結案／移交。
- **升格涵蓋**：AES repo 原始碼、測試、AMBP `2026.12.19-r2` bundle、docs、evidence、manifest 均在 `main`；本地指定資料夾 `C:\Projects\Agent_Workspace\AES_Workspace\AES` 與 main/origin/main 同步；候選狀態字樣已更新為主用；歷史 v0.1.0 段落保留並標明歷史。
- **仍維持不變**：`1+1>2`、品質/成本優勢 `NOT_PROVEN`；native Plan E2E `LIMITED`；`host_authenticity_verified=false`；本地證據 `TEST_ENV_ONLY`；formal release `NOT_AUTHORIZED`；AES LICENSE `PENDING`；PA-ASES `PRODUCT_HOLD`/J5 pending、CKRS v0.6.1 release/license `PENDING`；PA-ASES_Workspace/CKRS_Workspace 唯讀未改。主用升格不等於正式 OSS release、J5 或外部 HOLD 解除。

## 11. v0.3.0 全域整合升級（Owner 2026-12-20；AMBP 2026.12.20-r3）

> 本節優先於 §9–§10 中任何 CKRS 0.6.1 的當期假設；§1–§10 保留為歷史。Owner 最新決策：**CKRS v0.5.0 是唯一整合基線；v0.6.1／v0.6.2 只作失敗版本反例**（`OWNER-AUTHORIZATION-2026-12-20-v03.md`）。

- **Mission**：完成 AES × PA-ASES × CKRS 全域整合升級，產出可安裝／可測試／可推送的新版 AES `0.3.0`；不修改或重作上游產品。
- **P-1 凍結／複製**：`AES_Workspace/AES-PA-ASES` 為 PA-ASES `main@8a9493e`（tree `54b886d…`）獨立本機 clone；`AES_Workspace/AES-CKRS` 為 CKRS rollback `main@2ec7090`（tree `b48c570…`、plugin tree `6fbabda…`、v0.5.0）獨立本機 clone；均無 origin remote、保留 baseline tag 與 SHA-256 inventory。`AES-PA-ASES`／`AES-CKRS` 是目錄別名，不改 plugin identity，不公開散布上游副本。
- **版本重接**：AES profile、doctor、bridge 由已廢棄 CKRS 0.6.1 改為 `ckrs@0.5.0`；新增 v0.5 OutcomeContract/JIT/report-audit/query-summary/delivery-manifest hash-bound read-only bridge；舊 `bind-ckrs` 只作 legacy 歷史遷移，不再被 v0.3 activation 接受。
- **狀態強化**：`goal_key` 阻止換 `mission_id` 重置三輪；`finish(ACCEPTED)` 必須有 64-hex `acceptance_digest` 與非空 `evidence_ref`；`--ckrs-full` 必須有 v0.5 binding；M1 必須 `single_lane_reason`；`doctor --ckrs-root` 做 live version/tree 讀回比對。
- **CEE 誠實化**：非 synthetic trial 要有 `telemetry_verified=true`、`raw_ref`、`judge_provenance`（獨立 judge）；缺失回 `EVIDENCE_UNVERIFIED`、`claim_scope=NOT_PROVEN`；synthetic demo 仍只證 harness。
- **AMBP**：以 PA-ASES Blueprint Compiler 從 `AMBP/sources.json` r3 重編四 PACK／dag／discovery／bundle；本 Goal、Master Blueprint、OpenSpec、acceptance cases、CR register 同步追加 v0.3 delta。
- **工具鏈**：`ckrs:research`／`knowledge-search`／`technical-investigation`、`blueprint-compile`、`fde-execute`／`fde-assure`／`fde-deliver`，以及原生 Goal、多子代理、worktree／檔案／命令；本機無 native Plan → portable ExecPlan `LIMITED`。
- **Loop**：工程全棧 LOOP ≤5 iterations；AES runtime L3 delivery ≤3 rounds、early stop、UNKNOWN 先 reconcile、五次未通過即停並保留 partial。
- **不可宣稱**：`1+1>2`、品質／成本勝出、Native Plan E2E、host authenticity、正式 J5/PRODUCT_QUALIFIED、AES/CKRS 正式 OSS release；全部維持 `NOT_PROVEN`／`LIMITED`／`PENDING`／`NOT_AUTHORIZED`。
