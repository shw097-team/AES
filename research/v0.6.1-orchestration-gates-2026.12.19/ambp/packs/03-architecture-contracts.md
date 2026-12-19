# PACK03 · 架構、契約與宿主（CKRS-V061-ORCHESTRATION-GATES）

## 組件

- **three Skills**：所有入口一致宣告 mandatory gate 與原子查詢例外。
- **orchestration runtime**：host probe、research gate、activation/completion receipt、role/closeout enforcement。
- **CLI dispatch seam**：解析 run-dir/actor，套用 deny-by-default 檢查；保留舊原子入口。
- **tool budget**：profile 上限、原子鎖扣款、soft warning、hard stop。
- **tests + evidence**：RED→GREEN 正負案例、全套回歸、fresh review 與 push readback。

## 契約

- `ResearchGateV1`：kind=ResearchGate；status in PENDING_HOST_ACTIVATION/ACTIVE/COMPLETED/BLOCKED_HOST_CAPABILITY；run_binding 覆蓋 brief/goal-card/execplan/jit-state/lane prompts。
- `HostCapabilityProbeV1`：ok=true 需有 goal、spawn、send、wait、close；plan 缺失可標 portable_execplan_fallback；缺必要能力回 BLOCKED_HOST_CAPABILITY。
- `HostReceiptVerifyV1`：保留既有結構/綁定驗證；phase activation 驗前寫 host-activation；phase completion 驗後寫 host-completion；unsigned 不宣 host authenticity。
- `ToolBudgetV1`：limits/used 含 search_rounds,total_queries,drilldowns,gated_cli_calls；atomic lock/update；超 hard 回 SEARCH_BUDGET_EXHAUSTED；soft 回 warning。
- `RoleGateV1`：actor=main 可全操作；lane:<id> 僅唯讀 retrieval/research；lane 的 canonical/final 命令回 ACTIVATION_ROLE_FORBIDDEN。
- `ResearchCloseoutV2`：require gate ACTIVE/COMPLETED 與 activation/completion 檔；原 report-audit/ledger/manifest gates 保留；缺件非零不留假 PASS。

## 宿主角色

- Native Codex Goal/Plan/Subagent tools：唯一執行平面；receipt 由 harness 與 rollout 交叉核對（REQUIRE_RUNTIME_PROBE）
- CKRS Python CLI runtime：研究治理與薄接縫閘門（LOCAL_TEST_ENV_ONLY）
- PA-ASES Blueprint Compiler + FDE Stack：AMBP compile/selfcheck/import 與 acceptance 對帳（LOCAL_TEST_ENV_ONLY）
- GitHub target repo：推送 feature branch 與 readback（VERIFY_ON_PUSH）
