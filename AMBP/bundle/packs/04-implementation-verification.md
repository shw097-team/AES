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
| T08 | T03 | CEE 描述性 evaluate、預登記一次、holdout 一次、trial cap 測試全綠 |
| T09 | T03;T04;T05;T06;T07;T08 | CLI 全命令 JSON 契約、doctor、manifest、AMBP bundle 驗證、隔離無 import 測試全綠 |
| T10 | T02;T09 | pytest 全綠；真 E2E（host probe/CKRS bind/round demo/CEE demo）raw 與 LOOP log 落地 |
| T11 | T10 | fresh reviewer 審計完成；RCA/修補/回歸後 0 P0/P1，限制明列 |
| T12 | T11 | 交付 manifest 驗證 PASS、secret scan 0、GitHub AES repo push readback（commit/tree） |
| T13 |  | AMBP 更新並以 PA-ASES compile 產生 bundle；verify PASS |
| T14 | T13 | profile/schema/scope/probe/lanes/activation 契約與負測全綠 |
| T15 | T14 | activation 強制閘門＋單一 active Goal/Plan＋mission-scoped effects＋CLI JSON errors 全綠 |
| T16 | T15 | CEE digest/holdout/lock/normalization/synthetic claim_scope 硬化全綠 |
| T17 | T15 | manifest/bundle/CKRS bridge 硬化與負測全綠 |
| T18 | T16;T17 | pytest 全綠、真 E2E、fresh review 0 P0/P1、manifest/secret scan/push readback/clean clone 驗證 |
| T19 |  | P-1 curated clone tree/plugin tree 相符、無 upstream remote、manifest/tag 完整 |
| T20 | T19 | sources r4 經 PA-ASES compile，bundle 驗證 PASS |
| T21 | T20 | AES 0.4.0 profile 綁 CKRS 0.5.0、legacy 0.6.1 拒 |
| T22 | T21 | v0.5 真 run 正測；tamper/legacy 負測 |
| T23 | T21 | goal_key alias 不可重置；ACCEPTED 必綁 acceptance digest/evidence |
| T24 | T21 | ckrs_full 缺 binding 拒；M1 single_lane_reason 必填 |
| T25 | T21 | 非 synthetic 無 provenance → EVIDENCE_UNVERIFIED；synthetic 與一般結果皆 DESCRIPTIVE_ONLY |
| T26 | T22;T23;T24;T25 | 全套 pytest/E2E/fresh review/secret scan/build/install verify/push readback；LOOP ≤5；邊界保留 |
| T27 | T20;T25 | Owner 撤回前版相對優勢需求：需求/驗收/profile/文件移除，CEE 僅 DESCRIPTIVE_ONLY |

## 驗收

- `AC-AES-01`：version 0.4.0/2026.12.20-r4/aes-joint；profile ckrs=0.5.0＋plugin tree 6fbabda、三輪、early stop、resume 不重置、lanes 3/2/4、require_single_lane_reason、claim_status 僅 native_plan_e2e/formal_release；doctor 唯讀且 profile+AMBP bundle ok
- `AC-AES-02`：AMBP bundle 由 PA-ASES compile 產生；bundle.json 必需欄位、成員 SHA、bundle_digest/content_digest 全過 files_verified>=6；tamper/未申報/不安全路徑/缺成員拒絕
- `AC-AES-03`：本機工具清單 goal/spawn/send/wait/close 可用、無 plan → ok/AVAILABLE、plan_available=false、plan_mode=portable_execplan_fallback、host_authenticity_verified=false；有 plan 則 native_plan；缺必要群組 BLOCKED_HOST_CAPABILITY + missing
- `AC-AES-04`：合法 DAG deterministic topological order 與 independent_slices；cycle/unknown dep/duplicate/缺 lane/缺 scope/goal_id mismatch/bad plan_version 全拒；平行跨 lane write_scope 重疊 WRITE_SCOPE_OVERLAP；同 lane/有依賴序共享允許
- `AC-AES-05`：round1/2 FAILED→READY；ACCEPTED 需 acceptance_digest/evidence_ref 且立即 terminal；round3 FAILED→EXHAUSTED；第4次 begin exit2 TERMINAL_STATE；rounds_used 保持 3；CLI flow 一致
- `AC-AES-06`：UNKNOWN→BLOCKED_UNKNOWN 不得 reopen；stable 64-hex goal_key 必填、同 key 換 mission/binding → GOAL_KEY_CONFLICT；同 mission binding/deadline/max_rounds 不同 MISSION_BINDING_CHANGED；resume/init 不重置 rounds_used；逾期 SCOPE_EXPIRED；stale STALE_ROUND
- `AC-AES-07`：同 mission/root cause 接受 2 個 distinct strategies；重複冪等不增 count；第 3 個 distinct → STRATEGY_CAP exit2；不同 root cause 獨立
- `AC-AES-08`：APPLIED 重複 begin/complete 重用不重送；UNKNOWN 未 reconcile begin → UNKNOWN_BLOCKS_RECONCILE；空白 evidence → EVIDENCE_REQUIRED；NOT_APPLIED 恰一次 retry，之後 RETRY_EXHAUSTED；STALE_ATTEMPT；非 UNKNOWN reconcile NOT_RECONCILABLE；effect 單列與 attempt_id 記錄
- `AC-AES-09`：CEE 描述性比較：preregister/holdout/trial_cap/duplicate/provenance 驗證；完整配對輸出描述性 metrics；claim_scope 固定 DESCRIPTIVE_ONLY；不產生任何相對優勢主張或需求
- `AC-AES-10`：歷史 legacy CKRS 0.6.1 reader 僅供既有證據遷移稽核（AES_CKRS_BINDING_RECEIPT）；不是現行 active baseline、不得被 activation 接受；v0.5 現行 binding 見 AC-AES-28
- `AC-AES-11`：CKRS full lanes 2–4（1 lane LANE_COUNT）；4 lanes 分波 [3,1]；lane scope 重疊 LANE_SCOPE_OVERLAP；canonical_writer=true 拒；重複 lane_id 拒；activation M1 必須 single_lane_reason
- `AC-AES-12`：manifest build/verify roundtrip ok；tamper 偵測 hash/bytes mismatch、unlisted、missing；absolute/backslash/../: 進 unsafe_paths ok=false
- `AC-AES-13`：src/aes 無 import pa_ases/ckrs（含 from）；原始碼無寫入 PA-ASES_Workspace/CKRS_Workspace 路徑；stdlib-only；CR-AES-001..018 存在、無虛構簽章
- `AC-AES-14`：全套 v0.4 pytest 全部通過、exit0、0 failed/0 error、named skip；raw stdout/stderr/exit 存 evidence/tests/pytest-v04.txt 與 pytest-v04-receipt.json
- `AC-AES-15`：E2E summary v0.4.0 ok=true：host probe AVAILABLE/portable fallback；activation M2 成功＋未激活 begin 拒；round3 EXHAUSTED；CKRS v0.5 binding 被 activation --ckrs-full 接受；CEE synthetic DESCRIPTIVE_ONLY；CKRS v0.5 doctor VERIFIED_READBACK；AMBP r4 bundle verify
- `AC-AES-16`：工程 LOOP log v0.4 iterations 1..N（N<=5）具名且含 execute/review/test/research/rca/repair/regression/acceptance；產品 L3 仍 ≤3、兩者分層；未完成列 partial/HOLD、不開第6次；v0.1/v0.2/v0.3 歷史 log 保留
- `AC-AES-17`：push 前 secret scan 0 findings；repo 無 token/credential/私鑰內容；憑證僅本機 helper 程序記憶體、不 echo 至 argv/log/文件
- `AC-AES-18`：shw097-team/AES remote main branch/commit/tree 與本地一致；CI 狀態按實情記錄，不冒充 required check；無網路或未 push 記 UNVERIFIED 不標 PASS
- `AC-AES-19`：activation gate：M2 缺 Goal/Plan/LaneMatrix/Host receipt → ACTIVATION_REQUIRED；DRAFT plan、bad host、bare/legacy CKRS binding 拒；M2–M4 --ckrs-full 需 v0.5 binding；M1 需 single_lane_reason；單一 active activation 衝突拒
- `AC-AES-20`：effect mission scope：所有 effect API/CLI 缺 mission_id 拒；跨 mission complete/unknown/reconcile/status → EFFECT_MISSION_MISMATCH；合法流程 APPLIED/UNKNOWN reconcile/一次重試不變
- `AC-AES-21`：CEE 硬化：prereg digest tamper 拒；holdout 未 seal 前 record 拒、未 open 前 evaluate 拒；open/evaluate 重驗 hash；holdout tamper/缺失拒；lock 衝突 STUDY_BUSY；confidence!=1-alpha 拒；pair 空白正規化重複拒；負 cost/tokens/wall 拒；synthetic claim_scope=DESCRIPTIVE_ONLY
- `AC-AES-22`：profile/scope/probe/lanes：profile 欄位竄改/缺欄 PROFILE_INVALID；scope 絕對/drive/UNC/.././別名重疊拒；probe substring 偽陽性拒、真 catalog 正測；multi-lane 缺/重複 worktree 或非法 base_commit 拒、同 base_commit 多 worktree 允許
- `AC-AES-23`：manifest：exclude 相對路徑 roundtrip；out 在 run-dir 內自我排除；duplicate/total_bytes/file_count/sha 結構 tamper 偵測；symlink/reparse 不跟隨（不支援時 skip 具名）
- `AC-AES-24`：bundle 必要成員、unique、role、安全路徑、digest、unexpected 拒；legacy ckrs_bridge 非物件 JSON/drive/traversal 拒（僅 legacy）；argparse 缺參數/未知命令/錯型別 → JSON BAD_ARGUMENTS exit2
- `AC-AES-25`：v0.4.0 E2E：host probe AVAILABLE/portable fallback；activation M2；round3 EXHAUSTED；v0.5 binding／CKRS full；CEE synthetic DESCRIPTIVE_ONLY；AMBP r4 bundle；doctor live VERIFIED_READBACK
- `AC-AES-26`：最終 v0.4 交付：pytest raw、fresh review 0 P0/P1、secret scan 0、commit/push readback、clean clone 同 digest、DELIVERY-MANIFEST 驗證 PASS、工程 LOOP ≤5、HOLD 邊界保留
- `AC-AES-27`：P-1：AES-PA-ASES tree 54b886d 與 AES-CKRS tree b48c570/plugin tree 6fbabda 相符；新 clone 無 origin；plugin identity/上游檔案未改；SHA inventory 完整
- `AC-AES-28`：CKRS v0.5：profile 0.5.0＋tree；bind-ckrs-v050 對 fresh v0.5 run 成功、tamper/legacy artifact/unlisted/manifest-O6 錯誤拒；doctor --ckrs-root 只在 name/version/tree/runtime_dependency 全符才 VERIFIED_READBACK，否則 ok=false
- `AC-AES-29`：GoalKey：同 goal_key 換 mission_id 被 GOAL_KEY_CONFLICT 拒；既有 mission 三輪狀態不可重置或擴張。
- `AC-AES-30`：缺 acceptance_digest/evidence_ref → ACCEPTANCE_EVIDENCE_REQUIRED 且保持 IN_FLIGHT；齊備才 ACCEPTED 且 round 記錄綁定
- `AC-AES-31`：M2–M4 --ckrs-full 無 v0.5 binding → CKRS_BINDING_REQUIRED；M1 缺 single_lane_reason → SINGLE_LANE_JUSTIFIED_REQUIRED；M1 非物件 lane → LANES_INVALID；合規 v0.5 binding 成功
- `AC-AES-32`：非 synthetic trial 缺 telemetry_verified/raw_ref/judge_provenance → EVIDENCE_UNVERIFIED、G0 false；型別錯 record_trial 拒；synthetic 僅 DESCRIPTIVE_ONLY、evidence_provenance_verified=false
- `AC-AES-33`：sources 2026.12.20-r4（15 turns/25 REQ/27 DAG/36 AC）由 PA-ASES compile 產生 bundle/discovery，bundle/content digest 與 members 驗證 PASS；四 PACK 與 acceptance/OpenSpec 同步
- `AC-AES-34`：全套 v0.4 pytest（含 legacy 相容修正＋新 v0.4 tests）全綠；真 CKRS v0.5 run binding、PA bundle verify、activation/round/effect/reconcile、doctor live、manifest 均實際執行
- `AC-AES-35`：fresh reviewer 0 P0/P1（或列 residual）；secret scan 0；build wheel/isolated install verify/LKG restore drill；push/remote readback/clean clone 同 digest；工程 LOOP ≤5；HOLD/license 邊界保留
- `AC-AES-36`：Owner 2026-12-20 撤回前版相對優勢需求：現行 AMBP requirements/acceptance、profile claim_status、CEE result、README/AGENTS/current docs 不再要求或產生該目標；profile 不得含退役 claim key；CEE claim_scope 固定 DESCRIPTIVE_ONLY；歷史 evidence 不改寫
