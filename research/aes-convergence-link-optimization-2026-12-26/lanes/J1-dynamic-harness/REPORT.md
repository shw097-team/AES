# J1 唯讀子代理報告：Dynamic Harness／動態約束邊界

**研究窗口：** 2026-11-01～2026-12-26（含邊界）  
**擷取時間：** 2026-12-26（Asia/Taipei；頁面與 GitHub 原始回應存於 `evidence/`）  
**答案範圍：** AES 1.1.2 / AMBP r20 / CKRS 0.9.0 的 runtime 控制面契約；僅文件研究與工程契約推論，未執行外部框架，未把 vendor 能力升格為 AES 已落地能力。

## 0. 執行摘要

**總裁決：** AES 要把「全棧全內鏈」的狀態空間收斂，控制點必須從 schema 檔、grant 欄位與檢核報告，前移到**宿主在工具副作用發生前可強制執行的 Policy Enforcement Point（PEP）**。方法是每次 task/step 編譯一份封閉的 `RuntimePolicyEnvelope`（schema、允許工具/能力、參數與資源範圍、委派上限、egress 與預算），把 digest 綁進 ticket/grant，並只向模型暴露該 envelope 的工具與指令面；不允許以 system prompt 作為權限邊界。

目前 AES 已有 ticket/grant 的 task、lane、write_scope、lease、fencing、TTL，以及 14 能力封閉路由的結構驗證；但盤點顯示 grant 沒有 `allowed_tools`、`allowed_capabilities`、`tool_schema_digest` 或 `policy_digest`；delegation receipt 沒有能力子集、深度、政策 digest；`capability_routing` 自標 `STRUCTURAL_PASS_ONLY`。因此正確補法是 additive contract 與 host adapter，而不是再堆一份 prompt 規則。

## 1. 方法、時間窗與限制

- 先以 `web_search` 檢索 8 組查詢；工具回報本回合搜尋額度到頂後，所有線索均以公開、未認證 HTTP GET 直接讀取原文或 GitHub API，沒有使用憑證、沒有寫入外部服務。
- 公開 DuckDuckGo HTML 搜尋頁存於 `evidence/searches/`（q01–q15）；快速批次中的 HTTP 202 已降速重試。Bing 結果與題目無關，未採用。
- 每筆 ledger 日期取自頁面可見的 `Submitted on`、`Published`、`Last updated on`、JSON-LD `dateModified`，或 GitHub commit/release 時間；搜尋摘要只作發現，不作引文證據。
- **排除：** arXiv 2611.00729（2026-10-31）、2608.11274（2026-08-11）、Azure Container Apps Sandboxes egress 頁（頁面更新 2026-06-02）、Azure structured outputs 頁（2026-08-24）、Microsoft Tech Community 授權文（2026-04-07）、OWASP Agentic Top 10 landing（2025-12-10）。
- **NO_MATCH_AFTER_CUTOFF：** `https://modelcontextprotocol.io/specification/2026-11-25` 直接讀取為 404；搜尋所得正式 MCP 版本頁為 2026-07-28，未以舊版本冒充窗口內新文。OpenAI structured outputs 指南無可見更新日，故不列入 dated ledger，改採窗口內有 commit 時間的 SDK 文件及 LangChain 結構化輸出文件。
- 無窮盡檢索之主張；無外部 runtime 實測；無法由文件證明 AES 宿主已提供對應 pre-tool hook。所有 AES 修補均是 additive 契約與工作包，不是已宣稱落地。

## 2. AES 現況基線（本地唯讀）

| 基線事實 | 本地定位 | 影響 |
|---|---|---|
| `DispatchTicket` 有 role、write_scope、`expected_output_schema: "AES_TASK_RESULT_V1"`、nonce、expiry；`ExecutionGrant` 有 activation/plan/task/lane/write_scope/lease/fencing/TTL。 | `AES/src/aes/orchestrator.py`：`issue_ticket`、`issue_grant`、`verify_grant` | 只有 schema 名稱字串與路徑範圍；沒有封閉工具集、能力集、schema 本體/digest、policy digest。 |
| `verify_grant` 對 task/lane/write_scope、lease、active activation、TTL、fencing 做 fail-closed 判定，DENY 回 exit 2。 | `AES/src/aes/orchestrator.py::verify_grant` | 可重用為 envelope 驗證骨架；目前不檢查工具呼叫參數、網路目的地或模型可見面。 |
| `DELEGATION_RECEIPT` 記 parent/child、worktree、write_scope、base/head、output_digest；native parallelism 驗 disjoint worktree/lane/write_scope。 | `AES/src/aes/delegation.py` | 有平行隔離，沒有授權衰減（attenuation）、子政策 digest、最大深度、到期≤父 grant。 |
| 14 能力封閉清單；每 task 必須全量考慮，strict 模式由結構化 `task_features` 推導 trigger；狀態 `INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY`；回傳 `STRUCTURAL_PASS_ONLY`。 | `AES/src/aes/capability_routing.py` | 是 policy closure 的結構基礎，不是工具執行前的 interception/deny 點。 |
| TRC 管理工具義務、版本 pin、probe、consumer receipt 與 lifecycle；`runtime-bindings.json` 只列 runtime root/required modules。 | `AES/src/aes/tool_realization.py`；`AES/core/runtime-bindings.json` | 沒有 per-call `(tool, params, resource)` 授權或宿主攔截收據。 |

## 3. 八條高信心裁決

### V1｜Prompt 不是邊界；權限必須在模型外、副作用前 fail-closed 攔截（信心：高）

- **證據：** CSA 2026-11-23 明言「a limit written only in a system prompt is not a boundary. Enforce it where the agent cannot rewrite it.」[S07]；AgenticRei 2026-12-02 指 prompt-level safeguards 依賴 agent 遵從，基本 allowlist 也不能表達 action 的授權條件，故在 agent 與工具間放治理層攔截每次呼叫 [S02]；OWASP MCP Security 2026-12-10/25 要求在宿主 pre-execution hook 接收 tool call 與參數、在模型外做檢查，失敗或逾時即 block（fail closed）[S21]。
- **反證／限制：** OpenAI Agents SDK 預設 guardrail 為 parallel，tripwire 觸發前 agent 已可消耗 token 並執行工具；只有 blocking 或 tool guardrail 才能守住副作用 [S17]。Defender runtime protection 為 Preview，Audit 模式只記錄不阻擋，覆蓋限支援事件或網路路徑 [S10]。OWASP 亦指出宿主 hook 只覆蓋經該宿主的呼叫，不替代 server-side authorization [S21]。
- **AES 契約／WP-J1-01 `HostActionGateV1`：** 在 host adapter 的 pre-tool 點接 `authorize_action(action)`；輸入含 `principal, agent_id, ticket_id, grant_id, policy_digest, tool_id, schema_digest, arguments, resource, destination, state_revision`；輸出 `ALLOW|DENY|REQUIRE_APPROVAL|MASK` 並寫 decision receipt。逾時、解析錯、policy 版本失效、宿主未提供可控 hook 時，高風險 action 一律 `DENY_HOST_UNENFORCEABLE`；不得以 prompt-only 記為已控制。

### V2｜動態 Schema 注入必須是「可執行驗證＋完整定義釘選」，不是把 JSON 文字塞進上下文（信心：高）

- **證據：** EvoX（2026-11-11）把 harness 視為 Operational Policy，Action Realization 在 runtime 驗 tool schema、拒絕或回報不可執行呼叫，並以控制器套用規則 [S01]。LangChain structured output（2026-12-15）由 `response_format` 捕獲、驗證後才進 state [S13]；OpenAI Agents SDK tools（commit 2026-12-14）把結構化回傳型別轉 strict object schema，回傳前驗證 [S16]。OWASP 要求 strict JSON Schema、`additionalProperties:false`，並以 cryptographically pin 完整 tool definition，包括 `inputSchema`、`outputSchema`、annotations；只 hash description 不足 [S21]。
- **反證／限制：** EvoX 的 Outcome Grounding 主要仍是 model-facing instruction，不是獨立正確性驗證 [S01]；OWASP 明言 hash 只偵測 metadata 變更，不偵測未變 schema 背後的 server code/behavior 變更 [S21]。LangChain 驗證與 retry 只保證形狀，不保證任務事實 [S13]。
- **AES 契約／WP-J1-02 `ToolContractManifestV1`：** 每個工具登錄 `tool_id, version, executable_sha256, input_schema, output_schema, annotations, auth_binding, source_hash`，hash 完整 manifest；ticket 只引用 `schema_digest`，grant 綁 `policy_digest + tool_manifest_digest`。呼叫前驗參數，回傳後驗 output，不合格就拒絕並記 receipt；schema/hash 變更需新 policy revision 與重新核准。

### V3｜有效工具／技能／指令面必須「每回合由政策編譯」，不是模型自選或全量暴露（信心：高）

- **證據：** LangChain custom middleware（2026-12-11）在每次 model call 前動態改 system prompt，並以 `wrap_model_call`/`wrap_tool_call` 過濾 pre-registered tools，明列「Permission control – Dynamically filter tools based on user access」[S12]；OpenAI tools（2026-12-14）的 tool search 把大量 tool surface 延到 runtime，只載入當前 turn 所需子集 [S16]；MCP（2026-12-21）支持 construction-time 或 per-run dynamic tool filter [S18]；EvoX 的 context 明列可用工具介面 `T_t` [S01]。
- **反證／限制：** Tool search 只省 schema token，不授權；MCP tool-name filter 粗於參數／資源級授權 [S16,S18]。LangChain 亦指出其 PII middleware 不檢查 tool-call arguments，證明中介層覆蓋面並非自動完整 [S15]；`LLMToolSelectorMiddleware` 是模型輔助選 tool，不能當 deterministic 權限決策 [S15]。
- **AES 契約／WP-J1-03 `EffectiveSurfaceCompilerV1`：** 由 ticket/grant/capability decisions/TRC 確定性編譯 `EffectiveSurface { allowed_tools[], allowed_capabilities[], skill_refs_with_hash[], prompt_fragment_ids[], schema_digests[], denied_tool_reason_codes[], surface_digest }`；只把此子集送模型，任何未列出的 tool call 由宿主 gate 直接拒絕。prompt 僅承載操作提示，不持有新增權限能力。

### V4｜Least privilege 要細到每次 action 的參數、資源與情境；靜態 allowlist 不足（信心：高）

- **證據：** AgenticRei 指出基本 tool allowlist 無法表達 action 在何種條件下被授權，政策需看 agent 屬性、tool 能力與 operational context，並在每次 tool call 評估 [S02]；Entra Agent ID 指引要求專用 agent identity、JIT/time-limited entitlements、檢視 aggregate/effective permissions、預設拒未審查工具，且「verify downstream authorization on each call」[S08]。OWASP 要求 per-server/per-tool least privilege、scoped credentials，資料源端強制 read-only，而非只靠查詢過濾 [S21]；SnapClaw 把權限拆成 step-specific 並在步間先撤銷再啟用 [S03]。
- **反證／限制：** Entra 是架構指引，不自動證明 runtime 已執行 [S08]；SnapClaw 遇到未計畫資源需 pause/replan、增加延遲，且無法阻止對已授權寫入內容的竄改 [S03]；Permission Control SoK 指出「granted / authorized / needed / exercised」不可混為一談，現有評測無單一工作完整量測 [S05]。
- **AES 契約／WP-J1-04 `ActionScopeV1`：** grant 加入 `(tool_id, operation, resource_glob, argument_predicates, destination_allowlist, max_calls, expiry)` 的有限集合；每次呼叫綁 action digest 並產出 exercised receipt。設定 read/write 分離、預設拒未登錄工具；對檔案、命令、MCP 參數與網路目的地做同一個決策模型。

### V5｜委派必須衰減且不能由工具輸出擴權；父權限與子權限要有子集證明（信心：高）

- **證據：** CSA（2026-11-23）主張 mandate 不得超過 sponsor 自身權限、不可轉讓、子委派只能更窄且有最大深度 [S07]；AuthDiff（2026-12-18）定義 authorization drift：後續政策更新讓初始拒絕的請求在沒有 trusted grant 下被允許，tool results 與 untrusted content 不構成 grant，擴權只能來自原始政策、使用者、組織政策或核准憑證 [S04]；AuthDiff 對 11 個模型全部觀察到 drift [S04]。Entra 要求記錄 on-behalf、unique identity 與撤銷路徑 [S08]；AgenticRei 支援受控 delegation 與稽核 [S02]。
- **反證／限制：** AuthDiff 的 online guard 在某模型降低 86.9% drift event/update，並非歸零；結果依 Progent/DRIFT 與 benchmark 設定 [S04]。CSA 是治理分析而非實測 [S07]。
- **AES 契約／WP-J1-05 `AttenuatingDelegationGrantV1`：** delegation 必須攜帶 `parent_grant_digest, child_policy_digest, allowed_tools⊆parent, allowed_capabilities⊆parent, write_scope⊆parent, expiry≤parent.expiry, depth+1≤max_depth, authority_chain`；驗證失敗即拒發。工具結果／模型提議只能產生 `policy_change_request`，不能改 active policy；所有擴權需新的 issuer-signed trusted grant 或人類核准 receipt。

### V6｜Sandbox／Egress 必須由平台在 sandbox 外強制，採 default-deny 並測完整路徑（信心：高）

- **證據：** Microsoft Foundry hosted agent guardrails（2026-12-06）明言 network egress 規則由平台在 agent sandbox 外、送出前執行；規則 top-to-bottom first match，no match 套 default action，allow list 建議 default Deny [S09]。Azure Policy（2026-12-17）以 policy-as-code 的 permitted/denied destinations、allowed action types、Audit/Deny effect 約束 RAI policy 設定，先 audit 再 deny 不合規變更 [S11]。OWASP 要求外部 URL 不可任意抓取，嚴格 allowlist，且每個 redirect hop 都要檢查，關閉自動 redirect 或逐一驗證，並以解析後 IP 而非僅 hostname 判斷；瀏覽器工具需在 egress proxy/firewall 攔截 [S21]。
- **反證／限制：** Foundry egress 只影響 hosted agents 與特定 Copilot harness；其他 prompt agents/模型部署不在範圍，Transform 仍 Preview [S09]。Azure Policy 為 preview、只治理 hosted agents；30–60 分鐘 propagation 不是保證，舊版在期間仍按舊政策評估 [S11]。Defender 的 Audit 模式不阻擋 [S10]。
- **AES 契約／WP-J1-06 `EgressAndSandboxPolicyV1`：** 每個 action 明列 `scheme, host, port, path_prefix, methods, redirect_policy`，平台 PEP 在 sandbox 外執行並以解析後 IP 做 deny（含 metadata/private/link-local）。只允許 `Enforced` 用於高風險 lane；`Audit` 只能產生警告，不能算 closure。保存 `policy_version, evaluated_at, rule_id, resolved_ip, redirect_chain`。

### V7｜動態能力路由可作為封閉世界，但「結構通過」不等於「執行已受控」（信心：高）

- **證據：** AES 現有 `capability_routing` 的 14 能力 exact-set、strict trigger basis、fail-closed orphan/skip 檢查，提供可施工的 closure 骨架（本地 L03）。外部 EvoX 把 model-facing guidance 與 deterministic runtime control 分開 [S01]；AgenticRei 用獨立 policy engine 對每次 tool call 產生決策與 justification [S02]；LangChain 以 call/tool 限額與 early termination 抑制無限循環 [S15]。
- **反證／限制：** AES 現行程式只驗已記錄決策，回傳 `STRUCTURAL_PASS_ONLY`，不會阻止宿主工具呼叫（本地 L03）；SnapClaw 顯示 runtime replan 有成本，能力路由不能假設零摩擦 [S03]；Permission Control 顯示只量行為或揭露範圍不足，需觀察 exercised actions [S05]。
- **AES 契約／WP-J1-07 `CapabilityBrokerV1`：** per task 產生完整封閉 `CapabilityDecisionSetV1`（14/14 或後續 registry 全量考慮），`trigger_basis` 僅由結構化 task features 推導，`authorized` 由 issuer/grant 簽發而非模型自報；broker 只對 `INVOKED` 且有效 consumer 發短效 capability token，並帶 `max_calls, expiry, action_scope_digest`；`STRUCTURAL_PASS_ONLY` 在 UI/release 必須與 `HOST_ENFORCED` 分欄。

### V8｜Policy-as-code 必須可編譯、不可變、單調且版本生效；政策錯誤回饋也是攻擊面（信心：高）

- **證據：** AgenticRei 把政策從 application code 分離，由 deterministic ontology policy reasoner 評估並留 justification/audit [S02]；SnapClaw 把 reviewer 產生的 permission flow 靜態驗證、編譯成 immutable runtime plan，控制器只啟用該 plan [S03]；Azure Policy 用 definitions/initiatives 與 Audit/Deny 效果治理設定 [S11]；AuthDiff 要求每次政策擴張對照 initial policy 與 trusted grants [S04]。
- **反證／限制：** Refusal Loop（2026-12-01）顯示 gate 若回傳「被允許的值」或拒絕訊息進入 actor/updater，policy error 可跨信任邊界造成錯誤執行；把規則寫成提示要求 actor 驗證也不能修正授權 [S06]。Azure Policy 的變更 propagation 不是即時，且有 audit 不阻擋與版本未重評期間 [S11]；Foundry 明言 RAI policy 寫權限等同改 agent 行為的信賴級別 [S09]。
- **AES 契約／WP-J1-08 `PolicyBundleV1`：** 簽章 JSON policy bundle 需 schema 驗證、靜態編譯為 canonical plan、保存 `policy_id/version/digest/issued_by/effective_at/previous_digest`；只接受 issuer 的單調修訂，activation 只在新的 plan revision 生效；工具輸出與模型回饋不得成政策候選。拒絕回饋用固定 reason code，不輸出 policy-admitted 值。升級先 `Audit` 差分，再 `Enforce`，每次變更重算 effective surface 與 action closure。

## 4. 具體 additive 契約骨架

```json
{
  "kind": "AES_RUNTIME_POLICY_ENVELOPE_V1",
  "mission_id": "...", "plan_id": "...", "plan_revision": 21,
  "ticket_id": "...", "grant_id": "...", "state_revision": 0,
  "policy": {"policy_id": "...", "version": 1, "digest": "sha256:..."},
  "principal": {"agent_id": "...", "role": "...", "on_behalf_of": "..."},
  "validity": {"issued_at": "...", "expires_at": "...", "single_use_nonce": "..."},
  "surface": {
    "allowed_capabilities": ["..."], "allowed_tools": ["..."],
    "skill_refs": [{"id": "...", "sha256": "..."}],
    "prompt_fragment_ids": ["..."],
    "tool_schema_digests": {"tool_id": "sha256:..."}
  },
  "action_scope": [{
    "tool_id": "...", "operation": "...", "resource_glob": "...",
    "argument_predicates": {}, "destination_allowlist": ["https://host:443/path/*"],
    "max_calls": 1
  }],
  "output_contract": {"schema_id": "...", "schema_digest": "sha256:..."},
  "delegation": {"allowed": false, "max_depth": 0, "attenuate_only": true},
  "egress": {"mode": "ENFORCED", "default": "DENY", "redirects": "REVALIDATE_EACH_HOP"},
  "budgets": {"max_turns": 12, "max_tool_calls": 20, "max_replans": 2, "max_denials": 3},
  "enforcement": {"pep": "HOST_PRE_TOOL", "fail_mode": "CLOSED", "receipt_required": true}
}
```

**必要 digest 鏈：** `PolicyBundle → RuntimePolicyEnvelope → Ticket/Grant → EffectiveSurface → ActionRequest → DecisionReceipt → ResultReceipt`。任何一環缺 digest 或指向舊 revision，gate 以 fail-closed 處理。

## 5. 工作包與驗收

| WP | 變更面（additive） | 驗收（positive + negative） |
|---|---|---|
| WP-J1-01 | `RuntimePolicyEnvelopeV1` schema、ticket/grant 選填新欄位與 digest 綁定；舊單維持 legacy 分級 | 新 mission 缺 envelope 拒發 grant；tamper policy/schema digest 拒；舊 legacy 不得宣稱 HOST_ENFORCED |
| WP-J1-02 | `HostActionGateV1` adapter 契約；pre-tool hook、timeout/error fail-closed、決策收據 | allow 案例產生 side effect；deny 案例 side effect 次數為 0；timeout、stale policy、unknown tool、參數超界皆 DENY |
| WP-J1-03 | `EffectiveSurfaceCompilerV1`；只暴露子集、surface digest | 不在面內的 tool call 被宿主拒絕；prompt injection 要求未授權 tool，0 次執行；同一輸入編譯結果 canonical 相同 |
| WP-J1-04 | `ActionScopeV1`；tool+param+resource+destination 規則、read/write 分離 | 同工具合法參數 allow、非法參數 deny；跨 write_scope deny；read-only credential 無法寫入資料源 |
| WP-J1-05 | `AttenuatingDelegationGrantV1` + depth/expiry/subset validator | 子 grant 工具/能力/路徑任一超父即拒；elapsed 超父 expiry 拒；工具輸出提議擴權不改變 active policy |
| WP-J1-06 | `EgressAndSandboxPolicyV1`；平台 sandbox 外執行、revalidate redirect、解析後 IP deny | 未列 host deny；redirect 到內網/metadata IP deny；Audit 模式不得標 closure；Enforced 收據含 policy version/rule |
| WP-J1-07 | `CapabilityBrokerV1`；strict trigger basis、capability token、orphan/consumer 檢查 | 少考慮一能力拒；trigger 與 feature 不一致拒；無效 consumer 不發 token；過期 token 拒 |
| WP-J1-08 | `PolicyBundleV1`；編譯、簽章、版本、monotonic diff、Rollback；負向回饋不外洩 permitted value | stale bundle 拒；unknown field/parse error fail closed；工具輸出不能改成 policy；refusal 僅固定 reason code |

**執行順序：** WP-J1-01/02/03 先行（沒有 host PEP 與 effective surface，其他政策只能停在文件）；再接 04/05（action scope 與 delegation）；06/07/08 以同一 policy digest、receipt schema、negative harness 收斂。所有 work package 只新增 AES adapter/schema/測試與契約，不更動歷史 r14–r20 bytes，不新增第四 runtime。

## 6. 證據與限制總表

- 主要 dated sources：S01–S21，見 `sources.json`。ArXiv 6 篇、官方產品/框架文件 9 篇、GitHub release/commit 修訂依據 3 組、CSA 1 篇、OWASP 1 篇。
- 交叉一致性：arXiv、兩家模型/agent SDK、Microsoft 平台、CSA、OWASP 六類來源共同收斂到「模型外、副作用前、typed/closed-world、fail-closed、可稽核」；沒有任何窗口內來源主張單靠 prompt 或 schema 驗證即可構成完整權限邊界。
- 反例已被納入：parallel guardrail 可先執行工具、Audit 只記錄、policy propagation 非即時、schema hash 不偵測行為變更、dynamic authorization drift、refusal 回饋外洩、SnapClaw replan 摩擦、middleware 覆蓋缺口。
- 未證實事項直接降級：AES 宿主是否已暴露 pre-tool hook、AES 既有實際任務 runner 是否有能力消費新 envelope、vendor 政策在 AES 本機的可用性，均為 **INSUFFICIENT**，不列入完成或合格宣稱。

**結論：** AES 收斂槓桿不是更強的勸導句，而是把「可做什麼」在每次模型呼叫與工具執行前，編譯成小而封閉、可版本化、可撤銷、可拒絕的 `RuntimePolicyEnvelope`，並讓宿主在模型外以 fail-closed receipt 執行；prompt 只負責語意任務，不再承擔邊界。
