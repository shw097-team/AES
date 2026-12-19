# AES Capability Specification — `build-aes`（v0.4.0 / AMBP 2026.12.20-r4）

本規格為 AES v0.4.0 的規範性契約。`MUST`／`SHALL` 為必要條件；缺證據、tamper、skip 或未量測值不得視為 PASS。Owner 2026-12-20 撤回前版相對優勢比較需求與原意；本規格不含該目標，CEE 僅描述性比較。CKRS v0.5.0 為唯一基線；PA-ASES PRODUCT_HOLD／J5 pending、licenses PENDING、formal release NOT_AUTHORIZED、native Plan LIMITED 不變。

## ADDED Requirements

### Requirement: REQ-AES-001 — Profile、主權邊界與 plugins

AES SHALL 以 3 個既有 plugin（blueprint-compiler 0.3.4、fde-stack 0.1.0、CKRS 0.5.0）、單一 `aes-joint` profile 與 `python -m aes` CLI 組成；MUST NOT 新增第四 plugin、runtime、scheduler 或第二 canonical writer。`VERSION` MUST 為 `0.4.0`，`AMBP_REVISION` MUST 為 `2026.12.20-r4`；Main MUST 為唯一 canonical writer；CKRS runtime 不依賴 PA-ASES。

#### Scenario: 版本與 profile 可讀回
- **WHEN** 執行 `aes version`、`aes profile show` 或 `doctor`
- **THEN** 回傳 0.4.0／2026.12.20-r4、CKRS 0.5.0 與 profile 契約；doctor 唯讀且無失效項目

### Requirement: REQ-AES-002 — Host probe 與 portable ExecPlan fallback

Probe MUST 要求 goal、spawn、send、wait、close；plan 為 optional。缺 plan MUST 回 `ok=true`、AVAILABLE、`plan_available=false`、`plan_mode=portable_execplan_fallback`、`host_authenticity_verified=false`；缺必要 group MUST 回 `BLOCKED_HOST_CAPABILITY` 與 missing。

#### Scenario: 缺 native plan 或必要能力
- **WHEN** 以工具清單執行 `host-probe`
- **THEN** 缺 plan 時標 portable fallback；缺必要群組時 fail-closed，不得冒充 host attestation

### Requirement: REQ-AES-003 — ExecPlan DAG 與 write scope

ExecPlan MUST 驗證 plan_id、plan_version、goal_id、status、tasks；task id 唯一、依賴存在、拒 cycle、Kahn 拓樸序；無依賴序的跨 lane write scope 重疊 MUST 拒；GoalCard 與 plan goal_id MUST 一致。

#### Scenario: 合法 DAG 或重疊 scope
- **WHEN** 呼叫 `plan validate`
- **THEN** 合法 DAG 回 deterministic order；cycle、未知依賴、重複 id、重疊 scope 或 goal mismatch 非零拒絕

### Requirement: REQ-AES-004 — Legacy 0.6.x binding 僅歷史

v0.2 的 CKRS 0.6.1 binding 條文已被 REQ-017／019／021 取代；legacy 僅可作已保存反例證據的遷移稽核，activation MUST 拒絕 `AES_CKRS_BINDING_RECEIPT`，MUST NOT 作 active baseline。

#### Scenario: legacy activation
- **WHEN** 以 legacy binding 要求 activation
- **THEN** fail-closed 拒絕，不產生 active activation

### Requirement: REQ-AES-005 — 三輪 bounded delivery

delivery rounds MUST ≤3；round 1／2 FAILED→READY；ACCEPTED terminal；round 3 FAILED→EXHAUSTED；第 4 次 begin 拒；UNKNOWN→BLOCKED_UNKNOWN；resume／rename／replan MUST NOT 重置；逾期 ORDER MUST 拒。

#### Scenario: 三輪失敗、early stop 與 resume
- **WHEN** 執行 round state machine
- **THEN** 狀態與 rounds_used 符合契約，terminal 不得重開

### Requirement: REQ-AES-006 — Effect identity、reconcile 與策略上限

effect_id MUST 穩定且分離 attempt_id；APPLIED 冪等；UNKNOWN 未 reconcile 封鎖；NOT_APPLIED 恰一次重試；同 mission／root cause 最多 2 distinct strategies，第 3 個 `STRATEGY_CAP`。

#### Scenario: 重送、UNKNOWN 與第三策略
- **WHEN** 執行 effect／strategy API
- **THEN** 重送回 existing attempt；UNKNOWN 封鎖；第三策略拒

### Requirement: REQ-AES-007 — LaneMatrix 與隔離

CKRS full MUST 宣告 2–4 read-only lanes；active children ≤3；4 lanes 分波 `[3,1]`；canonical_writer=false；roles 限四種；lane_id 唯一；write scope 互斥；multi-lane 需 distinct worktree 與合法 base_commit；Python threads 不算 lanes。

#### Scenario: 四 lanes 與非法 lanes
- **WHEN** 呼叫 `lanes validate`
- **THEN** 合法 lanes 回 waves；重疊、重複、canonical writer、缺 worktree 等拒絕

### Requirement: REQ-AES-008 — Evidence axes 與誠實 receipt

provenance／independence／semantic_alignment／challenge MUST 分離；結構 receipt MUST 保留 `TEST_ENV_ONLY` 與 `host_authenticity_verified=false`；缺值 MUST 保留 MISSING／UNKNOWN／INSUFFICIENT，MUST NOT 當 0 或 true。

#### Scenario: 結構 receipt 與缺值
- **WHEN** 檢查 CKRS、host、CEE receipt
- **THEN** 無正式認證宣稱；缺值不被補成 PASS

### Requirement: REQ-AES-009 — CEE 描述性比較

CEE MUST 支援 preregister、status、seal-holdout、open-holdout、record-trial、evaluate；arms 至少 N／P／C／J；preregister 一次；trial cap／duplicate 拒；evaluate 只納完整配對並輸出描述性 metrics 與 legacy 觀測欄位；`claim_scope` MUST 恆為 `DESCRIPTIVE_ONLY`。

#### Scenario: CEE 完整流程
- **WHEN** 對 synthetic 或有效 study 執行 evaluate
- **THEN** 回傳描述性結果且 `claim_scope=DESCRIPTIVE_ONLY`；不作任何相對優勢主張

### Requirement: REQ-AES-010 — 讀取式組合與隔離

AES MUST NOT 寫入 PA-ASES_Workspace／CKRS_Workspace；runtime MUST NOT import pa_ases／ckrs；只以 CLI 或 read-only receipt 組合；AES 子代理 read_only=true、canonical_writer=false。

#### Scenario: 隔離掃描
- **WHEN** 掃描 src/aes import 與路徑
- **THEN** stdlib-only、無 forbidden import、無 upstream 寫入；原 workspace 無變更

### Requirement: REQ-AES-011 — Manifest、readback 與 rollback

Manifest MUST 以相對 POSIX 路徑、SHA-256、bytes 記錄；verify MUST 偵測 missing、unlisted、hash/bytes mismatch、unsafe path、duplicate、count/total；交付僅 private candidate；回滾可用 revert／前一 commit／flag-off；MUST NOT 宣正式 release。

#### Scenario: Manifest tamper 與 rollback
- **WHEN** build／verify manifest 並演練 rollback
- **THEN** 正常回 ok；任一篡改 fail-closed；rollback 路徑存在

### Requirement: REQ-AES-012 — 安全與無人值守

Secrets／credentials MUST NOT 入 repo、log、receipt、artifact 或 argv；憑證只由本機 helper／環境使用；CLI MUST 背景安全、非互動；push 前 MUST secret scan 且 0 findings。

#### Scenario: Secret scan
- **WHEN** 執行 `scripts/secret_scan.py`
- **THEN** 0 findings；無 token／憑證內容

### Requirement: REQ-AES-013 — Activation 強制閘門

Activation MUST 驗 GoalCard（M2–M4）、ACTIVE ExecPlan、LaneMatrix、HostCapabilityReceipt；register_activation MUST 每 mission 唯一，replay 冪等，不同 receipt `ACTIVATION_CONFLICT`；未登記的 round／effect begin MUST `ACTIVATION_REQUIRED`。

#### Scenario: 缺 activation 或衝突
- **WHEN** 執行 activation／round begin
- **THEN** 未登記拒；合法 receipt 成功；衝突拒

### Requirement: REQ-AES-014 — Effect mission scope

所有 effect API 與 CLI MUST 要 non-empty mission_id；缺 MUST `INVALID_SCOPE`／`BAD_ARGUMENTS`；跨 mission MUST `EFFECT_MISSION_MISMATCH`。

#### Scenario: 跨 mission effect
- **WHEN** 以另一 mission 操作 effect
- **THEN** fail-closed；不污染原 mission 狀態

### Requirement: REQ-AES-015 — CEE 完整性

Study MUST 重驗 prereg digest；trial 綁 registration digest；record 前 sealed holdout；evaluate 前 opened 且重驗 hash；MUST 有單 writer lock；confidence==1-alpha；pair_id strip；cost／tokens／wall 非負；synthetic evaluate `claim_scope=DESCRIPTIVE_ONLY`。

#### Scenario: Holdout／digest 篡改
- **WHEN** tamper state 或提前 evaluate
- **THEN** 以 CeeError 拒絕；synthetic 結果仍描述性

### Requirement: REQ-AES-016 — 契約與 CLI 硬化

Profile MUST 驗全欄位；scope 正規化與 traversal 拒；probe token 邊界；manifest exclude／self-exclude／symlink 防護；bundle 必要 5 成員、unique、role、安全路徑、digest；bridge root containment；argparse JSON error exit 2；`claim_status` 只允許 `native_plan_e2e`、`formal_release`，其他 key → `PROFILE_INVALID`。

#### Scenario: 退役 claim key 與契約篡改
- **WHEN** 載入含額外 claim key 的 profile
- **THEN** 回 `PROFILE_INVALID`；其他非法輸入各自 fail-closed

### Requirement: REQ-AES-017 — CKRS v0.5.0 baseline

Profile MUST pin CKRS 0.5.0 與 plugin tree `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`；0.6.1／0.6.2 MUST 視為 deprecated counterexamples 並拒作 active binding。

#### Scenario: CKRS 版本 pin
- **WHEN** 載入 profile 或作 legacy binding
- **THEN** 只接受 0.5.0；legacy 拒

### Requirement: REQ-AES-018 — P-1 Freeze & Import

P-1 MUST 保留 PA main 8a9493e／tree 54b886d 與 CKRS main 2ec7090／tree b48c570／plugin tree 6fbabda 的私有快照、baseline tag、SHA inventory；無 origin、無 cache/gitfile/secret；不改 plugin identity、不公開散布。

#### Scenario: P-1 快照核對
- **WHEN** 比對 freeze manifests 與上游
- **THEN** tree／plugin tree／inventory 一致；remote origin 已移除

### Requirement: REQ-AES-019 — CKRS v0.5 read-only bridge

Bridge MUST 驗 brief↔JIT、必要 JIT 節點、triggered O6、query-summary、report-audit、delivery-manifest 與 canonical report hash；輸出 `AES_CKRS_V050_BINDING_RECEIPT`、`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`；遇 legacy 0.6.x artifact 即拒。

#### Scenario: v0.5 run binding
- **WHEN** 對 fresh v0.5 run 執行 `bind-ckrs-v050`
- **THEN** 合法 run 產生 receipt；tamper／缺件拒

### Requirement: REQ-AES-020 — GoalKey 與 ACCEPTED binding

goal_key MUST 為 stable 64-hex；新 mission／binding alias 重用 key MUST `GOAL_KEY_CONFLICT`；ACCEPTED MUST 有 64-hex acceptance_digest 與非空 evidence_ref，缺 MUST `ACCEPTANCE_EVIDENCE_REQUIRED` 且保持 IN_FLIGHT。

#### Scenario: GoalKey alias 與缺驗收證據
- **WHEN** 重開同 key mission 或空證據 ACCEPTED
- **THEN** fail-closed；既有 rounds 不重置

### Requirement: REQ-AES-021 — Activation 消費 CKRS binding 與 live doctor

M2–M4 `--ckrs-full` MUST 有 v0.5 binding，缺 `CKRS_BINDING_REQUIRED`；M1 MUST single_lane_reason；doctor `--ckrs-root` MUST 比較 name／version／plugin tree／runtime_dependency，未提供標 NOT_PROVIDED，不符回 ok=false。

#### Scenario: CKRS full 缺件與 live doctor
- **WHEN** 執行 activation／doctor live
- **THEN** 缺件拒；live 相符才回 `VERIFIED_READBACK`

### Requirement: REQ-AES-022 — CEE provenance gate

非 synthetic trial MUST 有 telemetry_verified=true、非空 raw_ref 與 judge_provenance（judge_id、independent_of_maker=true、raw_ref）；缺／錯型 MUST `EVIDENCE_UNVERIFIED`；輸出僅描述性。

#### Scenario: 缺 provenance
- **WHEN** evaluate 非 synthetic 無 provenance trials
- **THEN** verdict EVIDENCE_UNVERIFIED、G0 false、claim_scope DESCRIPTIVE_ONLY

### Requirement: REQ-AES-023 — AMBP r4 與 bounded LOOP

AMBP sources r4 MUST 經 PA-ASES Blueprint Compiler 編成四 PACK、dag、discovery、bundle；bundle 驗證；工程 LOOP ≤5、product L3 ≤3，分層。

#### Scenario: AMBP r4 與 LOOP 記錄
- **WHEN** bundle-info／verify 與 LOOP log 檢查
- **THEN** digest／成員正確；iterations 1..N≤5 且含完整階段

### Requirement: REQ-AES-024 — 交付證據與不變邊界

交付 MUST 有 pytest raw、E2E、fresh review、secret scan、manifest、build/install 或 rollback、push readback 與 clean clone；PA PRODUCT_HOLD／J5、licenses、native Plan LIMITED、formal release NOT_AUTHORIZED MUST 不變。

#### Scenario: 交付驗證
- **WHEN** 執行 delivery checklist
- **THEN** 證據完整；邊界未放寬

### Requirement: REQ-AES-025 — Owner 撤回前版需求

Owner 2026-12-20 撤回前版相對優勢比較需求與原意；現行 AMBP、profile、CEE、README、AGENTS、current docs MUST NOT 再要求或產生該目標；profile MUST 拒退役 key；CEE MUST 固定 DESCRIPTIVE_ONLY；歷史 evidence 保留並標示歷史。

#### Scenario: 退役需求不再存在
- **WHEN** 檢查 profile、CEE、現行 normative 文件
- **THEN** 無退役 claim key；所有 CEE 結果 DESCRIPTIVE_ONLY；現行文件不出現該需求
