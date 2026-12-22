# 03 — Architecture & Contracts（AES v0.9.0／AMBP 2026.12.21-r10）

## 1. 系統邊界

```text
Single Owner
  └─ Native Codex Main（原生 loop / Goal / Plan mode / subagents / worktrees / events / resume）
       ├─ dispatch tickets / 真實 raw tool & agent events
       ▼
     AES thin execution control plane（唯一 mission/activation/grant/lease/effect/acceptance 決策權威）
       ├─ current v0.4 validators + SQLite RoundGuard（已可執行）
       ├─ R2 vNext host_adapter / plan_registry / orchestrator / delegation / research_adapter / paases_evidence（IMPLEMENTED, v0.7.0/r8, TEST_ENV_ONLY）
       ├─ PA-ASES Blueprint Compiler（唯讀 AMBP）
       ├─ AES-PA-ASES runtime（OIRP/SBB/RCA/strict execute/assure/deliver；IMPLEMENTED, v0.4.0/0.2.0）
       └─ AES-CKRS runtime（v0.6.0 + AIKD/evidence/strict handoff；IMPLEMENTED）
```

不新增第四 plugin、runtime、scheduler、daemon、第三 agent loop、第二 Goal/Plan 或第二 canonical writer。Main 是唯一 canonical/merge writer；所有子代理 `canonical_writer=false`；researcher/reviewer/verifier 唯讀，Maker 只可在 Main 授權的 disjoint worktree/write_scope 寫入。

## 2. 狀態權威（唯一）

| 資料 | 唯一權威 | 寫入／讀取規則 |
|---|---|---|
| 需求/規格/驗收意圖 | AMBP/OpenSpec＋accepted AC | Main 經 change/CR；plan/test/review 唯讀引用 |
| 當前 Goal/Plan 執行視圖 | Codex Native Goal/Plan/Plan mode | Native host；AES 以 NativeBindingReceipt 記錄 digest/ref |
| 持久 plan revision | AES `plan_registry`（append-only） | Main 經 AES CLI CAS；PA 只讀 current |
| mission/activation/round/grant/lease/effect/acceptance | AES `RoundGuard` SQLite | 只有 AES orchestrator 決策 |
| PA task execution checkpoint | AES-PA-ASES SQLite | 從屬 receipt；key 含 grant_id/lease_id/attempt_id；不得自行 lease/retry/reconcile |
| CKRS research run | CKRS run dir（OutcomeContract/JIT/evidence/manifest） | CKRS CLI；AES 只讀 handoff |
| 正式 qualification/J5/release | 外部原權面 | AES 不簽、不改 |

## 3. Profile 與現行 v0.4 baseline

- `kind=AES_JOINT_PROFILE`、`profile=aes-joint`、`status=ACTIVE`；版本 `product_version=0.7.0`、`ambp_revision=2026.12.21-r8`。
- 3 plugins：blueprint-compiler `0.4.0`、fde-stack `0.2.0`、CKRS `0.6.0`；CKRS plugin tree `6ec12a4d…`。
- delivery：max 3 rounds、early stop、resume 不重置、同根因最多 2 策略、Pipeline/mode M0–M4、lanes shared active ≤3、CKRS full 2–4。
- activation：M1–M4 需 ExecPlan/LaneMatrix；M2–M4 需 GoalCard/HostReceipt；`--ckrs-full` 需 v0.5 binding；M1 需 single_lane_reason。
- budget：tokens 未經 host receipt 為 `NOT_MEASURED_UNLESS_HOST_RECEIPT`；缺值 null，不補 0。
- `claim_status` 只允許 `native_plan_e2e = LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION` 與 `formal_release = RELEASED_MAIN_PRIMARY_V0_7_0`；其他 key → `PROFILE_INVALID`。
- 現行 SQLite：missions/rounds/strategies/effects/goal_bindings/activations；motor 3 輪、goal_key 反 alias、ACCEPTED 綁 digest/evidence、activation mission PK。

## 4. vNext 契約（normative 定義；v0.7.0/r8 已實作並本地測試，TEST_ENV_ONLY）

### 4.1 綁定／計畫

| 契約 | 必須欄位與不變量 |
|---|---|
| `GoalBinding` | mission_id、goal_key 64hex unique、goal_id、objective_digest、native_goal_ref?、source=HOST_NATIVE_GOAL／PORTABLE_GOAL、bound_at、host_receipt_id；同 goal_key 不得換 mission alias |
| `TaskSpec` | task_id、depends_on[]、lane_id、write_scope[] 非空、expected、input_digest、acceptance_ref、rollback_ref |
| `PlanRevision` | plan_id、遞增 revision、base_digest、goal_id、status DRAFT／ACTIVE／SUPERSEDED、tasks[]、created_at、digest；舊 immutable；每 mission ≤1 ACTIVE；expected_revision/base_digest CAS；變更 task 及下游 REVISION_INVALIDATED |
| `NativeBindingReceipt` | adapter_kind、host family/version、observed_at、source_interface、raw_source_ref、source_digest、goal/plan refs、freshness、evidence_class；strict 只 HOST_RAW_VERIFIED_LOCAL |
| `ActivationReceipt` | activation_id、mission_id、profile、mode、goal_digest、plan_id/revision/digest、lane_matrix_digest、host_capability_digest、ckrs_binding_digest?、created_at、authorized_by；單一 active、同 receipt 冪等、無 CAS 不同衝突 |

### 4.2 派工／事件／授權／效果

| 契約 | 必須欄位與不變量 |
|---|---|
| `DispatchTicket` | ticket_id、mission_id、plan_id/revision/digest、task_id、lane_id、role、write_scope、base_commit、expected_output_schema、single_use_nonce、issued_at/expires_at；本身不授權效果 |
| `HostEventEnvelope` | event_id、ticket_id、event_type、parent/child host IDs、start/end、worktree path、base/head commit、raw_artifact_ref+digest、source_interface、host version、observed_at、evidence_class |
| `HostEventVerificationReceipt` | verification_id、event_id、verifier id/version、raw_source_ref、source_digest、observed digest、observed_at、claim_ceiling=TEST_ENV_ONLY_NOT_ATTESTATION、evidence_class；只有 raw-verified 可進 strict |
| `ExecutionGrant` | grant_id、activation_id+digest、mission/goal/plan revision+digest、task/lane/role/write_scope、profile/mode、ticket、issuer、lease_id、fencing_token、issued_at/expires_at、digest、state ACTIVE／EXPIRED／REVOKED／CONSUMED |
| `GrantVerificationReceipt` | grant_id、verified_at、AES state revision、inputs_digest、decision ALLOW/DENY、reasons[]；每次 task/effect 前新鮮產生，不快取 |
| `LaneLease` | 唯一存 AES：lane_id、mission、grant/agent、fencing_token、expiry、heartbeat、state；不雙寫；PA 只驗 fence |
| `DelegationReceipt` | delegation_id、ticket_id、lane_id、parent/child host agent session IDs、spawn/start/end、worktree path/base/head、write_scope、output digest、verification refs、merged commit?、status |
| `EffectAttempt` | 唯一存 AES：stable effect_id=sha256(scope｜goal_digest｜logical_operation｜target｜semantic_input_digest)、attempt_id=sha256(plan_revision｜round｜lane｜nonce)、grant_id、state、retry max 1、evidence_ref；UNKNOWN 封鎖 |

### 4.3 驗收／研究／證據

| 契約 | 必須欄位與不變量 |
|---|---|
| `AcceptanceReceipt` | subject_digest、goal_digest、plan_digest、exact_cases、oracle_digest、test_raw_ref、fresh_review_ref、round_no、verdict、digest；缺任一 raw 不得 ACCEPT |
| `ReviewerReceipt` | reviewer_context_id（新 session/context）、candidate_digest、scope、plan_digest、oracle_digest、read_only=true、no_repair=true、verdict、raw_ref、created_at；maker 自審／同 context／曾修補者拒 |
| `CKRSResearchRequest/Handoff` | request_id、mission、scope、outcome_contract；run_id、brief_digest、jit_status、query_summary_digest、report_audit_digest、manifest_digest、evidence_ref、limitations；LOCAL_TEST_ENV_ONLY_STRUCTURAL；綁 mission/goal/plan revision/lane |
| `AESIntegrationEvidenceManifest` | 上述來源/result/receipt digest 的單一 manifest；相對 POSIX、SHA-256、bytes；missing/unlisted/tamper/unsafe/symlink/reparse/duplicate/count/total mismatch 拒 |

## 5. Host raw 能力 ceiling

- `HOST_RAW_VERIFIED_LOCAL`：本機實際 raw host export/Plan artifact/event 經 parser 驗格式、版本、digest、freshness；仍 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、非密碼學 attestation。
- `COOPERATIVE_OBSERVATION`：Main 自填／無可讀 raw；可記錄，但不得進 strict native E2E／AC08。
- `NATIVE_BINDING_UNAVAILABLE`／`BLOCKED_HOST_CAPABILITY`：真正沒有可讀介面時，經實測證據才使用；可 portable fallback `LIMITED`。固定 fixture 或缺 plan token 不是證明；不由單一工具名稱決定。

## 6. Dispatch／grant／lease／cross-store 協定

1. AES 先持久化 grant／lease fence／`AUTHORIZED` intent，才回 grant。
2. PA strict execute 在啟動、每 task、每 effect 前呼叫 `aes orchestrate verify-grant` 取得新 ALLOW；DENY／timeout／過期／撤銷／錯 mission/task/lane/scope／tamper／state 不可讀 → exit 2、零 checkpoint/effect。
3. PA 保存從屬 checkpoint key（grant_id/lease_id/attempt_id）與 raw receipt，但不自決 terminal。
4. effect 後、AES commit 前崩潰：AES 以 AUTHORIZED intent 轉 `UNKNOWN`，封鎖自動重送，要求 readback/receiver reconcile；只有明確 `NOT_APPLIED` 才可在同 effect_id 新 attempt 一次。
5. 舊 lease 過期後甦醒、第二 process claim、PA stale checkpoint 一律 verify-grant DENY；兩 store 不一致 fail-closed BLOCKED_RECONCILE。

## 7. 命令介面（v0.7.0/r8）

v0.7.0/r8 可用：`version`、`doctor`、`profile show`、`host-probe`、`plan validate`、`plan bind-goal|import-native|revise|activate|supersede|list|current`、`host bind-native`、`lanes validate`、`activation validate`、`orchestrate activate|next|record-event|grant|verify-grant|record-result|record-delegation|merge|verify-accept|stop`、`orchestrate effect-begin|effect-complete|effect-unknown|effect-reconcile|effect-status`、`round`、`strategy`、`effect`、`research request|collect`、`evidence-v2 verify-assure|verify-install|manifest-build|manifest-verify`、`bind-ckrs-v050`、`cee`、`manifest-build`、`verify-manifest`（全部 TEST_ENV_ONLY）。

現行 runtime 接縫（baseline tag 不動）：

- PA `execute --aes-root --grant --approved-state-db --approved-aes-root` strict gate、`oirp-discover|oirp-check`、`rca-record|rca-handoff`
- CKRS `aes-handoff`、`aikd-preview|aikd-evaluate|aikd-replacement-check`、`tree-pin-verify`

所有命令固定 JSON envelope `{ok, code, decision?, digest, retryable, state_transition, errors[]}`、exit 0/2（或定義之 fail 碼）、冪等鍵與 fail-closed。

## 8. enforcement matrix

| 路徑 | 強制等級 | 說明 |
|---|---|---|
| AES CLI／PA CLI 管理路徑 | `machine-enforced` | 交易、stdout/exit、state/lease/grant 檢查 |
| Main 自願的 native 工具呼叫 | `cooperative` | 以 raw/refs 記錄，另加審查；不能冒充 machine |
| native direct／shell 繞過 CLI | `UNENFORCED_NATIVE_DIRECT`／`OUT_OF_STRICT_SCOPE` | 本機程式不可阻止；不計 strict pass；要不可繞過須 Owner CR 的 host/plugin hook/sandbox，非第四 runtime |

## 9. 施工階段（R2-P0..R2-P8 全部已實作並本地測試；P7-PG released；P8 IMPLEMENTED_LOCAL_TESTED）

| Phase | 工作與 exit gate | 狀態 |
|---|---|---|
| R2-P0 | CR/授權、baseline inventories、candidate branch 規劃、文件更正、上游 zero diff、舊測試不倒退 | IMPLEMENTED_LOCAL_TESTED |
| R2-P1 | vNext schemas/profile/migration、legacy route、negative fixtures、舊 SQLite migration | IMPLEMENTED_LOCAL_TESTED |
| R2-P2 | Native adapter/raw parser、PlanRevision/CAS/invalidation、true raw 正測 | IMPLEMENTED_LOCAL_TESTED |
| R2-P3 | AES orchestrator/grant/lease、PA strict execute gate、DENY/crash 零效果 | IMPLEMENTED_LOCAL_TESTED |
| R2-P4 | native subagents/worktrees/DispatchTicket/DelegationReceipt/AC08、Main merge/regression | IMPLEMENTED_LOCAL_TESTED |
| R2-P5 | bounded L3/effect/AcceptanceReceipt/recovery/budget/no-progress、故障注入 | IMPLEMENTED_LOCAL_TESTED |
| R2-P6 | CKRS v0.5 request/handoff、task input_digest、0.6.x 拒 | IMPLEMENTED_LOCAL_TESTED |
| R2-P7 | PA assure/deliver/install/rollback、fresh ReviewerReceipt、統一 manifest、完整 E2E | IMPLEMENTED_LOCAL_TESTED |
| R2-P7-PG | Owner 明示 Promotion Gate；P7 不自動改 main pin/lock/tag/identity | RELEASED |
| R2-P8 | OIRP/AIKD/SBB/RCA/CEE/CI、strict gate、handoff、host、dogfood | IMPLEMENTED_LOCAL_TESTED / PASS_TESTED |

## 10. 安全、證據與 CEE

- 秘密只由本機 helper 使用，不入 repo/log/argv/receipt/文件；push 前 secret scan 0。
- 所有 receipt 固定 claim ceiling；missed/unknown/insufficient 不升 PASS；host authenticity 不宣。
- CEE 保留 preregistration/holdout/trial cap/provenance；所有 evaluate 固定 `DESCRIPTIVE_ONLY`，不產生相對優勢主張。
- Fresh reviewer 新 context、唯讀、不修補；正式資格只由外部權面。

## r8 全域升級契約（2026.12.21-r8；R2-P8 IMPLEMENTED_LOCAL_TESTED）

- **Profile／Adaptive Routing**：`aes-joint` 保持 M0–M4 與 bounded loop；need/risk→mode 決策函式（T42），無 HostCapabilityReceipt 不得升 M3；caller 可顯式覆寫。
- **同 DB 控制面（CR-U04）**：RoundGuard 與 control_ledger 共用同一 SQLite；`goal_bindings` 同 mission row 由 RoundGuard.init 沿用（INSERT OR IGNORE）；`plan_registry.bind_goal` 對 `binding_json IS NULL` 驗 `goal_key` 相同後補寫或回具名錯誤；activation 收斂為單一權威（RoundGuard 接受 v2 或共用 digest 介面）；正負測見 T41/AC-60。
- **P8 executable runtime**：OIRP（`pa_ases.oirp`＋compiler）、AIKD（`ckrs_runtime.aikd`）、CEE（`aes.cee`＋evidence）、SBB（`pa_ases.sbb`）、RCA（`pa_ases.rca`＋`rca_investigator.toml`）皆可執行並有測試，不新增第四功能 plugin／runtime／scheduler（T43–T45）。
- **Strict gate／Assure／Deliver／evidence**：paases_evidence 於 strict path 強制 expected subject/IDs/raw digest；paases_bridge 版本化合法 exact members；AesGrantGate approved root/DB/ACL/fencing；缺證據 fail-closed（T46）。
- **CKRS handoff**：歷史兩紅已修；strict_guard 已接入 exporter 並加嚴 exact ledger rows／pre-resolve path／duplicate JSON／manifest／extension fail-closed；request/brief/scope/plan/task binding 與 snapshot；tree pin 對帳（6fbabda baseline、0972acb candidate、remote b5a4a6a 紀錄、1ba016ff v0.5.2、6ec12a4d v0.6.0）。
- **Native host／版本分離**：host raw export 寫入 `AES_HOST_RAW_ROOT`；真實本機 probe；local worktree／host receipts；hash-pinned CI candidate 不改 required check；版本化 promotion 依 Owner 授權執行（T47–T50）。
- **Claim ceiling**：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、`UNENFORCED_NATIVE_DIRECT`；作品授權維持現狀、外部獨立評測與 J5／宿主簽章可選待辦；CEE 固定 `DESCRIPTIVE_ONLY`；不得恢復已撤回之比較優勢 claim。


## r9 全棧閉環契約（2026.12.21-r9；AES 0.8.0）

- **用途與 profile（DOP）**：`purpose=PERSONAL_PRIVATE_COMMUNITY`；`nonblocking=[OWNER_WORK_LICENSE_SELECTION, EXTERNAL_INDEPENDENT_EVALUATION, J5_HOST_SIGNATURE]`；`aes purpose check` 以 purpose/impact 路由治理，已裁定 optional 只 ADVISORY，真正安全/授權仍 BLOCK_AFFECTED_SCOPE。
- **RCC（需求閉合）**：`AES_RCC_CLOSURE_CONTRACT` 由 `aes closure project` 從 sources/cases 投影：requirements（necessity/cohort/disposition/tasks/cases）、tasks（depends_on）、cases（requirements/status/verification）；r8 baseline=VERIFIED_SAME_OUTCOME，r9 cohort=REQ-AES-049..060 必具 task+case；`aes closure verify` 以 ledger 檢查 identity/exact cases/subject+oracle digest/raw+review ref/依賴 accepted；只有 STRUCTURAL_PASS_ONLY。
- **TRC（工具落地）**：`AES_TOOL_OBLIGATION` 15 欄位；policy 七值；`aes tools project|verify` 檢查 DAG deadline、pin（非 latest/UNRESOLVED 且匹配）、probe/authorization/readback/install ref、state 必 QUALIFIED/ACTIVE、consumer 必 consumed；SBB 零副作用，Execute 在 Grant 下安裝。
- **JIT（能力路由）**：`aes capability registry|verify`；14 具名能力逐一被考慮；四狀態 INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY；triggered+authorized 未調用為 ROUTING_VIOLATION、INVOKED 缺 consumer 為 ORPHAN_OUTPUT、未考慮為 UNCONSIDERED_CAPABILITY。
- **EDL（進化閉環）**：`scripts/edl_dogfood.py` Tier B；動態 version/ambp_revision；before 紅→修補→after 綠且 same oracle digest→IMPROVED，否則 REJECTED；缺值 NOT_MEASURED；Tier A r8 conformance 保留。
- **結構預檢**：`scripts/closure_preflight.py`（stdlib）比對 frozen contract 與 ledger；正測 STRUCTURAL_PASS_ONLY exit 0，缺件/stale/未滿足依賴/錯 case exit 1 FAIL_CLOSED。
- **Owner 摘要**：`aes closure summary` 將 metrics 轉為人讀摘要，缺值 NOT_MEASURED、derived null，不補 0；只有 scope 真變更才要求 Owner。
- **CI**：validate.yml 與 non-required candidate 檢出 pinned CKRS sibling（1323841667cacc78aa30caf397e5c3415c32b1af）＋hash-locked runner；tests 以 AES_CKRS_TEST_ROOT/sibling 解析；contract host probe fixture 不產生 host_authenticity；required check identity/ruleset 不變。
- **工具具名矩陣與防降級**：見 `AMBP/r9/TOOLCHAIN-COVERAGE.tsv`；Native Codex REUSE、OpenSpec 2.4.1/mise/REA v7.2.0 candidate、zizmor optional、外部評測 suites SKIPPED_BY_OWNER、重複控制面框架 REJECT；無第四 runtime；CEE DESCRIPTIVE_ONLY；退役 claim 不恢復。


## r10 全棧落地契約（2026.12.21-r10 / AES 0.9.0）

- **TRC 真實資格化**：`core/toolchains/r10-toolchain.json` 保存 8 個工具 obligation+realization（probe_ref/authorization_ref/readback_ref/install_ref/consumed_by/executable_sha256/output_sha256/rollback_ref）；`tool_realization.execute_qualification_command` 真實執行命令；版本不符或失敗 fail-closed。
- **RCC strict identity**：`closure.contract_digest` 與 `plan_revision`；`evaluate_ledger` 拒 `LEDGER_PLAN_REVISION_MISMATCH`/`LEDGER_CONTRACT_DIGEST_MISMATCH`；D1 真實缺陷已修。
- **canonical DAG 解析**：`aes tools project --dag AMBP/sources.json` 支援 dag list/tasks map/list，depends_on 以 `,` 與 `;` 分割；D2 真實缺陷已修。
- **LOOP AUDIT**：`aes loop audit|status` 產生 `AES_LOOP_AUDIT_RECEIPT`，串接 DOP profile、RCC closure、TRC registry、JIT decisions、EDL report；任一失敗 → `FAIL_CLOSED` exit 1。
- **JIT decisions**：`evidence/r10/capability-routing-decisions.json` 涵蓋 14 能力。
- **EDL real-defect**：`evidence/r10/dogfood/edl-r10-report.json`：baseline `98adb7e` 的 D1/D2 紅→修補→同 oracle 綠，`same_oracle=true`。

## AMBP r11 / AES 0.10.0 — FSCL（SBB-FSOC-FSAR）增量

- **FSOC** (`AES_FULL_SCOPE_CONTRACT`) 凍結 20 個 r11 outcomes 與 exact cases；r10 72 REQ/83 tasks 以 `lineage.authority_ref` 繼承，不以 ID prefix 推斷。
- **Authoritative Oracle Lock** (`AES_ORACLE_LOCK`) 綁定 scope digest、typed metrics/op/value/unit 與非數值 expected；下游降級輸出 `ORACLE_DOWNGRADE_DENIED`。
- **SBB-LI** 保留單一 FDE SBB core，Compiler 設計入口與 Execute 施工入口共用決策記錄；`SBB-DECISIONS.json` 三筆決策投影 PACK03/04。
- **JIT/TRC** 對 14 能力 exact-set 由 task features 推導 trigger，raw/consumption receipt 必須存在且 task/digest/kind/effect 相符；install task 不得自我消費。
- **FSAR** 由 distinct context 讀 immutable snapshot，輸出 `AES_FULL_SCOPE_REVIEW`；僅有 findings/verdict，無寫入/Oracle/終態權。
- **Mission Acceptance** `verify_accept` 分離 TASK/PHASE/MISSION；只有真 `AES_VERIFIED_EXECUTION_LEDGER` + FSAR + binding + CAS 可將 Mission 寫 `ACCEPTED`。
- **EDL/DF**：D3 缺失 JIT evidence refs、D4 資格化自我消費為 r11 真缺陷；DF-01..20、FS-01..12、SBB-01..10 皆為可重跑測試。

詳細契約與變更：`AMBP/r11/SELF-CHECK-REPORT.md`、`AMBP/r11/BLUEPRINT-TRACEABILITY.tsv`、`AMBP/r11/DESTRUCTIVE-GAP-TESTS.json`。


## AMBP r12 / AES 0.11.0 — 完整檢查與缺口修補

- **REQ-AES-093** — FSOC v2 完整 committed universe：scope 必須列 14 active outcomes + 92 inherited outcomes（r10 72 + r11 20），committed_outcome_count=106；active REQUIRED 必須具 task_ids/capability_ids/priority/acceptance_kind/oracle_env/source_refs/cases，inherited 每項具 parent_revision/parent_bundle_digest/parent_evidence_ref；不得只審 20 delta。
- **REQ-AES-094** — FSOC/Oracle authority 與 lineage 防偽：owner_authority_ref/source_manifest_ref 必須 resolve repo 內檔並核 sha256；scope parent_scope_digest=parent digest、revision+1；scope change/downgrade 必須有真實 CR/authority 檔與 sha；禁止任意非空字串放行。
- **REQ-AES-095** — Oracle Lock 精確映射與 typed metric：oracle case outcome_id 必須等於 scope 宣告該 case 的 outcome；監測 metrics 只驗 threshold schema（op/unit/value）不得用 spec 自證；DESIGN 變更只可由合法 CR sha 放行。
- **REQ-AES-096** — Mission evidence trust anchor：full_scope_evidence DB table；full_scope_gate finalize --state 註冊 bundle；verify_accept 只接受已註冊 bundle、trusted runner sha 與 scope/oracle/ledger/subject/build/plan/revision 全一致；未註冊回 MISSION_SCOPE_UNTRUSTED。；外部 detached trust anchor（置於 repo／snapshot／plugin-dist／ZIP 之外）必須釘住 TCB sha、subject/build digest、release ZIP、ledger/binding/raw exact set、evidence inventory、snapshot_digest 與 REVIEW-BRIEF；缺 anchor 或任一不符 fail-closed。
- **REQ-AES-097** — 單一 Mission 終態語義：RoundGuard.finish ACCEPTED 在整合 DB 必須對應 orchestrator acceptance binding 同 digest與 mission；Task/Phase round 只回 round_state_only=true/mission_terminal=false；禁止第二 ACCEPTED writer 冒充 Mission 終態。
- **REQ-AES-098** — 動態 DAG 交易式失效：revise_plan 同交易撤銷舊 tickets/grants、release 舊 leases、將舊 task_results 標 REVISION_INVALIDATED、回報 unknown_effects 與 applied_effects_preserved；新 repair task 進新 revision，不再靠 lease expiry 卡住。
- **REQ-AES-099** — SBB Decision proof 強化：output_digest 必須等於 canonical decision body digest；候選必須具 name/disposition/fit_gap/why_or_reject；consumer task 在 DAG，source refs 存在；Compiler PACK03/04 消費 decision_id+output_digest。
- **REQ-AES-100** — JIT trigger/evidence 防偽：strict trigger 必須精確等於 structured features 派生集合與 trigger_basis；INVOKED raw/consumption receipt 必須有正確 kind/capability/producer/consumer/task/digest/effect/output artifact hash；tamper artifact digest fail closed。
- **REQ-AES-101** — TRC 真實消費收據強化：probe 必須 returncode=0、observed_version=pin、executable_sha256 對齊；consumer receipt 必須 kind=AES_TOOL_CONSUMPTION_RECEIPT、exit=0、command 非空、input_digest=probe output_sha256；registry errors 必使 loop audit FAIL_CLOSED。
- **REQ-AES-102** — EDL r12 paired runner：D5 任意 authorized_change_ref 放行降級與 D6 oracle outcome 對調先前 RED；修後 after green；same_oracle 由 before/after run manifest oracle_digest 相等計算；regression_failures 動態計算，cost/tokens NOT_MEASURED、wall_seconds 為實測秒數（>=0）。
- **REQ-AES-103** — 文件/版本漂移修補：AGENTS/README/AMBP r12 現行 plugin bindings、toolchain r12、授權 r14/CR029、計數/pytest 狀態一致；移除候選/UNIMPLEMENTED/PLANNED/runtime 缺口與舊 r10 路徑殘留。
- **REQ-AES-104** — AMBP r12 全量編制：106 REQ / 119 DAG / 177 AC；新增 REQ-093..106/T106..T119/AC-156..177；四 Blueprint/OpenSpec/bundle/CR/auth/SBB decisions 重建；r10/r11 歷史 artifact 不改寫。
- **REQ-AES-105** — Full-scope acceptance r12：v2 scope full universe、22 new exact cases 真實執行 raw/ledger/binding、獨立 FSAR ACCEPT、FULL_SCOPE_ACCEPTED、Mission Gate E2E 以 trusted registration 得到 MISSION_ACCEPTED+idempotent reuse。；FSAR ACCEPT 後 finalize 必須核對外部 trust anchor 與 review seal（review_digest/raw_sha256/reviewer context）；snapshot_digest 必須等於 anchor 釘住之 MANIFEST digest。
- **REQ-AES-106** — 版本封裝與交付：AES 0.11.0/r12；lock/profile/plugin-dist/release ZIP/install/LKG/manifest/secret scan/pytest/PA/CKRS/loop audit 全更新；推送 main/tag v0.11.0/Release/readback/CI；歷史 tags/bytes immutable、ruleset 不改、optional 非阻斷。；release／plugin-dist／ZIP 與 evidence inventory 受外部 trust anchor pin 防止候選同步重封；anchor 檔案不得位於被驗 root 內。
