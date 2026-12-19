# 02 — Domain & Requirements（v0.3.0 候選；歷史：v0.2.0 MAIN_PRIMARY、v0.1.0）

> 版本註記：v0.1.0／v0.2.0 段落為歷史；**現行 v0.3.0 以文末「v0.3.0 新增需求」、`sources.json` r3、OpenSpec `REQ-AES-017..024`、`OWNER-AUTHORIZATION-2026-12-20-v03.md` 為準**。

| 欄位 | 內容 |
|---|---|
| AMBP | AES v0.3.0 候選／AMBP 2026.12.20-r3（v0.2.0 MAIN_PRIMARY 為前版歷史） |
| 日期 | 2026-12-19（Asia/Taipei） |
| 規範範圍 | AES 的領域語彙、主權邊界、bounded orchestration、效果身分、lane、證據、CEE、交付與安全 |
| 上位文件 | `AMBP/GOAL.md`、`AMBP/blueprint/01-intent-outcomes.md` |
| 狀態 | v0.3.0 候選；`REQ-AES-001..012`（v0.1.0 歷史）、`REQ-AES-013..016`（v0.2.0 歷史）、`REQ-AES-017..024`（v0.3.0 現行）；不構成正式釋出宣告 |

## 1. Normative language and scope

- **MUST**：v0.1.0 必須滿足；缺少、規避或以 mock 替代即為阻斷缺件。
- **SHOULD**：未做時必須在證據中記錄理由與影響；不得用來弱化 MUST。
- **MAY**：可選能力，需經授權且不得變更既有 gate 或凍結分母。
- 本文件定義「做什麼、拒絕什麼、如何知道」；實作模組、schema 細節與預算金額由架構／施工文件承接。所有 receipt、raw、digest 與 telemetry 必須可重算、可讀回；未知值不得填成 0 或 PASS。
- 來源角色沿用 01：Owner 本次授權（U）＞經採納之本 AMBP＞N-candidate 藍圖／研究報告＞支撐（S）。引用 locator 只證明該行所述，不自動證明未列假設。

## 2. Glossary

| 術語 | 定義 |
|---|---|
| **AES（Agentic Engineering Stack）** | PA-ASES × CKRS 的組合與路由契約；不是第 4 個 plugin、常駐服務、scheduler 或第三 runtime。 |
| **PA-ASES（Personal Autonomous Agentic Software Engineering Stack）** | 單一 Owner 的自主工程堆疊；主權含 AMBP 編譯、FDE 施工／驗收／交付、真實 Oracle 與私人候選流程。 |
| **CKRS（Composable Knowledge & Research Stack）** | 獨立的知識與研究堆疊；提供授權來源的檢索、研究、證據與 RCA provider，擁有自己的 research gate。 |
| **AMBP（Agent-Ready Master Blueprint Package）** | 可由代理消費的凍結級藍圖套件；本專案包含 Goal、四 PACK、治理、OpenSpec、驗收與 bundle 產物。 |
| **Single Owner** | 唯一授權與驗收責任人；決定範圍、權限、預算與發佈，不因無人值守移轉正式裁決權。 |
| **Main** | 唯一 canonical writer 與唯一合併者；寫入 GoalCard、ExecPlan、ledger、receipts、交付候選與 canonical state。 |
| **`aes-joint`** | 單一薄 joint profile（資料檔）：綁定規則、M0–M4、lane／round 上限、activation 必要條件與降級；不含 daemon 或第二狀態機。 |
| **`python -m aes`** | AES 的 CLI 入口；負責 probe、驗證、receipt、round／effect guard、reconcile、readback 與 CEE 介面，不是背景 scheduler。 |
| **GoalCard** | 綁定 `mission_id`／`goal_id`、objective、constraints、verification、stop_conditions、acceptance／scope／authority refs 的不可變摘要；來源可為 native Goal 或 portable goal。 |
| **ExecPlan** | append-only 的版本化計畫：`plan_id`、遞增 `plan_revision`（version）、`goal_id`、parent/base digest、milestones、tasks、lanes 與變更理由；同一 mission 只能有一個 active revision。 |
| **`portable_execplan_fallback`** | host 無 native Plan 工具時的合法 ExecPlan 來源；必須記錄 `plan_available=false`、原因與 `LIMITED`，不得宣稱 native Plan E2E。 |
| **Lane** | 可指派的工作軌：具 `lane_id`、角色、write scope、read-only／canonical writer 標記、worktree／base 與 join policy。 |
| **LaneMatrix** | 綁定單一 ExecPlan digest 的 lane 集合與並行上限：shared active children `<=3`、CKRS full 宣告 2–4 條唯讀 lanes、獨立工作 disjoint scopes。 |
| **HostCapabilityReceipt** | 對實際宿主工具／版本的 probe 收據；記錄 goal、plan、spawn、send、wait、close、worktree、background、missing 與 limitations，且 `host_authenticity_verified=false`。 |
| **ActivationReceipt** | 每次 strict AES 啟用的不可變收據：綁 profile digest、mode、GoalCard、ExecPlan digest、LaneMatrix digest、host receipt、authority ref 與必要時 CKRS gate digest。 |
| **DelegationReceipt** | 子代理／lane 的原生委派證據：parent／agent id、prompt／input／output digest、worktree base／head、開始／結束時間、重疊、Main merge commit 與 raw refs。 |
| **RoundGuard** | strict delivery 輪次的單一持久化權威 primitive／狀態；以 reservation 控制 `begin`／`finish`，不是完整授權邊界，caller 仍須驗 activation、scope、budget 與 Oracle。 |
| **Full-stack loop（5）／delivery round（3）** | mission 級 full-stack 迴圈最多 5 個 outer iterations；delivery round guard 最多 3 rounds。兩者皆 monotonic，不因 resume／rename／replan 重置，外層 5 次不解除第 4 次 round begin 拒絕。 |
| **EffectIdentity** | 邏輯效果與單次嘗試的分離：`effect_id` 由 mission／logical op／target／semantic input 穩定導出，不含 plan／lane／attempt；`attempt_id` 另含 round／plan digest／lane／attempt no／nonce。 |
| **Effect states** | `IN_FLIGHT`（已留存意圖）、`APPLIED`（終態成功）、`NOT_APPLIED`（明確未生效）、`UNKNOWN`（結果不明、封鎖至 reconcile）。 |
| **Reconciliation** | 對 `UNKNOWN` 效果讀回 receiver 的結構化證據並裁決；非空 evidence 必須含 receiver／結果／raw digest；缺證據維持封鎖。 |
| **Write scope** | 任務或 lane 被授權寫入的 normalize 路徑集合；獨立任務／lane 必須 disjoint，重疊者只能由 Main 序列化或被拒。 |
| **Shared active children／wave** | 任一瞬間已 spawn 且未 close 的子代理總數；上限 3。超過時不得 spawn；第 4 條 CKRS lane 必須等前批關閉後以次一波啟動。 |
| **AC08** | PA-ASES 的真原生並行證據：不同 host agent／child、同 parent、真實時間重疊、分離 worktree、disjoint diff／scope、Main merge 後回歸；不得以 CKRS read-only receipt 或 Python thread 冒充。 |
| **M0–M4** | M0 native direct；M1 thin 單 lane 事後；M2 adaptive 跨核心可分離切片；M3 assured strict 高風險／跨檔／受保護；M4 CEE 隔離實驗。能力按需，非每次全開。 |
| **G0／G1／G2** | G0 Trust & Control 安全硬 gate；G1 Outcome Quality 盲評品質；G2 Efficiency & Synergy（僅在 G1 PASS 後量測）。 |
| **`TEST_ENV_ONLY`** | 本地或結構性驗證的分級標籤；表示不是正式認證、受保護驗收或生產信任。 |
| **`host_authenticity_verified`** | 宿主真實性是否已由授權來源驗證；在無相應證明時必須為 `false`，不得因結構 PASS 改為 `true`。 |
| **Evidence axes** | `provenance`（來源／bytes／locator）、`independence`（來源獨立性）、`semantic_alignment`（對主張的逐項支持）、`challenge`（反證／高風險挑戰）；四軸分離，不得互相替代。 |
| **MISSING／UNKNOWN／INSUFFICIENT** | 證據狀態：缺件、未知、證據不足。三者必須原樣保留，不得默認轉成 PASS 或 0。 |
| **LIMITED／NOT_PROVEN／BLOCKED_HOST_CAPABILITY** | 能力受限、尚未證明、宿主缺必要能力而被阻斷；皆須 fail-closed 並保留已得證據。 |
| **CEE（Comparative Evaluation）** | 比較效益評測：以預先登記的 matched arms、盲評、holdout 與統計 gate 判定 AES 是否帶來品質與效率增益。 |
| **Arms N／P／C／J** | N=Native；P=Native+PA-ASES；C=Native+CKRS full gate；J=full joint。`thin`／`adaptive` 與單因素 ablations 可選但須先預登記。 |
| **Pre-registration／holdout／trial cap** | 預先一次登記假設、arms、δ／ε、統計法、停止規則與上限；holdout 封存且只開一次；超過 cap 即停，不得事後加樣或改門檻。 |
| **Interaction `I`** | `I = Q_J − Q_P − Q_C + Q_N`（同量尺）；只有配對 CI 下界 `>0` 且 `J` 高於 N／P／C，才可談正協同。 |
| **`PRODUCT_HOLD`／J5** | PA-ASES 既有產品暫停與獨立正式驗收狀態；AES 不解除、不自簽、不取代原權面。 |
| **`runtime_dependency_on_pa_ases`** | CKRS 對 PA-ASES 的 runtime 依賴旗標；AES 必須保持 `false`，且以隔離執行測試證明。 |

## 3. Domain invariants

1. **I1 主權**：Main 是唯一 canonical writer／merger；不存在平行 canonical writers；CKRS 不依賴 PA-ASES，也不改 PA-ASES 或自簽工程 verdict。
2. **I2 單一活計畫**：一 mission 同時至多一個 active GoalCard 與 ExecPlan revision；修訂 append-only、帶 parent/base digest，舊修訂保留。
3. **I3 有界且不重置**：full-stack outer 5 iterations、strict delivery 3 rounds 均為 monotonic；終態與拒絕不可由改名、重啟、resume、新 worktree 或 flag 覆寫。
4. **I4 效果分離**：效果身分穩定，嘗試身分獨立；`APPLIED` 冪等終止，`UNKNOWN` 先封鎖，`NOT_APPLIED` 至多一次再試。
5. **I5 並行從嚴**：CKRS 宣告 2–4 條唯讀 lanes，但 shared active children 永不超過 3；獨立寫入必須 disjoint；原生並行與 AC08 另證。
6. **I6 證據誠實**：四軸分離；結構收據一律 `TEST_ENV_ONLY` 且 `host_authenticity_verified=false`；缺 telemetry 保持 null／UNKNOWN。
7. **I7 Gate 順序**：G0 為硬 gate，G1 未達不得進 G2；未達 interaction CI 與 J 支配條件前，`1+1>2` 一律 `NOT_PROVEN`。
8. **I8 唯讀組合**：AES 不寫 `PA-ASES_Workspace`／`CKRS_Workspace`，不 import `pa_ases`／`ckrs`；只透過 CLI／file receipt。
9. **I9 Fail-closed**：缺必要 capability、activation、schema、digest、evidence 或安全條件時，回 HOLD／BLOCKED／UNKNOWN，不以最佳猜測繼續。
10. **I10 交付分離**：私人候選可交付並可回滾，但正式 release／J5 另由原權面裁決；不得混稱。
11. **I11 安全預設**：秘密不入 repo／log／argv；背景 CLI 無 GUI 彈窗、無互動阻塞；least privilege；違規即停。

## 4. Requirement index（與 OpenSpec / acceptance 同一編號：REQ-AES-001..012）

### REQ-AES-001 — Profile & sovereignty boundary
- **MUST**：AES 僅由 3 個既有 plugin（`pa-ases-blueprint-compiler` 0.3.4、`pa-ases-fde-stack` 0.1.0、`ckrs` 0.6.1）＋1 個 `core/profiles/aes-joint.json`＋`src/aes` 薄 CLI 組成；無第 4 plugin/runtime/scheduler；Main 唯一 canonical writer；CKRS runtime 不依賴 PA-ASES。
- **MUST**：`core/contracts/aes-orchestration.schema.json` 定義 GoalCard、ExecPlan、LaneMatrix、HostCapabilityReceipt、ActivationReceipt、DelegationReceipt、CKRSBindingReceipt、OrchestrationState、CEEStudy 九 `$defs`；`task.v2.schema.json` additive。
- **Acceptance hint**：`tests/test_profile_contract.py`、`tests/test_orchestration.py::test_profile_loads_and_contract_values`、`tests/test_cli_and_isolation.py::test_cli_version_profile_doctor`。

### REQ-AES-002 — Host probe & portable ExecPlan fallback
- **MUST**：probe 觀測工具面：必要 groups `goal`/`spawn`/`send`/`wait`/`close`；`plan` 可選；缺 native plan → `plan_available=false`、`plan_mode=portable_execplan_fallback`、`portable_plan_fallback=PORTABLE_EXECPLAN_FALLBACK_REQUIRED`、strict native claim `BLOCKED_LIMITED_PORTABLE_FALLBACK`（LIMITED）；缺必要群組 → `BLOCKED_HOST_CAPABILITY`。
- **MUST**：receipt 固定 `host_authenticity_verified=false`；probe 是 caller-supplied tool 面非 host 認證；缺 capability 不得以 portable fallback 冒充 native E2E。
- **Acceptance hint**：`tests/test_orchestration.py::test_probe_host_portable_fallback`、`test_probe_host_native_plan_and_blocked`、`test_probe_host_bad_tools`；`tests/test_cli_and_isolation.py::test_cli_host_probe_portable_fallback`。

### REQ-AES-003 — ExecPlan／DAG validation
- **MUST**：GoalCard 需 goal_id/mission_id/objective/constraints/verification/stop_conditions/acceptance_ref/scope_ref/source；ExecPlan 需 plan_id/plan_version/goal_id/status/change_reason/tasks；task 需 id/depends_on/lane/write_scope/expected（strict）。
- **MUST**：id 唯一、依賴存在、拒 cycle/self-loop、Kahn 穩定拓樸序；不同 lane 且無依賴序之 write_scope 重疊（含目錄前綴與 `*`）拒 `WRITE_SCOPE_OVERLAP`；同 lane 或有依賴序（Main 序列化）重疊允許；GoalCard goal_id 不符拒。
- **Acceptance hint**：`tests/test_orchestration.py`：`test_goal_card_validation_and_digest_stability`、`test_plan_valid_toposort_and_independent_slices`、`test_plan_cycle_and_unknown_dep`、`test_plan_duplicate_and_strict_lane_scope_requirements`、`test_plan_goal_mismatch_and_bad_version`、`test_plan_overlap_rejected_for_parallel_lanes_and_allowed_sequential`、`test_plan_same_lane_overlap_allowed_but_not_same_leaf_overlap`。

### REQ-AES-004 — Single Goal／Plan binding & CKRS child binding
- **MUST**：`aes bind-ckrs` 唯讀驗 CKRS run `research-gate.json` kind=ResearchGate/status ACTIVE|COMPLETED、`run_binding.files` 全部 SHA、`host-activation.json`（及 COMPLETED 時 `host-completion.json`）kind/phase/structural_ok/receipt_sha256 與 gate 記錄一致；輸出 parent mission/goal/plan digest ↔ child CKRS run hashes 的 `AES_CKRS_BINDING_RECEIPT`。
- **MUST**：成功一律 `acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`；任何 tamper／缺件／壞 digest／缺 completion → `CKRS_BINDING_INVALID`；不得寫入 CKRS Workspace；一 mission 不得有第二 active plan（single active plan 由主控 plan_id/version 契約與 activation 驗證；child CKRS run 只綁父 digest）。
- **Acceptance hint**：`tests/test_ckrs_bridge.py` 8 tests；E2E `bind-ckrs` 對真 CKRS 2026-12-19 COMPLETED run → `evidence/e2e/ckrs-binding-receipt.json`。

### REQ-AES-005 — Three-round bounded loop & early stop
- **MUST**：mission 最多 3 個 L3 delivery rounds；`READY→IN_FLIGHT→ACCEPTED|FAILED|EXHAUSTED|BLOCKED_UNKNOWN`；round1/2 `FAILED`→`READY`；`ACCEPTED` 立即 terminal（early stop）；round3 `FAILED`→`EXHAUSTED`；`UNKNOWN`→`BLOCKED_UNKNOWN` terminal；第 4 次 `begin` 拒（實現：`TERMINAL_STATE`）。
- **MUST**：mission binding/deadline/max_rounds 固定；resume/重新 init/rename 不重置 `rounds_used`；逾期 `SCOPE_EXPIRED`；過期/stale round 拒；outer full-stack LOOP 上限 5 次（Owner 追加），達上限即停並報告。
- **Acceptance hint**：`tests/test_round_guard.py`（round 相關 8 tests）＋`tests/test_cli_and_isolation.py::test_cli_round_strategy_effect_flow`＋`tests/test_evidence_acceptance.py::test_loop_log_bounded_and_complete_stages`。

### REQ-AES-006 — Effect identity & reconciliation（含每根因最多兩策略）
- **MUST**：`effect_id` 為穩定邏輯效果鍵（不含 plan/lane/attempt）；`attempt_id` 分離；`APPLIED` terminal 且重複 begin 冪等重用；`UNKNOWN` 阻塞新 attempt 直到非空 evidence reconcile（缺 evidence 拒 `EVIDENCE_REQUIRED`）；`NOT_APPLIED` 只允許恰一次新 retry，第二次後拒 `RETRY_EXHAUSTED`；`IN_FLIGHT` 不可重複 begin；非 UNKNOWN 不可 reconcile（`NOT_RECONCILABLE`）；stale attempt 拒。
- **MUST**：同 mission／root cause 最多 2 個 distinct strategies；第 3 個拒 `STRATEGY_CAP`；重複冪等；不同 root cause 不共享名額。
- **Acceptance hint**：`tests/test_round_guard.py`（strategy/effect 相關 tests）。

### REQ-AES-007 — Lane caps & isolation
- **MUST**：LaneMatrix 1–4 lanes（CKRS full 必須 2–4、`read_only=true`、`canonical_writer=false`）；共享同時 active children ≤3（4 lanes 分波 `[3,1]`）；lane write_scope 互斥；Python threads/順序 spawn/同 cwd 不算 native lanes；worktree/AC08 證據另計；單 lane 需 `single_lane_reason`，缺失回 `SINGLE_LANE_JUSTIFIED_REQUIRED`（Profile 規則；不在 CKRS receipt 內）。
- **MUST**：mode activation：M1 需 ExecPlan；M2–M4 需 GoalCard+ExecPlan+HostCapabilityReceipt；缺則 `ACTIVATION_REQUIRED`；blocked host 拒；M3 在 portable plan 下 `strict_native_claim=BLOCKED_LIMITED_PORTABLE_FALLBACK`；ActivationReceipt `host_authenticity_verified=false`。
- **Acceptance hint**：`tests/test_orchestration.py::test_lanes_ckrs_range_waves_and_disjoint`、`test_lanes_overlap_duplicate_canonical_writer`、`test_activation_modes_require_goal_plan_host_and_portable_flag`。

### REQ-AES-008 — Evidence axes & honest receipts
- **MUST**：證據分開 provenance／independence／semantic_alignment／challenge；缺必要軸不標 VERIFIED；`MISSING/UNKNOWN/INSUFFICIENT/TEST_ENV_ONLY` 原樣保留；結構 receipt `host_authenticity_verified=false`；缺 telemetry 為 null/UNKNOWN，不得捏造；CEE 合成 demo 必標 `synthetic=true` 且註明非效果證據。
- **MUST**：不得以平均分掩蓋 G0；不得把 CKRS `--local-test-env-only` 成功寫成 `assured/qualified`；不得把 portable ExecPlan 寫成 native plan E2E。
- **Acceptance hint**：`tests/test_ckrs_bridge.py`（結構邊界）、`tests/test_profile_contract.py`（claim 狀態）、`tests/test_evidence_acceptance.py`、02 §5.3。

### REQ-AES-009 — CEE pre-registration & gates
- **MUST**：Study 以 `preregister` 一次寫入必填（name、arms 至少 N/P/C/J、threshold_delta、noninferiority_epsilon、alpha<=0.05、confidence、trial_cap、method=paired、seed、decision_rule、stopping_rule、benchmark、dataset_digest）並固定 digest；重複拒；holdout seal/open 各一次；trial_cap、duplicate、非 finite、未 prereg 拒。
- **MUST**：`evaluate` 只讀；完整配對 N/P/C/J 才計；完整配對 <3 → `INCONCLUSIVE`；G0 需 critical_errors=0/fake_pass=0/evidence_valid=true（缺不當 0）；G0→G1→G2；`I=QJ−QP−QC+QN` paired bootstrap CI（seed 決定）；G1 需 J−N≥threshold_delta、J>P、J>C、interaction CI low>0；缺 cost→`COST_UNKNOWN`；超 cost target→`COST_FAIL`；G0/G1/G2 全過才 `PASS`；任何非 PASS 不宣 1+1>2。
- **Acceptance hint**：`tests/test_cee.py`（20 tests）。

### REQ-AES-010 — CKRS & PA-ASES read-only composition
- **MUST**：AES 不寫入 `PA-ASES_Workspace`／`CKRS_Workspace`（中間不建立、修改、刪除、提交）；只經 CLI／file receipt；`src/aes` runtime 不 import `pa_ases`/`ckrs`；stdlib-only；`runtime_dependency_on_pa_ases=false` 不破壞。
- **Acceptance hint**：`tests/test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports`、`test_repo_does_not_modify_input_workspaces`、`tests/test_profile_contract.py::test_governance_readonly_and_stdlib_only`。

### REQ-AES-011 — Delivery, readback & rollback
- **MUST**：交付物為候選 artifacts；`manifest-build` 產相對 POSIX 路徑 SHA-256/bytes manifest；`verify-manifest` 偵測 missing/unlisted/hash mismatch/bytes mismatch/unsafe paths；doctor 唯讀；LOOP≤5 七階段＋fresh reviewer＋真 E2E receipts；回滾＝git revert／前 tag／flag-off，保留失敗 raw；不宣正式 release/PRODUCT_QUALIFIED/DELIVERED/CLOSED/J5。
- **Acceptance hint**：`tests/test_manifest_bundle.py` manifest tests、`tests/test_cli_and_isolation.py::test_cli_version_profile_doctor`、`tests/test_evidence_acceptance.py`、AC-AES-14/16/18。

### REQ-AES-012 — Security & unattended hygiene
- **MUST**：secret/token/credential 不入 repo/log/receipt/文件名/argv；憑證只由本機 helper 程序記憶體使用且不 echo；push 前 secret scan（0 findings）；CLI 背景非互動、不彈 GUI；違規 HOLD 非零。
- **MUST**：治理 CR-AES-001..005 存在且不虛構簽章（AES scope 記 authorized by user task 2026-12-19）；保留 PA-ASES `PRODUCT_HOLD`/J5 pending、CKRS license PENDING、`1+1>2 NOT_PROVEN`、AES LICENSE-PENDING。
- **Acceptance hint**：`tests/test_profile_contract.py::test_governance_readonly_and_stdlib_only`、`evidence/security/secret-scan.json`、`LICENSE-PENDING.md`。

## 5. Cross-cutting state and evidence contracts

### 5.1 RoundGuard state transitions

| State | 意義 | 合法轉移／拒絕 |
|---|---|---|
| `READY` | 尚可開始新 delivery round。 | `begin` 只在 activation／scope／budget 有效且 `rounds<3` 時 → `IN_FLIGHT`；第 4 次拒絕。 |
| `IN_FLIGHT` | 已保留目前 round 與 reservation。 | `finish(ACCEPTED)` → `ACCEPTED`；`finish(FAILED)` → `READY`（n<3）或 `EXHAUSTED`（n=3）；crash/resume 保持原地。 |
| `ACCEPTED` | 成功驗收 terminal。 | 立即 early stop；不得再 begin 或重置。 |
| `EXHAUSTED` | 第三輪失敗 terminal。 | 不再 begin；保留 partial／raw，交回 Owner／rollback。 |
| `BLOCKED_UNKNOWN` | 效果或狀態不確定，封鎖相依工作。 | 僅 structured reconcile 後回到可續狀態；缺證據維持封鎖。 |

### 5.2 Effect state transitions

| State | 意義 | 下一步 |
|---|---|---|
| `IN_FLIGHT` | 已持久化效果意圖與 attempt；尚未取得 receiver 結果。 | receiver 成功 → `APPLIED`；明確未發生 → `NOT_APPLIED`；不確定 → `UNKNOWN`。 |
| `APPLIED` | 外部效果成立 terminal；可冪等重用。 | 不得再呼叫或建立新 attempt。 |
| `NOT_APPLIED` | 明確未生效。 | 允許最多一次新 attempt；之後維持終止，不得無限重試。 |
| `UNKNOWN` | 結果不明。 | 禁止新 attempt 與相依 join；reconcile 需非空結構 evidence；未解不得宣告完成。 |

### 5.3 Evidence and claim boundaries

| 類別 | 可證明的內容 | 不可冒充 |
|---|---|---|
| 本地單元／schema／負測 | 契約、拒絕路徑、digest 與狀態機實作正確。 | 不證明 live host、remote CI、正式驗收或效果增益。 |
| CKRS `--local-test-env-only` 結構收據 | 工具群、run binding、activation／closeout 結構與 digest。 | 不證明 `host_authenticity_verified=true`、正式 qualification 或產品效能。 |
| Live host receipt／原生並行證據 | 實際 probe、agent 執行、worktree／overlap／merge 與背景行為。 | 不自動證明 CEE 效果；缺授權 issuer 時仍非正式認證。 |
| CEE 預註冊結果 | 在受控配對與盲評下，依 G0→G1→G2 的品質／成本判斷。 | 不證明未登記子群、事後聲稱或正式產品 release。 |
| 正式 release／J5 | 由原權面依 trust-root、獨立簽署與受保護證據裁決。 | AES 或任何候選流程不得自簽或替代。 |

### 5.4 Planned validation layers for v0.1.0

| 層級 | 必要覆蓋 | 證據要求 |
|---|---|---|
| 單元／schema | REQ-001、003、005、006、009 的狀態與計數；digest／manifest 重算。 | pytest／等效命令 raw、exit code、fixture digest。 |
| 負測 | cycle、缺依賴、重疊 scope、第 4 round、重送、空 reconcile、重複 holdout、tamper、越權 claim。 | 預期非零／錯誤碼與拒絕原因，不以 skip 冒充。 |
| CLI 整合 | `python -m aes` 全核心流程、readback、rollback、背景安全、無 GUI。 | 子程序 raw、時間戳、exit code、stdout/stderr。 |
| 隔離測試 | 無 `pa_ases`／`ckrs` import；無外部 workspace 寫入；CKRS 獨立運行。 | 掃描報告、掛載／權限環境與 isolation receipt。 |
| Live host | probe、Goal／plan 狀態、read-only subagent、worktree／overlap、AC08。 | host raw receipts；缺能力保留 `BLOCKED`／`LIMITED`。 |
| CEE | 預登記、holdout seal、四臂 matched trial、G0→G1→G2、interaction CI。 | frozen registry、raw trials、blind scores、stop reason。 |

## 6. Traceability to sources

| 要求 | 主要來源 |
|---|---|
| REQ-AES-001 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L139-168`；`run/lanes/lane-3-design.md L35-55`；`run/lanes/lane-1-evidence.md L66-68`（mounted 0.6.1 校正） |
| REQ-AES-002 | `run/research-report.md L6,58,97,107`；`run/lanes/lane-1-evidence.md L10-12`（plan_available=false） |
| REQ-AES-003、004 | `run/lanes/lane-3-design.md L204-237`；`run/lanes/lane-2-counterevidence.md L21,29,61` |
| REQ-AES-005～007 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L206-231`；`run/lanes/lane-3-design.md L76-133,135-216,239-270` |
| REQ-AES-008 | `source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L65-71`；`run/lanes/lane-2-counterevidence.md L23` |
| REQ-AES-009 | `run/lanes/lane-3-design.md L670-727`；`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md L401-408` |
| REQ-AES-010～012 | `run/lanes/lane-3-design.md L571-623,746-768`；本回合 Owner（U）授權與紅線；`AMBP/governance/CR-REGISTER.md` |

## 7. v0.1.0 readiness and unresolved boundaries

- 本文件的 MUST 是待實作與驗證的要求，不是已通過的測試報告；任何「passed」宣稱須有對應 raw、exit code、manifest 與可重算 digest。
- 早期草案中與 01 §5 校正衝突的敘述（例如將 native Plan 視為必要前置、把結構 PASS 當認證、以原型 ledger 充作第二狀態權威）不得實作；lane 規則一律採 2–4 宣告、同時 active `<=3` 分波。
- `plan_available=false` 的環境只能產出 portable fallback 的 `LIMITED` 證據；native Plan E2E、遠端 CI 綠、live-host AC08 與 `1+1>2` 在取得新證據前均維持未證。
- 正式 PA-ASES `PRODUCT_HOLD`／J5、CKRS 獨立主權與 `PA-ASES_Workspace`／`CKRS_Workspace` 唯讀邊界不受 v0.1.0 交付影響；任何改變須原權面 CR／授權。

## v0.2.0 新增需求（REQ-AES-013..016；MUST；2026.12.19-r2）

- **REQ-AES-013（Activation 強制閘門與單一 active Goal/Plan）**：`aes activation validate` 與 `validate_activation` 必須驗 GoalCard（M2–M4）、`status=="ACTIVE"` ExecPlan、LaneMatrix（M1 單 lane；M2–M4 2–4 read-only 互斥 write_scope、distinct worktree 與合法 base_commit）、full HostCapabilityReceipt（`ok=true`、`status=AVAILABLE`、`missing=[]`、goal/spawn/send/wait/close 全 true、`plan_mode` 與 `plan_available` 一致、`host_authenticity_verified=false`）與 CKRS binding（parent goal/plan digest 一致、`checks.run_binding_verified=true`、mission、`acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`）。`RoundGuard.register_activation` 以 `mission_id` 為主鍵保存唯一 active activation；同 receipt 冪等，不同 receipt 拒 `ACTIVATION_CONFLICT`；`round begin`/`effect begin` 未登記拒 `ACTIVATION_REQUIRED`；activation receipt 必須包含 `lane_matrix_digest`。
- **REQ-AES-014（Effect mission scope）**：`effect begin/complete/unknown/reconcile/status` 與 CLI 全部必填 `mission_id`；缺/空 → `INVALID_SCOPE`（CLI JSON `BAD_ARGUMENTS`）；跨 mission → `EFFECT_MISSION_MISMATCH`；其餘狀態機契約不變。
- **REQ-AES-015（CEE 完整性）**：`_load_state` 重算 `prereg.digest` 並檢查每筆 trial `registration_digest`；`seal_holdout` 後才可 `record_trial`（只要求 sealed，不提前開封）；`open_holdout` 重雜湊 sealed 檔；`evaluate` 要求 holdout 已 `opened` 且重雜湊；缺失/改動拒。鎖檔 `cee-study.lock` 衝突 → `STUDY_BUSY`。`confidence == 1 - alpha`（1e-9 容差）；`pair_id` strip 後存入並判重；`cost`/`tokens`/`wall_seconds` 非負有限；`synthetic_demo=true` 時即使數字 PASS 仍輸出 `claim_scope="NOT_PROVEN"` 並註記 `SYNTHETIC_DEMO_NOT_EVIDENCE`。
- **REQ-AES-016（契約硬化）**：`load_profile` 全欄位驗證（plugin_bindings、lanes bools/ints/roles、activation 精確模式清單、budget、modes 布林、claim_status 保留 NOT_PROVEN/NOT_AUTHORIZED）；scope 拒 absolute/drive/UNC/`..`，正規化 `./`、重複 `/`、大小寫；probe token 邊界；manifest 相對路徑 exclude、out 自身排除、記錄 excluded、驗 duplicate/file_count/total_bytes/sha256、symlink/reparse 不跟隨；bundle 必要成員（4 PACK + dag.tsv）存在、unique、非空 role、安全路徑、digest；ckrs_bridge 非物件 JSON/drive/traversal/symlink containment 拒；argparse 錯誤 JSON `BAD_ARGUMENTS` exit 2；CLI 新增 `activation validate`、`lanes validate`。

驗收案例：AC-AES-19..26（見 `AMBP/acceptance/cases.tsv`）。

## v0.3.0 新增需求（REQ-AES-017..024；MUST；2026.12.20-r3）

- **REQ-AES-017**：profile 只接 CKRS `0.5.0` 與 plugin tree `6fbabda…`；0.6.1／0.6.2 或混合 artifact 拒 `DEPRECATED_CKRS_BINDING`／`CKRS_V050_BINDING_INVALID`。
- **REQ-AES-018**：P-1 快照用 verified commit 的乾淨 clone；有 baseline tag、SHA inventory、無 origin、無 gitfile/cache/secret；plugin manifest 與版本位元未變。
- **REQ-AES-019**：v0.5 bridge 以 SHA 綁 brief↔jit、JIT 完成、query-summary、report-audit、delivery-manifest；receipt 固定 `LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`。
- **REQ-AES-020**：stable `goal_key` 防 mission alias 重置；`ACCEPTED` 必須 `acceptance_digest` 64 hex＋非空 `evidence_ref`；缺失 `ACCEPTANCE_EVIDENCE_REQUIRED`，round 保持 `IN_FLIGHT`。
- **REQ-AES-021**：`--ckrs-full` 無 v0.5 binding 拒；M1 要 `single_lane_reason`；doctor live plugin check 版本／tree 不一致即 `ok=false`。
- **REQ-AES-022**：非 synthetic CEE trial 需 `telemetry_verified`、`raw_ref`、`judge_provenance`；缺或錯型在 record/evaluate fail-closed。
- **REQ-AES-023**：以 PA-ASES Blueprint Compiler 從 sources r3 產生四 PACK／dag／discovery／bundle；以 FDE 方法與原生工具鏈施工；工程 LOOP ≤5（產品 L3 ≤3 分層）。
- **REQ-AES-024**：交付需完整測試／E2E／fresh review／secret scan／manifest／readback；憑證只在本機 helper；PA HOLD、licenses、LIMITED、NOT_PROVEN 保留。

驗收：AC-AES-27..35。
