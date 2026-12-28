# AES 全棧全內鏈套件「分析、保存用戶原意」缺口 RCA 完整報告

**日期：** 2026-12-24（Asia/Taipei）  
**研究範圍：** AES 1.0.0／AMBP r14、AES-CKRS 0.7.0、AES-PA-ASES Blueprint Compiler 0.5.0、FDE Stack 0.4.0，以及「AES 全棧／全內鏈 RCA 後續的完整可執行修復方案」SESSION（`01a2a598-8c8b-7962-a368-3ea4ab0cd0a3`）之交付物。  
**Claim ceiling：** `TEST_ENV_ONLY`；`host_authenticity_verified=false`。本報告是研究／RCA／候選修補方案，不是產品已修復或已發布宣告。

---

## 1. 摘要（Executive verdict）

**裁決：`QUALIFIED_YES — PARTIAL, HIGH-CONFIDENCE`。**

**是，AES 全棧全內鏈套件在「分析並保存用戶原意」上存在真實、可重現且高嚴重度的缺口；但這不是前次 18 個內鏈缺口全部問題的唯一或直接原因。**

1. **已證的直接缺口（上游 authority 與語義投影）：**
   - `OWNER_EXPLICIT` 可由輸入 JSON 自報，程式不核對外部原始訊息、locator 或 source bytes；無 sha 的 turn 直接用文字自算 digest。`O-R15-01..03` 是模型任務提示，卻在前次 r15 candidate 中標成 `role=explicit, speaker=Owner`，並被 PACK01 印成 `[explicit]`；它們不存在於該 rollout 的 7 則 Owner-authored 訊息中（本 run 的 4-turn evidence file 是 03:10–05:10Z 窗口樣本）。
   - `requirements` 只有 `{id,text}`，沒有每條 REQ 的 Owner quote、locator、modality、priority 或 loss ledger；`requirement_traceability.source_refs` 是自由文字，前次 r15 的 16 個 additive REQ 全部指向 `O-R15-01/02/03`＋報告＋GOAL。
   - GoalCard／Plan 只驗結構與 digest，不要求 objective 必須是 Owner intent 的保真投影。實測一個明確違背原意（「只升版號、不修內鏈」）的 GoalCard 仍取得合法 canonical digest。
   - 現行有 `EvidenceSpan`、quote-bound `semantic_alignment`、full-scope exact evidence 等局部強護欄，但未把它們接成「Owner 原文 → 需求 → Goal/Plan → AC/Oracle → handoff」的端到端 semantic-fidelity gate。
2. **本地判別實驗：** 以 committed HEAD 的 `git archive` subtree 執行 **6 個 baseline probes，6/6 重現 false-green/漏檢**（RED）；研究 run 的候選契約原型是**函式層** positive PASS、**19/19 negative mutants** 全部被抓到，並有 owner-authorized lossy projection 正對照。這不是產品整合或 end-to-end 驗收；詳見 §6 與 `file:research/aes-intent-preservation-rca-2026-12-24/evidence/intent-fidelity-harness-result.json:1-465`。
3. **因果邊界：** 原意缺口對 **G-05（寬 write scope）、G-06（CR 指向 AES facade）、G-07（mirror/README 矛盾）、G-12（docs 漂移）、G-15（release gate 僅表面 substance）** 有直接促成／共因；對 runtime 包裝、cache、ZIP EOL、remote readback、receipt EOL 等則是間接／貢獻，不能說「沒有保存原意」單獨造成全部 18 gaps。
4. **反證：** AES 並非沒有意圖／證據能力：r14 的 `sources.json` 存有 32 則歷史 turn 的 text（本次未證明其相對原始 transcript 的 unmodified provenance）；`strict_role` 會阻擋部分 AI-explicit 冒充；`full_scope` 已把 active scope outcome statement/case set 錨定到 `sources.json` REQ；PlanRevision CAS／stale invalidation、grant/lease/fencing、raw digest、CKRS EvidenceSpan 都是真實護欄。缺口主要是**錨定到哪個來源**、**authority 是否被外部驗證**、**原文→REQ 的語義投影是否有損失帳本**，而非整個套件沒有防護。

---

## 2. 原始意圖、本次任務與研究問題

### 2.1 本次 Owner 任務原意

本 SESSION 要求以 RCA 角度研究：「前次『AES 全棧／全內鏈 RCA 後續的完整可執行修復方案』SESSION 所發現的內鏈瑕疵／缺口，是否由目前 AES 全棧內鏈套件在『分析、保存用戶原意』功能上的缺口或瑕疵所導致？」並要求完整報告、升級修補方案、可重現的「研究→審查/檢查/測試→再研究→RCA→修補→驗收」，且全部產物置於 `AES_Workspace`。

### 2.2 前次修復方案 SESSION 的真實 Owner 訊息（非模型自製）

該 rollout 共有 **7** 則 Owner-authored 訊息。本 run 的 evidence file 是核心交付窗口 **03:10–05:10 UTC 的 4-turn 窗口樣本**（去敏 snapshot，非未修改 raw transcript），保存在 `file:research/aes-intent-preservation-rca-2026-12-24/evidence/session_intent_anchors.json:1-58`；窗口外另有 01:11、02:15 兩則前置 RCA 與 09:48 UTC closeout 查核要求（history lane A7）：

- `2026-12-24T03:10:10.386Z`：追問是否要對 AMBP 修補、如何防止類似事件再發。
- `2026-12-24T03:11:59.783Z`：追問是否已有可供新 SESSION 執行的完整解決方案。
- `2026-12-24T03:15:57.045Z`：要求延續前回合研究、依 AES 全棧的「用戶現況、原始意圖、設計/升級原意、需求/痛點、技術選型、目標、要求」等七維度，以「可執行的解決方案」角度產出可解決「全部問題、缺口」並防範再發的「完整可執行方案」，並要求 Goal/PLAN/TASKS、多子代理、JIT/HARNESS/LOOP/動態 DAG。
- `2026-12-24T05:02:03.923Z`：明確收斂「**你只能提出完整可執行方案；若是已經動到 AMBP 或進行新 AMBP 的編製，那必須把成果列為候選並凍結**」。

完整歷史追溯、ordinal 與交付鏈見 `file:research/aes-intent-preservation-rca-2026-12-24/lanes/history-intent-drift/report.md:20-90`。

### 2.3 本次六個研究問題

1. 現行內鏈用什麼實際 code/schema 分析、保存 Owner 原意？
2. 保存的是原文＋可驗 provenance，還是摘要／控制欄位／digest？
3. Owner 原意 → Goal/Plan → REQ/DAG/AC → Oracle/receipt → handoff 的哪一層會失真？
4. 前次 18 gaps 中，哪些可由原意保存缺口直接解釋，哪些不能？
5. 2026-11-01 後的外部研究／官方文件／技術社群有何一致模式與反證？
6. 要用哪些 additive、可回滾、可測試的升級修補，才能建立 fail-closed 的原意保真？

---

## 3. 現況基線與原意流（Intent flow）

### 3.1 本次固定基線

| 元件 | 版本 / 本地 HEAD | 備註 |
|---|---|---|
| AES | `1.0.0`；`1d64a46b44dab13e8d39b055da4b687a591efa10` | doctor v1.0.0 / AMBP `2026.12.23-r14`；後段重查發現其他 active session 造成 4 個 tracked WIP 檔，harness 一律用 `git archive HEAD` 子樹，不 import dirty WIP |
| AES-CKRS | `0.7.0`；`426ca61ab1258d45b0c65bbc0167d47887e9972b` | loop1 tree；plugin-dist runtime 可讀 |
| AES-PA-ASES | `da459e56521005cfeb932fa2b881402e6799a4a2` | Compiler 0.5.0 / FDE 0.4.0 |
| 前次修復方案候選 | `fac3badc…` bundle；`FROZEN_CANDIDATE_FOR_HANDOFF` | 未升格 canonical、未改產品 repo；見 `file:research/aes-inner-chain-remediation-plan-2026-12-24/CANDIDATE-FREEZE.md:1-10` |
| 本地證據界線 | `TEST_ENV_ONLY` / `host_authenticity_verified=false` | 所有 receipt 只作本地結構／執行證據 |

### 3.2 實際 intent flow 與五個斷點

| 階段 | 實際 artifact／code | 保存了什麼 | 缺少什麼（本次 RCA） |
|---|---|---|---|
| A. 攝入 | `AES-PA-ASES/src/pa_ases/oirp_v1.py::ingest_sources`；`sources.json` turns | `id/role/speaker/text`；在 OIRP 回傳 dict 中保留 `text`、計算或接受 sha、locator fallback `turn:<id>` | 外部原文 evidence、真實 timestamp/session locator、sha 重算、append-only 持久 ledger；synthesized 與 Owner explicit 無可驗隔離 |
| B. 判讀→需求 | `AES-PA-ASES/src/pa_ases/compiler.py::_pack01/_pack02`；r14/r15 `sources.json` requirements | 模型寫出的 req `{id,text}`；全部 turn 文字可印在 PACK01 | 每條 REQ 的 verbatim quote/atom、must/must-not/priority loss ledger、ambiguity/open question、Owner vs AI-proposal authority |
| C. Goal/Plan | `AES/src/aes/orchestration.py::validate_goal_card`；`plan_registry.py::bind_goal`；`research_adapter.py::create_request` | 結構欄位、GoalBinding digest、PlanRevision CAS、request/question 文字 | goal 原文持久化與 source binding；question 必須是 Owner anchor 的投影；stale/current revision 與 goal_digest 的實際對照 |
| D. 規格→Oracle/receipt | `full_scope.py::validate_scope_contract/evaluate_execution`；`compiler_v1.py::validate_bundle_v1` | exact case set、raw digest、argv/exit、scope statement equality、reviewer flags | semantic entailment／qualifier preservation；對齊到 Owner 原文而非自寫 requirements；bundle 驗證只證完整性 |
| E. 交接/回歸 | `HANDOFF.md`、`NEW-SESSION-PROMPT.md`、`research_adapter.py::collect_handoff` | 摘要、links、digest、下輪指示 | 自足 `HandoffIntentCapsule`；原文＋active MUST/MUST_NOT＋pending Owner decisions；handoff 的 semantic round-trip 測試 |

---

## 4. 證據與方法

### 4.1 四條證據線與交叉驗證

1. **Code-intent-audit lane（唯讀＋隔離 probe）：** 12 條 findings（CI-01..CI-12），含實際函式呼叫。見 `file:research/aes-intent-preservation-rca-2026-12-24/lanes/code-intent-audit/report.md:1-272`。
2. **History-intent-drift lane：** 以 rollout ordinal 對照 Owner 真正訊息與 r15 sources/PACK/REQ/handoff，找出 F1–F8。見 `file:research/aes-intent-preservation-rca-2026-12-24/lanes/history-intent-drift/report.md:20-220`。
3. **Web-research lane：** 15 筆嚴格晚於 2026-11-01 的來源（10 arXiv／3 LangChain 官方 docs／2 GitHub 技術報告）；1 筆日期不能核實者已排除 UNVERIFIED。見 `file:research/aes-intent-preservation-rca-2026-12-24/lanes/web-research/report.md:1-180`。
4. **Main 本地判別 harness：** 以 `git archive HEAD` 抽取 AES/PA committed subtree 後 import，執行 6 baseline probes + candidate fixture/prototype negative mutants；證據在 `file:research/aes-intent-preservation-rca-2026-12-24/evidence/intent-fidelity-harness-result.json:1-465` 與 `file:research/aes-intent-preservation-rca-2026-12-24/candidate/intent_fidelity_v1.py:1-638`。

### 4.2 證據強度標記

- **VERIFIED-CODE／VERIFIED-PROBE：** 本次直接讀取檔、行並實際呼叫函式；可重跑命令見 §8.5。
- **VERIFIED-PRIMARY-FILE：** 原 rollout、r14/r15 sources、bundle、traceability、closeout 的實際檔案。
- **EXTERNAL-PREPRINT／TECHNICAL-REPORT：** 2026-11-01 後外部來源屬 preprint 或作者自述 technical report，只作失效機制/設計原則的 supporting evidence，不單獨證明 AES root cause。
- **UNVERIFIED / HYPOTHESIS：** 真產品施工、真實安裝環境 post acceptance、後續未讀取的 active session drift、以及不能排除的未知缺口。

---

## 5. 主要發現（Findings）

### F-01 [P0] Authority 不可外部驗證；synthesized 文字可合法升格成 Owner explicit

**主張：** OIRP v1 對 turn 的 `sha256` 只在 caller 未提供時自算；caller 自填只驗 `len==64`，不驗 hex、不重算；附件只要 caller 填 sha/bytes，即使檔案不存在仍不報 missing；CLI `oirp-v1` 不傳 `source_root`。`strict_role` 只檢查 `speaker/origin` 是否含 AI 字樣，無法驗證文字是否真來自 Owner transcript。

**直接證據：**

- `file:AES-PA-ASES/src/pa_ases/oirp_v1.py:35-136`、`file:AES-PA-ASES/src/pa_ases/oirp_v1.py:72-119`；`file:AES-PA-ASES/src/pa_ases/cli.py:421-425`。
- `file:AES-PA-ASES/src/pa_ases/oirp.py:57-88`。
- 實測 B02：合成 `{"id":"O-R15-FORGED","role":"explicit","speaker":"Owner","text":"Owner 明示：只需升級版本號..."}` 經 `ingest_sources` 回 `ok=True, owner_explicit_count=1`，`strict_role` 回 `explicit`；證據 `file:research/aes-intent-preservation-rca-2026-12-24/evidence/intent-fidelity-harness-result.json:14-33`。
- 實際 r15：`O-R15-01/02/03` 被寫入 `file:research/aes-inner-chain-remediation-plan-2026-12-24/handoff/ambp-r15/sources.json:206-221`，PACK01 印成 `file:research/aes-inner-chain-remediation-plan-2026-12-24/handoff/ambp-r15/bundle/packs/01-intent-outcomes.md:146-148`；但該 rollout 7 則 Owner-authored 訊息均無這些文字（`evidence/session_intent_anchors.json` 為 03:10–05:10Z 的 4-turn 窗口；history report F1/F2 覆蓋全 rollout）。

**嚴重度理由：** 這不只是「保存不好」，而是 authority 可被上游錯誤／模型自造內容填補；所有後續 digest gate 都會忠實放大假權威。

### F-02 [P0] 需求沒有 quote-bound intent lineage；保存的是模型摘要與檔案級 source_refs

**主張：** `requirements` 物件只有 `{id,text}`，沒有 `quote`、`atom_ids`、`authority_class`、`modality`、`priority` 或 loss disposition；`requirement_traceability.source_refs` 是自由文字（如 `sources.json O-R15-01/...; deep-rca.md; GOAL.md`），不被 compiler 驗證。`compiler.py` 只將 requirements 線性印成 PACK02，`delta_impact` 只看 requirement IDs。

**直接證據：**

- `file:AES-PA-ASES/src/pa_ases/oirp_v1.py:171-236`（ID only）；`file:AES-PA-ASES/src/pa_ases/compiler.py:65-92`、`file:AES-PA-ASES/src/pa_ases/compiler.py:127-173`。
- r15 16 個 additive REQ 全部用同一組 `sources.json O-R15-01/O-R15-02/O-R15-03`＋報告＋GOAL：`file:research/aes-inner-chain-remediation-plan-2026-12-24/handoff/ambp-r15/traceability-additive.tsv:1-17`。
- 實測 B06：146 requirements 全部僅 `{id,text}`，0 條有 quote/atom 欄；`evidence/intent-fidelity-harness-result.json` 中 `baseline.probes.B06_requirement_quote_binding_absent`。
- History lane F2：r15 35 turns = r14 32 turns（相同）＋3 條 O-R15，當次真正的 Owner prompt 並不在內；`file:research/aes-intent-preservation-rca-2026-12-24/lanes/history-intent-drift/report.md:100-140`。

### F-03 [P0] GoalCard／GoalBinding 只證 digest 完整性，可接受任意相反 objective

**主張：** `validate_goal_card` 只要求 `goal_id/mission_id/objective/acceptance_ref/scope_ref` 非空，以及 `constraints/verification/stop_conditions` 為非空字串 list；它不檢查 objective 是否源自 Owner anchor、不要求 quote/locator。`GoalBinding` 只持久化 `goal_digest/objective_digest` 與 refs，不保存 objective 原文。實測輸入「只升版號、不修內鏈」等明確違反 Owner 要求的目標，仍回合法 canonical digest。

**直接證據：**

- `file:AES/src/aes/orchestration.py:438-450`；`file:AES/src/aes/plan_registry.py:119-149`；`file:AES/src/aes/control_ledger.py:55-68`。
- 實測 B01：`baseline.probes.B01_goalcard_false_green` 回 `ACCEPTED_CONTRADICTORY_OBJECTIVE`；`file:research/aes-intent-preservation-rca-2026-12-24/evidence/intent-fidelity-harness-result.json:5-13`。
- `research_adapter.create_request` 直接保存 caller 提供的 question 與 brief digest，未綁 Owner turn/anchor；`file:AES/src/aes/research_adapter.py:77-151`。code lane CI-08 另證 stale SUPERSEDED revision／任意 goal_digest 可被 handoff 接受。

### F-04 [P1] Semantic delta 缺失：同 ID 的需求文字反轉可逃過 ID-only delta／REVISE 檢查

**主張：** `delta_impact(base, change)` 的 API 沒有 `new_sources` 參數，只依 caller 在 `change` 裡枚舉 `requirement_ids/added_requirements/removed_requirements` 傳播；不比較新舊 requirements 文字或 atoms/qualifiers。實測 base REQ「必須保留完整用戶原意，不得只升版號」改成「可以只升版號，原意與內鏈可不修」，若 caller 只傳 metadata `{"change_reason":"same-id semantic rewrite","new_sources_digest":...}`（沒有枚舉 ID），真實函式回 `requires_recompile=false, changed_requirements=[]`；正對照明確傳 `requirement_ids=["REQ-1"]` 才回 true 並映射 T1/AC-1。`compiler_v1.compile_path_receipt(REVISE, change={})` 亦回 ok=true；沒有自動 semantic diff。

**直接證據：**

- `file:AES-PA-ASES/src/pa_ases/oirp_v1.py:171-236`（ID list 入口）；`file:AES-PA-ASES/src/pa_ases/compiler_v1.py:190-217`；`file:AES-PA-ASES/src/pa_ases/compiler.py:180-260`。
- 實測 B03：`file:research/aes-intent-preservation-rca-2026-12-24/evidence/intent-fidelity-harness-result.json:34-73`。
- 這表示即使下游有 exact case set，只要 requirement ID 被沿用但語意被改寫，API 不會自行從新舊來源發現變更，必須 caller 顯式枚舉 ID 才會 invalidate 受影響 task/AC/Oracle；full_scope 只能比對新 `sources.json` 內的文字，不能證明新文字沒有偏離舊 Owner 原意。此為 caller/contract 層缺口，不是說 `delta_impact` 有接收 new_sources 卻算錯。

### F-05 [P1] Bundle／receipt 驗證是結構完整性，不是意圖保真；model 可重封語意相反的 bundle

**主張：** `validate_bundle_v1` 驗六個成員存在、路徑安全、sha/path 一致、DAG duplicate/unknown dependency/cycle、bundle/content digest；它沒有 Owner-anchor 參數，也不驗 PACK01/02 文字相對 Owner anchor，或 expected/constraints 的語意。B04 將 PACK01 注入「只升級版號即可，不必保留原意」後重算 member sha 與 bundle/content digest，validator 仍回 ok=true。

**直接證據：**

- `file:AES-PA-ASES/src/pa_ases/compiler_v1.py:50-166`；`file:AES-PA-ASES/src/pa_ases/compiler_v1.py:190-217`。
- 實測 B04：`file:research/aes-intent-preservation-rca-2026-12-24/evidence/intent-fidelity-harness-result.json:74-88`。
- 這不否定 digest 防竄改價值，也不是在宣稱 structural validator 應有 semantic bug；它證明「bundle-validation 邊界缺少 ledger-bound semantic gate，完整性 PASS ≠ 原意對齊 PASS」。若 caller 本身就是被授權寫 spec 的模型／agent，重封後結構綠燈不能作 intent-fidelity 證據。

### F-06 [P1] 驗收／review 以 raw digest、exact case set、existence、self-declared flags 為主；沒有端到端 semantic alignment

**主張：** `full_scope.evaluate_execution` 有 raw sha/argv/exit、scope statement exact equality、case set、binding digest，並要求 reviewer raw 與 context 不同；但 `REVIEW` 類型 case 只要求 `review_method/reviewer_receipt_ref` 非空；reviewer `fresh_context/read_only/no_repair/no_terminal` 是 issuer/caller 自填或字串檢查。`jit_v1.validate_verification` 只驗 oracle 64hex/result/fresh；`validate_context_projection` 只驗 source/version/acl/requirements/acceptance/budget 欄位存在／型別。沒有 clause entailment evaluator，也沒有「active atom 全覆蓋」欄位。

**直接證據：**

- `file:AES/src/aes/full_scope.py:729-875`、`file:AES/src/aes/full_scope.py:1160-1227`、`file:AES/src/aes/stages_v1.py:97-108`。
- `file:AES/src/aes/jit_v1.py:305-362`、`file:AES/src/aes/jit_v1.py:425-436`。
- CKRS r5 亦明確把 caller-declared alignment 的能力上限定為 `STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH`：`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/r5_contracts.py:577-634`、`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/r5_contracts.py:921-970`。

### F-07 [P1] 可重用的 quote/EvidenceSpan 能力存在，但未閉合成 intent store／production consumer；部分驗證仍自洽或宣告式

**主張：** CKRS `knowledge_v1` 已有 `EvidenceSpan`（locator/start_line/end_line/quote/sha256）與 raw substring 驗證，但其 `KnowledgeStore` 是 in-memory；同 source_id 重送不同 bytes 會覆寫；CKRS CLI 每次啟動新 store，只寫 receipt。`validate_semantic_ledger` 只驗 count/schema/quote sha 自洽/span 欄位一致，不讀 source volume，242 筆虛構 quote 且 sha 自洽可過 ALLOW；r14 的 21 附件中有 10 個 AI 教程 volume 不在 workspace，OIRP probe 仍回 ok=true/missing=0。`r5_contracts._semantic_axis_r5` 亦接受 caller-declared status，無 excerpt 時仍可 `DECLARED_QUOTE_BOUND`。

**直接證據：**

- 正向：`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py:198-290`（EvidenceSpan、quote-in-raw）；`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/aikd.py:547-559`。
- 缺口：`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py:307-453`、`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py:1035-1165`、`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py:39-44`、`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/r5_contracts.py:577-634`。
- 實測詳見 `file:research/aes-intent-preservation-rca-2026-12-24/lanes/code-intent-audit/report.md:91-155`。

### F-08 [P1] 交接／並行治理把宣告值與摘要當成足夠 evidence；新 SESSION 未必能重建完整 Owner 意圖

**主張：** 前次修復方案交付的 `HANDOFF.md` 是 link-first，`NEW-SESSION-PROMPT.md` 把「只能提出方案」改寫成「你現在要執行正式施工任務，不是再做研究」；r15 source/bundle 完全未收錄 03:15 與 05:02 真正 Owner 訊息；七維度意圖框架在最終方案中大多被 18 gaps/16 REQ 替代。另在 code 層，`LaneMatrix/worktree_isolation_verified`、`read_only`、`actor`、reviewer freshness 是 caller 字串/flag，而非不可繞過的身份或 OS 邊界；`research_adapter` 可接受 stale SUPERSEDED plan 與任意 goal_digest。

**直接證據：**

- `file:research/aes-inner-chain-remediation-plan-2026-12-24/handoff/NEW-SESSION-PROMPT.md:4-18`；`file:research/aes-inner-chain-remediation-plan-2026-12-24/HANDOFF.md:3-9`。
- `file:research/aes-inner-chain-remediation-plan-2026-12-24/handoff/implementation/implementation-blueprint.md:91-176`（舊 E01–E12/CORE 廣 scope 表仍殘留；r3 review 列非阻斷）。
- `file:AES/src/aes/orchestration.py:619-685`；`file:AES/src/aes/orchestrator.py:367-708`；`file:AES/src/aes/plan_registry.py:44-68`、`file:AES/src/aes/plan_registry.py:322-480`。
- 本次 history lane F6/F7 與 code lane CI-08/CI-09 均有 probed 證據：`file:research/aes-intent-preservation-rca-2026-12-24/lanes/history-intent-drift/report.md:120-175`、`file:research/aes-intent-preservation-rca-2026-12-24/lanes/code-intent-audit/report.md:180-230`。

### F-09 [Positive boundary] 現行系統的局部強項，不能被誤寫成「完全沒有保存」

- r14 `sources.json` 確實存有 32 則歷史 turns 的 text 欄位（但無 timestamp/locator/sha，本次未證明它們相對原始 transcript 未被編輯）；PACK01 會逐輪輸出 role/text；`strict_role` 預設不再把缺 role 當 explicit（`file:AES/AMBP/r14/blueprint/01-intent-outcomes.md:1-16`、`file:AES-PA-ASES/src/pa_ases/oirp.py:57-88`）。
- `full_scope.evaluate_execution` 已對 active requirement/outcome statement、case set 與 `sources.json` 做 exact anchoring；`check_scope_preservation` 對 REMOVED/OPTIONALIZED/REVISED 要求 owner authority/CR ref；PlanRevision 有真正 CAS、單一 ACTIVE 與 stale invalidation（`file:AES/src/aes/full_scope.py:576-704`、`file:AES/src/aes/full_scope.py:829-895`、`file:AES/src/aes/plan_registry.py:322-480`）。
- 因此，正確結論是：**下游對「自填 sources.json」已相當嚴謹；尚未解決的是 sources.json 本身的原意權威與語義投影保真，以及 handoff/identity 的端到端閉合。**

---

## 6. 本地判別實驗（Baseline RED → Candidate 函式層 GREEN）

### 6.1 實驗設計

研究 run 建立兩個模組：

- `file:research/aes-intent-preservation-rca-2026-12-24/candidate/intent_fidelity_v1.py:1-638`：候選 `AES_INTENT_FIDELITY_LEDGER` 參考實作；僅在研究 run，不是產品 install。它包含 trusted evidence pin、`CURRENT_OWNER_INTENT_MISSING` coverage check、PRESERVED exact-quote（禁止 quote 外加文字）、drift declaration/owner authority、stronger-obligation 檢查。
- `file:research/aes-intent-preservation-rca-2026-12-24/scripts/run_intent_fidelity_harness.py:1-662`：baseline 以 `git archive HEAD` 抽取 AES/PA committed subtree（避免 concurrent dirty WIP）；candidate harness 做 positive、authorized lossy positive control 與 19 個 exact-error-set mutants。

### 6.2 Baseline 實測（6/6 重現缺口）

| Probe | 現行實際行為（observed） | 候選期望 |
|---|---|---|
| B01 GoalCard 相反 objective | `validate_goal_card` 接受「只升版號、不修內鏈」，回 canonical digest | 要求 ledger digest／projection text 一致，否則 fail |
| B02 OIRP 偽造 Owner explicit | `ingest_sources` 回 ok=true、owner_explicit_count=1；`strict_role` 回 explicit | `INTENT_SOURCE_UNVERIFIED` / `INTENT_AUTHORITY_LAUNDERED` |
| B03 API 無 new_sources 參數 | `delta_impact(base, change)` metadata-only call 回 requires_recompile=false；正對照明確傳 `requirement_ids=["REQ-1"]` 回 true 並映射 T1/AC-1 | 必須由新舊來源自動 semantic delta 並擋 unmapped |
| B04 重封 bundle 注入相反意圖 | `validate_bundle_v1` 重算 digest 後回 ok=true（結構 validator 本無 semantic 參數） | 需在 ledger-bound 外層語意 gate fail；bundle-only validator 只能標 legacy/unbound |
| B05 r15 假 Owner explicit | rollout 共 7 則 Owner-authored 訊息；本 run 證據為 03:10–05:10Z 的 4-turn 窗口；r15 35 turns 加入 O-R15-01..03；0 個 turns 有 locator/sha | 新 gate 不得把 synthesized 當 Owner；缺現行 Owner prompt 回 `CURRENT_OWNER_INTENT_MISSING` |
| B06 需求缺 quote/atom | 146 reqs 全部只有 `{id,text}`；traceability source_refs 為自由文字 | 每 REQ 必須有 quote-bound atom/projection |

來源：`file:research/aes-intent-preservation-rca-2026-12-24/evidence/intent-fidelity-harness-result.json:1-465`；重跑命令見 §8.5。

### 6.3 Candidate 實測（函式層 GREEN / fail-closed）

- Positive fixture：trusted evidence pin 的 verified Owner anchors＋3 個 atoms＋5 個 PRESERVED projections（text 恰為 quote 或其順序串接）＋GoalCard／stop condition＋required current-owner locator coverage → **PASS**。
- Positive control：owner-authorized lossy projection（`owner_authority_ref` 存在、drift code 已聲明）→ **PASS**，證明不是「全部 lossy 都拒絕」。
- **19/19 negative mutants 被 exact error set 抓到**：forged Owner explicit、tampered evidence sha、evidence quote mismatch、quote not verbatim、authority laundering、quote-preserving contradiction、silent paraphrase、silent omission、modality weakened without owner、loss descriptor missing、strengthening undeclared、wrong drift code、Goal objective drift、stale ledger digest、supersedes unknown、same-id semantic delta unmapped、r15 synthesized text 冒充 Owner、forged self-consistent evidence 未被 trusted pin 接受、current Owner prompt coveragemissing。
- 輸出欄位：`baseline.status=RED_FALSE_GREEN_REPRODUCED`、`baseline_vulnerable=6/6`；`candidate.status=GREEN_FAIL_CLOSED_CANDIDATE_FUNCTION_LEVEL`、`positive=true`、`negative_caught=19/19`；`ok=true`；檔案 sha256 `a0312261…`（本次 run 執行輸出；完整 digest 見 harness result）。

### 6.4 重要實驗邊界

- 這是研究 run 的**函式層判別器**，不是把 `intent_fidelity_v1.py` 假裝已編入產品，也不是 handoff round-trip／installed-only E2E／產品 rollout；產品整合須依 §8 的 IC-01..IC-08 在 clean worktree 施工，這些高階驗收仍是 UNVERIFIED／未執行。
- B04 的「重封」由 harness 自己計算正確 digest；不是偽造 digest 繞過，而是故意使用合法完整性流程示範「structural integrity 不能證明 semantic fidelity」。
- B05 的 evidence file 是從實際 rollout 抽出的 03:10–05:10Z **4-turn 窗口樣本**（全 rollout 共 7 則 Owner-authored 訊息），文字已去敏；原始 transcript 原檔仍在 `~/.codex/sessions/2026/12/24/`，本報告不重貼憑證檔路徑。`verbatim_text` 指去敏 snapshot 內文字，非未修改 raw transcript。
- Candidate 的 trusted pin 由 harness/config 傳入，不取自 ledger；這 closes 本次 self-consistent forged evidence mutant，但 production 仍須由 Trusted Ingest/Config 固定 raw rollout hash，不能只把路徑交給 caller。Candidate 的 `semantic_delta` prototype 只比較 requirements text／AC expected／turns／non_goals；atoms／projections diff 留在 production IC-03，不宣稱已於本研究完成。

---

## 7. RCA 根因分析與 18 缺口因果對照

### 7.1 直接原因（Immediate causes）

1. **輸入權威靠 caller 自報：** `role=explicit, speaker=Owner` 是資料欄位，不是由 immutable transcript 驗證；缺 role 甚至降為 inferred 後 ok（`file:AES-PA-ASES/src/pa_ases/oirp_v1.py:59-80`）。
2. **需求投影沒有 source quote/atom：** `requirements` 只有 id/text；source_refs 是自由文字、不被 compiler 解析（`file:AES-PA-ASES/src/pa_ases/compiler.py:65-92`、`file:AES-PA-ASES/src/pa_ases/compiler.py:127-173`）。
3. **Goal/Plan 綁 digest 不綁原意：** GoalBinding 只存 goal_digest/objective_digest；validate_goal_card 接受任意字串（`file:AES/src/aes/orchestration.py:438-450`、`file:AES/src/aes/plan_registry.py:119-149`）。
4. **變更偵測只看 IDs：** semantic text change 不產 affected tasks/cases；REVISE 空 change 也得 ok；無法自動 stale/recompile（`file:AES-PA-ASES/src/pa_ases/oirp_v1.py:171-236`、`file:AES-PA-ASES/src/pa_ases/compiler_v1.py:190-217`）。
5. **驗收只到 structural/exact/raw：** 下游 exact-set 對齊 sources.json，但 sources.json 本身沒有 Owner authority proof；review/CKRS semantic axis 仍是 declared/structural ceiling（`file:AES/src/aes/full_scope.py:729-875`、`file:AES/src/aes/full_scope.py:1160-1227`、`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/r5_contracts.py:921-970`）。

### 7.2 促成因素（Contributing factors）

- **摘要／交接壓力：** 跨 SESSION 壓縮、長任務、link-first handoff 令當前 Owner 原句與 qualifiers 被摘要取代；history lane 量到真正 4 則 Owner 訊息被 35-turn candidate 之外部材料與模型自造 turn 取代。
- **工具信心過度集中於 digest：** canonical digest、bundle digest、receipt digest 在正常情況下高度可靠，容易讓 Main/子代理把「完整性」誤讀成「內容正確／意圖保真」。
- **並行 WIP／時間壓力：** 其他 session 同步改動 child/runtime/cache，促使模型選擇較快的 AES-only 施工與摘要交接；但這不構成免除 gate 的理由。
- **Authority 分類太晚：** r15 才由模型自製 `O-R15` 補丁；Owner 並未指定固定版本、固定 REQ 數／Oracle 數，AI 提案（如版本列車）容易滑進 mandatory expected。
- **無單一視圖：** 舊 E01–E12/CORE 廣 scope 表仍殘留於 implementation blueprint/patch；r3 review 只列非阻斷，因為 review 主要驗結構／可執行契約而非 semantic/authority 一致性。

### 7.3 根因（Root cause）

> **根因：語義來源與投影（semantic provenance and projection）沒有被建模。**
>
> AES 現行資料模型能表達 ownership、scope、結構、digest、權限、執行 identity，但不能表達：
> - 這條 requirement／AC／Goal 的 exact Owner 原文是哪一段？
> - 它是否只被摘要？是否丟失 MUST/MUST_NOT、priority、排除或禁止？
> - 這個推論是 Owner 明示、Owner 委派、歷史權威、模型提案還是 unverified assumption？
> - 原文修訂後，哪些 requirement／task／AC／Oracle／handoff 已被 invalidated？
>
> 因此 once 模型把錯誤摘要寫進 `sources.json`，其後所有 structural/digest gate 都能忠實地護送一個「語義上已變形」的規格到 Oracle、receipt 與 handoff；gate 的綠燈只證明「你寫入的字串與雜湊一致」，不證明「這是你原本的意思」。

### 7.4 五個追問

1. **為何 25-case／full-scope 可綠燈但 child 未真完成？** 因為 Oracle 驗 derived artifacts 與 case execution，不驗 Owner quote 到需求文字之 semantic entailment；結構與執行真實性可同時成立，而意圖已被改寫。
2. **為何寬 scope 可合法吸收 child 工作？** r14 T138–T149/E01–E12 的 write_scope 同時含 AES/PA/CKRS/tests/plugin-dist/release（`file:AES/AMBP/r14/dag.tsv:139-150`）；Owner 全棧意圖未被翻成 machine-checkable ownership atom，故「都在 AES 做」仍可通過 structural plan validation。
3. **為何事實上的 Owner correction（05:02 freeze）沒阻止 r15 把模型 prompt 當 Owner？** r15 sources 沒有真正 Owner 訊息；`O-R15` 被寫成 explicit；lifecycle freeze 只寫外部 closeout，沒有寫入 ledger/REQ authority。結果實務上凍結成功，但無法由 r15 自身證明這個凍結來自 Owner。
4. **為何 reviewer ACCEPT 沒抓到？** r3 修好結構／可執行契約，但 review axes 是固定 12 軸結構欄位、raw digest 與 fresh context 字串；沒有「owner-intent authority/semantic alignment」軸，也未對照實際 transcript。
5. **為何 v0.6/v0.7 曾有真 child 升級？** 那時 child owner 有實際 commit/tag/receipt/runtime 工作；集中化施工滑移發生在特定 v1 週期，故根因是治理／驗收／投影機制共因，不是套件永遠不能升級 child。

### 7.5 與前次 18 gaps 的因果分級（RCA 分析歸因，不是逐 gap 實驗隔離）

**邊界：** 下表是依 code/data/歷史證據做的 analytic attribution，不是用 6 個 probes 逐一隔離 18 個 gaps 的因果效應；它回答「哪些缺口可由原意 authority/projection 缺口直接促成，哪些另有獨立技術 root cause」，不把相關係數冒充實驗證明。

| 因果等級 | Gaps | 判讀 |
|---|---|---|
| **DIRECT / ENABLING**（原意缺口直接促成） | G-05 寬 write_scope；G-06 CR closure 仍指 AES facade；G-07 root/r14 mirror/README 矛盾；G-12 docs 漂移；G-15 release gate 缺四元件 substance | 全棧／owner／freeze 的 Owner 意圖未被保存為 quote-bound atoms；下游只驗結構，故「實作錯位」與「治理 debt」仍可自洽過 gate。 |
| **CONTRIBUTING / INDIRECT**（設計與 acceptance 品質受影響，但直接仍是技術／整合工作） | G-01 PA runtime 不在 plugin；G-02 cache/stale resolver；G-03 CKRS 無 production consumer；G-04 PA CLI 仍用 legacy；G-08 binding 舊路徑/空 HOME PASS；G-09 缺 installed-only E2E；G-13 缺 negative suite；G-14 CEE/JIT/prefab owner 未決；G-16 dirty WIP baseline | 主要是 packaging/consumer/install/negative test/ownership 未實作；原意缺口令「全棧可用」沒有成為 clause-level acceptance，但沒有 intent ledger 不會單獨使 ZIP 少檔或 cache 選舊版。 |
| **INDEPENDENT / TECHNICAL**（不能合理歸因於原意分析保存） | G-10 ZIP extract tree vs source tree／EOL；G-11 child remote refs/readback 未證；G-17 legacy isolation test 與 facade 衝突；G-18 receipt raw hash CRLF/LF 差異 | 這是 deterministic archive、git remote 實測、測試策略、line-ending/hash provenance 技術 bug；需各自技術修補。 |

完整 18-gap 定義見 `file:research/aes-inner-chain-remediation-plan-2026-12-24/deliverable/AES_INNER_CHAIN_REMEDIATION_SOLUTION.md:31-58`。

---

## 8. 升級修補方案（可執行，不新增第四 runtime）

> 完整欄位表、8 個 IC change units、migration/rollback、required cases 見 `file:research/aes-intent-preservation-rca-2026-12-24/deliverable/INTENT_FIDELITY_UPGRADE_PLAN.md:1-213`。此處列 executive blueprint。

### 8.1 採納外部 2026-11-01 後研究／官方／社群證據

完整表與 URL/日期證據見 `file:research/aes-intent-preservation-rca-2026-12-24/lanes/web-research/report.md:45-150`。核心交叉比對：

- **S01 arXiv:2612.14807（2026-12-09）**：intent 應為 versioned first-class artifact，非易失 prompt；與 F-01/F-02 的缺 ledger 對應。
- **S02 arXiv:2612.09551（2026-12-06/12-18）**：1,138 runs；規則即使在 context 中仍被違反，compaction 後升高；支持「保留不等於遵守」與 runtime/independent checker 必要。
- **S03 arXiv:2612.37100、S06 arXiv:2612.36177、S07 arXiv:2612.16085**：prompt map 仍有 8–11% 失準；visible-test verifier 反而選出 spec violation；平均 grounding 92.0% 但 specification coverage 39.4% → 「測試綠燈≠條文滿足」，需 clause-level oracle。
- **S04 arXiv:2612.37939、S08 arXiv:2612.38031、S09 arXiv:2612.17115**：多 session／redraft／clarification 可補回漏失，但會帶來成本、錯誤假設與不一致；投影須帶 loss ledger，不能取代原文。
- **S10 arXiv:2612.36092（2026-12-22）**：29% refusals 帶 typed text，其中 88% 陳述先前未給的新 requirement → 使用者的拒絕/轉向文字必須是 revision event。
- **S11–S13 LangChain docs（2026-11-12/12-22/12-14）**：checkpoint/store 分層、trim/delete/summarize、interrupt 恢復 state；state persistence 不是 requirement provenance。
- **S14 GitHub `Sam-wiz/silent-contract-drift`（2026-11-28 建、12-23 更新）**：自述 stale spec 下 28/29 stale sessions 仍通過既有 project checks；change-timed revalidation 有效（作者 technical report，非 peer-review）。
- **S15 GitHub ReqSeq v0.21.0（2026-12-23）**：versioned requirement/relation/evidence freshness 的 reference implementation；僅專案自述，無獨立評估。

**共同外部結論：** (i) 原文錨點不可變；(ii) 所有摘要/改寫/拆分是 lossy projection；(iii) digest/similarity/visible tests 不是語義蘊涵；(iv) 以 clause-level accepted obligations 與 evidence freshness 做變更觸發重驗；(v) reviewer 必須同時看原文與派生證據；(vi) checkpoint/handoff 要帶 intent version 與決策 provenance。

### 8.2 建議資料與控制面（重用現有 owner）

1. **PA-ASES OIRP v1 是新 intent ledger owner（不是第四 runtime）：** 定義 `IntentAnchor`、`IntentAtom`、`IntentProjection`、`SemanticDelta`；Owner explicit anchor 必須有外部 evidence file sha＋locator＋verbatim quote；AI 提案只能 `AI_PROPOSAL`/`INFERRED`，不得使用 Owner explicit。
2. **AES 只讀 ledger receipt 並在控制面綁定：** GoalCard 新增 `intent_ledger_digest`、`intent_projection_id`；objective 必須精確等於 projection text；PlanRevision/TaskSpec 綁 lineage；ResearchRequest 的 question 必須是 projection 或明示 derived_from＋loss；full_scope scope/oracle/review 綁 ledger digest。
3. **CKRS 重用 EvidenceSpan／semantic_alignment：** 將 PA ledger 的 JSON quote/locator schema 與 CKRS `EvidenceSpan` 對齊，由 CKRS 回傳 declared quote-bound semantic check；`semantic_pass` 不得 structural 強制 true；`NOT_PERFORMED`/`INSUFFICIENT` 保留，不可默認 PASS。
4. **Lossy projection 必須明示：** `PRESERVED` 要含 atom 原 quote；其他 disposition 需 `loss_descriptor`＋semantic review；MUST/MUST_NOT 丟失、反轉、SHOULD 弱化、義務新增或 OMIT/DEFER 需 Owner authority，否則 fail-closed。
5. **SemanticDelta 取代 ID-only 的不足：** 比對 requirements text、AC expected、turns、non_goals、atoms/supersedes；same-ID 文字改寫必導致 recompile 與 affected task/AC closure；unmapped 即拒。
6. **Handoff 必須自足：** `HandoffIntentCapsule` 包含 verified anchors、active MUST/MUST_NOT、pending Owner decisions、candidate frozen state、projection digest；link-only handoff 不合法。
7. **Gate 接線：** `pa_ases oirp-v1 --verify`、`compiler_v1.validate_bundle_v1`、`aes validate_goal_card/plan_registry/full_scope/doctor`、`stages_v1` review admission；任何 legacy artifact 得 `UNVERIFIED_LEGACY`，不得得 `ACCEPTED`/`VERIFIED` 的新 receipt。

### 8.3 檔案級 Change Units（摘要）

| IC | Owner／主檔 | 功能 | 必要回滾 |
|---|---|---|---|
| IC-01 | PA `oirp_v1.py`、`cli.py` | verified anchor ingest、evidence sha/locator/quote、append-only ledger digest | 移除新 validator，legacy 只讀降 ceiling |
| IC-02 | PA `oirp_v1.py`、`compiler_v1.py`、`compiler.py` | atoms、projections、PRESERVED quote、lossy disposition | additive revert；舊 bundle 保持 legacy read |
| IC-03 | PA `oirp_v1.py::delta_impact`、`compiler.py::revise` | semantic delta、same-ID change、unmapped fail | 保留 ID delta 相容但不可新 ACCEPT |
| IC-04 | AES `orchestration.py`、`plan_registry.py`、`research_adapter.py` | Goal/Plan/Request 綁 ledger/projection digest | 新欄位/檢查 additive revert |
| IC-05 | AES `full_scope.py`、`stages_v1.py`、`cli.py` | scope/oracle/review/doctor/handoff intent-fidelity gate | 舊 receipt 僅 viewer；不得降級為 PASS |
| IC-06 | CKRS `knowledge_v1.py`、`r5_contracts.py`（不改 canonical） | quote/EvidenceSpan consumer、semantic axis | adapter revert，不影響既有 evidence CLI |
| IC-07 | PA/AES/CKRS tests＋研究 harness | 6 baseline→required negatives、19 mutants、installed-only E2E、handoff roundtrip、legacy r15 retro-audit | 測試 additive revert，保留舊 exact-set |
| IC-08 | AMBP additive candidate（Owner 授權後）＋handoff docs | `intent_fidelity` REQ/AC/DAG、capsule、migration report；不改 r14/r15 歷史 | 無 Owner 授權即 HOLD/凍結候選，不改歷史 |

### 8.4 驗收策略與優先級

- **P0 立即（候選實作）：** IC-01／02／04／05；先令 B01/B02/B05/B06 不再可 green，legacy r15 只能 `UNVERIFIED_LEGACY`。
- **P1 次階段：** IC-03／06／07；same-ID 語意變更、CKRS quote consumer、完整 negative/E2E/handoff roundtrip。
- **P2／Owner 決策後：** IC-08 additive AMBP candidate 與版本列車；SemVer、是否升格、是否 release 均需 Owner 另決，不把 AI 建議寫成必做原意。
- **成功判準：**
  1. baseline 6 probes 在產品整合後全部改為 named fail（不是以修改 Oracle 變綠）。
  2. candidate positive roundtrip（原文→atoms→REQ/AC/Goal/Plan→handoff→新 SESSION 讀回）PASS。
  3. 19 mutants＋跨 repo installed-only E2E／handoff roundtrip PASS、0 skip（本 run 僅函式層，E2E 尚待產品施工）。
  4. legacy r14/r15 無 evidence 者只可 `UNVERIFIED_LEGACY`，不得覆寫歷史、不得假造 Owner evidence。
  5. fresh review ACCEPT 0 blocking；`TEST_ENV_ONLY`／`host_authenticity_verified=false` 保持。

### 8.5 本次實際執行命令與結果

```powershell
$run = "C:\Projects\Agent_Workspace\AES_Workspace\research\aes-intent-preservation-rca-2026-12-24"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
python -B "$run\scripts\extract_session_intent.py"
python -B "$run\scripts\run_intent_fidelity_harness.py"
```

實測輸出：`baseline_vulnerable=6/6`（`RED_FALSE_GREEN_REPRODUCED`）、`candidate_positive_ok=true`、`candidate_negative_caught=19/19`（`GREEN_FAIL_CLOSED_CANDIDATE_FUNCTION_LEVEL`）、`ok=true`。完整 JSON 與 SHA 在 `file:research/aes-intent-preservation-rca-2026-12-24/evidence/intent-fidelity-harness-result.json:1-465`。

---

## 9. 反證、替代解釋與限制

1. **反證：不是所有 v1 child 升級都失敗。** v0.6.0/v0.7.0 曾有真 child commit/tag/receipt/tests；本次缺口是「原意 authority/projection 未建模」在各 session 的共因，不是套件本質上不能升級 child，也不能把歷史全部說成只有版號。
2. **反證：AES 有真實 strong gates。** exact scope statement equality、case set anchoring、raw sha、PlanRevision CAS/stale invalidation、MISSION terminal binding、CKRS EvidenceSpan/quote-in-raw 都存在；本次報告沒有說套件是空的或所有 PASS 都是假。
3. **Prompt ambiguity：** 03:15 原文同時說「研究任務」與「可執行方案」，可被解讀成研究方案或執行方案；05:02 Owner 才明確 freeze。這部分應歸因 prompt 時序模糊，不能全部責怪套件；前次 SESSION 在 05:02 後也確實凍結候選、未升格產品。
4. **模型執行錯誤與套件缺口共因：** 直接把 Main 給子代理的任務 prompt 寫成 `speaker=Owner, explicit`、漏收真 prompt、把「建議」版本寫入 mandatory DAG/AC，都是模型／流程錯誤；但它們能一路通過 compiler/validate/review，才是套件可歸責的缺口。
5. **18 gaps 不能全部吸收到原意問題。** runtime packaging/cache/EOL/remote receipt 等各自有獨立技術 root cause；本研究只把直接／貢獻關係寫清楚，未強行單因化。
6. **外部研究多為 preprint／作者 technical report。** 15 筆雖嚴格晚於 2026-11-01，仍非 peer-review 共識或 AES 本地效果證明；其百分比不能直接外推至 AES。UNVERIFIED 的 GitHub Docs 頁已排除。
7. **本次未做產品施工。** 沒改 AES/CKRS/PA repo、AMBP、tag/ZIP/receipts；候選原型只在研究 run 執行。真產品 post acceptance、installed-only E2E、owner 升格、remote publication 全屬 UNVERIFIED／待授權。
8. **尚未證明所有未知缺口。** 本研究對已讀 r14/r15、loop1 code、rollout 與 15 外部來源做交叉驗證；不能宣稱宇宙中沒有其他未列缺口。`full_scope` exact-set 只覆蓋被建模的 cases；Open question 需在 Candidate gate 中成為 `UNVERIFIED/HOLD`，不以沉默通過。
9. **r14 的 32 turns 只是 stored JSON text。** 它們缺 timestamp/locator/sha，本次未證明與原始 transcript 逐字一致；不能稱為已證「原文保存」。本 run 的 4-turn evidence snapshot 也明確是已去敏窗口樣本（全 rollout 7 則 Owner-authored），不是 raw transcript，且其 trusted pin 僅為研究 harness/config 邊界，`host_authenticity_verified=false`。
10. **並行 drift 與 pinned import。** 初始檢查 AES tracked clean，後段重查出現 4 個 tracked WIP 修改（其他 active session 造成）；本 harness 不 import 這些 WIP，而是每次以 `git archive HEAD` 抽取 AES/PA committed subtree。真產品施工仍須新 clean baseline＋preflight READY，不可把本研究 pinned probe 當產品 post acceptance。

---

## 10. 結論與建議

**最終裁決：**

> AES 全棧全內鏈套件確實存在「分析、保存用戶原意」缺口，且是前次內鏈問題的直接上游共因之一；最決定性的證據不是抽象的「沒有文件」，而是 **(1) 無 evidence 的模型 prompt 被標成 Owner explicit 並被編譯；(2) 真正 Owner prompt 沒有進 r15 ledger；(3) REQ 只有 `{id,text}` 而無 quote/loss；GoalCard 接受相反 objective；(4) ID-only delta 與 structural bundle/review gate 不能辨識語義反轉；(5) handoff/lifecycle 把摘要與 declared flags 當足夠證據。**
>
> 但這不是全部 18 gaps 的唯一原因；`full_scope`、PlanRevision、raw upload、CKRS EvidenceSpan 等已有真實價值。正確修補方向不是再造第四 runtime，而是在 PA OIRP 加入 **verified verbatim intent anchor + obligation atoms + lossy projection ledger + semantic delta**，由 AES 控制面綁 ledger digest，CKRS reuse quote-bound evidence，並以本次 6 baseline／19 mutant plus 產品級 E2E 作 required acceptance。

**建議 Owner 順序：**

1. 接受本 RCA 並凍結 `candidate/intent_fidelity_v1.py` 為研究候選，不以研究原型冒充產品。
2. 另開 Owner 授權、clean worktree，依 IC-01..07 實作 PA/AES/CKRS；先讓 legacy r15 得 `UNVERIFIED_LEGACY`，勿假造回填 Owner evidence。
3. 以 IC-08 additive AMBP candidate 收斂 REQs/ACs；任何版本、升格、release 均由 Owner 決策，無 grant 保留 sealed HOLD。
4. fresh adversarial review＋installed-only E2E＋rollback/LKG drill 後，才考慮升格主用；在此之前一切 claim 限 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。

---

## 11. 證據索引與可重跑入口

| 證據 | 內容 / locator |
|---|---|
| 原意抽樣證據 | `file:research/aes-intent-preservation-rca-2026-12-24/evidence/session_intent_anchors.json:1-58`（03:10–05:10Z 的 4-turn 去敏窗口樣本；全 rollout 7 則 Owner-authored） |
| Harness 原始結果 | `file:research/aes-intent-preservation-rca-2026-12-24/evidence/intent-fidelity-harness-result.json:1-465`（B01–B06、19 mutants、two positive controls、pinned HEAD import） |
| 候選契約原型 | `file:research/aes-intent-preservation-rca-2026-12-24/candidate/intent_fidelity_v1.py:1-638` |
| Harness 原始碼 | `file:research/aes-intent-preservation-rca-2026-12-24/scripts/run_intent_fidelity_harness.py:1-662` |
| Session 抽取器 | `file:research/aes-intent-preservation-rca-2026-12-24/scripts/extract_session_intent.py:1-117` |
| Code lane 完整報告 | `file:research/aes-intent-preservation-rca-2026-12-24/lanes/code-intent-audit/report.md:1-272`（CI-01..CI-12） |
| History lane 完整報告 | `file:research/aes-intent-preservation-rca-2026-12-24/lanes/history-intent-drift/report.md:1-389`（F1–F8、C0–C8、IP-R01..14） |
| Web lane 完整報告 | `file:research/aes-intent-preservation-rca-2026-12-24/lanes/web-research/report.md:1-200`（S01–S15、日期證據） |
| 升級修補方案完整版 | `file:research/aes-intent-preservation-rca-2026-12-24/deliverable/INTENT_FIDELITY_UPGRADE_PLAN.md:1-213` |
| 缺口 register | `file:research/aes-intent-preservation-rca-2026-12-24/deliverable/intent-gap-register.json:1-134` |
| 前次修復方案 | `file:research/aes-inner-chain-remediation-plan-2026-12-24/deliverable/AES_INNER_CHAIN_REMEDIATION_SOLUTION.md:1-200`；`file:research/aes-inner-chain-remediation-plan-2026-12-24/CANDIDATE-FREEZE.md:1-10` |
| 前次 r15 假 explicit | `file:research/aes-inner-chain-remediation-plan-2026-12-24/handoff/ambp-r15/sources.json:206-221`；`file:research/aes-inner-chain-remediation-plan-2026-12-24/handoff/ambp-r15/bundle/packs/01-intent-outcomes.md:146-148` |
| 現行關鍵 code | `file:AES/src/aes/orchestration.py:438-450`；`file:AES/src/aes/full_scope.py:829-895`；`file:AES/src/aes/full_scope.py:1160-1227`；`file:AES-PA-ASES/src/pa_ases/oirp_v1.py:35-136`；`file:AES-PA-ASES/src/pa_ases/oirp_v1.py:171-236`；`file:AES-PA-ASES/src/pa_ases/compiler_v1.py:50-166`；`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py:198-290`；`file:AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/r5_contracts.py:577-634` |
| 研究 goal/plan/dag | `file:research/aes-intent-preservation-rca-2026-12-24/GOAL.md:1-33`；`file:research/aes-intent-preservation-rca-2026-12-24/PLAN.md:1-37`；`file:research/aes-intent-preservation-rca-2026-12-24/TASKS.md:1-10`；`file:research/aes-intent-preservation-rca-2026-12-24/DAG.tsv:1-9` |

> **最終一句：** 這次 RCA 指認的不是「AES 沒有保存任何文字」，而是 **AES 尚不能機械證明它保存並交付的是 Owner 的原意，而非模型對原意的摘要**；先修 authority anchor、quote-bound projection、semantic delta 與 capsule handoff，才能防止同類內鏈缺口再以全綠 receipt 重演。
