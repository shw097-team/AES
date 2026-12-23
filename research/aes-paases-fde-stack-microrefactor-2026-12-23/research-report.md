# AES-PA-ASES FDE Stack 微重構升級 — R0 研究報告

- 研究日期：2026-12-23（Asia/Taipei）
- 主研究計劃：《AES-PA-ASES FDE Stack_微重構升級_研究計劃》（`AES-R0-FDE-RESEARCH-2026.12.23-plan.1`，2347 行，SHA256 `e2a6df11d89a9851ad278db564cce90363eb41b6097a937eaeae842dca77489a`）
- 承接基線：AES v1.0.0 全棧 R0、AES-CKRS R0、AES-PA-ASES Blueprint Compiler R0；AES 0.11.0／AMBP `2026.12.22-r12`；AES-PA-ASES main `cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7`
- 研究狀態：**`LIMITED`**（研究整合、FDE01–FDE12 動態 DAG、現況／缺口、PLAN/TASKS 與證據已交付；v1 研究准入／施工／Release 仍 `FAIL-CLOSED`／未授權）
- `claim_ceiling=PLAN_ONLY`；`construction_authorized=false`；`host_authenticity_verified=false`；本地收據 `TEST_ENV_ONLY`
- 唯一 canonical writer：Main；3 個原生唯讀子代理並行；未修改 AES、AES-PA-ASES、AES-CKRS、`source` 或任何歷史證據／tag

## Summary 摘要

**最終裁決：ADOPT「Native-first、薄 AES 控制面 + FDE 四職責」的微重構方向；HOLD v1.0.0 正式施工與 Release。**

主計畫要求以唯一 AES-R0 Mission，把 FDE 原有 **RCA Specialist → Execute → Assure → Deliver** 漸進升級為 Native-First、JIT、可收斂且具真實可驗收成果的薄工程執行核心，不新增 FDE Executor、第二 Planner 或第四 Runtime（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:3-15,70-75,146-165）。本輪依該主軸整合前三回合研究、FDE 藍圖、全域藍圖、討論、repo／宿主快取實測與 2026-11-01 後外部資料，結果如下：

1. **版本標籤與可驗證 artifact 不一致（P0）**：AES `core/profiles/aes-joint.json` 與 `core/AES.lock.json` 宣告 FDE Stack `0.4.0`，但本地可驗證的 `AES-PA-ASES/plugin-dist/pa-ases-fde-stack/plugin.json` 是 **`0.2.0`**（`plugin-dist/pa-ases-fde-stack/plugin.json:4`）；ZIP SHA256 為 `8df9acbd…7579dc4`，而 AES lock 的 `pa-ases-fde-stack.zip` pin 正是這一份 `0.2.0` bytes（`core/AES.lock.json:59`）。這是 label／artifact／ZIP hash 三者交叉不一致，不能以文件宣告替代實物。
2. **mounted `0.4.0` 僅為 metadata／skills 快取，不是 runtime 升級證明**：宿主 `created-by-me-remote/pa-ases-fde-stack/0.4.0` 有 11 檔，對比本地 `0.2.0` 的 10 檔，只多 `.codex-plugin/plugin.json` 且 `plugin.json` 有差異；5 個 skills 與 4 個 references 的 SHA256 全相同，整個 mounted package 無 `src`、`scripts`、`tests`，`displayName` 仍寫 `PA-ASES FDE Stack-0.2.0`。它只證明版本 metadata 曾以 0.4.0 掛載，不證明新運行核心、工具資格或 live consumer。
3. **沒有真宿主 Native 執行收據**：AES loop status 只到 `STRUCTURAL_PASS_ONLY`（dop/rcc/trc/jit/edl/fsoc 全 true），r12 FSAR／acceptance 為既有 subject 的 `TEST_ENV_ONLY`；本輪未取得 v1 的真 Native child/time overlap、隔離 worktree、Grant/lease/fence 或真入口 E2E raw。前輪結果不能被借作 v1 PASS。
4. **跨核心前置仍未閉合**：mounted CKRS `0.7.0`／tree `5419ce27…` 與 AES product pin `0.6.0`／tree `6ec12a4d…` 仍 `BINDING_MISMATCH`；QMD 模型缺失與 AIKD `PARTIAL_PREVIEW` 仍在。RRR、ABAR、FSAR 尚無 v1 同 subject 的 fresh 分層收據，`AES-PA-ASES` 工作樹亦有 pre-existing dirty `src/pa_ases/compiler.py`（+6 行，未提交），不得當作 canonical SBB 實作。
5. **Assure 與 Deliver 缺陷已被記錄但未修**：r12 FSAR advisory A1（合法摘要後可混入非摘要尾行）與 A2（合法 decorated pytest summary 被拒）是本輪須有 A1/A2 負例與正例的既知 parser 問題，不能用 pytest summary 宣稱完整任務完成；install probe 的 ZIP／LKG 檢查也不能代替被授權目標上的真入口安裝與回滾。
6. **外部研究只作 SUPPORT**：2026-11-01 至 2026-12-23 的論文／工程觀察支持 thin harness、bounded feedback、獨立 verifier、spec-derived negative tests 與真實 completion check；同時反證無限回饋循環、以局部 check 宣稱完成、以 popularity／security score 代替驗證。全部沒有 AES／Flash／FDE 的 matched 本地實測，不能升格 `VERIFIED`。

本輪交付是可審查的 **R0 LIMITED 研究整合**，不是 v1 施工、AMBP、ABAR、Grant、FSAR 或 Release。所有 12 個 FDE 研究包、18 個工程 Gate、54 條候選測試與風險表都保留未運行狀態；沒有把研究 receipt 當正式驗收。

## Timeline 時間線

- **2026-12-21**：AES-PA-ASES R2-P8 的 bounded execute／effect recovery／Assure／Deliver 自測與 `pa-ases 0.1.0` 已存在；PA repo main 現為 `cca5fbe2…`；plugin-dist 仍為 Blueprint Compiler `0.4.0`／FDE Stack `0.2.0`。本地 PA plugin 只有 skills／references／manifest，不帶 runtime source 或 tests。
- **2026-12-22**：AES main `6a11fa98…` 發布 0.11.0／AMBP r12，記錄 14 active outcomes 與 92 inherited 的 106 committed universe；同輪 r12 FSAR 為 `ACCEPT`、blocking 0、advisory 7、`host_authenticity_verified=false`。另在 AES-PA-ASES 工作樹已有未提交 `compiler.py` 的 +6 行 SBB 投影。
- **2026-12-23**：本回合以 FDE 主計畫 `plan.1` 為主軸，完成 78 檔授權來源 inventory、3 個原生唯讀子代理（主計畫／藍圖與前案／repo 與 runtime）、2 個 CKRS exact search ledger（`FDE-12` 27 hits；RCA 1488 hits）、版本矩陣、實測收據與 O0–O8 JIT 狀態機；`aes doctor --ckrs-root` 仍回報 CKRS `BINDING_MISMATCH`。本輪登記為 `LIMITED`，等待 Owner CR 與 fresh 證據。

## Authority 權威與資料位階

最新明確 Owner 授權／撤回 > 現行批准 AES `AGENTS.md`／AMBP／CR／OpenSpec > 本輪候選研究計畫與藍圖 > 歷史討論、教程 > 外部 SUPPORT。研究報告不能製造 Owner CR，也不能把 assistant 建議、子代理摘要或文件格式 PASS 當成正式准入。

- 主計畫自述「文件格式 PASS；研究完成／v1.0.0 施工准入／正式發行：FAIL-CLOSED」與 `claim_ceiling=PLAN_ONLY`，是正確的狀態分離（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:5-7,999-1030,2342-2347）。
- 研究包 `RG-FDE-01..12` 只表示研究工作退出；`FDE-G01..18` 是候選工程 Gate，尚未成為 GitHub Ruleset required check 名稱（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:450-518）。同號不可跨 namespace 互認。
- 三個獨立審查時點不得混同：**RRR**＝研究充分；**ABAR**＝施工前 fresh 藍圖／計畫獨立審查；**FSAR**＝施工後精確成果審查。ABAR 不是 Grant，FSAR 不能反推施工前准入；RRR 也不能替代任何一個（《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md》:13-19；file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:94-138）。
- 歷史 r12 已被既有本地 scoped 流程接受，不因 v1 尚未證而追溯否定；但 r12 的 subject、timeline、receipts 不可借用來關閉 v1。每次新正式變更都必須重新建立相容 bundle digest、ABAR/FSAR 與（若 scope 變更）Grant。

## Intent 原始意圖、設計原意、痛點與根因

### original_intent｜Owner 原始意圖

Owner 要是「單一、非工程背景」的使用者，直接以自然語言給 Goal，由 Native Codex 作實際 execution engine，以 AES 的 thin control plane 維護授權、範圍、證據與停止規則，自主完成從研究、規劃、開發、驗收、交付到回滾的閉環，而不是每輪手動填工具矩陣或由模型自行宣稱完成。討論檔把「指揮、規劃、實作、審查分離」與「依現況 JIT 派工」列為訴求，且要求三輪 bounded loop、同根因最多二策略（《AES v1.0.0 全棧全域面微重構升級_討論.md》:140-180,845-910；《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:70-76）。

### design_intent｜FDE 設計原意

1. **四職責分離但同一薄控制面**：RCA Specialist 從可重現 raw 產 competing causes；Execute 在 Native Codex 與 AES Grant 下執行；Assure 用 frozen Oracle、exact-set raw 收斂；Deliver 做 candidate package、被授權安裝、真入口驗證與 LKG 回滾。FDE 不是第二 runtime、planner、scheduler 或資料庫。
2. **RCA R0–R3 條件深度**：已知局部錯誤走 R0/R1；未知根因才升級到 CKRS C08/R2-R3，做隔離、可逆、單變因實驗；同一 repro 才可區分假說，否則保持 `UNVERIFIED`，不得猜根因（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:78-104）。
3. **AES 唯一效果權威**：PA 只可持從屬 checkpoint／receipt；外部 effect、Grant、lease、fence、Mission terminal 仍由 AES `orchestrator`／`effects_v2` 唯一裁決；UNKNOWN 必須先 readback reconcile，APPLIED 不再執行，NOT_APPLIED 至多一次重試（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:84-97,293-309,468-496）。
4. **設計期 SBB 與施工期 TRC 分離**：Compiler SBB 選擇方案／工具並留下同一 `decision_id/digest`；FDE TRC 只在 Execute 邊界做實際 tool qualification、install、版本、consumer 檢核，選中工具不等於安裝或可執行（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:71,327-343；《AES-PA-ASES FDE Stack_微重構升級藍圖》:172-190）。
5. **JIT Context／Skill 不刪必要約束**：Context 投影可縮小當前 scope，但不得遺失 Goal、acceptance、permissions、rollback、Oracle 分母、Grant/fence、remaining budget；技能按 progressive disclosure，不把 242 教材逐字全量灌入（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:85-90,835-857；《AES-PA-ASES FDE Stack_微重構升級藍圖》:238-245）。
6. **CEE 僅描述性、缺測為 null**：E0–E3 的效益量測需同一 task/model/budget/held-out 配對；沒有真 telemetry 時 `null/NOT_MEASURED`，不得以文獻或其他模型 benchmark 當本地相對優勢（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:412-427,850-857）。

### pain_points｜需求痛點

- 工具選擇與供應鏈人工負擔過高；一律全裝會造成 Harness Tax、context 膨脹、授權漂移與攻擊面。
- 只看 `pytest` 摘要、fixture echo、ZIP 存在或文件宣告，會把局部綠色誤當成真產品完成；缺少 exact raw／entrypoint／consumer／reviewer 就無法驗收。
- 重試與 crash recovery 可能重播副作用；沒有 stable effect ID、readback reconcile、lease/fence 與 bounded rounds，模型可能在 UNKNOWN 上盲重送。
- SBB 與 TRC、RRR 與 ABAR/FSAR、本地 r12 subject 與 v1 subject 混同，會導致工具在未核准時安裝、舊 review 重用或已撤回證據仍被引用。
- Owner 原意、討論、計畫、藍圖與教程體量龐大；若無 OIRP 逐條 disposition 與 source locator，壓縮摘要會遺失撤回、衝突與約束。
- 未建立 106＝14 active＋92 inherited 的固定分母，也沒有新舊 v1 REQ mapping；若縮水分母或用 skipped 綠燈即可能造假完成。

### root_cause｜RCA 假說分類

FDE-R01–FDE-R18 中，只有 R01（generic `engineering_fault` trigger 過粗）、R08（A1 尾隨行可通過）、R09（A2 合法 decorated summary 被拒）有直接 source／review 觀察；其餘為 HYPOTHESIS 或 DESIGN_RISK，未經隔離重現，不得稱為已發生的 v1 defect（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:80-104）。本輪 18 項處置摘要如下：

| 根因／風險 | 分類 | 現象與避免方式 |
|---|---|---|
| FDE-R01 | OBSERVED | 通用 `engineering_fault` 觸發三能力；需 typed feature／strict routing 與負例，未知根因才去 CKRS C08 |
| FDE-R02 | HYPOTHESIS | 交付後重複研究；只共用同 root/version/input 的有效經驗，不自動升格 Skill |
| FDE-R03 | DESIGN_RISK | PA checkpoint 與 AES grant 熱點；AES 唯一 effect／lease／fence，禁雙 store 權威 |
| FDE-R04 | DESIGN_RISK | 未批准規格就自安裝；SBB 只選型，TRC 憑 Grant 才安裝 |
| FDE-R05 | DESIGN_RISK／證據缺口 | Python parallel 冒充 Native child；無真 host session/time overlap 即 `LIMITED` |
| FDE-R06 | HYPOTHESIS | JIT context 剪掉安全或 Oracle；約束集合 equality 負例 |
| FDE-R07 | DESIGN_RISK | fixture/echo 成功但產品不可用；需 RED→GREEN＋真入口＋consumer readback |
| FDE-R08 | OBSERVED | FSAR A1 非法尾行被接受；先在候選 parser 建 trailing junk DENY 與重跑 raw |
| FDE-R09 | OBSERVED | FSAR A2 合法 decorated summary 被錯拒；必須保留正例，不能以更窄 regex 造成新漏 |
| FDE-R10 | DESIGN_RISK | `pytest exit 0`、skip/xfail、不同 subject 假綠；exact subject/oracle/case/raw 缺一不可 |
| FDE-R11 | DESIGN_RISK | Maker 自審或 reviewer 自修自驗；獨立唯讀 snapshot、detached anchor、fresh reviewer |
| FDE-R12 | HYPOTHESIS | M0 小任務全 gate 造成 Harness Tax；Native Direct／JIT 條件路由，但不能繞 hard gate |
| FDE-R13 | DESIGN_RISK | applied/readback crash window；UNKNOWN 只 reconcile、NOT_APPLIED 一次重試、APPLIED idempotent |
| FDE-R14 | DESIGN_RISK | ZIP／manifest 合格但真入口壞；安裝後真正 invoke 與 readback，失敗回 LKG |
| FDE-R15 | HYPOTHESIS | 工具版本／供應鏈漂移；pin→qualify→use→readback，license/rollback 未知即 HOLD |
| FDE-R16 | DESIGN_RISK | 改一 byte 後重用 r12 receipt；subject digest 不同必須全部 stale |
| FDE-R17 | DESIGN_RISK | 無 host telemetry 宣稱 3× 節省；CEE 缺測 `null`，不可上升為 Release Gate |
| FDE-R18 | OBSERVED 文件衝突 | `AGENTS.md` 不可變 tag 與舊 force-update 記述衝突；保守採 no-force／new-version |

## Requirements 需求與要求

| 要求 | 契約／必要行為 | 負例與 fail-close |
|---|---|---|
| 唯一權威 | 一個 Owner、一個 Main canonical writer、一個 ACTIVE Native Plan、唯一 AES terminal；FDE 四職責不得自建 grant/store | 第二 ACTIVE plan、第二 runtime、Maker 自審、Reviewer 寫 Mission terminal → DENY |
| Source & provenance | `fde-source-map.tsv`、`baseline-pin.json`、source locator ledger；取得 exact FDE 0.4.0 series 或明確以已驗 bytes 為基線 | 只有 metadata cache、0.4.0 label 但 0.2.0 bytes、路徑／行號／SHA 不合 → INSUFFICIENT |
| RCA routing | 已知局部錯誤有 bounded local root；未知／複雜 root 走 CKRS C08 isolated repro；SPEC 根因退 Compiler，不得改 Oracle | 只有猜測即 `VERIFIED`、不同 Oracle 比較、FDE 自行改 acceptance → HOLD |
| Grant/lease/fence | 每個需外效 task/effect 都有 fresh AES ALLOW，scope、digest、expires 一致；PA 只持從屬 receipt | 缺 grant、過期 lease、其他 lane fence、receipt 偽造 → EFFECT_DENY |
| effect recovery | stable effect id；UNKNOWN→readback；APPLIED idempotent；NOT_APPLIED 只一次；resume 不重置 rounds | timeout 當 NOT_APPLIED、盲重送、alias 新 session 重置、兩 writer → BLOCK_RECONCILE |
| SBB→TRC | 同一 decision ID/digest 於 PACK03/PACK04 與 FDE TRC；選中不等安裝；license/pin/probe/consumer 才 qualify | 策選後自動安裝、`//latest`、未 qualify、selected but unused → TOOL_HOLD |
| JIT Task/Context | mandatory goal/AC/permission/rollback/oracle 參考零遺漏；≤3 active Native child、disjoint worktree | 漏一條安全約束、242 行全文灌入、Python thread 假 child、同檔雙 writer → CONTEXT_HOLD／SERIAL |
| Execute business proof | RED→GREEN 與真實產品入口同時成立，並有真實 consumer readback；fixture／echo 不足以驗收 | 只綠 unit、只 ZIP hash、只 task status APPLIED 無 observable outcome → NO_OUTCOME |
| Assure exact-set | frozen Oracle、同 subject digest、exact cases、raw stdout/stderr/exit、A1/A2 正反例；skip/xfail 依 approved Oracle | missing case、summary spoof、trailing junk、Decorated valid 被拒、r12 receipt 重用 → ASSURE_DENY |
| ABAR / FSAR | 施工前 fresh ABAR 12 軸、施工後 fresh FSAR；subject/scope 變更即使撤銷；Reviewer 獨立唯讀 | 舊 ABAR 重用、自簽、只查 package 不查安裝、ABAR 當 Grant → BLOCK_CONSTRUCTION／REVIEW_DENY |
| Deliver/LKG | candidate package 先 build/scan；被授權目標真 install、version/entry invoke/readback；失敗回 LKG；新 tag no-force | ZIP 存在未安裝、入口失敗、修復洗掉 LKG、遠端 CI SHA 不同、force update 舊 tag → INSTALL_HOLD／BLOCK_RELEASE |
| CEE and convergence | 最多 3 rounds、同根因 2 strategies；預註冊三臂比較；缺 telemetry 填 null；描述性不作優勢 hard gate | 第 3 次同策略、無效迴圈、COST 填 0、以 benchmark 當本地量測、J5 被升硬門 → HOLD |

## Goals 目標與成果

**Goal**：在同一個 AES-R0 研究 mission 中，完成 FDE Stack 的 FDE01–FDE12 研究 DAG、現況／痛點／反證／限制與 PLAN/TASKS 交付，並保持實作／Release fail-closed。所有研究工單 artifact 及研究退出 `RG-FDE-xx` 依主計畫 §5，不以研究完成冒充產品完成（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:219-250）。

| WP | 全域對應／依賴 | 必要研究產物 | 本輪實測研究狀態 |
|---|---|---|---|
| FDE01 Baseline & provenance | R0-02；無 | `fde-source-map.tsv`、`baseline-pin.json`、`source-locator-ledger.jsonl` | **PARTIAL_LOCAL**：AES/PA/plugin 版本與 hash 可驗；exact FDE 0.4.0 source 缺失，版本／bytes 不一致 |
| FDE02 Native overlap & harness tax | R0-04；FDE01,Core02 | `native-overlap.tsv`、`duplicate-authority-negative.jsonl` | **PARTIAL**：orchestrator/delegation/routing 靜態對照可核；無真 host session/time overlap raw |
| FDE03 RCA duties & R0-R3 routing | R0-08；FDE01,K08,BC11 | `rca-routing-contract.json`、`case-studies/`、`rca-counterevidence.tsv` | **PARTIAL**：`rca.py` 與 typed routing 接縫已讀；未知根因隔離實驗未跑 |
| FDE04 Grant/lease/effect/UNKNOWN | R0-03；FDE01,Core03 | `effect-state-machine.json`、`crash-matrix.tsv`、`raw-negative/` | **PARTIAL**：`effects_v2.py`、`orchestrator.py` 契約可核；live crash window matrix 未跑 |
| FDE05 JIT Task/Context/Native lane | R0-13；FDE02,FDE04,BC08 | `task-context-contract.json`、`native-host-receipts/` | **PARTIAL**：策略／routing／delegation 已見；無 exact 十欄正反例及 native receipt |
| FDE06 SBB→TRC authorized tool | R0-10；FDE01,BC05 | `trc-qualification-matrix.tsv`、`tools-register.json` | **PARTIAL**：SBB／TRC 接縫存在；同 decision digest 兩 consumer 未證 |
| FDE07 Native execute business behavior | R0-11；FDE03..06 | `execute-case-ledger.jsonl`、`behavior-readback/` | **PARTIAL**：程式介面與舊測試存在；v1 真實業務入口執行未跑 |
| FDE08 Assure exact-set & parser A1/A2 | R0-12；FDE04,FDE07,BC06 | `assurance-tracking.tsv`、`parser-fix-proposal.diff`、`raw-attacks/` | **PARTIAL_OPEN_P0**：A1/A2 已見於 r12 FSAR；候選 parser 修正與正反 raw 未跑 |
| FDE09 Fresh review/ABAR/FSAR | R0-05；FDE08,Core07,BC11 | `review-handoff.json`、`review-attacks.jsonl` | **BLOCKED**：CKRS mismatch、缺 fresh RRR/ABAR 同 digest；r12 FSAR 不借用 |
| FDE10 Deliver install/LKG/rollback | R0-15；FDE07..09 | `delivery-trace.jsonl`、`install-readback.json`、`rollback-receipt.json` | **PARTIAL**：本地 zip/LKG probe 存在但不是 v1 真後端；無授權目標 install/rollback raw |
| FDE11 Verified prefab/Bounded repair/CEE | R0-14,R0-17；FDE03,FDE07,FDE10,K10 | `prefab-validity.jsonl`、`cee-descriptive-ledger.json` | **OPEN**：無 matched telemetry、無 cross-domain held-out prefab；CEE `DESCRIPTIVE_ONLY` |
| FDE12 Whole-stack research handoff | R0-18；FDE01..11,Core12,K12,BC12 | `canonical-fde-research.md`、`risk-register.tsv`、`handoff-manifest.json` | **NOT_RUN_FOR_V1**：本報告及 PLAN/TASKS 僅作 R0 子域輸入，不合資格宣告 v1 handoff PASS |

所有 `RG-FDE-01..12` 正式研究退出仍 `NOT_RUN`；上表是 Main 對可用靜態／收據所作的誠實研究盤點，不是正式 gate 簽核。工程 Gate `FDE-G01..18` 依主計畫 §6.1：G01 Owner CR/baseline；G02 FDE0.4 exact source；G03 Native overlap；G04 RCA root routing；G05 ABAR current；G06 task context；G07 grant/lease/fence；G08 effect reconcile；G09 Native parallel；G10 SBB/TRC；G11 Execute business；G12 Assure exact；G13 FSAR A1/A2；G14 reviewer independent；G15 Deliver install；G16 rollback LKG；G17 FSOC/CEE；G18 CI/release。18/18 皆 `NOT_RUN`，不得新增或更名為既有 GitHub required check（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:450-518）。

候選測試亦全部未落地：`FDE-T01–T10` 為 RCA 正反例；`FDE-T11–T30` 為 Execute／Grant／Effect／Context；`FDE-T31–T42` 為 Assure／A1-A2／Reviewer／FSOC；`FDE-T43–T54` 為 Deliver／CEE／歷史保全。54 條是候選測試契約，不是 54 個現存 pytest nodeid，Must 以 exact node + raw + subject digest 取得（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:516-688）。

## Findings 現況與研究發現

### A. 本輪實測基線

| 對象 | 本輪實測 | 判定 |
|---|---|---|
| AES main | `6a11fa9870a674c336712f65616215bf11c6e196`；AES `0.11.0`／AMBP `2026.12.22-r12`；manifest verify `903` files、0 missing；loop `STRUCTURAL_PASS_ONLY` | 可驗現行基線；測試與 loop 是 local structural，不是 v1 acceptance |
| AES-PA-ASES | HEAD `cca5fbe2…`；`git status` 顯示已存在的 ` M src/pa_ases/compiler.py`；PA CLI `pa-ases 0.1.0`；Blueprint plugin-dist `0.4.0`、FDE plugin-dist `0.2.0` | 本地 artifact 可驗；dirty file 未動且非 canonical |
| FDE plugin ZIP | `AES-PA-ASES/plugin-dist/pa-ases-fde-stack.zip` SHA256 `8df9acbd03c121294c5c2f0a6ee33880c3b9ba5302d19a3fbdfb5395c7579dc4` | 與 AES lock line 59 pin 相同，但 plugin.json 版本為 `0.2.0` |
| AES profile/lock | `aes-joint.json:13` FDE `0.4.0`；`AES.lock.json:55` FDE `0.4.0`、`:59` ZIP pin `8df9acbd…`；AGENTS:14 宣告 FDE `0.4.0` | **P0 版本標籤／bytes 不一致**；不是 v1 runtime 證據 |
| mounted FDE cache | 11 檔，僅 metadata／skills／references；對比 local 10 檔只差 `plugin.json`、`.codex-plugin/plugin.json`；skills/references SHA256 全同；無 src/scripts/tests、無 tests | **METADATA_ONLY**；不能當已安裝 qualified 0.4.0 |
| CKRS | mounted `0.7.0` tree `5419ce27…`；AES product pin `0.6.0` tree `6ec12a4d…`；doctor `BINDING_MISMATCH`；前輪 QMD missing、AIKD `PARTIAL_PREVIEW` | 跨核心鏈仍 BLOCKED；不能把 CKRS 0.7 當已接受 consumer |
| Dirty compiler | `paases-preexisting-dirty-diff.txt` +6 行把 `SBB_DECISION:` 名字／rule 加入 PACK04；HEAD 版本 file SHA `4302…` vs worktree `a17f…`；未提交且無 decision digest/TRC consumer/tests | 保留、不清理、不 commit；不能當 SBB 實作或 baseline |
| PA runtime modules | `execution.py`、`recovery.py`、`gate.py`、`assure.py`、`deliver.py`、`rca.py`、`tasks.py`、`chain.py`、`bench.py`、`quant.py` 等存在；AES `orchestrator.py`、`effects_v2.py`、`paases_evidence.py`、`full_scope.py`、`tool_realization.py`、`host_adapter.py`、`delegation.py`、`capability_routing.py` 有相關接縫 | 有實作與舊自測候選，不是 0.4.0 完整 source／v1 驗收 |
| Host/Telemetry | `host_authenticity_verified=false`；無真 Native child worktree/time overlap raw；無 matched Native/r12/candidate tokens/wall/rework | `PORTABLE_LIMITED`；CEE 缺測 `null`，不能主張效益 |

### B. 版本／artifact 三層拆解

1. **本地可驗 artifact 層**：`AES-PA-ASES/plugin-dist/pa-ases-fde-stack/plugin.json` 是 `0.2.0`；同目錄 ZIP 是上述 `8df9…` bytes；任何「0.4.0」label 都不能覆蓋這層實物。
2. **宿主掛載層**：`created-by-me-remote/.../0.4.0` 是 metadata cache，樹中只有 `plugin.json`、`.codex-plugin/plugin.json`、5 skills 與 4 references；它沒有 `src/pa_ases` 或可執行 script。檔案內容相同部分只證明複用了 0.2.0 的 skills/reference，不是 0.4.0 runtime。
3. **AES 宣告／pin 層**：profile／lock／AGENTS 把 FDE 稱 `0.4.0`，但 lock 的 ZIP hash 是 `0.2.0` ZIP。此三層不一致是本輪最高優先 P0；應以「expected product version、artifact version、ZIP SHA、runtime tree、mounted cache version、AES consumer binding」六欄獨立記錄，任一不一致即 fail-closed。

### C. 現有 repo／runtime 與候選設計

- AES `src/aes/orchestrator.py` 及 `effects_v2.py` 提供唯一 terminal / grant / effect state 的現行設計證據；`full_scope.py`、`paases_evidence.py` 將 full-scope raw／receipt 綁到 acceptance；`tool_realization.py`、`capability_routing.py` 是 SBB／TRC 與能力路由接縫。本輪只讀得契約與結構，未取得 v1 同 subject 的 live 成功 raw。
- PA `src/pa_ases` 有實際程式與舊自測，含 recovery、gate、assure、deliver、RCA 等；但本輪沒有把任何舊 PA 測試數字（675／750 等歷史值）當作 v1 驗收。所有未來 PASS 必須從 exact command／raw stdout/stderr／exit 0／subject digest 重新取得。
- 主計畫要求 `FDE-01..12` 研究成果不以代碼修改冒充；`change_plan.tsv` 只列 candidate 位置與 owner，所有 code change 在正式 Owner CR／AMBP／ABAR 後才由 Main 執行（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:690-709,1356-1380）。

### D. 跨回合整合與依賴

- 前回合 fullstack R0 確認 AES 0.11.0／r12、local TEST_ENV_ONLY、r12 14 active＋92 inherited、7 advisory 與 106 committed universe；它不代表 FDE v1。CKRS R0 仍在 mounted 0.7.0 vs pin 0.6.0 `BINDING_MISMATCH`、QMD missing、AIKD partial、K02/K04/K05/K11 OPEN。BC R0 已交付 Blueprint Compiler 之版本、dirty 與 ABAR/SBB gap，不能作為已被 FDE 消費的 runtime。
- FDE 依賴 `Core02/03/07/12`、`K08/K10`、`BC05/06/08/11/12` 等；這些是輸入或接口等待，不是「上游 partial 所以下游 PASS」。本輪把跨核心依賴保持為 `BLOCKED`，並把 `FDE-RCR01–09` 列入 full risk register。
- 本輪主計畫最後一節明列：格式與最小 Python 驗算不等於 Code/Plugin 真執行、AMBP 編譯或產品驗收；本輪接收此界線（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:2340-2347）。

## Comparison 比較

| 方案 | 優點 | 反證／代價 | 本輪裁決 |
|---|---|---|---|
| 直接在 PA 加 FDE Executor／第二 scheduler／DB | 看似可快速把 loop 搬入 PA | 與 AES 唯一 Grant/terminal 重疊；crash window、scope 與 review 衝突；違反 thin control 與 single writer | **REJECT** |
| 一次全開所有 skills／條件工具／agent | 啟動簡單 | Harness Tax、context 膨脹、未用工具安裝、供應鏈與權限漂移；無 telemetry 證明值 | **REJECT** |
| Native-first＋四職責＋JIT、由 AES 保留唯一權威 | 沿用 Native Plan/Goal/Subagent/worktree；只在真需要時 qualification；保留 bounded recovery | 需要 exact host raw、ABAR pre-grant、A1/A2 修正與 supplier evidence；目前未證 | **ADOPT as candidate；施工 HOLD** |
| 以舊 r12／CKRS／BC partial 結果直接交 v1 | 可快速綠燈 | subject/digest/version 不同；舊 ABAR/FSAR 會 stale；無法證明 0.4.0 runtime | **REJECT** |
| 以任一外部 benchmark 或 security score 論證成功 | 容易蒐集引用 | 只 SUPPORT，無 local matched task/model/budget、false positive 與 held-out | **REJECT 作驗收證據** |

### 版本／來源對照

| 觀察位置 | Blueprint Compiler | FDE Stack | 意義 |
|---|---|---|---|
| `AES-PA-ASES/plugin-dist/*/plugin.json` | `0.4.0` | `0.2.0` | 本地可驗實物 |
| `AES-PA-ASES/plugin-dist/*.zip` | `65202dec…` | `8df9acbd…` | 與 AES lock plugin zip pin 相同 |
| `AES/core/profiles/aes-joint.json`、`AES.lock.json` | `0.5.0` | `0.4.0` | AES 宣告 label；與 local plugin-dist 不一致 |
| mounted `created-by-me-remote` | `0.5.0` metadata | `0.4.0` metadata | skills/ref 同舊 bytes；無 runtime source/tests |
| PA product CLI | `pa-ases 0.1.0` | 同左（PA core repo） | CLI 版本不是 plugin semver |

### 比較結論

最佳可驗方向是 **保留現行 AES/PA 的薄介面，並把 FDE 的 RCA、TRC、Grant/effect、Assure、Deliver 逐一補上同 digest 證據**；不是新寫一套 runtime。任何「快一點」的 fallback 都要先通過 A1/A2、UNKNOWN effect、Grant fence、ABAR 與真安裝負例；效率是後面的事，不能用未來效益去合理化現在的未證准入。

## Counterevidence 反證與限制性證據

### 2026-11-01 後外部研究（搜尋表面／附件 cited，只 SUPPORT）

- **When Does Feedback Help?**（2026-12，https://arxiv.org/abs/2612.02313）：feedback 對較易任務有幫助，但在較難 SWE/Cyber 任務上常只改動 attempt、未必超過最佳獨立樣本；支持 bounded feedback／同 Oracle／early stop，反證無限多輪必勝。
- **From Verification Failures to Reusable Guidance**（v4 2026-12-01，https://arxiv.org/abs/2609.39022v4）：可重用 guidance 的候選方向，但設定偏 proof-assistant；不得直接升格成 FDE 通用 Skill 或自動安裝。
- **When Passing Checks Do Not Establish Completion**（v2 2026-12，https://arxiv.org/abs/2611.22835v2）：部分 checks 或觀察不能未經 scope／authorization／completion 檢查就推導完成；直接支持 FDE 的 received/exact case／AES Grant 與 Deliver readback。
- **Rethinking Mutation Testing for the LLM Era**（2026-12，https://arxiv.org/abs/2612.16085）：spec-derived mutations 可作 Assure 的 negative／held-out oracle 候選；未本地重現，保留 SUPPORT。
- **HarnessTax**（2026-12-03，https://arxiv.org/abs/2612.05657）：支持 thin harness／JIT，不證明 FDE 或特定模型成本；本輪無 local matched tokens/wall。
- **SpecEngineeringBench**（2026-11，https://arxiv.org/abs/2611.32973）與 **LLM Wiki vs Raw**（2026-12-21，https://arxiv.org/abs/2612.35420）：支持 exact Oracle、negative、raw 保留及不可全量灌入上下文；反證以整理後摘要或單一 benchmark 代替真實 source／telemetry。
- **Thoughtworks Technology Radar Vol.35**（2026-11，https://www.thoughtworks.com/technology-radar/2026/11/）、**OpenSpec Radar Trial**（2026-11-04，https://www.thoughtworks.com/en-de/radar/tools/openspec）、**AWS SpecLens**（2026-12-08，https://aws.amazon.com/blogs/migration-and-modernization/agentic-validation-for-specification-driven-development-with-a-production-case-study/）：支持 verification/guardrail 與 spec-derived checks 的工程趨勢；非 AES 實測，也不能替代 Owner scope／install 授權。

上述網頁與論文為 2026-11-01 後搜尋所見，狀態 **`SEARCH_SURFACED + ATTACHMENT_CITED`**，沒有直接 U1 GET bytes hash、沒有本地實驗，全部僅承載 `SUPPORT`；交付檔 `external-research.md` 保留原始搜尋脈絡與限制。

### 本地反證與反面條件

1. **mounted 0.4.0 ≠ 新版 runtime**：它只有 metadata、skills、refs，無 src/scripts/tests；不能反轉 plugin-dist 0.2.0 的實物。
2. **AES doctor 綠燈 ≠ FDE 合格**：doctor 的 CKRS 分支回 `BINDING_MISMATCH`，且 doctor 不檢查 PA live plugin semver；profile／r12 bundle 只證明原有 scope。
3. **舊 r12 FSAR ACCEPT 不能借給 v1**：舊 subject、`host_authenticity_verified=false`、7 advisory、14 active＋92 inherited；新 subject 必須另建 ABAR/FSAR。
4. **dirty compiler.py ≠ SBB 已實作**：+6 行只是名稱與 rule 文字投影，無 `decision_id/digest`、無雙 consumer、無 tests，且未提交於 HEAD。
5. **A1/A2 不能忽略**：A1 是「可能把非摘要尾行誤收」的 false accept；A2 是「把合法 decorated summary 誤拒」的 false reject；兩者都是 Assure 精確性反例，不能用更窄 regex 轉移缺陷。
6. **`pytest` 摘要不證業務完成**：測試是必要證據之一，需同 subject／Oracle／exact node／raw／入口與 consumer；fixture echo、skip、rerun、ZIP 存在、manifest OK 都不能獨立完成。
7. **外部 benchmark 不證效益**：HarnessTax、SpecEngineeringBench、LLM Wiki、feedback 論文與 Radar/SpecLens 均非本地同 task/model/budget/host/held-out；不能拿作者數字當 FDE CEE 數值，更不能作 superiority Release Gate。
8. **106 分母不能縮**：106＝14 active＋92 inherited 是既有 committed universe；v1 新 REQ 只能依法增量映射，不得用 14 或舊 22 cases 冒充全部，也不得把歷史全部當本輪新測。
9. **ABAR／FSAR／RRR 不能互相代簽**：Reviewer 只出報告，不寫 Mission terminal；Main 不能自審代替獨立 reviewer；Grant 不是 review。
10. **外部 SUPPORT 不為主權**：所有外部資料只作方法參考；不能覆蓋 Owner 最新授權、canonical source 或 Main 自己來源。

## Conflicts 衝突與裁決

| 衝突編號 | 事實／來源 | 本輪裁決 |
|---|---|---|
| FDE-C01 版本／ZIP 不一致 | profile/lock/AGENTS 說 FDE `0.4.0`；local plugin-dist `0.2.0`；lock ZIP SHA 卻等於 `0.2.0` ZIP | 先登 P0，六欄分帳；Owner 指定是「0.4.0 真 source build」或「改回 0.2.0 label」；不自行修改任何 repo |
| FDE-C02 tag 不可變 vs force-update 文字 | `AGENTS.md` §2(3) 禁改歷史 tag，§6(7) 舊記述有 force-update；主計畫登 `FDE-CR03` | 採較保守 no-force／new-version；需 Owner CR 澄清文件，不在本輪動 remote／舊 bytes |
| FDE-C03 SBB 消費位置 | Compiler PACK03/PACK04 與 FDE TRC 都可能被當 consumer；selected=true 不等 installed | 一份 design decision／ID／digest，兩個實際 consumer 同 digest；TRC 在 grant 後才安裝；保留 legacy consumer 相容負例 |
| FDE-C04 Gate namespace 漂移 | `RG-FDE-xx` 是研究退出、`FDE-Gxx` 是候選工程 gate；舊 Blueprint / BC / K-G / R0 G 也可能同號 | 以 namespace 分帳，不能同號互認；FDE-G 不新增/更名 GitHub Required Checks（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:450-518） |
| FDE-C05 RRR/ABAR/FSAR 混同 | 三種 review 的主體、時點、權限不同；舊 discussion 曾把它們籠統列為「review」 | 分層保留：研究准入、施工前 ABAR、施工後 FSAR；每一層 fresh、同 digest，ABAR 不發 Grant |
| FDE-C06 dirty compiler.py | HEAD 無此 +6 行、worktree 有；無 digest／consumer／tests | 保留研究證據、不得 reset 或 commit；只可依 Owner CR 或 feature review 處理 |
| FDE-C07 machine summary open P0 不完整 | 主計畫 machine JSON open_p0 只列 13 個；完整 FDE-CR 中 P0 為 22 個，RCR 再加 5 個 P0 | 以 full risk register 為準，共 27 P0／13 P1／1 nonblocking；machine summary 只作子集，不當「13 以外已關閉」 |
| FDE-C08 CKRS 版本錯位 | mounted 0.7.0 tree `5419…`；product pin 0.6.0 tree `6ec1…`；doctor `BINDING_MISMATCH` | 在 provider/consumer 同版前，K08/K10/BC04/09/11/12 相關交接皆 BLOCKED；不得把前 CKRS R0 partial 當 v1 PASS |
| FDE-C09 106 固定分母 vs v1 新增量 | r12 106 是 14 active＋92 inherited；FDE v1 有新 obligations 與 tests | 保留 106 committed 分母；新 v1 REQ 另列 mapping，不縮分母、不重複計數、不以 skipped 補綠 |
| FDE-C10 主計畫作者未跑 CLI vs 本輪已跑 | 原計畫尾部自述未跑真 CKRS CLI，本輪已跑 `version`、brief/JIT、搜索、audit、evidence-verify/challenge、manifest | 以本輪 receipt 補充；但 CLI 成功僅流程／結構驗證，未改變產品 FAIL-CLOSED 或 owner 授權 |

## Gaps 缺口、CR 與未決 P0

### A. 四個核心 evidence gaps（O4→O1b/O3b）

1. **FDE-source-version gap**：本地 `0.2.0` ZIP 與 plugin.json 實物、AES 側 `0.4.0` label、mounted metadata 0.4.0 三者不一致；缺 exact FDE 0.4.0 series source/tree/tests完成證據。處置：Owner CR、保留 0.2.0 bytes、必要時以授權新 commit/tests/ZIP 再驗。
2. **Cross-core/SBB consumer gap**：CKRS 0.7 vs pin 0.6 `BINDING_MISMATCH`；SBB 同 decision digest 在 PACK03/04 與 FDE TRC 的實際讀回不存在；ABAR pre-grant 與 RRR/ABAR/FSAR 證據分層不存在。處置：先解版本與 adapter，再以同 digest 正反例與 fresh reviewer 補證。
3. **Native/effect/install gap**：本輪沒有真 host subagent/worktree/time overlap raw、v1 crash/UNKNOWN reconcile 與授權目標 install/entrypoint/rollback raw；r12 install-probe 與舊 PA 自測不能取代。處置：以 bounded isolated case 取得 real host＋effect raw；未取前保持 `PORTABLE_LIMITED`。
4. **Assure/CEE/FSAR gap**：A1/A2 仍只是 r12 FSAR advisory，尚無新候選 parser 正反 raw；沒有 matched Native/r12/candidate telemetry 與 held-out prefab；CEE 仍 `DESCRIPTIVE_ONLY`。處置：先建 parser negative/positive tests，CEE 缺測 `null`，待 Owner 授權才施工與 fresh FSAR。

### B. 風險與 CR 總帳

- `FDE-CR01–32`：P0 22（01–20、27、28）、P1 10（21–26、29–32）；`FDE-RCR01–09`：P0 5（01–04、07）、P1 3（05、06、08）、NONBLOCKING_OPTIONAL 1（09）。合計 **27 P0、13 P1、1 nonblocking**。`plan-machine-summary.json` 的 `open_p0` 只列 13 個（CR01–08、RCR01–04、RCR07），是摘要子集，不可擴張為閉合。
- 先決 P0：FDE-CR01 Owner v1 授權、CR02 FDE 0.4 source、CR03 tag policy、CR04 typed RCA routing、CR05 CKRS C08 真實驗、CR06/07 A1/A2 parser、CR08 106 mapping、CR09 ABAR、CR10 effects 唯一權威、CR12 host raw、CR14 SBB→TRC、CR20 Oracle 不可改。
- 尚未驗清（一律 `NOT_RUN`/`UNVERIFIED`）：FDE 0.4 source & build；exact 0.4 tree 與 local 0.2 的 API/diff；真 host child/worktree；unknown RCA 兩 hypothesis 對照；Grant/lease/fence 負例；APPLIED/UNKNOWN crash matrix；SBB 兩 consumer readback；六 payload／舊 reader 與 ABAR 12 軸；A1/A2 修正前後 raw；真產品 install/entry/rollback；CEE telemetry；release CI/remote readback。
- 上游未完成不等於略過：Core/CKRS/BC 的必要輸入若未提供，FDE 對應包記 `BLOCKED_DEPENDENCY`，不得在另一 Mission 重做，也不得把父 R0 的 partial 當 child PASS（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:219-240,446-449）。

## Evidence 證據與可重現收據

### A. 本輪研究產物

| 路徑（run dir） | 內容與狀態 |
|---|---|
| `source-inventory.json` | 78 檔（11 attachments、10 tutorials、19 PA repo、5 FDE plugin、7 PA tests、14 AES repo、12 prior R0）；含 path/bytes/lines/SHA256 |
| `native-plan/native-plan.json`、`native-plan/lane-{1,2,3}.md` | 3 條唯讀原生子代理 lane（主計畫／藍圖及前案／repo 與 runtime）；prompt hash 存於 manifest |
| `searches/fde12/query-ledger.json`、`searches/rca/query-ledger.json` | CKRS `summary-only` exact search ledgers；分別 27／1488 hits；只是 lexical 表面，不是全網或語義驗證 |
| `aes-version.json`、`aes-doctor.json`、`aes-loop-status.json`、`aes-manifest-verify.json` | AES 0.11.0/r12；doctor CKRS BINDING_MISMATCH；loop STRUCTURAL_PASS_ONLY；manifest 903 files verified |
| `ckrs-version.json`、`paases-cli-version.txt`、`paases-head.txt`、`paases-repo-status.txt` | CKRS 0.7.0 tree `5419ce27…`；PA CLI 0.1.0；HEAD `cca5fbe…`；dirty `M src/pa_ases/compiler.py` |
| `paases-preexisting-dirty-diff.txt`、`paases-dirty-compiler-sha256.txt` | +6 行 SBB_DECISION 文字投影；worktree `a17f9553…` vs HEAD blob `4302b1d8…`；保留不動 |
| `fde-plugin-version-matrix.json` | local `0.2.0` vs mounted `0.4.0` 11 檔逐檔 SHA；skills/refs 相同；plugin JSON 不同；無 runtime/tests |
| `plan-machine-summary.json`、`plan-change-plan.tsv`、`plan-checkrun-contract.tsv` | 12 packages、18 engineering gates、54 test IDs、40 FJ、13 summary P0；change plan 標記所有來源為候選／CR_REQUIRED |
| `external-research.md` | 2026-11-01 至 2026-12-23 搜尋表面與限制；全為 SUPPORT |
| `report-audit.json` | strict coverage audit 結果（11 requested dimensions／source inventory 11 檔；heuristic 非語義證明） |
| `evidence/evidence-result.json`、`challenges/o6/challenge-result.json` | evidence-verify 2 claims、8 records→1 independent origin、2 INSUFFICIENT；challenge query `"status": "PASS"` 4 candidates、0 match、RESISTED |
| `ledger-summary` 對應 `query-summary.json`、`delivery-manifest.json` | 由 CKRS 工具後製；只證 manifest 相對路徑／hash 完整，不是研究真偽證明 |
| `source-manifest.json`、`evidence-ledger.md`、`reverse-audit.md`、`intent-quotes.md` | 來源清冊、證詞帳、反向審計、意圖原文摘錄；完整交付見同 run dir |

### B. Strict search／native lane

- CKRS exhaustive brief（SHA256 `571248e9…`）→ O0–O8 JIT DAG；目標為 FDE 12 包、RCA 有序證據與 2026-11-01 後外部資料。
- `FDE-12` query ledger 27 exact hits 與 `RCA` query ledger 1488 hits 只證明搜尋軌跡；`source-inventory` 的 78 檔有 SHA256，但 report-audit 來源級 strict 只覆蓋附件 upgrade 目錄 11 個來源文件（10 卷教程只機械盤點，未作逐句語義裁決）。
- 3 個原生唯讀子代理輸出只作為 lane candidate；Main 已對版本／hash／doctor／dirty／plan JSON 等重點親跑並形成 canonical report。子代理摘要不取代 raw。

### C. Evidence axes 與 challenge

- `evidence-case.json` 2 個 material claims（local label vs artifact、mounted metadata only），共 8 source records；全部來自同一個 local workspace origin，經去重為 1 independent origin，結果 2/2 `INSUFFICIENT`，`research_status=LIMITED`。因此本報告不宣稱 any FDE claim `VERIFIED`，只宣稱 observed local receipts／source locators。
- O6 challenge：對「FDE v1 尚未取得研究／施工／Release 准入」以 query `"status": "PASS"` 對 4 個 plan candidates 執行；0 matches，`challenge_outcome=RESISTED`，`tested_candidates=4`，不把反例空白當 `COMPLETE`。此為本地 source scan，不是全網、語義或 host attestation。
- 報告 audit 僅是 deterministic locator／dimension／coverage heuristic；strict 通過不等於內容真、不等於授權。所有 fail-closed 限制仍保留。

### D. Locator Index（可讀原始定位）

- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:5
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:143-153
- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:69
- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:94-138
- file:AES-CKRS_微重構升級藍圖.md:349-407
- file:AES-CKRS_微重構升級藍圖.md:545-569
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:92
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:226-232
- 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:3-15
- 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:70-104
- 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:146-165
- 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:219-250
- 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:450-518
- 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:520-688
- 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:868-1030
- 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:1325-1370
- 《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:2340-2347
- 《AES-PA-ASES FDE Stack_微重構升級藍圖》:224-250
- 《AES-PA-ASES FDE Stack_微重構升級藍圖》:103
- 《AES-PA-ASES FDE Stack_微重構升級藍圖》:111
- 《AES v1.0.0 全棧全域面微重構升級_討論.md》:140-180
- 《AES v1.0.0 全棧全域面微重構升級_討論.md》:845-910

### E. 來源覆蓋清單（11/11 附件升級來源）

以下 11 個來源均在本回合 inventory 中；`source-manifest.json` 有實際 bytes、行數與 SHA256：

1. `AES v1.0.0 全棧全域面微重構升級_討論.md`
2. `AES-CKRS_微重構升級藍圖.md`
3. `AES-PA-ASES Blueprint Compiler_微重構升級藍圖.md`
4. `AES-PA-ASES FDE Stack_微重構升級藍圖.md`
5. `AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md`
6. `指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖.md`
7. `研究計劃/AES-CKRS_微重構升級_研究計劃.md`
8. `研究計劃/AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃.md`
9. `研究計劃/AES-PA-ASES FDE Stack_微重構升級_研究計劃.md`
10. `研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md`
11. `研究計劃/指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃.md`

### F. 外部來源與邊界

`external-research.md` 記錄 2026-11-01 至 2026-12-23 的搜尋增量：feedback 研究、verification failures to guidance、partial-check completion、mutation testing、HarnessTax、SpecEngineeringBench、LLM Wiki vs Raw、Thoughtworks Radar Vol.35、OpenSpec Trial 與 AWS SpecLens。所有只記 `SEARCH_SURFACED + ATTACHMENT_CITED`，無 direct U1 bytes hash 或本地重現，故不列 `VERIFIED`，也不作 FDE 效能／安全保證。

## Reverse Audit 反向審計

1. **能否以 mounted `0.4.0` 宣稱 FDE Stack 新版已可用？** 否。cache 只有 metadata、5 skills、4 references；無 src/scripts/tests，且與 local 0.2.0 skills/refs bytes 相同；除非取得授權 0.4.0 source/tree/tests/ZIP，否則不反轉。
2. **能否以 AES profile/lock 的 `0.4.0` 覆蓋 local `0.2.0` bytes？** 否。lock ZIP SHA `8df9…` 正是 local 0.2.0 ZIP；這是版本／位元不一致的 P0，不是版本更新證明。
3. **能否以 dirty compiler.py 當 SBB 已完成？** 否。+6 行只投影名字／rule，無 decision digest、無第二 consumer、無 tests，且未提交；除非 owner CR 後正式 commit 並驗證，否則不可。
4. **能否以 AES doctor OK 當 FDE 合格？** 否。doctor 不檢查 PA live plugin semver；CKRS binding 仍 `BINDING_MISMATCH`；profile/bundle checks 綠燈只證明原 scope。
5. **能否把舊 r12 FSAR ACCEPT 借到 v1？** 否。r12 subject 舊、`TEST_ENV_ONLY`、`host_authenticity_verified=false`、14 active＋92 inherited、7 advisory；v1 需新 subject 的 ABAR/FSAR。
6. **能否把 ABAR、FSAR、RRR 都簡稱 review？** 否。三者分別為施工前、施工後、研究准入，主體與權限不同；彼此不可代簽。
7. **能否只看 PACK03/04 文件就算 SBB 雙消費？** 否。需同一 `decision_id/digest` 在 Compiler 與 FDE TRC 真 readback；selected 不等 installed，無 Grant 不得安裝。
8. **能否用更窄 parser 修正 A2 而忽略 A1 風險？** 否。需要 A1 trailing junk 必拒與 A2 decorated valid 必收的同時正反例，且保留既有精確 cases；不能用 parser 降低 Oracle 標準。
9. **能否因 `pytest` 全綠或 ZIP hash 正確就宣告 Deliver PASS？** 否。Node 需真入口 invoke、consumer readback、安裝目的地驗證與 rollback；fixture echo／manifest 合格都不是產品驗收。
10. **106 是否要全部重跑才叫 v1？** 否。106 是 inherited committed universe；v1 需新舊 mapping 與 exact new outcomes，但不得縮分母或寫「106 已逐項新測」。
11. **外部文獻與 benchmark 是否證明 FDE 效益？** 否。全部 SUPPORT，沒有 FDE 本地同 task/model/budget/host/held-out 配對；CEE 缺測一律 null。
12. **是否把 machine summary `open_p0` 13 個當全部 P0？** 否。完整風險表 27 P0、13 P1、1 nonblocking；13 只是摘要子集，須完整 crosswalk。
13. **是否已修改 repo 或清理 dirty？** 否。未改 AES、PA-ASES、CKRS 或 `source`；`compiler.py` dirty 原樣保留，所有新檔只寫在本 research run dir。
14. **子代理摘要是否可當獨立證人？** 否。3 lane 是唯讀候選；Main 以實跑 doctor/version/hash/diff/plan parse 與 canonical report 作單一 writer，子代理本身不構成雙獨立 origin。

## Limitations 限制與未證事項

- 本研究 `LIMITED`；沒有任一 FDE RG-FDE / FDE-G / FDE-T 正式通過，沒有 v1 AMBP、ABAR、Grant、FSAR、install、rollback、CI 或 Release readback。
- 未取得 exact FDE 0.4.0 series source/tree/commit/tests/授權 build；未解析 local 0.2.0 與被宣稱 0.4.0 的完整 API/diff；未清理 pre-existing dirty `compiler.py`。
- 未取得真 Native host 的 session/time overlap/worktree/lease/fence receipt；未驗 Framework 的 242 教材逐句語義，也未以全部 10 卷教程作 semantic PASS；教程只做機械 inventory。
- 未取得 v1 被授權目標的 install/entry/rollback raw；r12 `install-probe` 只是舊 local ZIP/LKG 檢查；未驗 FSOC/Oracle/OS ACL、Windows 長路徑或 UI E2E（只有領域必要時 JIT）。
- 未取得 matched Native／r12／candidate 三臂 CEE telemetry 或 held-out prefab；不行為 `/tmp` 以外真實效果或成本節省宣稱。
- 未直接 GET 外部論文全文，無 U1 bytes hash、無外部獨立評測、無 J5 host signature；不將任何 SUPPORT 升格 `VERIFIED`、不把缺失 J5 新增為 v1 hard gate。
- 未建立 v1 新 ABAR／FSAR；未取得 Owner v1 授權或 CR；不自行發 Grant、Release 或修改 ruleset／required check。

## Recommendation 建議與後續執行順序

1. **先鎖版本六欄（P0）**：Owner／Main 建 `version-resolution` 清冊：expected product version、PA repo artifact、plugin ZIP SHA、runtime tree SHA、mounted cache、AES profile/lock consumer binding。目前必須如實記 local `0.2.0`、mounted `0.4.0` metadata、AES label `0.4.0`；不迎合 label 改 bytes，也不將 cache 當 source。
2. **保留 dirty 並走權威流程**：不 reset／checkout；保留以上 dirty 證據，先以 Owner CR 決定 rollback 或另開 feature branch，加入 PACK03/04/TRC 同 digest 與負例測試，再由 Main review 合併。
3. **先解跨核心版本與 consumer**：CKRS 0.7.0 / pin 0.6.0 的 `BINDING_MISMATCH` 需 owner 批准的 migration／adapter；在解前 BC04/09/11/12 與 FDE09/11 保持 BLOCKED。
4. **建立最小正反例套件再談實作**：FDE-T01–10 RCA（含 typed routing、unknown→C08）、T11–30 Execute（Grant/fence、UNKNOWN、crash）、T31–42 Assure（A1/A2、Oracle/strict set、reviewer）、T43–54 Deliver（真入口、rollback、CEE null）先做 raw negative；特別先鎖 A1/A2 正例與反例，不以摘要代替 raw。
5. **分離三階段 review**：先完成 Core/CKRS/BC/FDE upstream RRR，再由 fresh reviewer 做 ABAR，取得具 scope/digest 的施工 Grant；執行後做 fresh FSAR，任何新變更 invalidates old reviews；不把 ABAR 或 FSAR 當 Grant/Release。
6. **只以真產品證據宣告完成**：取得批准後，以 isolated authorized target 做 install → real entrypoint → consumer readback → rollback LKG；freeze subject/oracle/host，不重用 r12 receipt；CEE 僅 descriptive，無 telemetry 填 `null`。
7. **維持既有治理邊界**：不新增第四 runtime、不更名或擴張 GitHub required checks、不 force-update 舊 tag、不修改歷史 evidence；全部 external SUPPORT 只作設計參考，需 Owner 明確 CR 才能成為下一步施工。

> 本報告結論：**ADOPT WITH STRICT SEQUENCING；HOLD v1 CONSTRUCTION / RELEASE；RESEARCH STATUS＝LIMITED**。正式准入、Owner CR、Grant、ABAR/FSAR 與 Release 由正確權威另辦，不在本輪交付範圍。
