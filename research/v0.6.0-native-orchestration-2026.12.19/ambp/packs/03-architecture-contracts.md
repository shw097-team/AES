# PACK03 · 架構、契約與宿主（CKRS-V060-NATIVE-ORCHESTRATION）

## 組件

- **brief runtime**：產生 research_profile、GoalCard、ExecPlan 與 orchestration_contract。
- **orchestration runtime**：research-bootstrap、host-receipt-verify、research-closeout 薄接縫。
- **JIT controller**：批次推進、max_gap_rounds、profile-aware required nodes。
- **knowledge-search extension**：search-batch 多查詢批次與 compact receipt。
- **research Skill + methods reference**：強制原生協作流程與品質觸發表，不新增 scheduler。
- **test suite**：新功能正負測試與既有回歸。

## 契約

- `NativeOrchestrationContractV1`：required=true; goal_required=true; execplan_required=true; native_subagents_required=true; min_lanes=2; max_lanes=4; main_canonical_writer=true; receipt_required=true.
- `GoalCardV1`：objective 保留使用者 prompt 原文；done_when、constraints、budget、stop_conditions、output 精簡不重複完整 spec。
- `ExecPlanV1`：plan_profile + tasks[{id,depends_on,lane,write_scope,verification}] + lane_matrix；不含第二份行為規格。
- `HostOrchestrationReceiptV1`：kind=NativeOrchestrationReceipt；含 goal(tool,id,status)、exec_plan(tool,ref,digest)、subagents>=2 且唯一、read_only=true、canonical_writer=false、status=completed；main canonical_writer=true、canonical_parallel_writers=0。
- `SearchBatchV1`：queries 2..8；每筆獨立 query-ledger.json；batch-ledger 去重 locator；stdout 只回 compact receipt 與 per-query outcome。
- `ResearchCloseoutV1`：依序 report-audit → ledger-summary → manifest-build → manifest-verify；任一必要 gate 失敗 exit 1 並保留 details，不上報假 PASS。
- `CrossDocumentTriggerV1`：false-premise/prevention/security/RFC/跨版本/工程測試或 2+ 文件時載入 checklist；產生 alternatives_considered、later_sources_checked、negative_tests、residual_gaps。

## 宿主角色

- Codex native Goal/Plan/subagent host：執行 Goal/ExecPlan 與唯讀多子代理並提供 receipt（REQUIRE_RUNTIME_PROBE）
- CKRS Python CLI runtime：研究契約、批次命令、證據/審計/交付接縫（LOCAL_TEST_ENV_ONLY）
- PA-ASES Blueprint Compiler/FDE Stack CLI：AMBP compile/selfcheck/import、FDE 執行與驗收記錄（LOCAL_TEST_ENV_ONLY）
- GitHub target repo：推送 feature branch 與讀回證據（VERIFY_ON_PUSH）
