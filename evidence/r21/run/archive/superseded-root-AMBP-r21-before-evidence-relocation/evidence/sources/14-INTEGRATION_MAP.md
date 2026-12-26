# 整合藍圖：Owner 政策包 v0.2 × AES 1.1.2 / r20 × 工程收斂研究

**狀態**：規劃（`PROPOSED_NOT_IMPLEMENTED`）；本研究不改 AES/CKRS/PA 任何 tracked bytes、不編制 r21、不裁決 D2–D6。
**資料來源**：`research/aes-owner-policy-pack-2026-12-26/lanes/L1-codebase/{REPORT.md,affordances.json}`（AES 原始碼逐行）、`lanes/L2-convergence/{REPORT.md,mapping.json}`（收斂研究 29 WP／16 衝突）。

## 1. AES 現版政策接面（1.1.2 / r20 實況）

### 1.1 掃描結論（`AES/src` + `AES/scripts`）

`policy_digest` 0｜`escalat*` 0｜`hook`/`pre-tool`/`PreToolUse` 0｜`PEP`/`PDP` 0｜`hash chain`/`prev_receipt` 0｜`decision_receipt` 0｜`policy_ref` 5（全在 `jit_v1.py:277,295,296,749,750`，僅自由字串）｜`verdict` 63（多為審查/FSAR/CEED 欄位，非政策三態）｜`forbid` 39（CEED/governance 文件檢查）。**結論：沒有任何政策引擎、沒有 hash 鏈、沒有宿主 hook。**

### 1.2 接面表（摘要；完整 29 面見 L1 REPORT §1）

| # | 接面（anchor） | 現況 | v0.2 需要的 additive 變更 |
|---|---|---|---|
| S1 | `orchestrator.activate`（`:111-270`） | 綁 goal/plan/lanes/host/ckrs digests 的單一 ACTIVE activation | activation 記 `policy_pack_digest`；policy 檔版本不符→拒 |
| S2 | `issue_ticket`（`:367-466`；base `:430-451`） | 簽 `DISPATCH_TICKET`，300s TTL，無 policy 欄 | 簽票前呼叫 PDP；ticket 加 `policy_digest, decision_id, obligations, allowed_tools` |
| S3 | `issue_grant`（`:481-594`；base `:526-553`） | `EXECUTION_GRANT`+`LANE_LEASE`（fencing、single-use、lease expiry=min） | grant 綁 `policy_pack_digest`、`decision_id`、`policy_version`、義務；policy digest 漂移→grant 失效 |
| S4 | `verify_grant`（`:597-708`；`:670-676`、`:701-707`） | 每步重驗，二元 `ALLOW/DENY`，寫 `GRANT_VERIFICATION_RECEIPT`（輸入 digest 只蓋 grant/task/lane/scope/state_revision） | **主要 choke point**：三態以上路由（ALLOW／ESCALATE_HOLD／DENY_FORBID）；加 rule_id/obligations/decision_id/prev hash；輸入 digest 納政策與 facts digest |
| S5 | PA-ASES `gate.py:333-428`（`:361,:394-404,:442,:460,:470`） | 只在 startup/task/effect 三 phase 呼叫 `verify-grant`；非 ALLOW 一律 DENIED | **跨 repo 契約**：可表達 escalate；`effects_v2.begin_effect` 也須呼叫驗證 |
| S6–S9 | `record_event`（`:735-828`）、`record_result`（`:831-911`）、`merge/stop`（`:927-1001,:1311-1339`）、`verify_accept`（`:1048-1308`） | record_result 只收非空 JSON＋active grant；acceptance 要 ACCEPTANCE_RECEIPT/round 1..3/exact_cases/test sha/fresh reviewer | record_result 驗 `decision_id`＋義務證據；acceptance 加 `policy_decision_refs[]`、`decision_chain_head`、治理執行率 |
| S10 | `orchestration.py` profile validator（`:243-435`） | `budget.tasks_max=12`/`wall_seconds_max=3600` 只檢查為正數、**runtime 未強制**；pins 固定 | 不動既有 keyset；additive profile `policy` 區塊由新程式讀；policy 值走 pin 不塞回現有 profile 固定值 |
| S11 | `round_guard.py` | 只 max_rounds ≤3、每根因策略 ≤2、UNKNOWN 阻擋、NOT_APPLIED 重試 ≤1；無 family/severity/budget | family breaker（同族第 2 次 blocking→升級）、protected severity floor、settled-loop 偵測、policy 升級狀態/收據 |
| S12 | `effects_v2.py`（`:84-86,:159-165`） | effect_id/attempt_id、需 active grant+lease、UNKNOWN 阻擋 | 每 effect 扣預算（先預留）、帶 `decision_id`；執行後效果驗證 |
| S13–S15 | `jit_v1.py`、`research_adapter.py:99-113`、CKRS `jit.py:306-321` | `policy_ref` 僅非空字串；AES 不呼叫 `jit-advance`；CKRS 無 policy/decision 參數 | `policy_ref = policy_digest#rule_id`；wrapper 呼叫 `jit-advance` 且須有證據才 DONE（WP-04E） |
| S16–S18 | `governance_v1.py`、`purpose.py`、`security_v1.py` | 離線檔驗證/路由 helper/安全 helper；不是 runtime PDP | 不重建為第二引擎；作為 facts 來源與 CI 交叉核對 |
| S19–S20 | `capability_routing.py`、`scope_v1.py` | 離線驗證器、文件不變量 | 政策 facts 引用（能力/scope） |
| S21 | `host_v1.py`、`host_adapter.py`、plugin.json | 只讀 raw export/trust root；無 hooks 欄位、無 hooks.json；`AES/core/policies/authority.md:11-12` 指 native direct/shell 為 `UNENFORCED_NATIVE_DIRECT` | 宿主 PEP 不存在；r21+ 先只做 CLI 可管路徑；新增 hook 需 CR；claim 必須帶 `HOST_NOT_ENFORCEABLE` 或 `HOST_ENFORCED`（有實證才宣稱） |
| S22–S26 | `full_scope.py`、`full_scope_gate.py`、`release_gate_r16.py`、`loop_audit.py`、`evidence*.py`、`trust_anchors.py` | 離線全量/FSAR/release gates、digest anchors | 收據/治理率進 convergence receipt 與 release gate 檢查（收斂 WP-00D）；政策不改 FSAR 核心 |
| S24 | `control_ledger.py`（`:50,:324` schema；`:380-394` revision） | SQLite state，每列 digest，整數 revision；無 prev-hash | additive tables：`policy_decisions(decision_id, seq, mission_id, policy_digest, verdict, rule_id, prev_receipt_hash, receipt_digest, receipt_json)`, `policy_obligations`, `budget_charges` |
| S28 | Codex/plugin host hook | 本機插件包未附 hook；宿主能力 `UNKNOWN`（未實測）；外部公開文件：Codex CLI PreToolUse `permissionDecision allow|deny|ask` 等存在但會 fail-open | 有 hook 也要 fail-closed 驗呼叫、記錄 emitted calls、驗終端效果；不得當信任錨 |

### 1.3 政策接面所需的新增（最小 additive 清單）

1. `AES/core/OWNER_POLICY.lock.json`（或同等 additive pin）：`policy_id, policy_version, policy_digest, schema_sha256`；**不**寫進 r14–r20 anchors/`DELIVERY-MANIFEST.json`。
2. 新純函式模組（名稱待 r21）：`evaluate_policy(policy, facts) → AES_POLICY_DECISION_V1`；stdlib only、無網路/無 daemon；與 `deliverables/.../prototype/pdp_reference.py` 同契約（原型不是 runtime）。
3. `control_ledger` additive tables；`verify_grant` 三態；ticket/grant policy 欄位；`record_result` 檢 `decision_id`；`verify_accept`/CLOSEOUT 治理率。
4. PA-ASES gate 契約更新（可表達 escalate；begin_effect 也驗）。
5. 單一 loop-step wrapper（收斂 WP-04E）呼叫 PDP、傳 obligations、阻止未授權 step 進入 `DONE`。
6. `shadow_pdp`（audit-only）逐類旗標，先陪跑不改裁決。

## 2. 物件分層與 digest 契約

```
L0 Owner Policy Pack (policy_pack.v0.2.draft.json, effective=false)
   ├─ policy_pack_digest = SHA-256(raw bytes / canonical pack)
   └─ PolicyBundleV1 (canonical compiled form; 供 PDP)          [收斂 JIT:29]
        ├─ AMBP gate defaults: rule_id + class_id + 預設答案      [L1；無預設不得進藍圖]
        ├─ RuntimePolicyEnvelopeV1（per-step effective surface）  [WP-JH-01]
        ├─ AES_LOOP_POLICY_V1（per-mission sealed view）          [WP-JS-01；非第二引擎]
        └─ grant 綁 policy_pack_digest（漂移即失效）              [orchestrator.issue_grant]
   receipt: AES_POLICY_DECISION_V1 hash chain（sync, per step）
```

- `AES_CHECK_SPEC_V1.policy_digest = SHA-256(policy_pack_digest ‖ routing ‖ oracle ‖ severity policy digests)`（收斂 `ARCHITECTURE_CONTRACT`），**分開**於 `policy_pack_digest`。
- 收據家族互相區分且以 digest 互引：`AES_POLICY_DECISION_V1`（政策授權）、`CLAIM_RECEIPT_V1`（gate claim）、`AES_GATE_DECISION_V1`（tier 路由）、`AES_STOP_DECISION_V1`（停機）、`RuntimeFeedbackEnvelopeV1`（回饋）、`convergence receipt`（收斂量測）。
- 政策檔＝sensitive path：任何改動＝`PRODUCT_CHANGE`/FULL（永不 LIGHT）；修憲＝`WP-03A` 新 change classes `POLICY_AMENDMENT_RELAX/TIGHTEN`、`POLICY_CLARIFY`。

## 3. 與收斂研究 G0–G5 / 29 WP 的整合（摘要）

| 收斂 Gate | DAG 輸入 WP | 政策包在此階段做什麼 | 驗收（提案） |
|---|---|---|---|
| G0 | 00A,00B,00C,00D,05A | additive policy pin；`AES_POLICY_DECISION_V1` 欄位凍結；verdict/rule histogram、治理執行率、`pdp_wall_ns` 進 00B；`HOST_NOT_ENFORCEABLE` 明示 | 政策 digest 進 activation/grant；負向：grant 帶舊 policy digest → 拒 |
| G1 | 01C,01E2 | `policy_pack_digest` 進 cache key；tier 選擇＝證據 predicate（PP-R-02）；`shadow_pdp` 只記錄 | 政策改→受影響快取失效；shadow 高嚴重度漏抓=0；≥30 samples 或 2 cycles |
| G2 | 02A,02B,02C,02D,JH-01,JF-01,JS-01 | 封閉 schema；forbid_list 吸收 protected classes；family_limit=2 成 sealed stopping rule；PDP property/fuzz suite；envelope 編譯；feedback 只能提 `PolicyAmendmentRequestV1` | 未知欄位拒絕、deny-overrides 永遠贏、同族第 2 次 blocking 升級、受保護降級被拒 |
| G3 | 03A,03B,03C | amendment=CR 子型別；`CLAIM_RECEIPT_V1` 引 `policy_decision_refs[]`、`decision_chain_head`；register 新 terminal `PROPOSED_POLICY_CLAUSE` | 無收據 claim 拒；claim-before-evidence 拒；政策檔改動=FULL |
| G4 | 04A–04E | **WP-04E single loop-step wrapper=PEP**：每步 PDP、DONE 需 artifact hash+verifier PASS+決策收據；CLI `policy explain`；模型准入 predicate；證據通道條文；lane 回傳只帶 digest | 缺 `decision_id` 的 record-result 被拒；closeout 報治理率；均為 paired fidelity 量測 |
| G5 | 06A（現行）；05B、07A 未接（C-04 提案 additive 接入） | eval 校準門檻（false-allow/false-escalate/pass^k）；HostAdapter `host_capabilities[]`；衛生 allowlist predicate 只清非 tracked 可重生副本 | 門檻必須量測不得宣稱；claim 帶 enforcement level；dry-run 觸及 0 tracked/history |

**29 WP 對映**：25 EXTEND（WP-00A/00B/00D、01A/01B/01C/01E1/01E2、02A/02B/02C/02D、03A/03B/03C、04A/04B/04E、05A/05B、06A、07A、JH-01、JF-01、JS-01）、4 KEEP（WP-00C 唯讀 wrapper、WP-01D incremental manifest、WP-04D 回傳 schema、WP-04C 輕量延伸）。完整逐 WP 表（policy role / rule / contract reuse / recommendation）在 `lanes/L2-convergence/REPORT.md §5` 與 `mapping.json.wps`。

## 4. 三個必須先裁決的衝突（已在本草案採方向）

| ID | 衝突 | 本草案方向 |
|---|---|---|
| C-02 | 原文 D5「archive/去重自動」vs 收斂研究「拒絕 tracked ZIP/history 去重（`OD:11,28`、`RM:69`、`UB#28`）」 | tracked/封存/唯一副本→FORBID（FB-03/04）；只有 non-tracked、regenerable、non-evidence 副本可 AUTO（DC-CHORE-OPERATIONAL、DC-DELETE-SOFT）；需 dry-run 證明 0 tracked 路徑 |
| C-03 | 原文 D2/D3「條件自動」vs 收斂「D2 需 quiescence 後 Owner move；D3 另一次明批」 | root 控制檔搬移＝敏感/不可逆→ESCALATE（不是自動）；tier 啟用＝政策內證據 predicate（PP-R-02）不是 Owner 選擇題；收斂紀錄狀態不改 |
| C-13 | 原文「五件內容層待你定版」vs 修正後 Owner 現況（不做工程決策、不出現待裁決清單） | 五件改 AI 採用預設草案（`POLICY_PACK_DRAFT.md §10`）；17 個 `owner_decision_required` WP 仍屬 grant/authority 範圍，不是工程選擇題；D2–D6 狀態不變 |

其他對帳（C-01 D1–D6 標籤重疊；C-04 D4/D6 範圍漂移＋05B/07A 未接 G5；C-05 protected classes→forbid_list[SEVERITY]；C-06 amendment↔CR；C-07 收據家族正名；C-08 digest 合成；C-09 政策物件分層；C-10 編譯期 vs loop 期執行；C-11 兩個 shadow；C-12 budget 五處重複；C-14 術語；C-15 雙簽=guardian；C-16 enforcement closure vs acceptance closure）見 `lanes/L2-convergence/REPORT.md §3` 與 `mapping.json.conflicts`（16 條同編號）。

## 5. 對收斂研究的升級提案（14 項摘要）

UP-01 政策要可執行（PEP=WP-04E＋WP-JH-01，不能只掛載）｜UP-02 `AES_POLICY_DECISION_V1` 正名與 hash 鏈｜UP-03 O(1) 零決策稅（量 `pdp_wall_ns`）｜UP-04 單一 typed forbid_list 合併 protected classes｜UP-05 family breaker 當 stopping rule｜UP-06 amendment=CR 子型別｜UP-07 預算遙測/硬上限/先預留/防拆單｜UP-08 五件內容層→AI 預設｜UP-09 術語對照表｜UP-10 r21 介面需求六項（見下）｜UP-11 升級只四類、輸出條文｜UP-12 未證標 `PROPOSED/INSUFFICIENT`｜UP-13 單一政策引擎邊界（OPA/Cedar 只 CI/shadow）｜UP-14 shadow/enforce 逐類＋高嚴重度自動回滾該類。

## 6. r21+ AMBP 介面需求（本政策包對下一版的最低要求）

1. AMBP 編制器：每道 gate 必須引用 `rule_id`＋預設答案（class_id/verdict）；缺 → fail-closed 不編入。
2. grant 發放綁 `policy_pack_digest`；`record-result` 驗 `decision_id` 收據才 DONE；`verify_accept`/CLOSEOUT 呈報 `governance_execution_rate`、升級次數、false-escalate 率、verdict/rule histogram、`pdp_wall_ns` p50/p95。
3. loop step wrapper（WP-04E）每步呼叫 PDP；verdict 義務實例化 JIT 約束包；停機規則轉四例外打包。
4. 先 `shadow_pdp`（audit-only）陪跑；逐類開關、預先約定退出條件（高嚴重度 false-allow=0、≥30 samples 或 2 個 release cycles、歷史高危 replay 100%）。
5. 宿主能力宣告：`host_capabilities[]`；沒有 enforceable hook → 只可宣稱 CLI 可管路徑，claim 帶 `HOST_NOT_ENFORCEABLE`；有 hook 也須 fail-closed 驗證（崩潰/逾時=deny、記錄 emitted calls、執行後效果核對）。
6. 預算刻度由 G0 convergence receipt（WP-00B）量測後由 AI 採用參數；不問 Owner 數字。
7. `policy_pack_digest = SHA-256(canonical pack)`；`AES_CHECK_SPEC_V1.policy_digest` 合成時納入；只做 additive pin，不覆寫 r14–r20 anchors/manifest。

## 7. 誠實邊界

- CLI 內 PEP 擋不住完全繞過 CLI/wrapper 的施工者；對策是 grant 綁 policy digest、無 decision_id 不收 DONE、CLOSEOUT 呈報治理降級；要更硬需宿主 hook/OS 能力（外部 arXiv:2612.38895、2612.34533），但 hook 本身會 fail-open（2612.16477、2612.22175、2612.17987），不是裝了就有保證。
- 本藍圖全部 `PROPOSED_NOT_IMPLEMENTED`；本研究未改任何 runtime。
