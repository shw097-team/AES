# JIT 工程收斂增補報告｜Dynamic Harness × Runtime Feedback Loop × Stopping Rules

**研究窗口**：2026-11-01 至 2026-12-26（含端點）  
**基準**：AES 1.1.2 / AMBP r20 / HEAD `037a561499bea62a4024773ab6c2d337cf3d64bd`；CKRS 0.9.0；PA Compiler 0.6.1 / FDE 0.5.1。  
**證據索引**：`lanes/J1-dynamic-harness/sources.json`（21 筆）、`lanes/J2-runtime-feedback/sources.json`（23 筆）、`lanes/J3-stopping-rules/sources.json`（34 筆）；聚合精簡索引 `deliverables/JIT_SOURCES.json`。  
**狀態**：`RESEARCH_AND_PLANNING_ONLY` / `TEST_ENV_ONLY`。**研究交付後即停，不自動展開施工；不新增 runtime、scheduler、daemon、registry 或第四插件。**

## 0. 總結裁決

1. **Dynamic Harness 的本質是模型外的可執行 Policy Enforcement Point，不是更長的 prompt。** 每次 task/step 由政策編譯一份封閉的 `RuntimePolicyEnvelope`，把 schema、允許工具/能力、參數/資源/目的地範圍、委派上限、egress 與預算 digest 綁進 ticket/grant；只向模型暴露該 effective surface，任何未列出的 tool call 在宿主副作用前 fail-closed。無可強制 hook 的宿主必須標 `HOST_NOT_ENFORCEABLE`，不能計為已收斂。
2. **Runtime Feedback Loop 的本質是 deterministic receipt-first 的短閉環。** 每個 action/output 立即跑 schema/parse/compile/unit/property/path/digest/postcondition 等輕量檢查；數值任務先有顯式 `ConstraintSpec + ResidualReceipt`。LLM judge 只排序下一步 deterministic check，永不單獨判 PASS；LLM 生成的 test-fail 先入 `PROPOSED` 隔離，經乾淨沙箱重現、獨立 oracle 交叉驗證、最小化後才可升 blocking。
3. **Stopping Rules 的本質是雙軌終止：成功判決與停機判決分離。** 只有 outcome predicate + 新鮮 acceptance receipt 可判 `ACCEPTED`；預算、無進展、family 重現、effect `UNKNOWN`、人工升級只能是 `STOPPED_* / ESCALATED_* / DEGRADED_PARTIAL / BLOCKED`，永不順手變成完成。預算在動作前原子預留/扣款，政策開跑前封存，agent 不可改。
4. **AES 目前三項皆為 PARTIAL，核心缺口不是缺概念，而是缺 runtime 接線。** 已有 ticket/grant/lease、RoundGuard、effects UNKNOWN、capability routing、CKRS JIT、PA budget 骨架；缺的是 per-step envelope/allowlist/host gate、post-result/post-tool feedback receipt、統一 mission budget/stop decision/family/escalation/UNKNOWN-before-accept。對應 three WPs 只做 additive contract/接線，不更動 r14–r20 歷史 bytes。
5. **三項增補工作包已併入 G0–G4 映射**：`WP-JH-01`（Dynamic Harness）→ G0/G2/G4；`WP-JF-01`（Runtime Feedback Loop）→ G0/G1/G2/G4；`WP-JS-01`（Stopping Rules）→ G0/G2/G3/G4。研究到此交付即停止，任何 repo/runtime 修改需新的 Owner CR/grant。

## 1. Dynamic Harness／動態約束邊界

### 1.1 高信心裁決

| 裁決 | 窗口內證據與交叉比對 | 反證／邊界 | AES 對應 |
|---|---|---|---|
| **DH-1 權限必須在模型外、副作用前 fail-closed** | CSA（2026-11-23）明言只寫在 system prompt 的限制不是邊界；AgenticRei（12-02）在 agent 與工具間放治理層；OWASP MCP Security（12-10/25）要求宿主 pre-execution hook，失敗/逾時即 block。[J1 S07/S02/S21] | OpenAI Agents SDK 預設 parallel guardrails 在 tripwire 前已可執行工具；只有 blocking/tool guardrail 才守住副作用。Defender Audit 模式只記錄不阻擋。[S17/S10] | 新增 `HostActionGateV1`，接在既有所屬 host adapter 的 pre-tool 點；`DENY_HOST_UNENFORCEABLE` 不得算 closure。 |
| **DH-2 動態 schema = 可執行驗證 + 完整定義釘選** | EvoX（11-11）在 runtime 拒絕不可執行 tool call；LangChain structured output（12-15）驗證後才進 state；OpenAI SDK（12-14）strict object schema；OWASP 要求 `additionalProperties:false` 並 pin `inputSchema/outputSchema/annotations` 完整定義。[S01/S13/S16/S21] | Schema hash 只偵測 metadata 變更，不偵測未變 schema 背後的 server code/behavior 變更；形狀正確不保證任務事實。[S21/S13] | `ToolContractManifestV1`：schema、executable/source hash、version、auth binding；呼叫前驗參數、回傳後驗輸出；變更需新 policy revision。 |
| **DH-3 每回合由政策編譯 effective surface** | LangChain middleware（12-11）在 model call 前過濾 tools；OpenAI tool search 只載入必要子集；MCP（12-21）支援 construction/per-run tool filter；EvoX context 列可用 tool interface。[S12/S16/S18/S01] | Tool search 只省 token 不授權；MCP name filter 粗於參數/資源級授權；LangChain PII middleware 不檢查 tool arguments。[S16/S18/S15] | `EffectiveSurfaceCompilerV1`：allowed tools/capabilities/skills+hashes/prompt fragments；未列出 tool call 宿主直接拒。 |
| **DH-4 Least privilege 細到每次 action** | AgenticRei 每次 tool call 看 agent 屬性、tool 能力、operational context；Entra Agent ID（11 月）要求專用身份、JIT/time-limited entitlement、每 call 驗下游授權；OWASP 要求 per-tool least privilege/scoped credentials；SnapClaw step-specific permission。[S02/S08/S21/S03] | Entra 是架構指引；SnapClaw replan 有延遲成本；`granted/authorized/needed/exercised` 不可混為一談，評測需看 exercised actions。[S08/S03/S05] | `ActionScopeV1`：`(tool_id, operation, resource_glob, argument_predicates, destination_allowlist, max_calls, expiry)`；每次 action 綁 digest + exercised receipt。 |
| **DH-5 委派必須衰減，tool output 不可擴權** | CSA mandate 不得超過 sponsor、不可轉讓、深度限制；AuthDiff（12-18）定義 authorization drift，tool results/untrusted content 不構成 grant；11 模型全見 drift。[S07/S04] | AuthDiff online guard 在某模型降 86.9% drift 而非歸零；CSA 是治理分析。[S04/S07] | `AttenuatingDelegationGrantV1`：tools/capabilities/write_scope/expiry 皆為父集合子集，depth+1≤max；tool result 只可產生 policy change request。 |
| **DH-6 Sandbox/egress 在 sandbox 外 default-deny** | Microsoft Foundry（12-06）在 sandbox 外執行 network egress；OWASP 要求 host allowlist、每 redirect hop 檢查、以解析後 IP 判、瀏覽器工具走 egress proxy/firewall。[S09/S21] | Foundry 只影響 hosted agents/Copilot harness；Azure Policy propagation 30–60 分鐘；Audit 不阻擋。[S09/S11/S10] | `EgressAndSandboxPolicyV1`：scheme/host/port/path/method/redirect_policy；以 resolved IP 拒 metadata/private/link-local；只有 `ENFORCED` 算 closure。 |
| **DH-7 動態能力路由是封閉世界，但 STRUCTURAL_PASS ≠ HOST_ENFORCED** | AES `capability_routing` 已 14 能力 exact-set；EvoX 分 model-facing guidance 與 deterministic runtime control；AgenticRei 用獨立 policy engine；LangChain 有 call/tool 限額與 early termination。[本地 + J1 S01/S02/S15] | 現行 AES routing 是離線 verifier，不阻止呼叫；SnapClaw 顯示 runtime replan 成本。[J4] | `CapabilityBrokerV1`：structured trigger basis、issuer/grant 簽 capability、短效 token + max_calls/expiry/scope digest；UI/release 分開 `HOST_ENFORCED` 與 `STRUCTURAL_PASS_ONLY`。 |
| **DH-8 Policy-as-code 可編譯、不可變、單調、版本生效** | AgenticRei deterministic policy reasoner + justification；SnapClaw 靜態驗證後編譯 immutable runtime plan；Azure Policy Audit/Deny；AuthDiff 對照 initial policy/trusted grants。[S02/S03/S11/S04] | Refusal Loop（12-01）顯示 gate 回傳 permitted value 可把 policy error 帶進下一輪；政策候選污染是攻擊面。[S06] | `PolicyBundleV1`：schema 驗證、canonical compile、issuer 單調版本、plan revision 生效；拒絕回饋只用固定 reason code，不洩漏 admitted value。 |

### 1.2 AES 本地現況（J4 精確定位）

- **EXISTS**：`AES/src/aes/orchestrator.py` ticket/grant/lease/verify-grant（task/lane/write_scope/expiry/fencing fail-closed）；`AES/src/aes/capability_routing.py` 14 能力 exact-set 與 raw+consumer receipt；`AES/src/aes/jit_v1.py` 7 duty exact-set；`AES/src/aes/purpose.py` governance route。
- **PARTIAL**：`AES/src/aes/host_v1.py:85-112` host matrix 只標 observed/unknown；`orchestration.py:943-993 route_mode` 是純決策且 `orchestrator.activate` 不消費；`capability_routing` 與 `jit_v1` 多為離線稽核，無決策 digest 被 ticket/grant 消費。
- **ABSENT**：ticket/grant 無 `allowed_tools/allowed_skills/tool_schema_digest/policy_digest`；無 runtime tool/skill allowlist；無 per-call `(tool, params, resource)` 授權；`AES/core/contracts` 無 harness policy schema；PA strict 只 `verify-grant`，不呼叫 AES effect begin/complete/unknown，兩帳分離。

### 1.3 增補契約與驗收

`RuntimePolicyEnvelopeV1` → `Ticket/Grant` → `EffectiveSurface` → `ActionRequest` → `DecisionReceipt` → `ResultReceipt`，任何一環缺 digest 或指舊 revision 即 fail-closed。`WP-JH-01` 驗收：

- out-of-envelope tool/argument/path/destination → 0 side effects + decision receipt；
- child 工具/能力/write root/expiry/depth 任一超父 → 拒；tool output 擴權 → 拒；
- tamper policy/schema digest、stale policy、unknown tool、hook timeout/crash → DENY；
- `effective_surface_digest` 對同一輸入 canonical 相同；`HOST_NOT_ENFORCEABLE` 永不計 closure。

## 2. Runtime Feedback Loop／即時閉環與回饋

### 2.1 高信心裁決

| 裁決 | 窗口內證據與交叉比對 | 反證／邊界 | AES 對應 |
|---|---|---|---|
| **FL-1 PASS 只由可重算 deterministic receipt 產生；LLM judge 只排序** | Google Cloud（窗口內）37 個自測 PASS 有 27 個敗於 secret key；自稱 304 corner cases 實際日誌 37；keyless AI judges 只抓約 5% bugs、半數 finding 誤報；VeriBRT 把 deterministic evidence 用於重生，uncertain 僅 ranking。[J2 S01/S04/S08] | CodeVerifier（9B）可低成本排序 residual errors，約等於 8 extra tests，但它是 ranker 不是 oracle；high-effort reviewer 亦接受 41% wrong patches。[S13/S22] | `RuntimeFeedbackEnvelopeV1.verdict` 只認 deterministic checks + attestation；judge 永遠 `advisory[]`。 |
| **FL-2 LLM generated test-fail 先 PROPOSED 隔離，curation 後才 blocking** | 742 tasks：test-pass 聚合後多可靠，但 most test-fail feedback 在每模型/每 test type 都不可靠；LLM judge 接受者仍多不可靠。TCG 用 syntax+execution cross-validation 後 Pass@1 +6.63%～25.59%。[J2 S06/S07] | 不能反推 generated tests 無用：curation 後有效，Google 把 surviving mutants 轉 repair list 令 held-out gaps −14%。但 curation 需獨立 oracle，不能同模型自判。[S01/S02] | `RepairTicketV1`：`PROPOSED→CONFIRMED` 需 clean sandbox N/N 重現、independent oracle digest、minimized counterexample。 |
| **FL-3 數值/約束任務必有 ConstraintSpec + ResidualReceipt** | SWE-Quant 200 tasks、26,847 executable tests；最強模型 <60%，72% 失敗是 silent quantitative/regression violations（一般 SE 9.7%）。QuantLib spec properties 最少偏差批次旗標 37/126（29.4%）真缺陷；live audit 30 findings、17 上游修補。[J2 S09/S11] | QuantLib pooled 53.6% 是上採樣上界；PBT 不是 proof；CAMPS residual bound 對病態條件數失效。[S09/S10/S19] | `ConstraintSpecV1` 明列 bounds/units/absolute/relative/ULP tolerance/finite NaN/守恆/單調；缺 tolerance 或 NaN/Inf 未處理 → `INSUFFICIENT`。 |
| **FL-4 一次成功 ≠ closure：target + prior regression ratchet** | PCRR 67 partial-success states，完整 recovery@1 僅 11.9%～23.9%；Google Ratchet 只封鎖新破壞或消失的 prior-passing 項，Zero-Mock AST 擋新增 mock/stub。[J2 S12/S02] | Ratchet 綁修改前 known-passing baseline digest；Zero-Mock 只套新增 verification tests/gate scripts，合法 doubles 用 allowlist。 | `PARTIAL_SUCCESS_REGRESSION`：target PASS 但 prior regression FAIL；新增未允許 mock/stub、刪/skip 舊測 → BLOCKED。 |
| **FL-5 執行與回饋閘門 fail-closed，但狀態可終止** | Codex sandbox `(deny default)`、network 預設關；Gate 崩潰研究 4 個 subprocess harness 60/60 在 hook crash 後仍允許寫入；CallDiff malformed/duplicate-key 10/12 fail-open；2,639 hooks 422（16%）fail-open-prone。[J2 S03/S15–S17/S20] | Blanket fail-closed 造成零核准；正解是副作用 DENY/ABSTAIN，帶 reason、owner route、deadline，不能無限等或靜默 PASS。[S21] | total parser/deny-default sandbox；validator crash/timeout/unknown/partial token → `BLOCKED|INSUFFICIENT|ESCALATED`，永不 PASS。 |
| **FL-6 修補迴圈有界並按 family 斷路** | Google repair 最多 2 cycles，held-out gaps −14%；同模型一錯後再問 20.8% vs 問人 51.1%，三錯後 7.4% vs 55.9%。[J2 S01/S02/S14] | `2` 是對齊窗口實驗的 AES 政策，不是普世最佳；只有新 oracle/不同模型族/縮小 counterexample 才可新 attempt。 | 同 family 第 3 次無新證據 patch 拒絕；第 2 次 blocking 觸發 RCA/strategy change/escalation。 |
| **FL-7 Mutation/differential fuzz 只作探索回饋** | Google held-out mutants；α-Smith workflow fuzzing 100% precision vs 26% baseline、108 bugs；DiffScope container/syscall boundary 9,974 determinate outcomes，command-text F1≤0.08。[J2 S02/S18/S19] | 外部效果量不可當 AES 預期；campaign finding 先最小化/重現/curate，才升 deterministic regression/blocker。 | `ReturnFeedback` 先 `PROPOSED`；curated mutation/differential campaign 有 wall/tool/attempt cap。 |

### 2.2 AES 本地現況

- `orchestrator.record_result`（`:831-911`）收到非空 object 即記 `RESULT_RECORDED`；不驗 ticket 的 `expected_output_schema="AES_TASK_RESULT_V1"`、不驗 artifact/evidence、不產生 feedback。
- 無 post-tool hook/event；`verify_accept` TASK/PHASE 不更新 `task_results`，失敗只 raise，無可消費 feedback。
- CKRS `jit-advance`（`jit.py:306-473`）`--artifact` 驗存在/hash，但 `--evidence-ref` 只存字串；`O8 DONE` 不強制 canonical report/report-audit；O4 gap 回 O1b/O3b 有迴圈但無跨層 feedback 寫入 AES。
- `r5_contracts` 有 evidence axes/claims 但 `jit-advance` 不呼叫；`prefab_v1`/`jit_v1` verification 未接任務票/驗收。

### 2.3 增補契約與驗收

`RuntimeFeedbackEnvelopeV1` 每次 action/output 同步寫 immutable sidecar：execution digest、stdout/stderr digest、artifact manifest digest、checks[]（PASS/FAIL/INSUFFICIENT/NOT_RUN）、verdict、verdict_reason、validator attestation、advisory_judge[]。`RepairTicketV1` 只 `CONFIRMED` 可 blocking；`ConstraintSpecV1`/`ResidualReceiptV1` 明確 expected/observed/residual/threshold。`WP-JF-01` 驗收：

- malformed/duplicate key/unknown field/missing digest/NaN/Inf/timeout/crash/missing attestation → 永不 PASS；judge-only 0 次 PASS；
- generated test-fail 100% 留 `PROPOSED/INSUFFICIENT` 直到 clean reproduce + independent oracle；CONFIRMED ticket 必帶 N/N 與 oracle digest；
- target PASS + 舊 regression FAIL → `PARTIAL_SUCCESS_REGRESSION`；刪/skip 舊測或新增未允許 mock/stub → `BLOCKED`；
- 每張 feedback 有 deterministic next_action、evidence digest、bounded bytes；下一個 ticket 消費 feedback_ref；不新增 runtime/scheduler。

## 3. Stopping Rules／強制停機規則

### 3.1 高信心裁決

| 裁決 | 窗口內證據與交叉比對 | 反證／邊界 | AES 對應 |
|---|---|---|---|
| **SR-1 成敗雙軌：ACCEPTED 只由 outcome gate 判；停機控制器只判不得再自動跑** | LoopStop 被拒回合只作 settling，不證明正確；驗證迴圈局部安全不保證 DAG 全局；官方骨架分「達目標」與 caps/escalation；OpenAI Control Room 在 inference layer fail-closed；best-of-one/逐次偷看顯示接受判決需獨立校正。[J3 S01/S02/S25/S28/S07] | 過早停放棄修復，固定輪數又浪費 compute；一輪+多驗證不等於正確。[S01/S02/S06] | `AES_STOP_DECISION_V1` 與 `acceptance_digest` 分欄；其他 verdict acceptance_digest=null；`ACCEPTED` 必附 outcome predicate receipt。 |
| **SR-2 複合硬預算、動作前原子預留/扣款** | AWS iteration cap/timeout/error 分類/human path；MeterRouter 金錢上限仍會 rarely exceed；Budget-Conditioned Scheduling 證明保留不足時要終止；Control Room 授權快取可延遲停止 35 秒。[J3 S25/S15/S24/S28] | Budget cap 不是 liveness 保證；敵意 delegation 可吊高門檻，需 stagnation stop/perturbation；3–5 輪、token、金額、35 秒皆非 AES 常數。[S03] | 每 mission 同時設 max_steps/tool_calls/tokens/wall/cost/rounds/attempts；wrap-up reserve；每步前 reservation/settle；未知 token/cost = null，不補 0。 |
| **SR-3 無進展以正規化 state—action—result 指紋，停機只路由** | LoopRoute 以 recurring state-action pairs；LoopStop 以 rejected=zero-update；TokenEconomizer stuck 時只給不同短註記，再 stuck 交人工；formal termination 以 ranking function/certificate。[J3 S05/S01/S27/S21/S22] | Quality-blind detector 不能判品質方向；early abort 在敵意 URL 留 5–20% residual；N=2/3 最優性無普遍證據。[S01/S03] | signature 含 state/action/result/verifier/family digest（排 timestamp/temp）；達 N 次先 `SWITCH_STRATEGY`，策略額度盡才 `STOPPED_NO_PROGRESS`；N 入 policy digest。 |
| **SR-4 同 family 第 2 次 blocking → 換策略/RCA/人工，禁止同拼法第三次** | TokenEconomizer 再 stuck 通知開發者；GPT-4o 一錯後同模型 20.8% vs 人 51.1%，三錯後 7.4% vs 55.9%；self-reinforcing safety failure 需來源隔離；self-correcting SQL 明言 not simply retry。[J3 S27/S10/S11/S34] | 人非必勝；有些成功需換姿勢，支持的是換策略/證據而非禁所有 retry；2 是 AES 政策常數。[S10/S34] | family_id 是規則/不變量/機制，不是錯誤字串 hash；round/strategy/RCA/independent verdict 進 stop receipt；第 3 次同實例 patch 拒絕。 |
| **SR-5 Effect 安全先於重試：UNKNOWN 不得重送或算成功** | Datadog 生產事故：runtime/queue/workflow/client 都會重送已成功動作；outcome-unknown 不可猜，重用 operation ID，權威 owner 確認；agent 重複動作 90% 自報成功。AppWorld 145/200 部分執行，30/143 harmful recovery，2/3 重複 effect；repeated-call 只抓 41% all harm。[J3 S26/S08] | 模型自供 idempotency ID 無效；內容 hash 單獨會誤合/誤殺；無穩定 ID/冪等 owner 的協調層只能偵測不能防；post-hoc readback 有可觀察性/最終於一致性成本。[S08/S09/S18/S31] | `effect_id` 穩定 logical ID；UNKNOWN 只可 `RECONCILE|HUMAN`；權威 APPLIED 且其他 predicate 全過才 ACCEPTED；NOT_APPLIED + 預算可一次重試；逾期人工。 |
| **SR-6 Human escalation 是風險條件式狀態，不是信心純量** | BankGateBench 可執行升級規則；最強模型仍漏 26.7% 應核准、過度升級 25.5% 可自動；confidence-gated 污染令 selective risk 升約 4 倍；Elastic SOC auto-close 只在五項合取全真、且 auto-closed 不成後續歷史；不可逆 containment 要 human 核准再 readback。[J3 S14/S12/S29/S30] | Confidence 在窄帶有用，問題是當唯一充分條件；人審瓶頸且 43% 自述不確定/45% 試題正確；一律升級浪費。[S15/S29/S32/S23] | auto-accept 合取條件：低不可逆、非保護、可逆、證據新鮮、verifier pass、風險低於 floor、無 UNKNOWN、成本內；監控 selective risk/false accept/false reject/over-escalation/review load。 |
| **SR-7 ε/fixed-point 只限有數學定義 residual 的迭代子系統，不外推任務完成** | CAMPS root solver 回報成功滿足 tolerance 的 backward-error bound；DEQ-Stereo adaptive termination 是 specific domain；RAINFALL 以 ranking function+symbolic verifier 接受的是 certificate；belief-delta 降 over-iteration 但仍需 independent NLI audit、hallucination 未歸零。[J3 S19/S20/S22/S06] | Residual bound 在病態條件數失效；quality-blind settling 不能判品質；語義任務通用 ε 定理為 NO_MATCH。[S19/S01] | iteration domain 登錄 metric_type=residual/belief_delta/state_signature/outcome_margin、epsilon/min_delta/certificate_verifier；無數學定義 → 不可用 ε，只可走 outcome+stagnation+family。 |
| **SR-8 Graceful degrade 要交誠實部分成果+缺口+resume cursor，永不標 ACCEPTED** | COGLOAD-B 過載只有 37% 有效且無 run 宣告省略；HAP 加 omissions 後有效輸出/明示遺漏升 87%，但只保 40% 任務；checkpoint-resume 救回 92% 原始批次；無 tool state snapshot 恢復多耗 22–25% tokens。[J3 S16/S17] | 人知道缺什麼不等於任務近乎完成；若進度只在對話或未持久化權威 state，快照不足；readback 不符就要失敗。[S30/S31] | `DEGRADED_PARTIAL` 必列 artifact digest、completed/omitted、critical invariant 狀態、resume cursor、不可自動續跑原因；保護 invariant 不保或列不出缺口 → BLOCKED/ESCALATED。 |

### 3.2 AES 本地現況

- **EXISTS**：`round_guard.py:213-420` `max_rounds` 1..3、deadline、terminal、strategies 每 root cause 上限 2；effects UNKNOWN 擋重送、NOT_APPLIED 一次 retry；CKRS `BudgetLedger` 六類軟硬限/charge；PA `Budget(max_tasks,max_seconds)`/STOP；CKRS O4 gap loop 與 O6 trigger。
- **PARTIAL/ABSENT**：
  - `AES/core/profiles/aes-joint.json:68-74` `tasks_max=12`/`wall_seconds_max=3600` 只在 schema/type 驗證，無 orchestrator 消費/扣款；`effects_v2.normalize_telemetry` 與 `no_progress_guard` 是純 helper，未接主流程。
  - `RoundGuard` 無 family（只 root_cause）、strategies 呼叫端手動；`round_guard`/orchestrator/PA/CKRS 分散計數，無統一 mission budget。
  - `verify_accept` 不查 `UNKNOWN/IN_FLIGHT` effect；UNKNOWN 可與 MISSION ACCEPTED 並存；reconcile 只收非空 evidence string，無 path/hash。
  - 無 step/tool_call cap；deadline 只在入口，in-flight 不重驗；無自動 owner escalation receipt。
  - CKRS `jit-advance` 可用 `--evidence-ref` 字串不驗存在；O8 無 report-audit gate；caller `jit_triggered:false` 可繞 O6。

### 3.3 增補契約與驗收

`AES_LOOP_POLICY_V1` 開跑前封存：`outcome_predicate_digest`、allowed verifiers、compound budgets + wrap-up reserve、progress signature/max_repeats、family limit 2、effect stable operation ID/retry/reconcile deadline、escalation protected risks/auto-accept conjunctive conditions、degrade fields。每次終止/轉向寫 immutable `AES_STOP_DECISION_V1`：
- `verdict=ACCEPTED ⇔ acceptance_digest` 指向新鮮且 predicate PASS receipt；其他 verdict acceptance_digest=null；
- `BLOCKED_UNKNOWN.next_permitted_action` 只 `RECONCILE|HUMAN_REVIEW`；
- decisions idempotent by `(policy_digest, mission_id, step)`；budget charge/decision 同步；
- worker 自報只是 observation，state transition 由外部 guard 寫。

`WP-JS-01` 驗收：over-budget 動作在 dispatch 前 DENY；未知 token/cost 不當 0；同 family 第 3 次 patch 拒；重複 signature 有界切策略後停止；UNKNOWN 不重送、不 ACCEPTED；EXHAUSTED/BLOCKED_UNKNOWN/soft pause/host blocked 必產 owner escalation receipt；degrade 無 silent success；CEE/EDL 保持描述性，不升格優越 gate。

## 4. 交叉比對：三要素之間的張力與統一裁決

| 張力 | 應避免的做法 | 窗口內證據的統一裁決 |
|---|---|---|
| Dynamic Harness 限制工具 vs Feedback 需要探索 | 為省狀態空間把所有工具砍光，或為修復任意擴權 | **動態編譯子集 + 衰減委派**：只暴露 task 所需工具/能力；feedback 只可產生 repair ticket/policy change request，擴權需新 issuer/trusted grant。[J1 V4/V5/V8] |
| Generated test-fail 當 feedback vs 不可靠 | 把模型生成的一個 fail 直接 blocking 或驅動無限修補 | **PROPOSED 隔離 + 獨立 oracle curation + family 上限**；syntax/schema/deterministic test 立即可 reply，LLM test-fail 後置確認。[J2 S06/S07] |
| Stopping 省資源 vs 防假完成 | 把 budget/no-progress 當 PASS，或為避免假完成永不停 | **雙軌判決**：ACCEPTED 只由 outcome gate；停機只產生 STOPPED/ESCALATED/DEGRADED；graceful degrade 交缺口與 resume cursor。[J3 R1/R8] |
| ε 數值收斂 vs 離散證據任務 | 對語義任務套任意 epsilon，或把 failed-test count 無界下降當收斂 | ε 只屬有定義 residual/certificate 的 subsystem；AES 證據/語義任務用 outcome predicate + canonical state/action/result signature + family repeat。[J3 R7] |
| 資源硬停 vs effect 安全 | timeout 後立即重送/判失敗 | UNKNOWN 先對帳；副作用 fail-closed、狀態可終止；`NOT_APPLIED` + budget 才可一次 retry。[J3 R5] |

## 5. G0–G4 映射與三個增補工作包

| WP（本研究新增） | 對應 G | 核心契約／接線 | 主要依賴 | 主要驗收 |
|---|---|---|---|---|
| **WP-JH-01 Dynamic Harness** | **G0、G2、G4** | `RuntimePolicyEnvelopeV1`、`HostActionGateV1`、`ToolContractManifestV1`、`EffectiveSurfaceCompilerV1`、`ActionScopeV1`、`AttenuatingDelegationGrantV1`、`EgressAndSandboxPolicyV1`、`CapabilityBrokerV1`、`PolicyBundleV1` | WP-00B、WP-02A | out-of-envelope 0 side effects；子授權超父拒；tool output 不擴權；policy/schema digest stale 拒；HOST_NOT_ENFORCEABLE 不算 closure |
| **WP-JF-01 Runtime Feedback Loop** | **G0、G1、G2、G4** | `RuntimeFeedbackEnvelopeV1`、`RepairTicketV1`、`ConstraintSpecV1`、`ResidualReceiptV1`、`ValidatorAttestationV1`；接 `record_result`/`verify_accept`/CKRS `jit-advance` | WP-00B、WP-02A、WP-02D | judge-only 0 PASS；generated test-fail 待 curation；no tolerance/NaN → non-PASS；regression ratchet；feedback 有 digest/next_action/bounded bytes |
| **WP-JS-01 Stopping Rules** | **G0、G2、G3、G4** | `AES_LOOP_POLICY_V1`、`AES_STOP_DECISION_V1`、複合 budget reservation、progress/family router、UNKNOWN reconcile、escalation/degrade receipt | WP-00B、WP-02B | over-budget pre-dispatch DENY；family 第 3 patch 拒；UNKNOWN 不重送/不 ACCEPTED；non-PASS 永不寫 ACCEPTED；escalation/degrade receipts 完整 |

**共同邊界**：

1. **零新 runtime/scheduler/daemon/registry**：全部接到既有 AES `orchestrator`/`round_guard`/`effects_v2`/`loop step`、CKRS `jit`/`BudgetLedger`、PA budget/gate 的 additive 欄位、table 或 sidecar schema。
2. **零覆寫歷史**：r14–r20、plugin-dist、release ZIP/tag、受 pin 收據 byte-identical；新能力只在 additive r21+ 或獨立研究工具。
3. **研究交付後即停**：本研究不施工、不啟動新 goal、不自動建立 next revision；任何 repo/runtime 修改需 Owner 新 CR/grant。
4. **與既有 WPs 對接**：WP-JH-01 以 WP-02A 封閉 schema、WP-04E loop step/governance 為消費端；WP-JF-01 以 WP-01B cache/attestation、WP-02D property/fuzz、WP-04E 為接線端；WP-JS-01 以 WP-02B family breaker、WP-00B telemetry、WP-03B claim/acceptance 為接線端。

## 6. 窗口內來源與限制

- **來源規模**：J1 21 筆（官方工程/arXiv/標準/GitHub commit）；J2 23 筆；J3 34 筆（24 arXiv + 10 官方工程/SIEM）。共 **78 筆 per-lane entries**，重複 URL 保留各 lane 歸屬；完整 metadata、短摘、限制與 search log 在各 lane `sources.json`。
- **日期紀律**：所有列帳來源發布或實質修訂落在 2026-11-01～2026-12-26。J1 排除 6 筆窗口外文獻、MCP 2026-11-25 URL 404 標 NO_MATCH；J2/J3 明確標出各主題 NO_MATCH。
- **NO_MATCH / 未證實**：
  - 無直接窗口內證據支持 universal family circuit breaker、通用 SIEM termination controller、語義任務通用 ε 定理、普遍最佳 N／confidence 門檻。
  - 無 peer-reviewed/NIST/ISO/IEEE 條文直接針對 AES 類證據門禁；多篇 arXiv 為預印本。
  - 廠商/預印本效果量（Google 14%、TCG 6.63–25.59%、α-Smith 108 bugs、Boot etc）只是方向/機制證據，**不是 AES 自身預期倍率**。
  - 未對 AES 做新的 runtime 實測；本地現況來自 J4 唯讀 source map，所有 WPs 皆 `PROPOSED_NOT_IMPLEMENTED`。
- **`web_search` 配額限制**：各 lane 首批查詢後配額用盡，後續以官方 feed/API/原文 GET、arXiv 日期濾網與已保存頁面為據；NO_MATCH 是已檢索範圍的結果，不是全世界不存在。

## 7. 最終高信心裁決

**AES 全棧要做真正的 JIT 工程收斂，三要素必須一起落地且互相鎖定：Dynamic Harness 決定「這一回合什麼能被執行」，Runtime Feedback Loop 決定「這次輸出的誤差怎樣成為下一步輸入」，Stopping Rules 決定「何時禁止再自動跑、何時升級或誠實降級」。三者共用同一 policy/evidence digest 鏈，但各自不得越權：Harness 不代替 outcome verifier，Feedback/LLM judge 不代替 deterministic oracle，Stop controller 不代替 acceptance gate。**

以窗口內證據與 AES r20 現況交叉鑑定，這個設計方向成立；AES 已有 ticket/grant/lease、RoundGuard、effects UNKNOWN、CKRS JIT 與 PA budget 基礎，落地方式是三個 additive WPs 的接線與負向測試，不是重造第四 runtime。研究到此交付即停；後續施工需 Owner 新 grant。

