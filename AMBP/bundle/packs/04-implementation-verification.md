# PACK04 · 施工、驗收與交付（AES）

## 切片 DAG（投影原生 tasks.md，不另立清單）

| 任務 | 依賴 | 退出 |
|---|---|---|
| T01 |  | AES 目標、Owner 授權、三主權/紅線凍結，PRODUCT_HOLD/J5 陳述一致 |
| T02 | T01 | PA-ASES compile 成功；AMBP bundle digest/成員驗證 PASS |
| T03 | T01 | profile/schema/GoalCard/ExecPlan/LaneMatrix validator 與 negative tests 全綠 |
| T04 | T01 | 三輪/早停/UNKNOWN/策略上限/並行交易測試全綠 |
| T05 | T04 | effect_id 重整測試全綠（APPLIED 重用、UNKNOWN reconcile、NOT_APPLIED 一次重試） |
| T06 | T03 | host-probe 對本機工具清單回 plan_available=false + portable fallback；缺必要群組回 BLOCKED |
| T07 | T03 | 真 CKRS run 或 fixture gate 通過 binding；tamper/stale/缺 receipt 必拒 |
| T08 | T03 | CEE 預登記一次、holdout 一次、trial cap、G0/G1/G2/verdict 測試全綠 |
| T09 | T03;T04;T05;T06;T07;T08 | CLI 全命令 JSON 契約、doctor、manifest、AMBP bundle 驗證、隔離無 import 測試全綠 |
| T10 | T02;T09 | pytest 全綠；真 E2E（host probe/CKRS bind/round demo/CEE demo）raw 與 LOOP log 落地 |
| T11 | T10 | fresh reviewer 審計完成；RCA/修補/回歸後 0 P0/P1，限制明列 |
| T12 | T11 | 交付 manifest 驗證 PASS、secret scan 0、GitHub AES repo push readback（commit/tree） |

## 驗收

- `AC-AES-01`：version 0.1.0/2026.12.19-r1/aes-joint；profile 精確值（三輪、early stop、resume 不重置、lanes 3/2/4、M0–M4、claim NOT_PROVEN）；doctor 唯讀且 profile+AMBP bundle ok
- `AC-AES-02`：AMBP bundle 由 PA-ASES compile 產生；bundle.json 必需欄位、成員 SHA、bundle_digest/content_digest 全過 files_verified>=6；tamper/未申報/不安全路徑/缺成員拒絕
- `AC-AES-03`：本機工具清單 goal/spawn/send/wait/close 可用、無 plan → ok/AVAILABLE、plan_available=false、plan_mode=portable_execplan_fallback、host_authenticity_verified=false；有 plan 則 native_plan；缺必要群組 BLOCKED_HOST_CAPABILITY + missing
- `AC-AES-04`：合法 DAG deterministic topological order 與 independent_slices；cycle/unknown dep/duplicate/缺 lane/缺 scope/goal_id mismatch/bad plan_version 全拒；平行跨 lane write_scope 重疊 WRITE_SCOPE_OVERLAP；同 lane/有依賴序共享允許
- `AC-AES-05`：round1/2 FAILED→READY；ACCEPTED 立即 terminal；round3 FAILED→EXHAUSTED；第4次 begin exit2 TERMINAL_STATE；rounds_used 保持 3；CLI flow 一致
- `AC-AES-06`：UNKNOWN→BLOCKED_UNKNOWN 不得 reopen；同 mission binding/deadline/max_rounds 不同 MISSION_BINDING_CHANGED；resume/init 不重置 rounds_used 且續號；逾期 SCOPE_EXPIRED；stale round STALE_ROUND；empty candidate/invalid outcome 拒
- `AC-AES-07`：同 mission/root cause 接受 2 個 distinct strategies；重複冪等不增 count；第 3 個 distinct → STRATEGY_CAP exit2；不同 root cause 獨立
- `AC-AES-08`：APPLIED 重複 begin/complete 重用不重送；UNKNOWN 未 reconcile begin → UNKNOWN_BLOCKS_RECONCILE；空白 evidence → EVIDENCE_REQUIRED；NOT_APPLIED 恰一次 retry，之後 RETRY_EXHAUSTED；STALE_ATTEMPT；非 UNKNOWN reconcile NOT_RECONCILABLE；effect 單列與 attempt_id 記錄
- `AC-AES-09`：CEE preregister 必填/arms N,P,C,J/一次/digest 穩定；holdout seal/open 各一次；trial cap/duplicate/未 prereg 拒；缺 G0 metrics→FAIL_G0；缺 cost→COST_UNKNOWN；未達 delta→QUALITY_NOT_PROVEN；完整配對<3→INCONCLUSIVE；PASS 僅當 G0/G1/G2 + interaction CI low>0 + J>N/P/C
- `AC-AES-10`：合法 ACTIVE/COMPLETED gate 產出 AES_CKRS_BINDING_RECEIPT、run_binding_verified=true、ACTIVE 無 completion、COMPLETED 綁 completion；host_authenticity_verified=false；LOCAL_TEST_ENV_ONLY_STRUCTURAL；tamper 任一 hash/缺 gate/缺 completion/digest 非64hex 皆 CKRS_BINDING_INVALID
- `AC-AES-11`：CKRS full lanes 2–4（1 lane LANE_COUNT）；4 lanes 分波 [3,1]；lane scope 重疊 LANE_SCOPE_OVERLAP；canonical_writer=true LANES_CANONICAL_WRITER；重複 lane_id LANES_DUPLICATE；activation：M1 要 ExecPlan、M2–M4 要 GoalCard+ExecPlan+HostReceipt；M3 portable strict_native_claim=BLOCKED_LIMITED_PORTABLE_FALLBACK
- `AC-AES-12`：manifest build/verify roundtrip ok；tamper 偵測 hash/bytes mismatch、unlisted、missing；absolute/backslash/../: 進 unsafe_paths ok=false
- `AC-AES-13`：src/aes 無 import pa_ases/ckrs（含 from）；原始碼無寫入 PA-ASES_Workspace/CKRS_Workspace 路徑；原 workspace 未修改；CR-AES-001..005 存在、無虛構簽章、stdlib-only
- `AC-AES-14`：全套 pytest 8 個 test 模組全部通過、exit0、0 failed/0 error、77 tests；raw stdout/stderr/exit 存 evidence/tests；任何 skip 具名
- `AC-AES-15`：E2E summary ok=true：host probe AVAILABLE/plan_available=false；round3 EXHAUSTED/fourth begin TERMINAL_STATE；CKRS gate COMPLETED/completion_bound=true/host_authenticity_verified=false；CEE demo synthetic=true；bundle files_verified=6；profile claim NOT_PROVEN
- `AC-AES-16`：LOOP log 迭代 1..N（N<=5）具名且含 execute/review/test/research/rca/repair/regression/acceptance；未完成列 partial/HOLD，不開第 6 次
- `AC-AES-17`：push 前 secret scan 0 findings；repo 無 token/credential/私鑰內容；憑證僅本機 helper 程序記憶體、不 echo 至 argv/log/文件
- `AC-AES-18`：shw097-team/AES remote main branch/commit/tree 與本地一致；CI 狀態按實情記錄，不冒充 required check；無網路或未 push 記 UNVERIFIED 不標 PASS
