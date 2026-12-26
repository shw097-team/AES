# J3｜Stopping Rules／強制停機規則

- **角色**：額外 JIT 研究的 J3 唯讀子代理；只寫 `lanes/J3-stopping-rules/`
- **研究窗口**：`2026-11-01`～`2026-12-26`（Asia/Taipei，含首尾；接受窗口內首發或實質修訂）
- **狀態**：`LIMITED`（34 筆可核對窗口內來源；7 項直接缺口／未證實項明列於 §7）
- **主張天花板**：外部研究＋AES 唯讀設計；**不是**已落地的 AES runtime 變更，也沒有重跑 AES 或證明特定數值門檻最佳
- **交付**：`REPORT.md`（本檔）、`sources.json`（URL、日期、擷取時間、原文短摘、AES 關聯、反例限制、搜尋紀錄）

## 0. 一句話裁決

**AES 全棧 LOOP 必須把「成功」和「停機」拆成兩個不同判決：只有 outcome predicate／獨立 gate 能判 `ACCEPTED`；預算、無進展、family 重現、effect `UNKNOWN`、人工升級只能產生 `STOPPED_* / ESCALATED_* / DEGRADED_PARTIAL`，永遠不得順手寫成完成。** 停機政策必須在開跑前封存、在 agent 外部執行、每一步前置扣款，並且先於重試判斷 effect 權威狀態。

---

## 1. 證據水位與檢索邊界

已讀取並登錄 **24 篇 arXiv 預印本／會議收錄稿＋10 篇官方工程或 SIEM 文章**；每筆至少使用摘要級原文，重點文獻再核對官方文章內文。arXiv 以進階搜尋頁的日期濾網（`submitted_date`，含修訂版本）取得候選；官方來源以 RSS/Atom 找到日期後抓原文核對。

- `web_search` 首批查詢後即遭工具配額限制，因此**沒有**把它當完整覆蓋；後續以 arXiv 進階搜尋及官方 feed 為主。
- 官方日期來自原文頁面、JSON-LD 或官方 feed 的 `pubDate/datePublished`；`retrieved_at` 記為 `2026-12-26T21:13:15+08:00`。
- arXiv 均為預印本；註明已接受者只表示來源自述，本 lane 未重新審稿。官方文章屬廠商工程證據，未獨立重現其效果量。
- **沒有**讀取或修改其他 lane、AES 主體或任何非指定目錄的檔案。

---

## 2. 八條高信心裁決（Evidence／反證限制／AES 意義）

### R1｜終止判決必須雙軌：品質閘門判成功，停機控制器只判「不得再自動跑」

**裁決**：`ACCEPTED` 的必要條件是 outcome predicate、事先登錄的 verifier(s) 與可驗收 artifact/receipt；`no-progress / budget / family / UNKNOWN / escalation` 不得覆寫為成功。停止規則可以是 quality-blind，但成功規則不能是 quality-blind。

**Evidence**

- 研究直接證明品質盲偵測器只能估「品質還可能改多少」，不能判定品質正在升或降；LoopStop 把 rejected round 當零幅更新，適合偵測 settling，但不提供正確性證明。[S01]
- 驗證迴圈在局部看似無害，仍可因下游條件反轉而傷害原本正確輸出；作者以 Lean 4 驗證核心定理，並區分 fixed-round 與 first-accept 的停止條件。[S02]
- 官方骨架把「達到使用者目標」與 iteration/time/token caps、human escalation 分開；超過上限時要求總結目前位置再升級。[S25]
- OpenAI Control Room 將停止機制放在 inference layer，且服務失效時 fail closed，不是依賴可能出錯的 workload code 自己停。[S28]
- 即使 verifier 分數固定，呈現方式也會改變 accept/revise；explicit verdict 可降 false accept，但分數被全面替換後增益大幅縮水，故收據必須保存 verifier 版本與原始判讀。[S04]
- 在重播的自主實驗 accept rules 中，best-of-one 保留 45.8% 的完全中性候選，逐次偷看則把名目 5% 的誤接受提高到 11.4%；接受判決因此必須是分離且可校正的統計收據，不能與「這輪先停」共用一個布林值。[S07]

**反證／限制**

- 太早停會放棄後續修復；固定輪數又會在已收斂後浪費 compute。[S01][S06]
- GSM8K 探索實驗中，一輪生成與多種驗證迴圈觀察到的 accuracy 相同而一輪成本最低；故「多驗證幾輪必更好」不成立。[S02]
- 所有這些來源都**沒有**證明「停止即正確」；AES 不能把 LoopStop 類訊號接成 ACCEPT。

**AES 落點**：`AES_STOP_DECISION_V1.verdict` 與 `acceptance_digest` 分欄；沒有 `ACCEPTANCE_BINDING` 就只能是 `STOPPED_*`。狀態為 `ACCEPTED` 時必須有 outcome predicate receipt 與 evidence digest。

---

### R2｜先預留複合硬預算，再按步前扣；單一 step cap、token cap 或多數決都不夠

**裁決**：每個 mission 開跑前同時設定 `max_steps`、`max_tool_calls`、`max_tokens`、`max_wall_seconds`、`max_cost`、`max_rounds`、`max_attempts_per_effect`，任一耗盡即硬停（可進 graceful-degrade／escalation）。授權、推理或工具請求前要先扣保留額；剩額不足最後一次 wrap-up 或 reconciliation 時不得再開新分支。

**Evidence**

- AWS 直接列 iteration cap、timeout budget、transient/permanent error 分類與 human path 為反無限迴圈四件事，並說 3–5 iterations 是常見生產設定而非自然定律；超過後要總結再升級。[S25]
- MeterRouter 把每筆查詢的金錢上限作為路由與 termination 的顯式條件，結果「rarely exceeding」而非保證零超支，故仍要事前授權與超支 receipt。[S15]
- Budget-Conditioned Operator Scheduling 指出 repair/mutation 需要較大 prompt 保留量；保留不足時即使還有 candidate slot 也必須終止搜尋，且歷史 lock 仍漏掉 25/76 失敗。[S24]
- OpenAI 把終止實作在 inference layer，每個 inference request 都做授權；但授權快取造成最多 35 秒停止延遲，說明外部硬停仍要量停止延遲。[S28]
- RADE 把 inference、retry、oversight、priced failure cost 與不可定價的 hard budgets 放在同一部署目標，而非只看平均 token。[S13]

**反證／限制**

- **預算上限不是 liveness 保證**：敵意 delegation 可把 completion threshold 吊在剛好不可達處，單靠 budget cap 無效；URL 通道需 stagnation stop／threshold perturbation 才把 AILD 降到 0%。[S03]
- MeterRouter、BCOS 與 Control Room 都是特定系統；3–5 輪、金額、token 或 35 秒皆不能直接當 AES 常數。
- AES 的 token/cost/wall telemetry 未量時是 `UNKNOWN`，不可當 0；未知成本不能默許繼續。[S13]

**AES 落點**：`budget_reservation` 必在 `step_begin`/tool dispatch 前原子提交；記錄 measured、reserved、remaining、overrun；所有硬上限不可由 child/worker 修改。

---

### R3｜無進展用正規化狀態—動作—結果指紋；停機只觸發路由，不觸發完成

**裁決**：每個 loop step 產生 canonical signature，至少含 `state_digest`、`action_digest`、`tool/result_digest`、`verifier_verdict`、`failure_family_id`；排除時間戳與臨時路徑。預先固定 `N_progress`；預設採 AES 現有 `no_progress_guard(max_repeats=3)` 的 3 次，但屬本地政策值，不是普世最佳值。達 N 次先 `SWITCH_STRATEGY`，策略額度耗盡才 `STOPPED_NO_PROGRESS`。

**Evidence**

- LoopRoute 以 recurring state-action pairs 作為 stall 訊號，於偵測後才叫 LLM 介入，成功降低無差別高階模型開銷；這支持 state-action 指紋，但不支持只比對最終自然語言。[S05]
- LoopStop 對 artifact sketch 的 coherence 與 rejected=zero-update 做累積，跨多類 loop 比 adaptive baselines 更早達到較高品質；探測訊號本質仍 quality-blind。[S01]
- TokenEconomizer 先由 judge 判「真 stuck 或仍 progress」；stuck 時只給不同作法的短註記，再 stuck 仍交開發者，不把停機誤寫成成功。[S27]
- RFC 級 formal termination 研究表明迴圈終止可由 ranking function／symbolic verifier 發出證書；AES 若要認 `epsilon` 或 fixed-point，也要有可重播的單調度量，不能憑「看起來穩定」。[S21][S22]

**反證／限制**

- 敵意 URL delegation 下 early abort 仍留 5–20% residual，D-MTD 才在 enforced regimes 降到 0；單看 stagnation 可能足夠停，不足以答對。[S03]
- 品質盲探測器無法分辨品質方向；settling 可能停在較差狀態。[S01]
- 「N=3」與「N=2」誰較優，窗口內沒有跨軟體工程任務的普遍證據，該精確最優性為 `INSUFFICIENT`。

**AES 落點**：`no_progress_guard` 由「已存在但未接進 src 呼叫鏈」升為 loop step 前置／後置必經判定；指紋演算法版本入 policy digest。

---

### R4｜同一 failure family 重現即換策略／升級，禁止同一拼法第三次

**裁決**：以穩定 `family_id`（規則／不變量／失敗機制，不是錯誤字串 hash）計數。**同一 family 連續 2 個 blocked 收據即 `ESCALATE_FAMILY`**：不得再 patch 同一實例，必要條件是 RCA、策略變更 receipt、獨立 reviewer 或人工決策。這與現有 ROADMAP「同族第 2 次 blocking」及 AES `record_strategy` 每次 root cause 最多 2 策略、`RoundGuard max_rounds<=3` 對齊。

**Evidence**

- TokenEconomizer 的 failure-loop intervention 在仍 stuck 後通知開發者，而不是無限重送同一策略；全插件報告 savings 也計入自身 judge 成本。[S27]
- GPT-4o 首答後再問同模型，答對率由新題 87.0% 降到 20.8%；三次失敗後同模型 7.4%、人 55.9%（全體樣本口徑），顯示重複同源會累積相關錯誤。[S10]
- 「同一模型多次同意」可形成 self-reinforcing safety failure；來源隔離的 SafeGate 才改善安全終止，重述自身 claim 不是外部確認。[S11]
- self-correcting SQL 對失敗先分類四類、提供針對性 correction context，明言「not simply retry with same query」，並在 attempt > 3 回 `max_retries`。[S34]
- 驗證迴圈的局部非害檢查不必然在 DAG 全局成立，硬重跑同一局部修補不能替代 placement／family 修正。[S02]

**反證／限制**

- 人不是必勝：數學題在第一次錯後，再問模型與問人為 32.7% vs 32.4%（幾乎平手）；換第二來源價值取決於 overlap 與是否有測試確認失敗。[S10]
- 有些成功需要換姿勢再試；來源支持的是**換策略／證據**，不是「所有 retry 都禁止」。[S10][S34]
- 2 次 family 熔斷與現有 ROADMAP 一致，但外部來源未給跨任務最優截止，該數值屬 AES 本地政策。

**AES 落點**：`family_id`、`consecutive_blocking`、`strategy_digest`、`rca_ref`、`independent_verdict` 進入 `AES_STOP_DECISION_V1`；`record_strategy` 失敗回傳成硬停／升級。

---

### R5｜Effect 安全優先於重試：`UNKNOWN` 隔離、穩定 operation ID、權威對帳、postcondition

**裁決**：任何 state-changing call 先建立邏輯 `effect_id`（scope＋goal＋logical operation）。逾時、斷線、崩潰、失聯而無法證明是否落地時進 `UNKNOWN`；`UNKNOWN` 禁止重送，也禁止視為成功，只能查權威擁有者／冪等 receipt 後 reconcile 成 `APPLIED` 或 `NOT_APPLIED`。對帳逾期才 human escalation。重複呼叫偵測只是輔助訊號，不能當 effect 安全證明。

**Evidence**

- Datadog 生產事故指出 runtime／queue／workflow／service client 都能重送已成功動作；`outcome-unknown` 不允許假設成功或失敗，retry 必須重用 operation ID，action 的權威擁有者才可確認結果；文中稱 2026-09 研究裡 agent 在重複動作案例有 90% 自報成功。[S26]
- AppWorld 分層抽樣：145/200 是部分執行；可判定結果者 30/143 為有害 recovery，加權 24.6%；三分之二是重複 effect。只找 repeated calls 可抓 75% duplicate、但只抓 41% all harm。[S08]
- 模型自供 idempotency ID 在小型 pilot 未見可偵測降害，因它對同一操作發新 ID；以 call content 反事實比對會誤匹配 30 個任務所需寫入，證明內容 hash 單獨也會誤殺／誤合。[S08]
- `Safe Continuation` 將 timeout 隱藏 effect、crash 遺失 invocation、stale read、terminal report 與世界不一致列為 operational ambiguity；effect-aware interface 與 postcondition verification 分別降低 duplicate／unsafe commit 與錯誤 terminal claim。[S09]
- ETAS 把 escaping effects、persistent effect-request summaries、residual dynamic monitor 分開，表示「handler 已處理」不得抹掉 effect request 紀錄。[S18]
- Datadog AI Gateway 在 model 外、依 tool 參數與先前結果做 deterministic allow/block，先 monitor-only 再開阻擋，且保留每決策。[S33]

**反證／限制**

- Datadog 方案依賴外部服務實作冪等與穩定 ID；沒有這兩個前提，coordination layer 只能偵測不能防止。[S26]
- 重複呼叫規則漏掉很多有害 recovery；post-hoc read-back 也有可觀察性成本與 eventual consistency。[S08][S31]
- 這是 effect termination／recovery 規則，不代表每一次工具錯誤都應立即人工；可證明 `NOT_APPLIED` 且屬 transient 才可依政策有限重試。

**AES 落點**：現有 `effects_v2.py` 的 `UNKNOWN_BLOCKS_RECONCILE`、`NOT_APPLIED` 僅一次重試可保留；新增 operation ID 重用驗證、對帳 owner/期限、postcondition verifier 與 reconcile escalation receipt。不得用 model 生成的新 UUID 當穩定 operation ID。

---

### R6｜Human escalation 是風險條件式狀態，不是信心純量或失敗次數的飾詞

**裁決**：自動接受／繼續只在**合取條件**全成立時發生：低不可逆性、非保護類、可逆、證據新鮮、verifier 通過、風險低於 hard floor、無 `UNKNOWN`、成本內。信心分數只可當其中一項，且必須分別監控 auto-approved region 的 selective risk、false accept、false reject、over-escalation 與 human review load。

**Evidence**

- BankGateBench 把法規／政策轉成 executable escalation rules；最佳模型只解 46.6% perturbation sets，最強模型之一漏掉 26.7% 應核准案件，另一過度升級 25.5% 可自動案件；個別 scenario 看似高分不代表一致性。[S14]
- confidence-gated permission 的 advisory channel 被污染時，calibrated aggregate 可保持平坦而 auto-approve region 的 selective risk 約升四倍；防禦要用 recorded first-party decisions 而非再問同源 judge。[S12]
- Elastic SOC 只讓 AI 自動關案 12%；條件是 medium severity、benign verdict、AI confidence ≥90%、common alert type、且與人工已關相似案例五項全真，且 auto-closed cases 永不成為後續歷史。[S29]
- Elastic 的不可逆 AWS containment 在 analyst 明確核准前「nothing changes」，核准後再向 AWS read-back；讀回不符即失敗。[S30]
- RADE 把人審成本、retry、oversight 與不可定價 hard budgets 同列；OpenAI 對 agent-mediated research 的量測顯示人可能未理解 agent 決策（自述不確定 43%，嘗試題正確 45%），所以「已升級」不等於「已被理解」。[S13][S32]
- SOC Alert-Bench 24,960 investigations 顯示更多 compute≠更好 triage；空搜尋結果越多越易誤關攻擊告警，且決策覆寫多數把正確改錯，因此必須以 trajectory 而非只看最後選項評分。[S23]

**反證／限制**

- confidence 不是無用：在已分佈內且經驗證的窄帶可有效（MeterRouter／Elastic），問題是把它當唯一充分條件。[S15][S29]
- 人審會成為瓶頸且可能誤解；「一律升級」同樣浪費 budget。[S32]
- 沒有證據支持所有任務共用同一個 confidence 門檻；90% 是 Elastic 的 30 天 SOC 標定值。

**AES 落點**：`risk_class`、`irreversibility`、`reviewed_case_precedent`、`auto_region_selective_risk` 進 policy；`ESCALATED_HUMAN` 需 decision trace、unresolved risks、evidence digest 與 timeout→degrade 規則。

---

### R7｜ε／fixed-point 只可用於有數學定義 residual 的迭代子系統，不能外推成任務完成

**裁決**：只有當子系統預先定義可計算度量 `m_k`、容忍 `ε`、單調／收縮條件或 ranking certificate，且輸出仍經外部 outcome verifier，才可用 `|m_k−m*|<ε` 或 `m_k=m_{k+1}` 作停止。對開放式語義任務，`ε` 必須是 outcome predicate 的量化 margin；沒有 margin 時只能依 R1/R3，不得借數值 tolerance 冒充。

**Evidence**

- CAMPS 證明 root solver 回報 successful 的每個輸出滿足由 stopping tolerance 與 root precision 設定的 backward-error bound；這是 residual guarantee，不是 task correctness。[S19]
- DEQ-Stereo 把固定 unroll 改成 implicit fixed point，adaptive termination 是 video stereo domain；沒有收斂保證的一般語義迴圈不可照搬。[S20]
- RAINFALL 以 ranking function＋symbolic verifier 的 generate-verify-refine 解 333/358 terminating C programs；接受的是 verified certificate，不是 LLM 自稱終止。[S22]
- VeRAPAk 對 partitioning engine 用 Dafny 證 termination/correctness，再以 contract-aware fuzz 縮語義 gap；SMT resource exhaustion 被列為真實非終止風險。[S21]
- Belief-Delta 以證據錨定的收斂準則取代固定 3 輪，降低 over-iteration，但仍保留 independent NLI audit，且其 hallucination 率 21.7% 未歸零。[S06]

**反證／限制**

- 品質盲 detector 即使看到穩定也不能判斷品質方向。[S01]
- residual bound 對病態條件數可能失效，CAMPS 明示 ill-conditioned 時 FP32 correction 失敗並轉回 FP64。[S19]
- 這些方法均是數值、影像、C/verifier 領域；**對 AES 語義迴圈的普遍 ε 定理為 NO_MATCH**。

**AES 落點**：policy 內每個 iteration domain 分開登錄 `metric_type = residual|belief_delta|state_signature|outcome_margin`、`epsilon`、`min_delta`、`certificate_verifier`；absence→`INSUFFICIENT`，不自動降成 heuristic success。

---

### R8｜Graceful degrade 要交出「誠實的部分成果＋缺口」，不是靜默截斷或成功；checkpoint 必須含權威 tool state

**裁決**：停機或 budget 將盡時，可輸出 `DEGRADED_PARTIAL`：保留已完成 artifact、列出未執行／失敗批次、明確 critical omissions、已完成與未完成 invariant、最後安全續跑點（checkpoint/receipt）。它**永不**標 `ACCEPTED`；若保護類 invariant 不保或無法指出缺口，只能 `BLOCKED`／`ESCALATED_HUMAN`。

**Evidence**

- COGLOAD-B 過載時只有 37% 輸出有效，且沒有 run 宣告省略批次；HAP 把有效輸出與明示遺漏都升到 87%，但只保留 40% task。checkpoint-resume 救回 92% 原始批次，fresh retry 只 30%。[S16]
- session crash 實驗中，含 tool results 的 conversation snapshot 可無損恢復；沒有 snapshot 的恢復在 TauBench/AppWorld 只有 78%/95% 成功且多耗 22–25% tokens，主因重做。[S17]
- AWS resilience 指出工具成功仍可能帶壞資料，agent 會自信回答且不承認 degraded；只監控 HTTP/availability 會看到 0 error。[S31]
- Elastic containment 讀回不符就失敗，而不是寫成功收據；顯示 degrade/failure receipt 必須由外部 read-back 判定。[S30]

**反證／限制**

- HAP 只保 40% 任務，令人「知道缺什麼」不等於任務近乎完成；partial 的正當用途是保留可恢復工作與安全交接，不是遮掩低品質。
- checkpoint 完整性依 workload：若進度只存在對話或尚未由權威服務持久化，快照仍不足。[S17]

**AES 落點**：`AES_DEGRADE_RECEIPT_V1` 要指向 artifact digest、completed/omitted 清單、critical invariant 狀態、resume cursor 與不可自動續跑原因。

---

## 3. 準則交叉比對與優先序

| 準則 | 性質 | 能單獨判 ACCEPT？ | 必須搭配 | 主要反例 |
|---|---|---:|---|---|
| 誤差 < ε／residual | 子系統數值收斂 | 否 | domain metric、外部 outcome verifier | 條件數失敗；語義任務無通用 ε [S19][S01] |
| 連續 N 次狀態／輸出不變 | 停滯偵測 | 否 | state-action signature、策略路由、品質閘門 | 停在錯答案；early abort 仍有殘餘 [S01][S03] |
| family 重現 | 策略失效訊號 | 否 | family_id、RCA、換策略、獨立審查 | 人非必勝、超參數重試非萬用 [S10] |
| max steps/token/wall/cost | 資源硬界 | 否 | 前置預留、外部授權、degrade/escalate | 被抓 liveness 時 cap 無效；授權延遲 [S03][S28] |
| repeated effect／UNKNOWN | 狀態安全閘門 | 否 | operation ID、權威對帳、postcondition | repeated-call 只抓 41% harm [S08] |
| confidence／risk escalation | 分配人審／自主權 | 否 | 合取風險政策、selective-risk 監控 | poisoning、over-escalation [S12][S14] |
| graceful degrade | 停機後的交付型態 | 否 | omission 清單、checkpoint、receipt | 只有 40% 任務保留 [S16] |

**執行優先序（硬性）**

1. **保護不變量／effect 安全**：`UNKNOWN`、未授權 mutation、保護類 severity、postcondition 不成立 → 立即禁止續跑。
2. **品質成功**：所有必要 outcome predicate 與獨立 acceptance receipt 成立 → `ACCEPTED`。
3. **硬預算**：任一 cap 將耗盡 → 不再開新分支，留 reconciliation／wrap-up 保留額。
4. **family／stall**：family 第 2 次 blocked → RCA／換策略／人工；stall 達 N → 換策略，額度用完才停。
5. **可恢復的部分交付**：在 1–4 均不禁止下生成 `DEGRADED_PARTIAL`；否則 `BLOCKED`。

---

## 4. Additive Contract

### 4.1 `AES_LOOP_POLICY_V1`（開跑前封存）

```json
{
  "schema": "aes.loop_policy.v1",
  "policy_digest": "<sha256 canonical policy>",
  "scope_digest": "<sha256>",
  "outcome_predicate_digest": "<sha256>",
  "allowed_verifiers": ["<verifier id + version + digest>"],
  "budgets": {
    "max_steps": 5,
    "max_rounds": 3,
    "max_tool_calls": 10,
    "max_tokens": 200000,
    "max_wall_seconds": 900,
    "max_cost": 10.0,
    "wrapup_reserve_ratio": 0.15
  },
  "progress": {
    "signature_fields": ["state_digest", "action_digest", "result_digest", "verifier_verdict", "family_id"],
    "normalizer_version": "1",
    "max_repeats": 3,
    "route_on_threshold": "SWITCH_STRATEGY_THEN_ESCALATE"
  },
  "failure_family": {"max_consecutive_blocking": 2, "on_threshold": "ESCALATE_REQUIRE_RCA_AND_STRATEGY_CHANGE"},
  "effect": {"max_retry_after_not_applied": 1, "unknown_requires_reconcile": true, "operation_id": "stable_logical_id", "reconcile_deadline_seconds": 120},
  "escalation": {"protected_risks": ["security", "irreversible_external_write", "claim_before_evidence", "unknown_effect"], "auto_accept_requires": ["outcome_receipt", "fresh_evidence", "no_unknown_effect", "risk_below_floor"]},
  "degrade": {"emit_omissions": true, "require_critical_invariant_status": true, "require_resume_cursor": true}
}
```

上述數字是**契約預設值／上限載體**，不是外部來源證明的最佳值；真正啟動時由 scope 與 risk policy 決定，且所有值進 `policy_digest`。

### 4.2 `AES_STOP_DECISION_V1`（每次終止／轉向必寫 immutable receipt）

```json
{
  "schema": "aes.stop_decision.v1",
  "mission_id": "<id>",
  "step": 4,
  "policy_digest": "<sha256>",
  "trigger": "OUTCOME_ACCEPTED|BUDGET_STEPS|BUDGET_TOKENS|BUDGET_WALL|BUDGET_COST|STAGNATION|FAMILY_REPEAT|EFFECT_UNKNOWN|HUMAN_ESCALATION|DEGRADE",
  "observed": {"budget_used": {}, "signature_repeats": [], "family_counts": {}},
  "verdict": "ACCEPTED|STOPPED_BUDGET|STOPPED_NO_PROGRESS|ESCALATED_FAMILY|BLOCKED_UNKNOWN|ESCALATED_HUMAN|DEGRADED_PARTIAL|BLOCKED",
  "acceptance_digest": null,
  "evidence_refs": ["<artifact/verifier/effect receipt digest>"],
  "next_permitted_action": "NONE|RECONCILE|RCA_AND_STRATEGY_CHANGE|HUMAN_REVIEW|RESUME_FROM_CURSOR"
}
```

**不變量**

1. `verdict=="ACCEPTED"` ⇔ `acceptance_digest` 指向新鮮、digest 相符且 outcome predicate PASS 的 receipt；其他 verdict 的 acceptance_digest 必 null。
2. `BLOCKED_UNKNOWN` 的 `next_permitted_action` 只能 `RECONCILE|HUMAN_REVIEW`；不得 `RETRY`。
3. 同一 `(policy_digest, mission_id, step)` 只可有一份 decision；重播同 digest 回原 receipt，不改寫。
4. worker 回傳的「我完成／我卡住」只是 observation，不直接改 state；state transition 由外部 guard 寫。
5. budget 扣款與 decision 同交易（或兩階段 reservation + settle），禁止先跑再補記。

### 4.3 狀態機（最小 additive）

```text
READY
  └─(precheck all budgets + policy digest)→ IN_FLIGHT
IN_FLIGHT ─(outcome predicate PASS + acceptance binding)→ ACCEPTED [terminal]
IN_FLIGHT ─(family_count>=2)→ ESCALATE_FAMILY [terminal until RCA/new policy]
IN_FLIGHT ─(signature_repeat>=N, strategy left)→ SWITCH_STRATEGY→ IN_FLIGHT
IN_FLIGHT ─(signature_repeat>=N, no strategy left)→ STOPPED_NO_PROGRESS→ DEGRADED_PARTIAL|BLOCKED
IN_FLIGHT ─(any hard budget exhausted)→ STOPPED_BUDGET→ DEGRADED_PARTIAL|ESCALATED_HUMAN
IN_FLIGHT ─(effect timeout/crash)→ BLOCKED_UNKNOWN
BLOCKED_UNKNOWN ─(authoritative APPLIED)→ ACCEPTED only if all other predicates pass
BLOCKED_UNKNOWN ─(authoritative NOT_APPLIED, retry budget left)→ IN_FLIGHT
BLOCKED_UNKNOWN ─(reconcile deadline/contradiction)→ ESCALATED_HUMAN
IN_FLIGHT ─(risk floor/irreversible/verifier conflict)→ ESCALATED_HUMAN
ESCALATED_HUMAN ─(approval + all predicates)→ ACCEPTED [terminal]
ESCALATED_HUMAN ─(reject/timeout)=→ DEGRADED_PARTIAL or CANCELLED [never ACCEPTED]
```

此狀態機與現有 `RoundGuard.begin/finish`、`effects_v2` 相容；新增的是把散落的 round/effect/no-progress 訊號合併為單一 `loop step` 決策與不可變 receipt，不新增第四 runtime 或 scheduler。

---

## 5. AES 具體工作包（Additive、可按序施工）

| WP | 內容 | 驗收（fail-closed） |
|---|---|---|
| **J3-WP1 Policy schema 與 baseline** | 在既有 CLI 加 `loop policy validate/seal`；封存 §4.1；把現行 `max_rounds=3`、effect 1 retry、二策略 cap 映射入 policy | 缺任一 budget/metric/risk floor、policy digest 不符、未知欄位→exit 非 0；child 不能改 policy |
| **J3-WP2 外部停止閘門與 budget reservation** | 在 inference/tool dispatch 前檢查並原子預留；每一步寫 `AES_STOP_DECISION_V1`；`UNKNOWN` telemetry 不當 0 | over-budget 必不回覆成功；沙盒注入昂貴呼叫無法繞過 cap；停止延遲有 receipt |
| **J3-WP3 Progress／family router** | 把 `no_progress_guard` 接入 `loop step`；正規化 signature；family counter 與 strategy/RCA 綁定 | 連續 N 同 signature 首觸發換策略；同 family 第 2 blocked 拒第三次 patch 並要求 RCA receipt；不產生 ACCEPTED |
| **J3-WP4 Effect UNKNOWN／idempotency** | operation ID 規則、reconcile owner/deadline、postcondition checker；與 `effects_v2` 接線 | timeout 後重送被拒；UNKNOWN 無對帳不得成功；錯 operation ID／錯參數被拒；reconcile 證據缺失→BLOCKED |
| **J3-WP5 Escalation／graceful degrade receipts** | 合取式風險政策、human decision trace、timeout 降級、omission/critical invariant/resume cursor receipt | 高風險／不可逆／UNKNOWN 必升級或隔離；degrade 永不 ACCEPTED；空 omission 清單但存在未完成工作時驗收失敗 |
| **J3-WP6 負向與回放測試** | 注入重複 effect、失聯成功、偽造 completion、預算邊界、no-progress 錯誤路由、verifier 降級、family 重現、人審未理解 | 每條規則必有不終止／假完成／重複副作用負測；歷史 replay 無 silent downgrade；所有新增測試進 CI（含 v1/tests） |

**最小合併切片（先做）**：J3-WP1＋WP2＋WP3。理由是 AES 已有 round cap、effect `UNKNOWN` 阻塞與 no-progress 函式，但若不先讓 policy 外部封存、扣款前置與 decision receipt 成形，後續只會變成更多可繞過的口頭規則。[S25][S26][S28]

---

## 6. 對 AES 現況的唯讀映射

- `AES/src/aes/round_guard.py` 已有：每 mission `max_rounds` 1..3、deadline、terminal state、`record_strategy` 每 root cause 最多 2 策略；`effect_begin` 對 `UNKNOWN` 拒絕重送、`NOT_APPLIED` 只再試一次；`finish(ACCEPTED)` 要 acceptance_digest 與 evidence_ref。**可直接承接 R1/R2/R4/R5**。
- `AES/src/aes/effects_v2.py` 已有 `normalize_telemetry` 把缺值當 `UNKNOWN`、`no_progress_guard(max_repeats=3)`、effect state 與 reconcile；唯讀掃描未見 `no_progress_guard` 在 `src/aes` 主路徑被呼叫，對照 `src/`／`scripts/` 仍屬**定義存在、執行鏈未接**。**R3 是接線工作，不是重造函式**。
- `AES/src/aes/jit_v1.py` 已有 context projection `budget` 欄位，但不等於硬性 reservation／停止延遲證明；**R2 需補執行層 receipt**。
- 本 lane **未**修改上述檔案，也**未**執行 AES runtime 測試；所有「應」皆為契約提案，不是已驗收。

---

## 7. NO_MATCH／INSUFFICIENT（不得冒充已驗證）

1. **SIEM 通用 termination controller**：`NO_MATCH`。查詢 Elastic、Microsoft Security、Google Cloud Security、IBM Security 等官方 feed 與 arXiv；Elastic 找到的是 SOC auto-close 的合取條件與 analysts approval-gated containment，不是通用 coding-loop 停止控制器。Splunk 與 Microsoft Sentinel TechCommunity feed 端點不可用（UNAVAILABLE），Azure RSS 逾時；不能把它們寫成 NO_MATCH。
2. **官方 compiler/標準的直接 LLM semantic loop termination criterion**：`NO_MATCH`。窗口內找到的是 formal ranking-function termination、verifier termination proof、數值 fixed-point/tolerance；只支持子系統 certificate，不支持「ε 直接等於任務完成」。
3. **直接的 `failure-family circuit breaker` 官方實作**：`NO_MATCH`。最接近的是 Microsoft Research failure-loop intervention、AES ROADMAP 與重複失敗研究；`family_id` 屬本地契設計。
4. **普遍最優 N（no-progress／family）**：`INSUFFICIENT`。來源只有 3、3–5 等局部設定；不能宣稱 N=2 或 N=3 是跨任務最佳。
5. **普遍最優 confidence/risk 門檻**：`INSUFFICIENT`。Elastic 的 90% 是 30 天 SOC 資料；BankGateBench 顯示模型間 false-escalation / missed-escalation 不同。
6. **AES 自身 false-completion、token/cost 降幅、停止延遲**：`INSUFFICIENT`。本 lane 唯讀，無 benchmark、fault injection 或 runtime mutation。
7. **SIEM／官方工程來源的「loop detection 演算法」**：`NO_MATCH`（通用門檻）；LoopRoute/LoopStop 等來自 arXiv，不是 SIEM 官方規範。

---

## 8. 來源索引（完整 metadata 見 `sources.json`）

| ID | 日期（窗口內） | 來源 |
|---|---|---|
| S01 | 2026-12-20 | Quality-Blind Detection of Settling in Agentic AI Loops |
| S02 | 2026-12-21 | Verification Loops in Agentic Workflows |
| S03 | 2026-12-06 | Livelock in the Agent Harness |
| S04 | 2026-12-11 | When Do Explicit Verifier Verdicts Help LLM Agents? |
| S05 | 2026-11-19 | Stop Going in Circles: Loop-Triggered Routing |
| S06 | 2026-11-20 | Beyond Self-Critique: Epistemic Convergence Control |
| S07 | 2026-12-10 | Your Research Loop Is Measuring Noise |
| S08 | 2026-11-23 | Agent Recovery Gone Wrong |
| S09 | 2026-12-01 | Safe Continuation in LLM Agents |
| S10 | 2026-12-20 | Ask the LLM Again or Ask Someone Else? |
| S11 | 2026-12-21 | Self-Reinforcing Safety Failures in LLM Agents |
| S12 | 2026-12-16（v2 12-21） | Aggregate Calibration Hides Oversight-Signal Forging |
| S13 | 2026-11-08 | RADE |
| S14 | 2026-12-02 | BankGateBench |
| S15 | 2026-11-25（v2 11-26） | MeterRouter |
| S16 | 2026-12-01 | Do AI Systems Zone Out? |
| S17 | 2026-11-30 | Measuring Session State Recovery for Crashed LLM Agents |
| S18 | 2026-11-14（v2） | ETAS: An Effect-Typed Language for Agent Systems |
| S19 | 2026-11-25 | CAMPS |
| S20 | 2026-11-06（v2） | DEQ-Stereo |
| S21 | 2026-11-30 | Proving Termination and Correctness … VeRAPAk |
| S22 | 2026-11-24（v2） | Ranking Function Generation with LLMs for Termination |
| S23 | 2026-12-04 | Benchmarking LLM Agents for SOC Alert Triage |
| S24 | 2026-12-09 | Budget-Conditioned Operator Scheduling |
| S25 | 2026-11-12 | AWS：Inside an enterprise AI agent |
| S26 | 2026-12-14 | Datadog：Design durable AI agents |
| S27 | 2026-11-16（rev 11-17） | Microsoft Research：TokenEconomizer |
| S28 | 2026-11-09 | OpenAI：Control Room |
| S29 | 2026-12-03 | Elastic：SOC auto-close 12% |
| S30 | 2026-12-04 | Elastic：AWS containment on analyst approval |
| S31 | 2026-11-18 | AWS：Resilience testing your agents |
| S32 | 2026-12-18 | OpenAI：Staying in the loop |
| S33 | 2026-12-16 | Datadog：AI Gateway tool policies |
| S34 | 2026-12-22 | AWS：Self-correcting Text-to-SQL |

