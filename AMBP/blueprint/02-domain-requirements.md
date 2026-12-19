# 02 — Domain & Requirements（AES v0.4.0／AMBP 2026.12.20-r4）

## 1. 領域詞彙

| 詞彙 | 定義 |
|---|---|
| AES | Agentic Engineering Stack；PA-ASES × CKRS 的薄組合／路由契約 |
| AMBP | Agent-Ready Master Blueprint Package；GOAL、四 PACK、bundle、OpenSpec、acceptance、governance |
| GoalCard | mission 目標、約束、驗證、停止條件與來源 |
| ExecPlan | append-only 版本化計畫；plan_id、plan_version、goal_id、status、tasks |
| GoalKey | 穩定的 64-hex logical goal 索引；防止換 mission_id 重置三輪 |
| LaneMatrix | read-only lane 的角色、scope、worktree、agent；active children ≤3 |
| RoundGuard | 單一 SQLite 狀態權威；missions、rounds、strategies、effects、goal_bindings、activations |
| EffectIdentity | 穩定 `effect_id` 與次數型 `attempt_id` 分離 |
| AcceptanceBinding | ACCEPTED 必綁 64-hex acceptance_digest 與非空 evidence_ref |
| CEE | Comparative Evaluation Harness；描述性比較工具，`claim_scope="DESCRIPTIVE_ONLY"` |
| ProvenanceGate | 非 synthetic CEE trial 的 telemetry／raw_ref／judge provenance 驗證 |
| CKRS v0.5 Binding | brief↔JIT／audit／manifest／report 雜湊綁定的結構 receipt |
| TEST_ENV_ONLY | 本地結構／測試證據，不是正式資格、host authenticity 或 J5 |
| P-1 | `AES-PA-ASES` 與 `AES-CKRS` 私有凍結快照與 SHA inventory |

## 2. 不可變邊界

- 單一 Owner；Main 唯一 canonical writer。
- 3 plugins（blueprint-compiler 0.3.4、fde-stack 0.1.0、CKRS 0.5.0）＋單一 profile＋CLI；不得新增第四 plugin／runtime／scheduler。
- CKRS `v0.5.0` 唯一基線；`v0.6.1`／`v0.6.2` 僅失敗反例。
- upstream workspaces 與 `source` 唯讀；`src/aes` stdlib-only，不 import `pa_ases`／`ckrs`。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`；native Plan E2E `LIMITED`。
- Owner 已撤回前版相對優勢比較需求與原意，不得再列為需求或限制。

## 3. 規範需求

### REQ-AES-001 — Profile、主權與 plugin 邊界
Profile 與主權邊界：3 既有 plugin（0.3.4／0.1.0／**0.5.0**）＋單一 `aes-joint` 資料 profile＋`python -m aes`；無第四 plugin／runtime／scheduler；Main 單一 canonical writer；CKRS runtime 不依賴 PA-ASES。`VERSION="0.4.0"`、`AMBP_REVISION="2026.12.20-r4"`。

### REQ-AES-002 — Host probe 與 portable fallback
必要 tool groups 為 `goal/spawn/send/wait/close`；`plan` 可選。缺 plan → `plan_available=false`、`portable_execplan_fallback`、`LIMITED`、`host_authenticity_verified=false`；缺必要群組 → `BLOCKED_HOST_CAPABILITY`。Probe 是 caller 清單分類，不是 host attestation。

### REQ-AES-003 — ExecPlan／DAG 與 write scope
驗證 plan_id、plan_version、goal_id、status、tasks；id 唯一、依賴存在、拒絕 cycle、deterministic topological order；無依賴序的跨 lane write scope 重疊拒；GoalCard 與 plan 的 goal_id 必須一致。

### REQ-AES-004 — Legacy 0.6.1 binding（SUPERSEDED）
歷史 0.6.1 binding 已由 REQ-019／REQ-021 取代。`ckrs_bridge.py` 僅供已保存反例證據的遷移稽核；activation 不接受 `AES_CKRS_BINDING_RECEIPT`；0.6.x 不得作 active baseline。

### REQ-AES-005 — 三輪 bounded loop
delivery rounds 最多 3；round 1／2 FAILED→READY；ACCEPTED 立即 terminal；round 3 FAILED→EXHAUSTED；第 4 次 begin 拒；UNKNOWN→BLOCKED_UNKNOWN；resume／rename／replan 不重置。

### REQ-AES-006 — Effect identity、reconcile 與策略上限
effect_id 穩定且不含易變 plan／lane／attempt；attempt_id 分離；APPLIED 冪等；UNKNOWN 需非空 evidence reconcile；NOT_APPLIED 恰一次重試後 `RETRY_EXHAUSTED`；同 mission／root cause 最多 2 distinct strategies，第 3 個 `STRATEGY_CAP`。

### REQ-AES-007 — Lanes 與隔離
CKRS full 宣告 2–4 條 read-only lanes；shared active children ≤3；4 lanes 分波 `[3,1]`；canonical_writer=false；roles 限 researcher／implementer／reviewer／verifier_readonly；lane_id 唯一、write scope 互斥；multi-lane 需 distinct worktree 與有效 base_commit；Python threads 不算 lanes。

### REQ-AES-008 — 證據軸與誠實 receipt
provenance／independence／semantic_alignment／challenge 分離；結構 receipt 固定 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；MISSING／UNKNOWN／INSUFFICIENT 不升級為 VERIFIED；缺 telemetry 不當 0。

### REQ-AES-009 — CEE 描述性比較
`preregister` 一次、holdout seal／open 各一次、trial cap、duplicate 拒；evaluate 只在完整 N／P／C／J 配對輸出描述性 metrics 與 legacy 觀測欄位；`claim_scope` 固定 `DESCRIPTIVE_ONLY`。不作為任何相對優勢主張、需求或驗收條件。

### REQ-AES-010 — 讀取式組合與隔離
AES 不寫 upstream workspaces；runtime 不 import pa_ases／ckrs；只以 CLI／檔案 receipt 協作；tests 驗證隔離、stdlib-only、無 upstream 路徑寫入。

### REQ-AES-011 — 交付 manifest、讀回與回滾
manifest 以相對 POSIX 路徑、SHA-256、bytes 記錄；偵測 missing、unlisted、hash／bytes mismatch、unsafe path、duplicate、count／total；doctor 唯讀；交付為 private candidate；回滾用 revert／前版／flag-off；不宣正式 release／J5。

### REQ-AES-012 — 安全與無人值守
secrets 不入 repo／log／receipt／artifact／argv；憑證只由本機 helper／環境使用；CLI 背景安全、非互動；push 前 secret scan，違規 HOLD；不偽造簽章。

### REQ-AES-013 — Activation 強制閘門
M1–M4 需 ACTIVE ExecPlan 與 LaneMatrix；M2–M4 另需 GoalCard 與完整 HostCapabilityReceipt；activation validate 登記單一 active activation；replay 冪等、不同 receipt → `ACTIVATION_CONFLICT`；round／effect begin 未登記 → `ACTIVATION_REQUIRED`。

### REQ-AES-014 — Effect mission scope
所有 effect API／CLI 必填 `mission_id`；缺 → `INVALID_SCOPE`／`BAD_ARGUMENTS`；跨 mission → `EFFECT_MISSION_MISMATCH`；正常狀態機不變。

### REQ-AES-015 — CEE 完整性
每次載入重驗 prereg digest；trial 綁 registration_digest；record 前必須 sealed holdout；evaluate 前必須 opened 且重驗 sha256／bytes；單 writer lock `STUDY_BUSY`；confidence==1-alpha；pair_id strip；非負 cost／tokens／wall；synthetic evaluate `claim_scope="DESCRIPTIVE_ONLY"`。

### REQ-AES-016 — 契約硬化
Profile 全欄位驗證；scope 拒 absolute／drive／UNC／`..` 並正規化；probe token 邊界；manifest exclude／self-exclude／結構檢查／symlink 防護；bundle 必要 5 成員、unique、role、安全路徑、digest；bridge 限物件與 root containment；CLI argparse JSON 錯誤 exit 2；`claim_status` 僅允許 native_plan_e2e／formal_release，退役 key → `PROFILE_INVALID`。

### REQ-AES-017 — CKRS v0.5.0 baseline
profile 精確 pin blueprint-compiler 0.3.4、fde-stack 0.1.0、ckrs 0.5.0；plugin tree `6fbabda…`；0.6.1／0.6.2 legacy 一律拒絕，不作 active binding。

### REQ-AES-018 — P-1 Freeze & Import
`AES-PA-ASES` 來自 PA main 8a9493e／tree 54b886d；`AES-CKRS` 來自 CKRS main 2ec7090／tree b48c570／plugin tree 6fbabda；新 clone 無 origin、baseline tag、SHA-256 inventory、無 cache／gitfile／secret；不改 plugin identity；不公開散布。

### REQ-AES-019 — CKRS v0.5 read-only bridge
`bind-ckrs-v050` 驗 brief↔JIT、必要 JIT 節點與 triggered O6、query-summary、report-audit、delivery-manifest 全雜湊；輸出 `AES_CKRS_V050_BINDING_RECEIPT`（`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`）；遇 0.6.x 檔案即拒。

### REQ-AES-020 — 單一 Goal／Plan、goal_key 與 ACCEPTED 綁定
`goal_bindings` 阻止新 mission_id／alias 重用 goal_key；ACCEPTED 必填 64-hex acceptance_digest 與非空 evidence_ref；缺 → `ACCEPTANCE_EVIDENCE_REQUIRED` 並保持 IN_FLIGHT。

### REQ-AES-021 — Activation 真消費與 live CKRS
M2–M4 `--ckrs-full` 無 v0.5 binding → `CKRS_BINDING_REQUIRED`；M1 需 `single_lane_reason`；doctor `--ckrs-root` 比較 name／version／tree／runtime_dependency；未提供標 NOT_PROVIDED，不符 fail-closed。

### REQ-AES-022 — CEE provenance gate
非 synthetic trial 必備 telemetry_verified=true、非空 raw_ref、judge_provenance（judge_id、independent_of_maker=true、raw_ref）；缺／錯型 → `EVIDENCE_UNVERIFIED`；輸出僅作描述性比較。

### REQ-AES-023 — AMBP r4 與工具鏈
以 PA-ASES Blueprint Compiler 從 sources r4 重編四 PACK／dag／discovery／bundle；bundle 驗證；FDE 方法落地；工程 LOOP ≤5；product L3 delivery rounds ≤3，分層不混計。

### REQ-AES-024 — 交付與邊界
完整 pytest／E2E／fresh review／secret scan／manifest／build-install 或 rollback／push readback／clean clone 證據；憑證僅本機 helper；PA PRODUCT_HOLD／J5、license PENDING、native Plan LIMITED、formal release NOT_AUTHORIZED 不變。

### REQ-AES-025 — 撤回前版相對優勢需求
Owner 2026-12-20 撤回前版相對優勢比較需求與原意：現行 AMBP requirements／acceptance、profile claim_status、CEE 與 README／AGENTS／current docs 不得再要求或產生該目標；profile 不得含退役 claim key；CEE 輸出固定 `DESCRIPTIVE_ONLY`；歷史 evidence 留原樣並標示歷史。

## 4. 驗收與追溯

- 36 個 acceptance cases 見 `AMBP/acceptance/cases.tsv`。
- REQ-001..025 必須在 `AMBP/openspec/changes/build-aes/specs/aes/spec.md` 出現。
- `sources.json`、bundle、OpenSpec、四 PACK 與 acceptance 必須版本與案數一致：r4／25 REQ／27 DAG／36 AC。
