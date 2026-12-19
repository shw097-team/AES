# AES v0.1.0 Goal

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

- **Full-stack mission loop 最多 5 iterations**；strict AES 每次 activation 必須先有 GoalCard、ExecPlan、LaneMatrix 與 activation gate；成功、terminal、HOLD 或無進展即停。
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
