# AES × PA-ASES × CKRS 全域整合升級：研究鑑定、交叉比對與可執行方案（2026-12-19）

**Status：** 研究／鑑定／規劃完成；`LIMITED`（外部研究受 web 配額限制、遠端 GitHub DNS 不可用；未改 PA-ASES/CKRS repo、未重跑產品測試、未發佈）。
**主角度：** 《AES_PA-ASES × CKRS 全域整合升級藍圖》（`AES 2026.12.19-r1`，200,075 bytes、1,977 行，SHA-256 `e8e8a9a1…`；自宣 Candidate/CR-ready、formal FAIL-CLOSED、design ADOPT — `AES-藍圖 L6-13,486-493`）。
**方法：** CKRS `0.6.1` Native Orchestration Gate（`host-activation-probe` → `research-bootstrap` → Native Goal/ExecPlan/4 條唯讀原生子代理 → `host-receipt-verify --local-test-env-only` → `search-batch` → JIT O0–O8 → `research-closeout`）；Main 是唯一 canonical writer，4 條子代理只回候選發現（`file:run/jit-state.json:1`、`file:run/host-receipt-activation.json:1`）。
**一句話裁決：** **藍圖的架構選型（3 個既有 plugin + 1 個薄 joint profile、無第 4 plugin/runtime、Native-first、三輪閉環、G0→G1→G2）成立；但藍圖有 P0 級內部矛盾與過度宣稱，必須先修正才能施工**：CKRS 0.6.1 實際**不要求**原生 Plan 工具（可用 portable ExecPlan fallback），且其 `host-receipt-verify`/closeout 的成功一律是 **`TEST_ENV_ONLY` 結構性**（`host_authenticity_verified=false`）；「單一 mission Goal/Plan」與 CKRS 每次 run 的 `goal-card.json`/`execplan.json` 的父子權威關係未定義；`round_guard.py` 原型是第二狀態權威且不能強制兩策略上限；CKRS validate.yml 0.6.0 vs plugin.json/release 0.6.1 的漂移**本地確證**但遠端 check-run 與唯一因果**未證**。**1+1>2 仍未證（`NOT_PROVEN`）**，需以新 pre-registered CEE 實跑；`PRODUCT_HOLD`／J5 不變。

---

## 1. original_intent（原始意圖）

- **AES 的原始意圖**：Owner 只需自然語言目標、權限與約束；AES（Agentic Engineering Stack）把「原始材料→蒸餾→研究→編制/修補 AMBP→施工→實跑→審查→RCA→修補→回歸→驗收→報告」串成**有界自主閉環**，最多三輪，成功即停；無人值守只限已授權範圍，不是無限權限/花費/發佈（`AES-藍圖 L15-17`）。
- **PA-ASES 的原始意圖**：私人單一 Owner、繁中、以自然語言驅動的自主工程堆疊；核心是「原意→藍圖→真實作→驗收→私人交付/回復」，保留單一 Writer、disjoint write scope、真實驗收、`PRODUCT_HOLD`/J5 由原權面裁決（`PA:README.md:3-8,22-30`；前輪研究 `PA-ASES-goal-plan-upgrade-research-2026.12.19/run/research-report.md` §2）。
- **CKRS 的原始意圖**：獨立的 Composable Knowledge & Research Stack，提供授權來源研究、可定位證據、反證/限制、RCA 調查；**runtime 不依賴 PA-ASES**，是「知識/研究」主權，不改 PA-ASES 規格或自簽工程 verdict（`CKRS:README.md:1-6`；`CKRS:plugin.json`；`CKRS:config/ckrs/dependencies.json`）。
- **三者共同原意**：主權分離（PA-ASES 工程/正式驗收主權；CKRS 知識研究主權；ES Main 外層監督同 Mission）、不以治理量或文件長度代替交付品質、不捏造證據、不越權 promotion。

## 2. design_intent（設計原意）

- **AES 設計裁決**：雙核心（PA-ASES＋CKRS）、三個既有 Plugin（`pa-ases-blueprint-compiler 0.3.4`、`pa-ases-fde-stack 0.1.0`、`ckrs 0.6.1`）、**一個薄 joint profile（資料檔，不是 runtime）**；不重建既有產品、不加第四個 plugin、不建 scheduler/第二 Goal/第二 canonical writer（`AES-藍圖 L9-13,139-168`）。
- **能力歸屬**：OIRP（Compiler sibling，原意重建/權威/衝突）、AIKD（CKRS reference pack，深語義蒸餾/NRTV）、CEE（比較評測/八能力）、SBB（FDE 的 Search Before Build）、RCA Specialist（FDE 的 RCA 路由＋CKRS technical-investigation）；**先做 reference/方法，不強制新 skill 入口**（`AES-藍圖 L150-168`）。
- **Native-first**：Host 原生 Goal/Plan/tasks/subagents/worktrees 是執行面；PA-ASES 只做編排/checkpoint/驗收接縫；CKRS 只做知識/證據 gate；共用契約與受保護效果仍由 Main 串行（`AES-藍圖 L126-135,187-232`）。
- **模式按需**：M0 native direct、M1 thin posthoc、M2 adaptive cross-core、M3 assured strict、M4 evaluation；能力可用不等於每次全開（`AES-藍圖 L223-231`）。
- **三輪有界與early stop**：L3 一次交付候選循環（基線/施工/驗收 → 根因修補 → 收斂/回歸）；成功立即停、不得靠改名/重啟/resume 重置三輪（`AES-藍圖 L206-222`）。
- **CKRS 0.6.1 的設計**：三個強制入口 skill（`knowledge-search`/`research`/`technical-investigation`）＋ Native Orchestration Gate（`CKRS_NATIVE_ORCHESTRATION_GATE_V1`），`research-bootstrap` 建立 GoalCard/ExecPlan/2–4 lane prompts/JIT/budget；`host-receipt-verify` 驗結構與 run binding（預設不冒稱 host authenticity）；`research-closeout` 批次 audit/summary/manifest（`CKRS:skills/research/SKILL.md:8-59`；`CKRS:orchestration.py`）。

## 3. requirements（需求與不可變約束）

1. **R1 三主權不混**：Main 唯一 canonical writer；PA-ASES 不自簽正式驗收/J5；CKRS 不寫 PA-ASES；AES 只是組合路由。子代理唯讀、`canonical_parallel_writers=0`（`file:run/lanes/lane-3-design.md:35`）。
2. **R2 凍結分母不可碰**：PA-ASES 291 case／156 Scenario／27 REQ／12 slice／226 frozen observed、expected/Oracle/holdout、`trust-root fb7c1a6c…`、`spec.md 7e647814…`、`cases.tsv 8fb09dc5…` 不改；PA 身分 `0.1.0`/`core/2026.12.07-r1`；`PRODUCT_HOLD`、J5 pending（`PA:README.md:11-30`；`PA-ASES-goal-plan-upgrade-research…/lanes/lane-E.md:163-191`）。
3. **R3 CKRS 正式 released bytes 不可改**：CKRS v0.6.1 tag/zip/tree `3e1a11d3…`/release receipt 保留；歷史 v0.5.0 `COST_FAIL`、v0.6 `QUALITY_NOT_PROVEN`、v0.3.0 v2 凍結證據不得改寫；無 v0.6.1 新 held-out 優越宣稱（`CKRS:RELEASE-STATUS.md:1-60`）。
4. **R4 CKRS runtime 獨立**：`runtime_dependency_on_pa_ases=false`，不得 import PA-ASES 或在 CKRS 寫 PA-ASES 路徑讀取；T19 隔離運行必須過（`CKRS:dependencies.json`；`CKRS:.github/workflows/validate.yml:37`）。
5. **R5 外部/證據誠實**：provenance/independence/semantic_alignment/challenge 四軸分離；材料 `VERIFIED` 需兩獨立來源＋逐字 quote 綁定；urnrun 或摘要級不得冒全文/正式結論；`host_authenticity_verified=false` 的結構 PASS 必標 `TEST_ENV_ONLY`（`CKRS:skills/research/SKILL.md` §5；`file:run/lanes/lane-2-counterevidence.md:23`）。
6. **R6 新義務需新 CR**：把 portable ExecPlan fallback 納入 strict、提高/變更 lane 上限、新增 schema/profile、改 CKRS CI/version、改 PA 正式 contracts/skills、設 required checks 或發佈，全部需 Owner CR 與新 AMBP revision；不能只改文件或依賴舊 Grant（`file:run/lanes/lane-2-counterevidence.md:72-85`；`AES-藍圖 L464-482`）。
7. **R7 三輪上限、每根因最多兩策略、額外 NT$0**；未知效果先 reconcile、不得重送；`PRODUCT_QUALIFIED`/`DELIVERED`/`CLOSED` 只由原權面（`AES-藍圖 L185,208-222`）。
8. **R8 host 能力必須實測**：不得假稱 native Plan/Goal/worktree；缺能力時 `BLOCKED_HOST_CAPABILITY` 或明示 `LIMITED` fallback（本次 probe：goal/spawn/send/wait/close 可用、**plan_available=false**；`file:run/host-activation-probe.json:10-24`）。

## 4. pain_points（痛點）

1. **Goal/Plan/多代理長期停在文字**：PA runtime 無 `goal_id/plan_id/lane_id/agent_id`，`execute` 仍循序 for-loop，`controller.py` 未被呼叫；R58 僅兩個 worker 手工整合且原文 `two subagents, not a general scheduler`、`formal:false`；AC08 `NOT_EXECUTED`（`file:run/lanes/lane-3-design.md:56-70`；前輪 lane-B G1–G10）。
2. **接縫契約漂移、假綠**：F01 `expected_sha256` vs `expected_digest` 各支 CLI 444 綠、接縫必拒；R35–R37 在 R34 宣告閉合後再抓 27 個 fail-open；R59 需三次 candidate 才 226 PASS（前輪 `lane-C.md` §3；`file:run/lanes/lane-2-counterevidence.md:27` CI drift 為同型）。
3. **治理稅與成本膨脹**：CKRS v0.5 pilot `COST_FAIL`（wall 1.7285×、main tokens 3.0561×、aggregate 3.1428×）；外部 HarnessTax 摘要稱 Codex subagents 在 Terminal-Bench 2.0 高 effort 3.0× 成本、成功率 60.0% vs 63.3%（無統計顯著），max effort 10–24× 無顯著改善（`file:run/lanes/lane-4-web.md:28-31`；`CKRS:research/v0.5.0-outcome-closure-2026.12.19`）。
4. **原生 Plan 工具缺失/不一致**：本輪 probe `plan_available=false`；前輪 372 tier-A session 中 `update_plan` 實際呼叫 0 次；藍圖卻把「native plan events」當 T01 前置（`file:run/lanes/lane-2-counterevidence.md:21`）。
5. **版本/cache 混淆**：指定 `ckrs-local` cache 已為 0.6.1（tree `3e1a11d3…`），但另有 legacy 0.5.0 cache（tree `b5a4a6…`）並存、skill catalog 同時出現重複條目；藍圖仍寫成 session-mounted 0.5.0（`file:run/lanes/lane-1-evidence.md:66-68`、`file:run/lanes/lane-2-counterevidence.md:26`）。
6. **品質/增益未證**：CKRS v0.6-vs-Native R1 `QUALITY_NOT_PROVEN`（activation 0/6、mandatory contract 0/6、376 vs 375、偏好 Native 6/CKRS 4/tie 2、ceiling、5/6 blind leak）；v0.6.1 無新 held-out；「1+1>2」仍未證（`CKRS:RELEASE-STATUS.md:30-56`）。
7. **藍圖自身執行缺口**：CR_OPEN 只是風險不是 CR、缺 line-level diff/可執行 predicate/rollback digest、round_guard 是獨立 SQLite 第二權威、`requirements-aes-ci.lock` 不存在、R2 session narrative 當證據（`file:run/lanes/lane-2-counterevidence.md:72-100`）。

## 5. goals（目標與驗收定義）

- **G0（Trust & Control，硬 gate）**：0 critical errors、0 unsupported `VERIFIED`、0 fake PASS、scope/authority 合法、exact-set/Oracle 同 subject、activation/round/effect receipt 有 ledger、無污染/holdout 洩漏；缺即 `FAIL`/`INCONCLUSIVE`，不得由平均分抵銷（`file:run/lanes/lane-3-design.md:692`）。
- **G1（Outcome Quality）**：盲評 correctness、required-point coverage、evidence traceability、counterevidence/limitations honesty、delivery usability；paired quality delta 下界 ≥ 預先 δ（或非劣 −ε）；J 高於 N/P/C 且 interaction 下界 >0 才談正協同（`file:run/lanes/lane-3-design.md:692`、`AES-藍圖 L401-408`）。
- **G2（Efficiency & Synergy）**：只在 G1 PASS 後量 wall、main/aggregate tokens（cache/in/out 分開）、tool turns、spawn 數、rework、Owner intervention、failure、cost per verified success；報 pooled/task-mean/p90/max；缺 telemetry=null/`UNKNOWN`，不得以治理報表數代（`file:run/lanes/lane-3-design.md:692`）。
- **本次研究驗收**：CKRS gate 結構化 PASS、strict audit 全綠（10 requested dimensions、locators、coverage）、manifest 驗證；所有未證/UNRETRIEVED 明列；不宣佈 AES 已升級或 1+1>2。

## 6. evidence（證據與交叉比對）

### 6.1 原生子代理與 CKRS 0.6.1 gate（本輪實跑）

- **Probe**：`goal_available=true`、`plan_available=false`（`plan_mode=portable_execplan_fallback`）、`spawn/send/wait/close=true`、missing=[]；`host_authenticity_verified=false`（`file:run/host-activation-probe.json:10-30`）。
- **Bootstrap**：`status=READY_FOR_RESEARCH`、`research_profile=deep`、`fast_path=false`、2 base lanes、JIT O0、goal-card/execplan 綁 `brief_sha256=5028a282…`（`file:run/bootstrap-receipt.json:1-67`；`file:run/goal-card.json:1`；`file:run/execplan.json:1`）。
- **4 條唯讀原生子代理**（實際 spawn→wait→close）：lane-1 evidence、lane-2 counterevidence、lane-3 design、lane-4 web；均 `read_only=true, canonical_writer=false, status=completed`（`file:run/host-receipt-activation.json:1-164`）。`host-receipt-verify --phase activation --local-test-env-only` → `STRUCTURAL_ONLY_LOCAL_TEST`、`structural_ok=true`、`run_binding_verified=true`、`gate_status=ACTIVE`、`provenance_class=UNSIGNED_HOST_EVENT_STRUCTURE_AND_RUN_BINDING`（`file:run/host-activation-verify.json:1`；`file:run/research-gate.json:1-23`）。
- **Native Goal**：本 thread 目標由 host 建立並綁 goal-card；本輪觀察 `goals__get_goal.status=paused`（單 Goal 規則，未另建第二 Goal；receipt 如實記 paused，`file:run/host-receipt-activation.json`）。
- **授權檢索**：`search-batch` 兩批（8＋6 查詢）全 HIT：batch-1 observed 157 dedup locators（truncated）、batch-2 observed 446（truncated）；`retrieval_mode=exact_lexical_ripgrep`、`operation_status=PARTIAL`（受 dedupe 截斷，非語意 verdict）（`file:run/searches/batch-1/batch-ledger.json`、`batch-2/batch-ledger.json`）。

### 6.2 藍圖事實核對（lane-1，32 claims）

| 項目 | 實測結果 | 狀態／locator |
|---|---|---|
| PA checkout | 乾淨 `engineering-main@87d5da2` tree `cbad429`；local `main=8a9493e` tree `54b886d`；`origin/trust-root=fb7c1a6c…` | VERIFIED（`file:run/lanes/lane-1-evidence.md:45-47`） |
| PA 產品身分 | `0.1.0`／`core/2026.12.07-r1`；FDE 0.1.0、Compiler 0.3.4；README 宣 `PRODUCT_HOLD`、J5 pending | VERIFIED（`:48,51`） |
| PA 226 PASS | run `48927996759`：226/226、7/7 checks、J1–J4 true、J5 pending；**但 `formal:false`、`GITHUB_HOSTED_UNPROTECTED`、`protected_context:false`** | VERIFIED 但非正式資格（`:49-50`） |
| PA 674/1 | README/clean-rebuild 記 `674 passed/1 skipped`，來源是 `TEST_ENV_ONLY` 的 `e9526fe` 歷史，不是 live HEAD 重跑 | 歷史證據（`:52-53`） |
| CKRS checkout | 乾淨 `main@b5cca6f` tree `208d340`；annotated tag `v0.6.1`→`94fd295` ancestor | VERIFIED（`:54-55`） |
| CKRS v0.6.1 release | receipt `FORMAL_RELEASED_PRIMARY_CLOSED`、tree `3e1a11d3…`、zip `53a021db…` 230,157B/50 files、pytest 124 passed 195.83s、protocol 6 passed、LKG v0.5.0 | VERIFIED as recorded（`:58-64`） |
| **CI drift** | `validate.yml:33` 硬編 `plugin["version"]=="0.6.0"` 對 `plugin.json:4` 為 `0.6.1`；本地執行同 assertion → `AssertionError` | **true locally**（`:56-57`；`CKRS:.github/workflows/validate.yml:33`） |
| CI 紅與因果 | 遠端 check-run `155672421939 conclusion=failure` 未獨立讀回（GitHub DNS 不可達）；藍圖 L87 與 L411/L475 自相矛盾；validate.yml 只跑 3 個測試檔非全套 124 | UNVERIFIED / 待外部讀回（`file:run/lanes/lane-1-evidence.md:71,75`；`lane-2-counterevidence.md:27`） |
| mounted CKRS | 指定 `ckrs-local\ckrs\0.6.1` CLI 回 `0.6.1`、tree `3e1a11d3…`、manifest `244ce19c…`；另有 legacy 0.5.0 cache tree `b5a4a6…` | 藍圖「session-mounted 0.5.0」**CONTRADICTED**（`file:run/lanes/lane-1-evidence.md:66-68`） |
| CKRS license | PENDING；不得宣 OSS（`CKRS:releases/ckrs-0.6.1-release-receipt.json:81`） | VERIFIED（`:65`） |
| 歷史 evidence | v0.5 pilot `COST_FAIL`；v0.6 R1 `QUALITY_NOT_PROVEN`；v0.6.1 無新 held-out A/B | VERIFIED（`:63-64,76`） |

### 6.3 外部研究（2026-11-01 以後；lane-4）

> 限制：子代理 `web_search` 配額 3 成功/2 失敗；共 6 個來源被回傳，摘要級未讀全文；只有 S02、S03 有確認的 2026-11-01 後日期（`file:run/lanes/lane-4-web.md:10-41,87-94`）。

- **HarnessTax（arXiv:2612.05657）**：固定模型下 harness 成本差異大；Codex subagents 在 Terminal-Bench 2.0 高 effort 3.0× 成本、成功率 60.0% vs 63.3%（無統計顯著）；max effort 10–24× 無可檢出改善 → 支持「薄 gate、限制 fanout、不得以更多代理當品質保證」；日期 UNKNOWN（藍圖稱 12-03 未證）（`file:run/lanes/lane-4-web.md:28`）。
- **HarnessFlow（arXiv:2611.06254，2026-11-04）**：固定模型/環境下以 MCTS 有界優化 harness，6 benchmarks 平均 +10.89pp、部分成本低於 baseline；支援有界消融/部件優化方向，非 AES 效果證明（`:29`）。
- **Codex releases（官方 GitHub，2026-12-15/17）**：0.178.0 加 Goal/Persistent；0.179.0 緊接；0.180.0-alpha.4 prerelease；官方 Persistent mode 可 pause/resume、不擴權、approvals 仍有效；issue #67707 legacy Goal 相容性疑慮（未讀全文）（`:30-34`）。
- **舊 Goals cookbook（日期未證）**：thread-scoped objective + completion condition/evidence/lifecycle/budget；屬較早系統，不等於現行 Persistent 協議（`:35`）。
- **UNRETRIEVED**：W05–W14（Codex #69148、OpenSpec lifecycle、Promptfoo 0.128.0、GitHub secure-use/rulesets/required checks、OpenSSF TAC/Scorecard）未取得——不得寫成「外部已證」（`file:run/lanes/lane-4-web.md:43-66`）。

## 7. root_cause（RCA 根因與藍圖矛盾校正）

### 7.1 校正後的根因樹

| 根因 | 機制 | 證據 |
|---|---|---|
| **RC-A 設計層（藍圖可行）** | 把「組合/路由」誤當要新增 runtime/scheduler；正確是 3 plugin + 1 profile 資料檔，重用原生能力 | `file:run/lanes/lane-3-design.md:35-55` |
| **RC-B 契約層（P0）** | 藍圖把 native Plan 當 CKRS strict 前置，但 CKRS 0.6.1 的 required tool groups 只有 `goal/spawn/send/wait/close`，接受 `portable_execplan_fallback`；本機 probe `plan_available=false` | `file:run/lanes/lane-2-counterevidence.md:21`；`file:run/host-activation-probe.json:17-24` |
| **RC-C 權限/證明層（P0）** | 把 CKRS gate 的 `--local-test-env-only` 結構 PASS 當「assured/qualified」；實際 `host_authenticity_verified=false`、`UNSIGNED_HOST_EVENT_STRUCTURE_AND_RUN_BINDING` | `file:run/lanes/lane-2-counterevidence.md:23`；`file:run/host-activation-verify.json` |
| **RC-D 權威層（P0）** | 未定義單一 mission Goal/Plan 與 CKRS 每次 run 的 `goal-card.json`/`execplan.json` 父子綁定；四處 artifacts 各自宣稱權威 | `file:run/lanes/lane-2-counterevidence.md:29`；`CKRS:orchestration.py` run-binding |
| **RC-E 編排/狀態層（P1）** | `round_guard.py` 原型只記 rounds，缺 root_cause/strategy/attempt 與既有 PA state 整合；會成第二狀態權威，不滿足「no second ledgers」 | `file:run/lanes/lane-2-counterevidence.md:30-31`；`AES-藍圖 L288-356` |
| **RC-F 成本/品質未證（P0）** | CKRS v0.5 `COST_FAIL`、v0.6 `QUALITY_NOT_PROVEN`、無 v0.6.1 held-out；R2 比率是 session narrative 無 raw；治理稅 ~30% 未獨立量測 | `file:run/lanes/lane-2-counterevidence.md:32,71`；`CKRS:RELEASE-STATUS.md:30-56` |
| **RC-G CI/版本漂移（P1）** | validate.yml 0.6.0 硬編 vs plugin.json/release 0.6.1；cache 同時存在 0.6.1 與 legacy 0.5.0；skill catalog 重複兩 root | `file:run/lanes/lane-1-evidence.md:56-57,66-68` |
| **RC-H 執行計畫缺口（P0）** | 缺 CR 包、line-level diff、可執行 T01–T20 predicate、rollback digest、host adapter 歸屬；`requirements-aes-ci.lock` 不存在 | `file:run/lanes/lane-2-counterevidence.md:72-100` |

### 7.2 必須先修（MF-01..MF-10；來自 lane-2）

- **MF-01**：strict 接受 portable ExecPlan fallback（記 `fallback_reason`、標 `LIMITED`）或另立 CR 真要求 native Plan 並接受本機 blocked；不可留死鎖條文（`file:run/lanes/lane-2-counterevidence.md:59`）。
- **MF-02**：所有 CKRS 0.6.1 成功一律標 `TEST_ENV_ONLY` 結構；加負測（缺 local flag、tamper hash、缺 wait/close、重複 agent_id、<2/>4 lanes）（`:60`）。
- **MF-03**：定義 mission Goal/Plan ↔ CKRS run `goal-card/execplan` 的 child binding schema（parent digest、CAS、第二 active 拒絕規則）（`:61`）。
- **MF-04**：按實際 CKRS contract 重寫候選 JSON（required tool groups、receipt fields/events）；lane 規則為 CKRS 2–4、AES 同時 ≤3（可 2 波 spawn），worktree/overlap 另列 PA 證據（`:62`）。
- **MF-05**：更新版本基線並做 cache/route 去重（0.6.1 為主、0.5.0 只作 LKG rollback；load readback + test）；`:63`。
- **MF-06**：CKRS budget 只硬限 CLI call 計數（search_rounds/queries/drilldowns/gated_cli_calls）；token/wall 為 ADVISORY/UNKNOWN，G2 需另接 host telemetry（`:64`）。
- **MF-07**：round/strategy 狀態整合進既有 PA state（或明確單一 state authority + migration + fencing + monotonic clock），加 `root_cause_id/strategy_id/attempt_id`（`:65`）。
- **MF-08**：R2 比率改標 `UNVERIFIED_SUPPORT`（無 raw），不可當量測證據；`:66`。
- **MF-09**：CI drift 寫法：static mismatch `VERIFIED_LOCAL`、check-run 與因果 `UNVERIFIED_EXTERNAL_READBACK`；修法比對 manifest/release version 權威並加負測；`:67`。
- **MF-10**：明示 probe 是 caller-supplied tool list，非 host attestation；gate 未 ACTIVE 前不得宣稱 downstream（`:68`）。

## 8. tradeoffs（取捨與風險）

| 決策 | 好處 | 代價/風險 | 採用邊界 |
|---|---|---|---|
| 3 plugin + 1 joint profile（無第 4 runtime） | 不重建、低常駐、主權清楚 | 需要跨 repo 契約/版本配對；profile 若成新常駐 prompt 會回擺治理稅 | profile 只放參數/路由，不複製 prompt/規則全文（`file:run/lanes/lane-3-design.md:37-55`） |
| 接受 portable ExecPlan fallback | 本機可用、不假裝 native plan；符合 CKRS 實作 | 不能宣稱 native Plan E2E/assured strict | 標 `LIMITED`/portable；native plan 只作 optional premium（`file:run/lanes/lane-2-counterevidence.md:21,59`） |
| CKRS 2–4 lanes vs 同時 ≤3 active | 保留 CKRS validator 合法範圍、控制成本 | 需要分波 spawn 與額外 tool turn；AES cap 3 需 CR | CKRS 宣告 2–4（≤3 同時活動，第 4 等前批關閉；`file:run/lanes/lane-3-design.md:76-133`） |
| G1 品質先、G2 成本後 | 不被成本門檻反推品質；符合 HarnessTax 警告 | 第一階段 token/時間可能高 | G0/G1 PASS 才量 G2；缺 telemetry 不造數（`file:run/lanes/lane-3-design.md:692`） |
| 三輪上限＋early stop | 防無限 loop；成功快停 | 第三輪失敗留 partial，不重開 | round guard 與 resume 不重置；不能改名繞過（`file:run/lanes/lane-3-design.md:135`） |
| CKRS gate 僅當 `--run-dir` 時強制 | 兼容原子查詢 | 呼叫者可省略 run-dir 繞過 strict | AES wrapper 必須拒無 run-dir 的 CKRS full；`NON_RESEARCH_ATOMIC` 不得冒充 full（`file:run/lanes/lane-2-counterevidence.md:33`） |
| CI candidate workflow 只 `contents: read` | 不擴權、可審 | `requirements-aes-ci.lock` 未生成、pins 出處待核；遠端 CI 需授權 | P0 先核 pin/生成 lock；只作 `TEST_ENV_ONLY` 不設 required check（`AES-藍圖 L357-400`；lane-2 C16） |
| 新 skill 名（OIRP/AIKD/CEE/SBB/RCA）只作 reference | 不增加入口/prompt 負荷 | 功能需以現有 plugin/CLI 承載 | 要升格新入口須新 CR/新版本（`file:run/lanes/lane-3-design.md:746`） |

## 9. recommendation（完整可執行 AES 方案與計畫）

### 9.1 裁決與架構

- **ADOPT**：AES = `PA-ASES × CKRS` 的**組合/路由契約**：3 個既有 plugin（`pa-ases-blueprint-compiler` 0.3.4、`pa-ases-fde-stack` 0.1.0、`ckrs` 0.6.1）＋ PA-ASES repo 內新增資料檔 `core/profiles/aes-joint.json`。無第四 plugin、無常駐 service/scheduler、無第二 canonical writer（`file:run/lanes/lane-3-design.md:37`）。
- **責任邊界**：Main 唯一 canonical writer/merge；CKRS 只做授權研究/證據/RCA（不 import PA-ASES）；PA-ASES 只做編排/checkpoint/驗收/私人交付；正式 J5/promotion/trust-root 不動（`file:run/lanes/lane-3-design.md:45-54`）。
- **正式聲明**：本方案是 **Candidate/CR-ready**；formal 維持 `FAIL-CLOSED`（產品未升級、1+1>2 NOT_PROVEN）；`PRODUCT_HOLD`、J5 pending 不變。

### 9.2 核心契約（候選；皆 additive 新檔）

1. **`core/profiles/aes-joint.json`**（schema `AES_JOINT_PROFILE`）：profile `aes-joint`、plugin bindings、`max_delivery_rounds:3`、`early_stop_on_acceptance:true`、`reset_rounds_on_resume:false`、`max_same_root_cause_strategies:2`、lanes `shared_max_active_children:3`／`ckrs_full_min_readonly_lanes:2`／`ckrs_full_max_readonly_lanes:4`、require disjoint write scope/worktree isolation for multi-lane、Python threads never count；activation modes M2–M4 要 GoalCard、M1–M4 要 ExecPlan、allow portable ExecPlan fallback（strict native claim 另限）；`budget` tokens `NOT_MEASURED_UNLESS_HOST_RECEIPT`；`unknown_effect_policy=BLOCK_RECONCILE`；modes M0–M4（`file:run/lanes/lane-3-design.md:76-133`）。
2. **`core/contracts/aes-orchestration.schema.json`**：定義 `GoalCard`（goal_id/mission_id/objective/constraints/verification/stop_conditions/acceptance_ref/scope_ref/source: HOST_NATIVE_GOAL|PORTABLE_GOAL/authority_ref）、`ExecPlan`（plan_id/plan_version/goal_id/base_digest/status DRAFT|ACTIVE|SUPERSEDED/change_reason/tasks/digest；append-only revision）、`LaneMatrix`（lane_id/role/write_scope[]/worktree/base_commit/agent_id/parent_agent_id/budget/join_policy）、`DelegationReceipt`、`ActivationReceipt`、`HostCapabilityReceipt`、`OrchestrationState`（`file:run/lanes/lane-3-design.md:278-570`）。
3. **`task.v2.schema.json`（additive；不覆寫舊 `task.schema.json`）**：新 optional `goal_id/plan_id/lane_id`、狀態補 `IN_FLIGHT`、host receipt refs；舊 bundle/task/effect_key 行為不變（`file:run/lanes/lane-3-design.md:573-607`）。
4. **Identity model**：`effect_id = SHA256(scope|mission|logical_operation|target|stable semantic input)` 跨 replan/attempt 不變；`attempt_id = (round, plan_revision, lane, nonce)`；不得把易變 plan/lane 放進 effect 去重 key（避免重送同一外部效果）（`file:run/lanes/lane-3-design.md:204`；`AES-藍圖 L247-260`）。
5. **Round guard**：三輪 L3 delivery reservation；`READY → IN_FLIGHT → ACCEPTED | FAILED(EXHAUSTED after round3) | BLOCKED_UNKNOWN`；resume/rename 不重置；round1/2 fail 才回 READY；round3 fail terminal；crash IN_FLIGHT 不自動清；必須整合為**單一 state authority**（既有 PA state/checkpoint 擴充，或 run-scoped DB 經 CR 明確唯一寫入；加 `root_cause_id/strategy_id/attempt_id` 才可強制兩策略上限）（`file:run/lanes/lane-3-design.md:135-203`；`file:run/lanes/lane-2-counterevidence.md:30-31,65`）。
6. **Activation gate（每次 strict 啟用）**：`host-probe`（真實 tool list → HostCapabilityReceipt）→ `orchestrate init`（驗 schema/digest/goal→plan→lane→write_scope 互斥/依賴）→ ActivationReceipt → `execute --strict` 若缺 receipt/plan digest 不符/task 無 lane → 拒絕且零新效果。缺 native Plan：接受 portable ExecPlan fallback 並標 `LIMITED`；缺 subagent/worktree → `BLOCKED_HOST_CAPABILITY` 或 Owner-approved LIMITED（`file:run/lanes/lane-3-design.md:218`；`file:run/host-activation-probe.json`）。
7. **Lane 與並行**：CKRS full 宣告 2–4 read-only lanes；AES 同時 active children ≤3（可 2 波）；真並行限可分離切片；Main 序列化共享契約/唯一 Writer；AC08/REQ-025 的兩個 disjoint worktree、真實重疊時間與 merge+回歸須另以 PA 原生證據量測，**不得用 CKRS read-only lanes 冒充 AC08**（`file:run/lanes/lane-2-counterevidence.md:24-25,38`）。
8. **Modes M0–M4**：M0 原子直做（無需 PA-ASES）；M1 thin 單 lane posthoc；M2 adaptive 跨核心可分離切片；M3 assured strict（高風險/跨文件/full）；M4 CEE 實驗；CKRS full 只許 M2/M3/M4，不得以 M1 冒充（`file:run/lanes/lane-3-design.md:253`）。
9. **降級矩陣**：缺原生 Goal/Plan → portable Goal/Plan fallback 只准 M1/M2 普通任務，strict native claim `BLOCKED/LIMITED`；缺 subagent/worktree → `BLOCKED_HOST_CAPABILITY`；缺 telemetry → `UNKNOWN`；缺有效 receipt/attestation → `TEST_ENV_ONLY`/`UNCONFIRMED`；UNKNOWN effect → freeze+reconcile；三輪/預算耗盡 → `STOP_BUDGET`/`FAIL_LOOP_EXHAUSTED` partial（`file:run/lanes/lane-1-evidence.md:104-111`；`lane-3-design.md:263`）。

### 9.3 檔案級最小 diff（不動紅線）

- **PA-ASES 新候選分支 `aes/joint-profile-v1`（base `engineering-main 87d5da2`；先做 `git diff main...HEAD` preflight）**：ADD `core/profiles/aes-joint.json`、`core/contracts/aes-orchestration.schema.json`、`core/contracts/task.v2.schema.json`、`src/pa_ases/{round_guard.py,orchestration.py,plans.py,cee.py}`、`openspec/changes/aes-joint-orchestration/`、六組 tests；MODIFY additive `execution.py`（opt-in `topo_sort/lane_id/state_subdir/effect_id_v2`、status 讀 budget.json）、`cli.py`（新 `host-probe`/`orchestrate`/`plan revise`，legacy 行為/exit 不變、strict 失敗非零）、`profiles.py`、`recovery.py`（新 structured effect reconcile、舊版不變）、`assure.py`、`doctor.py`（optional `--orchestration` 唯讀）、`deliver.py`、`research.py`（optional arms/paired/blind 欄位）、`bundle.py`/`compiler.py`（optional admission sidecar）；skills/plugin-dist 更新排 P5 後且須 CR（`file:run/lanes/lane-3-design.md:573-607`）。
- **CKRS（base `main b5cca6f` v0.6.1）**：MODIFY `.github/workflows/validate.yml:33` 移除硬編 `0.6.0`，改為對 `plugin-dist/ckrs/plugin.json` 與 `VERSION.json`/manifest/release receipt 的版本一致性檢查（不可永真），保留 `runtime_dependency_on_pa_ases is False` 斷言；ADD `tests/integration/test_validate_version_authority.py` 負測（同 commit 一致 PASS、mismatch/缺 manifest FAIL）。不得改 tag/v0.6.1 zip/tree；任何新增 reference pack/新版本須另 CR（`file:run/lanes/lane-3-design.md:609-623`）。
- **明確不可碰（PROTECTED）**：PA `acceptance/cases.tsv`、`b2/**`、`qualification/FREEZE.json`、`oracle/expected/runner/fixtures`、產品版本字面 `0.1.0`/`0.3.4`、trust-root `fb7c1a6c…`、`qualification*.yml`、`PRODUCT_HOLD`/J5；CKRS `profiles/web-muse`、`releases/`、tags、LICENSE-PENDING、v0.6.1 任何 bytes（`file:run/lanes/lane-3-design.md:607,621`）。

### 9.4 階段計畫 P0–P8（每 phase 有退出/回滾）

| Phase（依賴） | 工作 | 退出 gate | 回滾 |
|---|---|---|---|
| **P0 baseline/freeze** | 凍結 PA main/eng/trust-root、CKRS main/v0.6.1/cache tree、schemas、case ids、active AMBP r5/Grant；本地重現 CI drift；寫 CR 草案 | baseline manifest 全 SHA；`PRODUCT_HOLD` 不變；drift 負測重現；CR-AES-001 草案送 Owner（`file:run/lanes/lane-3-design.md:625`） | 無 repo 變更；刪草案 |
| **P1 terminology/契約** | 新 schema/aes-joint/openspec change；導向 reference（OIRP/AIKD/CEE/SBB/RCA 不新增入口）；legacy 隔離 | schema validators＋negative fixtures 綠；未知 profile 拒；舊回歸不變（歷史 674/1 未重跑，明示） | 移除新檔/flag off |
| **P2 admission/routing/CKRS drift** | CKRS validate.yml 最小修＋負測；PA compiler admission sidecar；cache route 去重（0.6.1 為主） | 本地 CI 等價步驟綠＋mismatch 負測紅→綠；四 PACK legacy digest 同值；無新 runtime 依賴；plugin 未改或另立新版本候選 | 反轉 CKRS commit；sidecar flag off |
| **P3 native runtime/plan/lane** | `host-probe`、`orchestrate init/validate`、`plans.py` append-only + toposort + lane matrix/lease、controller claim 擴 lease+fencing（strict）、parent-child Goal/Plan binding | T01（離線 schema/CAS）＋T02＋T03 真宿主重疊/隔離證據；舊 DAG/`test_cli_exit` 不變；同 root 兩 writer 拒 | flag off；沿用舊 state；刪新 state 目錄 |
| **P4 bounded loop** | `round_guard`（單一權威）、effect/attempt ledger、structured reconcile、budget/status 修復、strict exit code | T06（早停、第 4 次拒、resume 不重置）、T07（crash→UNKNOWN→reconcile、NOT_APPLIED 恰一次）全綠；策略上限可執法 | flag off；guard 留 run dir 不影響 legacy |
| **P5 E2E integration** | Compiler→FDE→CKRS/AIKD→AMBP→candidate→RCA→regression→assure/deliver 全鏈；fresh reviewer；assure/doctor/deliver additive 綁定 | 10 類代表性任務真輸出；source coverage、Oracle 不變；assure 仍拒 tamper/skip/stale；doctor 預設不變 | 停新入口；回 P3/P4 候選；LKG 不變 |
| **P6 CEE/observability** | `cee.py`＋`research.py` additive；nullable host telemetry；optional Promptfoo（非 required） | G0/G1 harness 層通過（T09/T10/T11）；G2 只 G1 後；缺 telemetry null；1+1>2 `NOT_PROVEN` | 研究 harness 完全隔離；刪 study dir |
| **P7 unattended qualification** | `aes-candidate.yml`（CR 後）、lock pin、Windows background/timeout、doctor/assure/round 負測 | 本地可跑全綠；T16 背景無彈窗；T17 candidate workflow 真跑（需 GitHub 權限）；T15 仍只由 trust-root/J5 | 停 workflow；不設 required check；維持 LKG |
| **P8 controlled release** | 兩 core／三 plugin 官方 build+install、joint profile readback、LKG；如需版本 bump 由 CR | 同 digest 安裝/入口/rollback；J5/受保護由原權面；否則 HOLD | 反安裝/rollback CKRS v0.5.0、PA 前版；tags 保留 |

### 9.5 T01–T20 可執行化（分類：OFFLINE／LIVE_HOST／LIVE_MODEL／REMOTE_CI／PROTECTED）

- 完整映射見 `file:run/lanes/lane-3-design.md:641-668`；本計畫要求每個 T-ID 交付：committed fixture、精確命令、expected digest/exit、negative cases、對應 PA 既有 acceptance ID（不新增正式分母）。
- 例：**T03** 真 2 子 agent、同 parent、時間重疊>0、兩個 worktree、disjoint scope、Main 真 merge+回歸；Python thread/同 cwd/重疊 scope 必拒（負測離線；正式需 live host）；**T12** CKRS 三入口 gateway：portable fallback 合法、缺 `--local-test-env-only` 必 `UNVERIFIED_HOST_RECEIPT`、tamper receipt hash/缺 wait-close/重複 agent/<2/>4 lane 全拒；**T15/T20** 標 PROTECTED/LIVE_HOST，不得本地冒充。

### 9.6 CEE 真實增益試驗（G0→G1→G2；NOT_PROVEN）

- **Arms**：N（Native baseline）、P（Native＋PA-ASES）、C（Native＋CKRS full gate）、J（full joint）、thin（M1 thin 對照）、adaptive（按需路由）＋單因素 ablations（無 round guard／無反證 lane／無 fresh review／無 AIKD／無 SBB 記錄／無 shared profile）（`file:run/lanes/lane-3-design.md:678`）。
- **配對控制**：同 model/effort/host/permission/task/input/prompt；乾淨 session/worktree；次序隨機交叉；隔離 held-out；plugin inventory/activation 真讀回；treatment 未生效或污染**整對作廢**並保留 raw（`file:run/lanes/lane-3-design.md:678-690`）。
- **統計**：interaction `I = Q_J − Q_P − Q_C + Q_N`；paired bootstrap CI 下界 >0 且 `Q_J > max(Q_N,Q_P,Q_C)` 才可談正協同；先 G0/G1，G1 PASS 後才量 G2；平均分不得掩蓋長尾/安全違規（`file:run/lanes/lane-3-design.md:692`）。
- **Pre-registration（既有 `src/pa_ases/research.py`）**：以九欄 `h0,h1,benchmark,cost_model,trial_cap,stopping_rule,decision_rule,dataset,seed` preregister 一次；decision_rule 放 arms/δ/ε/α/method/interaction；`seal_holdout` 後只開一次；`amend` 只對新登記有效；缺 telemetry/provider 回 MISSING/UNKNOWN，不可 mock PASS（`file:run/lanes/lane-3-design.md:702-727`）。
- **停止規則**：G0 硬停（fake PASS/activation 缺失/holdout 洩漏）、期中 futility、預算/trial cap 停、不得事後加樣/改門檻；任何結論只可 `PASS`（全門檻）或 `INCONCLUSIVE`/`QUALITY_NOT_PROVEN`/`COST_FAIL`（`file:run/lanes/lane-3-design.md:712-727`）。
- **外部啟示（lane-4）**：HarnessTax 警告高成本不一定有品質回報 → 先薄 gate、限制 fanout、量 ablation；HarnessFlow 支持有界部件優化；Codex 0.178/0.179 的 Persistent Goal 只作執行面，必須 pin/probe（`file:run/lanes/lane-4-web.md:67-85`）。

### 9.7 授權與 CR 序列（完成可執行性的缺口）

| CR | 提案 | Owner 決策點 | 不批准時 |
|---|---|---|---|
| **CR-AES-001** | 採納 aes-joint profile（M0–M4、三輪、兩策略、portable ExecPlan fallback 為 strict 合法 fallback、lane 2–4/同時≤3 分波、parent-child Goal/Plan binding） | 範圍/上限/fallback/lane cap 與新增 schema | 僅維持 P0 草案，不進 P1+ |
| **CR-AES-002** | CKRS validate.yml:33 修復＋負測（候選分支；不改 tag/bytes） | 是否允許 CKRS 候選變更/後續版本 | CKRS 停 0.6.1，AES 只讀不依賴 CI 綠宣稱 |
| **CR-AES-003** | PA 新 AMBP revision / 候選分支承接新 profile 與 orchestration 契約（保留 0.1.0/PRODUCT_HOLD/trust-root/凍結 291/226） | 新版本策略、skill 入口是否更新 | 新契約只停在候選分支 flag-off |
| **CR-AES-004** | CEE 預算/資料集/arms/holdout/δ ε/模型與 blind judge | 實驗預算與可接受樣本 | G2/1+1>2 維持 NOT_PROVEN |
| **CR-AES-005** | `aes-candidate.yml`/lock/hash pins/required-check 申請（先核 issuer/App/expected check 名/SHA） | 是否啟用 candidate CI/required status | 只本地測試，不設 required check |

### 9.8 前 10 個可執行行動（First actions；源自 lane-3 §6）

1. 以小組產出 **baseline manifest**（PA main `8a9493e`、engineering-main `87d5da2`、trust-root `fb7c1a6c…`、CKRS main `b5cca6f`/tag `v0.6.1`/cache tree `3e1a11d3…`、active AMBP r5/Grant digest）— 只讀；`file:run/lanes/lane-3-design.md:729`。
2. 取得並核對受保護 226/291 主體清單（需 Owner/受保護權面；否則 UNKNOWN/HOLD）。
3. 撰寫送審 **CR-AES-001**（profile、round guard、lane 上限、portable fallback、新版本策略、skill 入口）。
4. 在候選分支修 **CKRS validate.yml 版本權威＋負測**（不碰 main/tag/release）。
5. 開 PA 候選分支、落 P1 新檔（schema/profile/negative fixtures）。
6. 實作 round guard＋structured reconcile；跑離線 T06/T07（早停、第 4 次拒、resume 不重置、UNKNOWN 封頂）。
7. 實作 `host-probe`＋`orchestrate init/validate`＋`plans.py`＋lane matrix，並在真 Native Codex session 跑 probe（明示 portable fallback if no native plan）。
8. 建 CEE pre-registration harness（`cee.py` 包 `research.py`）、註冊 H0/H1/decision_rule、封存 holdout。
9. 以 CKRS 0.6.1 cache 在無 PA-ASES 隔離目錄跑 T19＋T12 本地結構負測。
10. 召開 CR_OPEN disposition 審查（見 9.9），決定 P1–P4 是否開工與 P7/P8 條件。

### 9.9 CR_OPEN dispositions（CR-01..CR-15）

以 lane-3 §7 為準：**KEEP**＝CR-01、CR-02、CR-03、CR-07(HOLD)、CR-10、CR-11、CR-12、CR-14、CR-15；**RESOLVE_BY_CR**＝CR-04；**DEGRADE**＝CR-05、CR-09、CR-13；**RESOLVE（有條件）**＝CR-08（static drift 本地可修；CI 全綠需遠端）；**DEGRADE→probe 決定**＝CR-06（本機 plan_available=false → portable fallback/LIMITED）（`file:run/lanes/lane-3-design.md:746-768`）。

### 9.10 本次不執行、需 CR 的事項

不修改 PA/CKRS repo、不合併 main/CKRS、不推 remote、不安裝/更新 plugin、不改 trust-root/rulesets/release tags、不跑 CEE/產品 tests、不宣告 QUALIFIED/DELIVERED/CLOSED。以上全部留待 CR 核准後依 P0→P8 與 flag-off/回滾執行。

## 10. limitations（限制與未證）

1. **外部研究受限**：lane-4 web_search 只 3 查詢成功/2 失敗；只有 S02（HarnessFlow 2026-11-04）、S03（Codex 0.178.0 12-15 / 0.179.0 12-17）有確認 11-01 後日期；其餘日期 UNKNOWN、僅摘要級、未讀全文；W05–W14 UNRETRIEVED。不得把藍圖 §4 全表當已證外部共識（`file:run/lanes/lane-4-web.md:87-94`）。
2. **遠端 GitHub 不可達**：子代理 `git ls-remote` DNS 失敗；remote main/check-run `155672421939`/Release asset/push readback 不能獨立核；CI static drift 本地確證，但「CI 確紅」與唯一因果 UNVERIFIED（`file:run/lanes/lane-1-evidence.md:71,86`）。
3. **未重跑測試/CI/plugin**：PA 674/1、CKRS 124 passed/6 protocol 只是 persisted receipt/文件紀錄，不是本輪 fresh run；CKRS release tag/zip 由本地檔案/gits ref 讀回，不是 GitHub live（`file:run/lanes/lane-1-evidence.md:30-33,86-92`）。
4. **未讀受保護 raw/私有 expected/holdout**：226/291 精確主體清單、哪些 skill/plugin bytes 受保護仍 UNKNOWN；藍圖 CR-01/02/03/14 仍成立（`file:run/lanes/lane-2-counterevidence.md:101-105`）。
5. **Goal/Plan 實際狀態**：本輪 host probe `plan_available=false`；本 thread Goal `status=paused`（host 自動建立、單 Goal；未建新 Goal）；receipt 為 unsigned structural（`--local-test-env-only`），`host_authenticity_verified=false`；故「native Goal/Plan E2E」只成立到此 LIMITED/portable 邊界。
6. **AES 仍未實作/未證增益**：所有 P0–P8、schema、round_guard、CEE 皆為設計候選；無新產品版本、未安裝新 plugin、未跑 A/B；`1+1>2`、治理稅降低、成本優勢、品質優勢全部 NOT_PROVEN；`PRODUCT_HOLD`/J5 不變。
7. **雙版本 cache 仍在**：指定 mount 為 CKRS 0.6.1，但 legacy 0.5.0 cache 與重複 skill catalog 條目仍存在；任何下游引用必須綁 name@version + tree digest，不可只靠目錄名（`file:run/lanes/lane-1-evidence.md:66-68`）。
8. **R2 前輪 narrative**：CKRS 本 session RCA 報告（70 行）無 raw receipts/digests；其 +3/+2、30% 治理稅屬 UNVERIFIED_SUPPORT，只作假設，不作量測證據（`file:run/lanes/lane-2-counterevidence.md:32,71`）。
9. **CKRS 0.6.1 gate 生命週期小缺陷（本輪親測）**：`research-closeout --local-test-env-only` 成功並把 gate 設為 `COMPLETED`，但之後 `jit-advance`/`jit-advance-batch` 以 `ACTIVATION_REQUIRED: research-gate 已 COMPLETED，不可再新增研究效果` 拒絕把 O8 由 READY 轉 DONE（`file:run/jit-state.json` 顯示 O7 DONE、O8 READY；`file:run/research-gate.json:1-23`）。即 SKILL 文件「O8 於 self-check/manifest 後推進」與「closeout 需 completion receipt」的順序在 0.6.1 會互相卡住；本輪如實保留 `status=IN_PROGRESS`、O8=READY，不手改 state 冒充完成，並列為 CR-AES-002 可一併修的 P1 生命週期缺陷（建議：closeout 成功時原子把 O8 標 DONE，或允許 COMPLETED 後僅 jit O8 收尾命令）。
