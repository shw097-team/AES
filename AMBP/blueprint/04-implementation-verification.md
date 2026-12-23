# PACK04 — 施工、驗收與交付（AES v1.0.0 / 2026.12.23-r14）

## 1. 單一施工 LOOP 的階段（非縮 scope）
S0 基線/來源 → S1 R0 研究整合 → S2 架構與工作包凍結 → S3 完整 AMBP 編譯 → S4 破壞性/全覆蓋審查 → S5 RCA/修補/重編/回歸 → S6 fresh ABAR/FSAR 層級審查 → S7 Native E2E/Grant/Lease/Effect → S8 交付/readback。
所有 78 個工作包均屬 active 最終範圍；階段/波次只是依賴排序，不是 MVP 或 scope 切割。

## 2. 工作包分類
R0-01..18（研究整合）、E01..E12（工程實作）、K01..K12（CKRS）、BC01..BC12（Blueprint Compiler）、FDE-01..12（FDE Stack）、CORE-01..12（指揮官/Plan/Reviewer/終態/失效/JIT/收斂）、G00..G09/FINAL（交付閘門）。

## 3. 完整 DAG（208 tasks）
| task_id | depends_on | expected / exit |
|---|---|---|
| T01 |  | AES 目標、Owner 授權、三主權/紅線凍結，PRODUCT_HOLD/J5 陳述一致 |
| T02 | T01 | PA-ASES compile 成功；AMBP bundle digest/成員驗證 PASS |
| T03 | T01 | profile/schema/GoalCard/ExecPlan/LaneMatrix validator 與 negative tests 全綠 |
| T04 | T01 | 三輪/早停/UNKNOWN/策略上限/並行交易測試全綠 |
| T05 | T04 | effect_id 重整測試全綠（APPLIED 重用、UNKNOWN reconcile、NOT_APPLIED 一次重試） |
| T06 | T03 | 現行 host-probe 只依 caller/fixture token 清單回 portable fallback；此結果不得宣稱宿主永久無 Native Plan；R2-P2 真 adapter 另見 T30 |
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
| T20 | T19 | 歷史 r4 compile 成果：sources r4 經 PA-ASES compile 產生 bundle；v0.5 r5 重編由本輪 T28–T38／r5 交付另證 |
| T21 | T20 | AES v0.5 profile 綁 CKRS 0.5.0、legacy 0.6.1 拒；v0.4 baseline 回歸保留 |
| T22 | T21 | v0.5 真 run 正測；tamper/legacy 負測 |
| T23 | T21 | goal_key alias 不可重置；ACCEPTED 必綁 acceptance digest/evidence |
| T24 | T21 | ckrs_full 缺 binding 拒；M1 single_lane_reason 必填 |
| T25 | T21 | 非 synthetic 無 provenance → EVIDENCE_UNVERIFIED；synthetic 與一般結果皆 DESCRIPTIVE_ONLY |
| T26 | T22;T23;T24;T25 | 全套 pytest/E2E/fresh review/secret scan/build/install verify/push readback；LOOP ≤5；邊界保留 |
| T27 | T20;T25 | Owner 撤回前版相對優勢需求：需求/驗收/profile/文件移除，CEE 僅 DESCRIPTIVE_ONLY；v0.4 歷史保留 |
| T28 |  | LOCAL_TESTED（R2-P0/REQ-026）：Owner v05/CR-019、baseline inventories、candidate branch 規劃、狀態分離與 errata；原始上游無 diff、baseline tag 不動、現行測試不倒退 |
| T29 | T28 | LOCAL_TESTED（R2-P1/REQ-027）：vNext contracts/profile/migration、legacy route 保留；schema 負測與舊 SQLite migration 成功 |
| T30 | T29 | LOCAL_TESTED（R2-P2/REQ-028）：Codex Native Goal/Plan raw parser、NativeBindingReceipt、evidence_class/freshness；fixture 不得充當 strict；無真 raw 只 LIMITED/BLOCKED |
| T31 | T29 | LOCAL_TESTED（R2-P2/REQ-029）：GoalBinding、append-only PlanRevision、CAS、supersede、invalidation；每 mission ≤1 ACTIVE，舊版 immutable，過期拒 |
| T32 | T30;T31 | LOCAL_TESTED（R2-P3/REQ-030）：ExecutionGrant/LaneLease/verify-grant、PA strict execute gate、cross-store UNKNOWN/reconcile；DENY/過期/撤銷/錯 scope exit2 零效果 |
| T33 | T32 | LOCAL_TESTED（R2-P4/REQ-031）：DispatchTicket/HostEventVerification/DelegationReceipt、≥2 native child IDs/time overlap/2 disjoint worktrees/Main merge/regression；threads/sequential 拒 |
| T34 | T33 | LOCAL_TESTED（R2-P5/REQ-032）：bounded L3、effect_id/attempt_id、AcceptanceReceipt、telemetry UNKNOWN、budget/no-progress、故障注入；UNKNOWN 不重送、NOT_APPLIED 一次 |
| T35 | T32 | LOCAL_TESTED（R2-P6/REQ-033）：CKRS v0.5 request/handoff/hash binding、task input_digest 引用、0.6.x 拒；結構完整≠語義品質 |
| T36 | T34;T35 | LOCAL_TESTED（R2-P7/REQ-034）：PA assure/deliver/install/rollback receipts、fresh ReviewerReceipt、AESIntegrationEvidenceManifest、完整跨核 E2E；缺件/tamper/self-review 拒 |
| T37 | T36 | PLANNED（R2-P7-PG/REQ-035）：Owner 明示 Promotion Gate 前不得改 main pin/lock/tag/identity；enforcement matrix、claim ceiling、HOLD/license/release 不變 |
| T38 | T28;T37 | PLANNED（R2-P8/REQ-036）：OIRP/AIKD/SBB/RCA/CEE/CI hardened 各自 CR、可選不阻塞核心；不得新增第五 plugin/runtime/entry/required check；完成後仍不改 HOLD/license/release |
| T39 | T38 | AUTHORIZED_NOW（REQ-037）：AMBP r8 主用＋可執行施工、CR-AES-025、基線凍結、P8 runtime implemented local tested |
| T40 | T39 | PASS_TESTED（REQ-045）：CKRS 兩紅修復、strict guard 接入 exporter、request/plan/task binding、tree pin 對帳 |
| T41 | T39 | PASS_TESTED（REQ-038）：同 DB goal binding adoption、binding_json NULL、activation 單一權威；same-DB E2E |
| T42 | T39 | PASS_TESTED（REQ-037）：Adaptive Routing need/risk→M0–M4；無 host 不升 M3 |
| T43 | T41 | PASS_TESTED（REQ-039/040）：OIRP＋AIKD executable runtime 與負測 |
| T44 | T43 | PASS_TESTED（REQ-041）：CEE DESCRIPTIVE_ONLY、退役 claim 拒、evidence verification 加嚴 |
| T45 | T39 | PASS_TESTED（REQ-042/043）：SBB 狀態機＋RCA Specialist runtime 與 agent config |
| T46 | T41;T43;T44;T45 | PASS_TESTED（REQ-044）：strict gate/Assure/Deliver/evidence 加嚴；trusted root/DB/ACL/fencing |
| T47 | T46 | PASS_TESTED（REQ-046）：host raw export、真實 host probe、local lanes receipts、hash-pinned CI candidate |
| T48 | T46;T47 | PASS_TESTED（REQ-046）：整合 dogfood T-G28、recompile、fresh review、manifest/secret scan |
| T49 | T48 | PASS_TESTED（REQ-037/047）：AMBP r8、plugin-dist runtime 同步、lock/profile/bundle、secret scan 0 |
| T50 | T49 | PASS_TESTED（REQ-046/047）：版本化 promotion／安裝回讀與工具鏈掛載驗證 |
| T51 | T50 | PASS_TESTED（REQ-048）：R2-P8 remediation 全量回歸、dogfood、fresh review、install/readback、GitHub push |
| T52 | T51 | PASS_TESTED（REQ-049）：DOP purpose/nonblocking profile＋governance_route 正負測 |
| T53 | T52 | PASS_TESTED（REQ-049）：advisory 非阻斷、安全仍阻、REPAIR_INTERNAL/DEGRADE_SCOPED_LIMITED |
| T54 | T52 | PASS_TESTED（REQ-050）：RCC universe/lineage exact-set；孤兒/cycle/降級拒 |
| T55 | T54 | PASS_TESTED（REQ-051）：closure CLI project/verify/summary 正負測 |
| T56 | T54 | PASS_TESTED（REQ-052）：TRC obligation 15 欄位/deadline/狀態分離；SBB 零副作用 |
| T57 | T56 | PASS_TESTED（REQ-053）：tools project/verify CLI；UNRESOLVED pin/orphan/unqualified 拒 |
| T58 | T55,T57 | PASS_TESTED（REQ-054）：14 能力路由四狀態；triggered 未調用/orphan/未考慮拒 |
| T59 | T58 | PASS_TESTED（REQ-055）：EDL Tier B 真缺陷 same-task red→green；動態 metadata；REJECTED 負測 |
| T60 | T52,T58 | PASS_TESTED（REQ-056）：CI pinned sibling/hash-locked/root harness；native missing 負測；ruleset 不變 |
| T61 | T55,T56 | PASS_TESTED（REQ-057）：closure_preflight positive STRUCTURAL_PASS_ONLY；4 負測 FAIL_CLOSED exit1 |
| T62 | T55 | PASS_TESTED（REQ-058）：Owner summary；缺值 NOT_MEASURED、不填零 |
| T63 | T58,T62 | DOC_CONTRACT_TESTED（REQ-059）：具名工具/選型/工作流矩陣；防降級/退役 claim 檢查 |
| T64 | T53,T57,T58,T59,T60,T61,T62,T63 | PASS_TESTED（REQ-060）：AMBP r9 四 PACK/bundle/OpenSpec/CR-AES-026/AC-78..97；版本 0.8.0；PLANNED=0 |
| T65 | T64 | PASS_TESTED（REQ-060）：plugin-dist runtime/profile/lock/bundle 同步；verify_bundle digest 一致 |
| T66 | T65 | PASS_TESTED（REQ-060）：release ZIP v0.8.0、manifest/secret scan/install readback |
| T67 | T64,T65 | PASS_TESTED（REQ-060）：AES/PA/CKRS 全量回歸＋Tier A dogfood＋EDL＋closure preflight raw |
| T68 | T67 | PASS_TESTED（REQ-060）：r9 自檢（破壞性缺漏/來源反向/整合回歸/飄移/覆蓋/防降級/可行/治理） |
| T69 | T66,T68 | PASS_TESTED（REQ-060）：commit/push/tag v0.8.0/remote readback；歷史 bytes 不改寫 |
| T70 | T69 | PASS_TESTED（REQ-061）：OpenSpec 2.4.1/mise 2026.12.14/REA 7.2.0/Node 24.24.0/zizmor 1.33.1 實際安裝＋版本探針 |
| T71 | T70 | PASS_TESTED（REQ-062）：qualify_toolchain_r10.py 執行 8 工具真實命令並產生 ACTIVE TRC receipts |
| T72 | T69 | PASS_TESTED（REQ-063）：D1 closure strict plan_revision/contract_digest/mission identity 修補 |
| T73 | T69 | PASS_TESTED（REQ-064）：D2 tools project canonical sources.json DAG 與逗號/分號解析修補 |
| T74 | T72,T73 | PASS_TESTED（REQ-067）：真實缺陷 D1/D2 red→修補→同 oracle 綠 EDL Tier B 報告 |
| T75 | T71,T72,T73 | PASS_TESTED（REQ-065）：loop audit\|status 整合 RCC/TRC/JIT/EDL/DOP fail-closed |
| T76 | T75 | PASS_TESTED（REQ-066）：14 能力 JIT routing decisions 全量具名並由 loop audit 驗證 |
| T77 | T76 | PASS_TESTED（REQ-068）：DOP purpose/nonblocking 強制、owner_decision_required=[]、optional 非阻斷 |
| T78 | T71,T77 | DOC_CONTRACT_TESTED（REQ-069）：r10 具名工具矩陣、無候選/缺口詞樣、防降級 |
| T79 | T74,T75,T76,T77,T78 | PASS_TESTED（REQ-070）：AMBP r10 sources/四 Blueprint/OpenSpec/CR-027/auth r12/bundle 重編 |
| T80 | T79 | PASS_TESTED（REQ-070）：版本 0.9.0/r10 profile/lock/plugin-dist/release zip 同步 |
| T81 | T80 | PASS_TESTED（REQ-071）：r10 evidence（toolchain/EDL/loop audit/pytest/secret scan/install probe/release receipt/self-check） |
| T82 | T74,T81 | PASS_TESTED（REQ-071）：AES full pytest＋PA/CKRS 回歸＋CI 同 SHA success |
| T83 | T82 | PASS_TESTED（REQ-072）：commit/push/tag v0.9.0/Release/readback；歷史 r9/舊 tags bytes 保留 |
| T84 | T83 | PASS_TESTED（REQ-077）：8 工具真實 probe＋下游 consumer receipts；qualification 與 consumption 分離 |
| T85 | T84 | PASS_TESTED（REQ-073,REQ-074）：generic FSOC/lineage/Oracle Lock/scope preservation |
| T86 | T84 | PASS_TESTED（REQ-076,REQ-077）：verified execution ledger + FSAR review + 真消費 |
| T87 | T85 | PASS_TESTED（REQ-075）：TASK/PHASE/MISSION 分離、CAS、idempotent full-scope terminal gate |
| T88 | T84 | PASS_TESTED（REQ-077）：derived trigger + strict JIT 檔案/kind/digest/consumer 驗證 |
| T89 | T85 | PASS_TESTED（REQ-078）：SBB decision records、fit-gap、consumer task、rollback |
| T90 | T89 | PASS_TESTED（REQ-078,REQ-087）：Compiler PACK03 消費 SBB decision_id/output_digest；單核雙入口 |
| T91 | T85 | PASS_TESTED（REQ-080）：structural projection 隔離、generic IDs、can_accept_mission=false |
| T92 | T87 | PASS_TESTED（REQ-079）：remaining outcomes、next ready tasks、phase open、bounded counters |
| T93 | T84 | PASS_TESTED（REQ-081）：D3/D4 red→修補→same oracle 機械比對 report；動態版本 |
| T94 | T86,T91 | PASS_TESTED（REQ-082）：DF-01..20 + FS/SBB 負向/正向實際測試 |
| T95 | T86 | PASS_TESTED（REQ-083,REQ-084）：FSAR role + distinct-context 全量 review |
| T96 | T85 | PASS_TESTED（REQ-085）：lineage、CR-028、auth-r13、current truth |
| T97 | T89 | DOC_CONTRACT_TESTED（REQ-086）：具名工具/技術/工作流覆蓋矩陣、防降級 |
| T98 | T90,T96 | PASS_TESTED（REQ-087）：AMBP r11 92 REQ/105 task/153 AC、四 Blueprint/OpenSpec/bundle |
| T99 | T98 | PASS_TESTED（REQ-087）：GOAL/MASTER/README/profile/plugin bindings 同步 |
| T100 | T99 | PASS_TESTED（REQ-088）：0.10.0/r11 版本、plugin runtime/scripts、release ZIP |
| T101 | T100 | PASS_TESTED（REQ-088）：manifest verify、isolated install tree match、LKG rollback |
| T102 | T93,T94,T95,T101 | PASS_TESTED（REQ-089）：full-scope runner/FSAR acceptance、loop audit STRUCTURAL_PASS_ONLY |
| T103 | T102 | PASS_TESTED（REQ-089）：AES/PA/CKRS pytest 全綠、secret scan 0 |
| T104 | T103 | PASS_TESTED（REQ-090）：commit/push/tag v0.10.0/Release/readback；歷史 tags 保留 |
| T105 | T97,T103 | PASS_TESTED（REQ-091,REQ-092）：self-check/漂移/覆蓋/非阻斷/交接完整 |
| T106 | T105 | PASS_TESTED（REQ-093,REQ-094,REQ-095）：FSOC v2 full universe/authority/parent/CR/Oracle mapping/metric |
| T107 | T106 | PASS_TESTED（REQ-096）：full_scope_evidence registration + runner sha + unregistered reject |
| T108 | T106 | PASS_TESTED（REQ-097）：RoundGuard binding guard / no second Mission terminal |
| T109 | T106 | PASS_TESTED（REQ-098）：revise_plan revoke tickets/grants, release leases, invalidate results |
| T110 | T106 | PASS_TESTED（REQ-099）：SBB digest/fit-gap/why-reject/consumer proof |
| T111 | T106 | PASS_TESTED（REQ-100）：strict derived trigger_basis + artifact digest/kind integrity |
| T112 | T106 | PASS_TESTED（REQ-101）：TRC probe/consumer strict fields + registry errors fail closed |
| T113 | T106 | PASS_TESTED（REQ-102）：D5/D6 paired manifests, computed same_oracle, dynamic regression count |
| T114 | T113 | PASS_TESTED（REQ-103）：docs/version/AGENTS drift sync + forbidden token scan |
| T115 | T107,T110,T111,T112,T113 | PASS_TESTED（REQ-104）：AMBP r12 106/119/177 + auth r14/CR029 + bundle compile |
| T116 | T108,T109,T114,T115 | PASS_TESTED（REQ-106）：version 0.11.0/r12 profile/lock/plugin-dist/zip |
| T117 | T115 | PASS_TESTED（REQ-105,REQ-106）：full pytest + r12 evidence + loop audit + secret/install/manifest |
| T118 | T116,T117 | LOCAL_MECHANISM_TESTED（REQ-105）：full-scope runner/ledger/trusted registration/Mission Gate E2E 機制本地測試；交付 FSAR ACCEPT/finalization 由 FSAR 後 gate 寫入並以 AMBP/r12/FULL-SCOPE-ACCEPTANCE.json 為準 |
| T119 | T118 | PENDING_REMOTE_DELIVERY（REQ-106）：commit/push/tag v0.11.0/Release/readback/CI 於交付階段執行，以 evidence/r12/remote-readback.json 為準 |
| T120 |  | source-authority-intent register；Owner chronology、衝突/撤回、role/missing 全帳 [REQ:109,125] |
| T121 |  | current capability/contract inventory；SHA tree/API/tests/ruleset/106 outcomes/7 advisory [REQ:107,125] |
| T122 |  | actual host/model/provider matrix with raw receipts or honest LIMITED boundary [REQ:122,123] |
| T123 | T120,T121,T122 | native-overlap KEEP/MERGE/EXTEND/RETIRE register 與反證 [REQ:108,114] |
| T124 | T123 | stage admission/invalidation graph；RRR→ABAR→Grant→FSAR 與 stale propagation [REQ:113,116] |
| T125 | T121,T122 | CKRS reuse/invoke/discard matrix；六能力、CLI/plugins/fallback [REQ:110] |
| T126 | T120,T125 | 45 REQ/32 drift/source semantic closure；raw/structural/semantic/JIT 四層 [REQ:110,128] |
| T127 | T126,T125 | AES-KB/PKW/Code KG 知識體系、ACL/locator、增量策略 [REQ:128] |
| T128 | T120,T124,T126 | four PACK/六 payload/Delta/domain profiles/OIRP mapping [REQ:112,116] |
| T129 | T121,T128 | shared SBB decision 與 actual dual consumer；同 decision_id/digest [REQ:111] |
| T130 | T124,T129 | Execute/Assure/Deliver plan；九閘門、TRC 消費、A1/A2 修補 [REQ:118,119] |
| T131 | T130,T125 | bounded root-cause contract；RCA R0–R3、UNKNOWN reconcile、3 rounds/2 strategies [REQ:118,123] |
| T132 | T123,T125,T127 | JIT Context/Skill/Harness applicability/composition/no-overlap [REQ:119,114] |
| T133 | T132 | qualified prefab lifecycle；version/expiry/positive-negative replay/actual consumer [REQ:119,121] |
| T134 | T124,T130,T131 | positive/negative/full-scope contracts；exact oracle/FSOC/fresh FSAR [REQ:115,126] |
| T135 | T126,T127,T129 | all SRC inventory + semantic applicability/adopt-reject；10 卷 242 SRC [REQ:110,128] |
| T136 | T122,T132,T133,T134 | CEE descriptive + cost/recovery/complexity baseline + held-out [REQ:123] |
| T137 | T128,T129,T130,T131,T133,T134,T135,T136 | one canonical research report→single AMBP handoff + fresh RRR [REQ:112,126] |
| T138 | T204 | Baseline+Migration: 106 outcomes/historical bytes preserved；v1 CR active；版本矩陣與 lineage 一致 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T139 | T138 | Thin Commander: 無第二 scheduler；deterministic routing 對非法輸入 fail-closed [REQ:108,114,119,120,121,124,126,127,129,130] |
| T140 | T139 | Native PLAN & Review: 單一 ACTIVE plan；PLAN 僅提案；fresh reviewer read-only 無 terminal [REQ:108,114,119,120,121,124,126,127,129,130] |
| T141 | T140 | Shared knowledge: raw/source hash/version/ACL/EvidenceSpan；檢索/知識路由與失效可驗 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T142 | T141 | CKRS/AIKD: 六能力+provenance/invalidation；242 語義/AIKD 缺口誠實；無假 QMD [REQ:108,114,119,120,121,124,126,127,129,130] |
| T143 | T142 | OIRP/AMBP vNext: 四 PACK/六 payload/Delta/雙向 trace/向後匯入/schema fail-closed [REQ:108,114,119,120,121,124,126,127,129,130] |
| T144 | T143 | SBB/Tool: Design Decision→TRC qualified/consumed；同 digest 雙消費者；防降級 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T145 | T144 | FDE Execute/Assure/Deliver: 真 task effect/tests/A1-A2/install/readback/rollback；UNKNOWN reconcile [REQ:108,114,119,120,121,124,126,127,129,130] |
| T146 | T145 | RCA/Recovery: 唯一 terminal、受影響失效、無重置、3 rounds/2 strategies、resume 保持 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T147 | T146 | Prefab/RSI: qualified reuse/expiry/positive-negative replay/consumer/rollback [REQ:108,114,119,120,121,124,126,127,129,130] |
| T148 | T147 | Native E2E/Full Regress: 代表任務+106 inherited closure+exact oracle+fresh FSAR；真實 host raw 或如實邊界 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T149 | T148 | Packaging/Release: clean install/CI/readback/release grant/secret scan/LKG rollback [REQ:108,114,119,120,121,124,126,127,129,130] |
| T150 | T125 | version-matrix; CKRS live binding/receipt；版本 label vs bytes 一致 [REQ:107,110,119,122,123,126,128,130] |
| T151 | T150 | matched 3-arm CEE raw/provider/held-out；無 raw 保持 null/LIMITED [REQ:107,110,119,122,123,126,128,130] |
| T152 | T150 | AIKD 45 REQ/32 drift obligations ledger；disposition/反證 [REQ:107,110,119,122,123,126,128,130] |
| T153 | T152 | corpus coverage；原始 AIKD ZIP/NRTV 或明列 OPEN/HOLD；242 語義獨立 [REQ:107,110,119,122,123,126,128,130] |
| T154 | T150 | retrieval trials/ACL/raw locator；QMD 模型/能力真實 probe 或 blocked [REQ:107,110,119,122,123,126,128,130] |
| T155 | T152,T154 | context contract；來源/版本/ACL/需求/預算/consumer [REQ:107,110,119,122,123,126,128,130] |
| T156 | T150,T151,T154 | JIT state/DAG；trigger_basis、exact-set、receipt、無假冒完成 [REQ:107,110,119,122,123,126,128,130] |
| T157 | T155,T156 | prefab eval；版本/expiry/positive-negative replay/actual consumer [REQ:107,110,119,122,123,126,128,130] |
| T158 | T156 | claim ledger/evidence verification；多起源、INSUFFICIENT 保留 [REQ:107,110,119,122,123,126,128,130] |
| T159 | T156,T158 | RCA handoff/root route；R0–R3、反證、UNKNOWN [REQ:107,110,119,122,123,126,128,130] |
| T160 | T152,T154,T155,T158 | same-digest OIRP/SBB/FDE consumer receipts；RRR fresh [REQ:107,110,119,122,123,126,128,130] |
| T161 | T151,T153,T157,T159,T160 | research-handoff + fresh RRR；未全證不升 PASS [REQ:107,110,119,122,123,126,128,130] |
| T162 | T121 | Compiler capability/version/artifact source map；無未知 P0 [REQ:109,111,112,113,116,125,130] |
| T163 | T162 | 唯一 writer/plan/terminal；無第四 runtime；權限矩陣 [REQ:109,111,112,113,116,125,130] |
| T164 | T162,T163 | 全部 mandatory atom disposition；衝突 HOLD；角色/來源裁決 [REQ:109,111,112,113,116,125,130] |
| T165 | T164,T152,T158 | 原意不被 SUPPORT 升格；CKRS/RRR 同 digest consumer [REQ:109,111,112,113,116,125,130] |
| T166 | T162,T165 | 一份 SBB decision 兩消費；六級選型；無 grant 不安裝 [REQ:109,111,112,113,116,125,130] |
| T167 | T164,T165,T166 | AMBP 六 payload/Delta/immutability/受影響節點/零孤兒 [REQ:109,111,112,113,116,125,130] |
| T168 | T167 | 雙向 traceability/traceability gate；需求↔任務↔AC↔來源 [REQ:109,111,112,113,116,125,130] |
| T169 | T163,T167,T168,T155 | JIT context/skills/harness/plan；必要約束零遺失 [REQ:109,111,112,113,116,125,130] |
| T170 | T169,T157 | verified prefab lifecycle；無單次成功自升格；失效 fallback [REQ:109,111,112,113,116,125,130] |
| T171 | T169,T170,T151 | CEE descriptive；缺值 null；不作 superiority gate [REQ:109,111,112,113,116,125,130] |
| T172 | T167,T169,T158 | RRR/ABAR/FSAR 分層、fresh、stale invalidation；無自審 [REQ:109,111,112,113,116,125,130] |
| T173 | T162,T163,T164,T165,T166,T167,T168,T169,T170,T171,T172,T161 | canonical AMBP candidate + admission receipt；不直接施工 [REQ:109,111,112,113,116,125,130] |
| T174 | T121 | FDE source/version/artifact map；label vs bytes/CKRS pin 正規化 [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T175 | T174,T187 | native overlap/duplicate-authority negative；真 child/worktree 或 honest boundary [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T176 | T174,T157,T172 | RCA routing contract/case studies/counterevidence；R0–R3 [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T177 | T174,T188 | effect state machine/crash matrix/raw-negative；Grant/Lease/Fence [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T178 | T175,T177,T169 | task context contract/native host receipts；Task Harness [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T179 | T174,T166 | TRC qualification matrix/tools register；actual consumer/rollback [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T180 | T176,T177,T178,T179 | Execute case ledger/behavior readback；no caller self-auth [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T181 | T177,T180,T167 | Assure tracking/A1-A2 parser patch/raw attacks/tests；Oracle Lock [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T182 | T181,T192,T172 | review handoff/attacks；shared reviewer fresh/read-only/no repair [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T183 | T180,T181,T182 | delivery trace/install-readback/rollback/LKG；真入口 [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T184 | T176,T180,T183,T160 | prefab validity/CEE descriptive ledger；missing=null [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T185 | T174,T175,T176,T177,T178,T179,T180,T181,T182,T183,T184,T197,T161,T173 | canonical FDE research/engineering handoff + risk register [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T186 | T120 | authority register；exact locator/consumer/conflict disposition [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T187 | T186 | native overlap KEEP/MERGE/RETIRE register；counterevidence/consumer [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T188 | T186 | state transition/sole-terminal proof；guard/raw per edge [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T189 | T187,T188 | single plan revision/L0-L2 planning boundary；affected closure [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T190 | T186 | host matrix supported/unsupported/unknown + raw hashes or LIMITED [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T191 | T188,T190 | RRR profile；ADMITTED_FOR_AMBP/HOLD；fresh review receipt [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T192 | T188,T191 | ABAR profile 12 axes；preconstruction admission；reject FSAR substitution [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T193 | T190,T192 | FSAR/Task shared reviewer profile；global vs task/phase distinct [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T194 | T187,T189,T190 | JIT seven-duty applicability matrix/consumer receipt/retirement [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T195 | T188,T189,T193 | earliest-affected-stage graph；persist stale invalidation；preserve unaffected [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T196 | T190,T194,T195 | CEE descriptive ledger；missing telemetry=null；no superiority claim [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T197 | T186,T187,T188,T189,T190,T191,T192,T193,T194,T195,T196 | canonical report + AMBP candidate requirements + fresh global RRR [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T198 | T12,T18,T26,T27,T40,T42,T88,T92,T104,T119 | baseline/source index/hash + r12 106-outcome lineage closure；authority, scope, non-goals frozen；no missing blocking [REQ:124,126,129,130] |
| T199 | T198,T137 | source reverse + six R0 integrated；all source refs/CR crosswalk present [REQ:124,126,129,130] |
| T200 | T199,T161,T173,T185,T197 | architecture/contracts/roles/tools/workpackages complete；no shrink/downgrade [REQ:124,126,129,130] |
| T201 | T200 | AMBP compiled；130 REQ/208 DAG/228 AC/bundle digest/OpenSpec two-way trace PASS [REQ:124,126,129,130] |
| T202 | T201 | all destructive/source-reverse/regression/drift/coverage/tool/feasibility/owner/E2E/unattended/conflict/blocker/link/governance audits complete with findings [REQ:124,126,129,130] |
| T203 | T202 | RCA + patch + recompile + negative/regression；blocking findings 0 or explicit HOLD [REQ:124,126,129,130] |
| T204 | T203 | fresh independent ABAR/FSAR ACCEPT on exact subject/digest；no self-review [REQ:124,126,129,130] |
| T205 | T204,T148,T149 | after E01-E12: Native Plan→Grant/Lease→effect→verify→Mission ACCEPTED E2E+idempotence；unattended resume/reconcile proven or honest boundary [REQ:124,126,129,130] |
| T206 | T205,T149 | full v1 engineering E01-E12 + manifest/secret scan/clean install/readback/rollback；GitHub push + remote readback verified [REQ:124,126,129,130] |
| T207 | T206 | final cleanup/hand-off；all CR_OPEN/limits/next steps recorded；no false release claim [REQ:124,126,129,130] |
| T208 | T207 | complete delivery package；state honest；single owner handoff [REQ:124,126,129,130] |

## 4. 完整驗收索引（228 AC）
| AC | requirement | expected | verification |
|---|---|---|---|
| AC-AES-01 | REQ-AES-001 | version 0.7.0/2026.12.21-r8/aes-joint；profile ckrs=0.6.0＋plugin tree 6ec12a4d、三輪、early stop、resume 不重置、lanes 3/2/4、require_single_lane_reason、claim_status 僅 native_plan_e2e/formal_release；doctor 唯讀且 profile+AMBP bundle ok | tests/test_cli_and_isolation.py::test_cli_version_profile_doctor; tests/test_orchestration.py::test_profile_loads_and_contract_values; tests/test_profile_contract.py::test_profile_values_and_modes; command: python -B -m aes doctor |
| AC-AES-02 | REQ-AES-011 | AMBP bundle 由 PA-ASES compile 產生；bundle.json 必需欄位、成員 SHA、bundle_digest/content_digest 全過 files_verified>=6；tamper/未申報/不安全路徑/缺成員拒絕 | tests/test_manifest_bundle.py::test_ambp_bundle_verifies; tests/test_manifest_bundle.py::test_ambp_bundle_tamper_detected; tests/test_manifest_bundle.py::test_ambp_bundle_unexpected_member_detected |
| AC-AES-03 | REQ-AES-002 | 本機工具清單 goal/spawn/send/wait/close 可用、無 plan → ok/AVAILABLE、plan_available=false、plan_mode=portable_execplan_fallback、host_authenticity_verified=false；有 plan 則 native_plan；缺必要群組 BLOCKED_HOST_CAPABILITY + missing | tests/test_orchestration.py::test_probe_host_portable_fallback; tests/test_orchestration.py::test_probe_host_native_plan_and_blocked; tests/test_orchestration.py::test_probe_host_bad_tools; tests/test_cli_and_isolation.py::test_cli_host_probe_portable_fallback |
| AC-AES-04 | REQ-AES-003 | 合法 DAG deterministic topological order 與 independent_slices；cycle/unknown dep/duplicate/缺 lane/缺 scope/goal_id mismatch/bad plan_version 全拒；平行跨 lane write_scope 重疊 WRITE_SCOPE_OVERLAP；同 lane/有依賴序共享允許 | tests/test_orchestration.py::test_plan_valid_toposort_and_independent_slices; tests/test_orchestration.py::test_plan_cycle_and_unknown_dep; tests/test_orchestration.py::test_plan_duplicate_and_strict_lane_scope_requirements; tests/test_orchestration.py::test_plan_goal_mismatch_and_bad_version; tests/test_orchestration.py::test_plan_overlap_rejected_for_parallel_lanes_and_allowed_sequential; tests/test_orchestration.py::test_plan_same_lane_overlap_allowed_but_not_same_leaf_overlap; tests/test_orchestration.py::test_goal_card_validation_and_digest_stability |
| AC-AES-05 | REQ-AES-005 | round1/2 FAILED→READY；ACCEPTED 需 acceptance_digest/evidence_ref 且立即 terminal；round3 FAILED→EXHAUSTED；第4次 begin exit2 TERMINAL_STATE；rounds_used 保持 3；CLI flow 一致 | tests/test_round_guard.py::test_three_rounds_failure_exhausts_and_early_stop; tests/test_round_guard.py::test_acceptance_requires_digest_and_evidence; tests/test_cli_and_isolation.py::test_cli_round_strategy_effect_flow |
| AC-AES-06 | REQ-AES-005 | UNKNOWN→BLOCKED_UNKNOWN 不得 reopen；stable 64-hex goal_key 必填、同 key 換 mission/binding → GOAL_KEY_CONFLICT；同 mission binding/deadline/max_rounds 不同 MISSION_BINDING_CHANGED；resume/init 不重置 rounds_used；逾期 SCOPE_EXPIRED；stale STALE_ROUND | tests/test_round_guard.py::test_goal_key_blocks_mission_alias_reset; tests/test_round_guard.py::test_goal_key_required_and_same_key_blocks_changed_binding_alias; tests/test_round_guard.py::test_resume_init_never_resets_rounds; tests/test_round_guard.py::test_unknown_terminal_and_no_reopen; tests/test_round_guard.py::test_stale_and_invalid_finish |
| AC-AES-07 | REQ-AES-006 | 同 mission/root cause 接受 2 個 distinct strategies；重複冪等不增 count；第 3 個 distinct → STRATEGY_CAP exit2；不同 root cause 獨立 | tests/test_round_guard.py::test_strategy_cap_two_per_root_cause; tests/test_cli_and_isolation.py::test_cli_round_strategy_effect_flow |
| AC-AES-08 | REQ-AES-006 | APPLIED 重複 begin/complete 重用不重送；UNKNOWN 未 reconcile begin → UNKNOWN_BLOCKS_RECONCILE；空白 evidence → EVIDENCE_REQUIRED；NOT_APPLIED 恰一次 retry，之後 RETRY_EXHAUSTED；STALE_ATTEMPT；非 UNKNOWN reconcile NOT_RECONCILABLE；effect 單列與 attempt_id 記錄 | tests/test_round_guard.py::test_effect_applied_idempotent; tests/test_round_guard.py::test_effect_unknown_blocks_until_reconciled; tests/test_round_guard.py::test_effect_not_applied_allows_one_retry_then_exhausts; tests/test_round_guard.py::test_status_reports_rounds_strategies_effects_activations |
| AC-AES-09 | REQ-AES-009 | CEE 描述性比較：preregister/holdout/trial_cap/duplicate/provenance 驗證；完整配對輸出描述性 metrics；claim_scope 固定 DESCRIPTIVE_ONLY；不產生任何相對優勢主張或需求 | tests/test_cee.py::test_preregister_validation_and_one_time; tests/test_cee.py::test_preregister_digest_stability_and_evaluate_does_not_mutate; tests/test_cee.py::test_holdout_seal_and_open_once; tests/test_cee.py::test_holdout_missing_and_open_before_seal_rejected; tests/test_cee.py::test_trial_cap_duplicate_and_unregistered_rejection; tests/test_cee.py::test_missing_g0_metrics_are_not_assumed_zero; tests/test_cee.py::test_pass_scenario_with_known_numbers; tests/test_cee.py::test_fail_g0_for_bad_or_missing_evidence; tests/test_cee.py::test_cost_unknown_when_cost_missing; tests/test_cee.py::test_below_preregistered_delta_marks_legacy_verdict; tests/test_cee.py::test_inconclusive_with_fewer_than_three_complete_pairs |
| AC-AES-10 | REQ-AES-004 | 歷史 legacy CKRS 0.6.1 reader 僅供既有證據遷移稽核（AES_CKRS_BINDING_RECEIPT）；不是現行 active baseline、不得被 activation 接受；v0.5 現行 binding 見 AC-AES-28 | tests/test_ckrs_bridge.py (legacy only); tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding (legacy rejected) |
| AC-AES-11 | REQ-AES-007 | CKRS full lanes 2–4（1 lane LANE_COUNT）；4 lanes 分波 [3,1]；lane scope 重疊 LANE_SCOPE_OVERLAP；canonical_writer=true 拒；重複 lane_id 拒；activation M1 必須 single_lane_reason | tests/test_orchestration.py::test_lanes_ckrs_range_waves_and_disjoint; tests/test_orchestration.py::test_lanes_overlap_duplicate_canonical_writer; tests/test_orchestration.py::test_activation_single_lane_reason_and_m1_shape |
| AC-AES-12 | REQ-AES-011 | manifest build/verify roundtrip ok；tamper 偵測 hash/bytes mismatch、unlisted、missing；absolute/backslash/../: 進 unsafe_paths ok=false | tests/test_manifest_bundle.py::test_manifest_build_and_verify_roundtrip; tests/test_manifest_bundle.py::test_manifest_detects_missing_unlisted_tamper; tests/test_manifest_bundle.py::test_manifest_detects_unsafe_paths |
| AC-AES-13 | REQ-AES-010 | src/aes 無 import pa_ases/ckrs（含 from）；原始碼無寫入 PA-ASES_Workspace/CKRS_Workspace 路徑；stdlib-only；CR-AES-001..018 存在、無虛構簽章 | tests/test_profile_contract.py::test_governance_readonly_and_stdlib_only; tests/test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports |
| AC-AES-14 | REQ-AES-011 | 全套 v0.5 pytest 全部通過、exit0、0 failed/0 error、named skip；raw stdout/stderr/exit 存 evidence/tests/pytest-v05.txt 與 pytest-v05-receipt.json | evidence/tests/pytest-v05.txt; evidence/tests/pytest-v05-receipt.json |
| AC-AES-15 | REQ-AES-004, REQ-AES-008 | E2E summary v0.5.0 ok=true：host probe fixture AVAILABLE/portable fallback (no host-capability inference)；activation M2 成功＋未激活 begin 拒；round3 EXHAUSTED；CKRS v0.5 binding 被 activation --ckrs-full 接受；CEE synthetic DESCRIPTIVE_ONLY；CKRS v0.5 doctor VERIFIED_READBACK；AMBP r5 bundle verify | command: python scripts/e2e_demo.py; evidence/v05/e2e/e2e-summary.json; evidence/v05/e2e/ckrs-v050-binding-receipt.json; evidence/v05/e2e/ckrs-binding-check.json; tests/test_evidence_acceptance.py::test_e2e_summary_and_bindings |
| AC-AES-16 | REQ-AES-005, REQ-AES-011 | 工程 LOOP log v0.5 iterations 1..N（N<=5）具名且含 execute/review/test/research/rca/repair/regression/acceptance；產品 L3 仍 ≤3、兩者分層；未完成列 partial/HOLD、不開第6次；v0.1/v0.2/v0.3 歷史 log 保留 | evidence/loop/LOOP-LOG-v0.5.0.md; tests/test_evidence_acceptance.py::test_loop_log_bounded_and_complete_stages |
| AC-AES-17 | REQ-AES-012 | push 前 secret scan 0 findings；repo 無 token/credential/私鑰內容；憑證僅本機 helper 程序記憶體、不 echo 至 argv/log/文件 | command: python -B scripts/secret_scan.py --out evidence/security/secret-scan-v05.json; evidence/security/secret-scan-v05.json |
| AC-AES-18 | REQ-AES-011 | shw097-team/AES remote main branch/commit/tree 與本地一致；CI 狀態按實情記錄，不冒充 required check；無網路或未 push 記 UNVERIFIED 不標 PASS | upgrade-2026.12.20-v05/delivery/remote-readback.json; upgrade-2026.12.20-v05/delivery/clean-clone.json; upgrade-2026.12.20-v05/REPORT.md |
| AC-AES-19 | REQ-AES-013 | activation gate：M2 缺 Goal/Plan/LaneMatrix/Host receipt → ACTIVATION_REQUIRED；DRAFT plan、bad host、bare/legacy CKRS binding 拒；M2–M4 --ckrs-full 需 v0.5 binding；M1 需 single_lane_reason；單一 active activation 衝突拒 | tests/test_orchestration.py::test_activation_modes_require_goal_plan_lanes_host_and_portable_flag; tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding; tests/test_orchestration.py::test_activation_single_lane_reason_and_m1_shape; tests/test_cli_and_isolation.py::test_cli_activation_gate_flow |
| AC-AES-20 | REQ-AES-014 | effect mission scope：所有 effect API/CLI 缺 mission_id 拒；跨 mission complete/unknown/reconcile/status → EFFECT_MISSION_MISMATCH；合法流程 APPLIED/UNKNOWN reconcile/一次重試不變 | tests/test_round_guard.py::test_effect_cross_mission_rejected_and_attempt_required; tests/test_round_guard.py::test_all_effect_operations_require_mission_scope; tests/test_cli_and_isolation.py::test_cli_round_strategy_effect_flow |
| AC-AES-21 | REQ-AES-015 | CEE 硬化：prereg digest tamper 拒；holdout 未 seal 前 record 拒、未 open 前 evaluate 拒；open/evaluate 重驗 hash；holdout tamper/缺失拒；lock 衝突 STUDY_BUSY；confidence!=1-alpha 拒；pair 空白正規化重複拒；負 cost/tokens/wall 拒；synthetic claim_scope=DESCRIPTIVE_ONLY | tests/test_cee.py::test_tampered_prereg_digest_rejected; tests/test_cee.py::test_holdout_tamper_and_missing_rejected_on_open_record_evaluate; tests/test_cee.py::test_record_requires_sealed_holdout_and_evaluate_requires_opened; tests/test_cee.py::test_open_holdout_requires_trial_and_record_rejected_after_open; tests/test_cee.py::test_pair_id_whitespace_normalized_and_duplicate_rejected; tests/test_cee.py::test_negative_cost_tokens_wall_seconds_rejected; tests/test_cee.py::test_state_lock_blocks_second_writer; tests/test_cee.py::test_synthetic_demo_scope_descriptive_only; tests/test_cee.py::test_synthetic_demo_flag_must_be_bool |
| AC-AES-22 | REQ-AES-016 | profile/scope/probe/lanes：profile 欄位竄改/缺欄 PROFILE_INVALID；scope 絕對/drive/UNC/.././別名重疊拒；probe substring 偽陽性拒、真 catalog 正測；multi-lane 缺/重複 worktree 或非法 base_commit 拒、同 base_commit 多 worktree 允許 | tests/test_orchestration.py::test_profile_loads_and_contract_values; tests/test_orchestration.py::test_probe_host_token_boundary_no_substring_false_positive; tests/test_orchestration.py::test_plan_scope_alias_traversal_and_absolute_rejected; tests/test_orchestration.py::test_lanes_multilane_requires_distinct_worktree_isolation; tests/test_profile_contract.py::test_load_profile_rejects_tampered_contract_fields |
| AC-AES-23 | REQ-AES-016 | manifest：exclude 相對路徑 roundtrip；out 在 run-dir 內自我排除；duplicate/total_bytes/file_count/sha 結構 tamper 偵測；symlink/reparse 不跟隨（不支援時 skip 具名） | tests/test_manifest_bundle.py::test_manifest_exclude_relative_and_out_roundtrip; tests/test_manifest_bundle.py::test_manifest_custom_out_inside_run_dir_roundtrip; tests/test_manifest_bundle.py::test_manifest_structural_tamper_detected; tests/test_manifest_bundle.py::test_manifest_rejects_listed_excluded_overlap_self_listed_and_miscount; tests/test_manifest_bundle.py::test_manifest_rejects_bad_exclude; tests/test_manifest_bundle.py::test_manifest_symlink_not_followed |
| AC-AES-24 | REQ-AES-016 | bundle 必要成員、unique、role、安全路徑、digest、unexpected 拒；legacy ckrs_bridge 非物件 JSON/drive/traversal 拒（僅 legacy）；argparse 缺參數/未知命令/錯型別 → JSON BAD_ARGUMENTS exit2 | tests/test_manifest_bundle.py::test_ambp_bundle_verifies; tests/test_manifest_bundle.py::test_ambp_bundle_rejects_missing_duplicate_unsafe_and_empty_role; tests/test_ckrs_bridge.py::test_bind_rejects_non_object_json_and_drive_or_traversal_names; tests/test_cli_and_isolation.py::test_cli_usage_errors_are_json_exit2 |
| AC-AES-25 | REQ-AES-013,REQ-AES-014,REQ-AES-015,REQ-AES-016 | v0.5.0 E2E：host probe fixture AVAILABLE/portable fallback (no host-capability inference)；activation M2；round3 EXHAUSTED；v0.5 binding／CKRS full；CEE synthetic DESCRIPTIVE_ONLY；AMBP r5 bundle；doctor live VERIFIED_READBACK | command: python scripts/e2e_demo.py; evidence/v05/e2e/e2e-summary.json; tests/test_evidence_acceptance.py::test_e2e_summary_and_bindings |
| AC-AES-26 | REQ-AES-011 | 最終 v0.5 交付：pytest raw、fresh review 0 P0/P1、secret scan 0、commit/push readback、clean clone 同 digest、DELIVERY-MANIFEST 驗證 PASS、工程 LOOP ≤5、可選待辦邊界保留 | DELIVERY-MANIFEST.json; evidence/review/fresh-review-v05-code.md; evidence/review/fresh-review-v05-docs.md; evidence/security/secret-scan-v05.json; evidence/v05/delivery/; evidence/loop/LOOP-LOG-v0.5.0.md |
| AC-AES-27 | REQ-AES-018 | P-1：AES-PA-ASES tree 54b886d 與 AES-CKRS tree b48c570/plugin tree 6fbabda 相符；新 clone 無 origin；plugin identity/上游檔案未改；SHA inventory 完整 | evidence/freeze/BASELINE-FREEZE.json; evidence/freeze/AES-PA-ASES.files.sha256; evidence/freeze/AES-CKRS.files.sha256; evidence/freeze/UPSTREAM-MAP.json |
| AC-AES-28 | REQ-AES-017,REQ-AES-019,REQ-AES-021 | CKRS v0.6.0：profile 0.6.0＋tree 6ec12a4d；bind-ckrs 對 fresh run 成功、tamper/legacy artifact/unlisted/manifest-O6 拒；doctor --ckrs-root 只在 name/version/tree/runtime_dependency 全符才 VERIFIED_READBACK | tests/test_ckrs_v050_bridge.py; tests/test_cli_and_isolation.py::test_cli_doctor_live_ckrs_binding; tests/test_p8_core_runtime.py; command: python scripts/e2e_demo.py |
| AC-AES-29 | REQ-AES-020 | GoalKey：同 goal_key 換 mission_id 被 GOAL_KEY_CONFLICT 拒；既有 mission 三輪狀態不可重置或擴張。 | tests/test_round_guard.py::test_goal_key_blocks_mission_alias_reset; tests/test_round_guard.py::test_goal_key_required_and_same_key_blocks_changed_binding_alias |
| AC-AES-30 | REQ-AES-020 | 缺 acceptance_digest/evidence_ref → ACCEPTANCE_EVIDENCE_REQUIRED 且保持 IN_FLIGHT；齊備才 ACCEPTED 且 round 記錄綁定 | tests/test_round_guard.py::test_acceptance_requires_digest_and_evidence |
| AC-AES-31 | REQ-AES-021 | M2–M4 --ckrs-full 無 v0.5 binding → CKRS_BINDING_REQUIRED；M1 缺 single_lane_reason → SINGLE_LANE_JUSTIFIED_REQUIRED；M1 非物件 lane → LANES_INVALID；合規 v0.5 binding 成功 | tests/test_orchestration.py::test_activation_modes_require_goal_plan_lanes_host_and_portable_flag; tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding; tests/test_orchestration.py::test_activation_single_lane_reason_and_m1_shape |
| AC-AES-32 | REQ-AES-022 | 非 synthetic trial 缺 telemetry_verified/raw_ref/judge_provenance → EVIDENCE_UNVERIFIED、G0 false；型別錯 record_trial 拒；synthetic 僅 DESCRIPTIVE_ONLY、evidence_provenance_verified=false | tests/test_cee.py::test_non_synthetic_missing_provenance_is_unverified; tests/test_cee.py::test_trial_provenance_types_validated; tests/test_cee.py::test_synthetic_demo_scope_descriptive_only |
| AC-AES-33 | REQ-AES-023 | sources 2026.12.21-r8（21 turns/48 REQ/51 DAG/77 AC）由 PA-ASES compile 產生 bundle/discovery，bundle/content digest 與 members 驗證 PASS；四 PACK 與 acceptance/OpenSpec 同步 | AMBP/sources.json; AMBP/bundle/bundle.json; command: python -B -m pa_ases bundle-info --bundle AMBP/bundle; tests/test_manifest_bundle.py::test_sources_traceability; tests/test_manifest_bundle.py::test_openspec_traceability |
| AC-AES-34 | REQ-AES-019,REQ-AES-023 | 全套 v0.5 pytest（含 legacy 相容修正＋新 v0.5 tests）全綠；真 CKRS v0.5 run binding、PA bundle verify、activation/round/effect/reconcile、doctor live、manifest 均實際執行 | evidence/tests/pytest-v05.txt; evidence/tests/pytest-v05-receipt.json; evidence/v05/e2e/e2e-summary.json; evidence/v05/e2e/ckrs-v050-binding-receipt.json; evidence/v05/e2e/ckrs-binding-check.json |
| AC-AES-35 | REQ-AES-024 | fresh reviewer 0 P0/P1；secret scan 0；build wheel/isolated install verify/LKG restore drill；push/remote readback/clean clone 同 digest；工程 LOOP ≤5；作品授權與可選待辦邊界保留 | evidence/review/fresh-review-v05-code.md; evidence/review/fresh-review-v05-docs.md; evidence/security/secret-scan-v05.json; evidence/v05/delivery/build-install-rollback.json; upgrade-2026.12.20-v05/delivery/remote-readback.json; evidence/loop/LOOP-LOG-v0.5.0.md; DELIVERY-MANIFEST.json |
| AC-AES-36 | REQ-AES-025 | Owner 2026-12-20 撤回前版相對優勢需求：現行 AMBP requirements/acceptance、profile claim_status、CEE result、README/AGENTS/current docs 不再要求或產生該目標；profile 不得含退役 claim key；CEE claim_scope 固定 DESCRIPTIVE_ONLY；歷史 evidence 不改寫 | tests/test_profile_contract.py::test_profile_values_and_modes; tests/test_profile_contract.py::test_load_profile_rejects_tampered_contract_fields; tests/test_cee.py::test_pass_scenario_with_known_numbers; tests/test_evidence_acceptance.py::test_e2e_summary_and_bindings; AMBP/GOAL.md; AMBP/MASTER-BLUEPRINT.md; README.md; AGENTS.md |
| AC-AES-37 | REQ-AES-026 | AMBP r8 自足內嵌 P0 治理/狀態分離/副本版本升級/原始上游唯讀/可選待辦；R2-P0..R2-P8 全數實作並本地測試（TEST_ENV_ONLY） | tests/test_ambp_r8_upgrade.py::test_r8_blueprint_and_toolchain_coverage; AMBP/sources.json; AMBP/bundle/packs/02-domain-requirements.md |
| AC-AES-38 | REQ-AES-027 | AMBP bundle PACK02/03/04 與 OpenSpec 含 vNext 契約清單、SQLite migration tables、legacy feature flag 與 fail-closed 負測設計；無第四 runtime | tests/test_r5_ambp_upgrade.py::test_ambp_doc_contracts; AMBP/sources.json; AMBP/bundle/packs/02-domain-requirements.md |
| AC-AES-39 | REQ-AES-028 | AMBP 明定 Native Plan 是 Codex 原生能力、fixture 不得判無能力、strict 只 HOST_RAW_VERIFIED_LOCAL、COOPERATIVE 不進 strict、無 raw 才 LIMITED/BLOCKED | tests/test_r5_ambp_upgrade.py::test_ambp_doc_contracts; AMBP/sources.json; AMBP/bundle/packs/02-domain-requirements.md |
| AC-AES-40 | REQ-AES-029 | AMBP 明定 GoalBinding/TaskSpec/PlanRevision append-only/CAS/supersede/invalidation、每 mission 一 ACTIVE、唯一活計畫權威分層 | tests/test_r5_ambp_upgrade.py::test_ambp_doc_contracts; AMBP/sources.json; AMBP/bundle/packs/02-domain-requirements.md |
| AC-AES-41 | REQ-AES-030 | AMBP 明定 AES 唯一 execution/lease 權威、ExecutionGrant/GrantVerificationReceipt/verify-grant 每次 freshness、PA subordinate checkpoint、crash UNKNOWN、strict single-lane justification | tests/test_r5_ambp_upgrade.py::test_ambp_doc_contracts; AMBP/sources.json; AMBP/bundle/packs/02-domain-requirements.md |
| AC-AES-42 | REQ-AES-031 | AMBP 明定 DispatchTicket/HostEventEnvelope/Verification/DelegationReceipt/LaneLease、真 native 並行門檻與拒絕 threads/sequential/共享 scope/偽造 raw | tests/test_r5_ambp_upgrade.py::test_ambp_doc_contracts; AMBP/sources.json; AMBP/bundle/packs/02-domain-requirements.md |
| AC-AES-43 | REQ-AES-032 | AMBP 明定 bounded L3、EffectAttempt 公式、AcceptanceReceipt 欄位、UNKNOWN/NOT_APPLIED 規則、telemetry UNKNOWN/null、no-progress 與故障注入 | tests/test_r5_ambp_upgrade.py::test_ambp_doc_contracts; AMBP/sources.json; AMBP/bundle/packs/02-domain-requirements.md |
| AC-AES-44 | REQ-AES-033 | AMBP 明定 CKRS v0.5 ResearchRequest/Handoff digest 清單、task input_digest 綁定、0.6.x 拒、read-only candidate handoff、結構≠語義品質 | tests/test_r5_ambp_upgrade.py::test_ambp_doc_contracts; AMBP/sources.json; AMBP/bundle/packs/02-domain-requirements.md |
| AC-AES-45 | REQ-AES-034 | AMBP 明定 PA assure/deliver/install/rollback 收據鏈、統一 manifest、fresh ReviewerReceipt 新 context/唯讀/不修補、完整 E2E 最低門檻 | tests/test_r5_ambp_upgrade.py::test_ambp_doc_contracts; AMBP/sources.json; AMBP/bundle/packs/02-domain-requirements.md |
| AC-AES-46 | REQ-AES-035 | AMBP 明定 Owner promotion 邊界、enforcement matrix、claim ceiling、CEE DESCRIPTIVE_ONLY、作品授權與外部簽章為可選待辦、退役 claim 不得恢復 | tests/test_ambp_r8_upgrade.py::test_r8_blueprint_and_toolchain_coverage; tests/test_ambp_r8_upgrade.py::test_r8_anti_downgrade_and_status_discipline |
| AC-AES-47 | REQ-AES-036 | AMBP 明定 R2-P8 全部 runtime 已實作並通過 targeted／full test；不新增第四 plugin/runtime/scheduler；CI candidate 非 required；DoR 與防降級清單完整 | tests/test_ambp_r8_upgrade.py::test_r8_blueprint_and_toolchain_coverage; tests/test_ambp_r8_upgrade.py::test_r8_anti_downgrade_and_status_discipline |
| AC-AES-48 | REQ-AES-026 | RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P0 baseline inventory/tag 未移動、原始上游 zero diff、candidate branch/version 命名與 evidence 可讀回；需 exact test node＋pytest raw；非 host E2E | tests/test_r5_ambp_upgrade.py::test_version_profile_lock_and_status_separation; tests/test_vnext_runtime.py::test_vnext_contract_schema_definitions_present; tests/test_vnext_ckrs_candidate.py::test_ckrs_candidate_aes_handoff_read_only_and_legacy_rejection; evidence/tests/pytest-v06.txt |
| AC-AES-49 | REQ-AES-027 | RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P1 vNext schemas/migration additive tables 建立與 legacy regression 通過、negative fixtures fail-closed；pytest raw 見 evidence/tests/pytest-v06.txt | tests/test_vnext_runtime.py::test_plan_binding_cas_invalidation_and_tamper; tests/test_vnext_runtime.py::test_vnext_contract_schema_definitions_present; evidence/tests/pytest-v06.txt |
| AC-AES-50 | REQ-AES-028 | RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P2 host_adapter 對 pinned AES_HOST_RAW_ROOT 下本機合成 raw export fixture 驗 parser/NativeBindingReceipt 正負例；caller 自填或 root 外只 cooperative；非真實 Codex host raw／host attestation | tests/test_vnext_runtime.py::test_host_adapter_raw_binding_and_negative; evidence/tests/pytest-v06.txt |
| AC-AES-51 | REQ-AES-029 | RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P2 PlanRevision revision1→2 CAS 成功、舊版拒、受影響 task/下游 invalidated、多 ACTIVE 拒；本機 pytest | tests/test_vnext_runtime.py::test_plan_binding_cas_invalidation_and_tamper; evidence/tests/pytest-v06.txt |
| AC-AES-52 | REQ-AES-030 | RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P3 以本機 CLI/PA candidate 測試 activate→grant→verify-grant ALLOW 與 deny/過期撤銷/錯 scope 零效果；崩潰 UNKNOWN 不重送；非 host 正式 E2E | tests/test_vnext_runtime.py::test_orchestrator_grant_events_delegation_result_merge_accept; tests/test_vnext_pa_integration.py::test_pa_strict_gate_deny_has_zero_effect_and_no_state; tests/test_vnext_cli.py::test_vnext_cli_full_control_plane_flow; evidence/tests/pytest-v06.txt |
| AC-AES-53 | REQ-AES-031 | RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P4 以授權 temp git repo 真 worktree/scope 檢查與 HostEvent/DelegationReceipt 結構測試；child IDs/timestamps 為測試 fixture，非真實 native subagent 證據；sequential/threads 拒 | tests/test_vnext_parallel.py::test_real_worktree_parallelism_and_negative; tests/test_vnext_runtime.py::test_orchestrator_grant_events_delegation_result_merge_accept; evidence/tests/pytest-v06.txt |
| AC-AES-54 | REQ-AES-032 | RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P5 effect/recovery 故障注入：第4輪/alias/UNKNOWN/二次 retry/tamper/AcceptanceReceipt 缺件；telemetry 缺=UNKNOWN/null、no-progress 停、early stop；本機 pytest | tests/test_vnext_runtime.py::test_effects_telemetry_and_no_progress; evidence/tests/pytest-v06.txt |
| AC-AES-55 | REQ-AES-033 | RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P6 以本地 CKRS v0.5 run/fixture 測 handoff digest、task input_digest 引用、0.6.x 拒；結構 binding，不宣語義品質或新 host 研究 | tests/test_vnext_research_evidence.py::test_research_handoff_collect_and_verify; tests/test_vnext_research_evidence.py::test_research_handoff_rejects_legacy_artifacts; tests/test_vnext_research_evidence.py::test_research_request_uses_pinned_v050_cli; tests/test_vnext_ckrs_candidate.py::test_ckrs_candidate_aes_handoff_read_only_and_legacy_rejection; evidence/tests/pytest-v06.txt |
| AC-AES-56 | REQ-AES-034 | RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P7 以 fixture PA assure/install receipts 與 unified manifest 結構測試 digest/tamper/self-review 拒；非實際 PA 交付鏈或正式 deliver 證據 | tests/test_vnext_research_evidence.py::test_paases_evidence_validation_and_unified_manifest; tests/test_vnext_runtime.py::test_orchestrator_grant_events_delegation_result_merge_accept; evidence/tests/pytest-v06.txt |
| AC-AES-57 | REQ-AES-035 | RUNTIME：Owner 明示 promotion guard；native direct 不標 strict；receipt 邊界與退役 claim 檢查 fail-closed；不改既有 tag/plugin identity | tests/test_orchestration.py::test_profile_loads_and_contract_values; tests/test_cli_and_isolation.py::test_cli_version_profile_doctor; tests/test_cee.py |
| AC-AES-58 | REQ-AES-036 | RUNTIME：R2-P8 全量 runtime 已實作並通過；不新增第四 plugin/runtime/scheduler；CI 僅 candidate 非 required；作品授權、外部評測、J5／宿主簽章列可選待辦不阻斷 | tests/test_ambp_r8_upgrade.py::test_r8_identity_and_authorization; tests/test_p8_dogfood.py::test_ci_candidate_workflow_uses_hash_locked_runner; tests/test_profile_contract.py::test_profile_values_and_modes |
| AC-AES-59 | REQ-AES-037 | DOC CONTRACT_TESTED：AMBP r8 主用＋可執行施工定案；sources 21 turns/48 REQ/51 DAG/77 AC 一致；CR-AES-025 與 Owner authorization r10 存在；R2-P8 IMPLEMENTED_LOCAL_TESTED 且所有 P8 runtime AC PASS_TESTED | tests/test_ambp_r8_upgrade.py::test_r8_identity_and_authorization; AMBP/r8/SELF-CHECK-REPORT.md |
| AC-AES-60 | REQ-AES-038 | RUNTIME PASS_TESTED：同 DB plan import-native→round init→orchestrate activate→round begin→grant/result→effect→finish 全綠；goal binding adoption、binding_json NULL 具名處理、activation 單一權威 | tests/test_vnext_control_seams.py::test_same_db_import_then_round_init_and_reverse; tests/test_vnext_control_seams.py::test_same_db_single_activation_authority; tests/test_vnext_runtime.py::test_orchestrator_grant_events_delegation_result_merge_accept |
| AC-AES-61 | REQ-AES-039 | RUNTIME PASS_TESTED：OIRP compiler role strict projection＋runtime；role missing 拒、AI 建議不得升 explicit、source→atom→body→REQ→case 反向閉合與 CLI | AES-PA-ASES/tests/test_oirp.py::test_discover_never_defaults_and_rejects_bad_roles; AES-PA-ASES/tests/test_oirp.py::test_ai_suggestion_cannot_become_explicit; AES-PA-ASES/tests/test_oirp.py::test_reverse_closure_rejects_every_missing_node; AES-PA-ASES/tests/test_oirp.py::test_oirp_cli_discover_and_check |
| AC-AES-62 | REQ-AES-040 | RUNTIME PASS_TESTED：AIKD executable runtime；DOC-00/EEE/12-slot/body+NRTV、non-AIKD corpus、未達門檻 PARTIAL_PREVIEW、達門檻 replacement 契約 | AES-CKRS/plugin-dist/ckrs/tests/test_r2p8_aikd.py::test_aikd_partial_preview_below_threshold_and_unsigned; AES-CKRS/plugin-dist/ckrs/tests/test_r2p8_aikd.py::test_aikd_replacement_at_threshold_signed_and_artifacts_deterministic; AES-CKRS/plugin-dist/ckrs/tests/test_r2p8_aikd.py::test_aikd_non_aikd_corpus_supported_without_injected_vocabulary |
| AC-AES-63 | REQ-AES-041 | RUNTIME PASS_TESTED：CEE DESCRIPTIVE_ONLY 與退役 claim 拒；evidence-verify semantic/independence/triggered challenge 加嚴並有正負測 | tests/test_cee.py; AES-CKRS/tests/evidence/test_v041_evidence_axes.py::test_r2p8_fake_independence_same_origin_or_same_file_collapsed; AES-CKRS/tests/evidence/test_v041_evidence_axes.py::test_r2p8_triggered_challenge_not_run_or_failed_is_unverified; AES-CKRS/tests/evidence/test_v041_evidence_axes.py::test_r2p8_material_verified_positive_requires_all_axes |
| AC-AES-64 | REQ-AES-042 | RUNTIME PASS_TESTED：SBB Named→Selected→Qualified→Active 狀態機；per-tool pin/license/smoke/exit/grant；不自動安裝；SBB-DECISIONS 輸出 | AES-PA-ASES/tests/test_sbb.py::test_full_valid_lifecycle_and_state_records; AES-PA-ASES/tests/test_sbb.py::test_state_machine_rejects_skipping_states; AES-PA-ASES/tests/test_sbb.py::test_auto_install_and_download_are_forbidden_and_not_performed |
| AC-AES-65 | REQ-AES-043 | RUNTIME PASS_TESTED：PA fde-rca＋rca_investigator.toml；R0–R3／八責任與 minimal fix handoff；CKRS C08 可重放材料；oracle digest 不變 | AES-PA-ASES/tests/test_rca.py::test_record_fields_and_eight_responsibilities; AES-PA-ASES/tests/test_rca.py::test_ckrs_c08_material_is_read_only_and_never_changes_oracle; AES-PA-ASES/tests/test_rca.py::test_oracle_file_digest_is_immutable_before_and_after; AES-CKRS/tests/technical-investigation/test_c08.py |
| AC-AES-66 | REQ-AES-044 | RUNTIME PASS_TESTED：strict gate trusted root/DB/ACL/fencing；每 phase verify-grant；paases_evidence trusted expected IDs＋explicit raw root；缺件負測全拒 | tests/test_p8_core_runtime.py::test_strict_assure_requires_trusted_ids_raw_root_and_bytes; AES-PA-ASES/tests/test_gate_trust_root.py::test_gate_requires_explicit_approved_anchors; AES-PA-ASES/tests/test_r2p8_strict_gate_assure_deliver.py::test_gate_calls_verify_grant_for_every_phase_and_binds_fields |
| AC-AES-67 | REQ-AES-045 | RUNTIME PASS_TESTED：CKRS 兩紅修復；strict_guard 接入 exporter；exact ledger rows/path/manifest/extension、duplicate JSON 拒；request/brief/scope/plan/task binding；tree pin 對帳 | AES-CKRS/plugin-dist/ckrs/tests/test_r2p8_strict_handoff.py::test_exporter_uses_strict_guard_for_reparse_entry; AES-CKRS/plugin-dist/ckrs/tests/test_r2p8_strict_handoff.py::test_aes_handoff_valid_run_and_binding_backward_compatible; AES-CKRS/plugin-dist/ckrs/tests/test_r2p8_strict_handoff.py::test_aes_handoff_rejects_tamper_rows_duplicate_json_unlisted_extension; tests/test_p8_core_runtime.py::test_research_handoff_full_binding_positive_and_verify_db |
| AC-AES-68 | REQ-AES-046 | RUNTIME PASS_TESTED：host raw export→AES_HOST_RAW_ROOT、真實本機 process/git probe、M2–M4 gating；worktree/local host receipts；hash-pinned CI candidate；規則分離 | tests/test_p8_core_runtime.py::test_probe_host_requires_observed_processes_not_caller_strings; tests/test_vnext_host_native_m2.py; tests/test_p8_dogfood.py::test_ci_candidate_workflow_uses_hash_locked_runner |
| AC-AES-69 | REQ-AES-037,REQ-AES-047 | DOC CONTRACT_TESTED：plugin-dist/aes/runtime 與 repo 同步 r8；aes doctor 與 manifest verify 通過；secret scan 0 | tests/test_ambp_r8_upgrade.py::test_r8_bundle_lock_and_runtime_sync; evidence/r8/SELF-CHECK.json |
| AC-AES-70 | REQ-AES-047 | DOC CONTRACT_TESTED：工具鏈／技術／選型／工作流／開源項目具名覆蓋矩陣存在於 AMBP r8，含 R2-P8 runtime 與可選待辦分欄 | tests/test_ambp_r8_upgrade.py::test_r8_blueprint_and_toolchain_coverage; AMBP/r8/TOOLCHAIN-COVERAGE.tsv |
| AC-AES-71 | REQ-AES-037 | DOC CONTRACT_TESTED：三藍圖追溯矩陣（I00–I11／P0–P9／C00–C10、T-G／TT／T、CR-G／CR）存在於 AMBP r8 與 evidence/r8 | tests/test_ambp_r8_upgrade.py::test_r8_blueprint_and_toolchain_coverage; AMBP/r8/BLUEPRINT-TRACEABILITY.tsv |
| AC-AES-72 | REQ-AES-046 | RUNTIME PASS_TESTED：T-G28 七類整合 dogfood（greenfield/brownfield/skill/doc/bug/corpus/resume）≤3 rounds／2 strategies、fresh reviewer、raw artifacts | tests/test_p8_dogfood.py::test_runner_executes_seven_scenarios_with_fresh_review_receipts; tests/test_p8_dogfood.py::test_bug_red_then_green_and_resume_keeps_rounds; tests/test_p8_dogfood.py::test_validator_rejects_tampered_reviewer_and_round_overflow |
| AC-AES-73 | REQ-AES-041 | DOC CONTRACT_TESTED：撤回相對優勢比較與 DESCRIPTIVE_ONLY 文件紀律；現行文件不含退役 claim 或優勢門檻字樣 | tests/test_ambp_r8_upgrade.py::test_r8_anti_downgrade_and_status_discipline; AMBP/r8/SELF-CHECK-REPORT.md |
| AC-AES-74 | REQ-AES-044 | RUNTIME PASS_TESTED：paases_bridge 版本化 exact-member profile；cache/.DS_Store/未知/重複/symlink 拒；paases_evidence strict trusted expected/raw 必拒缺件 | tests/test_p8_core_runtime.py::test_bundle_profile_version_default_declared_and_variant; tests/test_p8_core_runtime.py::test_bundle_scan_rejects_unlisted_cache_dotfile_and_unknown; tests/test_p8_core_runtime.py::test_strict_assure_requires_trusted_ids_raw_root_and_bytes |
| AC-AES-75 | REQ-AES-045 | RUNTIME PASS_TESTED：tree pin 對帳（v0.5.0 6fbabda baseline、0972acb candidate、remote b5a4a6a 紀錄、v0.5.2 1ba016ff、v0.6.0 6ec12a4d current）；aes doctor --ckrs-root 對正式 pin 回 ok=true | AES-CKRS/plugin-dist/ckrs/tests/test_r2p8_strict_handoff.py::test_tree_pin_registry_prefix_full_and_caller_pin; tests/test_cli_and_isolation.py::test_cli_doctor_live_ckrs_binding; tests/test_ambp_r8_upgrade.py::test_r8_tree_pin_reconciliation |
| AC-AES-76 | REQ-AES-037 | DOC CONTRACT_TESTED：破壞性缺漏／來源反向／整合回歸／飄移／需求覆蓋／工具覆蓋／防降級／可行性／治理過重 自檢報告與 evidence/r8 存在 | tests/test_ambp_r8_upgrade.py::test_r8_evidence_artifacts_exist; AMBP/r8/SELF-CHECK-REPORT.md; evidence/r8/ |
| AC-AES-77 | REQ-AES-048 | RUNTIME PASS_TESTED：R2-P8 全量 runtime 實作、三 repo 全量回歸、dogfood、fresh review、manifest/secret scan、版本化 install/readback 與 GitHub push | tests/test_ambp_r8_upgrade.py::test_r8_evidence_artifacts_exist; tests/test_p8_dogfood.py; evidence/r8/ |
| AC-AES-78 | REQ-AES-049 | RUNTIME PASS_TESTED：profile purpose=PERSONAL_PRIVATE_COMMUNITY、nonblocking 三項、capability_routing/tool_realization 契約；load_profile 拒竄改 | tests/test_ambp_r9_upgrade.py::test_r9_identity_profile_and_purpose |
| AC-AES-79 | REQ-AES-049 | RUNTIME PASS_TESTED：governance_route optional→ADVISORY_NONBLOCKING 不阻斷；安全/秘密/未授權公開發布/不可逆/越權→BLOCK_AFFECTED_SCOPE；內部缺陷 REPAIR_INTERNAL；宿主缺失 DEGRADE_SCOPED_LIMITED | tests/test_ambp_r9_upgrade.py::test_r9_governance_routes_nonblocking_and_safety |
| AC-AES-80 | REQ-AES-050 | RUNTIME PASS_TESTED：closure.project_universe 全 60 REQ/69 DAG/97 AC exact-set；r8 baseline VERIFIED_SAME_OUTCOME；r9 cohort 必具 task+case；孤兒/cycle/降級 fail-closed | tests/test_ambp_r9_upgrade.py::test_r9_closure_projection_and_lineage |
| AC-AES-81 | REQ-AES-051 | RUNTIME PASS_TESTED：aes closure project/verify CLI；ledger PASS→STRUCTURAL_PASS_ONLY；stale subject/unmet dep/缺 raw ref/unexpected case→FAIL_CLOSED | tests/test_ambp_r9_upgrade.py::test_r9_closure_cli_and_fail_closed |
| AC-AES-82 | REQ-AES-052 | RUNTIME PASS_TESTED：TRC obligation 15 欄位與 7 policy enum；deadline 為 consumer DAG 硬依賴邊；consumer 不存在/非依賴邊被拒 | tests/test_ambp_r9_upgrade.py::test_r9_tool_realization_contract |
| AC-AES-83 | REQ-AES-053 | RUNTIME PASS_TESTED：tool realization verify 拒 UNRESOLVED/latest/mismatch pin、未 QUALIFIED/ACTIVE、缺 probe/auth/readback/install ref、consumer 未 consumed；合法 ACTIVE+consumed 通過 | tests/test_ambp_r9_upgrade.py::test_r9_tool_realization_negative_matrix |
| AC-AES-84 | REQ-AES-054 | RUNTIME PASS_TESTED：capability registry 14 具名能力；四狀態決策全覆蓋通過；未考慮能力為 defect | tests/test_ambp_r9_upgrade.py::test_r9_capability_routing_registry_and_decisions |
| AC-AES-85 | REQ-AES-054 | RUNTIME PASS_TESTED：triggered+authorized 未 INVOKED→ROUTING_VIOLATION；INVOKED 缺 consumer→ORPHAN_OUTPUT；SKIPPED_BY_POLICY 未 trigger→拒；重複決策拒 | tests/test_ambp_r9_upgrade.py::test_r9_capability_routing_violations |
| AC-AES-86 | REQ-AES-055 | RUNTIME PASS_TESTED：EDL Tier B 真缺陷 before red→修補→after green、same oracle digest→IMPROVED；version/ambp_revision 動態等於現行套件而非硬編 | tests/test_ambp_r9_upgrade.py::test_r9_edl_dogfood_improves_and_rejects |
| AC-AES-87 | REQ-AES-055 | RUNTIME PASS_TESTED：EDL --no-fix 重跑仍失敗→REJECTED exit1；tokens/cost 缺值 NOT_MEASURED；不冒充 IMPROVED | tests/test_ambp_r9_upgrade.py::test_r9_edl_dogfood_improves_and_rejects |
| AC-AES-88 | REQ-AES-056 | RUNTIME PASS_TESTED：workflows pin CKRS sibling commit、--require-hashes、doctor --ckrs-root、verify-manifest；conftest root harness＋probe fixture；不改 ruleset/required check identity | tests/test_ambp_r9_upgrade.py::test_r9_ci_workflows_and_test_root_harness |
| AC-AES-89 | REQ-AES-056 | RUNTIME PASS_TESTED：missing codex 負測仍 BLOCKED_HOST_CAPABILITY；contract probe fixture 不得產生 host_authenticity_verified=true；AES_CKRS_TEST_ROOT 可解析 clean-clone sibling | tests/test_ambp_r9_upgrade.py::test_r9_ci_workflows_and_test_root_harness |
| AC-AES-90 | REQ-AES-057 | RUNTIME PASS_TESTED：closure_preflight 合法 frozen contract+ledger→STRUCTURAL_PASS_ONLY exit0（含 native pin/element 齊備） | tests/test_ambp_r9_upgrade.py::test_r9_closure_preflight_positive_and_negatives |
| AC-AES-91 | REQ-AES-057 | RUNTIME PASS_TESTED：closure_preflight missing install/stale subject/unmet dependency/wrong case 四負測→FAIL_CLOSED exit1 | tests/test_ambp_r9_upgrade.py::test_r9_closure_preflight_positive_and_negatives |
| AC-AES-92 | REQ-AES-058 | RUNTIME PASS_TESTED：Owner summary 缺值＝NOT_MEASURED、derived 比率 null、不補 0；齊備值輸出色算比率 | tests/test_ambp_r9_upgrade.py::test_r9_owner_summary_missing_metrics |
| AC-AES-93 | REQ-AES-059 | DOC CONTRACT_TESTED：TOOLCHAIN-COVERAGE.tsv 具名列出 Native/OpenSpec/mise/REA/zizmor/Promptfoo/Inspect/Ragas/TruLens/DeepEval/Temporal/LangGraph 等 disposition；無第四 runtime；CEE DESCRIPTIVE_ONLY；未恢復退役 claim | tests/test_ambp_r9_upgrade.py::test_r9_toolchain_matrix_anti_downgrade |
| AC-AES-94 | REQ-AES-060 | RUNTIME PASS_TESTED：AMBP r9 sources/blueprint/OpenSpec/acceptance/bundle 一致（27 turns/60 REQ/69 DAG/97 AC）；PA compile 四 PACK＋bundle validate 通過 | tests/test_ambp_r9_upgrade.py::test_r9_sources_acceptance_and_bundle_compile |
| AC-AES-95 | REQ-AES-060 | RUNTIME PASS_TESTED：CR-AES-026＋Owner authorization r11＋GOAL/MASTER/README/r9 自檢存在；docs 與 acceptance 一致無 PLANNED | tests/test_ambp_r9_upgrade.py::test_r9_docs_cr_authorization_and_selfcheck |
| AC-AES-96 | REQ-AES-060 | RUNTIME PASS_TESTED：plugin-dist runtime/version 0.8.0 同步、lock/profile/bundle digest 一致、release/aes-0.8.0-plugin.zip 存在且成員同源 | tests/test_ambp_r9_upgrade.py::test_r9_plugin_dist_lock_release_sync |
| AC-AES-97 | REQ-AES-060 | RUNTIME PASS_TESTED：evidence/r9 自檢/回歸/EDL/dogfood/closure/release receipt 存在；歷史 r8 evidence 與舊 tag/ZIP bytes 保留不改寫 | tests/test_ambp_r9_upgrade.py::test_r9_evidence_artifacts_exist |
| AC-AES-98 | REQ-AES-061 | RUNTIME PASS_TESTED：OpenSpec 2.4.1、mise 2026.12.14、REA 7.2.0、Node 24.24.0、zizmor 1.33.1 真實 probe 相符、MIT 授權、rollback 記錄 | tests/test_ambp_r10_upgrade.py::test_r10_toolchain_registry_real |
| AC-AES-99 | REQ-AES-061 | RUNTIME PASS_TESTED：core/toolchains/r10-toolchain.json 8 工具全部 state=ACTIVE、executable_sha256/output_sha256 存在、evaluate_realization 全部 ok | tests/test_ambp_r10_upgrade.py::test_r10_toolchain_registry_real |
| AC-AES-100 | REQ-AES-062 | RUNTIME PASS_TESTED：execute_qualification_command 真實執行 python/mise 等命令；missing command → EXECUTABLE_NOT_FOUND；非零 exit fail-closed | tests/test_ambp_r10_upgrade.py::test_r10_qualification_runner |
| AC-AES-101 | REQ-AES-062 | RUNTIME PASS_TESTED：build_qualification_receipt 版本不符 → TOOL_VERSION_MISMATCH；命令失敗 → TOOL_QUALIFICATION_FAILED；版本相符 → ACTIVE receipt | tests/test_ambp_r10_upgrade.py::test_r10_qualification_runner |
| AC-AES-102 | REQ-AES-063 | RUNTIME PASS_TESTED：D1 closure evaluate_ledger 拒 wrong plan_revision（LEDGER_PLAN_REVISION_MISMATCH）與 missing/wrong contract_digest；正確 ledger 通過 | tests/test_ambp_r10_upgrade.py::test_r10_closure_strict_identity |
| AC-AES-103 | REQ-AES-064 | RUNTIME PASS_TESTED：D2 `aes tools project --dag AMBP/sources.json` 成功解析 canonical dag list 與逗號/分號 depends_on；obligations 正確輸出 | tests/test_ambp_r10_upgrade.py::test_r10_tools_project_sources_dag |
| AC-AES-104 | REQ-AES-065 | RUNTIME PASS_TESTED：aes loop audit 對 r10 實物回 ok=true/STRUCTURAL_PASS_ONLY；checks dop/rcc/trc/jit/edl 全 ok；status 摘要 owner_decision_required=[] | tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated |
| AC-AES-105 | REQ-AES-065 | RUNTIME PASS_TESTED：loop audit fail-closed：缺 toolchain/EDL/decisions 或篡改 version/state/plan_revision → FAIL_CLOSED exit 1 | tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed |
| AC-AES-106 | REQ-AES-066 | RUNTIME PASS_TESTED：capability-routing-decisions.json 覆蓋全部 14 能力；INVOKED 均具 raw_ref/producer/consumer/consumption_ref；NOT_TRIGGERED 具理由 | tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated |
| AC-AES-107 | REQ-AES-066 | RUNTIME PASS_TESTED：routing violation 偵測（triggered+authorized 未調用、INVOKED 缺 consumer、未考慮能力、重複） | tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed |
| AC-AES-108 | REQ-AES-067 | RUNTIME PASS_TESTED：edl-r10-report.json status=IMPROVED、same_oracle=true、repaired_defects=2/actual_defects=2、baseline 98adb7e、red/after raw 存在 | tests/test_ambp_r10_upgrade.py::test_r10_edl_real_defects |
| AC-AES-109 | REQ-AES-067 | RUNTIME PASS_TESTED：EDL 報告 version/ambp_revision 動態等於現行套件；tokens/cost 缺值 NOT_MEASURED；腳本無硬編版本 | tests/test_ambp_r10_upgrade.py::test_r10_edl_real_defects |
| AC-AES-110 | REQ-AES-068 | RUNTIME PASS_TESTED：DOP purpose/nonblocking 有效；governance_route optional→ADVISORY；loop status 無 owner decision；acceptance 全 PASS/DOC 無阻斷狀態 | tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated |
| AC-AES-111 | REQ-AES-068 | RUNTIME PASS_TESTED：r10 現行文件（GOAL/MASTER/README/blueprints/r10 目錄/top-level README/AGENTS/RELEASE）不含候選/未實作/阻斷詞樣；CEE DESCRIPTIVE_ONLY | tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold |
| AC-AES-112 | REQ-AES-069 | DOC CONTRACT_TESTED：AMBP/r10/TOOLCHAIN-COVERAGE.tsv 具名列出所有工具/技術/選型/工作流/開源方法與 disposition；FOURTH_RUNTIME=0、RUNTIME_GAP=0 | tests/test_ambp_r10_upgrade.py::test_r10_toolchain_matrix_and_anti_downgrade |
| AC-AES-113 | REQ-AES-069 | RUNTIME PASS_TESTED：無第四 runtime/scheduler；CEE 固定 DESCRIPTIVE_ONLY；退役相對優勢 claim 不恢復；ruleset 不改 | tests/test_ambp_r10_upgrade.py::test_r10_toolchain_matrix_and_anti_downgrade |
| AC-AES-114 | REQ-AES-070 | RUNTIME PASS_TESTED：sources r10 28 turns/72 REQ/83 DAG/117 AC；bundle compile+verify 6 members；OpenSpec 四 Blueprint 一致 | tests/test_ambp_r10_upgrade.py::test_r10_sources_bundle_and_docs |
| AC-AES-115 | REQ-AES-070 | RUNTIME PASS_TESTED：CR-AES-027、Owner authorization r12、GOAL/MASTER/README、AMBP/r10 self-check/traceability/drift/gap-tests 存在且一致 | tests/test_ambp_r10_upgrade.py::test_r10_sources_bundle_and_docs |
| AC-AES-116 | REQ-AES-071 | RUNTIME PASS_TESTED：plugin-dist runtime/version 0.9.0 同步、lock/profile/bundle digest 一致、release/aes-0.9.0-plugin.zip 同源；evidence/r10 全套存在 | tests/test_ambp_r10_upgrade.py::test_r10_release_sync_and_evidence |
| AC-AES-117 | REQ-AES-072 | RUNTIME PASS_TESTED：CI workflows 保留 pinned CKRS sibling/hash lock/manifest-before-deps；歷史 r9 evidence 與 v0.8.0 zip bytes 保留不改寫 | tests/test_ambp_r10_upgrade.py::test_r10_ci_contract |
| AC-AES-118 | REQ-AES-073 | RUNTIME PASS_TESTED（REQ-AES-073）：test_scope_contract_generic_ids_and_lineage | tests/test_ambp_r11_upgrade.py::test_scope_contract_generic_ids_and_lineage |
| AC-AES-119 | REQ-AES-073 | RUNTIME PASS_TESTED（REQ-AES-073）：test_scope_preservation_blocks_removal_and_optional | tests/test_ambp_r11_upgrade.py::test_scope_preservation_blocks_removal_and_optional |
| AC-AES-120 | REQ-AES-074 | RUNTIME PASS_TESTED（REQ-AES-074）：test_oracle_lock_blocks_downgrade | tests/test_ambp_r11_upgrade.py::test_oracle_lock_blocks_downgrade |
| AC-AES-121 | REQ-AES-074 | RUNTIME PASS_TESTED（REQ-AES-074）：test_oracle_lock_opaque_domain_preserved | tests/test_ambp_r11_upgrade.py::test_oracle_lock_opaque_domain_preserved |
| AC-AES-122 | REQ-AES-075 | RUNTIME PASS_TESTED（REQ-AES-075）：test_task_phase_acceptance_does_not_close_mission | tests/test_ambp_r11_upgrade.py::test_task_phase_acceptance_does_not_close_mission |
| AC-AES-123 | REQ-AES-075 | RUNTIME PASS_TESTED（REQ-AES-075）：test_mission_gate_rejects_partial_exact_cases | tests/test_ambp_r11_upgrade.py::test_mission_gate_rejects_partial_exact_cases |
| AC-AES-124 | REQ-AES-075 | RUNTIME PASS_TESTED（REQ-AES-075）：test_mission_gate_accepts_verified_full_scope_and_idempotent | tests/test_ambp_r11_upgrade.py::test_mission_gate_accepts_verified_full_scope_and_idempotent |
| AC-AES-125 | REQ-AES-075 | RUNTIME PASS_TESTED（REQ-AES-075）：test_acceptance_revision_cas_conflict | tests/test_ambp_r11_upgrade.py::test_acceptance_revision_cas_conflict |
| AC-AES-126 | REQ-AES-076 | RUNTIME PASS_TESTED（REQ-AES-076）：test_execution_evidence_provenance_fail_closed | tests/test_ambp_r11_upgrade.py::test_execution_evidence_provenance_fail_closed |
| AC-AES-127 | REQ-AES-076 | RUNTIME PASS_TESTED（REQ-AES-076）：test_structural_ledger_cannot_authorize_mission | tests/test_ambp_r11_upgrade.py::test_structural_ledger_cannot_authorize_mission |
| AC-AES-128 | REQ-AES-076 | RUNTIME PASS_TESTED（REQ-AES-076）：test_fsar_review_binding_and_self_review_rejected | tests/test_ambp_r11_upgrade.py::test_fsar_review_binding_and_self_review_rejected |
| AC-AES-129 | REQ-AES-077 | RUNTIME PASS_TESTED（REQ-AES-077）：test_jit_strict_missing_refs_and_kind_mismatch | tests/test_ambp_r11_upgrade.py::test_jit_strict_missing_refs_and_kind_mismatch |
| AC-AES-130 | REQ-AES-077 | RUNTIME PASS_TESTED（REQ-AES-077）：test_jit_trigger_derived_and_mismatch_rejected | tests/test_ambp_r11_upgrade.py::test_jit_trigger_derived_and_mismatch_rejected |
| AC-AES-131 | REQ-AES-077 | RUNTIME PASS_TESTED（REQ-AES-077）：test_trc_rejects_self_consumption_and_requires_downstream | tests/test_ambp_r11_upgrade.py::test_trc_rejects_self_consumption_and_requires_downstream |
| AC-AES-132 | REQ-AES-077 | RUNTIME PASS_TESTED（REQ-AES-077）：test_r11_toolchain_real_registry_and_consumption | tests/test_ambp_r11_upgrade.py::test_r11_toolchain_real_registry_and_consumption |
| AC-AES-133 | REQ-AES-078 | RUNTIME PASS_TESTED（REQ-AES-078）：test_sbb_decision_record_and_compiler_consumption | tests/test_ambp_r11_upgrade.py::test_sbb_decision_record_and_compiler_consumption |
| AC-AES-134 | REQ-AES-078 | RUNTIME PASS_TESTED（REQ-AES-078）：test_sbb_trigger_derivation_and_no_illegal_install | tests/test_ambp_r11_upgrade.py::test_sbb_trigger_derivation_and_no_illegal_install |
| AC-AES-135 | REQ-AES-079 | RUNTIME PASS_TESTED（REQ-AES-079）：test_remaining_outcomes_drive_next_ready_tasks | tests/test_ambp_r11_upgrade.py::test_remaining_outcomes_drive_next_ready_tasks |
| AC-AES-136 | REQ-AES-079 | RUNTIME PASS_TESTED（REQ-AES-079）：test_phase_acceptance_keeps_remaining_and_no_reset | tests/test_ambp_r11_upgrade.py::test_phase_acceptance_keeps_remaining_and_no_reset |
| AC-AES-137 | REQ-AES-080 | RUNTIME PASS_TESTED（REQ-AES-080）：test_loop_audit_is_structural_only | tests/test_ambp_r11_upgrade.py::test_loop_audit_is_structural_only |
| AC-AES-138 | REQ-AES-081 | RUNTIME PASS_TESTED（REQ-AES-081）：test_edl_r11_report_same_oracle_and_dynamic_version | tests/test_ambp_r11_upgrade.py::test_edl_r11_report_same_oracle_and_dynamic_version |
| AC-AES-139 | REQ-AES-082 | RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_oracle_and_prototype_scope | tests/test_ambp_r11_upgrade.py::test_dogfood_oracle_and_prototype_scope |
| AC-AES-140 | REQ-AES-082 | RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_execution_provenance_and_assertions | tests/test_ambp_r11_upgrade.py::test_dogfood_execution_provenance_and_assertions |
| AC-AES-141 | REQ-AES-082 | RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_reviewer_binding_and_stale_review | tests/test_ambp_r11_upgrade.py::test_dogfood_reviewer_binding_and_stale_review |
| AC-AES-142 | REQ-AES-082 | RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_semantic_kinds_and_not_run | tests/test_ambp_r11_upgrade.py::test_dogfood_semantic_kinds_and_not_run |
| AC-AES-143 | REQ-AES-082 | RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_current_truth_and_scope_coverage | tests/test_ambp_r11_upgrade.py::test_dogfood_current_truth_and_scope_coverage |
| AC-AES-144 | REQ-AES-082 | RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_partial_structural_phase_and_jit | tests/test_ambp_r11_upgrade.py::test_dogfood_partial_structural_phase_and_jit |
| AC-AES-145 | REQ-AES-082 | RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_positive_full_scope_and_regression | tests/test_ambp_r11_upgrade.py::test_dogfood_positive_full_scope_and_regression |
| AC-AES-146 | REQ-AES-083 | RUNTIME PASS_TESTED（REQ-AES-083）：test_fsar_role_and_r11_scope_evidence_exists | tests/test_ambp_r11_upgrade.py::test_fsar_role_and_r11_scope_evidence_exists |
| AC-AES-147 | REQ-AES-085 | RUNTIME PASS_TESTED（REQ-AES-085）：test_lineage_cr_auth_and_current_truth | tests/test_ambp_r11_upgrade.py::test_lineage_cr_auth_and_current_truth |
| AC-AES-148 | REQ-AES-086 | RUNTIME PASS_TESTED（REQ-AES-086）：test_tool_coverage_matrix_and_anti_downgrade | tests/test_ambp_r11_upgrade.py::test_tool_coverage_matrix_and_anti_downgrade |
| AC-AES-149 | REQ-AES-087 | RUNTIME PASS_TESTED（REQ-AES-087）：test_ambp_r11_sources_bundle_and_blueprints | tests/test_ambp_r11_upgrade.py::test_ambp_r11_sources_bundle_and_blueprints |
| AC-AES-150 | REQ-AES-088 | RUNTIME PASS_TESTED（REQ-AES-088）：test_release_version_profile_lock_and_manifest | tests/test_ambp_r11_upgrade.py::test_release_version_profile_lock_and_manifest |
| AC-AES-151 | REQ-AES-089 | RUNTIME PASS_TESTED（REQ-AES-089）：test_r11_evidence_secret_scan_and_historical_preservation | tests/test_ambp_r11_upgrade.py::test_r11_evidence_secret_scan_and_historical_preservation |
| AC-AES-152 | REQ-AES-090 | RUNTIME PASS_TESTED（REQ-AES-090）：test_ci_workflow_and_readback_contract | tests/test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract |
| AC-AES-153 | REQ-AES-092 | RUNTIME PASS_TESTED（REQ-AES-092）：test_single_owner_nonblocking_boundaries | tests/test_ambp_r11_upgrade.py::test_single_owner_nonblocking_boundaries |
| AC-AES-154 | REQ-AES-084 | RUNTIME PASS_TESTED（REQ-AES-084）：test_fsar_finding_to_repair_validation | tests/test_ambp_r11_upgrade.py::test_fsar_finding_to_repair_validation |
| AC-AES-155 | REQ-AES-091 | RUNTIME PASS_TESTED（REQ-AES-091）：test_dogfood_current_truth_and_scope_coverage | tests/test_ambp_r11_upgrade.py::test_dogfood_current_truth_and_scope_coverage |
| AC-AES-156 | REQ-AES-093 | RUNTIME PASS_TESTED（REQ-AES-093）：test_r12_full_committed_scope | tests/test_ambp_r12_upgrade.py::test_r12_full_committed_scope |
| AC-AES-157 | REQ-AES-093 | RUNTIME PASS_TESTED（REQ-AES-093）：test_r12_full_committed_scope | tests/test_ambp_r12_upgrade.py::test_r12_full_committed_scope |
| AC-AES-158 | REQ-AES-094 | RUNTIME PASS_TESTED（REQ-AES-094）：test_r12_scope_authority_parent_and_oracle_mapping | tests/test_ambp_r12_upgrade.py::test_r12_scope_authority_parent_and_oracle_mapping |
| AC-AES-159 | REQ-AES-095 | RUNTIME PASS_TESTED（REQ-AES-095）：test_r12_scope_authority_parent_and_oracle_mapping | tests/test_ambp_r12_upgrade.py::test_r12_scope_authority_parent_and_oracle_mapping |
| AC-AES-160 | REQ-AES-094 | RUNTIME PASS_TESTED（REQ-AES-094）：test_r12_scope_change_requires_real_cr_file | tests/test_ambp_r12_upgrade.py::test_r12_scope_change_requires_real_cr_file |
| AC-AES-161 | REQ-AES-096 | RUNTIME PASS_TESTED（REQ-AES-096）：test_r12_unregistered_mission_bundle_rejected | tests/test_ambp_r12_upgrade.py::test_r12_unregistered_mission_bundle_rejected |
| AC-AES-162 | REQ-AES-097 | RUNTIME PASS_TESTED（REQ-AES-097）：test_r12_round_guard_requires_binding_in_integrated_db | tests/test_ambp_r12_upgrade.py::test_r12_round_guard_requires_binding_in_integrated_db |
| AC-AES-163 | REQ-AES-098 | RUNTIME PASS_TESTED（REQ-AES-098）：test_r12_revise_plan_revokes_stale_execution | tests/test_ambp_r12_upgrade.py::test_r12_revise_plan_revokes_stale_execution |
| AC-AES-164 | REQ-AES-099 | RUNTIME PASS_TESTED（REQ-AES-099）：test_r12_sbb_decision_digest_and_candidate_fitgap | tests/test_ambp_r12_upgrade.py::test_r12_sbb_decision_digest_and_candidate_fitgap |
| AC-AES-165 | REQ-AES-100 | RUNTIME PASS_TESTED（REQ-AES-100）：test_r12_jit_trigger_basis_and_artifact_digest_strict | tests/test_ambp_r12_upgrade.py::test_r12_jit_trigger_basis_and_artifact_digest_strict |
| AC-AES-166 | REQ-AES-100 | RUNTIME PASS_TESTED（REQ-AES-100）：test_r12_jit_trigger_basis_and_artifact_digest_strict | tests/test_ambp_r12_upgrade.py::test_r12_jit_trigger_basis_and_artifact_digest_strict |
| AC-AES-167 | REQ-AES-101 | RUNTIME PASS_TESTED（REQ-AES-101）：test_r12_trc_strict_receipt_fields | tests/test_ambp_r12_upgrade.py::test_r12_trc_strict_receipt_fields |
| AC-AES-168 | REQ-AES-101 | RUNTIME PASS_TESTED（REQ-AES-101）：test_r12_loop_audit_registry_errors_fail | tests/test_ambp_r12_upgrade.py::test_r12_loop_audit_registry_errors_fail |
| AC-AES-169 | REQ-AES-102 | RUNTIME PASS_TESTED（REQ-AES-102）：test_r12_edl_report_paired_manifest | tests/test_ambp_r12_upgrade.py::test_r12_edl_report_paired_manifest |
| AC-AES-170 | REQ-AES-103 | RUNTIME PASS_TESTED（REQ-AES-103）：test_r12_sources_bundle_and_docs_sync | tests/test_ambp_r12_upgrade.py::test_r12_sources_bundle_and_docs_sync |
| AC-AES-171 | REQ-AES-104 | RUNTIME PASS_TESTED（REQ-AES-104）：test_r12_sources_bundle_and_docs_sync | tests/test_ambp_r12_upgrade.py::test_r12_sources_bundle_and_docs_sync |
| AC-AES-172 | REQ-AES-105 | LOCAL_MECHANISM_TESTED（REQ-AES-105）：test_r12_registered_full_scope_acceptance_e2e；交付 full-scope acceptance 結果於 FSAR ACCEPT 後 finalize 寫入 AMBP/r12/FULL-SCOPE-ACCEPTANCE.json | tests/test_ambp_r12_upgrade.py::test_r12_registered_full_scope_acceptance_e2e |
| AC-AES-173 | REQ-AES-105 | LOCAL_MECHANISM_TESTED（REQ-AES-105）：test_r12_mission_e2e_tampered_bundle_replay_rejected；交付 Mission E2E 結果於 FSAR ACCEPT 後 finalize 寫入 evidence/r12/full-scope/mission-acceptance-e2e.json | tests/test_ambp_r12_upgrade.py::test_r12_mission_e2e_tampered_bundle_replay_rejected |
| AC-AES-174 | REQ-AES-106 | RUNTIME PASS_TESTED（REQ-AES-106）：test_r12_release_package_manifest_binding | tests/test_ambp_r12_upgrade.py::test_r12_release_package_manifest_binding |
| AC-AES-175 | REQ-AES-106 | LOCAL_MECHANISM_TESTED（REQ-AES-106）：test_r12_release_version_manifest_evidence_and_history；遠端交付 readback 於交付後寫入 evidence/r12/remote-readback.json | tests/test_ambp_r12_upgrade.py::test_r12_release_version_manifest_evidence_and_history |
| AC-AES-176 | REQ-AES-094 | RUNTIME PASS_TESTED（REQ-AES-094）：test_r12_scope_authority_parent_and_oracle_mapping | tests/test_ambp_r12_upgrade.py::test_r12_scope_authority_parent_and_oracle_mapping |
| AC-AES-177 | REQ-AES-103 | RUNTIME PASS_TESTED（REQ-AES-103）：test_r12_sources_bundle_and_docs_sync | tests/test_ambp_r12_upgrade.py::test_r12_sources_bundle_and_docs_sync |
| AC-AES-178 | REQ-AES-107 | REQ-AES-107 positive: 版本矩陣/live binding：AES doctor 對 product、AMBP、CKRS、Compiler、FDE、ZIP sha、commit/tree 回一致；不一致回 BINDING_MISMATCH。 | planned:v1/tests/test_req_107_positive.py::test_req_107_positive |
| AC-AES-179 | REQ-AES-107 | REQ-AES-107 negative: label 0.5.0 而 ZIP bytes 0.4.0、CKRS pin 0.6.0 vs mounted 0.7.0，或 metadata cache 冒充 runtime → BINDING_MISMATCH/HOLD。 | planned:v1/tests/test_req_107_negative.py::test_req_107_negative |
| AC-AES-180 | REQ-AES-108 | REQ-AES-108 positive: 單一 Native Codex 引擎 + 雙核心 + 三功能外掛；active plan/goal 唯一；無第四 runtime/planner/scheduler/daemon。 | planned:v1/tests/test_req_108_positive.py::test_req_108_positive |
| AC-AES-181 | REQ-AES-108 | REQ-AES-108 negative: 新增第四 runtime/第二 planner/scheduler/second canonical writer 或第二 Goal/Plan ledger → FAIL_CLOSED/REJECTED。 | planned:v1/tests/test_req_108_negative.py::test_req_108_negative |
| AC-AES-182 | REQ-AES-109 | REQ-AES-109 positive: OIRP 逐條保存 Owner turns/attachments、role、supersedes、sha256；Native Direct/Contract Projection/Delta Revision 與五路徑可用。 | planned:v1/tests/test_req_109_positive.py::test_req_109_positive |
| AC-AES-183 | REQ-AES-109 | REQ-AES-109 negative: 模型建議/研究報告升格 Owner 明示、缺來源仍生成、無 sha 或 role 缺失 → HOLD/MISSING_MEMBER。 | planned:v1/tests/test_req_109_negative.py::test_req_109_negative |
| AC-AES-184 | REQ-AES-110 | REQ-AES-110 positive: RRR 同 subject/digest；CKRS O0–O8/EvidenceSpan/負面發現保留；242 SRC 有逐源 evidence locator/disposition 或明列 OPEN。 | planned:v1/tests/test_req_110_positive.py::test_req_110_positive |
| AC-AES-185 | REQ-AES-110 | REQ-AES-110 negative: 以 242/242 機械索引或 45/45 REQ 標題宣稱語義 PASS、缺 RRR 或 source span 仍入 AMBP → HOLD。 | planned:v1/tests/test_req_110_negative.py::test_req_110_negative |
| AC-AES-186 | REQ-AES-111 | REQ-AES-111 positive: 同一 SBB decision_id/output_digest 同時被 PACK03/04 與 FDE TRC 消費；candidate fit-gap/why-reject/expiry/rollback 完整。 | planned:v1/tests/test_req_111_positive.py::test_req_111_positive |
| AC-AES-187 | REQ-AES-111 | REQ-AES-111 negative: 第二套 SBB registry、同概念兩份不同 digest/選型、未授權安裝或無 consumer receipt → FAIL_CLOSED。 | planned:v1/tests/test_req_111_negative.py::test_req_111_negative |
| AC-AES-188 | REQ-AES-112 | REQ-AES-112 positive: Blueprint Compiler 由 canonical sources 產生四 PACK+dag.tsv+discovery.json 六 payload；schema_version=1/scope OPEN/digest/member sha 自洽；CREATE/REVISE/Delta/RCA 重編可驗。 | planned:v1/tests/test_req_112_positive.py::test_req_112_positive |
| AC-AES-189 | REQ-AES-112 | REQ-AES-112 negative: 缺 member/多 member/member sha 篡改/digest 不符/scope HOLD/orphan trace/第二 DAG → 拒收。 | planned:v1/tests/test_req_112_negative.py::test_req_112_negative |
| AC-AES-190 | REQ-AES-113 | REQ-AES-113 positive: RRR/ABAR/FSAR 各有獨立 profile、receipt、gate、subject/digest；fresh、read-only、無修補/terminal 權。 | planned:v1/tests/test_req_113_positive.py::test_req_113_positive |
| AC-AES-191 | REQ-AES-113 | REQ-AES-113 negative: 以 FSAR 借用 RRR/ABAR、過期/他 subject review、作者自審、reviewer 修補或寫 terminal → REJECT。 | planned:v1/tests/test_req_113_negative.py::test_req_113_negative |
| AC-AES-192 | REQ-AES-114 | REQ-AES-114 positive: Thin Commander/PLAN LANE 只提案；Native Goal/Plan/subagent/worktree/resume 為唯一宿主；CAS 單一 ACTIVE plan；active children ≤3 與 scope 重疊檢查。 | planned:v1/tests/test_req_114_positive.py::test_req_114_positive |
| AC-AES-193 | REQ-AES-114 | REQ-AES-114 negative: 常駐 Super-Agent/第二 planner、未 CAS 更新 plan、active children >3、write scope 重疊仍 dispatch → 拒。 | planned:v1/tests/test_req_114_negative.py::test_req_114_negative |
| AC-AES-194 | REQ-AES-115 | REQ-AES-115 positive: 唯一 Mission terminal = orchestrator.verify_accept(MISSION)；缺 binding/scope 回 ACCEPTANCE_BINDING_REQUIRED/SCOPE_MISMATCH；missions/state/effects/attempts 交易一致。 | planned:v1/tests/test_req_115_positive.py::test_req_115_positive |
| AC-AES-195 | REQ-AES-115 | REQ-AES-115 negative: RoundGuard.finish(ACCEPTED) 繞過 orchestrator、雙表不一致、無 binding 寫 ACCEPTED、重複 terminal → 拒且零副作用。 | planned:v1/tests/test_req_115_negative.py::test_req_115_negative |
| AC-AES-196 | REQ-AES-116 | REQ-AES-116 positive: plan revision CAS 失效傳播：affected closure 或明文全域 fail-closed；tickets/grants/leases/reviews/acceptance 持久 stale；保留 applied effect 與 UNKNOWN reconcile。 | planned:v1/tests/test_req_116_positive.py::test_req_116_positive |
| AC-AES-197 | REQ-AES-116 | REQ-AES-116 negative: 變更後舊 review/acceptance 仍被重用、UNKNOWN 未 reconcile 即重送、只改讀取時 digest 不持久失效 → FAIL_CLOSED。 | planned:v1/tests/test_req_116_negative.py::test_req_116_negative |
| AC-AES-198 | REQ-AES-117 | REQ-AES-117 positive: effect 前驗 current plan/subject/scope/lease/fence/grant；effect_id 穩定；NOT_APPLIED 恰一次重試；UNKNOWN 先 reconcile；worktree/child 隔離或誠實 LIMITED。 | planned:v1/tests/test_req_117_positive.py::test_req_117_positive |
| AC-AES-199 | REQ-AES-117 | REQ-AES-117 negative: 缺 mission_id/grant、過期/錯 scope、caller-supplied authorized_by 冒充、盲重送 UNKNOWN 或 crash-window 漏帳 → 拒。 | planned:v1/tests/test_req_117_negative.py::test_req_117_negative |
| AC-AES-200 | REQ-AES-118 | REQ-AES-118 positive: FDE RCA R0–R3 有反證/UNKNOWN；Assure Oracle Lock/九閘/exact case-outcome；A1/A2 parser 正反測；Deliver 真封裝/install/readback/LKG/rollback/SHA256SUMS。 | planned:v1/tests/test_req_118_positive.py::test_req_118_positive |
| AC-AES-201 | REQ-AES-118 | REQ-AES-118 negative: pytest A1 接受尾隨非摘要、A2 拒 decorated summary、無真安裝宣稱 delivered/released、RCA 越權或 partial checks 宣稱 complete → FAIL_CLOSED。 | planned:v1/tests/test_req_118_negative.py::test_req_118_negative |
| AC-AES-202 | REQ-AES-119 | REQ-AES-119 positive: JIT 七能力 per-task exact-set：trigger_basis/INVOKED\|NOT_TRIGGERED\|BLOCKED\|SKIPPED_BY_POLICY/consumer/consumption_ref/digest；skill 漸進揭露；prefab version/expiry/正反 replay/consumer。 | planned:v1/tests/test_req_119_positive.py::test_req_119_positive |
| AC-AES-203 | REQ-AES-119 | REQ-AES-119 negative: 常駐全開工具、缺 consumer/digest、以 JIT 取代 Native scheduler、一次成功即通用或無界 Evolution → REJECT。 | planned:v1/tests/test_req_119_negative.py::test_req_119_negative |
| AC-AES-204 | REQ-AES-120 | REQ-AES-120 positive: 單一 registry 逐項 named/disposition/consumer/required_by/probe/consumer receipt/授權/rollback/version/sha；8 mandatory ACTIVE_REQUIRED；r10/r12 具名 union 全覆蓋；alias disposition 無衝突。 | planned:v1/tests/test_req_120_positive.py::test_req_120_positive |
| AC-AES-205 | REQ-AES-120 | REQ-AES-120 negative: 必要工具降級 optional、靜默 alias/rename、候選預裝、未知/空/重複 required_by、未綁 ADR 或 r12 REJECTED 被復活 → FAIL_CLOSED。 | planned:v1/tests/test_req_120_negative.py::test_req_120_negative |
| AC-AES-206 | REQ-AES-121 | REQ-AES-121 positive: 單一 CR namespace/crosswalk；Owner 決策/影響分析；CEE 固定 DESCRIPTIVE_ONLY；外部評測/J5/授權非阻斷；無新常駐角色/daemon；overhead metrics 可算。 | planned:v1/tests/test_req_121_positive.py::test_req_121_positive |
| AC-AES-207 | REQ-AES-121 | REQ-AES-121 negative: 第二 SBB/Plan/需求 SSOT、改 ruleset/required check、CEE 相對優勢發布 gate、治理膨脹或例外缺 CR/到期/rollback → 拒。 | planned:v1/tests/test_req_121_negative.py::test_req_121_negative |
| AC-AES-208 | REQ-AES-122 | REQ-AES-122 positive: Goal/Plan/TASKS/subagent/worktree/resume/sandbox/auto-review 可在無人值守沿 DAG 前進與自動路由；3 rounds/2 strategies 上限；resume 不重置；host raw 或 host_authenticity_verified=false。 | planned:v1/tests/test_req_122_positive.py::test_req_122_positive |
| AC-AES-209 | REQ-AES-122 | REQ-AES-122 negative: 以 Python worker/ZIP hash/fixture/caller 自報冒充 Native host、resume 重置預算、缺 raw 仍宣稱 host attested/Native E2E PASS → 拒。 | planned:v1/tests/test_req_122_negative.py::test_req_122_negative |
| AC-AES-210 | REQ-AES-123 | REQ-AES-123 positive: 三收斂 COST_LATENCY/BOUNDED_REPAIR/ARCHITECTURE_COMPLEXITY 有契約/分母/原始資料；缺測=null/NOT_MEASURED；CEE 匹配 held-out+blind judge 才描述性比較。 | planned:v1/tests/test_req_123_positive.py::test_req_123_positive |
| AC-AES-211 | REQ-AES-123 | REQ-AES-123 negative: 缺測填 0、以論文/r12 結果冒充 v1 實測、CEE 建相對優勢 release gate 或無 judge provenance 宣告優越 → 拒。 | planned:v1/tests/test_req_123_negative.py::test_req_123_negative |
| AC-AES-212 | REQ-AES-124 | REQ-AES-124 positive: 單一 Mission LOOP 全量落地 R0 18/E 12/K 12/BC 12/FDE 12/CORE 12 共 78 工作包 + 11 gates 與 130 REQ；分階段只排序，不減 scope。 | planned:v1/tests/test_req_124_positive.py::test_req_124_positive |
| AC-AES-213 | REQ-AES-124 | REQ-AES-124 negative: MVP/sample/P0-only/後補/optional 取代最終全量、移除任一 family、缺 active outcome 或 gate 即宣稱完成 → HOLD。 | planned:v1/tests/test_req_124_negative.py::test_req_124_negative |
| AC-AES-214 | REQ-AES-125 | REQ-AES-125 positive: r12 106 REQ/119 DAG/177 AC 核心文字與 r13 130/208/228 全量保留；additive IDs/lineage/base digest；相容與遷移/rollback 正反測；歷史 bytes/tags 不改。 | planned:v1/tests/test_req_125_positive.py::test_req_125_positive |
| AC-AES-215 | REQ-AES-125 | REQ-AES-125 negative: 重寫歷史 tags/ZIP/evidence、縮減或覆蓋舊 REQ/AC、未知欄位/舊 reader 無遷移測試、v1 冒充 r12 → FAIL_CLOSED。 | planned:v1/tests/test_req_125_negative.py::test_req_125_negative |
| AC-AES-216 | REQ-AES-126 | REQ-AES-126 positive: 每個 PASS 有 executable code/exact test node/raw 輸出/subject-digest/時間/工具/環境/失敗重跑紀錄；本地 TEST_ENV_ONLY/host_authenticity_verified=false；claim ceiling/CR_OPEN 可見。 | planned:v1/tests/test_req_126_positive.py::test_req_126_positive |
| AC-AES-217 | REQ-AES-126 | REQ-AES-126 negative: 以文件數/pytest 綠燈/STRUCTURAL_PASS_ONLY/can_accept_mission=false/摘要冒充語義或宿主 PASS、缺 raw/digest 仍標 PASS → 拒。 | planned:v1/tests/test_req_126_negative.py::test_req_126_negative |
| AC-AES-218 | REQ-AES-127 | REQ-AES-127 positive: 憑證只記憶體、不入 repo/log/argv/artifact；push 前 secret scan 0；最小權限/allowlist/SBOM/pin/rollback 與異常拒絕測試。 | planned:v1/tests/test_req_127_positive.py::test_req_127_positive |
| AC-AES-219 | REQ-AES-127 | REQ-AES-127 negative: token 外洩或入 argv/log/artifact、繞過網路/權限授權、secret scan 有 finding 仍 push、CI 改 ruleset 或未授權副作用 → 停止。 | planned:v1/tests/test_req_127_negative.py::test_req_127_negative |
| AC-AES-220 | REQ-AES-128 | REQ-AES-128 positive: AES-KB/PKW/Code KG/AI教程/AIKD 單一知識來源；raw→structure→semantics→JIT；每項有來源/版本/ACL/span/route/consumer；檢索失敗 fallback 與增量失效可驗。 | planned:v1/tests/test_req_128_positive.py::test_req_128_positive |
| AC-AES-221 | REQ-AES-128 | REQ-AES-128 negative: Wiki/AIKD/摘要取代 raw、缺 ACL/span/consumer、242 機器索引當語義 PASS、離線/在線失敗降級未驗仍宣稱可用 → 拒。 | planned:v1/tests/test_req_128_negative.py::test_req_128_negative |
| AC-AES-222 | REQ-AES-129 | REQ-AES-129 positive: delivery manifest/SHA256SUMS/版本化 plugin ZIP/GPT 包/manifest 驗證/secret scan/CI/Owner release grant；真入口 install→readback→rollback/LKG raw；GitHub commit/tag/Release/branch readback 一致。 | planned:v1/tests/test_req_129_positive.py::test_req_129_positive |
| AC-AES-223 | REQ-AES-129 | REQ-AES-129 negative: 缺真 install/readback/rollback/LKG 仍宣稱 delivered/released、manifest 缺漏/篡改/不安全路徑、remote readback 不一致或覆蓋未授權遠端 → FAIL_CLOSED。 | planned:v1/tests/test_req_129_negative.py::test_req_129_negative |
| AC-AES-224 | REQ-AES-130 | REQ-AES-130 positive: 交付前跑並留 destructive-gap/source-reverse/integration-regression/drift/requirements-coverage/tool-coverage-anti-degradation/feasibility/single-owner/native-e2e-autonomy/unattended-resume/internal-conflict/blocker-linkage/governance-weight + checker-negative + final-gate；0 blocking + fresh ACCEPT。 | planned:v1/tests/test_req_130_positive.py::test_req_130_positive |
| AC-AES-225 | REQ-AES-130 | REQ-AES-130 negative: 任一 required 審查缺 report/正反例/證據、存在 blocking 或未解 P0、final-gate fail-open 仍標 PASS 或交付 → FAIL_CLOSED。 | planned:v1/tests/test_req_130_negative.py::test_req_130_negative |
| AC-AES-226 | REQ-AES-130 | REQ-AES-130 audit: 全部 13 類指定審查均存在檢查器/report/證據，0 blocking 且 fresh ACCEPT。 | planned:v1/tests/test_ambp_v1_final_audit.py::test_req_aes_130_audit |
| AC-AES-227 | REQ-AES-124 | REQ-AES-124 audit: 78 個工作包及 24 個新需求全部為 v1 active scope；最終施工必須全量落地，不得 slice/MVP。 | planned:v1/tests/test_ambp_v1_final_audit.py::test_req_aes_124_audit |
| AC-AES-228 | REQ-AES-129 | REQ-AES-129 audit: GitHub 交付可行且 readback commit/branch/物件 digest 一致；token 0 外洩。 | planned:v1/tests/test_ambp_v1_final_audit.py::test_req_aes_129_audit |

## 5. 必跑檢查與完成條件
見 `../../../checks/` 全部 reports：destructive-gap、source-reverse、integration-regression、drift、requirements-coverage、tool-coverage-anti-degradation、feasibility、single-owner、native-e2e-autonomy、unattended-resume、internal-conflict、blocker-linkage、governance-weight、final-gate。必須 0 blocking、fresh Reviewer ACCEPT、E2E/readback 成功；未達即 HOLD。
