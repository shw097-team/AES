# AES 現行程式落差稽核（FSCL / FSOC / SBB-LI / FSAR / Mission Acceptance）

**稽核時間**：2026-12-22 08:32–08:43（Asia/Taipei）  
**稽核角色**：唯讀程式落差稽核子代理；未修改 `AES` 或其他 repo 檔案，唯一寫入本報告。  
**比對基準**：`source/AES 全棧_閉環實作-SBB-FSOC-FSAR_升級藍圖.md`（最新 2026-12-22 藍圖，§5.1–§5.10、§6.1–§6.4）。  
**重要快照限制**：稽核期間另有一條施工線正在同一工作樹加入 r11 變更。HEAD 起初為乾淨的 `1dcf9df897e71265e1d617abe6e864dea91162a2`（AES 0.9.0 / AMBP r10）；08:32–08:43 期間持續出現未提交修改與未追蹤檔，且部分檔案在報告草稿寫入後才補入（AMBP r11/full_scope、`.codex` role、`edl_r11_report.py`、`r11-toolchain.json` 等）。本報告區分：

1. **HEAD 已提交基線**（初始乾淨狀態；有完整 pytest 結果）。
2. **08:42–08:43 工作樹快照**（包含正在加入但尚未完成的 r11 原型；截至該快照 `aes loop status` 仍 `FAIL_CLOSED`）。

以下行號以 **08:42 工作樹快照**為準；若並行施工繼續修改，行號可能位移。未把新測試的通過意圖當成實作已完成。

---

## 1. 總結判定

圖例：**已實作**＝有真實 runtime 路徑、fail-closed gate 與對應負測；**半實作**＝有函式/資料結構或投影，但可被自填資料繞過、未接線或未覆蓋核心不變量；**缺漏**＝無實際 runtime 能力或只有文件/示意。

| 能力 | 08:42 工作樹狀態 | 主要結論 | 最高優先修補 |
|---|---|---|---|
| FSCL 全棧 LOOP | **半實作／端到端缺漏** | 有 Goal/Plan/Grant/Lease/Effect/RoundGuard 零件，但無單一協調器自動跑 FSOC→Compiler→SBB→Execute→Assure/FSAR→RCC→repair→next phase→Mission Acceptance；`loop_audit` 僅結構投影。 | 建立唯一 execution gate 與 remaining-driven 驅動器；不得把 `loop_audit` 當 execution ledger。 |
| FSOC | **半實作** | HEAD 以數字 cohort 自動認定舊需求；工作樹新增 generic ID/lineage、`AMBP/full_scope/scope.json` 與 `full_scope.py`，但 scope.json 只有 20 個新 outcome（OUT-REQ-AES-073..092）、未列前 72 個 inherited outcome；schema 缺 task/capability/priority/oracle/acceptance kind，`tools` 僅 2/20 有值。 | 補齊 typed FSOC schema；把 72 個 inherited outcome 逐項列入或提供可驗 proof mapping；所有 lineage 需可解析 proof/authority digest。 |
| Scope 防縮 / Oracle Lock | **半實作，仍有 bypass** | `check_scope_preservation` 與 `compare_oracle_locks` 可用任意非空 `owner_authority_ref` / `authorized_change_ref` 放行削弱；未驗 parent digest、CR 檔、權威簽證；runtime 未強制呼叫。 | 拒絕無法解析的 owner/CR ref；要求 `parent_scope_digest == scope_digest(parent)`；Oracle Lock 必須由 Assure/verify_accept 強制執行。 |
| Mission Acceptance | **半實作，核心可信度不足** | 工作樹新增 `TASK/PHASE/MISSION` 分支，但 `verify_accept` 讀取呼叫者自帶的 `full_scope_ref` JSON bundle；bundle 可完全自填並取得 `FULL_SCOPE_ACCEPTED`。`RoundGuard.finish` 仍是第二條 ACCEPTED writer。 | 只允許由受信任 runner/DB 記錄產生 ledger 與 review；所有終態匯入同一 DB tx；移除或強制轉呼叫 RoundGuard 的直接 terminal 路徑。 |
| Reviewer 獨立性 / FSAR | **缺漏（僅自述 receipt／本地腳本／TOML 文字）** | `verify_reviewer_receipt` 只檢查 `fresh_context/read_only/no_repair` 自填布林與 context 字串；`full_scope.evaluate_execution` 只檢查 `independent_context` 與非空 `isolation_mechanism`；08:41 已補 `.codex/agents/aes_scope_reviewer.toml`，但仍沒有可觀察 native reviewer invocation、read-only snapshot/permission 證據。 | 加入 reviewer invocation receipt、快照 digest、唯讀 lane/permission 證據；自填 boolean 或 `PROMPT_ONLY/SELF_DECLARED` 必須拒絕，role TOML 不能單獨算證據。 |
| SBB-LI / SBB decision record | **半實作；仍非可驗 consume proof** | 08:41 已補 `AMBP/r11/SBB-DECISIONS.json` 三筆新欄位 decision record，但 `validate_sbb_decision` 只檢字段非空、source refs 多可跳過、output_digest 未驗 linked artifact；三筆 candidates 為通用兩項，無 per-candidate fit-gap/why reject，無 Compiler PACK03/04 digest 真 consumption proof。 | 統一 schema；驗 source sha/fit-gap/alternatives 與 output_digest；Compiler freeze 前拒絕缺 decision；以 decision_id/output_digest 綁 PACK03/04 與任務；執行期 reassess 必須產生 PlanRevision。 |
| TRC / JIT 真消費 | **半實作（工作樹 strict 雛型，未整合）** | 新增 strict 讀取 JSON ref 與 consumer receipt，但仍只信 JSON 自填；`orchestrator`/`verify_accept` 完全沒有呼叫 TRC 或 routing；r10 registry 8 工具只有 `consumed_by:["T71"]`；08:42 新 r11 registry 已產生但 `errors=["git:CONSUMER:CONSUMER_EXIT_NONZERO"]`，`loop_audit` strict 不檢查 consumer exit，仍可能誤放行；r11 JIT decisions 尚缺。 | 將 strict TRC/JIT 設為 grant/merge/Mission Acceptance 必經 gate；routing trigger 由 frozen task schema 派生；consumer receipt 必須綁實際 task/result/effect digest，不得由安裝任務自證。 |
| EDL 真實演化 | **缺漏（補入的 r11 報告仍非真實 paired EDL）** | `edl_dogfood.py` 是 `calc.py add(2,3)` 玩具 fixture；`edl_r10_report.py` 用字串與寫死 `same_oracle: true`。08:41 新 `edl_r11_report.py` 只是把同一 oracle 檔複製成 before/after（`same_oracle` 必然 true），再跑兩個 validator 得 after，沒有 before 重跑、clean-start whole-task replay、holdout 或完整量測，且 `regression_failures` 寫死 0。 | 以 runner 實跑 before/after run manifests；動態重算 oracle digest；加入 affected regression + holdout + whole-task replay；未量測維持 `NOT_MEASURED`，移除硬編 `same_oracle/repaired_defects/regression_failures`。 |
| 一次授權 / 有界自主 | **半實作** | 有 activation、per-task ticket/grant/lease、TTL 與部分 caps；activation 無 Owner authority/allowlisted roots/commands/network/credential/budget，`authorized_by` 預設 main；budget 欄位未被 runtime 強制；缺自動 repair/next phase 迴圈。 | 新增 mission authorization envelope（Owner ref/digest、roots/repos/effects/network/credential scope、TTL、budget），grant 只能取其子集；root fingerprint 正規化；強制 rounds/active children/budget 計數。 |
| 動態 DAG | **半實作** | `revise_plan` 有 append-only revision 與 CAS、回傳 invalidated list；但只改 plan 表，不撤銷舊 grant/lease、不清 stale task_result、不 reconcile effect、不自動由失敗/FSAR finding 生成修補 task 或保留 remaining outcome。 | 同一 transaction 內：CAS 新 revision、撤銷舊 tickets/grants/leases、保留 APPLIED effect 並要求 UNKNOWN reconcile、標記 stale task_results、persist remaining 與 repair task lineage。 |

**整體裁決**：截至 08:42，**不能宣稱新升級藍圖已落地或 full-scope 可終態**。工作樹已放入可重用的 validator 原型與部分 r11 文件/資料，但多數核心 gate 仍以「呼叫者自填 JSON / 自填布林 / 非空字串」作為證明，且多數模組未接入 `orchestrator` 的真實生命週期。

---

## 2. 測試基線

### 2.1 HEAD 已提交基線（乾淨初始工作樹）

命令（`PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`、`PYTHONPATH=src`、`-B`）：

```powershell
python -B -m aes version
python -B -m aes loop status
python -B -m pytest -o addopts='' -q -p no:cacheprovider
```

結果：

- `aes version`：`0.9.0` / `2026.12.21-r10` / `aes-joint` / Python `3.11.9`。
- `aes loop status`：`ok=true`、`STRUCTURAL_PASS_ONLY`，DOP/RCC/TRC/JIT/EDL 全 true，`owner_decision_required=[]`。
- AES full pytest：**213 passed, 2 skipped in 55.18s**。
- 2 skipped 均為 Windows 本機不允許建立 symlink：
  - `AES/tests/test_manifest_bundle.py:123`（`test_manifest_symlink_not_followed`）
  - `AES/tests/test_p8_core_runtime.py:640`（`test_host_raw_root_remains_fail_closed_for_symlink`）

### 2.2 08:38 施工中工作樹重跑（只收集既有 215 項；r11 測試檔於執行期間才出現）

- **11 failed, 202 passed, 2 skipped in 53.40s**。
- `aes loop status` 在該快照：**`FAIL_CLOSED` exit 1**。原因包含：
  - 新 `closure.project_universe` 需要 `sources.lineage` 與 `authorization_ref`，但當時 `AMBP/sources.json` 仍是 r10 無 lineage，導致舊 `REQ-AES-001..025/040/043/047`、`T01..T27` 被判 `REQ_ORPHAN_TASK` / `TASK_ORPHAN`；`RCC_LEDGER:LEDGER_IDENTITY_MISSING:authorization_ref`。
  - `AMBP/full_scope/scope.json`、`core/toolchains/r11-toolchain.json`、`evidence/r11/capability-routing-decisions.json`、`evidence/r11/dogfood/edl-r11-report.json` 當時均不存在，產生 `FSOC_SCOPE_MISSING`、`TRC_REGISTRY_MISSING`、`JIT_DECISIONS_MISSING`、`EDL_REPORT_MISSING`。
  - 舊 `test_r10_*`、`test_r9_*`、`test_r8_*` 對舊 closure 與 plugin-dist 同步的斷言失敗。
  - `test_p8_dogfood.py` 兩個測試失敗：新 `verify_accept` 將未帶 `acceptance_scope` 的舊 receipt 視為 `TASK`，不再寫 `mission_states=ACCEPTED`，但 `dogfood_p8.py` 的 validator 仍要求 `mission_states=ACCEPTED`（`state_mission_states_not_accepted`）。
- **08:42 再讀 `loop status` 仍 `FAIL_CLOSED`**：`fsoc=true`，但 DOP false（profile 已 bump 到 0.10.0/r11 與 plugin bindings 0.5/0.4/0.7，而 `orchestration.load_profile:281-287` 仍硬編期望 0.4/0.2/0.6 → `PROFILE_INVALID`）、RCC false（新 `AC-AES-118..155` 仍 `TESTED` 非 completed、contract errors 多筆）、TRC false、JIT false、EDL false；`evidence/r11/capability-routing-decisions.json` 與 `evidence/r11/loop-audit.json` 尚不存在，`core/toolchains/r11-toolchain.json` 已存在但 `errors=["git:CONSUMER:CONSUMER_EXIT_NONZERO"]`。
- 這是**施工中回歸**，不代表 HEAD 原有 213/2 基線消失；但也表示工作樹目前不能作為可交付基線。

### 2.3 新 r11 測試的注意事項

`AES/tests/test_ambp_r11_upgrade.py`（08:38 建立）已覆蓋不少欄位與 negative cases，但**多數 positive fixtures 本身即證明目前 gate 可被自填資料繞過**：

- `_bundle`（L50–L102）建立 `producer_receipt_ref = "pytest:C-{id}"`、任意 raw JSON（`{"case":..., "actual":true}`）、任意 `argv`、自填 `passed/exit=0`。
- `_reviewer`（L129–L137）只寫一個含 `# reviewer accept` 的文字檔與自填 `fresh_context/read_only=True`。
- `test_mission_gate_accepts_verified_full_scope_and_idempotent`（L279–L285）用上述 synthetic bundle 取得 `MISSION` 終態，這證明 **self-contained bundle 可通過**，不是證明真實 FSAR/runner provenance。
- `test_scope_preservation_blocks_removal_and_optional`（L163–L183）明確期待任意 `"OWNER-CR"` / `"CR-1"` 非空字串可放行 REMOVED。
- `test_oracle_lock_blocks_downgrade`（L186–L199）明確期待任意 `authorized_change_ref="OWNER-CR-1"` 可放行 85→75 降級。
- `test_trc_rejects_self_consumption_and_requires_downstream`（L370–L391）的 consumer raw 沒有 input/output digest 綁定，仍通過 strict TRC，曝露 strict `raw` 比對不完整。
- `test_remaining_outcomes_drive_next_ready_tasks`（L427–L438）只測純函式 `next_ready_tasks`，未證明 `issue_ticket`/PlanRevision/repair 會自動使用它；`test_phase_acceptance_keeps_remaining_and_no_reset`（L441–L447）亦只測純 helper 與 profile 欄位。
- `test_fsar_role_and_r11_scope_evidence_exists`（L548–L556）只檢查 TOML 文字含 `Full-Scope`/`read-only`/`Never`，不能證明 reviewer 真的被宿主限制唯讀。

---

## 3. 逐項程式落差與精確定位

### 3.1 FSCL：唯一核心 Evidence-Gated LOOP

**已有（可用零件）**

- Goal/Plan：`AES/src/aes/plan_registry.py:118-249`（GoalBinding / PlanRevision import）、`:321-369`（CAS revise）。
- Activation/ticket/grant/lease：`AES/src/aes/orchestrator.py:110-270`、`:328-426`、`:441-553`。
- Effect 冪等/UNKNOWN reconcile：`AES/src/aes/effects_v2.py:92-228`。
- Round limits：`AES/src/aes/round_guard.py:314-382`、`:384-399`。
- Structural projection：`AES/src/aes/closure.py`、`capability_routing.py`、`tool_realization.py`、`loop_audit.py`。

**缺漏**

1. **沒有 orchestrator 級的 LOOP 驅動器**。`orchestrator.issue_ticket`（`:328-426`）只做「找第一個 ready task → 發 ticket」，不是從 remaining 自動跑 complete→review→accept/repair→next phase。CLI 只暴露手動子命令 `AES/src/aes/cli.py:741-824`，沒有 `run loop` / repair orchestration。
2. **structural projection 與 execution authority 混在一起但未隔離清楚**：
   - `AES/src/aes/loop_audit.py:28-54` `_audit_ledger` 直接由 `cases.tsv` 的靜態 status 合成 `tasks[*].status="ACCEPTED"` 與 `acceptance[*].verdict="PASS"`；`:196-234` 仍只是結構 receipt。
   - 工作樹雖在 `loop_audit.py:203-218` 加 FSOC check、`:225-228` 加 `authority=STRUCTURAL_ONLY`/`can_accept_mission=False`，但它沒有被 `verify_accept` 當作唯一入口，且舊 caller/測試仍把 loop 結果當完成證據。
3. **無真實 execution ledger 生產者**：`closure.evaluate_ledger`（工作樹 `:315-382`）現在可因呼叫者把 `ledger["kind"]` 設成 `"AES_VERIFIED_EXECUTION_LEDGER"` 就回傳 `FULL_SCOPE_EXECUTION_VERIFIED`、`can_accept_mission=True`（`:332-334,361-367,377-382`）；只檢查字串欄位非空與 raw_sha256 為 64 hex，不讀 raw、不驗 producer、不連接 runner/DB。
4. **沒有真正的 remaining→RCA→PlanRevision→repair→regression 自動鏈**：`full_scope.py:524-542` 的 `remaining_outcomes` / `next_ready_tasks` 是純函式；全 repo 搜尋未見 `orchestrator` 呼叫它們。`plan_registry.revise_plan` 也未被 failure handler 自動觸發。
5. **沒有 phase 狀態機**：沒有 persisted phase/remaining、沒有「phase accepted 後保持 mission open 並自動排下一 phase」；工作樹 `verify_accept` 對 `TASK/PHASE` 只寫 `acceptance_bindings`（`orchestrator.py:1135-1147`），回傳 `remaining_outcomes=None`（`:1149-1151`），不是藍圖要求的 remaining 清單。

**最小 additive 修補**

- 新增單一 `accept_or_advance` 控制入口（可放新 `acceptance.py` 或 `full_scope.py` controller），只讀 DB 內 current activation/plan/outcomes/effects + trusted runner ledger；純 `loop_audit` 永不寫 mission ACCEPTED。
- 由 trusted runner（不是呼叫者）在執行後寫入 can-be-verified 的 raw manifest/ledger digest，並在 DB 記錄 ledger id；`evaluate_execution` 改以 ledger id 解析驗證，而非接受任意 `full_scope_ref` bundle。
- 在 `issue_ticket` 前自動呼叫 `next_ready_tasks`，把未通過 outcome/FSAR finding 轉成 repair task revision；`remaining_outcomes` 必須存在於 `TASK/PHASE` binding 回應。

---

### 3.2 FSOC 與 Scope 防縮 / Oracle Lock

**HEAD 狀態（已提交）**

- `AES/src/aes/closure.py:79-193` 使用 `R9_COHORT_MIN=49`：任何 `id` 末段 `<49` 直接標 `VERIFIED_SAME_OUTCOME`（舊行 158–166），不看 proof/lineage；`>=49` 被永遠要求 `CARRIED_OPEN`。
- 舊 `project_universe` 用 regex `REQ-AES-\d{3}` 從 `dag.expected` 文字反推 requirement-task 關聯（舊行 122–131），不是 typed relation。

**工作樹 WIP（已改善但仍不足）**

- **08:42 AMBP 實物落差**：`AMBP/full_scope/scope.json:13-285` 僅列 `OUT-REQ-AES-073..092` 共 20 個 required outcomes，沒有前 72 個 inherited outcome rows；`scope.json` 的 20 個 outcome 中只有 2 個有 `tools`，沒有任何 outcome 帶 task_ids/capability_ids/priority/oracle env/units/acceptance kind（schema 也不要求）。`AMBP/full_scope/oracle-lock.json` 38 個 case 全部 `kind=EXECUTION`，許多 test_node 是 `tests/test_ambp_r11_upgrade.py` 的 schema/self-check tests（例如 `test_scope_contract_generic_ids_and_lineage`、`test_fsar_role_and_r11_scope_evidence_exists`），不是逐條 REQ-AES-073..092 的業務 oracle。這使「full-scope」實際只覆蓋 r11 delta 20 項且以自我測試充當領域證據。
- `closure.project_universe`（`:96-218`）已改 generic token match、讀 `sources.lineage`（`:139-142`），但：
  - `task_reqs` 仍由 `expected` 文字匹配（`:143-150`），不是 task schema 的 requirement/outcome ids；任何語義關聯只能靠文字。
  - `lineage_here` 只要求非空（`:172-188`），沒有 per-outcome `proof_digest` / `authority_ref` / 等效證據檢查。
  - `authorization_ref` 來自 `sources.authorization_ref or lineage_ref`（`:207`）；目前 AMBP r10 沒有，導致新 commit 前 `loop status` FAIL。
- 新 `full_scope.validate_scope_contract`（`src/aes/full_scope.py:118-181`）：
  - 有 generic id、source_refs、cases、必要時 owner_decision_ref，但不要求 committed scope 的 `priority`、`objective_oracle/unit/env`、required task ids、required capability ids、required tool ids、mandatory acceptance kind、source revision/sha；也未驗 `source_manifest_ref`/`owner_authority_ref` 檔存在或 digest。
  - `authorized_exclusions` 只檢查 case_id/authority 非空，無 OWNER_EXCLUSION/AUTHORITY 來源驗證（`:163-176`）。
  - `parent_scope_digest` 只是可選欄位，未和 parent digest 或 revision lineage 對照。
- `check_scope_preservation`（`full_scope.py:240-272`）：
  - **執行探測已確認**：把 child 的 required outcome 移除，加入 `authorized_scope_changes:[{outcome_id:"O1",change:"REMOVED",owner_authority_ref:"totally-fake",change_ref:"nothing"}]`，回傳 `{"ok":true,"errors":[],"checked":1}`；原因是 `:256-271` 只驗非空字串，沒有驗真實 Owner CR、檔案 digest、parent digest，甚至沒有要求 child 的 `parent_scope_digest == scope_digest(parent)`。
  - 沒有檢查 oracle/units/thresholds 是否同步弱化、沒有 invalidate 下游 acceptance。
- `compare_oracle_locks`（`full_scope.py:284-328`）：
  - 有 metric 強度比較，但 `:324-326` 只要 `authorized_change_ref` 非空即放行任何 downgrade；探測 `85→10` 帶 `authorized_change_ref="anything"` 回 `ok:true`。未驗 Owner/CR 內容、未保存逐項 diff/digest。
  - `validate_oracle_lock`（`:184-237`）只比 case id 集合（`:228-234`），不驗 oracle case 的 `outcome_id` 是否等於 scope 中「宣告該 case」的 outcome；探測把 O1/O2 的 cases 與 oracle outcome_id 對調仍 `[]`。
  - 其 metrics 呼叫 `_check_metrics(row["metrics"], row["metrics"])`（`:226-227`）把 threshold spec 同時當 measured value 自檢，屬退化驗證，不能證明外部 measurement schema/單位。

**最小 additive 修補**

- 在 FSOC `outcomes[]` 補 typed `task_ids/capability_ids/tool_ids/oracle/acceptance_kind/priority/source_revision/source_sha256`；`source_manifest_ref` 和 `owner_authority_ref` 必須 resolve 到 repo 內相對安全路徑並驗 sha。
- `check_scope_preservation` 必驗 `child.parent_scope_digest == scope_digest(parent)`、child revision=parent revision+1、授權 CR 在已登錄 authority manifest 中且 digest 匹配；禁止只在 child 內新增任意 `authorized_scope_changes` 就自證。Oracle Lock 同理。
- 在 `validate_oracle_lock` 回填/驗證 `case_to_outcome` mapping；移除 `_check_metrics(spec, spec)` 自檢，改成「threshold schema」與「measured value+unit」兩個分開 validator。
- 在 `orchestrator.verify_accept` 與 `plan_registry.revise_plan` 前強制讀取 FSOC/Oracle Lock；不得只由 `full_scope_gate.py finalize` 選配執行。

---

### 3.3 Mission Acceptance（唯一中央結案入口）

**HEAD 狀態**

- `AES/src/aes/orchestrator.py:977-1088`（舊行）`verify_accept` 完全未 import/呼叫 `closure`、`full_scope`、`tool_realization`；`exact_cases` 只檢查非空且唯一（舊行 997–999），因此呼叫者可只交 `["AC-AES-52"]`。
- 舊 `AES/tests/test_vnext_runtime.py:205-320` 正是這樣做：plan 有 `t1/t2`（`:90-91`），只把 `t1` merged、`t2` 拿到 grant，就交 `exact_cases:["AC-AES-52"]`（`:300`）並成功 `verify_accept`（`:307-308`）——證明單一 case 可使 mission 結案。
- 舊 `verify_accept` 不做 required universe equality、不查 task_results/remaining、不查 effects、不查 tool consumer、不接受 `TASK/PHASE` 分層。
- `AES/src/aes/round_guard.py:339-382` 的 `finish(... outcome="ACCEPTED")` 只要求任何 64-hex `acceptance_digest` 與非空 `evidence_ref`（`:348-356`），即可把 `rounds.state` 與 `missions.state` 設成 ACCEPTED（`:366-378`）。`AES/tests/test_round_guard.py:406-418` 用 `"e"*64` 與 `"evidence://raw.json"` 直接成功；這是**第二條 ACCEPTED 終態路徑**，未驗證 acceptance binding 是否存在或有效。
- Dogfood 的 `finalize_scenario`（`AES/scripts/dogfood_p8.py:1094-1130`）先呼叫 `orchestrator.verify_accept` 再寫 `RoundGuard.finish`，兩個獨立 DB 狀態 (`mission_states` vs `missions`) 非同一交易；無 crash rollback。

**08:42 工作樹新增（半實作）**

- `orchestrator.verify_accept`（`:978-1151`）新增 `acceptance_scope`，`:1001-1003` 預設 `"TASK"`，`MISSION` 走 `full_scope_ref`（`:1026-1047`）。
- 仍然：
  - `full_scope_ref` 是 caller-supplied JSON bundle，`full_bundle` 只要求五個 dict keys（`:1027-1031`）；`b` 只比對 mission/plan_digest/subject_digest/oracle_digest/maker_context（`:1032-1040`），未比對 currently active `plan_row["revision"]`、未讀取 FSOC/Oracle 的權威來源、未要求 bundle digest 來自 trusted producer。
  - `full_scope.evaluate_execution` 接受自填 ledger/review（見 3.4/3.1），故可構造一個單-outcome synthetic bundle 使 MISSION ACCEPTED；我們用純字典/記憶體探測 `evaluate_execution` 得到 `mission_accepted:true`（raw 只是任意文字檔，producer_receipt_ref 只是 `"totally-made-up.json"`）。
  - `expected_state_revision` CAS 是**可選**（`:1049-1051`）；無此欄位就不做 current revision 比對，不符合藍圖「transaction + state_revision CAS」。
  - 沒有查 `task_results` 的 required task accepted、沒有查 `effect_attempts` 的 UNKNOWN/IN_FLIGHT/no unresolved necessary effect；`unknown_effects:[]`、`blocking_findings:[]` 只是 ledger JSON 自填欄位。
  - 沒有 `acceptance_scope` DB 欄位（`control_ledger.py:236-251` 仍是舊 schema，`acceptance_bindings` 只有舊欄位；新欄位只塞在 `receipt_json`），查詢/遷移與唯一約束無法在 schema 層保證。
  - 重播既有 binding 時（`:1081-1092`）只核 previous scope/mission state，未重新驗 receipt kind/digest/current FSOC/oracle/reviewer provenance；不是「current state/kind/revision 重新核」。
- `RoundGuard.finish` 未被改動；它仍可直接成為 terminal writer，且不要求 `orchestrator.verify_accept` 的 binding。工作樹的 `tests/test_acceptance...` 仍未覆蓋這條繞道。
- 對 `TASK/PHASE`，`:1149-1151` 的 `remaining_outcomes` 回傳 `None`，不是從 FSOC/ledger 算出的剩餘 outcome；`:1145` 只 `INSERT ... ON CONFLICT DO NOTHING`，若 mission_states 已因其他路徑 STOPPED/ACCEPTED，其他路徑也未一致處理（`verify_accept` 未呼叫 `_require_mission_open`）。

**最小 additive 修補**

- 一個 exported API（例如 `full_scope.finalize_acceptance`）與一個 DB transaction：
  1. 在 transaction 外只讀並驗 immutable raw/ledger/review；
  2. 進入 `BEGIN IMMEDIATE` 後重新取 current activation/plan/state_revision/FSOC digest/oracle digest；
  3. 驗 required universe ⊆ expected task/case/outcome、all required tasks/cases/effects/tool consumption/findings；
  4. 寫 `acceptance_bindings(kind=TASK|PHASE|MISSION, ...)`，MISSION 才更新 `mission_states='ACCEPTED'`；其他狀態保持 `EXECUTING` 並回傳 computed `remaining_outcomes`；
  5. 以 mission+scope+subject/build/plan/oracle digest 作 unique/idempotency key；重播一律重新核 current state/revision。
- 把 `RoundGuard.finish` 改為只能呼叫上述 finalizer：`outcome=ACCEPTED` 時傳入 binding id，由 finalizer 驗證後才更新 `missions/rounds`；或以同一 DB transaction 寫兩表。保留 legacy `missions` 表但不再允許直接 caller 任意 digest 設 ACCEPTED。
- 立即新增負測：`exact_cases` 少 required case、未完成 task、DB 有 UNKNOWN effect、舊 review 新 build、TASK/PHASE 不得設 mission ACCEPTED、RoundGuard 偽造 digest 必須拒。

---

### 3.4 Reviewer 獨立性 / FSAR

**現行實作**

- `orchestrator.verify_reviewer_receipt`（`src/aes/orchestrator.py:949-974`）：
  - 只檢查 `kind`、digest、`fresh_context=True`、`read_only=True`、`no_repair=True`（`:951-963`）；
  - `maker_context_id` 可由 caller 參數或 receipt 自填（`:961-963`）；context 不同只代表字串不同；
  - 檢查 candidate/plan/oracle digest 與 raw 檔 sha（`:964-973`），但 raw 檔只是任意文字，無 reviewer 實際運行紀錄、無 snapshot、無 read-only 證據。
- `full_scope.evaluate_execution`（`src/aes/full_scope.py:458-498`）：
  - 接受自填 `kind="AES_FULL_SCOPE_REVIEW"`、`full_scope=True`、`verdict=ACCEPT`（`:459-478`）；
  - `covered_outcomes` 與 required set 相同即可（`:479-486`）；
  - `independent_context=True` 只是一個 bool；`isolation_mechanism` 只排除空字串、`PROMPT_ONLY`、`SELF_DECLARED`（`:487-492`），任意 `"PROCESS"`/`"IMMUTABLE_SNAPSHOT_READ_ONLY_INSTRUCTIONS"` 都可通過；
  - `raw_ref` 只有 caller 有填才驗（`:497-498`），沒有強制 reviewer raw、沒有 host/subagent invocation receipt。
- `orchestration.validate_lanes`（`src/aes/orchestration.py:612-678`）：
  - 只在 `ckrs_full=True` 時要求 `read_only is True`（`:638-639`）；
  - 任何 lane（包括 `reviewer`/`verifier_readonly`）都必須有非空 `write_scope`（`:658-661`），沒有「reviewer 無寫入 scope」或只讀機制；
  - 角色 enum 只檢查字串（`:636-637`），不防止 reviewer lane 取得 grant 或執行副作用。
- `AES/scripts/dogfood_p8.py:919-1014` 的 reviewer 雖為獨立 Python 子程序，但 `read_only=True/fresh_context=True/no_repair=True` 都是程式自己寫死（`:993-995`），沒有 OS/sandbox 唯讀權限、沒有 native subagent read-only snapshot；`review-request.json`/candidate manifest 由同一 script 建立。
- `.codex/agents/aes_scope_reviewer.toml` 已於 08:41 補入，但內容只有 `developer_instructions` 文字（要求 fresh context/read-only/Never modify）；TOML 指示不能建立 host sandbox 或唯讀權限（完全符合藍圖 §5.5 的警告）。新測試 `tests/test_ambp_r11_upgrade.py:548-556` 只檢查 TOML 文字含關鍵詞，沒有實際 invocation/read-only 驗證。

**缺漏**

- 無 G-design / G-phase / G-final 三個關口與各自 checkpoint 輸出。
- 無 reviewer `findings[]` typed schema（`{id,source,case,expected,actual,raw_ref,classification,affected_outcomes,repair_task,regression,blocking}`）、無 blocker→DAG repair 回投。
- 無「maker 與 reviewer 不同 context 且 reviewer 確實由 host 建立/唯讀 snapshot」的可觀察 invocation receipt；`REVIEWER_RECEIPT` 只是一個可重算 digest 的自填 JSON，摘要簽章只證明未改動，不能證明 provenance/語義。
- 無 stale review invalidation（subject/build/oracle/plan 變更後重審）之 runtime gate；新 `full_scope` 有 digest 欄位檢查但仍可由 caller 用新 digest 重簽自填 review。

**最小 additive 修補**

- 新增 `REVIEWER_INVOCATION_RECEIPT`：由 host/runner（非 maker）產生，至少記 `reviewer_context_id`、`host_session/parent`、invocation argv/argv_hash、cwd、只讀快照 digest、read-only 權限依據、started/ended、raw stdout/stderr digest、subject/build/plan/oracle/fsoc digest。`verify_reviewer_receipt` 必須先驗此 receipt，再驗 review 內容。
- `evaluate_execution` 的 `full_scope` review 必須引用上述 invocation digest；`independent_context=True` 或 `isolation_mechanism` 自填不得作為獨立性證明，只接受可觀察且不在 maker 寫入權限內的路徑（否則 `INDEPENDENCE_UNVERIFIED`）。
- `validate_lanes` 對 reviewer/verifier_readonly 強制 `read_only=True`、禁止 write_scope（或改用獨立 `read_scope`），`issue_grant` 對 reviewer role 不得簽發寫入 grant；加負測「reviewer 嘗試寫 maker tree 必須 DENY」。
- `.codex/agents/aes_scope_reviewer.toml` 可作為角色設定，但必須在 invocation receipt 中 bind 其 hash 與 host sandbox 證據；文件本身不得算 pass。

---

### 3.5 SBB-LI 與 SBB decision record

**現行**

- AES `core/profiles/aes-joint.json:142-161` 只有 `sbb_side_effect_free: true` 的 profile 宣告；`src/aes/` 沒有 SBB runtime/decision consumer。08:41 已補 `AMBP/r11/SBB-DECISIONS.json` 三筆 `DSBB-R11-01..03`，欄位齊全但 candidates 只是通用 `{REUSE, REJECT_DUPLICATE_CORE}`，無 per-candidate fit-gap/why reject/evidence；`output_digest` 只是自填 64-hex，`validate_sbb_decision`/測試未重算或解析其 linked artifact，也無 PACK03/04 digest consumer proof（測試只檢查 PACK 文字含 decision_id，`:406-415`）。
- 工作樹 `full_scope.validate_sbb_decision`（`src/aes/full_scope.py:545-576`）只是欄位存在檢查：
  - 必要欄位（`:553-561`）含 `decision_id/outcome_id/trigger_basis/source_refs/candidates/decision/fit_gap/evidence_kind/pin/authority/consumer_phase/consumer_task_id/rollback/output_digest`，但只驗非空，未驗 fit_gap 內容、候選比較/why reject、evidence_kind 合法值、pin/authority/output_digest 格式與 linked artifact。
  - `tasks` 有值時只驗 `consumer_task_id in tasks`（`:564-565`），不驗 consumer_tasks 與 TRC required_tool_ids、install_task deadline、PACK03/04 consumer proof。
  - `source_refs` 在 `root` 下遇到前綴 `owner:/turn:/W/D/R` 或無 suffix 直接跳過（`:570-575`）；有 suffix 時也只在 `source_sha256` 有提供時驗（`:574-575`），缺 hash 不報錯。
- Companion repo（只讀檢查，用於介面相容性）`AES-PA-ASES/src/pa_ases/sbb.py`：
  - `STATES=("Named","Selected","Qualified","Active")`（L17–L19）、`new_ledger()` 舊 `SBB_LEDGER`（L32–L39）；
  - `decision_rows`/`write_decisions`（L383–L439）輸出欄位是 `tool_id/name/need_id/state/version_pin/license_status/smoke/exit/fallback/rollback/decision/grant_id/installed/side_effects`，沒有新藍圖要求的 `decision_id/outcome_id/trigger_basis/source_refs/candidates/fit_gap/evidence_kind/authority/consumer_phase/consumer_task_id/required_tool_ids/supersedes/output_digest`。
  - 沒有設計期 entry、執行期 reassess→PlanRevision、Evolution entry 的共同 decision id/hash 約束。

**缺漏**

- 無 design discovery dispatch（Compiler 從 FSOC 派生 candidate decisions；已有同有效 decision 的 hash cache；無必要不得全網研究）。
- 無「選定 necessary → 生成 install+qualify+integration tasks，最晚第一依賴前完成」的 DAG/TRC 投影；AES 端 `tool_realization` 只吃手動 spec，不讀 SBB decision。
- 無 compiler output 對 decision_id/hash 的實際 consumption proof；新測試只檢查 `PACK03/04` 文字含 decision_id（`tests/test_ambp_r11_upgrade.py:406-415`），這不是 digest/consumer proof，且 PACK 可由人工貼上。
- 無 execution entry 真實環境依賴失敗→同 decision id reassess→plan revision；無 `BLOCKED` decision scoped repair，不阻獨立工作；無 `REJECTED candidate`≠outcome 剔除之 typed 關聯。

**最小 additive 修補**

- 在 `full_scope.py` 或新 `sbb_contract.py` 定義 strict `SBB_DECISION_RECORD` schema（含 enum verification、required_tool_ids、supersedes、evidence_kind、pin、rollback、output_digest，及 consumer_proof `{pack_id,pack_sha256,decision_id,decision_digest}`）；`validate_sbb_decision` 驗 schema 與 proof digest 而非只欄位存在。
- 在 `AMBP/sources.json` 的 task spec 增加 typed `sbb_decision_ids`/`required_tool_ids`，Compiler 生成 PACK03/04 時嵌入 decision digest；`orchestrator.activate` 與 `issue_grant` 檢查 architecture-freeze/consumer task 的必要 decision 已存在且 digest 匹配，否則 fail-closed。
- 在 executor 失敗處理新增 `reassess_decision` hook：若 dependency failure 影響 decision，寫新的 `SBB_DECISION_RECORD`（supersedes 舊 digest）並建立 `PlanRevision`；不得用新字串/新 mission alias 規避。
- 以 companion PA `sbb.py` 相容 adapter 輸出新 record 欄位；保留舊 `SBB_LEDGER` 只讀歷史，不要以第二份 SBB core 複製到 AES。

---

### 3.6 TRC 與 JIT：真消費而非填表

**HEAD 基線問題（08:39 r10 registry 仍存在）**

- `AES/core/toolchains/r10-toolchain.json` 8 個 obligations 全部 `consumer_tasks:["T71"]`，realizations `consumed_by:["T71"]`；`T71` 是 `scripts/qualify_toolchain_r10.py` 本身（`:156-167`），不是下游業務 consumer。`T71` 自證 install/qualify/consume。
- `tool_realization.evaluate_realization` HEAD（舊行 123–168）只驗 `consumed_by` 是 list、consumer_tasks 包含 c、`consumption_ref` 非空字串；不讀所指檔案、不驗 kind/digest/plan/subject。
- `capability_routing.evaluate_routing` HEAD 只驗 trigger/authorized 是 bool、raw_ref/producer/consumer/consumption_ref 非空；`tests/test_ambp_r9_upgrade.py:336-358` 用不存在的 `raw/{cap}.json` 與 `plan-rev-2` 即通過。
- `evidence/r10/capability-routing-decisions.json` 有 3 個實際不存在的 ref（`ckrs_research.raw_ref`、`pa_sbb.consumption_ref`、`fde_execute.raw_ref` 指向 `evidence/r10/toolchain/RECEIPTS.json`）；`loop audit` 仍可因只驗非空而 RCC/JIT 綠。

**工作樹 WIP 改善與不足**

- `tool_realization.py:23-25` 擴充 `INTEGRATED/CONSUMED`；`:143-239` 加 `base_dir/strict`：
  - strict 會拒 `consumed_by == [install_task]`、要求 downstream consumer、`consumer_receipts` 非空（`:188-200`），讀 consumer raw JSON 並檢 `tool_id/pin/task_id/effect`（`:217-230`），有基本提升。
  - 但 strict 仍只把 `consumer_receipts` 當 JSON 自填，不把 item 的 `input_digest/output_digest` 和 raw 對應（`:214-216` vs `:223-227` 未比對 raw 的 digests）、不檢查 raw 的 `exit`/argv/time/檔 hash、不驗 `consumption_ref` 是否就是 consumer receipt（只驗非空字串）；`build_qualification_receipt` 仍把 `consumption_ref` 預設 `"evidence/r11/loop-audit.json"`（`:302-337`）。
- `capability_routing.py` 新增 `FEATURE_TRIGGERS`/`derive_trigger_basis`（`:66-74`）與 `strict`（`:130-225`）：
  - `trigger_basis` 僅要求非空（`:180-182`）；若 derived 有要求，只有「未 trigger / NOT_TRIGGERED / 有授權但非 INVOKED」才報 `TRIGGER_MISMATCH`（`:183-186`）；`trigger_basis` 可填任意字串，或對 derived 無要求的 capability 自行 `trigger=True`，仍會過。
  - strict 讀 raw/consumption JSON 並檢 capability/producer/output_digest/consumer/input_digest/effect/task（`:195-217`），但沒有 receipt digest、檔案 sha、版本/tree、args、time、run/subject/plan；`raw_ref` 與 `consumption_ref` 也只是兩個獨立 JSON 對欄位，不是同一 invocation 的不可偽生產者 receipt。
- 08:42 已生成 `core/toolchains/r11-toolchain.json`（8 tools 全部 state=ACTIVE、consumer T86、各有 1 個 consumer receipt），但檔案內 `errors=["git:CONSUMER:CONSUMER_EXIT_NONZERO"]`；`loop_audit` strict 不檢查 consumer raw 的 `exit`/`ok` 或 registry `errors`，因此可把失敗的 git consumer command 當成有效消費。`evidence/r11/capability-routing-decisions.json`、`evidence/r11/loop-audit.json` 尚不存在，JIT 仍 `JIT_DECISIONS_MISSING`。
- 新 `scripts/qualify_toolchain_r11.py`（`:137-218`）會實際跑 version 與 consumer command（如 `openspec list`、`paper`、`pytest`、`git diff --check`），較 r10 真實；但 consumer 命令在 qualification stage 自身執行、寫 `evidence/r11/toolchain/*-consumer.json`，未綁 `task_results`/execution ledger、未驗 `CONSUMER_TASK`（T86）已在 canonical DAG，且 `AES/src/aes/orchestrator.py` 沒有任何 TRC/routing 呼叫。
- **關鍵整合缺口**：全 repo 搜尋 `tool_realization`/`capability_routing` 的呼叫者只有 CLI、`loop_audit`、tests、scripts；`orchestrator.issue_ticket/issue_grant/record_result/merge/verify_accept` 不載入工具義務、不擋 consumer task grant、不核 consumption。即使 `loop_audit` strict 全綠，TRC/JIT 仍不是 runtime gate，只是離線稽核投影。

**最小 additive 修補**

- 把 `tool_realization.evaluate_realization(..., strict=True)`、`capability_routing.evaluate_task_routing(..., strict=True)` 接入：
  - `orchestrator.issue_ticket`/`issue_grant`：consumer task 的 required tools 若未有有效 `consumer_receipts` 或仍非 qualified/integrated/consumed，只 allow 不相依工作，回 `TOOL_BLOCKED_SCOPE`（scoped blocked），不得靠 caller 自填。
  - `orchestrator.verify_accept`：必驗每個 required tool 的 current subject/plan/consumer result digest，否則 fail。
- 定義 trusted consumption receipt schema：以 `task_result.digest` 或 runner raw digest 對應 `input_digest/output_digest`、argv/env/cwd/time、tool pin/tree、consumer task/phase；`raw_ref` 支援檔 sha，並要求 `consumption_ref` 與 consumer receipt 同一檔或同一 manifest entry。
- `capability_routing` trigger 改由 frozen task schema / gap 事件派生，不再接受 caller 傳 `task_features` 任意決定；`trigger_basis` 必須精確等於 derived basis，對 derived 無要求者禁止任意 trigger=True；fresh receipt 綁 run/subject/plan。

---

### 3.7 EDL：真實演化與度量

**現行**

- `AES/scripts/edl_dogfood.py`：
  - 建立暫存 `calc.py`（`def add(a,b): return a-b`）與 `test_calc.py`/`test_holdout.py`（L29–L35），先跑 pytest 得 before fail，再改為 `a+b`（L51–L68）。這是 **toy fixture**，不是真實 repo 缺陷。
  - 報告直接寫 `repaired_defects: 1/0`、`actual_defects:1`、`regression_failures:0/1`（L86–L93），而 `test_holdout.py` 被放在與 `test_calc.py` 相同的 oracle command（L39–L41），不是獨立 holdout；沒有 baseline commit/env/model/tool/host/seed/預算、沒有 accepted outcome ratio、語義覆蓋、per-case assertions、clean-start whole-task replay。
- `AES/scripts/edl_r10_report.py`：
  - 只讀既有文字檔，用 substring `D1_FIXED`/`LEDGER_PLAN_REVISION_MISMATCH`/`ATTRIBUTEERROR`/`STRUCTURAL_PASS_ONLY` 判 `improved`（L37–L48）；
  - **寫死 `same_oracle: True`**（L55），只算 oracle input files digest，不重跑 before/after、不從兩次 run manifest 計算 equality；
  - 寫死 `repaired_defects=2`、`regression_failures=0`，wall/tokens/cost 全部 `NOT_MEASURED`（L69–L73）；沒有 after affected regression、holdout、clean-start rerun。
- 08:41–08:42 已生成 `scripts/edl_r11_report.py`、`evidence/r11/dogfood/edl-r11-report.json` 與 before/after oracle/raw，但報告仍非 paired 真實 EDL：
  - `edl_r11_report.py:27-30` 直接 `shutil.copyfile(ORACLE, before_oracle)` 與 `copyfile(ORACLE, after_oracle)`，之後才 `:48` 比對兩者 sha；`same_oracle` 是複製相同檔造成的恆真，不是兩次獨立 run manifest 的 oracle equality。
  - 沒有重跑 before 任務；`red-d3/d4` 是先前靜態文字，`after-d3/d4`（`:31-41`）只是呼叫兩個 validator 的輸出，不是 clean-start whole-task pytest replay；無 holdout/affected regression。
  - `:76-79` 仍寫死 `actual_defects=2`、`regression_failures=0`（improved 時）並把 wall/tokens/cost/owner_interventions 記 `NOT_MEASURED`。新測試 `test_edl_r11_report_same_oracle_and_dynamic_version`（`tests/test_ambp_r11_upgrade.py:459-466`）只斷言這些欄位，不驗 before/after 真執行。

**最小 additive 修補**

- 新 `scripts/edl_r11_runner.py`（保留舊報告只讀）：以同一個 immutable task manifest 執行 before/after，記錄 baseline commit、env digest、model/tool/host（可取得才記）、seed、bounded budget、start/end、accepted outcomes/required、semantic coverage、exact-case statuses、raw paths+sha、cost/tokens or `NOT_MEASURED`。
- 建立兩次 run manifest，`same_oracle` 由 before/after manifest 的 oracle digest（corpus/task/steps/units/env）相等計算，不由 caller 寫死；before 必須 RED、after 全 required PASS 且 affected regression + fresh whole-task replay + holdout PASS，否則 `REJECTED`。
- 在 `loop_audit`（或新 gate）重新驗 manifest digest/必要 raw 存在；`repaired_defects/regression_failures/accepted ratio` 動態計算，不得硬編。

---

### 3.8 一次授權、有界自主與動態 DAG

**現行可用部分**

- `orchestrator.activate`（`:110-270`）有單一 active activation、Goal/Plan digest、LaneMatrix 驗證、lane scope 包含 task scope。
- `issue_grant`（`:441-553`）驗 ticket digest、active activation、current plan、task/lane/scope、lane 無 active lease、active children ≤3（`:465-478`），產 grant/lease/fencing token/TTL。
- `RoundGuard`：三輪上限（`round_guard.py:213-227` 限制 max_rounds 1..3；`:314-337` IN_FLIGHT/rounds）、每 root_cause 最多 2 策略（`:384-399`）、effect_id 穩定與 NOT_APPLIED 一次重試（`effects_v2.py:16-35,117-133`）、UNKNOWN 要先 reconcile（`effects_v2.py:125-131,207-228`）。
- `goal_key` 綁定阻止 RoundGuard 換 mission alias 重置（`round_guard.py:229-248`）。

**缺漏**

1. **沒有 Owner 一次授權物件**：`orchestrator.activate` 的 receipt fields（`:189-216`）只有 mission/mode/goal/plan/lane/host/ckrs digest 與 `authorized_by=actor`（預設 `"main"`，`:109,212`）；沒有 `owner_authority_ref/digest`、allowed roots/repos、commands、network、credential scope、budget、grant TTL 或 owner scope snapshot。`AMBP/OWNER-AUTHORIZATION-2026-12-21-r12.md` 是 r10 施工授權，不是 pipeline 自動驗證的 authority artifact。
2. **grant 權限不完整**：ticket/grant（`:389-410,484-511`）只有 `write_scope`、mode、task/lane、TTL；沒有 allowed commands/argv allowlist、network roots、credential scope；`effects_v2._validate_grant_lease`（`:44-89`）只把 effect target 前綴比對 write_scope，未管命令/網路/金鑰/費用。
3. **budget 未強制**：`core/profiles/aes-joint.json:67-72` 有 `tasks_max:12`、`wall_seconds_max:3600`，但全 `src/aes` 搜尋只在 `orchestration.load_profile`（`:332-344`）驗型別，不在 runtime 計數/截止；`RoundGuard` 只有 delivery rounds，無 `max_engineering_loop_iterations=5` 的 runtime 計數或 alias-resistant root fingerprint。
4. **dynamic DAG 只改 plan 表**：`plan_registry.revise_plan`（`:321-369`）在 tx 內標舊 revision SUPERSEDED、插新 revision、回傳 `invalidated_tasks`，但：
   - `_invalidated_tasks`（`:300-318`）只讀舊/新 tasks 算 impacted set，不回寫 `task_results`、不清 stale results、不撤 `dispatch_tickets`/`execution_grants`/`lane_leases`；
   - 舊 active lease 仍存在，`issue_grant` 的 `existing_lease` 檢查（`orchestrator.py:465-469`）會讓同 lane 新 ticket 得 `LANE_LEASE_CONFLICT`，直到舊 lease 到期；舊 grant 只會在下次 `verify_grant` 因 stale plan 被拒（`:555-626`），不是 revision 原子失效；
   - 沒有 failure finding→新增 repair task 的自動生成/lineage；`scripts/dogfood_p8.py:385-394` 只在 scenario 初始化時手動 revise 一次，不是 runtime loop。
5. **active children cap 只在 issue_grant**，且用 DB lease 數計算（`:470-478`）；`issue_ticket` 仍可先發很多 ticket，未在 ticket 階限制或持久化 waves。
6. **cap  evasion**：`record_strategy` 以 caller 傳入的原始 `root_cause` 字串為主鍵（`:384-399`）； `root_cause="F01"` 與 `"f01"`/不同拼法可分開計 2 策略，未有 normalized failure+outcome+oracle fingerprint；無 5 engineering loop cap。

**最小 additive 修補**

- 在 activation receipt/DB 新增 mission authorization envelope（Owner authority ref+sha、allowed repos/roots effects/network/credential scopes、budget/TTL、one-time grant id）；ticket/grant 只能是 envelope 子集，`issue_grant` 設定 max commands/network/credential scope；`effects_v2.begin_effect` 驗目標、命令、網路與 grant scope。
- 把 `tasks_max`/`wall_seconds_max`/工程 loop 5 次做成 persisted counters（以 mission_id+frozen root fingerprint 計），resume/alias 不重置；root fingerprint 正規化為 `sha256(failure_class + affected_outcome + oracle_digest)`，策略 cap 以 fingerprint 計。
- `revise_plan` 同一 transaction：撤銷舊 revision tickets/grants、release 舊 lane leases、將未完成 task_results 標 `REVISION_INVALIDATED`、保留已 APPLIED effect 並列出 pending/UNKNOWN 需 reconcile；`issue_ticket` 先 reconcile/讀 current revision，不靠 expiry 解鎖；新增 `add_repair_revision` API 由 finding/remaining 生成 task 並驗 FSOC scope 不縮。

---

## 4. 其他周邊落差（不屬於單一能力但影響可信度）

1. **`full_scope_gate.py`（工作樹未追蹤新檔）不是完整 trusted runner**：
   - `cmd_build`（`:62-101`）僅把 spec 包成 scope/oracle 並 seal，`owner_authority_ref`/`source_manifest_ref` 不 resolve/驗證；
   - `cmd_run`（`:104-194`）只執行 `kind=="EXECUTION"` 且有 `test_node` 的 case；其他 kind（藍圖要求 METRIC/STATIC/REVIEW/INHERITED/OWNER_EXCLUSION）直接寫 `NOT_RUN`（`:124-132`），無法支援多證據種類；
   - `cmd_run` 直接寫固定 `evidence/r11/full-scope/raw/<id>.json`，沒有 content-addressed immutable run dir/TOCTOU 防護/secret redaction；raw 的 `argv` 用固定 `"python"` 而非實際 executable（`:145-151`），只以 pytest exit code 當 PASS，不解析 JUnit/assertion 類型；
   - `subject_digest`（`:45-59`）以 `git ls-files -co` 包含 untracked 當下工作樹，施工中每個檔案都會改變，且 run 完不重算 subject 比對；`plan_digest` 是 `sources.json` sha（`:115`），不是 AES `PlanRevision.digest`；`--plan-revision` 只是 CLI 預設 11（`:223`），不查 DB current revision；
   - `unknown_effects:[]`/`blocking_findings:[]` 是 hardcoded（`:165-172`），沒有讀 `effect_attempts`；`cmd_finalize`（`:197-209`）只是呼叫 `evaluate_mission_files` 寫出一份 JSON，不寫入 `acceptance_bindings`/`mission_states`，也未產生 `verify_accept` 要的 `{contract,oracle,ledger,review,binding}` bundle 形狀，因此 canonical Mission Acceptance 仍需人手拼 bundle，屬可繞道。
2. **版本已 bump 但 contract 與 runtime 檢查未同步完成**：08:42 `core/profiles/aes-joint.json` 已改 `product_version=0.10.0`/`ambp_revision=2026.12.22-r11`、plugin bindings 0.5.0/0.4.0/0.7.0，`src/aes/__init__.py` 也已 0.10.0/r11；但 `src/aes/orchestration.py:281-287` 仍硬編 expected plugin bindings 0.4.0/0.2.0/0.6.0，直接造成 `loop status` 的 `DOP_PROFILE_INVALID:PROFILE_INVALID`。`core/contracts/aes-vnext.schema.json:310-351` 的 `AcceptanceReceipt`/`ReviewerReceipt` 無 `acceptance_scope/full_scope_digest/invocation receipt` 等新欄位；沒有 FSOC/FSAR/SBB decision schema。`AMBP/acceptance/cases.tsv` 新 AC-AES-118..155 目前多為 `TESTED`，`closure.validate_contract` 只接受 `PASS_TESTED`/`DOC_CONTRACT_TESTED`，故 RCC 也 FAIL_CLOSED；需正式執行/證據後才可升格，不能先改 status 假綠。另 `AMBP/sources.json` 實測已為 92 REQ / 105 DAG / 155 AC，但新測試 `tests/test_ambp_r11_upgrade.py:583-584` 仍斷言 153 AC，屬並行施工中的測試同步落差。
3. **文件與實作差距**：`AES/AMBP/blueprint/03-architecture-contracts.md:72` 已寫 ReviewerReceipt 需唯讀、未修補、maker 自審拒，但實際只信 boolean；`AES/core/policies/authority.md:5` 寫 RoundGuard 是唯一 acceptance 決策權，實際存在 `orchestrator.verify_accept` 與 `RoundGuard.finish` 兩條 terminal writer 且無共同交易。
4. **非阻塞 optional 的 DOP 是硬編白名單**：`purpose.governance_route`（`purpose.py:14-42`）只把三個 `ADVISORY_ITEMS` 設 ADVISORY；`loop_audit.py:63-81` 硬編目的與 nonblocking 清單；沒有 FSOC necessity 與 optional/required 的 typed linkage，任何未知 scope-reduction item 會落 `OWNER_DECISION_IF_SCOPE_CHANGES` 而非直接拒絕或掛到 affected outcome。
5. **Claim ceiling / 狀態誠實**：目前新舊證據均是 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，這部分方向正確；但新 r11 測試/fixtures 以 synthetic bundle 取得 `FULL_SCOPE_ACCEPTED`，若未加註「fixture 測試」容易被誤讀為真實 full-scope 能力已完成。應在報告/證據区分 `FIXTURE_SCHEMA_TEST` 與 `REAL_RUNNER_RECEIPT`。

---

## 5. 建議測試補強（最小、可執行）

1. **Acceptance 防偽**
   - 新增 `tests/test_full_scope_acceptance.py`：
     - 拿掉 `full_scope_ref` / 改 contract/oracle/ledger/review 任一 digest → 拒。
     - 舊 `test_round_guard.py:415-418` 的任意 hex+字串不得直接 ACCEPTED；只有 `orchestrator` 發出的 binding 才能在 `RoundGuard.finish` 設 terminal。
     - 少 required case / required task 未 accepted / DB 有 UNKNOWN effect / reviewer 舊 build → `MISSION_SCOPE_INCOMPLETE`/`EFFECTS_UNRECONCILED`/`STALE_REVIEW_DENIED`。
     - 並發兩個 `verify_accept` 同一 mission → 只有一個 terminal binding，舊 state_revision 被拒。
2. **FSOC / Scope / Oracle**
   - `tests/test_full_scope_contract.py`：generic `OUT-*`/`AC-*` pass；缺 source manifest sha/owner authority file/outcome task/capability/tool/oracle unit/env/acceptance kind 均拒；缺 parent_scope_digest、parent digest 不等、未登錄 fake CR ref、降級 threshold、oracle case-outcome 對調均拒；合法 CR（有 authority manifest digest）才可改 scope。
3. **FSAR / reviewer**
   - `tests/test_fsar_independence.py`：TOML/自填 `independent_context=True` 無 invocation receipt → `INDEPENDENCE_UNVERIFIED`；maker 同 context、reviewer 寫 maker tree、reviewer 無 readonly snapshot、stale candidate/build/oracle → 拒；真正 host/runner invocation＋唯讀 snapshot 才 positive。
4. **TRC / JIT**
   - `tests/test_sbb_lifecycle.py` + JIT/TRC 擴充：未知/缺檔/錯 kind/不存在 producer/consumer 自己的 T71 receipt → 拒；`trigger_basis` 非精確 derived 或 arbitrary trigger → 拒；consumer receipt 與 raw/task_result digest 不符、缺 effect/argv/time → 拒；真實 DAG 的 `T84 install → T86 consumer` 才 positive；未接 `orchestrator.issue_grant/verify_accept` 的負測要先紅。
5. **SBB-LI**
   - Compiler freeze 時缺 decision、只貼 decision_id 無 output_digest consumer proof、fit_gap 缺 alternatives/why reject、執行期換方案未 reassess→PlanRevision、SBB 副作用 install 必拒；設計期合法复用/自造最小方案 positive。
6. **Dynamic DAG / 一次授權**
   - 有 active lease/grant 時 revise_plan：舊 grant 立即 DENY、舊 lease 釋放、舊 task_result 不留為 accepted、APPLIED effect idempotent、UNKNOWN 先 readback；gap 自動生成 repair task 且保留 remaining；resume/alias 不重置 rounds/fingerprint；budget/active children 實際超限拒。
7. **EDL**
   - 移除硬編 `same_oracle=True` 後，oracle 檔變更/after 有 regression/holdout fail/缺 clean-start rerun → `REJECTED`；tokens/cost 缺失 `NOT_MEASURED`；只允許由 runner 寫的 before/after manifest 計算 `same_oracle`；禁止以 substring 判 after 綠。

---

## 6. 最小 additive 修補優先順序（不改第四 runtime / 不重造核心）

| 優先 | 修補 | 目的 / Gate |
|---|---|---|
| P0-1 | 封死 caller-supplied `full_scope_ref`/synthetic ledger：改由 trusted runner 寫 execution ledger + DB binding；`evaluate_execution` resolve ledger/receipt IDs，不接受任意自帶 JSON 當 proof。 | 關閉目前可自填 `FULL_SCOPE_ACCEPTED` 的漏洞（G02/G03/G12）。 |
| P0-2 | 單一 finalizer transaction：`verify_accept` + `RoundGuard.finish` 合流到同一 `acceptance_bindings/mission_states` tx，TASK/PHASE 永不 terminal；補 state_revision CAS 與 exact universe。 | 關閉 partial→terminal 與 dogfood 雙狀態分裂（G02/G07/G12）。 |
| P0-3 | FSAR invocation + reviewer read-only：拒自述 boolean；invocation/reviewer receipt bind snapshot/subject/build/plan/oracle/fsoc；reviewer lane 禁 write scope/grant。 | 關閉 maker 自審/偽造 review（G04）。 |
| P1-1 | FSOC scope schema + authority/parent digest/Oracle Lock gate；移除任意非空 authority bypass、修 oracle outcome mapping 與 metrics 自檢。 | 關閉 scope 防縮與 oracle 降級 bypass（G01）。 |
| P1-2 | SBB decision record + Compiler consume proof + TRC/JIT strict gate 接 orchestrator grant/accept；由 frozen task schema 派生 trigger。 | 讓 SBB-LI/TRC/JIT 從投影變成真正 runtime gate（G05/G06）。 |
| P1-3 | dynamic DAG transaction：revoke/release stale grant/lease、reconcile effects、persist remaining、自動 repair task。 | 關閉舊 lease 卡死與 remaining 不驅動（G02/G07）。 |
| P2-1 | Owner 一次授權 envelope、allowlist/budget/engineering-loop cap、root fingerprint。 | 有界自主且不需每步請示（G07/G08）。 |
| P2-2 | 真實 EDL runner + paired manifest same_oracle/holdout/whole-task metrics。 | 具真演化度量、不能 hardcode（G09/G10）。 |
| P2-3 | 同步 AMBP r11/Compiler bundle/core schema/profile/lock/plugin-dist/manifest 與新 evidence；保留舊歷史只讀。 | 版本與交付一致（G11/G12）。 |

---

## 7. 稽核命令與限制

- 未直接執行任何會刻意寫 repo 的 script（`qualify_toolchain_r10.py`、`edl_r10_report.py`、`dogfood_p8.py`、manifest build 等），亦未直接編輯 `AES` 原始碼、測試、AMBP、evidence 或 lock；唯一由本代理建立的檔案為本報告。透明註記：HEAD 基線 pytest 內既有的 `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated` 會以 `--out evidence/r10/loop-audit.json` 重寫同一份 receipt；該次執行後 `git status` 乾淨，內容 bytes 未變。
- 為驗證 WIP 邏輯，曾用 Python 在系統暫存目錄建立最小純資料字典呼叫 `full_scope.evaluate_execution` 與 `check_scope_preservation`/`compare_oracle_locks`；未把探測檔案寫入 repo。探測結果已列於 §3.1/§3.2/§3.3。
- 因並行施工在 08:32–08:43 持續修改工作樹，若後續有新 commit/未追蹤檔補入（尤其 `AMBP/full_scope/`、`AMBP/r11/`、`core/toolchains/r11-toolchain.json`、新 r11 測試與版本 bump），需在該新快照重新跑 `loop status` 與 full pytest；本報告的交易/信任邊界修補仍適用。08:42 觀察到的 `loop status` 仍為 `FAIL_CLOSED`（`fsoc=true`、其餘 DOP/RCC/TRC/JIT/EDL 多為 false）。
