# Core Commander/PLAN/Reviewer R0 — JIT O1b／O3b Gap Closure

## Trigger

Strict report audit 通過（11/11 dimensions、11/11 source files coverage、95 locators）後仍有四個實質證據／源碼缺口。O4 觸發 O1b 定向重讀與 O3b 綜合，不把缺口升格 PASS。

## Gap 1 — CORE_RRR_ABAR_ROLE_PROFILES_MISSING

- 定向重讀：`AES/src`, `AES/tests`, `AES/scripts`, `AES/.codex`, `AES/core` 搜尋 `ABAR|RRR|ADMITTED_FOR_AMBP|ADMITTED_FOR_CONSTRUCTION|reviewer_profile` 無匹配；`.codex/agents` 只有 `aes_scope_reviewer.toml`（FSAR）；`orchestrator.verify_accept` 只認 TASK/PHASE/MISSION；`full_scope` 只認 `AES_FULL_SCOPE_REVIEW`；`research_adapter.py:443` 回 `semantic_quality_status="NOT_ASSESSED"`；`tests/test_core_lane_admission.py` 不存在（36 個 TT candidate nodes 0 存在）。
- 結果：**UNRESOLVED — CORE-06/CORE-07 `MISSING_BLOCKED`**。需 Owner CR 與 schema/evaluator/consumer + exact tests，才能關閉 G05/G06/G14。

## Gap 2 — CORE_SOLE_TERMINAL_ROUNDGUARD_SECOND_ACCEPTED

- 定向重讀：`round_guard.py:368-401` 詳細行；`AGENTS.md:27` 唯一 terminal；`orchestrator.py:1004-1006` 支援 TASK/PHASE/MISSION；`tests/test_ambp_r11_upgrade.py:238-252` 只查 orchestrator `mission_states`。RoundGuard 以任何同 mission/digest 的 ACCEPTED binding 將 `new_state="ACCEPTED"` 並 `UPDATE missions SET state=?`，回傳 `mission_terminal=false` 不阻止已寫入；另 `missions/effects` vs `mission_states/effect_attempts` 雙表、stop 未同步。
- 結果：**UNRESOLVED P0 源碼風險 — CORE-03/G15**。需 terminal/scope guard 或單一 writer 設計、雙表一致性與 live regression（不本輪修改 code）。

## Gap 3 — CORE_PLAN_INVALIDATION_GLOBAL_AND_NO_PERSISTED_REVIEW_INVALIDATION

- 定向重讀：`plan_registry.py:300-318,345,367-381` 已算 `invalidated_tasks` 但 SQL 只以 `mission_id`／`plan_revision<new_rev` 全量撤銷 tickets/grants/leases/results；`control_ledger.py:225-251` 的 reviewer_receipts／acceptance_bindings 無 `state/stale/invalidated`；`orchestrator.py:965-970,1060-1070` 與 `full_scope.py:1160-1168` 只在讀取時按 digest 拒收；無 persisted validation/影響範圍 review。
- 結果：**UNRESOLVED — CORE-04/CORE-10/G04/G07/G09**。需 affected-set closure（或明確 global fail-closed CR）與 persisted stale invalidation + tests。

## Gap 4 — CORE_HOST_JIT_COMPOSITION_CONVERGENCE_EVIDENCE

- 定向重讀：`AES_HOST_RAW_ROOT` UNSET；`host_adapter.py:24-31,80-166` 為 caller-supplied raw export parser 且 claim ceiling `TEST_ENV_ONLY_NOT_ATTESTATION`；`orchestration.py:170-234` probe 多由 caller token；`delegation.py:195-242` 有局部 worktree/time overlap 結構；`capability_routing.py:19-64,134-263` 有 14 能力 routing，但無 context/skill/prefab/trajectory/harness；無 matched CEE telemetry；r12 FSAR 舊 subject、7 advisory、host false。
- 結果：**UNRESOLVED — CORE-05/08/09/11/G13/G14/G18**。需真 host raw/sandbox 或如實保留 LOCAL/LIMITED，另補 JIT 七職責實作與配對 telemetry。

## Synthesis

四個 gaps 全數仍 OPEN／BLOCKED，並新增 7 個僅為本 run 候選的 `LOCAL-CR-*`（非正式 CR 號）；不阻止只讀 R0 研究交付與 GitHub 推送，但阻止任何 v1 施工／Grant／ABAR／FSAR／Release。`research_status=LIMITED`；`claim_ceiling=PLAN_ONLY`；`host_authenticity_verified=false`。
