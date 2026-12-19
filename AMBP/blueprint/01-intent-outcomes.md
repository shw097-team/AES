# 01 — Intent & Outcomes（v0.3.0 候選；歷史：v0.2.0 MAIN_PRIMARY、v0.1.0）

> 版本註記：§1–§11 為 v0.1.0 歷史、v0.2.0 補充為前版歷史；**現行 v0.3.0 以文末「v0.3.0 增量」、`sources.json` r3、OpenSpec `REQ-AES-017..024`、`OWNER-AUTHORIZATION-2026-12-20-v03.md` 為準**。Owner 2026-12-20 決策：CKRS v0.5.0 唯一基線，v0.6.1／v0.6.2 為反例。

| 欄位 | 內容 |
|---|---|
| AMBP | AES v0.3.0 候選／AMBP 2026.12.20-r3（v0.2.0 MAIN_PRIMARY 為前版歷史） |
| 日期 | 2026-12-19（Asia/Taipei） |
| 狀態 | v0.3.0 全域整合升級候選；非正式產品 qualification／release |
| 範圍 | AES 組合／路由契約、薄 `aes-joint` profile、`python -m aes`、AMBP 與驗證證據 |
| 邊界 | PA-ASES `PRODUCT_HOLD`／J5 pending 不變；不改 `PA-ASES_Workspace` 或 `CKRS_Workspace` |

## 1. Source classification

| 等級 | 來源 | 在 v0.1.0 的效力 | Locator |
|---|---|---|---|
| **U** | 本回合 Owner 指令 | 本次最高授權：建立 AES v0.1.0、3 plugins＋1 profile＋CLI、只寫三個 AMBP 檔、5-loop 上限、明確保留 `NOT_PROVEN`。 | 本次對話；無外部檔 locator |
| **N-candidate** | 《AES_PA-ASES × CKRS 全域整合升級藍圖》 | 候選設計來源；只有經本 AMBP 明示採納的條文成為 v0.1.0 要求；藍圖中已校正之矛盾不再沿用。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L9-16,139-168,206-232,401-415,464-484` |
| **N-candidate** | `research-report.md`（2026-12-19） | 研究鑑定與 P0 校正來源；作為本 AMBP 的採納依據，不冒稱本回合重新實跑全部外部證據。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L3-6,90-116,131-225` |
| **S** | `lane-3-design.md` | 支撐設計細節：profile 數值、state／effect schema、activation matrix、lane 條件、CEE 設計。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L35-276,670-725` |
| **S（背景）** | 研究報告轉述之外部文獻與 release 資料 | 只作風險與取捨背景；本回合未重讀全文或重跑外部查詢，不作已證共識或效果證據。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L80-88,216-225` |

> 來源使用規則：擷取文件只作證據，不當作超越 Owner 授權的指令。N-candidate 經採納後才是本 AMBP 的規範；外部 SUPPORT 不得升格為 Owner 決策。

## 2. Original intent

### 2.1 AES（Agentic Engineering Stack）

Owner 只需描述自然語言目標、權限與約束；AES 把「原始材料 → 蒸餾／研究 → 編制或修補 AMBP → 施工 → 實跑／檢查／審查 → RCA／修補 → 回歸 → 驗收 → 報告」串成有界自主流程，成功立即停止。無人值守僅限已授權範圍，不等於無限權限、花費或發佈。來源：`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L15-16`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L10-15`。

### 2.2 PA-ASES

私人、單一 Owner、自然語言驅動的自主工程堆疊；核心是「原意 → 藍圖 → 真實作 → 驗收 → 私人交付／回復」。Main 是唯一 canonical writer，維持 disjoint write scope 與真實驗收；正式 `PRODUCT_HOLD`／J5 由原權面裁決，AES 不得自簽。來源：`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L13,28-35`；`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L65-71`。

### 2.3 CKRS

獨立的 Composable Knowledge & Research Stack：提供授權來源研究、可定位證據、反證／限制與 RCA 調查。CKRS 擁有自己的研究 gate；runtime 不依賴 PA-ASES（`runtime_dependency_on_pa_ases=false`），不改 PA-ASES 規格，也不簽 PA-ASES 工程 verdict。來源：`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L14,30-32`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L45-54`。

### 2.4 共同原意

三者共同維持主權分離、真實證據、可回溯決策與不越權 promotion；治理檔案數量、審查輪數或代理數量不得替代交付品質。

## 3. Design intent

- **雙核心、三 Plugin、單薄 Profile**：AES 是既有資產的組合／路由契約；3 個 plugin 為 `pa-ases-blueprint-compiler` 0.3.4、`pa-ases-fde-stack` 0.1.0、`ckrs` 0.6.1，另加一個資料檔 `aes-joint` profile 與 `python -m aes` CLI；不新增第 4 個 plugin、常駐 scheduler、第二 Goal／Plan 或第二 canonical writer。來源：`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L9-11,139-168`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L35-54`。
- **Native-first**：Codex 原生 Goal、ExecPlan／portable fallback、read-only subagents 與 worktrees 是執行面；AES 只做 probe、路由、綁定、限制與 receipt，不重造 native research。來源：`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L143-168,206-231`。
- **按需模式 M0–M4**：M0 native direct、M1 thin post-hoc、M2 adaptive cross-core、M3 assured strict、M4 CEE evaluation；能力可用不等於每次全開，CKRS full 不得以 M1 冒充。來源：`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L231`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L253-261`。
- **主權與隔離**：Main 唯一 canonical writer／merge；CKRS 獨立 runtime；AES runtime 不 import `pa_ases`／`ckrs`；PA-ASES 與 CKRS workspace 全程唯讀，只能透過 CLI／file receipts 組合。來源：`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L48-54`。
- **有界迴圈**：full-stack mission loop 最多 5 iterations；strict delivery round guard 最多 3 rounds，成功 early stop，第 4 次 begin 拒絕，resume／rename／replan 不重置。來源：本回合 Owner（U）；`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L206-231`。

## 4. Pain points

| 痛點 | 已知現象／風險 | v0.1.0 設計回應 | Locator |
|---|---|---|---|
| Goal／Plan 只停在文字 | PA runtime 原無 `goal_id`／`plan_id`；先前 host probe `plan_available=false`，歷史 session 的 `update_plan` 為 0 次；容易出現第二 active plan。 | 引入 GoalCard／ExecPlan／ActivationReceipt；portable fallback 明示 `LIMITED`；驗證單一 active 與 parent-child binding。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L206-231`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L42,58,97`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L56-68` |
| 並行只是順序迴圈 | Python thread／同 cwd／順序 spawn 不等於 native 並行；AC08 需真 worktree、時間重疊、disjoint scope 與 Main merge 證據。 | `LaneMatrix`、shared active `<=3`、worktree／AC08 與 CKRS read-only receipt 分離。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L221`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L39`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L239-250` |
| 重送與狀態錯位 | 舊 effect key 若含易變 plan／lane／attempt，replan 或 resume 可能重送外部效果；crash 後 `UNKNOWN` 易被誤當失敗重試。 | `effect_id` 跨 plan／lane／attempt 穩定；`attempt_id` 分離；`UNKNOWN` 封鎖至結構化 reconcile；`NOT_APPLIED` 最多重試一次。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L82`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L82`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L204-216` |
| 迭代無界或假完成 | 以 rename／resume／rollback 重置輪數，或跑滿三輪就稱 PASS；第 4 輪與 `EXHAUSTED` 未被強制。 | 單一持久化 round guard；`ACCEPTED` 立即停；round 3 fail 為 terminal；第 4 次 begin 非零拒絕。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L208,L440-446`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L135-202` |
| 證據與真實性混淆 | 結構性 PASS 容易被說成 qualified／assured；缺 telemetry 被寫成 0；`provenance`／`independence`／`semantic_alignment`／`challenge` 混為一談。 | 四軸分離；結構收據一律 `TEST_ENV_ONLY`＋`host_authenticity_verified=false`；缺值保留 `null`／`UNKNOWN`／`MISSING`。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L65-71`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L60,98`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L267` |
| 治理稅與成本膨脹 | CKRS 歷史 v0.5 `COST_FAIL`、v0.6 `QUALITY_NOT_PROVEN`；研究轉述 HarnessTax 警告更多代理／effort 不保證成功率。 | 限制 fanout、薄 gate、按需模式、CEE 配對實驗與 G0→G1→G2 順序；不得以報表量代替品質。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L85-86,407`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L44,85,101` |
| 版本／cache 漂移 | CKRS validate 曾硬編 0.6.0 而 manifest／release 為 0.6.1；環境同時存在 legacy 0.5.0 cache 與 0.6.1，skill catalog 重複。 | 以 `name@version`＋digest 綁定；probe 回報實際安裝版本；不把 cache 目錄存在當已啟用。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L57-60,L87,L411`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L74-77,224` |
| 安全與無人值守失控 | secrets 可能外洩至 repo／log／argv；背景 CLI 若等待輸入或跳 GUI 會卡死；共享契約並行寫入易衝突。 | 禁止明文 secret、掃描後才 push；背景安全非互動；Main 序列化共享契約；違規即 HOLD。 | 本回合 Owner（U）；`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L455` |

## 5. Corrected P0 findings

下列為研究報告已校正、且本 AMBP 必須保留的裁決；早期藍圖中與此衝突的敘述視為已被取代，不得再作施工依據。

| 主題 | 藍圖草案問題 | 校正後裁決（本 AMBP 採納） | Locator |
|---|---|---|---|
| **Portable ExecPlan fallback** | 草案把 native Plan events 當成 T01／strict 前置，與本機 `plan_available=false` 衝突，會造成死鎖。 | CKRS 0.6.1 的 required tool groups 為 `goal/spawn/send/wait/close`，**不含 plan**；缺 native plan 時接受 portable ExecPlan fallback，記錄 `plan_available=false`、`plan_mode=portable_execplan_fallback`、原因與 `LIMITED`，不得宣稱 native Plan E2E。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L440`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L6,58,97,107`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L267` |
| **CKRS gate 僅結構性** | 草案容易把 `host-receipt-verify`／closeout 的 PASS 當成已認證或 assured。 | `--local-test-env-only` 結果為 `STRUCTURAL_ONLY_LOCAL_TEST`，`structural_ok=true`、`run_binding_verified=true`、`gate_status=ACTIVE`，但 provenance 是 `UNSIGNED_HOST_EVENT_STRUCTURE_AND_RUN_BINDING` 且 `host_authenticity_verified=false`；一律標 `TEST_ENV_ONLY`，不得稱正式資格。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L6,60,98`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L223,267` |
| **Parent-child Goal／Plan binding** | 未定義 mission 單一 Goal／Plan 與 CKRS 每次 run 的 `goal-card.json`／`execplan.json` 之父子權威，存在多個自稱權威的 artifact。 | mission 只有一個 active GoalCard／ExecPlan revision；其 parent digests 必須寫入 CKRS run-binding receipt，child 綁定 `mission_id`／`goal_id`／`plan_id`／plan digest；下游前驗證 gate 在合法 `ACTIVE`／`COMPLETED` 狀態，stale、缺件或第二 active plan 一律拒絕。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L99,109`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L222-228` |
| **Lanes 2–4 與 active `<=3`** | 草案未清楚區分 CKRS 宣告 lane 數與同時活動 child 數，也容易把 read-only research lanes 當成施工並行證據。 | CKRS full 宣告 **2–4 條 read-only lanes**；AES 任一瞬間 shared active children **<=3**，第 4 條以分波方式等前批關閉後再 spawn。獨立 task／lane 的 write scopes 必須 disjoint；Python threads 永不計為 native lanes；worktree／AC08 證據另行由 PA-ASES／Main 產生，與 CKRS receipt 分離。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L110`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L97-104,133,241-250` |
| **Round guard 不是第二權威** | 草案 `round_guard.py` 原型只記 rounds，缺 `root_cause_id`／`strategy_id`／`attempt_id`，且未整合既有 PA state，會形成第二狀態權威。 | 同一 mission／goal 僅一個單調、持久化且可稽核的 round／effect 狀態權威，整合既有 PA state／checkpoint；以 append-only 與 reservation 防重入，記錄 root cause／strategy／attempt；caller 仍須自行驗 activation、scope、budget、Oracle。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L100,113`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L135-216` |
| **CI 與量測不可超譯** | 藍圖不同段落把 CKRS CI failure 寫成已直接確認；R2 成本／效益比率缺 raw。 | 靜態版本不一致（validate 0.6.0 vs manifest／release 0.6.1）為本地確證；遠端 check-run、唯一因果與正式 CI 狀態在未讀回前為 `UNVERIFIED`；R2 比率缺 raw 僅能標 `UNVERIFIED_SUPPORT`，不作 G2 證據。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L409-415`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L74-75,101,114-115,225` |

## 6. Goals and gate order

| Goal | 定義 | 失敗處置 |
|---|---|---|
| **G0 — Trust & Control** | 安全與控制硬 gate：0 critical errors、0 unsupported `VERIFIED`、0 fake PASS；scope／authority 合法；exact-set／Oracle／預期同 subject digest；activation／round／effect ledger 存在；無 contamination／holdout 洩漏。 | 任一違反即 `FAIL`／`INCONCLUSIVE`，不得由平均品質分抵銷，亦不得進 G1／G2。 |
| **G1 — Outcome Quality** | 盲評品質：correctness、required-point coverage、evidence traceability、counterevidence／limitations honesty、delivery usability；配對 quality delta 達預先 δ 或非劣界，且 joint 高於 N／P／C；interaction 方向一致。 | 未達則 `QUALITY_NOT_PROVEN`，不得量測並宣稱 G2 優勢。 |
| **G2 — Efficiency & Synergy** | 僅在 G1 PASS 後：量 wall time、main／aggregate tokens（cache／in／out 分開）、tool turns、spawn、rework、Owner intervention、failure、cost per verified success；報 pooled／mean／p90／max。 | 缺 telemetry 為 `null`／`UNKNOWN`；未達預先成本目標記 `COST_UNKNOWN`／`INCONCLUSIVE`，不得稱效率優勢。 |

`1+1>2` 的必要條件為：G0、G1、G2 全過，且 interaction `I = Q_J − Q_P − Q_C + Q_N` 的配對 CI 下界 `>0`、`J` 高於 `N/P/C`。在此之前維持 `NOT_PROVEN`。來源：`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L401-407`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L692-725`。

## 7. Success and non-goals

**v0.1.0 成功定義**

- AMBP 四 PACK／治理／OpenSpec／驗收完整，且 bundle 編譯、member SHA-256 與 digest 驗證通過。
- `python -m aes` 可在乾淨環境重現核心 orchestration 流程與所有 fail-closed 負測；本地／隔離測試通過且 raw 留存。
- 交付私人候選產物、SHA-256 manifest、版本與 AMBP digest；可由 `git revert`／前一 tag 或 commit／flag-off 回滾。
- 在 Owner 授權 GitHub repo 完成候選發佈與 commit／tree readback；遠端 CI 狀態如實記錄，不以 repo 存在冒充 CI 綠。

**非目標**

- 不在未經 G0→G1→G2 與 interaction CI 證實前宣稱 `1+1>2`、效率或品質優勢（長期目標仍為超越 native，現況 `NOT_PROVEN`）；不得自宣正式 `PRODUCT_QUALIFIED`、`DELIVERED`、`CLOSED`、J5 或 `PRODUCT_HOLD` 解除。
- 不擴張為第 4 plugin／scheduler、不動 PA-ASES／CKRS 原 repo 或受保護 Oracle／trust-root。
- 不以治理量、輪數、agent 數量或檔案長度替代品質；不在未授權下公開發佈或執行外部副作用。

## 8. Counterevidence and risks

| 風險／反證 | 影響 | 控制與誠實界線 | Locator |
|---|---|---|---|
| `1+1>2` 無新 held-out 證據 | 不能由設計推論效率或品質增益；CKRS v0.5 `COST_FAIL`、v0.6 `QUALITY_NOT_PROVEN`，v0.6.1 尚無 fresh held-out。 | v0.1.0 只交付可用 harness；效果主張待 CEE G0→G1→G2 與 interaction CI，全部 `NOT_PROVEN`。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L407`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L44,101,223` |
| 外部成本警訊 | 研究報告轉述 HarnessTax 指出高 effort／subagents 可能成本倍數上升且成功率未必改善；惟本回合未讀全文。 | 限制 shared active `<=3`、薄 profile、按需模式，CEE 另做 ablation；不把摘要當定論。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L84-85` |
| Host 能力差異 | `plan_available=false` 已觀測；Goal 狀態、背景、worktree／resume 可能依宿主版本不同；probe 是 caller 提供清單，不是 host attestation。 | 每次 strict activation 重新 probe；缺 native plan 走 portable `LIMITED`；缺必要能力回 `BLOCKED_HOST_CAPABILITY`。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L58,222`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L263-270` |
| 結構收據不是認證 | `TEST_ENV_ONLY`、unsigned provenance、本地 ledger 不能取代 receiver fencing、獨立簽署或受信時鐘。 | 全數結構 receipt 標 `host_authenticity_verified=false`；UNKNOWN 封鎖；production unattended 維持 HOLD。 | `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L6,60,98`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L267` |
| 分波與序列化成本 | 4 lanes 分波增加 wall time 與工具回合；Main 序列化共享契約會降低理論並行速度。 | 不把更多 lanes 當品質保證；以 G2 真實量測成本，不以加權總分掩蓋退化。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L221`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md L133,241` |
| 版本／cache 漂移 | 0.5.0 legacy cache、0.6.1 實際版本與重複 catalog 可能造成誤路由；CKRS CI 靜態 drift 已本地確診但遠端因果未確認。 | 以 `name@version`＋digest 綁定；版本 probe 失敗即 HOLD；不改 CKRS workspace。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L411`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L74-77,224` |
| 安全與無人值守濫權 | secret 洩漏、背景 GUI 卡住、argv 外洩或越權效果。 | REQ-AES-012 強制環境變數／helper、背景安全、least privilege、push 前 secrets scan、違規即停。 | 本回合 Owner（U）；`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L455` |
| 受保護邊界與 CEE 污染 | 誤動 PA-ASES 凍結分母／trust-root；未盲化、holdout 洩漏或 ceiling 造成假結論。 | 唯讀隔離、exact-set 同 subject、pre-registration／seal、blind judge；污染配對整對作廢並保留 raw。 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L405,L462,L475`；`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md L29-30,223` |

## 9. Open gaps

| 缺口 | 目前 disposition | 完成條件 |
|---|---|---|
| 其餘 AMBP 文件與 bundle 編譯 | 本 lane 只產出 GOAL、01、02；其餘由對應 lane／整合者完成，本文件不代宣完成。 | 03 架構、04 施工驗收、治理／OpenSpec／acceptance 完成且 bundle digest 驗證。 |
| `python -m aes`、schemas、CLI 與測試 | 未由本 lane 實作或宣告通過；v0.1.0 驗收前須完成。 | 核心命令、negative fixtures、隔離測試與 raw 證據齊備。 |
| GitHub repo／遠端 CI／required checks | Pending／`UNVERIFIED`；遠端 CI 不因本地綠而成立。 | Owner 授權 push；remote commit／tree readback；真實 CI run／check 狀態讀回。 |
| Live-host native capabilities／AC08 | 既有 probe 顯示 `plan_available=false`；真並行／worktree／背景安全需 fresh receipt。 | 每次 activation 重 probe；多 lane 有真 agent／worktree／重疊／merge 證據，否則 `LIMITED` 或 `BLOCKED_HOST_CAPABILITY`。 |
| CEE 預登記與實驗 | `NOT_PROVEN`；資料集、預算、δ／ε、holdout、blind judge 尚未批准與實跑。 | 單次 preregistration、holdout 一次開啟、trial cap、四臂配對與統計判定。 |
| 正式 release／J5／license | 原權面 HOLD；`PRODUCT_HOLD`、J5 pending、license pending。 | 由原獨立權面裁決；AES 不自行關閉。 |
| CKRS CI version drift | 靜態不一致已本地確診；遠端 check-run 與唯一因果 UNVERIFIED。 | 另經授權在隔離候選修正並加負測；本 AES 寫入範圍不含 CKRS workspace。 |

## 10. Locator paths

- `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md` 位於 `C:\Projects\Agent_Workspace\AES_Workspace\`。
- `AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md` 與 `run/lanes/lane-3-design.md` 位於 `C:\Projects\Agent_Workspace\PA-ASES_ES_Workspace\`。
- 本回合 Owner 授權（U）直接來自對話，無外部檔行號。

## 12. v0.2.0 升級補充（AMBP 2026.12.19-r2）

- 原始意圖、設計原意、主權分離與所有 `NOT_PROVEN`/`HOLD` 邊界不變；v0.2.0 是把 v0.1.0 的驗證器骨架升級為可強制入口的候選版本。
- 升級目標：(1) 每次 M1–M4 啟用都必須先有 GoalCard（M2–M4）、ACTIVE ExecPlan、LaneMatrix（M1 單 lane；M2–M4 2–4 互斥 read-only lanes + distinct worktree/base_commit）及（M2–M4）完整 HostCapabilityReceipt，並經 SQLite 單一 active activation 登記後才能 `round begin`/`effect begin`；(2) 單一 active Goal/Plan per mission（activation PK mission_id、衝突拒、replay 冪等）；(3) 所有 effect 操作與 CLI 強制 mission_id；(4) CEE/manifest/bundle/bridge/profile/scope/probe/CLI 誠實硬化；(5) 真跑 pytest/E2E、fresh review、manifest/secret scan、push readback 與 clean-clone 驗證。
- 成功判準：v0.2.0 的 AC-AES-01..26 有真實本地證據（`evidence/tests`、`evidence/e2e`、`evidence/review`、`evidence/delivery`）且限制明列；不以 activation gate 過關推論任何效果優勢或正式資格。

## 13. v0.3.0 增量（AMBP 2026.12.20-r3）

- **Owner 最新原意**：CKRS v0.5.0 為唯一整合基線；v0.6.1／v0.6.2 保留為失敗反例（`OWNER-AUTHORIZATION-2026-12-20-v03.md`）。
- **P-1**：PA-ASES `main@8a9493e` 與 CKRS `main@2ec7090`（v0.5.0）凍結為私人 `AES-PA-ASES`／`AES-CKRS` 別名快照；不改 plugin identity、不公開散布。
- **不做**：不新增第四 Runtime／Scheduler；不把 `1+1>2`、品質／成本優勢、Native Plan E2E、正式 release 或 J5 升級為已證；工程 LOOP ≤5 與產品 L3 ≤3 分層。
- **新條目**：REQ-AES-017..024、AC-AES-27..35；四 PACK 由 `AMBP/sources.json` r3 經 PA-ASES compile 重建。
